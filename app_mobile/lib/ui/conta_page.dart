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
    final pendentes = contas.pendenciasDa(widget.idConta);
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
                if (pendentes.any((p) => p.ativa))
                  Semantics(
                    identifier: 'conta-provisorio',
                    liveRegion: true,
                    child: Text('Saldo provisório: ${reais(contas.saldoProvisorio(widget.idConta)!)} '
                        '(com ${pendentes.where((p) => p.ativa).length} operação(ões) pendente(s) de sincronização)',
                        style: const TextStyle(color: Colors.deepOrange, fontWeight: FontWeight.w500)),
                  ),
                if (contas.semConexao)
                  const Text('Sem conexão: último saldo conhecido.', style: TextStyle(color: Colors.blueGrey)),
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
          if (pendentes.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text('Operações pendentes', style: Theme.of(context).textTheme.titleMedium),
            for (var i = 0; i < pendentes.length; i++)
              _CartaoPendencia(key: ValueKey(pendentes[i].chave), pendencia: pendentes[i], indice: i),
          ],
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


/// Uma operação feita sem conexão: estado e ações. No conflito (409), mostra o
/// estado real da conta e deixa a pessoa decidir (decisão D12).
class _CartaoPendencia extends StatelessWidget {
  final Pendencia pendencia;
  final int indice;
  const _CartaoPendencia({super.key, required this.pendencia, required this.indice});

  @override
  Widget build(BuildContext context) {
    final contas = context.read<ContasNotifier>();
    final p = pendencia;
    final (rotulo, cor, icone) = switch (p.estado) {
      EstadoPendencia.pendente => ('pendente de sincronização', Colors.deepOrange, Icons.schedule),
      EstadoPendencia.sincronizando => ('sincronizando...', Colors.blue, Icons.sync),
      EstadoPendencia.conflito => ('em conflito: não aplicada', Colors.red, Icons.warning_amber),
      EstadoPendencia.erro => ('recusada pela agência', Colors.red, Icons.error),
    };
    final real = p.contaReal;
    return Semantics(
      identifier: 'pendencia-$indice',
      liveRegion: true,
      child: Card(
        shape: RoundedRectangleBorder(side: BorderSide(color: cor), borderRadius: BorderRadius.circular(12)),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Icon(icone, color: cor),
              const SizedBox(width: 8),
              Expanded(child: Text('${p.nome} de ${reais(p.valor)} · $rotulo', style: TextStyle(color: cor))),
            ]),
            if (p.mensagem != null) Padding(padding: const EdgeInsets.only(top: 6), child: Text(p.mensagem!)),
            if (p.estado == EstadoPendencia.conflito && real != null)
              Semantics(
                identifier: 'conflito-$indice',
                child: Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(
                      'Saldo real agora: ${reais((real['saldo'] as num).toDouble())} · sua operação: '
                      '${p.nome.toLowerCase()} de ${reais(p.valor)}. Reaplicar aplica sobre o saldo real.',
                      style: const TextStyle(fontWeight: FontWeight.w500)),
                ),
              ),
            Wrap(spacing: 8, children: [
              if (p.estado == EstadoPendencia.conflito)
                Semantics(
                  identifier: 'reaplicar-$indice',
                  child: FilledButton(onPressed: () => contas.reaplicar(p.chave), child: const Text('Reaplicar')),
                ),
              if (p.estado != EstadoPendencia.sincronizando)
                Semantics(
                  identifier: 'descartar-$indice',
                  child: TextButton(
                    onPressed: () => contas.descartar(p.chave),
                    child: Text(switch (p.estado) {
                      EstadoPendencia.pendente => 'Cancelar',
                      EstadoPendencia.erro => 'Remover',
                      _ => 'Descartar',
                    }),
                  ),
                ),
            ]),
          ]),
        ),
      ),
    );
  }
}
