// Testes da camada de dados e dos controllers, sem rede: as 3 agências são
// simuladas por um MockClient do pacote http.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive_ce/hive.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:iceibank_app/config/ambiente.dart';
import 'package:iceibank_app/data/api.dart';
import 'package:iceibank_app/state/contas.dart';
import 'package:iceibank_app/state/lideranca.dart';
import 'package:iceibank_app/state/sessao.dart';
import 'package:iceibank_app/ui/comum.dart';

/// Agências simuladas: porta -> função que responde (ou lança, para "fora do ar").
typedef Handler = FutureOr<http.Response> Function(http.Request r);

http.Response json(int status, Object corpo) =>
    http.Response(jsonEncode(corpo), status, headers: {'content-type': 'application/json; charset=utf-8'});

Api apiCom(Map<int, Handler> agencias, {Duration timeout = const Duration(milliseconds: 300)}) {
  final cliente = MockClient((r) async {
    final agencia = r.url.port - 4000;
    final h = agencias[agencia];
    if (h == null) throw http.ClientException('conexão recusada', r.url);
    return h(r);
  });
  return Api(Ambiente(host: 'localhost'), cliente: cliente, timeout: timeout);
}

void main() {
  late Box caixa;

  setUpAll(() async {
    Hive.init(Directory.systemTemp.createTempSync('iceibank-hive-teste').path);
  });
  setUp(() async {
    caixa = await Hive.openBox('sessao-${DateTime.now().microsecondsSinceEpoch}');
  });

  group('Api', () {
    test('validarHost recusa esquema, porta e espaços', () {
      expect(Ambiente.validarHost('10.0.2.2'), isNull);
      expect(Ambiente.validarHost(''), isNull);
      for (final ruim in ['http://10.0.2.2', '10.0.2.2:4000', '192.168.0.10/x', 'meu pc']) {
        expect(Ambiente.validarHost(ruim), isNotNull, reason: ruim);
      }
    });

    test('agência de cada conta é id % 3 e a porta é 4000 + offset + agência', () {
      final a = Ambiente(host: 'h', offset: 10);
      expect(Ambiente.agenciaDe(7), 1);
      expect(a.url(2, '/x').toString(), 'http://h:4012/x');
    });

    test('erro HTTP vira ApiErro com o detail da agência', () async {
      final api = apiCom({0: (_) => json(422, {'detail': 'Saldo insuficiente.'})});
      await expectLater(
          api.sacar(0, 10), throwsA(isA<ApiErro>().having((e) => e.mensagem, 'mensagem', 'Saldo insuficiente.')));
    });

    test('422 com detail em lista usa a mensagem de resumo', () async {
      final api = apiCom({0: (_) => json(422, {'detail': [{'msg': 'x'}], 'mensagem': 'Dados inválidos (valor).'})});
      await expectLater(api.depositar(0, 1), throwsA(isA<ApiErro>().having((e) => e.mensagem, 'm', 'Dados inválidos (valor).')));
    });

    test('sem resposta: leitura = semConexao; escrita = talvezEnviado (pode ter sido aplicada)', () async {
      final fora = apiCom({});
      await expectLater(fora.consultar(0),
          throwsA(isA<ApiErro>().having((e) => e.semConexao && !e.talvezEnviado, 'só sem conexão', true)));
      await expectLater(fora.depositar(0, 1), throwsA(isA<ApiErro>().having((e) => e.talvezEnviado, 'talvez', true)));
      final lenta = apiCom({0: (_) => Future.delayed(const Duration(seconds: 2), () => json(200, {}))});
      await expectLater(lenta.consultar(0), throwsA(isA<ApiErro>().having((e) => e.semConexao, 'semConexao', true)));
      await expectLater(lenta.sacar(0, 1), throwsA(isA<ApiErro>().having((e) => e.talvezEnviado, 'talvez', true)));
    });

    test('host inválido e resposta que não é JSON viram ApiErro (nunca outra exceção)', () async {
      final api = apiCom({0: (_) => http.Response('<html>', 200)})..ambiente.host = '[::1';
      await expectLater(api.consultar(0), throwsA(isA<ApiErro>()));
      final semJson = apiCom({0: (_) => http.Response('<html>', 200)});
      await expectLater(semJson.listarContas(0), throwsA(isA<ApiErro>()));
      expect(await semJson.consultar(0), <String, dynamic>{});
    });

    test('GET não manda Content-Type (evita preflight); POST manda', () async {
      final cabecalhos = <String, Map<String, String>>{};
      final api = apiCom({0: (r) {
        cabecalhos[r.method] = r.headers;
        return json(200, {'id': 0, 'saldo': 1.0, 'vetorAtual': [1, 0, 0]});
      }});
      await api.consultar(0);
      await api.depositar(0, 1);
      expect(cabecalhos['GET']!.containsKey('Content-Type'), false);
      expect(cabecalhos['POST']!['Content-Type'], startsWith('application/json'));
    });

    test('409 de conflito de vetor é reconhecido pelo codigo', () async {
      final api = apiCom({0: (_) => json(409, {'codigo': 'CONFLITO_VETOR', 'contaAtual': {}})});
      await expectLater(api.sincronizar(0, 'DEPOSITO', 1, [0, 0, 0]), throwsA(isA<ApiErro>().having((e) => e.conflito, 'c', true)));
    });

    test('Bearer e Idempotency-Key vão nos cabeçalhos', () async {
      late http.Request recebida;
      final api = apiCom({0: (r) {
        recebida = r;
        return json(200, {'id': 0, 'saldo': 1.0, 'vetorAtual': [1, 0, 0]});
      }})..token = 'tok';
      await api.depositar(0, 1, chave: 'k-1');
      expect(recebida.headers['Authorization'], 'Bearer tok');
      expect(recebida.headers['Idempotency-Key'], 'k-1');
    });

    test('login tenta a próxima agência se a primeira estiver fora do ar', () async {
      final api = apiCom({1: (_) => json(200, {'token': 't', 'usuario': 'ana'})});
      expect((await api.login('ana', 'x'))['token'], 't');
    });

    test('senha errada (401) não tenta outra agência', () async {
      var chamadas = 0;
      final api = apiCom({
        0: (_) {
          chamadas++;
          return json(401, {'detail': 'Usuário ou senha inválidos.'});
        },
        1: (_) => json(200, {'token': 't', 'usuario': 'ana'}),
      });
      await expectLater(api.login('ana', 'errada'), throwsA(isA<ApiErro>()));
      expect(chamadas, 1);
    });
  });

  group('ContasNotifier', () {
    test('junta as contas das 3 agências e avisa quando a lista é parcial', () async {
      final api = apiCom({
        0: (_) => json(200, {'contas': [{'id': 0, 'saldo': 10.0, 'vetorAtual': [1, 0, 0]}]}),
        1: (_) => json(200, {'contas': [{'id': 4, 'saldo': 5.0, 'vetorAtual': [0, 1, 0]}]}),
      });
      final contas = ContasNotifier(api, SessaoNotifier(api, caixa));
      await contas.carregar();
      expect(contas.lista.map((c) => c.id), [0, 4]);
      expect(contas.agenciasForaDoAr, {2});
    });

    test('401 numa operação marca a sessão como expirada e mostra a mensagem', () async {
      final api = apiCom({0: (_) => json(401, {'detail': 'Token inválido ou expirado.'})});
      final sessao = SessaoNotifier(api, caixa)..token = 'x';
      final contas = ContasNotifier(api, sessao);
      final r = await contas.depositar(0, 5);
      expect(r.ok, false);
      expect(r.mensagem, 'Token inválido ou expirado.');
      expect(sessao.expirada, true);
    });

    test('transferência (2PC) atualiza a conta de origem com o vetor da resposta', () async {
      final api = apiCom({0: (_) => json(200, {
            'mensagem': 'Transferência concluída (2PC: débito e crédito confirmados).',
            'txId': '0f1e2d3c-aaaa-bbbb-cccc-000000000000', 'resultado': 'COMMIT',
            'contaOrigem': {'id': 0, 'saldo': 70.0, 'vetorAtual': [5, 0, 0]},
          })});
      final contas = ContasNotifier(api, SessaoNotifier(api, caixa));
      final r = await contas.transferir(0, 1, 30);
      expect(r.ok, true);
      expect(contas.contas[0]!.vetorAtual, [5, 0, 0]);
      expect(r.mensagem, contains('2PC'));
      expect(r.mensagem, contains('0f1e2d3c'));
      expect(r.mensagem, isNot(contains('RabbitMQ')));
    });

    test('transferência abortada (422) mostra os motivos', () async {
      final api = apiCom({0: (_) => json(422, {
            'detail': 'Transferência não realizada: Saldo insuficiente.', 'resultado': 'ABORT',
            'motivos': ['Saldo insuficiente.'], 'txId': 'x'})});
      final r = await ContasNotifier(api, SessaoNotifier(api, caixa)).transferir(0, 1, 30);
      expect(r.ok, false);
      expect(r.mensagem, 'Transferência não realizada: Saldo insuficiente.');
    });

    test('503 RESULTADO_INCERTO e 409 EM_ANDAMENTO mantêm a MESMA chave na próxima tentativa', () async {
      final chaves = <String?>[];
      final respostas = [
        json(503, {'detail': 'A coordenadora não respondeu a tempo.', 'codigo': 'RESULTADO_INCERTO'}),
        json(409, {'detail': 'Ainda em votação.', 'codigo': 'EM_ANDAMENTO'}),
        json(200, {'mensagem': 'Transferência concluída (2PC).', 'txId': '12345678-x'}),
        json(503, {'detail': 'Sem líder.', 'codigo': 'SEM_LIDER'}),
        json(200, {'mensagem': 'ok', 'txId': '87654321-y'}),
        json(422, {'detail': 'Transferência não realizada: Saldo insuficiente.'}),
        json(200, {'mensagem': 'ok', 'txId': '11111111-z'}),
      ];
      final api = apiCom({0: (r) {
        chaves.add(r.headers['Idempotency-Key']);
        return respostas.removeAt(0);
      }});
      final contas = ContasNotifier(api, SessaoNotifier(api, caixa));
      expect((await contas.transferir(0, 1, 30)).ok, false);
      expect((await contas.transferir(0, 1, 30)).ok, false);
      expect((await contas.transferir(0, 1, 30)).ok, true);
      expect(chaves[0], chaves[1]);
      expect(chaves[1], chaves[2]);
      // depois do 200 a próxima é outra transferência: chave nova; e um 503
      // SEM_LIDER também guarda a chave (pode ter vindo depois de um incerto)
      expect((await contas.transferir(0, 1, 30)).ok, false);
      expect((await contas.transferir(0, 1, 30)).ok, true);
      expect(chaves[3], isNot(chaves[2]));
      expect(chaves[4], chaves[3]);
      // 422 (ABORT) é resultado certo: a chave é descartada
      expect((await contas.transferir(0, 1, 30)).ok, false);
      expect((await contas.transferir(0, 1, 30)).ok, true);
      expect(chaves[6], isNot(chaves[5]));
    });
  });

  group('validarValor', () {
    test('aceita 25, 25,50 e 25.5; recusa NaN, infinito, 3 casas, milhar e zero', () {
      expect(validarValor('25').valor, 25);
      expect(validarValor('25,50').valor, 25.5);
      expect(validarValor('25.5').valor, 25.5);
      for (final ruim in ['NaN', 'Infinity', '1,005', '1.234,56', '0', '-5', 'abc', '', '2000000000']) {
        expect(validarValor(ruim).erro, isNotNull, reason: ruim);
      }
      expect(validarValor('0', permiteZero: true).valor, 0);
    });
  });

  group('ContasNotifier (chave e sessão)', () {
    test('reenviar a mesma operação depois de ficar sem resposta usa a MESMA chave', () async {
      final chaves = <String?>[];
      var responder = false;
      final api = apiCom({0: (r) {
        chaves.add(r.headers['Idempotency-Key']);
        if (!responder) throw http.ClientException('caiu no meio', r.url);
        return json(200, {'id': 0, 'saldo': 125.0, 'vetorAtual': [3, 0, 0]});
      }});
      final contas = ContasNotifier(api, SessaoNotifier(api, caixa));
      final r1 = await contas.depositar(0, 25);
      expect(r1.ok, false);
      expect(r1.mensagem, contains('pode ter sido aplicada'));
      responder = true;
      expect((await contas.depositar(0, 25)).ok, true);
      expect(chaves[0], chaves[1]);
      expect((await contas.depositar(0, 25)).ok, true); // nova operação: nova chave
      expect(chaves[2], isNot(chaves[0]));
    });
  });

  group('LiderancaNotifier', () {
    Handler lider(int l, {int epoca = 3}) => (_) => json(200, {'liderAtual': l, 'epoca': epoca, 'emEleicao': false});

    test('as 3 concordam: líder 2, estável, fonte = primeira que respondeu', () async {
      final n = LiderancaNotifier(apiCom({0: lider(2), 1: lider(2), 2: lider(2)}));
      await n.atualizarAgora();
      expect(n.lider, 2);
      expect(n.fonte, 0);
      expect(n.divergencia, false);
      n.dispose();
    });

    test('se a agência da última consulta cai, usa a próxima (fallback)', () async {
      final agencias = <int, Handler>{0: lider(2), 1: lider(2), 2: lider(2)};
      final n = LiderancaNotifier(apiCom(agencias));
      await n.atualizarAgora();
      agencias.remove(0);
      await n.atualizarAgora();
      expect(n.fonte, 1);
      expect(n.lider, 2);
      n.dispose();
    });

    test('líder derrubada: mostra que ela não responde até as outras elegerem a 1', () async {
      final agencias = <int, Handler>{0: lider(2), 1: lider(2)};
      final n = LiderancaNotifier(apiCom(agencias));
      await n.atualizarAgora();
      expect(n.liderNaoResponde, true);
      agencias[0] = lider(1, epoca: 4);
      agencias[1] = lider(1, epoca: 4);
      await n.atualizarAgora();
      expect(n.lider, 1);
      expect(n.liderNaoResponde, false);
      expect(n.ultimaTroca, isNotNull);
      n.dispose();
    });

    test('agências discordando: divergência, e vale a época mais nova', () async {
      final n = LiderancaNotifier(apiCom({0: lider(2), 1: lider(1, epoca: 4)}));
      await n.atualizarAgora();
      expect(n.divergencia, true);
      expect(n.lider, 1);
      expect(n.fonte, 1);
      n.dispose();
    });

    test('a troca guarda a líder anterior e o momento em que a nova apareceu', () async {
      final agencias = <int, Handler>{0: lider(2), 1: lider(2)};
      final n = LiderancaNotifier(apiCom(agencias));
      await n.atualizarAgora();
      agencias[0] = (_) => json(200, {'liderAtual': null, 'epoca': 3, 'emEleicao': true});
      agencias[1] = (_) => json(200, {'liderAtual': null, 'epoca': 3, 'emEleicao': true});
      await n.atualizarAgora();
      expect(n.lider, 2); // ninguém sabe a líder: mantém a última conhecida
      expect(n.emEleicao, true);
      expect(n.ultimaTroca, isNull);
      agencias[0] = lider(1, epoca: 4);
      agencias[1] = lider(1, epoca: 4);
      await n.atualizarAgora();
      expect((n.liderAnterior, n.lider), (2, 1));
      expect(n.ultimaTroca, isNotNull);
      n.dispose();
    });

    test('resposta estranha de uma agência não para o painel', () async {
      final n = LiderancaNotifier(apiCom({0: (_) => json(200, {'liderAtual': 'dois'}), 1: lider(2)}));
      await n.atualizarAgora();
      expect(n.lider, 2);
      expect(n.consultas, 1);
      n.dispose();
    });

    test('nenhuma responde: mantém a última líder conhecida', () async {
      final agencias = <int, Handler>{0: lider(2)};
      final n = LiderancaNotifier(apiCom(agencias));
      await n.atualizarAgora();
      agencias.clear();
      await n.atualizarAgora();
      expect(n.nenhumaResponde, true);
      expect(n.lider, 2);
      n.dispose();
    });
  
    // ------------------------- funcionalidade adicional: renúncia (D23/D26)
    test('renúncia: manda POST /bully/renunciar à líder do painel e mostra quem recusa', () async {
      final pedidos = <String>[];
      var renunciou = false;
      Handler ag(int i) => (r) {
            if (r.method == 'POST') {
              pedidos.add('${r.url.port - 4000} ${r.url.path} ${r.headers['Authorization']}');
              renunciou = true;
              return json(200, {'mensagem': 'A agência 2 renunciou.'});
            }
            if (i == 2 && renunciou) {
              return json(200, {'liderAtual': 1, 'epoca': 4, 'recusandoLideranca': true, 'recusaRestanteSegundos': 12.4});
            }
            return json(200, {'liderAtual': renunciou ? 1 : 2, 'epoca': renunciou ? 4 : 3});
          };
      final api = apiCom({0: ag(0), 1: ag(1), 2: ag(2)})..token = 'tok-operador';
      final n = LiderancaNotifier(api);
      await n.atualizarAgora();
      final r = await n.renunciar();
      expect(r.ok, true);
      expect(pedidos, ['2 /bully/renunciar Bearer tok-operador']);
      expect(n.lider, 1);
      expect(n.visoes[2]!.recusando, true);
      expect(n.visoes[2]!.recusaRestante, 12.4);
      n.dispose();
    });

    test('renúncia recusada (403 de quem não é operador, 429 no cooldown) mostra o detail', () async {
      var status = 403;
      http.Response ag(http.Request r) => r.method == 'POST'
          ? json(status, {'detail': status == 403 ? 'Só um operador pode pedir a renúncia da líder.' : 'Tente de novo em 20 s.'})
          : json(200, {'liderAtual': 2, 'epoca': 3});
      final n = LiderancaNotifier(apiCom({0: ag, 1: ag, 2: ag}));
      await n.atualizarAgora();
      var r = await n.renunciar();
      expect((r.ok, r.status, r.mensagem), (false, 403, 'Só um operador pode pedir a renúncia da líder.'));
      status = 429;
      r = await n.renunciar();
      expect((r.ok, r.status), (false, 429));
      expect(r.mensagem, contains('20 s'));
      n.dispose();
    });
  });

  test('o papel vem do login e fica guardado na sessão (só o operador vê o botão)', () async {
    final api = apiCom({0: (_) => json(200, {'token': 't', 'usuario': 'operador', 'papel': 'operador'})});
    final s1 = SessaoNotifier(api, caixa);
    expect(s1.operador, false);
    await s1.entrar('operador', 'senha-operador');
    expect(s1.operador, true);
    expect(SessaoNotifier(api, caixa).operador, true); // reabrir o app
    final api2 = apiCom({0: (_) => json(200, {'token': 't', 'usuario': 'ana'})}); // agência antiga, sem "papel"
    final s2 = SessaoNotifier(api2, caixa);
    await s2.entrar('ana', 'senha-ana');
    expect(s2.operador, false);
  });
}
