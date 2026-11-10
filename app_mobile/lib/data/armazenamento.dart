// Armazenamento local do modo offline-first (Parte F), separado por usuário.
//
// Duas caixas do Hive (hive_ce, decisão D9) por usuário:
// - cache_<usuario>: a última cópia conhecida de cada conta (saldo, vetorAtual e
//   a hora em que foi lida). A tela de saldo funciona sem conexão com ela.
// - fila_<usuario>: as operações feitas sem conexão, esperando sincronização.
//
// Tudo é guardado como Map/JSON simples, sem gerar código (sem adapters).
import 'package:hive_ce/hive.dart';

class Armazenamento {
  final String usuario;
  late final Box _cache;
  late final Box _fila;
  bool _aberto = false;

  Armazenamento(this.usuario);

  static String _nome(String prefixo, String usuario) =>
      '${prefixo}_${usuario.toLowerCase().replaceAll(RegExp(r'[^a-z0-9_]'), '_')}';

  Future<void> abrir() async {
    if (_aberto) return;
    _cache = await Hive.openBox(_nome('cache', usuario));
    _fila = await Hive.openBox(_nome('fila', usuario));
    _aberto = true;
  }

  bool get aberto => _aberto;

  // -------------------------------------------------------------- cache
  Map<int, Map<String, dynamic>> lerContas() => {
        for (final k in _cache.keys)
          int.parse('$k'): Map<String, dynamic>.from(_cache.get(k) as Map),
      };

  Future<void> guardarConta(int id, Map<String, dynamic> dados) => _cache.put('$id', dados);

  Future<void> removerConta(int id) => _cache.delete('$id');

  // --------------------------------------------------------------- fila
  /// Pendências em ordem de criação.
  List<Map<String, dynamic>> lerFila() {
    final itens = [for (final k in _fila.keys) Map<String, dynamic>.from(_fila.get(k) as Map)];
    itens.sort((a, b) => (a['criadoEm'] as String).compareTo(b['criadoEm'] as String));
    return itens;
  }

  Future<void> guardarPendencia(Map<String, dynamic> p) => _fila.put(p['chave'], p);

  Future<void> removerPendencia(String chave) => _fila.delete(chave);
}
