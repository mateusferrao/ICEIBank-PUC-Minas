# E2E de regressão dos Sprints 1 e 2

Execução real em 30/11/2026 20:50:56 até 20:51:22 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 38/38 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências sobem e respondem /health | OK |  |
| 2 | login com senha errada -> 401 | OK | 401 |
| 3 | ana cria conta 0 na agência 0 (201) | OK | {"id":0,"nomeAluno":"Ana","saldo":100.0,"reservado":0.0,"disponivel":100.0,"vetorAtual":[4,5,0],"dono":"ana"} |
| 4 | ana cria conta 3 na agência 0 (201) | OK |  |
| 5 | bruno cria conta 1 na agência 1 (201) | OK |  |
| 6 | bruno cria conta 4 na agência 1 (201) | OK |  |
| 7 | token emitido pela agência 2 é aceito pela agência 0 (segredo compartilhado) | OK | 200 |
| 8 | token assinado manualmente com o segredo do projeto é aceito (prova o segredo do teste) | OK |  |
| 9 | sem token -> 401 em todas as rotas de conta | OK | [401, 401, 401, 401, 401, 401] |
| 10 | token adulterado -> 401 em todas as rotas de conta | OK | [401, 401, 401, 401, 401, 401] |
| 11 | token expirado -> 401 em todas as rotas de conta | OK | [401, 401, 401, 401, 401, 401] |
| 12 | conta 1 na agência 0 -> 400 (partição) | OK | Conta 1 não pertence a esta agência (responsável: agência 1). |
| 13 | conta 0 duplicada -> 409 | OK |  |
| 14 | ana em conta de bruno -> 403 em consulta, extrato, depósito, saque e transferência | OK | [403, 403, 403, 403, 403] |
| 15 | conta inexistente -> 404 | OK |  |
| 16 | depósito de 25 na conta 0 -> saldo 125 | OK | {"id":0,"nomeAluno":"Ana","saldo":125.0,"reservado":0.0,"disponivel":125.0,"vetorAtual":[7,5,3],"dono":"ana"} |
| 17 | saques de 0,10 e 0,20 -> 124,90 e 124,70 (sem erro de ponto flutuante) | OK | {"id":0,"nomeAluno":"Ana","saldo":124.9,"reservado":0.0,"disponivel":124.9,"vetorAtual":[8,5,3],"dono":"ana"} {"id":0,"nomeAluno":"Ana","saldo":124.7,"reservado":0.0,"disponivel":124.7,"vetorAtual":[9,5,3],"dono":"ana"} |
| 18 | saque acima do saldo -> 422 'Saldo insuficiente.' | OK |  |
| 19 | depósito negativo -> 422 | OK |  |
| 20 | transferência local 0->3 (mesma agência) | OK | {"mensagem":"Transferência concluída (mesma agência).","contaOrigem":{"id":0,"nomeAluno":"Ana","saldo":104.7,"reservado":0.0,"disponivel":104.7,"vetorAtual":[10,5,3],"dono":"ana"}} |
| 21 | reenvio da transferência local com a mesma chave não transfere de novo | OK | 104.7 / 70.0 |
| 22 | destino local inexistente -> 404 sem débito (Sprint 3: conferido antes de debitar; no Sprint 2 havia débito + estorno) | OK |  |
| 23 | transferência acima do saldo -> 400 | OK |  |
| 24 | origem == destino -> 400 | OK |  |
| 25 | transferência 0->1 entre agências publicada (200) | OK | Transferência publicada para a agência de destino (entrega assíncrona). |
| 26 | crédito assíncrono aplicado: conta 1 = 40 | OK |  |
| 27 | reenvio com a mesma Idempotency-Key devolve a mesma resposta e não debita de novo | OK |  |
| 28 | vetor do crédito na agência 1 é posterior ao do débito na agência 0 (causalidade) | OK | débito [13, 5, 3] -> crédito [14, 9, 3] |
| 29 | extrato da conta 0 traz eventos com timestampVetorial | OK | 8 eventos |
| 30 | agência 1 fora do ar: transferência 0->7 ainda responde 200 | OK |  |
| 31 | ver_filas.py mostra 1 mensagem retida em fila-agencia-1 | OK | fila-agencia-1                      1                0             0 |
| 32 | agência 1 reiniciada reconstrói o relógio do log (vetor não volta a zero) | OK | [14, 9, 3] -> [17, 10, 3] |
| 33 | agência 1 volta, a conta 7 não existe e a mensagem vai para a DLQ | OK |  |
| 34 | 3 tentativas (CREDITO_REMOTO_FALHOU) antes da DLQ | OK | 3 |
| 35 | fila-agencia-1.dlq com 1 mensagem | OK | fila-agencia-1.dlq                  1                0             0 |
| 36 | mesclar_logs.py: 1 par causal débito->crédito (o 0->1; o 0->7 foi para a DLQ) com o messageId certo | OK | Pares CAUSAIS debito -> credito entre agencias (1) |
| 37 | mesclar_logs.py lista a seção de pares concorrentes | OK | Pares de eventos CONCORRENTES entre agencias diferentes (88) |
| 38 | conciliação: conta 0 = 100+25-0,1-0,2-20-30-5 = 69,70 (o débito do 0->7 não volta: dívida do Sprint 2, resolvida pelo 2PC na Fase 3); conta 3 = 50+20 = 70; conta 1 = 10+30 = 40 e conta 4 = 0, mantidas depois do reinício da agência 1 (estado em disco, Sprint 4) | OK | {0: 69.7, 3: 70.0, 1: 40.0, 4: 0.0} |

## Observações e medições

- Saídas das agências em /tmp/iceibank-e2e/agencia-N.out; logs em agencia/data/.
