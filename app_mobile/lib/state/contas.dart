// Contas do usuário e operações bancárias (Controller, no MVC do app).
//
// Equivale ao controller.js do frontend web, com três diferenças:
// - A lista vem do GET /contas das 3 agências, juntada aqui (decisão D15). Cada
//   agência só conhece a própria partição.
// - Cada operação leva uma Idempotency-Key. Se a agência não responde
//   (talvezEnviado), a chave fica guardada para aquela mesma operação, e repetir
//   (mesma conta, tipo e valor) usa a MESMA chave: se a primeira já tinha
//   entrado, a agência devolve a resposta original e não aplica duas vezes (D22).
// - Um ContasNotifier é criado por sessão (main.dart). Quando outra pessoa entra,
//   ela não vê nada de quem saiu.
import 'package:flutter/foundation.dart';
import 'package:uuid/uuid.dart';

import '../config/ambiente.dart';
import '../data/api.dart';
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
      );
}

/// Resultado de uma operação, para a tela mostrar (sucesso ou erro visível).
class Resultado {
  final bool ok;
  final String mensagem;
  const Resultado(this.ok, this.mensagem);
}

String reaisTexto(double v) => 'R\$ ${v.toStringAsFixed(2).replaceAll('.', ',')}';

class ContasNotifier extends ChangeNotifier {
  final Api api;
  final SessaoNotifier sessao;
  final _uuid = const Uuid();

  final Map<int, Conta> contas = {};
  /// Agências que não responderam na última listagem (lista parcial).
  Set<int> agenciasForaDoAr = {};
  bool carregando = false;
  DateTime? atualizadoEm;
  int _carga = 0;
  bool _descartado = false;

  /// Chave de idempotência de operações que ficaram sem resposta, por operação.
  final Map<String, String> _chavesSemResposta = {};

  ContasNotifier(this.api, this.sessao);

  List<Conta> get lista => contas.values.toList()..sort((a, b) => a.id.compareTo(b.id));

  void _avisar() {
    if (!_descartado) notifyListeners();
  }

  Future<T> _chamar<T>(Future<T> Function() f) async {
    try {
      return await f();
    } on ApiErro catch (e) {
      if (e.status == 401) sessao.marcarExpirada();
      rethrow;
    }
  }

  void _guardar(Map<String, dynamic> json) {
    final c = Conta.deJson(json);
    contas[c.id] = c;
  }

  Future<void> carregar() async {
    final minha = ++_carga; // se outra carga começar depois, esta não sobrescreve
    carregando = true;
    _avisar();
    final fora = <int>{};
    try {
      await Future.wait(List.generate(Ambiente.numeroAgencias, (i) async {
        try {
          final lista = await _chamar(() => api.listarContas(i));
          if (minha != _carga) return;
          contas.removeWhere((id, c) => c.agencia == i && !lista.any((j) => j['id'] == id));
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
        atualizadoEm = DateTime.now();
        _avisar();
      }
    }
  }

  Future<Resultado> criar(int id, double saldoInicial) async {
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
    try {
      _guardar(await _chamar(() => api.consultar(id)));
      _avisar();
      return Resultado(true, 'Saldo atualizado: ${reaisTexto(contas[id]!.saldo)}.');
    } on ApiErro catch (e) {
      return Resultado(false, e.mensagem);
    }
  }

  /// Chave para esta operação: a que ficou sem resposta, se houver, ou uma nova.
  String _chavePara(String operacao) => _chavesSemResposta[operacao] ?? _uuid.v4();

  Future<Resultado> depositar(int id, double valor) => _operar(id, valor, 'DEPOSITO');

  Future<Resultado> sacar(int id, double valor) => _operar(id, valor, 'SAQUE');

  Future<Resultado> _operar(int id, double valor, String tipo) async {
    final operacao = '$tipo:$id:${(valor * 100).round()}';
    final chave = _chavePara(operacao);
    try {
      final r = await _chamar(() =>
          tipo == 'DEPOSITO' ? api.depositar(id, valor, chave: chave) : api.sacar(id, valor, chave: chave));
      _chavesSemResposta.remove(operacao);
      _guardar(r);
      _avisar();
      final nome = tipo == 'DEPOSITO' ? 'Depósito' : 'Saque';
      return Resultado(true, '$nome de ${reaisTexto(valor)} ok. Novo saldo da conta $id: ${reaisTexto(contas[id]!.saldo)}.');
    } on ApiErro catch (e) {
      if (e.talvezEnviado) {
        _chavesSemResposta[operacao] = chave;
      } else {
        _chavesSemResposta.remove(operacao);
      }
      return Resultado(false, e.mensagem);
    }
  }

  Future<Resultado> transferir(int origem, int destino, double valor) async {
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

  @override
  void dispose() {
    _descartado = true;
    super.dispose();
  }
}
