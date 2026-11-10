// Testes do modo offline-first (Parte F) contra uma agência falsa que se comporta
// como a real: vetor por conta, 409 com contaAtual, idempotência por chave.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive_ce/hive.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:iceibank_app/config/ambiente.dart';
import 'package:iceibank_app/data/api.dart';
import 'package:iceibank_app/data/armazenamento.dart';
import 'package:iceibank_app/state/conectividade.dart';
import 'package:iceibank_app/state/contas.dart';
import 'package:iceibank_app/state/sessao.dart';

class AgenciaFalsa {
  final Map<int, Map<String, dynamic>> contas = {};
  final Map<String, Map<String, dynamic>> chaves = {};
  int relogio = 0;
  bool noAr = true;
  bool tokenValido = true;
  int sincronizacoes = 0;

  Map<String, dynamic> _resp(int id) => {'id': id, 'saldo': contas[id]!['saldo'], 'vetorAtual': contas[id]!['vetor']};

  void criar(int id, double saldo) => contas[id] = {'saldo': saldo, 'vetor': [++relogio, 0, 0]};

  /// Mudança "por fora" (outro canal mexeu na conta).
  void depositarPorFora(int id, double v) {
    contas[id]!['saldo'] = (contas[id]!['saldo'] as double) + v;
    contas[id]!['vetor'] = [++relogio, 0, 0];
  }

  http.Response _json(int s, Object c) => http.Response(jsonEncode(c), s, headers: {'content-type': 'application/json'});

  Future<http.Response> responder(http.Request r) async {
    if (!noAr) throw http.ClientException('fora do ar', r.url);
    if (!tokenValido && r.url.path != '/bully/lider') return _json(401, {'detail': 'Token inválido ou expirado.'});
    final p = r.url.pathSegments;
    if (r.method == 'GET' && r.url.path == '/contas') {
      return _json(200, {'contas': [for (final id in contas.keys) _resp(id)]});
    }
    final id = int.parse(p[1]);
    if (!contas.containsKey(id)) return _json(404, {'detail': 'Conta não encontrada nesta agência.'});
    if (r.method == 'GET') return _json(200, _resp(id));
    final corpo = jsonDecode(r.body) as Map<String, dynamic>;
    final chave = r.headers['Idempotency-Key'];
    if (chave != null && chaves.containsKey(chave)) return _json(200, chaves[chave]!);
    final acao = p[2];
    String tipo = acao == 'depositar' ? 'DEPOSITO' : acao == 'sacar' ? 'SAQUE' : corpo['tipo'] as String;
    if (acao == 'sincronizar') {
      sincronizacoes++;
      if (jsonEncode(corpo['vetorConhecido']) != jsonEncode(contas[id]!['vetor'])) {
        return _json(409, {'codigo': 'CONFLITO_VETOR', 'erro': 'Conflito', 'vetorAtual': contas[id]!['vetor'],
            'contaAtual': _resp(id)});
      }
    }
    final valor = (corpo['valor'] as num).toDouble();
    final saldo = contas[id]!['saldo'] as double;
    if (tipo == 'SAQUE' && valor > saldo) return _json(400, {'detail': 'Saldo insuficiente.'});
    contas[id]!['saldo'] = tipo == 'DEPOSITO' ? saldo + valor : saldo - valor;
    contas[id]!['vetor'] = [++relogio, 0, 0];
    final resp = _resp(id);
    if (chave != null) chaves[chave] = resp;
    return _json(200, resp);
  }
}

class ConectividadeFalsa extends Conectividade {
  bool rede = true;
  final controle = StreamController<bool>.broadcast();
  @override
  Future<bool> temRede() async => rede;
  @override
  Stream<bool> get mudancas => controle.stream;
  void mudar(bool r) {
    rede = r;
    controle.add(r);
  }
}

void main() {
  setUpAll(() => Hive.init(Directory.systemTemp.createTempSync('iceibank-offline').path));

  late AgenciaFalsa ag;
  late ConectividadeFalsa rede;
  late Api api;
  late SessaoNotifier sessao;
  var n = 0;

  /// O aviso de rede chega por stream (assíncrono): espera ele ser entregue.
  Future<void> mudarRede(bool r) async {
    rede.mudar(r);
    await Future<void>.delayed(Duration.zero);
  }

  Future<ContasNotifier> novo({String usuario = 'ana'}) async {
    final c = ContasNotifier(api, sessao,
        armazenamento: Armazenamento('$usuario$n'), conectividade: rede, intervaloRetry: const Duration(hours: 1));
    await c.iniciar();
    return c;
  }

  setUp(() async {
    n++;
    ag = AgenciaFalsa()..criar(0, 100);
    rede = ConectividadeFalsa();
    // Só a agência 0 existe; as outras ficam "fora do ar" (lista parcial, sem erro).
    api = Api(Ambiente(host: 'h'),
        cliente: MockClient((r) => r.url.port == 4000 ? ag.responder(r) : throw http.ClientException('x', r.url)),
        timeout: const Duration(milliseconds: 300))
      ..token = 't';
    sessao = SessaoNotifier(api, await Hive.openBox('sessao-$n'))..token = 't';
    await Hive.box('sessao-$n').put('token', 't');
  });

  test('sem rede: depósito vira pendência com o vetor conhecido e o saldo provisório muda na hora', () async {
    final c = await novo();
    final vetor = c.contas[0]!.vetorAtual;
    await mudarRede(false);
    final r = await c.depositar(0, 25);
    expect(r.ok && r.pendente, true, reason: r.mensagem);
    expect(c.pendencias.single.vetorConhecido, vetor);
    expect(c.saldoProvisorio(0), 125);
    expect(c.contas[0]!.saldo, 100); // o saldo conhecido não muda até sincronizar
    expect(ag.contas[0]!['saldo'], 100); // nada chegou à agência
  });

  test('a rede volta: sincroniza sozinho e encadeia o vetor entre duas pendências', () async {
    final c = await novo();
    await mudarRede(false);
    await c.depositar(0, 10);
    await c.sacar(0, 5);
    await mudarRede(true); // gatilho: connectivity_plus avisa que a rede voltou
    await Future.delayed(const Duration(milliseconds: 200));
    expect(c.pendencias, isEmpty);
    expect(ag.contas[0]!['saldo'], 105);
    expect(c.contas[0]!.saldo, 105);
    expect(ag.sincronizacoes, 2); // as duas passaram sem conflito
  });

  test('agência fora do ar com rede ligada: vai para a fila e sai no retry', () async {
    final c = await novo();
    ag.noAr = false;
    expect((await c.depositar(0, 7)).pendente, true);
    await c.sincronizar();
    expect(c.pendencias.single.estado, EstadoPendencia.pendente);
    ag.noAr = true;
    await c.sincronizar(); // o que o timer periódico faz
    expect(c.pendencias, isEmpty);
    expect(ag.contas[0]!['saldo'], 107);
  });

  test('a fila sobrevive a fechar e abrir o app (Hive)', () async {
    var c = await novo();
    await mudarRede(false);
    await c.depositar(0, 3);
    c.dispose();
    rede = ConectividadeFalsa()..rede = false;
    c = ContasNotifier(api, sessao,
        armazenamento: Armazenamento('ana$n'), conectividade: rede, intervaloRetry: const Duration(hours: 1));
    await c.iniciar();
    expect(c.pendencias.single.valor, 3);
    expect(c.contas[0]!.saldo, 100); // cache também voltou
  });

  test('conflito (409): fica visível com o estado real; Reaplicar aplica sobre o saldo real', () async {
    final c = await novo();
    await mudarRede(false);
    await c.depositar(0, 10);
    ag.depositarPorFora(0, 50); // outro canal mexeu na conta
    await mudarRede(true);
    await c.sincronizar();
    final p = c.pendencias.single;
    expect(p.estado, EstadoPendencia.conflito);
    expect(p.contaReal!['saldo'], 150);
    expect(c.contas[0]!.saldo, 150); // o cache passou a mostrar o estado real
    expect(c.saldoProvisorio(0), 150); // conflito não entra no provisório
    await c.reaplicar(p.chave);
    expect(c.pendencias, isEmpty);
    expect(ag.contas[0]!['saldo'], 160);
  });

  test('conflito: Descartar remove sem aplicar', () async {
    final c = await novo();
    await mudarRede(false);
    await c.depositar(0, 10);
    ag.depositarPorFora(0, 1);
    await mudarRede(true);
    await c.sincronizar();
    await c.descartar(c.pendencias.single.chave);
    expect(c.pendencias, isEmpty);
    expect(ag.contas[0]!['saldo'], 101);
  });

  test('saque offline acima do saldo provisório é bloqueado', () async {
    final c = await novo();
    await mudarRede(false);
    await c.depositar(0, 10);
    final r = await c.sacar(0, 200);
    expect(r.ok, false);
    expect(r.mensagem, contains('provisório'));
    expect(c.pendencias.length, 1);
  });

  test('401 na sincronização: a fila fica guardada e a sessão pede login', () async {
    final c = await novo();
    await mudarRede(false);
    await c.depositar(0, 4);
    ag.tokenValido = false;
    await mudarRede(true);
    await c.sincronizar();
    expect(sessao.expirada, true);
    expect(c.pendencias.single.estado, EstadoPendencia.pendente);
    expect(Armazenamento('ana$n').aberto, false); // (outro objeto; a caixa continua no disco)
  });

  test('timeout no envio online: a operação vai para a fila com a MESMA chave e não duplica', () async {
    final c = await novo();
    var primeira = true;
    api = Api(Ambiente(host: 'h'), timeout: const Duration(milliseconds: 300), cliente: MockClient((r) async {
      if (r.url.port != 4000) throw http.ClientException('x', r.url);
      final resp = await ag.responder(r);
      if (primeira && r.url.path.endsWith('/depositar')) {
        primeira = false;
        throw http.ClientException('a resposta se perdeu', r.url); // a agência APLICOU
      }
      return resp;
    }))
      ..token = 't';
    final c2 = ContasNotifier(api, sessao,
        armazenamento: Armazenamento('ana$n'), conectividade: rede, intervaloRetry: const Duration(hours: 1));
    await c2.iniciar();
    expect((await c2.depositar(0, 20)).pendente, true);
    await c2.sincronizar();
    expect(c2.pendencias, isEmpty);
    expect(ag.contas[0]!['saldo'], 120); // aplicado uma vez só
    c.dispose();
  });

  test('saldo insuficiente na sincronização vira erro visível e pode ser removido', () async {
    final c = await novo();
    await mudarRede(false);
    await c.sacar(0, 90);
    ag.contas[0]!['saldo'] = 10.0; // saldo caiu por fora, mas o vetor é o mesmo (caso forjado)
    await mudarRede(true);
    await c.sincronizar();
    expect(c.pendencias.single.estado, EstadoPendencia.erro);
    expect(c.pendencias.single.mensagem, 'Saldo insuficiente.');
    await c.descartar(c.pendencias.single.chave);
    expect(c.pendencias, isEmpty);
  });

  test('outro usuário não vê o cache nem a fila de quem saiu', () async {
    final ana = await novo();
    await mudarRede(false);
    await ana.depositar(0, 1);
    ana.dispose();
    ag.noAr = false; // só o que estiver guardado no aparelho importa
    final bruno = ContasNotifier(api, sessao,
        armazenamento: Armazenamento('bruno$n'), conectividade: rede, intervaloRetry: const Duration(hours: 1));
    await bruno.iniciar();
    expect(bruno.pendencias, isEmpty);
    expect(bruno.contas, isEmpty);
  });
}
