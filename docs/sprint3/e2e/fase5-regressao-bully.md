# E2E da Fase 1: Bully, heartbeat e histórico (agências reais)

Execução real em 10/11/2026 15:09:21 até 15:10:53 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 22/22 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 5.4 (subida em 3 terminais, 2 s de intervalo): Invoke-RestMethod nas 3 dizem liderAtual = 2 | OK | {1: 2, 0: 2, 2: 2} |
| 2 | 5.4 passo 4: a subida escalonada mostra mais de um TORNOU_LIDER antes de convergir (0, 1, 2) | OK | TORNOU_LIDER de [0, 1, 2] |
| 3 | 6.3: líder 2 derrubada -> Invoke-RestMethod nas 2 restantes dizem liderAtual = 1 | OK | {0: 1, 1: 1}, em 1.93s |
| 4 | 6.3 passo 6: a 2 volta e retoma a liderança | OK |  |
| 5 | 7.2: linha do tempo = líder inicial (0 -> 1 -> 2) -> queda -> nova líder 1 -> 2 de volta | OK | 0 -> 1 -> 2 -> queda -> 1 -> 2 |
| 6 | histórico em hora de parede sem inversões causais | OK |  |
| 7 | 5.4 com as 3 subindo ao mesmo tempo (5 rodadas): convergem sempre na 2 | OK | [{"conv": 1.78, "eleicoes": 1, "tornou": 1}, {"conv": 1.74, "eleicoes": 2, "tornou": 1}, {"conv": 1.94, "eleicoes": 2, "tornou": 1}, {"conv": 2.01, "eleicoes": 1, "tornou": 1}, {"conv": 1.83, "eleicoes": 1, "tornou": 1}] |
| 8 | AC-HB: 10 s de heartbeats não mudam vetor nem log | OK | {0: [1, 0, 3], 1: [0, 1, 3], 2: [0, 0, 3]} -> {0: [1, 0, 3], 1: [0, 1, 3], 2: [0, 0, 3]} |
| 9 | o terminal das agências não mostra os GET /bully/lider do heartbeat (10 s, ~9 heartbeats) | OK | 0 linhas |
| 10 | POST /bully/eleicao: 401 sem token e com token de usuário, 403 com svc de outra agência, 422 vetor inválido | OK | {'sem token': 401, 'token de usuário': 401, 'svc de outra agência': 403, 'vetor inválido': 422} |
| 11 | COORDENADOR forjado de ID menor (0) é recusado pela 2 | OK | {"aceito":false,"idAgencia":2,"liderAtual":2,"epoca":1,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null,"prazoRenunciaSegundos":15.0} |
| 12 | depois do anúncio forjado, as 3 voltam a concordar na 2, numa época mais nova | OK | época 1 -> 3 |
| 13 | 64 logins (Argon2) em paralelo na líder não fazem as outras acharem que ela caiu | OK |  |
| 14 | failover em até 8 s (heartbeat 3 s + timeout 1 s + eleição), 5 quedas da líder | OK | 0.20s, 2.69s, 0.37s, 0.23s, 2.89s |
| 15 | 6.4-3: líder viva mas sem responder por 6 s gera eleição desnecessária (a 1 assume) e depois a 2 retoma | OK | 2 TORNOU_LIDER (a 1 se elege, a 2 retoma) |
| 16 | líder 2 congelada (SIGSTOP): 0 e 1 elegem a 1; ao descongelar não fica liderança dividida | OK | 1 assumiu em 2.12s; depois todas na 2 |
| 17 | com 1 e 2 fora, a 0 vira líder dela mesma | OK |  |
| 18 | religando a 1: ela toma a liderança da 0 | OK |  |
| 19 | todas fora e religadas fora de ordem (1, 0, 2): convergem na 2 | OK |  |
| 20 | com BULLY_HEARTBEAT_S=0.5 o failover fica mais rápido | OK | 0.38s, 0.39s, 0.41s |
| 21 | BULLY=0 sobe a agência sem eleição (para o demo do Sprint 2): /bully/lider -> 503 | OK |  |
| 22 | mesclar_logs.py --sem-bully esconde os eventos da eleição | OK |  |

## Observações e medições

- Subida simultânea (5 rodadas): rodada 1: 1 ELEICAO_INICIADA e 1 TORNOU_LIDER, estável em 1.78s; rodada 2: 2 ELEICAO_INICIADA e 1 TORNOU_LIDER, estável em 1.74s; rodada 3: 2 ELEICAO_INICIADA e 1 TORNOU_LIDER, estável em 1.94s; rodada 4: 1 ELEICAO_INICIADA e 1 TORNOU_LIDER, estável em 2.01s; rodada 5: 1 ELEICAO_INICIADA e 1 TORNOU_LIDER, estável em 1.83s
- Failover com heartbeat de 3 s (SIGKILL na líder 2 até 0 e 1 estáveis na 1), 5 medições: mínimo 0.20s, média 1.28s, máximo 2.89s. Limite teórico: até 3 s esperando o próximo heartbeat, mais a eleição.
- Líder viva mas parada 6 s (SIGSTOP/SIGCONT, simula resposta mais lenta que o timeout): 2 TORNOU_LIDER. As outras confundiram lenta com morta e a 1 se elegeu; quando a 2 voltou, ela retomou.
- Líder congelada (processo existe mas não responde): a 1 assumiu em 2.12s (espera do heartbeat + timeout de 1 s + eleição).
- Heartbeat de 0,5 s: failover entre 0.38s e 0.41s (3 medições), com 6x mais requisições de heartbeat que o padrão de 3 s.

## Tarefa 5.4: Invoke-RestMethod nas 3 agências (pwsh real)

```

Tuesday, 10 November 2026 15:09:33


idAgencia liderAtual epoca emEleicao recusandoLideranca recusaRestanteSegundos
--------- ---------- ----- --------- ------------------ ----------------------
        0          2     3     False              False                       


idAgencia liderAtual epoca emEleicao recusandoLideranca recusaRestanteSegundos
--------- ---------- ----- --------- ------------------ ----------------------
        1          2     3     False              False                       


idAgencia liderAtual epoca emEleicao recusandoLideranca recusaRestanteSegundos
--------- ---------- ----- --------- ------------------ ----------------------
        2          2     3     False              False
```

## Tarefa 6.3: depois de derrubar a líder 2 (pwsh real)

```

Tuesday, 10 November 2026 15:09:35


idAgencia liderAtual epoca emEleicao recusandoLideranca recusaRestanteSegundos
--------- ---------- ----- --------- ------------------ ----------------------
        0          1     4     False              False                       


idAgencia liderAtual epoca emEleicao recusandoLideranca recusaRestanteSegundos
--------- ---------- ----- --------- ------------------ ----------------------
        1          1     4     False              False
```

## Tarefa 7.2: saída do historico_lideranca.py

```
=== Histórico de eventos de eleição (hora local) ===
15:09:26.411  agencia-0  ELEICAO_INICIADA         [1, 0, 0]      {"idAgencia": 0, "epoca": 0}
15:09:26.413  agencia-0  TORNOU_LIDER             [3, 0, 0]      {"idAgencia": 0, "epoca": 1}
15:09:29.420  agencia-0  LIDER_DIVERGENTE         [5, 0, 0]      {"agencia": 0, "euAchava": 0, "elaDiz": null, "fonte": 1, "epocaDela": 0, "motivo": "agencia maior viva"}
15:09:29.420  agencia-1  ELEICAO_INICIADA         [0, 1, 0]      {"idAgencia": 1, "epoca": 1}
15:09:29.420  agencia-0  ELEICAO_INICIADA         [6, 0, 0]      {"idAgencia": 0, "epoca": 1}
15:09:29.422  agencia-1  TORNOU_LIDER             [0, 3, 0]      {"idAgencia": 1, "epoca": 2}
15:09:29.426  agencia-1  ELEICAO_RECEBIDA         [7, 5, 0]      {"de": 0, "minhaId": 1}
15:09:29.426  agencia-0  LIDER_ANUNCIADO          [8, 4, 0]      {"liderId": 1, "agencia": 0, "epoca": 2}
15:09:29.427  agencia-1  ELEICAO_INICIADA         [7, 6, 0]      {"idAgencia": 1, "epoca": 2}
15:09:29.429  agencia-1  LIDER_REANUNCIADO        [7, 8, 0]      {"idAgencia": 1, "epoca": 2}
15:09:29.432  agencia-0  LIDER_ANUNCIADO          [9, 9, 0]      {"liderId": 1, "agencia": 0, "epoca": 2}
15:09:32.065  agencia-2  ELEICAO_INICIADA         [0, 0, 1]      {"idAgencia": 2, "epoca": 2}
15:09:32.065  agencia-2  TORNOU_LIDER             [0, 0, 2]      {"idAgencia": 2, "epoca": 3}
15:09:32.068  agencia-0  LIDER_ANUNCIADO          [10, 9, 3]     {"liderId": 2, "agencia": 0, "epoca": 3}
15:09:32.069  agencia-1  LIDER_ANUNCIADO          [7, 10, 3]     {"liderId": 2, "agencia": 1, "epoca": 3}
15:09:35.435  agencia-1  LIDER_NAO_RESPONDEU      [7, 11, 3]     {"liderAtual": 2, "agencia": 1, "erro": "ConnectError"}
15:09:35.435  agencia-0  LIDER_NAO_RESPONDEU      [11, 9, 3]     {"liderAtual": 2, "agencia": 0, "erro": "ConnectError"}
15:09:35.435  agencia-1  ELEICAO_INICIADA         [7, 12, 3]     {"idAgencia": 1, "epoca": 3}
15:09:35.435  agencia-0  ELEICAO_INICIADA         [12, 9, 3]     {"idAgencia": 0, "epoca": 3}
15:09:35.436  agencia-1  TORNOU_LIDER             [7, 14, 3]     {"idAgencia": 1, "epoca": 4}
15:09:35.439  agencia-1  ELEICAO_RECEBIDA         [13, 16, 3]    {"de": 0, "minhaId": 1}
15:09:35.439  agencia-1  ELEICAO_INICIADA         [13, 17, 3]    {"idAgencia": 1, "epoca": 4}
15:09:35.440  agencia-0  LIDER_ANUNCIADO          [14, 15, 3]    {"liderId": 1, "agencia": 0, "epoca": 4}
15:09:35.441  agencia-1  LIDER_REANUNCIADO        [13, 19, 3]    {"idAgencia": 1, "epoca": 4}
15:09:35.444  agencia-0  LIDER_ANUNCIADO          [15, 20, 3]    {"liderId": 1, "agencia": 0, "epoca": 4}
15:09:37.687  agencia-2  ELEICAO_INICIADA         [0, 0, 4]      {"idAgencia": 2, "epoca": 4}
15:09:37.687  agencia-2  TORNOU_LIDER             [0, 0, 5]      {"idAgencia": 2, "epoca": 5}
15:09:37.690  agencia-0  LIDER_ANUNCIADO          [16, 20, 6]    {"liderId": 2, "agencia": 0, "epoca": 5}
15:09:37.690  agencia-1  LIDER_ANUNCIADO          [13, 21, 6]    {"liderId": 2, "agencia": 1, "epoca": 5}
(inversões causais nesta ordem: 0)

=== Linha do tempo de líderes ===
  15:09:26.413  Agência 0 é a líder, época 1
  15:09:29.422  Agência 1 é a líder, época 2
  15:09:32.065  Agência 2 é a líder, época 3
  15:09:35.000  queda: agencia-0, agencia-1 não ouviu a líder 2
  15:09:35.436  Agência 1 é a líder, época 4
  15:09:37.687  Agência 2 é a líder, época 5

=== Resumo ===
Tempestade da subida: 5 eleições iniciadas, 3 TORNOU_LIDER, 2 troca(s) de líder, 14 mensagens HTTP (ELEICAO/COORDENADOR), 5.66 s do primeiro ao último evento
Total: 9 eleições iniciadas, 5 TORNOU_LIDER, 4 troca(s) de agência líder, 2 quedas detectadas pelo heartbeat, 0 renúncia(s)
Líder mais recente: Agência 2 (época 5)
```
