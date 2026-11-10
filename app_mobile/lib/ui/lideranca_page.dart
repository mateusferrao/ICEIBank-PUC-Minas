// Painel de liderança (View): líder atual, época, de qual agência veio a
// informação e a visão de cada agência. Atualiza sozinho (LiderancaNotifier).
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../config/ambiente.dart';
import '../state/contas.dart' show Resultado;
import '../state/lideranca.dart';
import '../state/sessao.dart';
import 'comum.dart';

class LiderancaPage extends StatefulWidget {
  const LiderancaPage({super.key});

  @override
  State<LiderancaPage> createState() => _LiderancaPageState();
}

class _LiderancaPageState extends State<LiderancaPage> {
  Resultado? _renuncia;
  int? _renunciouAgencia; // de qual agência é o aviso de sucesso (some quando ela retoma)
  bool _pedindo = false;

  /// Funcionalidade adicional (D23): só o operador (D26) vê este botão.
  Future<void> _pedirRenuncia(LiderancaNotifier l) async {
    final alvo = l.lider;
    if (alvo == null || _pedindo) return;
    final prazo = l.visoes[alvo]?.prazoRenuncia;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Renúncia da Agência $alvo'),
        content: Text('A Agência $alvo deixa a liderança e recusa ser eleita por '
            '${prazo == null ? 'um prazo definido na agência' : '${prazo.round()} s'}. As outras percebem pelo '
            'heartbeat (até 3 s) e elegem a maior entre elas; no fim do prazo, a Agência $alvo volta a ser candidata '
            'e, se tiver o maior ID, retoma.\n\nDepósitos, saques e transferências não param: neste sprint a líder '
            'não coordena operações do banco.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          Semantics(
            identifier: 'renunciar-confirmar',
            child: FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Pedir renúncia')),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    setState(() => _pedindo = true);
    final r = await l.renunciar();
    if (!mounted) return;
    if (r.status == 401) context.read<SessaoNotifier>().marcarExpirada(operacaoRecusada: true);
    setState(() {
      _pedindo = false;
      _renunciouAgencia = r.ok ? alvo : null;
      // 429 (cooldown) é uma recusa esperada: laranja, com relógio, não vermelho de erro.
      _renuncia = Resultado(r.ok, '${r.ok ? 'Pedido aceito às ${hora(DateTime.now())}. ' : ''}${r.mensagem}',
          pendente: r.status == 429);
    });
  }

  String _status(LiderancaNotifier l) {
    if (!l.consultouAlgumaVez) return 'Consultando as agências...';
    if (l.nenhumaResponde) {
      return l.lider == null
          ? 'Nenhuma agência respondeu.'
          : 'Nenhuma agência respondeu. Última líder conhecida: Agência ${l.lider}'
              '${l.atualizadoEm != null ? ' (às ${hora(l.atualizadoEm!)})' : ''}.';
    }
    if (l.lider == null) return 'Eleição em andamento.';
    if (l.liderNaoResponde) return 'A líder ${l.lider} não responde: aguardando nova eleição.';
    if (l.divergencia) return 'Agências discordam por um instante (eleição em curso).';
    if (l.emEleicao) return 'Eleição em andamento (a líder pode mudar).';
    final renunciou = l.emRenuncia;
    if (renunciou != null) {
      return 'Liderança estável (Agência $renunciou em renúncia por mais '
          '${l.visoes[renunciou]!.recusaRestante?.round() ?? '?'} s).';
    }
    if (l.foraDoAr > 0) {
      return 'Liderança estável · ${l.foraDoAr} ${l.foraDoAr == 1 ? 'agência fora do ar' : 'agências fora do ar'}.';
    }
    return 'Liderança estável.';
  }

  @override
  Widget build(BuildContext context) {
    final l = context.watch<LiderancaNotifier>();
    final operador = context.watch<SessaoNotifier>().operador;
    // O aviso de sucesso da renúncia vale enquanto ela dura; depois sai da tela.
    final avisoRenuncia = (_renuncia?.ok == true && _renunciouAgencia != null && l.emRenuncia == null &&
            l.lider == _renunciouAgencia)
        ? null
        : _renuncia;
    final tema = Theme.of(context).textTheme;
    return RefreshIndicator(
      onRefresh: l.atualizarAgora,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('Líder atual', style: tema.labelLarge),
                Semantics(
                  identifier: 'lider-atual',
                  child: Text(l.lider == null ? '—' : 'Agência ${l.lider}', style: tema.displaySmall),
                ),
                Semantics(
                  identifier: 'lider-epoca',
                  child: Text(l.epoca == null ? '' : 'Época de liderança ${l.epoca}'),
                ),
                const SizedBox(height: 8),
                Semantics(
                  identifier: 'lider-status',
                  liveRegion: true,
                  child: Text(_status(l),
                      style: TextStyle(
                          color: (l.nenhumaResponde || l.liderNaoResponde || l.divergencia)
                              ? Theme.of(context).colorScheme.error
                              : Colors.green.shade800)),
                ),
                if (l.fonte != null && l.atualizadoEm != null)
                  Semantics(
                    identifier: 'lider-fonte',
                    child: Text('Fonte: Agência ${l.fonte} às ${hora(l.atualizadoEm!)} · consulta automática nº ${l.consultas}',
                        style: tema.bodyMedium),
                  ),
                if (l.ultimaTroca != null)
                  Semantics(
                    identifier: 'lider-troca',
                    child: Text(
                        'Troca vista às ${hora(l.ultimaTroca!)}: da Agência ${l.liderAnterior} para a Agência ${l.lider}',
                        style: tema.bodyMedium?.copyWith(fontWeight: FontWeight.w500)),
                  ),
              ]),
            ),
          ),
          const SizedBox(height: 8),
          Text('Visão de cada agência', style: tema.titleMedium),
          for (var i = 0; i < Ambiente.numeroAgencias; i++)
            Semantics(
              key: ValueKey('lider-visao-$i'),
              identifier: 'lider-visao-$i',
              child: ListTile(
                leading: Icon(l.visoes[i] == null ? Icons.cloud_off : Icons.cloud_done,
                    color: l.visoes[i] == null ? Colors.grey : Colors.green),
                title: Text('Agência $i'),
                subtitle: Text((l.visoes[i] == null
                        ? 'sem resposta'
                        : (l.visoes[i]!.lider == null
                            ? 'sem líder (em eleição)'
                            : 'diz que a líder é a ${l.visoes[i]!.lider} (época ${l.visoes[i]!.epoca})')) +
                    (l.visoes[i]?.recusando == true
                        ? ' · renunciou: recusa a liderança por mais ${l.visoes[i]!.recusaRestante?.round() ?? '?'} s'
                        : '')),
              ),
            ),
          if (l.divergencia)
            Semantics(
              identifier: 'lider-divergencia',
              child: Chip(label: const Text('divergência'), backgroundColor: Colors.orange.shade100),
            ),
          if (operador) ...[
            const SizedBox(height: 8),
            Card(
              color: Colors.blueGrey.shade50,
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('Operador', style: tema.titleMedium),
                  const Text('Renúncia da líder: tira a líder do cargo por um tempo (por exemplo, antes de uma '
                      'manutenção), sem derrubar o processo. Ela volta sozinha no fim do prazo.'),
                  const SizedBox(height: 8),
                  Semantics(
                    identifier: 'lider-renunciar',
                    child: FilledButton.icon(
                      onPressed: (l.lider == null || _pedindo) ? null : () => _pedirRenuncia(l),
                      icon: const Icon(Icons.swap_vert),
                      label: Text(l.lider == null ? 'Sem líder agora' : 'Pedir renúncia da Agência ${l.lider}'),
                    ),
                  ),
                  MensagemResultado(avisoRenuncia, identificador: 'lider-renuncia-msg'),
                ]),
              ),
            ),
          ],
          const SizedBox(height: 8),
          Text('Consulta GET /bully/lider nas 3 agências a cada 3 s (timeout de 1,5 s). Pausa com o app em '
              'segundo plano.', style: tema.bodySmall),
        ],
      ),
    );
  }
}
