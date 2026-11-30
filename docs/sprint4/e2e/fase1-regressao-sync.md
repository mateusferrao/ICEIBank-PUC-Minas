# E2E da Fase 2: sincronização offline-first no backend (agências reais)

Execução real em 30/11/2026 20:44:17 até 20:44:54 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 19/19 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 9.5 passo 1: GET /contas/30 traz vetorAtual | OK |  |
| 2 | 9.5 passo 3: sincronizar com o vetor antigo devolve 409 com erro, vetorConhecido, vetorAtual e contaAtual | OK |  |
| 3 | 9.5 passo 5: sincronizar com o vetorAtual do 409 aplica; saldo final 100 + 10 + 25 = 135 | OK | 135.0 |
| 4 | D21: depósito em OUTRA conta + eleição de líder não causam 409 na conta 0 (vetor da conta) | OK | HTTP 200 |
| 5 | D21: a comparação do roteiro (vetor da agência) teria recusado (relação != IGUAIS) | OK | agência [12, 4, 3] -> [18, 13, 7] (ANTES) |
| 6 | 9.6-1: depósito de 10 e saque de 10 deixam o saldo igual, mas o vetor mudou -> 409 | OK | saldo 110.0 -> 110.0; vetor [19, 13, 7] -> [21, 13, 7] |
| 7 | /transferencias devolve contaOrigem com o vetor novo; o app sincroniza com ele sem 409 | OK | contaOrigem.vetorAtual = [23, 13, 7] |
| 8 | duas pendências encadeadas (vetor da resposta anterior) aplicam sem 409 | OK |  |
| 9 | D22: /depositar com timeout reenviado pela fila (/sincronizar, mesma chave) aplica uma vez só | OK |  |
| 10 | mesma chave com outra operação -> 422 | OK |  |
| 11 | D25: transferência sincronizada da conta 0 (agência 0) para a 1 (agência 1, via RabbitMQ) | OK | Transferência publicada para a agência de destino (entrega assíncrona). |
| 12 | reenvio da transferência sincronizada não transfere de novo | OK |  |
| 13 | o crédito recebido mudou o vetor da conta 1 (um sync com vetor anterior daria 409) | OK |  |
| 14 | erros do /sincronizar: 401, 403, 404 e 422 nos casos certos (saldo insuficiente: 422 desde o Sprint 4) | OK | {'sem token': 401, 'conta de outro dono': 403, "Idempotency-Key com ':'": 422, 'conta inexistente': 404, 'saldo insuficiente': 422, 'tipo inválido': 422, 'vetor de tamanho errado': 422, 'valor infinito': 422, 'transferência sem destino': 422} |
| 15 | 403 não vaza saldo nem contaAtual de quem não é dono | OK |  |
| 16 | GET /contas em cada agência lista só as contas de ana daquela partição | OK | {0: [0, 3, 30], 1: [], 2: []} |
| 17 | conciliação: conta 30 = 135; conta 0 = 100+10 (+10-10) (-1+1) +5-15+20-30 = 90; conta 3 = 7; conta 1 = 1+30 = 31 | OK | {30: 135.0, 0: 90.0, 3: 7.0, 1: 31.0} |
| 18 | modo do roteiro (vetor da agência): as 4 causas sem relação com a conta 0 geram 409 | OK | [409, 409, 409, 409] |
| 19 | vetor da conta (D21): nenhuma das 4 causas gera 409 | OK | [200, 200, 200, 200] |

## Observações e medições

- Medição D21: vetor da agência 0 foi de [12, 4, 3] para [18, 13, 7] só com um depósito na conta 3 e uma eleição de líder (ANTES: o exemplo do roteiro daria 409). O vetor da conta 0 continuou [11, 4, 3], e a sincronização foi aplicada (HTTP 200).

## Tarefa 9.5 no PowerShell (e2e/tarefa_9_5.ps1, Invoke-RestMethod real). O vetor da conta 30 avança 2 posições entre o depósito e o sucesso porque a agência registrou o conflito (SINCRONIZACAO_CONFLITO) entre os dois; esse evento não muda a conta, então o vetorAtual do 409 continua valendo

```
PS> Get-Date

Monday, 30 November 2026 20:44:24



PS> $login = Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}'

PS> $h = @{ Authorization = "Bearer $($login.token)" }

# 1. Cria a conta 30 e consulta o saldo: a resposta agora traz vetorAtual

PS> Invoke-RestMethod -Uri "http://localhost:4000/contas" -Method Post -Headers $h -ContentType "application/json" -Body '{"id":30,"saldoInicial":100}'

PS> $conta = Invoke-RestMethod -Uri "http://localhost:4000/contas/30" -Method Get -Headers $h

id         : 30
nomeAluno  : Ana
saldo      : 100
reservado  : 0
disponivel : 100
vetorAtual : {7, 4, 3}
dono       : ana


# 2. Deposito direto (a conta muda enquanto o app esta offline)

PS> Invoke-RestMethod -Uri "http://localhost:4000/contas/30/depositar" -Method Post -Headers $h -ContentType "application/json" -Body '{"valor":10}'

id         : 30
nomeAluno  : Ana
saldo      : 110
reservado  : 0
disponivel : 110
vetorAtual : {8, 4, 3}
dono       : ana


# 3. Sincroniza com o vetor ANTIGO (7,4,3): esperado 409

PS> Invoke-RestMethod -Uri "http://localhost:4000/contas/30/sincronizar" -Method Post -Headers $h -ContentType "application/json" -Body '{"vetorConhecido":[7,4,3],"tipo":"DEPOSITO","valor":25}'
HTTP 409 Conflict

erro           : Conflito detectado: o estado da conta mudou desde a última sincronização do app.
relacao        : ANTES
vetorConhecido : {7, 4, 3}
vetorAtual     : {8, 4, 3}


contaAtual: {"id":30,"nomeAluno":"Ana","saldo":110.0,"reservado":0.0,"disponivel":110.0,"vetorAtual":[8,4,3],"dono":"ana"}

# 5. Sincroniza de novo com o vetorAtual devolvido no 409: esperado sucesso

PS> Invoke-RestMethod -Uri "http://localhost:4000/contas/30/sincronizar" -Method Post -Headers $h -ContentType "application/json" -Body '{"vetorConhecido":[8,4,3],"tipo":"DEPOSITO","valor":25}'

id         : 30
nomeAluno  : Ana
saldo      : 135
reservado  : 0
disponivel : 135
vetorAtual : {10, 4, 3}
dono       : ana
```

## Pergunta 9.6-2: causa sem relação com a conta 0 x resultado do sync da conta 0 (HTTP real)

```
SYNC_VETOR=agencia  criar outra conta (6) na agência 0                   -> HTTP 409
SYNC_VETOR=agencia  depósito na conta 3 (mesma agência, mesma dona)      -> HTTP 409
SYNC_VETOR=agencia  crédito na conta 3 vindo da agência 1 (RabbitMQ)     -> HTTP 409
SYNC_VETOR=agencia  eleição de líder (a 2 cai e volta)                   -> HTTP 409
SYNC_VETOR=conta    criar outra conta (6) na agência 0                   -> HTTP 200
SYNC_VETOR=conta    depósito na conta 3 (mesma agência, mesma dona)      -> HTTP 200
SYNC_VETOR=conta    crédito na conta 3 vindo da agência 1 (RabbitMQ)     -> HTTP 200
SYNC_VETOR=conta    eleição de líder (a 2 cai e volta)                   -> HTTP 200
```
