// Peças de tela reaproveitadas (View).
import 'package:flutter/material.dart';

import '../state/contas.dart';

String reais(double v) => 'R\$ ${v.toStringAsFixed(2).replaceAll('.', ',')}';

String hora(DateTime t) =>
    '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}:${t.second.toString().padLeft(2, '0')}';

/// Mensagem de resultado visível na tela: sucesso em verde, erro em vermelho e
/// "guardado como pendente" em laranja com relógio (o dinheiro ainda não entrou).
class MensagemResultado extends StatelessWidget {
  final Resultado? resultado;
  final String identificador;
  const MensagemResultado(this.resultado, {super.key, required this.identificador});

  @override
  Widget build(BuildContext context) {
    final r = resultado;
    if (r == null) return const SizedBox.shrink();
    final cor = r.pendente
        ? Colors.deepOrange.shade800
        : r.ok
            ? Colors.green.shade800
            : Theme.of(context).colorScheme.error;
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
          Icon(r.pendente ? Icons.schedule : (r.ok ? Icons.check_circle : Icons.error), color: cor),
          const SizedBox(width: 8),
          Expanded(child: Text(r.mensagem, style: TextStyle(color: cor))),
        ]),
      ),
    );
  }
}

/// Lê um valor em reais digitado ("25", "25,50" ou "25.50"). Devolve o valor, ou
/// a mensagem do que está errado. Recusa NaN/infinito, mais de 2 casas decimais
/// e valores acima de R\$ 1 bilhão (o mesmo teto da agência).
({double? valor, String? erro}) validarValor(String texto, {bool permiteZero = false}) {
  final t = texto.trim();
  if (t.isEmpty) return (valor: null, erro: 'Informe o valor.');
  if (t.contains('.') && t.contains(',')) {
    return (valor: null, erro: 'Use só a vírgula para os centavos, sem separador de milhar (ex.: 1234,56).');
  }
  final normal = t.replaceAll(',', '.');
  if (!RegExp(r'^\d+(\.\d{1,2})?$').hasMatch(normal)) {
    return (valor: null, erro: 'Valor inválido: use números e no máximo 2 casas decimais (ex.: 25,50).');
  }
  final v = double.parse(normal);
  if (!v.isFinite || v > 1e9) return (valor: null, erro: 'Valor acima do limite de R\$ 1.000.000.000,00.');
  if (v <= 0 && !permiteZero) return (valor: null, erro: 'Informe um valor maior que zero.');
  return (valor: v, erro: null);
}
