// Sessão do usuário (Controller, no MVC do app).
//
// Guarda o token JWT e o usuário. Equivale ao Model.token do frontend web, mas
// persistido no armazenamento local (Hive) em vez do localStorage. Assim o app
// reabre já logado, inclusive sem rede, mostrando os dados em cache (decisão D14).
//
// Quando a agência responde 401 (token expirado), a sessão é marcada como
// expirada, mas o usuário é mantido: a tela de login já vem preenchida, e as
// operações pendentes do modo offline não se perdem.
import 'package:flutter/foundation.dart';
import 'package:hive_ce/hive.dart';

import '../config/ambiente.dart';
import '../data/api.dart';

class SessaoNotifier extends ChangeNotifier {
  final Api api;
  final Box _box;

  String? usuario;
  String? token;
  /// "cliente" ou "operador" (D26). Só o operador vê o botão de renúncia da líder.
  String papel = 'cliente';
  bool expirada = false;

  SessaoNotifier(this.api, this._box) {
    usuario = _box.get('usuario') as String?;
    token = _box.get('token') as String?;
    papel = (_box.get('papel') as String?) ?? 'cliente';
    api.token = token;
    final host = _box.get('host') as String?;
    if (host != null && host.isNotEmpty) api.ambiente.host = host;
    api.ambiente.offset = (_box.get('offset') as int?) ?? api.ambiente.offset;
  }

  bool get logado => token != null && !expirada;

  bool get operador => papel == 'operador';

  Future<void> entrar(String usuarioDigitado, String senha) async {
    final r = await api.login(usuarioDigitado.trim(), senha);
    token = r['token'] as String;
    usuario = r['usuario'] as String;
    papel = r['papel'] is String ? r['papel'] as String : 'cliente';
    expirada = false;
    api.token = token;
    await _box.putAll({'token': token, 'usuario': usuario, 'papel': papel});
    notifyListeners();
  }

  /// Por que expirou (para a tela de login dizer a verdade, revisão da Fase 4).
  bool operacaoRecusadaAoExpirar = false;
  int pendentesAoExpirar = 0;

  /// Chamado quando a agência responde 401. `operacaoRecusada`: foi uma escrita
  /// online que voltou 401 (ela não foi feita). `pendentes`: operações na fila,
  /// que continuam guardadas e saem depois do login.
  void marcarExpirada({bool operacaoRecusada = false, int pendentes = 0}) {
    if (expirada) return;
    expirada = true;
    operacaoRecusadaAoExpirar = operacaoRecusada;
    pendentesAoExpirar = pendentes;
    token = null;
    api.token = null;
    _box.delete('token');
    notifyListeners();
  }

  Future<void> sair() async {
    token = null;
    expirada = false;
    api.token = null;
    await _box.delete('token');
    notifyListeners();
  }

  Future<void> configurar(String host, int offset) async {
    api.ambiente
      ..host = host.trim().isEmpty ? Ambiente.hostPadrao() : host.trim()
      ..offset = offset;
    await _box.putAll({'host': api.ambiente.host, 'offset': offset});
    notifyListeners();
  }
}
