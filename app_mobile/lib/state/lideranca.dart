// Painel de liderança (Controller): quem é a líder agora, atualizado sozinho.
//
// Requisitos da Parte D (8.1):
// - consultar GET /bully/lider numa agência conhecida;
// - repetir periodicamente, sem a pessoa atualizar a tela;
// - se a agência consultada não responder, tentar outra das 3.
//
// Como foi feito (decisão D18):
// - a cada 3 s pergunta às 3 agências ao mesmo tempo, com timeout de 1,5 s cada;
// - vale a resposta com a MAIOR época de liderança (a mais nova); em empate, a
//   agência que foi a fonte da última vez, e depois as outras em ordem (esse é o
//   fallback: se a agência de antes não responde, a informação vem de outra);
// - consultar as 3 também dá a visão de cada uma ("Ag0: 2 · Ag1: 2 · Ag2: sem
//   resposta"), e assim o painel mostra quando elas discordam (pergunta 8.3-2);
// - a próxima consulta só é agendada depois que a atual termina (nunca duas ao
//   mesmo tempo);
// - com o app em segundo plano o polling pausa, para economizar bateria e rede.
import 'dart:async';

import 'package:flutter/widgets.dart';

import '../config/ambiente.dart';
import '../data/api.dart';

class VisaoAgencia {
  final int? lider;
  final int? epoca;
  final bool emEleicao;
  /// Funcionalidade adicional (D23): esta agência renunciou e recusa a liderança
  /// por mais `recusaRestante` segundos.
  final bool recusando;
  final double? recusaRestante;
  /// Prazo de uma renúncia nesta agência (BULLY_RENUNCIA_S), para o diálogo dizer o número.
  final double? prazoRenuncia;
  const VisaoAgencia(
      {this.lider, this.epoca, this.emEleicao = false, this.recusando = false, this.recusaRestante, this.prazoRenuncia});
}

class LiderancaNotifier extends ChangeNotifier with WidgetsBindingObserver {
  final Api api;
  final Duration intervalo;

  /// Visão de cada agência na última consulta (null = não respondeu).
  final Map<int, VisaoAgencia?> visoes = {for (var i = 0; i < Ambiente.numeroAgencias; i++) i: null};
  int? lider;
  int? epoca;
  int? fonte;
  DateTime? atualizadoEm;
  DateTime? ultimaTroca;
  int? liderAnterior;
  bool consultouAlgumaVez = false;
  /// Quantas consultas automáticas já foram feitas (mostrado no painel: prova
  /// que ele atualiza sozinho).
  int consultas = 0;
  int _sequencia = 0;

  Timer? _timer;
  bool _ativo = false;
  bool _descartado = false;
  bool _observando = false;

  LiderancaNotifier(this.api, {this.intervalo = const Duration(seconds: 3)});

  bool get nenhumaResponde => consultouAlgumaVez && visoes.values.every((v) => v == null);

  /// Duas agências que responderam apontam líderes diferentes.
  bool get divergencia =>
      visoes.values.whereType<VisaoAgencia>().map((v) => v.lider).where((l) => l != null).toSet().length > 1;

  /// A líder informada não respondeu à consulta: as outras ainda não perceberam a
  /// queda (o heartbeat delas roda a cada 3 s).
  bool get liderNaoResponde => lider != null && visoes[lider] == null;

  /// Alguma agência que respondeu está em eleição (ou esperando o COORDENADOR). Uma
  /// agência que renunciou e ainda não soube quem assumiu não conta como eleição.
  bool get emEleicao =>
      visoes.values.whereType<VisaoAgencia>().any((v) => v.emEleicao || (v.lider == null && !v.recusando));

  /// Agência que renunciou e ainda recusa a liderança (null = nenhuma).
  int? get emRenuncia {
    for (final e in visoes.entries) {
      if (e.value?.recusando == true) return e.key;
    }
    return null;
  }

  /// Quantas agências não responderam na última consulta.
  int get foraDoAr => visoes.values.where((v) => v == null).length;

  void iniciar() {
    if (_ativo || _descartado) return;
    _ativo = true;
    WidgetsBinding.instance.addObserver(this);
    _observando = true;
    _consultar();
  }

  void parar() {
    _ativo = false;
    _timer?.cancel();
    if (_observando) {
      WidgetsBinding.instance.removeObserver(this);
      _observando = false;
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      if (!_ativo) {
        _ativo = true;
        _consultar();
      }
    } else if (state == AppLifecycleState.paused || state == AppLifecycleState.hidden) {
      _ativo = false;
      _timer?.cancel();
    }
  }

  Future<void> atualizarAgora() async {
    _timer?.cancel();
    await _consultar();
  }

  Future<void> _consultar() async {
    final minha = ++_sequencia;
    try {
      final respostas = await Future.wait(List.generate(Ambiente.numeroAgencias, (i) async {
        try {
          final r = await api.lider(i);
          final l = r['liderAtual'];
          final e = r['epoca'];
          final resta = r['recusaRestanteSegundos'];
          final prazo = r['prazoRenunciaSegundos'];
          return VisaoAgencia(
              lider: l is int ? l : null,
              epoca: e is int ? e : null,
              emEleicao: r['emEleicao'] == true,
              recusando: r['recusandoLideranca'] == true,
              recusaRestante: resta is num ? resta.toDouble() : null,
              prazoRenuncia: prazo is num ? prazo.toDouble() : null);
        } catch (_) {
          return null; // qualquer falha numa agência conta como "sem resposta"
        }
      }));
      if (_descartado || minha != _sequencia) return; // chegou depois de uma consulta mais nova
      for (var i = 0; i < respostas.length; i++) {
        visoes[i] = respostas[i];
      }
      consultouAlgumaVez = true;
      consultas++;
      _escolherLider();
      notifyListeners();
    } finally {
      if (_ativo && !_descartado && minha == _sequencia) {
        _timer?.cancel();
        _timer = Timer(intervalo, _consultar);
      }
    }
  }

  /// Vale a visão com líder conhecida e a maior época; em empate, a fonte de
  /// antes e depois a menor agência (fallback).
  void _escolherLider() {
    final ordem = [?fonte, ...List.generate(Ambiente.numeroAgencias, (i) => i)];
    int? escolhida;
    for (final i in ordem) {
      final v = visoes[i];
      if (v == null || v.lider == null) continue;
      final atual = escolhida == null ? null : visoes[escolhida]!;
      if (atual == null || (v.epoca ?? -1) > (atual.epoca ?? -1)) escolhida = i;
    }
    if (escolhida == null) return; // ninguém respondeu com líder: mantém a última conhecida
    final v = visoes[escolhida]!;
    if (lider != null && v.lider != lider) {
      liderAnterior = lider;
      ultimaTroca = DateTime.now();
    }
    fonte = escolhida;
    lider = v.lider;
    epoca = v.epoca;
    atualizadoEm = DateTime.now();
  }

  /// Pede a renúncia à líder que o painel mostra. Devolve (ok, mensagem, status).
  Future<({bool ok, String mensagem, int? status})> renunciar() async {
    final alvo = lider;
    if (alvo == null) return (ok: false, mensagem: 'Nenhuma líder conhecida agora.', status: null);
    try {
      final r = await api.renunciar(alvo);
      await atualizarAgora();
      return (ok: true, mensagem: '${r['mensagem'] ?? 'A agência $alvo renunciou.'}', status: 200);
    } on ApiErro catch (e) {
      final msg = e.deRede
          ? 'Sem resposta da agência $alvo. Veja no painel se a liderança mudou antes de pedir de novo.'
          : e.mensagem;
      return (ok: false, mensagem: msg, status: e.status);
    }
  }

  @override
  void dispose() {
    _descartado = true;
    parar();
    super.dispose();
  }
}
