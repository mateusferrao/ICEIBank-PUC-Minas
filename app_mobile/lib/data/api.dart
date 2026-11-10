// Acesso HTTP às 3 agências (Model, no MVC do app).
//
// Equivale ao api.js do frontend web: monta a URL, manda o Bearer, lê o JSON e
// transforma erro HTTP em exceção com a mensagem da agência. Há duas diferenças:
// 1. A agência é escolhida pelo número da conta (id % 3), não por um seletor de
//    "porta de entrada" (decisão D10).
// 2. Falha de rede é separada em dois casos (ApiErro.semConexao e
//    ApiErro.talvezEnviado), porque o modo offline (Parte F) precisa saber se a
//    operação pode ter chegado à agência.
import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../config/ambiente.dart';

class ApiErro implements Exception {
  /// Código HTTP, ou null quando a agência não respondeu.
  final int? status;
  final String mensagem;
  final Map<String, dynamic>? corpo;

  /// A requisição não chegou à agência (sem rede, conexão recusada).
  final bool semConexao;

  /// Deu timeout depois de enviar: a agência pode ter aplicado a operação.
  final bool talvezEnviado;

  ApiErro(this.mensagem, {this.status, this.corpo, this.semConexao = false, this.talvezEnviado = false});

  /// Erro de rede (não é resposta HTTP de erro).
  bool get deRede => semConexao || talvezEnviado;

  bool get conflito => status == 409 && corpo?['codigo'] == 'CONFLITO_VETOR';

  @override
  String toString() => mensagem;
}

class Api {
  final Ambiente ambiente;
  final http.Client _cliente;
  String? token;
  Duration timeout;

  Api(this.ambiente, {http.Client? cliente, this.timeout = const Duration(seconds: 5)})
      : _cliente = cliente ?? http.Client();

  Future<Map<String, dynamic>> _req(
    int agencia,
    String metodo,
    String caminho, {
    Map<String, dynamic>? corpo,
    String? chave,
    Duration? limite,
    bool autenticado = true,
  }) async {
    final cabecalhos = <String, String>{'Content-Type': 'application/json'};
    if (autenticado && token != null) cabecalhos['Authorization'] = 'Bearer $token';
    if (chave != null) cabecalhos['Idempotency-Key'] = chave;
    final req = http.Request(metodo, ambiente.url(agencia, caminho))..headers.addAll(cabecalhos);
    if (corpo != null) req.body = jsonEncode(corpo);

    http.Response resposta;
    try {
      final enviada = await _cliente.send(req).timeout(limite ?? timeout);
      resposta = await http.Response.fromStream(enviada).timeout(limite ?? timeout);
    } on TimeoutException {
      throw ApiErro('A agência $agencia não respondeu a tempo.', talvezEnviado: true);
    } on http.ClientException {
      throw ApiErro('Sem conexão com a agência $agencia.', semConexao: true);
    }

    Map<String, dynamic>? dados;
    try {
      final decodificado = jsonDecode(utf8.decode(resposta.bodyBytes));
      if (decodificado is Map<String, dynamic>) dados = decodificado;
    } catch (_) {
      // corpo vazio ou que não é JSON
    }
    if (resposta.statusCode >= 200 && resposta.statusCode < 300) return dados ?? {};
    throw ApiErro(_mensagemDeErro(resposta.statusCode, dados), status: resposta.statusCode, corpo: dados);
  }

  static String _mensagemDeErro(int status, Map<String, dynamic>? dados) {
    final detail = dados?['detail'];
    if (detail is String) return detail;
    if (dados?['mensagem'] is String) return dados!['mensagem'] as String;
    if (dados?['erro'] is String) return dados!['erro'] as String;
    if (status == 401) return 'Sessão expirada ou inválida. Faça login novamente.';
    return 'Erro $status da agência.';
  }

  // ---------------------------------------------------------------- rotas
  /// Login: tenta as 3 agências (o segredo do JWT é o mesmo nas três).
  Future<Map<String, dynamic>> login(String usuario, String senha) async {
    ApiErro? ultimo;
    for (var i = 0; i < Ambiente.numeroAgencias; i++) {
      try {
        return await _req(i, 'POST', '/auth/login',
            corpo: {'usuario': usuario, 'senha': senha}, autenticado: false);
      } on ApiErro catch (e) {
        if (!e.deRede) rethrow; // 401 (senha errada) não adianta tentar outra
        ultimo = e;
      }
    }
    throw ApiErro('Nenhuma agência respondeu. Confira a conexão e o endereço nas configurações.',
        semConexao: true, status: ultimo?.status);
  }

  Future<List<Map<String, dynamic>>> listarContas(int agencia) async {
    final r = await _req(agencia, 'GET', '/contas');
    return (r['contas'] as List).cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> criarConta(int id, double saldoInicial) =>
      _req(Ambiente.agenciaDe(id), 'POST', '/contas', corpo: {'id': id, 'saldoInicial': saldoInicial});

  Future<Map<String, dynamic>> consultar(int conta) => _req(Ambiente.agenciaDe(conta), 'GET', '/contas/$conta');

  Future<Map<String, dynamic>> depositar(int conta, double valor, {String? chave}) =>
      _req(Ambiente.agenciaDe(conta), 'POST', '/contas/$conta/depositar', corpo: {'valor': valor}, chave: chave);

  Future<Map<String, dynamic>> sacar(int conta, double valor, {String? chave}) =>
      _req(Ambiente.agenciaDe(conta), 'POST', '/contas/$conta/sacar', corpo: {'valor': valor}, chave: chave);

  Future<Map<String, dynamic>> transferir(int origem, int destino, double valor, {String? chave}) =>
      _req(Ambiente.agenciaDe(origem), 'POST', '/transferencias',
          corpo: {'idOrigem': origem, 'idDestino': destino, 'valor': valor}, chave: chave);

  Future<Map<String, dynamic>> sincronizar(int conta, String tipo, double valor, List<int> vetorConhecido,
          {String? chave}) =>
      _req(Ambiente.agenciaDe(conta), 'POST', '/contas/$conta/sincronizar',
          corpo: {'tipo': tipo, 'valor': valor, 'vetorConhecido': vetorConhecido}, chave: chave);

  /// GET /bully/lider (público), com timeout curto: é chamado a cada 3 s.
  Future<Map<String, dynamic>> lider(int agencia, {Duration limite = const Duration(milliseconds: 1500)}) =>
      _req(agencia, 'GET', '/bully/lider', limite: limite, autenticado: false);
}
