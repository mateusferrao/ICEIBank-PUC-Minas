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

  /// Nome da caixa: letras minúsculas e dígitos ficam; qualquer outro caractere
  /// vira "_" + código, para dois usuários nunca caírem na mesma caixa.
  static String _nome(String prefixo, String usuario) => '${prefixo}_${usuario.runes.map((c) {
        final ch = String.fromCharCode(c);
        return RegExp(r'^[a-z0-9]$').hasMatch(ch) ? ch : '_${c.toRadixString(16)}';
      }).join()}';

  Future<void> abrir() async {
    if (_aberto) return;
    _cache = await Hive.openBox(_nome('cache', usuario));
    _fila = await Hive.openBox(_nome('fila', usuario));
    _aberto = true;
  }

  bool get aberto => _aberto;

  // -------------------------------------------------------------- cache
  /// Entradas ilegíveis são puladas (quem lê conta e avisa).
  Map<int, Map<String, dynamic>> lerContas() => {
        for (final k in _cache.keys)
          if (int.tryParse('$k') != null && _cache.get(k) is Map)
            int.parse('$k'): Map<String, dynamic>.from(_cache.get(k) as Map),
      };

  Future<void> guardarConta(int id, Map<String, dynamic> dados) => _cache.put('$id', dados);

  Future<void> removerConta(int id) => _cache.delete('$id');

  // --------------------------------------------------------------- fila
  /// Pendências em ordem de criação: pelo contador do app (`seq`), que não volta
  /// se o relógio do aparelho for atrasado; a hora só desempata entradas antigas.
  List<Map<String, dynamic>> lerFila() {
    final itens = [
      for (final k in _fila.keys)
        if (_fila.get(k) is Map) Map<String, dynamic>.from(_fila.get(k) as Map)
    ];
    int seq(Map m) => m['seq'] is int ? m['seq'] as int : 0;
    String criado(Map m) => m['criadoEm'] is String ? m['criadoEm'] as String : '';
    itens.sort((a, b) {
      final s = seq(a).compareTo(seq(b));
      return s != 0 ? s : criado(a).compareTo(criado(b));
    });
    return itens;
  }

  Future<void> guardarPendencia(Map<String, dynamic> p) => _fila.put(p['chave'], p);

  Future<void> removerPendencia(String chave) => _fila.delete(chave);
}
