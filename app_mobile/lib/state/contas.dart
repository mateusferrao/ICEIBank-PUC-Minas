// Contas do usuário e operações bancárias (Controller, no MVC do app).
//
// Equivale ao controller.js do frontend web, com duas diferenças:
// - a lista vem do GET /contas das 3 agências, juntada aqui (decisão D15); cada
//   agência só conhece a própria partição;
// - cada depósito ou saque leva uma Idempotency-Key gerada no "confirmar" (D22),
//   para que um reenvio depois de timeout não aplique a operação duas vezes.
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

  Conta({required this.id, required this.saldo, required this.vetorAtual, this.nomeAluno});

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

class ContasNotifier extends ChangeNotifier {
  final Api api;
  final SessaoNotifier sessao;
  final _uuid = const Uuid();

  final Map<int, Conta> contas = {};
  /// Agências que não responderam na última listagem (lista parcial).
  Set<int> agenciasForaDoAr = {};
  bool carregando = false;
  DateTime? atualizadoEm;

  ContasNotifier(this.api, this.sessao);

  List<Conta> get lista => contas.values.toList()..sort((a, b) => a.id.compareTo(b.id));

  String _formatar(double v) => 'R\$ ${v.toStringAsFixed(2).replaceAll('.', ',')}';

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
    carregando = true;
    notifyListeners();
    final fora = <int>{};
    await Future.wait(List.generate(Ambiente.numeroAgencias, (i) async {
      try {
        final lista = await _chamar(() => api.listarContas(i));
        contas.removeWhere((id, c) => c.agencia == i && !lista.any((j) => j['id'] == id));
        for (final j in lista) {
          _guardar(j);
        }
      } on ApiErro catch (e) {
        if (e.deRede) fora.add(i);
      }
    }));
    agenciasForaDoAr = fora;
    carregando = false;
    atualizadoEm = DateTime.now();
    notifyListeners();
  }

  Future<Resultado> criar(int id, double saldoInicial) async {
    try {
      final r = await _chamar(() => api.criarConta(id, saldoInicial));
      _guardar(r);
      notifyListeners();
      return Resultado(true, 'Conta $id criada na agência ${Ambiente.agenciaDe(id)} (saldo ${_formatar(saldoInicial)}).');
    } on ApiErro catch (e) {
      return Resultado(false, e.mensagem);
    }
  }

  Future<Resultado> consultar(int id) async {
    try {
      _guardar(await _chamar(() => api.consultar(id)));
      notifyListeners();
      return Resultado(true, 'Saldo atualizado: ${_formatar(contas[id]!.saldo)}.');
    } on ApiErro catch (e) {
      return Resultado(false, e.mensagem);
    }
  }

  Future<Resultado> depositar(int id, double valor) => _operar(id, valor, 'DEPOSITO');

  Future<Resultado> sacar(int id, double valor) => _operar(id, valor, 'SAQUE');

  Future<Resultado> _operar(int id, double valor, String tipo) async {
    final chave = _uuid.v4();
    try {
      final r = await _chamar(() =>
          tipo == 'DEPOSITO' ? api.depositar(id, valor, chave: chave) : api.sacar(id, valor, chave: chave));
      _guardar(r);
      notifyListeners();
      final nome = tipo == 'DEPOSITO' ? 'Depósito' : 'Saque';
      return Resultado(true, '$nome de ${_formatar(valor)} ok. Novo saldo da conta $id: ${_formatar(contas[id]!.saldo)}.');
    } on ApiErro catch (e) {
      return Resultado(false, e.mensagem);
    }
  }

  Future<Resultado> transferir(int origem, int destino, double valor) async {
    final chave = _uuid.v4();
    try {
      final r = await _chamar(() => api.transferir(origem, destino, valor, chave: chave));
      // A resposta traz a conta de origem com o vetor novo (decisão D29).
      if (r['contaOrigem'] is Map<String, dynamic>) _guardar(r['contaOrigem'] as Map<String, dynamic>);
      if (contas.containsKey(destino) && Ambiente.agenciaDe(destino) == Ambiente.agenciaDe(origem)) {
        try {
          _guardar(await api.consultar(destino));
        } on ApiErro catch (_) {}
      }
      notifyListeners();
      final local = Ambiente.agenciaDe(origem) == Ambiente.agenciaDe(destino);
      return Resultado(true, '${r['mensagem']} ${local ? '' : '(o crédito na agência ${Ambiente.agenciaDe(destino)} chega pelo RabbitMQ)'}'.trim());
    } on ApiErro catch (e) {
      return Resultado(false, e.mensagem);
    }
  }
}
