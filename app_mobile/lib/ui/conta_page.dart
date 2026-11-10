// Detalhe de uma conta (View): saldo, depósito, saque e transferência.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../config/ambiente.dart';
import '../state/contas.dart';
import 'comum.dart';

class ContaPage extends StatefulWidget {
  final int idConta;
  const ContaPage({super.key, required this.idConta});

  @override
  State<ContaPage> createState() => _ContaPageState();
}

class _ContaPageState extends State<ContaPage> {
  final _valor = TextEditingController();
  final _destino = TextEditingController();
  final _valorTransf = TextEditingController();
  Resultado? _resultado;
  bool _enviando = false;

  Future<void> _executar(Future<Resultado> Function() acao) async {
    setState(() => _enviando = true);
    final r = await acao();
    if (mounted) {
      setState(() {
        _resultado = r;
        _enviando = false;
      });
    }
  }

  void _invalido(String msg) => setState(() => _resultado = Resultado(false, msg));

  @override
  Widget build(BuildContext context) {
    final contas = context.watch<ContasNotifier>();
    final conta = contas.contas[widget.idConta];
    return Scaffold(
      appBar: AppBar(title: Text('Conta ${widget.idConta}')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('Saldo', style: Theme.of(context).textTheme.labelLarge),
                Semantics(
                  identifier: 'conta-saldo',
                  child: Text(conta == null ? '—' : reais(conta.saldo),
                      style: Theme.of(context).textTheme.headlineMedium),
                ),
                const SizedBox(height: 4),
                Semantics(
                  identifier: 'conta-vetor',
                  child: Text('Agência ${Ambiente.agenciaDe(widget.idConta)} · vetor da conta '
                      '${conta?.vetorAtual ?? '-'}'),
                ),
                Align(
                  alignment: Alignment.centerRight,
                  child: Semantics(
                    identifier: 'conta-consultar',
                    child: TextButton.icon(
                      onPressed: _enviando ? null : () => _executar(() => contas.consultar(widget.idConta)),
                      icon: const Icon(Icons.refresh),
                      label: const Text('Consultar saldo'),
                    ),
                  ),
                ),
              ]),
            ),
          ),
          MensagemResultado(_resultado, identificador: 'conta-msg'),
          const SizedBox(height: 8),
          Text('Depósito ou saque', style: Theme.of(context).textTheme.titleMedium),
          Semantics(
            identifier: 'conta-valor',
            child: TextField(
              controller: _valor,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: const InputDecoration(labelText: 'Valor (R\$)'),
            ),
          ),
          const SizedBox(height: 8),
          Row(children: [
            Expanded(
              child: Semantics(
                identifier: 'conta-depositar',
                child: FilledButton(
                  onPressed: _enviando
                      ? null
                      : () {
                          final v = lerValor(_valor.text);
                          if (v == null) return _invalido('Informe um valor maior que zero.');
                          _executar(() => contas.depositar(widget.idConta, v));
                        },
                  child: const Text('Depositar'),
                ),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Semantics(
                identifier: 'conta-sacar',
                child: FilledButton.tonal(
                  onPressed: _enviando
                      ? null
                      : () {
                          final v = lerValor(_valor.text);
                          if (v == null) return _invalido('Informe um valor maior que zero.');
                          _executar(() => contas.sacar(widget.idConta, v));
                        },
                  child: const Text('Sacar'),
                ),
              ),
            ),
          ]),
          const SizedBox(height: 24),
          Text('Transferência', style: Theme.of(context).textTheme.titleMedium),
          const Text('Para qualquer conta, de qualquer agência. Entre agências, o crédito chega pelo RabbitMQ.'),
          Semantics(
            identifier: 'transf-destino',
            child: TextField(
              controller: _destino,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Conta de destino'),
            ),
          ),
          Semantics(
            identifier: 'transf-valor',
            child: TextField(
              controller: _valorTransf,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: const InputDecoration(labelText: 'Valor (R\$)'),
            ),
          ),
          const SizedBox(height: 8),
          Semantics(
            identifier: 'transf-enviar',
            child: FilledButton.icon(
              onPressed: _enviando
                  ? null
                  : () {
                      final destino = int.tryParse(_destino.text.trim());
                      final v = lerValor(_valorTransf.text);
                      if (destino == null || destino < 0) return _invalido('Informe a conta de destino.');
                      if (v == null) return _invalido('Informe um valor maior que zero.');
                      _executar(() => contas.transferir(widget.idConta, destino, v));
                    },
              icon: const Icon(Icons.send),
              label: const Text('Transferir'),
            ),
          ),
        ],
      ),
    );
  }
}
