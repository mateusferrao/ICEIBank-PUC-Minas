// Peças de tela reaproveitadas (View).
import 'package:flutter/material.dart';

import '../state/contas.dart';

String reais(double v) => 'R\$ ${v.toStringAsFixed(2).replaceAll('.', ',')}';

String hora(DateTime t) =>
    '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}:${t.second.toString().padLeft(2, '0')}';

/// Mensagem de resultado visível na tela (sucesso em verde, erro em vermelho).
class MensagemResultado extends StatelessWidget {
  final Resultado? resultado;
  final String identificador;
  const MensagemResultado(this.resultado, {super.key, required this.identificador});

  @override
  Widget build(BuildContext context) {
    final r = resultado;
    if (r == null) return const SizedBox.shrink();
    final cor = r.ok ? Colors.green.shade800 : Theme.of(context).colorScheme.error;
    return Semantics(
      identifier: identificador,
      liveRegion: true,
      child: Container(
        width: double.infinity,
        margin: const EdgeInsets.symmetric(vertical: 8),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: cor.withValues(alpha: 0.08),
          border: Border.all(color: cor),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Row(children: [
          Icon(r.ok ? Icons.check_circle : Icons.error, color: cor),
          const SizedBox(width: 8),
          Expanded(child: Text(r.mensagem, style: TextStyle(color: cor))),
        ]),
      ),
    );
  }
}

double? lerValor(String texto) {
  final v = double.tryParse(texto.trim().replaceAll(',', '.'));
  return (v == null || v <= 0) ? null : v;
}
