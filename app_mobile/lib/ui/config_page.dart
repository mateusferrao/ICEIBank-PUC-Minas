// Configuração do endereço das agências (View).
//
// Emulador Android: 10.0.2.2 (padrão). Celular físico: o IP do PC na rede local,
// com as agências subindo com --host 0.0.0.0. OFFSET: o mesmo dos sprints
// anteriores (agência i na porta 4000 + OFFSET + i).
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../config/ambiente.dart';
import '../state/sessao.dart';

class ConfigPage extends StatefulWidget {
  const ConfigPage({super.key});

  @override
  State<ConfigPage> createState() => _ConfigPageState();
}

class _ConfigPageState extends State<ConfigPage> {
  late final TextEditingController _host;
  late final TextEditingController _offset;
  String? _erro;

  @override
  void dispose() {
    _host.dispose();
    _offset.dispose();
    super.dispose();
  }

  @override
  void initState() {
    super.initState();
    final ambiente = context.read<SessaoNotifier>().api.ambiente;
    _host = TextEditingController(text: ambiente.host);
    _offset = TextEditingController(text: '${ambiente.offset}');
  }

  @override
  Widget build(BuildContext context) {
    final ambiente = context.watch<SessaoNotifier>().api.ambiente;
    return Scaffold(
      appBar: AppBar(title: const Text('Configurações')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          Semantics(
            identifier: 'config-host',
            child: TextField(controller: _host, decoration: const InputDecoration(labelText: 'Host das agências')),
          ),
          Semantics(
            identifier: 'config-offset',
            child: TextField(
              controller: _offset,
              decoration: const InputDecoration(labelText: 'OFFSET de portas'),
              keyboardType: TextInputType.number,
            ),
          ),
          const SizedBox(height: 16),
          Semantics(
            identifier: 'config-salvar',
            child: FilledButton(
              onPressed: () async {
                final erroHost = Ambiente.validarHost(_host.text);
                final offset = int.tryParse(_offset.text.trim());
                if (erroHost != null || offset == null || offset < 0 || offset > 60000) {
                  setState(() => _erro = erroHost ?? 'OFFSET precisa ser um número inteiro (0 se não usa).');
                  return;
                }
                await context.read<SessaoNotifier>().configurar(_host.text, offset);
                if (context.mounted) Navigator.of(context).pop();
              },
              child: const Text('Salvar'),
            ),
          ),
          if (_erro != null)
            Semantics(
              identifier: 'config-erro',
              child: Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(_erro!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
              ),
            ),
          const SizedBox(height: 16),
          Text('Agências: ${[0, 1, 2].map((i) => '${ambiente.host}:${ambiente.porta(i)}').join(', ')}'),
          const SizedBox(height: 8),
          const Text('Emulador Android: 10.0.2.2. Celular físico: IP do PC na rede, com as agências '
              'subindo com --host 0.0.0.0.'),
        ],
      ),
    );
  }
}
