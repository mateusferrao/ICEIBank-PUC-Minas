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
    test('agência de cada conta é id % 3 e a porta é 4000 + offset + agência', () {
      final a = Ambiente(host: 'h', offset: 10);
      expect(Ambiente.agenciaDe(7), 1);
      expect(a.url(2, '/x').toString(), 'http://h:4012/x');
    });

    test('erro HTTP vira ApiErro com o detail da agência', () async {
      final api = apiCom({0: (_) => json(400, {'detail': 'Saldo insuficiente.'})});
      await expectLater(
          api.sacar(0, 10), throwsA(isA<ApiErro>().having((e) => e.mensagem, 'mensagem', 'Saldo insuficiente.')));
    });

    test('422 com detail em lista usa a mensagem de resumo', () async {
      final api = apiCom({0: (_) => json(422, {'detail': [{'msg': 'x'}], 'mensagem': 'Dados inválidos (valor).'})});
      await expectLater(api.depositar(0, 1), throwsA(isA<ApiErro>().having((e) => e.mensagem, 'm', 'Dados inválidos (valor).')));
    });

    test('agência fora do ar = semConexao; resposta lenta = talvezEnviado', () async {
      final fora = apiCom({});
      await expectLater(fora.consultar(0), throwsA(isA<ApiErro>().having((e) => e.semConexao, 'semConexao', true)));
      final lenta = apiCom({0: (_) => Future.delayed(const Duration(seconds: 2), () => json(200, {}))});
      await expectLater(lenta.consultar(0), throwsA(isA<ApiErro>().having((e) => e.talvezEnviado, 'talvez', true)));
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

    test('transferência atualiza a conta de origem com o vetor da resposta', () async {
      final api = apiCom({0: (_) => json(200, {
            'mensagem': 'Transferência publicada para a agência de destino (entrega assíncrona).',
            'contaOrigem': {'id': 0, 'saldo': 70.0, 'vetorAtual': [5, 0, 0]},
          })});
      final contas = ContasNotifier(api, SessaoNotifier(api, caixa));
      final r = await contas.transferir(0, 1, 30);
      expect(r.ok, true);
      expect(contas.contas[0]!.vetorAtual, [5, 0, 0]);
      expect(r.mensagem, contains('RabbitMQ'));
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

    test('agências discordando por um instante: divergência', () async {
      final n = LiderancaNotifier(apiCom({0: lider(2), 1: lider(1, epoca: 4)}));
      await n.atualizarAgora();
      expect(n.divergencia, true);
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
  });
}
