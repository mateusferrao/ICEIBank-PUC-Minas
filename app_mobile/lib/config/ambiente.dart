// Onde ficam as agências e qual agência é dona de cada conta.
//
// Mesma regra de partição do backend (config.py): conta N pertence à agência
// N % 3, e a agência i escuta na porta 4000 + OFFSET + i.
//
// Host padrão:
// - no emulador Android, o "localhost" do PC é o endereço especial 10.0.2.2;
// - na web (testes de ponta a ponta) e no desktop, é localhost.
// A tela de configuração permite trocar o host (celular físico: IP do PC na rede).
import 'package:flutter/foundation.dart';

class Ambiente {
  static const int numeroAgencias = 3;
  static const int portaBase = 4000;

  String host;
  int offset;

  Ambiente({String? host, this.offset = 0}) : host = host ?? hostPadrao();

  static String hostPadrao() {
    const definido = String.fromEnvironment('HOST');
    if (definido.isNotEmpty) return definido;
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) return '10.0.2.2';
    return 'localhost';
  }

  static int agenciaDe(int conta) => conta % numeroAgencias;

  /// Valida o host digitado nas configurações: só o nome ou o IP, sem
  /// "http://" e sem porta (a porta vem do OFFSET). Devolve a mensagem de erro,
  /// ou null se estiver certo.
  static String? validarHost(String host) {
    final h = host.trim();
    if (h.isEmpty) return null; // vazio = padrão
    if (h.contains('://') || h.contains('/') || h.contains(' ') || h.contains(':')) {
      return 'Use só o nome ou o IP (sem http:// e sem porta). Ex.: 10.0.2.2 ou 192.168.0.10';
    }
    if (Uri.tryParse('http://$h:4000/') == null) return 'Endereço inválido.';
    return null;
  }

  int porta(int agencia) => portaBase + offset + agencia;

  Uri url(int agencia, String caminho) => Uri.parse('http://$host:${porta(agencia)}$caminho');
}
