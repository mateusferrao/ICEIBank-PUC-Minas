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
  // Uma mensagem para cada formulário, perto de quem a causou.
  Resultado? _resultadoOperacao;
  Resultado? _resultadoTransf;
  bool _enviando = false;

  @override
  void dispose() {
    _valor.dispose();
    _destino.dispose();
    _valorTransf.dispose();
    super.dispose();
  }

  /// Executa uma operação: ignora toque duplo, nunca deixa a tela travada e
  /// limpa o campo de valor quando dá certo (evita repetir sem querer).
  Future<void> _executar(Future<Resultado> Function() acao,
      {required void Function(Resultado) mostrar, TextEditingController? limparSeOk}) async {
    if (_enviando) return;
    setState(() => _enviando = true);
    Resultado r;
    try {
      r = await acao();
    } catch (e) {
      r = Resultado(false, 'Erro inesperado: $e');
    }
    if (!mounted) return;
    setState(() {
      mostrar(r);
      _enviando = false;
      if (r.ok) limparSeOk?.clear();
    });
  }

  void _operacao(bool deposito) {
    final contas = context.read<ContasNotifier>();
    final v = validarValor(_valor.text);
    if (v.erro != null) return setState(() => _resultadoOperacao = Resultado(false, v.erro!));
    _executar(() => deposito ? contas.depositar(widget.idConta, v.valor!) : contas.sacar(widget.idConta, v.valor!),
        mostrar: (r) => _resultadoOperacao = r, limparSeOk: _valor);
  }

  Future<void> _transferir() async {
    final contas = context.read<ContasNotifier>();
    final destino = int.tryParse(_destino.text.trim());
    final v = validarValor(_valorTransf.text);
    if (destino == null || destino < 0) {
      return setState(() => _resultadoTransf = const Resultado(false, 'Informe a conta de destino.'));
    }
    if (v.erro != null) return setState(() => _resultadoTransf = Resultado(false, v.erro!));
    final local = Ambiente.agenciaDe(destino) == Ambiente.agenciaDe(widget.idConta);
    final confirmar = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Confirmar transferência'),
        content: Text('${reais(v.valor!)} da conta ${widget.idConta} para a conta $destino '
            '(agência ${Ambiente.agenciaDe(destino)}).\n\n'
            '${local ? 'Mesma agência: o crédito é na hora.' : 'Outra agência: o crédito chega pelo RabbitMQ.'}'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          Semantics(
            identifier: 'transf-confirmar',
            child: FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Transferir')),
          ),
        ],
      ),
    );
    if (confirmar != true || !mounted) return;
    _executar(() => contas.transferir(widget.idConta, destino, v.valor!),
        mostrar: (r) => _resultadoTransf = r, limparSeOk: _valorTransf);
  }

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
                      '${conta?.vetorAtual ?? '-'}'
                      '${conta == null ? '' : ' · atualizado às ${hora(conta.atualizadoEm)}'}'),
                ),
                Align(
                  alignment: Alignment.centerRight,
                  child: Semantics(
                    identifier: 'conta-consultar',
                    child: TextButton.icon(
                      onPressed: _enviando
                          ? null
                          : () => _executar(() => contas.consultar(widget.idConta),
                              mostrar: (r) => _resultadoOperacao = r),
                      icon: const Icon(Icons.refresh),
                      label: const Text('Consultar saldo'),
                    ),
                  ),
                ),
              ]),
            ),
          ),
          const SizedBox(height: 8),
          Text('Depósito ou saque', style: Theme.of(context).textTheme.titleMedium),
          Semantics(
            identifier: 'conta-valor',
            child: TextField(
              controller: _valor,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: const InputDecoration(labelText: 'Valor (R\$)'),
              onChanged: (_) => _resultadoTransf == null ? null : setState(() => _resultadoTransf = null),
            ),
          ),
          const SizedBox(height: 8),
          Row(children: [
            Expanded(
              child: Semantics(
                identifier: 'conta-depositar',
                child: FilledButton(onPressed: _enviando ? null : () => _operacao(true), child: const Text('Depositar')),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Semantics(
                identifier: 'conta-sacar',
                child: FilledButton.tonal(onPressed: _enviando ? null : () => _operacao(false), child: const Text('Sacar')),
              ),
            ),
          ]),
          MensagemResultado(_resultadoOperacao, identificador: 'conta-msg'),
          const SizedBox(height: 16),
          Text('Transferência', style: Theme.of(context).textTheme.titleMedium),
          const Text('Para qualquer conta, de qualquer agência. Entre agências, o crédito chega pelo RabbitMQ.'),
          Semantics(
            identifier: 'transf-destino',
            child: TextField(
              controller: _destino,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Conta de destino'),
              onChanged: (_) => _resultadoOperacao == null ? null : setState(() => _resultadoOperacao = null),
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
              onPressed: _enviando ? null : _transferir,
              icon: const Icon(Icons.send),
              label: const Text('Transferir'),
            ),
          ),
          MensagemResultado(_resultadoTransf, identificador: 'transf-msg'),
        ],
      ),
    );
  }
}
