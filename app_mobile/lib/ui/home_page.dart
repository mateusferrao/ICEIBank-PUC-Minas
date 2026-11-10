// Tela principal (View): abas Contas e Liderança, com a líder atual sempre
// visível no topo.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../state/contas.dart';
import '../state/lideranca.dart';
import '../state/sessao.dart';
import 'config_page.dart';
import 'contas_page.dart';
import 'lideranca_page.dart';

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  int _aba = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      context.read<LiderancaNotifier>().iniciar();
      context.read<ContasNotifier>().carregar();
    });
  }

  @override
  Widget build(BuildContext context) {
    final sessao = context.watch<SessaoNotifier>();
    final lideranca = context.watch<LiderancaNotifier>();
    final chip = lideranca.lider == null
        ? (lideranca.nenhumaResponde ? 'Sem agências' : 'Líder: ...')
        : 'Líder: Ag ${lideranca.lider}';
    return Scaffold(
      appBar: AppBar(
        title: Text('ICEIBank · ${sessao.usuario}'),
        actions: [
          Semantics(
            identifier: 'chip-lider',
            label: lideranca.lider == null ? null : 'Líder atual: Agência ${lideranca.lider}',
            child: ActionChip(
              avatar: const Icon(Icons.star, size: 18),
              label: Text(chip),
              onPressed: () => setState(() => _aba = 1),
            ),
          ),
          IconButton(
            tooltip: 'Configurações',
            icon: const Icon(Icons.settings),
            onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ConfigPage())),
          ),
          Semantics(
            identifier: 'sair',
            child: IconButton(tooltip: 'Sair', icon: const Icon(Icons.logout), onPressed: sessao.sair),
          ),
        ],
      ),
      body: IndexedStack(index: _aba, children: const [ContasPage(), LiderancaPage()]),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _aba,
        onDestinationSelected: (i) => setState(() => _aba = i),
        destinations: [
          NavigationDestination(
              icon: Semantics(identifier: 'aba-contas', child: const Icon(Icons.account_balance_wallet)),
              label: 'Contas'),
          NavigationDestination(
              icon: Semantics(identifier: 'aba-lideranca', child: const Icon(Icons.hub)), label: 'Liderança'),
        ],
      ),
    );
  }
}
