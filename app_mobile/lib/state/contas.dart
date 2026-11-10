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
  String? mensagem;
  Map<String, dynamic>? contaReal;

  Pendencia({
    required this.chave,
    required this.conta,
    required this.tipo,
    required this.valor,
    required this.vetorConhecido,
    required this.criadoEm,
    this.estado = EstadoPendencia.pendente,
    this.mensagem,
    this.contaReal,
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
        'mensagem': mensagem,
        'contaReal': contaReal,
      };

  factory Pendencia.deJson(Map<String, dynamic> j) => Pendencia(
        chave: j['chave'] as String,
        conta: j['conta'] as int,
        tipo: j['tipo'] as String,
        valor: (j['valor'] as num).toDouble(),
        vetorConhecido: (j['vetorConhecido'] as List).cast<int>(),
        criadoEm: j['criadoEm'] as String,
        estado: EstadoPendencia.values.byName(j['estado'] as String),
        mensagem: j['mensagem'] as String?,
        contaReal: j['contaReal'] == null ? null : Map<String, dynamic>.from(j['contaReal'] as Map),
      );
}

/// Resultado de uma operação, para a tela mostrar. `pendente` = guardada na fila.
class Resultado {
  final bool ok;
  final String mensagem;
  final bool pendente;
  const Resultado(this.ok, this.mensagem, {this.pendente = false});
}

String reaisTexto(double v) => 'R\$ ${v.toStringAsFixed(2).replaceAll('.', ',')}';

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
      for (final e in arm.lerContas().entries) {
        contas[e.key] = Conta.deJson(e.value);
      }
      for (final j in arm.lerFila()) {
        final p = Pendencia.deJson(j);
        // O app fechou no meio do envio: volta para pendente. É seguro, porque a
        // chave foi guardada antes de enviar e o reenvio não duplica.
        if (p.estado == EstadoPendencia.sincronizando) p.estado = EstadoPendencia.pendente;
        pendencias.add(p);
      }
    }
    final c = conectividade;
    if (c != null) {
      online = await c.temRede();
      _assinatura = c.mudancas.listen((temRede) {
        final voltou = temRede && !online;
        online = temRede;
        _avisar();
        if (voltou) {
          carregar();
          sincronizar();
        }
      });
    }
    _retry = Timer.periodic(intervaloRetry, (_) {
      if (pendencias.any((p) => p.ativa)) sincronizar();
    });
    _avisar();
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
  Future<T> _chamar<T>(Future<T> Function() f) async {
    try {
      return await f();
    } on ApiErro catch (e) {
      if (e.status == 401) sessao.marcarExpirada();
      rethrow;
    }
  }

  void _guardar(Map<String, dynamic> json) {
    final c = Conta.deJson({...json, 'atualizadoEm': null});
    contas[c.id] = c;
    armazenamento?.guardarConta(c.id, c.paraJson());
  }

  Future<void> _salvar(Pendencia p) async => armazenamento?.guardarPendencia(p.paraJson());

  Future<void> carregar() async {
    final minha = ++_carga; // se outra carga começar depois, esta não sobrescreve
    carregando = true;
    _avisar();
    final fora = <int>{};
    try {
      await Future.wait(List.generate(Ambiente.numeroAgencias, (i) async {
        try {
          final lista = await _chamar(() => api.listarContas(i));
          if (minha != _carga || _descartado) return;
          for (final sumiu in contas.values.where((c) => c.agencia == i && !lista.any((j) => j['id'] == c.id)).toList()) {
            contas.remove(sumiu.id);
            armazenamento?.removerConta(sumiu.id);
            for (final p in pendenciasDa(sumiu.id).where((p) => p.ativa)) {
              p
                ..estado = EstadoPendencia.erro
                ..mensagem = 'A conta ${sumiu.id} não existe mais na agência $i.';
              await _salvar(p);
            }
          }
          for (final j in lista) {
            _guardar(j);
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
    if (!online) return const Resultado(false, 'Sem conexão: criar conta precisa da agência no ar.');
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
    if (!online) return Resultado(false, _semRedeConsulta(id));
    try {
      _guardar(await _chamar(() => api.consultar(id)));
      _avisar();
      return Resultado(true, 'Saldo atualizado: ${reaisTexto(contas[id]!.saldo)}.');
    } on ApiErro catch (e) {
      if (e.deRede && contas.containsKey(id)) return Resultado(false, _semRedeConsulta(id));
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
      final r = await _chamar(() =>
          tipo == 'DEPOSITO' ? api.depositar(id, valor, chave: chave) : api.sacar(id, valor, chave: chave));
      _chavesSemResposta.remove(operacao);
      _guardar(r);
      _avisar();
      final nome = tipo == 'DEPOSITO' ? 'Depósito' : 'Saque';
      return Resultado(true, '$nome de ${reaisTexto(valor)} ok. Novo saldo da conta $id: ${reaisTexto(contas[id]!.saldo)}.');
    } on ApiErro catch (e) {
      // Sem conexão com a agência responsável: a operação não falha, vai para a
      // fila com a MESMA chave (se a agência chegou a aplicar, o reenvio não
      // duplica: ela devolve a resposta original).
      if (e.deRede) {
        if (contas.containsKey(id) && armazenamento != null) return _enfileirar(id, valor, tipo, chave, operacao);
        // Sem cache desta conta não dá para pôr na fila (falta o vetor). A chave
        // fica guardada: repetir a mesma operação não duplica.
        if (e.talvezEnviado) _chavesSemResposta[operacao] = chave;
        return Resultado(false, e.mensagem);
      }
      _chavesSemResposta.remove(operacao);
      return Resultado(false, e.mensagem);
    }
  }

  Future<Resultado> _enfileirar(int id, double valor, String tipo, String chave, String operacao) async {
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
    final p = Pendencia(
      chave: chave,
      conta: id,
      tipo: tipo,
      valor: valor,
      // O vetor que o app tinha quando a pessoa fez a operação.
      vetorConhecido: anteriores.isEmpty ? List.of(conta.vetorAtual) : List.of(anteriores.last.vetorConhecido),
      criadoEm: DateTime.now().toUtc().toIso8601String(),
    );
    pendencias.add(p);
    await _salvar(p); // guardada antes de qualquer envio
    _avisar();
    final nome = tipo == 'DEPOSITO' ? 'Depósito' : 'Saque';
    return Resultado(
        true,
        '$nome de ${reaisTexto(valor)} guardado como pendente (sem conexão com a agência ${conta.agencia}). '
        'Saldo provisório: ${reaisTexto(saldoProvisorio(id)!)}. Será enviado sozinho quando a conexão voltar.',
        pendente: true);
  }

  Future<Resultado> transferir(int origem, int destino, double valor) async {
    if (!online) {
      return const Resultado(false, 'Sem conexão: transferência precisa da agência no ar (não vai para a fila).');
    }
    if (pendenciasDa(origem).isNotEmpty) {
      return Resultado(false, 'A conta $origem tem operações pendentes. Sincronize antes de transferir.');
    }
    final operacao = 'TRANSFERENCIA:$origem:$destino:${(valor * 100).round()}';
    final chave = _chavePara(operacao);
    try {
      final r = await _chamar(() => api.transferir(origem, destino, valor, chave: chave));
      _chavesSemResposta.remove(operacao);
      // A resposta traz a conta de origem com o vetor novo (decisão D29).
      if (r['contaOrigem'] is Map<String, dynamic>) _guardar(r['contaOrigem'] as Map<String, dynamic>);
      final local = Ambiente.agenciaDe(origem) == Ambiente.agenciaDe(destino);
      if (local && contas.containsKey(destino)) {
        try {
          _guardar(await api.consultar(destino));
        } on ApiErro catch (_) {}
      }
      _avisar();
      if (local) return Resultado(true, '${r['mensagem']}');
      return Resultado(
          true,
          'Débito feito na conta $origem. O crédito vai pelo RabbitMQ para a agência ${Ambiente.agenciaDe(destino)}, '
          'que confere a conta $destino (se ela não existir, o valor fica retido: limitação conhecida do Sprint 2).');
    } on ApiErro catch (e) {
      if (e.talvezEnviado) {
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
          pendencias.remove(p);
          await armazenamento?.removerPendencia(p.chave);
          _guardar(r);
          ultimaSincronizacao = DateTime.now();
          // Encadeamento (D6): a próxima pendência desta conta parte do vetor
          // que a agência acabou de devolver.
          for (final prox in pendenciasDa(conta).where((x) => x.ativa)) {
            prox.vetorConhecido = (r['vetorAtual'] as List).cast<int>();
            await _salvar(prox);
          }
          _avisar();
        } on ApiErro catch (e) {
          if (_descartado) return;
          if (e.conflito) {
            final real = e.corpo?['contaAtual'];
            p
              ..estado = EstadoPendencia.conflito
              ..contaReal = real is Map<String, dynamic> ? real : null
              ..mensagem = 'Conflito: a conta $conta mudou enquanto o app estava sem conexão. '
                  'A operação não foi aplicada.';
            if (real is Map<String, dynamic>) _guardar(real);
            await _salvar(p);
            _avisar();
            break; // as próximas desta conta esperam a decisão
          }
          p.estado = EstadoPendencia.pendente;
          if (e.status == 401) {
            await _salvar(p);
            sessao.marcarExpirada(); // a fila fica no Hive para depois do login
            return;
          }
          if (e.deRede || e.status == 409 || (e.status ?? 0) >= 500) {
            await _salvar(p); // falha passageira: tenta de novo no próximo gatilho
            _avisar();
            return;
          }
          p
            ..estado = EstadoPendencia.erro
            ..mensagem = e.mensagem; // 400 (saldo insuficiente), 403, 404, 422
          await _salvar(p);
          _avisar();
          break;
        }
      }
    }
  }

  /// Conflito: a pessoa decidiu aplicar mesmo assim, sobre o estado real. É uma
  /// decisão nova, então vai com uma chave nova e o vetor que a agência devolveu.
  Future<void> reaplicar(String chave) async {
    final p = pendencias.firstWhere((x) => x.chave == chave);
    await armazenamento?.removerPendencia(p.chave);
    final real = p.contaReal ?? contas[p.conta]?.paraJson();
    p
      ..chave = _uuid.v4()
      ..estado = EstadoPendencia.pendente
      ..mensagem = null
      ..vetorConhecido = real == null ? p.vetorConhecido : (real['vetorAtual'] as List).cast<int>()
      ..contaReal = null;
    await _salvar(p);
    _avisar();
    await sincronizar();
  }

  /// Descarta (conflito ou erro) ou cancela (ainda pendente) uma operação.
  Future<void> descartar(String chave) async {
    final p = pendencias.firstWhere((x) => x.chave == chave);
    if (p.estado == EstadoPendencia.sincronizando) return; // já está sendo enviada
    pendencias.remove(p);
    await armazenamento?.removerPendencia(chave);
    _avisar();
    await sincronizar(); // as próximas desta conta podem seguir
  }
}
