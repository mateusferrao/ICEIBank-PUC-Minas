# E2E de regressão dos Sprints 1 e 2

Execução real em 01/12/2026 09:45:59 até 09:46:11 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 34/34 verificações OK.**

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
| 20 | transferência local 0->3 (mesma agência) pelo 2PC: COMMIT | OK | {"txId":"dc34cf45-03e5-51a7-a441-b2c6258ae34b","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"vetorDecisao":[13,5,9],"mensagem":"Transferência concluída (2 |
| 21 | reenvio da transferência local com a mesma chave não transfere de novo | OK | 104.7 / 70.0 |
| 22 | destino local inexistente -> 422 ABORT (voto NAO do crédito), sem débito | OK | {"txId":"d8da2a4f-02db-4d81-babd-c82807ee564c","resultado":"ABORT","motivos":["Conta de destino 9 não encontrada."],"codigos":["CONTA_INEXISTENTE"],"pendentesDeConfirmacao":[],"coordenador":2,"vetorDe |
| 23 | transferência acima do saldo -> 422 ABORT com o motivo (era 400 até o Sprint 3) | OK | {"txId":"059f8980-fc21-4279-a9e6-44b279ad0b1a","resultado":"ABORT","motivos":["Saldo insuficiente."],"codigos":["SALDO_INSUFICIENTE"],"pendentesDeConfirmacao":[],"coordenador":2,"vetorDecisao":[28,5,3 |
| 24 | origem == destino -> 400 | OK |  |
| 25 | transferência 0->1 entre agências: 200 COMMIT, crédito já aplicado na resposta (conta 1 = 40) | OK | {"txId":"b5e8ca16-379f-5612-8a3f-27c4adf5bf62","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"vetorDecisao":[32,10,42],"mensagem":"Transferência concluída  |
| 26 | reenvio com a mesma Idempotency-Key (por outra agência) é a mesma transação e não debita de novo | OK |  |
| 27 | vetor do crédito aplicado na agência 1 é posterior ao da decisão na líder 2 (causalidade) | OK | decisão [32, 10, 42] -> crédito [32, 12, 44] |
| 28 | extrato da conta 0 traz eventos com timestampVetorial (inclusive os do 2PC) | OK | 11 eventos |
| 29 | agência 1 fora do ar: transferência 0->1 aborta (422, a agência 1 não votou) e nada é debitado | OK | {"txId":"c5d88a8d-fa59-47bb-a5b6-1158b6a14368","resultado":"ABORT","motivos":["A agência 1 não respondeu a tempo."],"codigos":["NAO_RESPONDEU"],"pendentesDeConfirmacao":[1],"coordenador":2,"vetorDecis |
| 30 | agência 1 reiniciada reconstrói o relógio (vetor não volta a zero) | OK | [32, 12, 44] -> [32, 12, 44] |
| 31 | 0->7 (conta inexistente na agência 1): 422 CONTA_INEXISTENTE e o débito NÃO acontece (no Sprint 2 o débito ia e o crédito parava na DLQ) | OK | {"txId":"48a5ebf6-fee6-48c0-9786-764b6e56607c","resultado":"ABORT","motivos":["Conta de destino 7 não encontrada."],"codigos":["CONTA_INEXISTENTE"],"pendentesDeConfirmacao":[],"coordenador":2,"vetorDe |
| 32 | mesclar_logs.py: pares causais decisão -> aplicação do 2PC, incluindo o txId da 0->1 | OK | Pares CAUSAIS decisao (coordenadora) -> aplicacao (participante) do 2PC (7) |
| 33 | mesclar_logs.py lista a seção de pares concorrentes | OK | Pares de eventos CONCORRENTES entre agencias diferentes (217) |
| 34 | conciliação: conta 0 = 100+25-0,1-0,2-20-30 = 74,70 (nenhum débito perdido: o 2PC abortou os casos que no Sprint 2 perdiam dinheiro); conta 3 = 50+20 = 70; conta 1 = 10+30 = 40; conta 4 = 0 | OK | {0: 74.7, 3: 70.0, 1: 40.0, 4: 0.0} |

## Observações e medições

- Saídas das agências em /tmp/iceibank-e2e/agencia-N.out; logs em agencia/data/.
