# E2E da Fase 2: sincronização offline-first no backend (agências reais)

Execução real em 10/11/2026 11:52:50 até 11:53:02 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 15/15 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 9.5 passo 1: GET /contas/30 traz vetorAtual | OK |  |
| 2 | 9.5 passo 3: sincronizar com o vetor antigo devolve 409 com erro, vetorConhecido, vetorAtual e contaAtual | OK |  |
| 3 | 9.5 passo 5: sincronizar com o vetorAtual do 409 aplica; saldo final 100 + 10 + 25 = 135 | OK | 135.0 |
| 4 | D21: depósito em OUTRA conta + eleição de líder não causam 409 na conta 0 (vetor da conta) | OK | HTTP 200 |
| 5 | D21: a comparação do roteiro (vetor da agência) teria recusado (relação != IGUAIS) | OK | agência [10, 5, 3] -> [16, 11, 6] (ANTES) |
| 6 | duas pendências encadeadas (vetor da resposta anterior) aplicam sem 409 | OK |  |
| 7 | D22: /depositar com timeout reenviado pela fila (/sincronizar, mesma chave) aplica uma vez só | OK |  |
| 8 | mesma chave com outra operação -> 422 | OK |  |
| 9 | D25: transferência sincronizada da conta 0 (agência 0) para a 1 (agência 1, via RabbitMQ) | OK | Transferência publicada para a agência de destino (entrega assíncrona). |
| 10 | reenvio da transferência sincronizada não transfere de novo | OK |  |
| 11 | o crédito recebido mudou o vetor da conta 1 (um sync com vetor anterior daria 409) | OK |  |
| 12 | erros do /sincronizar: 401, 403, 404, 400 e 422 nos casos certos | OK | {'sem token': 401, 'conta de outro dono': 403, 'conta inexistente': 404, 'saldo insuficiente': 400, 'tipo inválido': 422, 'vetor de tamanho errado': 422, 'valor infinito': 422, 'transferência sem destino': 422} |
| 13 | 403 não vaza saldo nem contaAtual de quem não é dono | OK |  |
| 14 | GET /contas em cada agência lista só as contas de ana daquela partição | OK | {0: [0, 3, 30], 1: [], 2: []} |
| 15 | conciliação: conta 30 = 135; conta 0 = 100+10+5-15+20-30 = 90; conta 3 = 7; conta 1 = 30 | OK | {30: 135.0, 0: 90.0, 3: 7.0, 1: 30.0} |

## Observações e medições

- Medição D21: vetor da agência 0 foi de [10, 5, 3] para [16, 11, 6] só com um depósito na conta 3 e uma eleição de líder (ANTES: o exemplo do roteiro daria 409). O vetor da conta 0 continuou [9, 5, 3], e a sincronização foi aplicada (HTTP 200).

## Tarefa 9.5 no PowerShell (Invoke-RestMethod real)

```

Tuesday, 10 November 2026 11:52:56
--- 1. Cria a conta 30 e consulta: a resposta agora traz vetorAtual


id         : 30
nomeAluno  : Ana
saldo      : 100
vetorAtual : {5, 5, 3}
dono       : ana

--- 2. Deposito direto (mudanca 'enquanto o app estava offline')

id         : 30
nomeAluno  : Ana
saldo      : 110
vetorAtual : {6, 5, 3}
dono       : ana

--- 3. Sincroniza com o vetor ANTIGO (5,5,3): esperado 409
HTTP 409

erro           : Conflito detectado: o estado da conta mudou desde a última sin
                 cronização do app.
relacao        : ANTES
vetorConhecido : {5, 5, 3}
vetorAtual     : {6, 5, 3}

contaAtual: {"id":30,"nomeAluno":"Ana","saldo":110.0,"vetorAtual":[6,5,3],"dono":"ana"}
--- 5. Sincroniza de novo com o vetorAtual do 409: esperado sucesso

id         : 30
nomeAluno  : Ana
saldo      : 135
vetorAtual : {8, 5, 3}
dono       : ana
```
