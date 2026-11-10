# E2E da Fase 1: Bully, heartbeat e histórico (agências reais)

Execução real em 10/11/2026 11:16:08 até 11:17:09 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 19/19 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | tarefa 5.4: as 3 agências sobem juntas e convergem para a líder 2 (5 rodadas) | OK | [{"conv": 1.6353525740000805, "eleicoes": 2, "tornou": 1, "mensagens": 2}, {"conv": 1.614917246999994, "eleicoes": 1, "tornou": 1, "mensagens": 1}, {"conv": 1.5178551500000594, "eleicoes": 4, "tornou": 2, "mensagens": 4}, {"conv": 1.9738477570001578, "eleicoes": 1, "tornou": 1, "mensagens": 1}, {"co… |
| 2 | Invoke-RestMethod (pwsh) em /bully/lider nas 3 agências: todas dizem liderAtual = 2 | OK | {0: 2, 2: 2, 1: 2} |
| 3 | as 3 agências mostram a mesma época de liderança | OK | {0: 1, 1: 1, 2: 1} |
| 4 | AC-HB: 10 s de heartbeats (cerca de 3 por agência) não mudam vetor nem log | OK | {0: [1, 0, 3], 1: [0, 1, 3], 2: [0, 0, 3]} -> {0: [1, 0, 3], 1: [0, 1, 3], 2: [0, 0, 3]} |
| 5 | POST /bully/eleicao: 401 sem token e com token de usuário, 403 com svc de outra agência, 422 com vetor inválido | OK | {'sem token': 401, 'token de usuário': 401, 'svc de outra agência': 403, 'vetor inválido': 422} |
| 6 | COORDENADOR forjado de ID menor (0) é recusado pela 2, que se reelege | OK | {"aceito":false,"idAgencia":2,"liderAtual":2,"epoca":2,"emEleicao":false} |
| 7 | depois do anúncio forjado, as 3 voltam a concordar na 2 | OK |  |
| 8 | tarefa 6.3: líder 2 derrubada -> Invoke-RestMethod nas 2 restantes diz liderAtual = 1 | OK | {1: 1, 0: 1} |
| 9 | tarefa 6.3 passo 6: a 2 volta e retoma a liderança | OK | em 1.50s desde o Popen |
| 10 | failover em até 8 s (heartbeat 3 s + timeout 1 s + eleição), 5 quedas da líder | OK | 2.01s, 1.07s, 1.15s, 1.55s, 1.65s |
| 11 | as quedas aparecem no log como LIDER_NAO_RESPONDEU com liderAtual = 2 | OK | 5 eventos |
| 12 | líder 2 congelada (SIGSTOP): 0 e 1 elegem a 1; ao descongelar (SIGCONT) não fica liderança dividida | OK | 1 assumiu em 3.30s; depois todas na 2 |
| 13 | época igual nas 3 depois do congelamento | OK | {0: 16, 1: 16, 2: 16} |
| 14 | com 1 e 2 fora, a 0 vira líder dela mesma | OK |  |
| 15 | religando a 1: ela toma a liderança da 0 | OK |  |
| 16 | todas fora e religadas fora de ordem (1, 0, 2): convergem na 2 | OK |  |
| 17 | historico_lideranca.py roda e mostra a linha do tempo de líderes | OK | 21 entradas |
| 18 | a linha do tempo mostra a sequência líder 2 -> queda -> líder 1 -> 2 de novo, e termina na 2 (líder real) | OK | 2 -> 1 -> 2 -> 1 -> 2 -> 2 -> 2 -> 0 -> 1 -> 1 -> 1 -> 2 |
| 19 | mesclar_logs.py --sem-bully esconde os eventos da eleição | OK |  |

## Observações e medições

- Tempestade da subida simultânea (5 rodadas, Linux): rodada 1: 2 ELEICAO_INICIADA, 1 TORNOU_LIDER, 2 difusões (ELEICAO/COORDENADOR), convergiu em 1.64s desde o Popen; rodada 2: 1 ELEICAO_INICIADA, 1 TORNOU_LIDER, 1 difusões (ELEICAO/COORDENADOR), convergiu em 1.61s desde o Popen; rodada 3: 4 ELEICAO_INICIADA, 2 TORNOU_LIDER, 4 difusões (ELEICAO/COORDENADOR), convergiu em 1.52s desde o Popen; rodada 4: 1 ELEICAO_INICIADA, 1 TORNOU_LIDER, 1 difusões (ELEICAO/COORDENADOR), convergiu em 1.97s desde o Popen; rodada 5: 1 ELEICAO_INICIADA, 1 TORNOU_LIDER, 1 difusões (ELEICAO/COORDENADOR), convergiu em 1.79s desde o Popen
- Failover (SIGKILL na líder 2 até 0 e 1 concordarem na 1), 5 medições: mínimo 1.07s, média 1.49s, máximo 2.01s.
- Resumo do historico_lideranca.py nesta execução: Eleições iniciadas: 23; TORNOU_LIDER: 21 (trocas de agência líder: 15); Quedas de líder detectadas pelo heartbeat (LIDER_NAO_RESPONDEU): 8; Líder mais recente: Agência 2 (época 21)
