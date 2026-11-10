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
          if (contas.semConexao)
            Semantics(
              identifier: 'banner-offline',
              liveRegion: true,
              child: Card(
                color: Colors.blueGrey.shade100,
                child: ListTile(
                  leading: const Icon(Icons.cloud_off),
                  title: Text(contas.online ? 'Nenhuma agência respondeu' : 'Sem conexão'),
                  subtitle: Text(contas.atualizadoEm == null
                      ? 'Mostrando o último dado guardado neste aparelho.'
                      : 'Mostrando o último dado conhecido (lido às ${hora(contas.atualizadoEm!)}). '
                          'Depósitos e saques ficam pendentes e são enviados sozinhos.'),
                ),
              ),
            ),
          if (contas.pendencias.isNotEmpty)
            Semantics(
              identifier: 'banner-pendentes',
              liveRegion: true,
              child: Card(
                color: Colors.orange.shade50,
                child: ListTile(
                  leading: Icon(contas.sincronizando ? Icons.sync : Icons.schedule),
                  title: Text('${plural(contas.pendencias.length, 'operação pendente', 'operações pendentes')}'
                      '${contas.sincronizando ? ' · sincronizando...' : ''}'),
                  subtitle: Text(contas.pendencias.any((p) => p.bloqueia)
                      ? 'Há operação em conflito ou com erro: abra a conta para decidir.'
                      : 'Serão enviadas sozinhas quando a conexão com a agência voltar.'),
                  trailing: Semantics(
                    identifier: 'sincronizar-agora',
                    child: IconButton(
                        tooltip: 'Sincronizar agora',
                        icon: const Icon(Icons.sync),
                        onPressed: () async {
                          final msg = await contas.sincronizarAgora();
                          if (mounted) setState(() => _resultado = Resultado(contas.pendencias.isEmpty, msg));
                        }),
                  ),
                ),
              ),
            ),
          if (contas.agenciasForaDoAr.isNotEmpty && !contas.semConexao)
            Semantics(
              identifier: 'aviso-parcial',
              child: Card(
                color: Colors.amber.shade100,
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Text('${contas.agenciasForaDoAr.length == 1 ? 'A agência' : 'As agências'} '
                      '${contas.agenciasForaDoAr.join(', ')} não '
                      '${contas.agenciasForaDoAr.length == 1 ? 'respondeu' : 'responderam'}: as contas de lá mostram o '
                      'último dado guardado, e depósitos e saques nelas ficam pendentes.'),
                ),
              ),
            ),
          if (contas.entradasIlegiveis > 0)
            Card(
              color: Colors.amber.shade100,
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Text('${plural(contas.entradasIlegiveis, 'registro guardado', 'registros guardados')} neste '
                    'aparelho não puderam ser lidos e foram deixados de lado.'),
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
                  subtitle: Text('Agência ${c.agencia} · vetor ${c.vetorAtual}'
                      '${contas.pendenciasDa(c.id).isEmpty ? '' : ' · ${plural(contas.pendenciasDa(c.id).length, 'pendente', 'pendentes')}'}'
                      '${contas.pendenciasDa(c.id).any((p) => p.bloqueia) ? ' · CONFLITO/ERRO: abra para decidir' : ''}'
                      '${contas.contasInexistentes.contains(c.id) ? ' · não existe mais na agência' : ''}'),
                  // O número grande é sempre o saldo confirmado pela agência (o
                  // mesmo da tela da conta); o provisório vem embaixo, em laranja.
                  trailing: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(reais(c.saldo), style: Theme.of(context).textTheme.titleMedium),
                      if (contas.pendenciasDa(c.id).any((p) => p.ativa))
                        Text('provisório ${reais(contas.saldoProvisorio(c.id)!)}',
                            style: const TextStyle(fontSize: 12, color: Colors.deepOrange)),
                    ],
                  ),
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
