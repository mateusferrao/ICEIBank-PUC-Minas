// Painel de liderança (Controller): quem é a líder agora, atualizado sozinho.
//
// Requisitos da Parte D (8.1):
// - consultar GET /bully/lider numa agência conhecida;
// - repetir periodicamente, sem a pessoa atualizar a tela;
// - se a agência consultada não responder, tentar outra das 3.
//
// Como foi feito (decisão D18):
// - a cada 3 s pergunta às 3 agências ao mesmo tempo, com timeout de 1,5 s cada;
// - a fonte da resposta é a agência que respondeu da última vez; se ela não
//   respondeu agora, vale a próxima, em ordem (esse é o fallback);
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
  const VisaoAgencia({this.lider, this.epoca, this.emEleicao = false});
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
  bool consultouAlgumaVez = false;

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

  bool get emEleicao => visoes.values.whereType<VisaoAgencia>().any((v) => v.emEleicao || v.lider == null);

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
    final respostas = await Future.wait(List.generate(Ambiente.numeroAgencias, (i) async {
      try {
        final r = await api.lider(i);
        return VisaoAgencia(
            lider: r['liderAtual'] as int?, epoca: r['epoca'] as int?, emEleicao: r['emEleicao'] == true);
      } on ApiErro catch (_) {
        return null;
      }
    }));
    if (_descartado) return;
    for (var i = 0; i < respostas.length; i++) {
      visoes[i] = respostas[i];
    }
    consultouAlgumaVez = true;
    // Fallback: primeiro a agência que respondeu da última vez, depois as outras.
    final ordem = [?fonte, ...List.generate(Ambiente.numeroAgencias, (i) => i)];
    final novaFonte = ordem.firstWhere((i) => visoes[i] != null, orElse: () => -1);
    if (novaFonte >= 0) {
      final v = visoes[novaFonte]!;
      if (v.lider != lider && lider != null) ultimaTroca = DateTime.now();
      fonte = novaFonte;
      lider = v.lider;
      epoca = v.epoca;
      atualizadoEm = DateTime.now();
    }
    notifyListeners();
    if (_ativo && !_descartado) {
      _timer?.cancel();
      _timer = Timer(intervalo, _consultar);
    }
  }

  @override
  void dispose() {
    _descartado = true;
    parar();
    super.dispose();
  }
}
