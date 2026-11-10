// Detecta se há rede (connectivity_plus). É um dos gatilhos da sincronização
// automática (Parte F, 10.1): quando a rede volta, a fila é enviada sozinha.
//
// Atenção: o connectivity_plus só diz se o aparelho tem uma interface de rede
// (Wi-Fi, dados), não se a agência responde. Por isso o app também considera
// "offline" uma agência que não responde, e tenta de novo periodicamente
// (decisão D13).
import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';

class Conectividade {
  final Connectivity _c = Connectivity();

  static bool _temRede(List<ConnectivityResult> r) => r.any((x) => x != ConnectivityResult.none);

  Future<bool> temRede() async {
    try {
      return _temRede(await _c.checkConnectivity());
    } catch (_) {
      return true; // sem o plugin, não bloqueia nada: a tentativa real decide
    }
  }

  Stream<bool> get mudancas => _c.onConnectivityChanged.map(_temRede).handleError((_) {});
}
