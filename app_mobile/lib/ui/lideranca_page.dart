// Painel de liderança (View): líder atual, época, de qual agência veio a
// informação e a visão de cada agência. Atualiza sozinho (LiderancaNotifier).
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../config/ambiente.dart';
import '../state/lideranca.dart';
import 'comum.dart';

class LiderancaPage extends StatelessWidget {
  const LiderancaPage({super.key});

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
    if (l.foraDoAr > 0) return 'Liderança estável · ${l.foraDoAr} agência(s) fora do ar.';
    return 'Liderança estável.';
  }

  @override
  Widget build(BuildContext context) {
    final l = context.watch<LiderancaNotifier>();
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
                        'Troca vista às ${hora(l.ultimaTroca!)}: Agência ${l.liderAnterior} → Agência ${l.lider}',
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
                subtitle: Text(l.visoes[i] == null
                    ? 'sem resposta'
                    : (l.visoes[i]!.lider == null
                        ? 'sem líder (em eleição)'
                        : 'diz que a líder é a ${l.visoes[i]!.lider} (época ${l.visoes[i]!.epoca})')),
              ),
            ),
          if (l.divergencia)
            Semantics(
              identifier: 'lider-divergencia',
              child: Chip(label: const Text('divergência'), backgroundColor: Colors.orange.shade100),
            ),
          const SizedBox(height: 8),
          Text('Consulta GET /bully/lider nas 3 agências a cada 3 s (timeout de 1,5 s). Pausa com o app em '
              'segundo plano.', style: tema.bodySmall),
        ],
      ),
    );
  }
}
