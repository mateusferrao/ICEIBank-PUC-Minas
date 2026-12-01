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

  /// Não chegou resposta da agência (sem rede, conexão recusada, timeout).
  final bool semConexao;

  /// Era uma escrita e não houve resposta: a agência PODE ter aplicado a
  /// operação (a resposta pode ter se perdido no caminho). Não dá para saber, e
  /// na web nem dá para distinguir "não conectou" de "caiu no meio". Por isso o
  /// app reenvia sempre com a MESMA Idempotency-Key.
  final bool talvezEnviado;

  ApiErro(this.mensagem, {this.status, this.corpo, this.semConexao = false, this.talvezEnviado = false});

  /// Erro de rede (não é resposta HTTP de erro).
  bool get deRede => semConexao;

  bool get conflito => status == 409 && corpo?['codigo'] == 'CONFLITO_VETOR';

  /// Sprint 4: a transferência pode ter acontecido (ou ainda estar em votação).
  /// Só é resultado CERTO quando a agência responde 2xx, 400, 403, 404 ou 422; em
  /// qualquer outro caso (409, 5xx, 401, sem resposta) a próxima tentativa usa a
  /// MESMA Idempotency-Key, que é segura e devolve o resultado real. Um 503 "sem
  /// líder" logo depois de um resultado incerto não prova que nada aconteceu.
  bool get resultadoIncerto {
    final s = status;
    if (s == null) return true;
    return !(s == 400 || s == 403 || s == 404 || s == 422);
  }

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

  /// Faz a requisição. Nunca lança nada além de ApiErro: qualquer falha (rede,
  /// endereço inválido, resposta que não é JSON) vira uma mensagem para a tela.
  Future<Map<String, dynamic>> _req(
    int agencia,
    String metodo,
    String caminho, {
    Map<String, dynamic>? corpo,
    String? chave,
    Duration? limite,
    bool autenticado = true,
  }) async {
    final escrita = metodo != 'GET';
    final Uri uri;
    try {
      uri = ambiente.url(agencia, caminho);
    } on FormatException {
      throw ApiErro('Endereço das agências inválido ("${ambiente.host}"). Confira as configurações.',
          semConexao: true);
    }
    // Um prazo só, para conexão + resposta, e que CANCELA a requisição (com
    // .timeout() a conexão continuaria aberta e a agência ainda poderia
    // receber a operação muito depois).
    final prazo = limite ?? timeout;
    final cancelar = Completer<void>();
    final relogio = Timer(prazo, () {
      if (!cancelar.isCompleted) cancelar.complete();
    });
    final req = http.AbortableRequest(metodo, uri, abortTrigger: cancelar.future);
    if (autenticado && token != null) req.headers['Authorization'] = 'Bearer $token';
    if (chave != null) req.headers['Idempotency-Key'] = chave;
    if (corpo != null) {
      req.headers['Content-Type'] = 'application/json';
      try {
        req.body = jsonEncode(corpo);
      } on JsonUnsupportedObjectError {
        relogio.cancel();
        throw ApiErro('Valor inválido.');
      }
    }

    http.Response resposta;
    try {
      resposta = await () async {
        final enviada = await _cliente.send(req);
        return http.Response.fromStream(enviada);
      }()
          .timeout(prazo + const Duration(milliseconds: 200));
    } catch (_) {
      // RequestAbortedException (prazo), ClientException, SocketException,
      // TimeoutException: não houve resposta HTTP.
      throw _semResposta(agencia, escrita);
    } finally {
      relogio.cancel();
      if (!cancelar.isCompleted) cancelar.complete();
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

  static ApiErro _semResposta(int agencia, bool escrita) => escrita
      ? ApiErro(
          'Sem resposta da agência $agencia. A operação pode ter sido aplicada: confira o saldo. '
          'Repetir pelo app é seguro (vai com a mesma chave e não duplica).',
          semConexao: true,
          talvezEnviado: true)
      : ApiErro('Sem conexão com a agência $agencia.', semConexao: true);

  static String _mensagemDeErro(int status, Map<String, dynamic>? dados) {
    final detail = dados?['detail'];
    if (detail is String) return detail;
    if (dados?['mensagem'] is String) return dados!['mensagem'] as String;
    if (dados?['erro'] is String) return dados!['erro'] as String;
    if (status == 401) return 'Sessão expirada ou inválida. Faça login novamente.';
    return 'Erro $status da agência.';
  }

  static List<Map<String, dynamic>> _lista(Map<String, dynamic> r, String campo) {
    final v = r[campo];
    if (v is! List) throw ApiErro('Resposta inesperada da agência.');
    return v.whereType<Map<String, dynamic>>().toList();
  }

  // ---------------------------------------------------------------- rotas
  /// Login: tenta as 3 agências (o segredo do JWT é o mesmo nas três). Erro de
  /// rede ou 5xx passa para a próxima; 401 (senha errada) não adianta repetir.
  Future<Map<String, dynamic>> login(String usuario, String senha) async {
    for (var i = 0; i < Ambiente.numeroAgencias; i++) {
      try {
        return await _req(i, 'POST', '/auth/login',
            corpo: {'usuario': usuario, 'senha': senha}, autenticado: false, limite: const Duration(seconds: 3));
      } on ApiErro catch (e) {
        if (!e.deRede && (e.status ?? 0) < 500) rethrow;
      }
    }
    throw ApiErro('Nenhuma agência respondeu. Confira a conexão e o endereço nas configurações.',
        semConexao: true);
  }

  Future<List<Map<String, dynamic>>> listarContas(int agencia) async =>
      _lista(await _req(agencia, 'GET', '/contas'), 'contas');

  Future<Map<String, dynamic>> criarConta(int id, double saldoInicial) =>
      _req(Ambiente.agenciaDe(id), 'POST', '/contas', corpo: {'id': id, 'saldoInicial': saldoInicial});

  Future<Map<String, dynamic>> consultar(int conta) => _req(Ambiente.agenciaDe(conta), 'GET', '/contas/$conta');

  Future<Map<String, dynamic>> depositar(int conta, double valor, {String? chave}) =>
      _req(Ambiente.agenciaDe(conta), 'POST', '/contas/$conta/depositar', corpo: {'valor': valor}, chave: chave);

  Future<Map<String, dynamic>> sacar(int conta, double valor, {String? chave}) =>
      _req(Ambiente.agenciaDe(conta), 'POST', '/contas/$conta/sacar', corpo: {'valor': valor}, chave: chave);

  /// Sprint 4: a transferência é um 2PC coordenado pela líder e pode demorar mais
  /// (votos com prazo de 2 s e o encaminhamento até a líder, de até 15 s). Por isso
  /// o prazo daqui é maior que o das outras operações.
  static const prazoTransferencia = Duration(seconds: 20);

  Future<Map<String, dynamic>> transferir(int origem, int destino, double valor, {String? chave}) =>
      _req(Ambiente.agenciaDe(origem), 'POST', '/transferencias',
          corpo: {'idOrigem': origem, 'idDestino': destino, 'valor': valor}, chave: chave,
          limite: prazoTransferencia);

  Future<Map<String, dynamic>> sincronizar(int conta, String tipo, double valor, List<int> vetorConhecido,
          {String? chave}) =>
      _req(Ambiente.agenciaDe(conta), 'POST', '/contas/$conta/sincronizar',
          corpo: {'tipo': tipo, 'valor': valor, 'vetorConhecido': vetorConhecido}, chave: chave);

  /// Funcionalidade adicional (D23/D26): pede à agência líder que renuncie. Só o
  /// usuário com papel "operador" consegue (os outros recebem 403).
  Future<Map<String, dynamic>> renunciar(int agencia) => _req(agencia, 'POST', '/bully/renunciar');

  /// GET /bully/lider (público), com timeout curto: é chamado a cada 3 s.
  Future<Map<String, dynamic>> lider(int agencia, {Duration limite = const Duration(milliseconds: 1500)}) =>
      _req(agencia, 'GET', '/bully/lider', limite: limite, autenticado: false);
}
