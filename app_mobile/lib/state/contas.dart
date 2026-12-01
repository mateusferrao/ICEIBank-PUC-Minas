// Contas do usuário, operações bancárias e modo offline-first (Controller).
//
// Equivale ao controller.js do frontend web, com estas diferenças:
// - A lista vem do GET /contas das 3 agências, juntada aqui (decisão D15).
// - Cada operação leva uma Idempotency-Key (D22). Se a agência não responde, a
//   mesma chave é reaproveitada, então a operação nunca é aplicada duas vezes.
// - Um ContasNotifier por sessão (main.dart): ninguém vê dados de quem saiu.
//
// Modo offline-first (Parte F, seção 10):
// - Cache local (Hive) do saldo e do vetorAtual de cada conta consultada. Sem
//   conexão, a tela mostra o último dado conhecido, com a hora.
// - Depósito ou saque sem conexão com a agência responsável não falha: vai para
//   a fila de pendências com o vetorAtual que o app tinha (vetorConhecido).
// - UI otimista: saldo provisório = saldo conhecido + pendências.
// - Sincronização automática, uma de cada vez. Gatilhos: a rede volta
//   (connectivity_plus), retry periódico enquanto houver pendências (cobre "rede
//   ligada mas a agência estava fora", D13), abertura do app e login.
// - Na fila, cada conta é processada na ordem em que as operações foram feitas.
//   O vetor devolvido por um sucesso vira o vetorConhecido da próxima pendência
//   daquela conta (D6).
// - 409 (conflito): a pendência fica "em conflito", o cache passa a ter o estado
//   real (contaAtual) e a pessoa escolhe Reaplicar ou Descartar (D12). As
//   próximas pendências daquela conta esperam essa decisão.
// - 401: a fila fica intacta (está no Hive) e é enviada depois do novo login (D14).
import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:uuid/uuid.dart';

import '../config/ambiente.dart';
import '../data/api.dart';
import '../data/armazenamento.dart';
import 'conectividade.dart';
import 'sessao.dart';

class Conta {
  final int id;
  final String? nomeAluno;
  final double saldo;
  final List<int> vetorAtual;
  final DateTime atualizadoEm;

  Conta({required this.id, required this.saldo, required this.vetorAtual, this.nomeAluno, DateTime? atualizadoEm})
      : atualizadoEm = atualizadoEm ?? DateTime.now();

  int get agencia => Ambiente.agenciaDe(id);

  factory Conta.deJson(Map<String, dynamic> j) => Conta(
        id: j['id'] as int,
        nomeAluno: j['nomeAluno'] as String?,
        saldo: (j['saldo'] as num).toDouble(),
        vetorAtual: (j['vetorAtual'] as List).cast<int>(),
        atualizadoEm: j['atualizadoEm'] is String ? DateTime.tryParse(j['atualizadoEm'] as String) : null,
      );

  Map<String, dynamic> paraJson() => {
        'id': id,
        'nomeAluno': nomeAluno,
        'saldo': saldo,
        'vetorAtual': vetorAtual,
        'atualizadoEm': atualizadoEm.toIso8601String(),
      };
}

enum EstadoPendencia { pendente, sincronizando, conflito, erro }

class Pendencia {
  String chave;
  final int conta;
  final String tipo; // DEPOSITO ou SAQUE
  final double valor;
  List<int> vetorConhecido;
  EstadoPendencia estado;
  final String criadoEm;
  /// Ordem de criação (contador do app, não o relógio do aparelho, que pode voltar).
  final int seq;
  String? mensagem;
  Map<String, dynamic>? contaReal;
  String? conflitoEm;
  /// A agência pode já ter aplicado esta operação: um envio ficou sem resposta,
  /// ou o app fechou no meio do envio. Normalmente a chave de idempotência
  /// resolve; se a agência reiniciou e perdeu o registro de chaves, um 409 aqui
  /// NÃO prova que ela não foi aplicada (revisão da Fase 4).
  bool talvezAplicada;

  Pendencia({
    required this.chave,
    required this.conta,
    required this.tipo,
    required this.valor,
    required this.vetorConhecido,
    required this.criadoEm,
    this.seq = 0,
    this.estado = EstadoPendencia.pendente,
    this.mensagem,
    this.contaReal,
    this.conflitoEm,
    this.talvezAplicada = false,
  });

  double get efeito => tipo == 'DEPOSITO' ? valor : -valor;
  bool get ativa => estado == EstadoPendencia.pendente || estado == EstadoPendencia.sincronizando;
  bool get bloqueia => estado == EstadoPendencia.conflito || estado == EstadoPendencia.erro;
  String get nome => tipo == 'DEPOSITO' ? 'Depósito' : 'Saque';

  Map<String, dynamic> paraJson() => {
        'chave': chave,
        'conta': conta,
        'tipo': tipo,
        'valor': valor,
        'vetorConhecido': vetorConhecido,
        'estado': estado.name,
        'criadoEm': criadoEm,
        'seq': seq,
        'mensagem': mensagem,
        'contaReal': contaReal,
        'conflitoEm': conflitoEm,
        'talvezAplicada': talvezAplicada,
      };

  factory Pendencia.deJson(Map<String, dynamic> j) => Pendencia(
        chave: j['chave'] as String,
        conta: j['conta'] as int,
        tipo: j['tipo'] as String,
        valor: (j['valor'] as num).toDouble(),
        vetorConhecido: (j['vetorConhecido'] as List).cast<int>(),
        criadoEm: j['criadoEm'] as String,
        seq: (j['seq'] as int?) ?? 0,
        estado: EstadoPendencia.values.byName(j['estado'] as String),
        mensagem: j['mensagem'] as String?,
        contaReal: j['contaReal'] == null ? null : Map<String, dynamic>.from(j['contaReal'] as Map),
        conflitoEm: j['conflitoEm'] as String?,
        talvezAplicada: (j['talvezAplicada'] as bool?) ?? false,
      );
}

/// Resultado de uma operação, para a tela mostrar. `pendente` = guardada na fila
/// (com a chave da pendência, para a tela saber quando a mensagem ficou velha).
class Resultado {
  final bool ok;
  final String mensagem;
  final bool pendente;
  final String? chavePendencia;
  /// Falhou só por falta de conexão: a tela apaga a mensagem quando a conexão volta.
  final bool porFaltaDeConexao;
  const Resultado(this.ok, this.mensagem, {this.pendente = false, this.chavePendencia, this.porFaltaDeConexao = false});
}

String reaisTexto(double v) => 'R\$ ${v.toStringAsFixed(2).replaceAll('.', ',')}';

/// "1 operação pendente" / "2 operações pendentes".
String plural(int n, String um, String varios) => '$n ${n == 1 ? um : varios}';

String _horaTexto(DateTime t) =>
    '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}:${t.second.toString().padLeft(2, '0')}';

class ContasNotifier extends ChangeNotifier {
  final Api api;
  final SessaoNotifier sessao;
  final Armazenamento? armazenamento;
  final Conectividade? conectividade;
  final Duration intervaloRetry;
  final _uuid = const Uuid();

  final Map<int, Conta> contas = {};
  final List<Pendencia> pendencias = [];
  /// Agências que não responderam na última listagem (lista parcial).
  Set<int> agenciasForaDoAr = {};
  bool carregando = false;
  bool online = true;
  bool sincronizando = false;
  DateTime? atualizadoEm;
  DateTime? ultimaSincronizacao;
  /// Contas que sumiram da listagem da agência mas ainda têm pendências: ficam
  /// visíveis para a pessoa poder remover as pendências (revisão da Fase 4).
  final Set<int> contasInexistentes = {};
  /// Últimas pendências enviadas com sucesso, por conta (a tela confirma o envio).
  final Map<int, List<String>> _sincronizadas = {};
  /// Pendências com Reaplicar/Descartar em andamento (evita toque duplo).
  final Set<String> _decidindo = {};
  /// Escritas no cache por conta, para uma listagem lenta não sobrescrever um
  /// dado mais novo (corrida entre carregar e sincronizar).
  final Map<int, int> _escritas = {};
  int _seq = 0;
  /// Entradas do armazenamento local que não puderam ser lidas (ficam no disco).
  int entradasIlegiveis = 0;

  int _carga = 0;
  bool _descartado = false;
  bool _rodando = false;
  bool _pedirDeNovo = false;
  Future<void>? _execucao;
  StreamSubscription<bool>? _assinatura;
  Timer? _retry;

  /// Chave de operações online que ficaram sem resposta, por operação.
  final Map<String, String> _chavesSemResposta = {};

  ContasNotifier(this.api, this.sessao,
      {this.armazenamento, this.conectividade, this.intervaloRetry = const Duration(seconds: 5)});

  List<Conta> get lista => contas.values.toList()..sort((a, b) => a.id.compareTo(b.id));

  List<Pendencia> pendenciasDa(int conta) => pendencias.where((p) => p.conta == conta).toList();

  int get pendentesAtivas => pendencias.where((p) => p.ativa).length;

  List<String> sincronizadasDa(int conta) => _sincronizadas[conta] ?? const [];

  bool decidindo(String chave) => _decidindo.contains(chave);

  /// A pendência está na fila, mas atrás de uma operação em conflito ou com erro
  /// da mesma conta: só sai depois da decisão da pessoa.
  bool aguardaDecisao(Pendencia p) {
    for (final x in pendenciasDa(p.conta)) {
      if (identical(x, p)) return false;
      if (x.bloqueia) return true;
    }
    return false;
  }

  /// A agência da conta não respondeu, mas há rede (D13: "agência inacessível").
  bool agenciaSemResposta(int conta) => online && agenciasForaDoAr.contains(Ambiente.agenciaDe(conta));

  /// Saldo provisório (UI otimista): saldo conhecido + efeito das pendências que
  /// ainda vão ser enviadas. Conflitos e erros não entram: não vão ser aplicados
  /// sem uma decisão da pessoa. As contas são feitas em centavos.
  double? saldoProvisorio(int conta) {
    final c = contas[conta];
    if (c == null) return null;
    final centavos = (c.saldo * 100).round() +
        pendenciasDa(conta).where((p) => p.ativa).fold<int>(0, (s, p) => s + (p.efeito * 100).round());
    return centavos / 100;
  }

  /// Sem conexão com as agências: sem rede, ou nenhuma respondeu na última vez.
  bool get semConexao => !online || agenciasForaDoAr.length == Ambiente.numeroAgencias;

  void _avisar() {
    if (!_descartado) notifyListeners();
  }

  // ------------------------------------------------------------ ciclo de vida
  /// Abre o armazenamento local, mostra o cache e começa a vigiar a rede.
  Future<void> iniciar() async {
    final arm = armazenamento;
    if (arm != null) {
      await arm.abrir();
      if (_descartado) return;
      // Uma entrada corrompida (ou de uma versão antiga do app) não pode impedir
      // o modo offline de subir: ela é deixada de lado e contada.
      for (final e in arm.lerContas().entries) {
        try {
          contas[e.key] = Conta.deJson(e.value);
        } catch (_) {
          entradasIlegiveis++;
        }
      }
      for (final j in arm.lerFila()) {
        try {
          final p = Pendencia.deJson(j);
          // O app fechou no meio do envio: volta para pendente. O reenvio usa a
          // mesma chave e não duplica, mas fica marcado como "talvez aplicada".
          if (p.estado == EstadoPendencia.sincronizando) {
            p
              ..estado = EstadoPendencia.pendente
              ..talvezAplicada = true;
          }
          pendencias.add(p);
        } catch (_) {
          entradasIlegiveis++;
        }
      }
      _seq = pendencias.fold(0, (m, p) => p.seq > m ? p.seq : m);
    }
    final c = conectividade;
    if (c != null) {
      online = await c.temRede();
      if (_descartado) return; // saiu durante o início: nada de assinatura nem timer
      _assinatura = c.mudancas.listen((temRede) {
        final voltou = temRede && !online;
        online = temRede;
        _avisar();
        if (voltou) _aoReconectar();
      });
    }
    _retry = Timer.periodic(intervaloRetry, (_) async {
      // Se um aviso de rede se perdeu, confere de novo aqui.
      if (!online && conectividade != null) {
        final temRede = await conectividade!.temRede();
        if (_descartado || !temRede || online) return;
        online = true;
        _avisar();
        _aoReconectar();
        return;
      }
      // Com uma rodada em andamento, não pede outra: senão, com a agência fora do
      // ar, cada tique emendaria mais uma rodada e quem espera a sincronização
      // ("Sincronizar agora") nunca teria resposta (achado do E2E da Fase 4).
      if (!_rodando && pendencias.any((p) => p.ativa)) sincronizar();
    });
    _avisar();
    await carregar();
    await sincronizar();
  }

  /// A rede voltou: primeiro relê as contas, depois envia a fila. Em paralelo, uma
  /// listagem lenta poderia chegar depois da resposta do envio.
  Future<void> _aoReconectar() async {
    await carregar();
    await sincronizar();
  }

  @override
  void dispose() {
    _descartado = true;
    _assinatura?.cancel();
    _retry?.cancel();
    super.dispose();
  }

  // ---------------------------------------------------------------- dados
  Future<T> _chamar<T>(Future<T> Function() f, {bool escrita = false}) async {
    try {
      return await f();
    } on ApiErro catch (e) {
      if (e.status == 401) _expirou(operacaoRecusada: escrita);
      rethrow;
    }
  }

  void _expirou({bool operacaoRecusada = false}) =>
      sessao.marcarExpirada(operacaoRecusada: operacaoRecusada, pendentes: pendentesAtivas);

  void _guardar(Map<String, dynamic> json, {bool daListagem = false}) {
    final c = Conta.deJson({...json, 'atualizadoEm': null});
    contas[c.id] = c;
    contasInexistentes.remove(c.id);
    if (!daListagem) _escritas[c.id] = (_escritas[c.id] ?? 0) + 1;
    armazenamento?.guardarConta(c.id, c.paraJson());
  }

  Future<void> _salvar(Pendencia p) async => armazenamento?.guardarPendencia(p.paraJson());

  Future<void> carregar() async {
    final minha = ++_carga; // se outra carga começar depois, esta não sobrescreve
    carregando = true;
    _avisar();
    final fora = <int>{};
    final escritasAntes = Map.of(_escritas);
    try {
      await Future.wait(List.generate(Ambiente.numeroAgencias, (i) async {
        try {
          final lista = await _chamar(() => api.listarContas(i));
          if (minha != _carga || _descartado) return;
          for (final sumiu in contas.values.where((c) => c.agencia == i && !lista.any((j) => j['id'] == c.id)).toList()) {
            if (pendenciasDa(sumiu.id).isEmpty) {
              contas.remove(sumiu.id);
              contasInexistentes.remove(sumiu.id);
              armazenamento?.removerConta(sumiu.id);
              continue;
            }
            // Com pendências, a conta continua na lista (marcada), senão as
            // pendências ficariam inacessíveis.
            contasInexistentes.add(sumiu.id);
            for (final p in pendenciasDa(sumiu.id).where((p) => p.ativa)) {
              p
                ..estado = EstadoPendencia.erro
                ..mensagem = 'A conta ${sumiu.id} não existe mais na agência $i.';
              await _salvar(p);
            }
          }
          for (final j in lista) {
            // Se a conta foi atualizada por outro caminho depois que esta
            // listagem saiu, o dado da listagem é mais velho: fica o atual.
            final id = j['id'];
            if (id is int && (_escritas[id] ?? 0) != (escritasAntes[id] ?? 0)) continue;
            _guardar(j, daListagem: true);
          }
        } on ApiErro catch (e) {
          if (e.deRede || (e.status ?? 0) >= 500) fora.add(i);
        }
      }));
    } finally {
      if (minha == _carga) {
        agenciasForaDoAr = fora;
        carregando = false;
        if (fora.length < Ambiente.numeroAgencias) atualizadoEm = DateTime.now();
        _avisar();
      }
    }
  }

  Future<Resultado> criar(int id, double saldoInicial) async {
    if (!online) {
      return const Resultado(false, 'Sem conexão: criar conta precisa da agência no ar.', porFaltaDeConexao: true);
    }
    try {
      final r = await _chamar(() => api.criarConta(id, saldoInicial));
      _guardar(r);
      _avisar();
      return Resultado(true, 'Conta $id criada na agência ${Ambiente.agenciaDe(id)} (saldo ${reaisTexto(saldoInicial)}).');
    } on ApiErro catch (e) {
      return Resultado(false, e.mensagem);
    }
  }

  Future<Resultado> consultar(int id) async {
    if (!online) return Resultado(false, _semRedeConsulta(id), porFaltaDeConexao: true);
    try {
      _guardar(await _chamar(() => api.consultar(id)));
      _avisar();
      return Resultado(true, 'Saldo atualizado: ${reaisTexto(contas[id]!.saldo)}.');
    } on ApiErro catch (e) {
      if (e.deRede && contas.containsKey(id)) return Resultado(false, _semRedeConsulta(id), porFaltaDeConexao: true);
      return Resultado(false, e.mensagem);
    }
  }

  String _semRedeConsulta(int id) {
    final c = contas[id];
    return c == null
        ? 'Sem conexão com a agência ${Ambiente.agenciaDe(id)}.'
        : 'Sem conexão: mostrando o último saldo conhecido (${_quando(c.atualizadoEm)}).';
  }

  static String _quando(DateTime t) {
    final h = '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';
    final hoje = DateTime.now();
    if (t.year == hoje.year && t.month == hoje.month && t.day == hoje.day) return 'às $h';
    return 'em ${t.day.toString().padLeft(2, '0')}/${t.month.toString().padLeft(2, '0')} às $h';
  }

  // ------------------------------------------------------------- operações
  String _chavePara(String operacao) => _chavesSemResposta[operacao] ?? _uuid.v4();

  Future<Resultado> depositar(int id, double valor) => _operar(id, valor, 'DEPOSITO');

  Future<Resultado> sacar(int id, double valor) => _operar(id, valor, 'SAQUE');

  Future<Resultado> _operar(int id, double valor, String tipo) async {
    final operacao = '$tipo:$id:${(valor * 100).round()}';
    final chave = _chavePara(operacao);
    // Com pendências nessa conta, a nova operação entra na fila depois delas: a
    // ordem importa (e o vetor de cada uma vem da anterior).
    final temFila = pendenciasDa(id).isNotEmpty;
    if (!online || temFila) return _enfileirar(id, valor, tipo, chave, operacao);
    try {
      final r = await _chamar(
          () => tipo == 'DEPOSITO' ? api.depositar(id, valor, chave: chave) : api.sacar(id, valor, chave: chave),
          escrita: true);
      _chavesSemResposta.remove(operacao);
      agenciasForaDoAr.remove(Ambiente.agenciaDe(id));
      _guardar(r);
      _avisar();
      final nome = tipo == 'DEPOSITO' ? 'Depósito' : 'Saque';
      return Resultado(true, '$nome de ${reaisTexto(valor)} ok. Novo saldo da conta $id: ${reaisTexto(contas[id]!.saldo)}.');
    } on ApiErro catch (e) {
      // Sem conexão com a agência responsável: a operação não falha, vai para a
      // fila com a MESMA chave (se a agência chegou a aplicar, o reenvio não
      // duplica: ela devolve a resposta original).
      if (e.deRede) {
        agenciasForaDoAr.add(Ambiente.agenciaDe(id));
        if (contas.containsKey(id) && armazenamento != null) {
          return _enfileirar(id, valor, tipo, chave, operacao, talvezAplicada: e.talvezEnviado);
        }
        // Sem cache desta conta não dá para pôr na fila (falta o vetor). A chave
        // fica guardada: repetir a mesma operação não duplica.
        if (e.talvezEnviado) _chavesSemResposta[operacao] = chave;
        return Resultado(false, e.mensagem);
      }
      _chavesSemResposta.remove(operacao);
      return Resultado(false, e.mensagem);
    }
  }

  Future<Resultado> _enfileirar(int id, double valor, String tipo, String chave, String operacao,
      {bool talvezAplicada = false}) async {
    final conta = contas[id];
    if (conta == null || armazenamento == null) {
      return Resultado(false, 'Sem conexão com a agência ${Ambiente.agenciaDe(id)}, e a conta $id ainda não foi '
          'consultada neste aparelho. Abra a conta com conexão uma vez para poder usá-la offline.');
    }
    if (tipo == 'SAQUE' && valor > (saldoProvisorio(id) ?? 0) + 1e-9) {
      return Resultado(false, 'Saldo insuficiente considerando as operações pendentes '
          '(saldo provisório ${reaisTexto(saldoProvisorio(id) ?? 0)}).');
    }
    _chavesSemResposta.remove(operacao);
    final anteriores = pendenciasDa(id);
    // Por que foi para a fila (o texto da tela precisa dizer a verdade).
    final motivo = !online
        ? 'sem conexão'
        : anteriores.any((x) => x.bloqueia)
            ? 'aguardando sua decisão sobre a operação em conflito ou com erro desta conta'
            : anteriores.isNotEmpty
                ? 'aguardando a operação anterior desta conta'
                : 'a agência ${conta.agencia} não respondeu';
    final p = Pendencia(
      chave: chave,
      conta: id,
      tipo: tipo,
      valor: valor,
      // O vetor que o app tinha quando a pessoa fez a operação. Atrás de uma
      // pendência ainda na fila, é o vetor dela (encadeamento); atrás de um
      // conflito, é o do cache, que já mostra o estado real que a pessoa viu.
      vetorConhecido: anteriores.isNotEmpty && anteriores.last.ativa
          ? List.of(anteriores.last.vetorConhecido)
          : List.of(conta.vetorAtual),
      criadoEm: DateTime.now().toUtc().toIso8601String(),
      seq: ++_seq,
      talvezAplicada: talvezAplicada,
    );
    pendencias.add(p);
    await _salvar(p); // guardada antes de qualquer envio
    _avisar();
    final nome = tipo == 'DEPOSITO' ? 'Depósito' : 'Saque';
    return Resultado(
        true,
        '$nome de ${reaisTexto(valor)} guardado como pendente ($motivo). '
        'Saldo provisório: ${reaisTexto(saldoProvisorio(id)!)}. Será enviado sozinho, sem você precisar fazer nada.',
        pendente: true,
        chavePendencia: chave);
  }

  Future<Resultado> transferir(int origem, int destino, double valor) async {
    if (!online) {
      return const Resultado(false, 'Sem conexão: transferência precisa da agência no ar (não vai para a fila).',
          porFaltaDeConexao: true);
    }
    if (pendenciasDa(origem).isNotEmpty) {
      return Resultado(false, 'A conta $origem tem operações pendentes. Sincronize antes de transferir.');
    }
    final operacao = 'TRANSFERENCIA:$origem:$destino:${(valor * 100).round()}';
    final chave = _chavePara(operacao);
    try {
      final r = await _chamar(() => api.transferir(origem, destino, valor, chave: chave), escrita: true);
      _chavesSemResposta.remove(operacao);
      // A resposta traz a conta de origem com o vetor novo (decisão D29).
      if (r['contaOrigem'] is Map<String, dynamic>) _guardar(r['contaOrigem'] as Map<String, dynamic>);
      // Destino também é uma conta da pessoa (em qualquer agência): atualiza o
      // saldo dela, que o COMMIT acabou de mudar.
      if (contas.containsKey(destino)) {
        try {
          _guardar(await api.consultar(destino));
        } on ApiErro catch (_) {}
      }
      _avisar();
      // Sprint 4: 200 só vem com o COMMIT do 2PC (débito e crédito aplicados).
      final tx = r['txId'] is String ? ' (txId ${(r['txId'] as String).substring(0, 8)})' : '';
      return Resultado(true, '${r['mensagem'] ?? 'Transferência concluída.'}$tx');
    } on ApiErro catch (e) {
      if (e.talvezEnviado || e.resultadoIncerto) {
        // Sem resposta, ou resultado incerto: a próxima tentativa usa a MESMA
        // chave, para não virar uma segunda transferência.
        _chavesSemResposta[operacao] = chave;
      } else {
        _chavesSemResposta.remove(operacao);
      }
      return Resultado(false, e.mensagem);
    }
  }

  // --------------------------------------------------------- sincronização
  /// Envia a fila. Uma execução de cada vez: se outro gatilho chega no meio, ela
  /// roda de novo no fim, e quem pediu espera essa mesma execução terminar.
  Future<void> sincronizar() {
    if (_rodando) {
      _pedirDeNovo = true;
      return _execucao!;
    }
    _rodando = true;
    _execucao = () async {
      try {
        do {
          _pedirDeNovo = false;
          await _umaRodada();
        } while (_pedirDeNovo && !_descartado);
      } finally {
        _rodando = false;
        sincronizando = false;
        _avisar();
      }
    }();
    return _execucao!;
  }

  Future<void> _umaRodada() async {
    if (!online || _descartado || !sessao.logado) return;
    final contasNaFila = <int>[];
    for (final p in pendencias) {
      if (!contasNaFila.contains(p.conta)) contasNaFila.add(p.conta);
    }
    // Cada conta é independente: uma agência fora do ar não segura as outras.
    contas:
    for (final conta in contasNaFila) {
      for (final p in pendenciasDa(conta)) {
        if (_descartado) return;
        if (p.bloqueia) break; // espera a decisão da pessoa sobre esta conta
        if (!p.ativa) continue;
        sincronizando = true;
        p.estado = EstadoPendencia.sincronizando;
        await _salvar(p);
        _avisar();
        try {
          final r = await api.sincronizar(p.conta, p.tipo, p.valor, p.vetorConhecido, chave: p.chave);
          if (_descartado) return;
          agenciasForaDoAr.remove(Ambiente.agenciaDe(conta));
          // A agência aplicou (2xx). Primeiro o cache, depois tira da fila: assim o
          // saldo provisório nunca fica um instante sem a operação.
          List<int>? vetorNovo;
          try {
            _guardar(r);
            vetorNovo = (r['vetorAtual'] as List).cast<int>();
          } catch (_) {
            // resposta 2xx estranha: a operação foi aplicada; a próxima leitura corrige o cache
          }
          pendencias.remove(p);
          await armazenamento?.removerPendencia(p.chave);
          final agora = DateTime.now();
          ultimaSincronizacao = agora;
          final saldo = contas[conta]?.saldo;
          (_sincronizadas[conta] ??= []).insert(
              0,
              '${p.nome} de ${reaisTexto(p.valor)} sincronizado às ${_horaTexto(agora)}'
              '${saldo == null ? '' : ' · saldo confirmado ${reaisTexto(saldo)}'}.');
          if (_sincronizadas[conta]!.length > 3) _sincronizadas[conta]!.removeLast();
          // Encadeamento (D6): a próxima pendência desta conta parte do vetor
          // que a agência acabou de devolver.
          if (vetorNovo != null) {
            for (final prox in pendenciasDa(conta).where((x) => x.ativa)) {
              prox.vetorConhecido = vetorNovo;
              await _salvar(prox);
            }
          }
          _avisar();
        } on ApiErro catch (e) {
          if (_descartado) return;
          if (e.conflito) {
            final real = e.corpo?['contaAtual'];
            p
              ..estado = EstadoPendencia.conflito
              ..contaReal = real is Map<String, dynamic> ? real : null
              ..conflitoEm = DateTime.now().toIso8601String()
              ..mensagem = p.talvezAplicada
                  ? 'Conflito: a conta $conta mudou. ATENÇÃO: um envio anterior desta operação ficou sem '
                      'resposta e a agência pode já tê-la aplicado. Confira o saldo real antes de reaplicar.'
                  : 'Conflito: a conta $conta mudou enquanto o app estava sem conexão. '
                      'A operação não foi aplicada.';
            if (real is Map<String, dynamic>) _guardar(real);
            await _salvar(p);
            _avisar();
            break; // as próximas desta conta esperam a decisão
          }
          p.estado = EstadoPendencia.pendente;
          if (e.status == 401) {
            await _salvar(p);
            _expirou(); // a fila fica no Hive para depois do login
            return;
          }
          if (e.deRede || e.status == 409 || (e.status ?? 0) >= 500) {
            // Falha passageira: tenta de novo no próximo gatilho. As outras contas
            // (de outras agências) seguem nesta rodada.
            if (e.talvezEnviado) p.talvezAplicada = true;
            if (e.deRede) agenciasForaDoAr.add(Ambiente.agenciaDe(conta));
            await _salvar(p);
            _avisar();
            continue contas;
          }
          p
            ..estado = EstadoPendencia.erro
            ..mensagem = e.mensagem; // 422 (saldo insuficiente, desde o Sprint 4), 400, 403, 404
          await _salvar(p);
          _avisar();
          break;
        }
      }
    }
  }

  /// Botão "Sincronizar agora": envia e diz o que aconteceu.
  Future<String> sincronizarAgora() async {
    if (!online) return 'Sem conexão: as operações serão enviadas sozinhas quando a rede voltar.';
    await sincronizar();
    final ativas = pendentesAtivas;
    final bloqueadas = pendencias.where((p) => p.bloqueia).length;
    if (pendencias.isEmpty) return 'Tudo sincronizado.';
    return [
      if (bloqueadas > 0) '${plural(bloqueadas, 'operação precisa', 'operações precisam')} da sua decisão (abra a conta).',
      if (ativas > 0) '${plural(ativas, 'operação continua', 'operações continuam')} na fila: a agência não respondeu.',
    ].join(' ');
  }

  /// Conflito: a pessoa decidiu aplicar mesmo assim, sobre o estado real. É uma
  /// decisão nova, então vai com uma chave nova e o vetor que a agência devolveu.
  /// Toque duplo em Reaplicar não pode gerar duas operações (revisão da Fase 4).
  Future<void> reaplicar(String chave) async {
    final i = pendencias.indexWhere((x) => x.chave == chave);
    if (i < 0 || pendencias[i].estado != EstadoPendencia.conflito || !_decidindo.add(chave)) return;
    try {
      final p = pendencias[i];
      final real = p.contaReal ?? contas[p.conta]?.paraJson();
      final nova = _uuid.v4();
      p
        ..chave = nova
        ..estado = EstadoPendencia.pendente
        ..mensagem = null
        ..vetorConhecido = real == null ? p.vetorConhecido : (real['vetorAtual'] as List).cast<int>()
        ..contaReal = null
        ..conflitoEm = null
        ..talvezAplicada = false;
      // Grava a nova antes de apagar a antiga: se o app fechar no meio, a
      // operação não some (no pior caso aparecem as duas, e a antiga continua em
      // conflito, sem ser enviada).
      await _salvar(p);
      await armazenamento?.removerPendencia(chave);
      _avisar();
    } finally {
      _decidindo.remove(chave);
    }
    await sincronizar();
  }

  /// Descarta (conflito ou erro) ou cancela (ainda pendente) uma operação.
  Future<void> descartar(String chave) async {
    final i = pendencias.indexWhere((x) => x.chave == chave);
    if (i < 0 || !_decidindo.add(chave)) return;
    try {
      final p = pendencias[i];
      if (p.estado == EstadoPendencia.sincronizando) return; // já está sendo enviada
      pendencias.remove(p);
      await armazenamento?.removerPendencia(chave);
      if (pendenciasDa(p.conta).isEmpty && contasInexistentes.contains(p.conta)) {
        contas.remove(p.conta);
        contasInexistentes.remove(p.conta);
        await armazenamento?.removerConta(p.conta);
      }
      _avisar();
    } finally {
      _decidindo.remove(chave);
    }
    await sincronizar(); // as próximas desta conta podem seguir
  }
}
