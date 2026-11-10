// Lista das contas do usuário nas 3 agências e criação de conta (View).
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../config/ambiente.dart';
import '../state/contas.dart';
import 'comum.dart';
import 'conta_page.dart';

class ContasPage extends StatefulWidget {
  const ContasPage({super.key});

  @override
  State<ContasPage> createState() => _ContasPageState();
}

class _ContasPageState extends State<ContasPage> {
  Resultado? _resultado;

  Future<void> _novaConta() async {
    final id = TextEditingController();
    final saldo = TextEditingController(text: '0');
    final criar = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Nova conta'),
        content: Column(mainAxisSize: MainAxisSize.min, children: [
          Semantics(
            identifier: 'nova-id',
            child: TextField(
              controller: id,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Número da conta (agência = número % 3)'),
            ),
          ),
          Semantics(
            identifier: 'nova-saldo',
            child: TextField(
              controller: saldo,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: const InputDecoration(labelText: 'Saldo inicial (R\$)'),
            ),
          ),
        ]),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          Semantics(
            identifier: 'nova-criar',
            child: FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Criar')),
          ),
        ],
      ),
    );
    // Controllers locais do diálogo: não descarto aqui porque o diálogo ainda
    // pode estar na animação de saída usando os campos.
    final textoId = id.text.trim();
    final textoSaldo = saldo.text;
    if (criar != true || !mounted) return;
    final numero = int.tryParse(textoId);
    final inicial = validarValor(textoSaldo, permiteZero: true);
    if (numero == null || numero < 0) {
      setState(() => _resultado = const Resultado(false, 'Informe um número de conta válido.'));
      return;
    }
    if (inicial.erro != null) {
      setState(() => _resultado = Resultado(false, 'Saldo inicial: ${inicial.erro}'));
      return;
    }
    final r = await context.read<ContasNotifier>().criar(numero, inicial.valor!);
    if (mounted) setState(() => _resultado = r);
  }

  @override
  Widget build(BuildContext context) {
    final contas = context.watch<ContasNotifier>();
    return RefreshIndicator(
      onRefresh: contas.carregar,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Row(children: [
            Text('Minhas contas', style: Theme.of(context).textTheme.titleLarge),
            const Spacer(),
            Semantics(
              identifier: 'contas-atualizar',
              child: IconButton(
                tooltip: 'Atualizar',
                icon: const Icon(Icons.refresh),
                onPressed: contas.carregando ? null : contas.carregar,
              ),
            ),
            Semantics(
              identifier: 'contas-nova',
              child: FilledButton.icon(
                  onPressed: () {
                    setState(() => _resultado = null);
                    _novaConta();
                  },
                  icon: const Icon(Icons.add),
                  label: const Text('Nova')),
            ),
          ]),
          if (contas.agenciasForaDoAr.isNotEmpty)
            Semantics(
              identifier: 'aviso-parcial',
              child: Card(
                color: Colors.amber.shade100,
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Text('Lista parcial: agência(s) ${contas.agenciasForaDoAr.join(', ')} não responderam.'),
                ),
              ),
            ),
          MensagemResultado(_resultado, identificador: 'contas-msg'),
          if (contas.lista.isEmpty && !contas.carregando)
            const Padding(padding: EdgeInsets.all(24), child: Text('Nenhuma conta ainda. Crie uma em "Nova".')),
          for (final c in contas.lista)
            // Key estável por conta: sem ela o Flutter reaproveita o item da lista
            // por posição e, no Flutter web, o identificador de semântica do item
            // reaproveitado não é atualizado (leitores de tela e o E2E veriam a
            // conta errada).
            Semantics(
              key: ValueKey('conta-${c.id}'),
              identifier: 'conta-${c.id}',
              child: Card(
                child: ListTile(
                  leading: CircleAvatar(child: Text('${c.agencia}')),
                  title: Text('Conta ${c.id}'),
                  subtitle: Text('Agência ${c.agencia} · vetor ${c.vetorAtual}'),
                  trailing: Text(reais(c.saldo), style: Theme.of(context).textTheme.titleMedium),
                  onTap: () => Navigator.of(context)
                      .push(MaterialPageRoute(builder: (_) => ContaPage(idConta: c.id))),
                ),
              ),
            ),
          if (contas.atualizadoEm != null)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text('Atualizado às ${hora(contas.atualizadoEm!)} · ${Ambiente.numeroAgencias} agências',
                  style: Theme.of(context).textTheme.bodySmall),
            ),
        ],
      ),
    );
  }
}
