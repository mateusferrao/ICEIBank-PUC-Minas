# Vídeo - Sprint 3

`video-sprint3.mp4` (cerca de 2 min, 1920x1080, sem áudio) é uma **gravação contínua e
real** da tela do X virtual (ffmpeg `x11grab`), sem cortes nem edição. O terminal de
legenda, no canto inferior direito, mostra o passo atual com a hora.

Foi gravado em 10/11/2026 no container Linux de validação, junto com os prints desta
pasta, pelo `e2e/gravar_evidencias.py` (o mesmo ambiente descrito no `README.md`). Não é
uma gravação do Windows nem do emulador.

| Tempo | O que aparece |
|---|---|
| 0:00 | `demo-sprint3.ps1` sobe as 3 agências (janelas à direita); eleição inicial, tarefa 5.4 |
| ~0:10 | Tarefa 9.5: o `/sincronizar` com vetor antigo responde 409; com o vetor atual, 200 |
| ~0:20 | Failover, tarefa 6.3: a 2 cai e a 1 assume cerca de 1 s depois; a 2 volta e retoma |
| ~0:30 | Renúncia pelo PowerShell: a 1 assume, e a 2 retoma 15 s depois |
| ~0:50 | `historico_lideranca.py`, tarefa 7.2 |
| ~1:00 | App: painel da líder, conta 0, depósito sem rede (pendente), rede de volta (sincronizou sozinho) |
| ~1:30 | App: a 2 cai com o painel aberto, e ele troca sozinho para a 1 |
| ~1:45 | App: o operador pede a renúncia; a 1 assume, e a 2 retoma no fim do prazo |

O roteiro com as falas para você gravar a sua versão narrada (no Windows e no emulador)
está em `roteiro-video-sprint3.md`, na raiz do repositório.
