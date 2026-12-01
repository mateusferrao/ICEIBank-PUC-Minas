# E2E Sprint 4 - Fase 5 (Parte F): nuvem local com LocalStack

Execução real em 01/12/2026 10:31:51 até 10:34:56 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 47/47 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | item 2: serverless/empacotar.ps1 gera os dois .zip (gerar-comprovante e consultar-comprovante) | OK | Name                      Length LastWriteTime ----                      ------ ------------- consultar-comprovante.zip   1917 01/12/2026 10:31:52 gerar-comprovante.zip       1881 01/12/2026 10:31:52 |
| 2 | item 3: as 3 agências e o LocalStack no ar; Bully na líder 2 | OK |  |
| 3 | item 3: /_localstack/health mostra disponíveis todos os serviços usados (SNS, SQS, Lambda, S3, DynamoDB, API Gateway, IAM, Logs) | OK | {'sns': 'available', 'sqs': 'available', 'lambda': 'available', 's3': 'available', 'dynamodb': 'available', 'apigateway': 'available', 'iam': 'available', 'logs': 'available'} |
| 4 | licença ativada com o token da conta (LOCALSTACK_AUTH_TOKEN do .env) | OK | versão 2026.11.1:49cd90b5, edição pro |
| 5 | item 4: init.sh cria tópico, fila, inscrição, bucket, tabela, papel, as duas funções, a ligação fila -> Lambda e o API Gateway | OK | vante... Criando (ou conferindo) o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)... Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId> |
| 6 | init.sh pode rodar de novo sem erro (idempotente) | OK | vante... Criando (ou conferindo) o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)... Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId> |
| 7 | rodar o init.sh duas vezes não duplica a inscrição SNS -> SQS | OK | 1 |
| 8 | item 5: transferência entre agências (0 -> 1, 100): 200 COMMIT | OK | {'txId': '7472f359-e3d5-4e06-a420-5d28c78e9e42', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfirmacao': [], 'coordenador': 2, 'vetorDeci |
| 9 | a coordenadora (2) registra NUVEM_EVENTO_PUBLICADO | OK | ['2PC_DECISAO_ENVIADA', '2PC_DECISAO_ENVIADA', '2PC_CONCLUIDA', 'NUVEM_EVENTO_PUBLICADO'] |
| 10 | o comprovante aparece no S3 (comprovantes/<txId>.json) com resultado COMMIT, valor, contas, coordenador e mensagem | OK | {'txId': '7472f359-e3d5-4e06-a420-5d28c78e9e42', 'resultado': 'COMMIT', 'idOrigem': 0, 'idDestino': 1, 'valor': 100, 'coordenador': 2, 'decididaEm': '2026-12-01T13:32:38.218Z', 'emitidoEm': '2026-12-01T13:32:40.597Z', 'mensagem': 'Transferencia concluida.'} |
| 11 | e o índice no DynamoDB (tabela comprovantes, chave txId) | OK | {'emitidoEm': '2026-12-01T13:32:40.597Z', 'idDestino': '1', 'idOrigem': '0', 'resultado': 'COMMIT', 'txId': '7472f359-e3d5-4e06-a420-5d28c78e9e42', 'valor': '100'} |
| 12 | os comandos do item 5 (s3 ls literal; dynamodb scan com --query/--output table só para caber na tela) mostram o comprovante | OK | 2026-12-01 13:32:40        240 7472f359-e3d5-4e06-a420-5d28c78e9e42.json |
| 13 | item 6: transferência com saldo insuficiente: 422 ABORT | OK |  |
| 14 | o comprovante do ABORT existe no S3 e no DynamoDB, com resultado ABORT e a mensagem de não realizada | OK | {'txId': '7d4950d3-66ef-4e9d-8e3e-1610a185649b', 'resultado': 'ABORT', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000, 'coordenador': 2, 'decididaEm': '2026-12-01T13:32:45.887Z', 'emitidoEm': '2026-12-01T13:32:46.311Z', 'mensagem': 'Transferencia nao realizada.'} |
| 15 | item 7: GET /comprovantes/{txId} (API Gateway -> consultar-comprovante) com o txId real: 200, índice do DynamoDB e comprovante do S3 | OK | {"txId": "7472f359-e3d5-4e06-a420-5d28c78e9e42", "indice": {"emitidoEm": "2026-12-01T13:32:40.597Z", "idDestino": 1, "idOrigem": 0, "resultado": "COMMIT", "txId": "7472f359-e3d5-4e06-a420-5d28c78e9e42", "valor": 100}, "comprovante": {"txId": "7472f359-e3d5-4e06-a420-5d28c78e9e42", "resultado": "COMM |
| 16 | GET do ABORT: 200 com resultado ABORT | OK | {"txId": "7d4950d3-66ef-4e9d-8e3e-1610a185649b", "indice": {"emitidoEm": "2026-12-01T13:32:46.311Z", "idDestino": 1, "idOrigem": 0, "resultado": "ABORT", "txId": "7d4950d3-66ef-4e9d-8e3e-1610a185649b" |
| 17 | GET de um txId que não existe: 404 com mensagem | OK | {"erro": "Comprovante não encontrado.", "txId": "efa452d0-ad2f-4e82-86a6-83f15f33d0f6", "observacao": "O comprovante é gerado alguns segundos depois da transferência; se ela acabou de acontecer, tente de novo."} |
| 18 | GET com txId fora do formato: 400 | OK | {"erro": "txId inválido.", "txId": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"} |
| 19 | a mesma consulta pelo PowerShell (Invoke-RestMethod) devolve o comprovante | OK | {   "txId": "7472f359-e3d5-4e06-a420-5d28c78e9e42",   "indice": {     "emitidoEm": "2026-12-01T13:32:40.597Z",     "idDestino": 1,     "idOrigem": 0,     "resul |
| 20 | 10.2: o mesmo evento entregue mais 2 vezes (publicado de novo no SNS) é processado sem duplicar: o índice no DynamoDB continua um só e com o emitidoEm da 1ª vez (attribute_not_exists) | OK | emitidoEm no DynamoDB 2026-12-01T13:32:40.597Z -> 2026-12-01T13:32:40.597Z; itens na tabela: 2 |
| 21 | 10.2: o comprovante no S3 também não muda na reentrega (mesmo emitidoEm do índice; auditoria final, bug 7: a Lambda grava o DynamoDB antes do S3) | OK | S3 2026-12-01T13:32:40.597Z -> 2026-12-01T13:32:40.597Z; DynamoDB 2026-12-01T13:32:40.597Z |
| 22 | 10.2: num lote pela fila com uma mensagem inválida, a válida é gravada e só a inválida volta para a fila | OK | válida no DynamoDB: True; mensagens ainda na fila: 1 |
| 23 | o log da Lambda (CloudWatch Logs do LocalStack) registra 'falha ao processar' para a mensagem inválida | OK | 2026-12-01T13:33:01.601Z	9b73c15f-2aed-41aa-825e-b9c77e36524a	ERROR	falha ao processar 46daa7d7-3901-47cb-a8cd-2c64d3d3fb39 SyntaxError: Unexpected token 'i', "isto nao e json" is not valid JSON |
| 24 | 10.2: invocando a gerar-comprovante com um lote de 2 registros (1 inválido), a resposta é {"batchItemFailures": [{"itemIdentifier": "msg-ruim"}]} e o registro válido é gravado | OK | {"batchItemFailures":[{"itemIdentifier":"msg-ruim"}]} |
| 25 | 10.3: com o LocalStack congelado (docker compose pause), a transferência responde na hora e a publicação desiste pelo timeout de leitura (2 s), sem nova tentativa | OK | resposta em 0.18 s; falha registrada até 2.4 s depois: {'txId': '7b735842-93dd-46ef-b165-98a94ae20005', 'erro': 'ReadTimeoutError', 'tentativa': 1} |
| 26 | item 8: com o LocalStack parado, a transferência conclui normalmente (200 COMMIT), sem esperar a nuvem | OK | 200; 0.21 s |
| 27 | nos logs da coordenadora aparece NUVEM_PUBLICACAO_FALHOU | OK | {'txId': '4f795a97-2d3c-44d7-af6e-24f5c3e4e4b7', 'erro': 'EndpointConnectionError', 'tentativa': 1} |
| 28 | item 8: com o LocalStack de volta (e o init.sh rodado de novo), o comprovante daquela transferência NÃO existe (404): o evento se perdeu, a publicação é melhor esforço | OK | 404 {"erro": "Comprovante não encontrado.", "txId": "4f795a97-2d3c-44d7-af6e-24f5c3e4e4b7", "observacao": "O comprovante é g |
| 29 | e os comprovantes de antes também sumiram: o LocalStack não guarda estado entre reinícios | OK | antes do init.sh: 404 do LocalStack (a API ainda não existia); depois: 404 da consultar-comprovante |
| 30 | com SNS: cenário 2 (1/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 31 | com SNS: cenário 2 (1/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (2PC_RESOLVIDA_POR_CONSULTA); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO', '2PC_RESOLVIDA_POR_CONSULTA'] |
| 32 | com SNS: cenário 2 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 33 | com SNS: cenário 2 (2/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '8a6be9a9-204b-4229-80d4-37e448579db8', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 34 | com SNS: cenário 2 (2/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (2PC_RESOLVIDA_POR_CONSULTA); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO', '2PC_RESOLVIDA_POR_CONSULTA'] |
| 35 | com SNS: cenário 2 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 36 | com SNS: cenário 2 (3/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': 'd26ac3bc-3fae-4136-abd5-81e6a75fe279', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 37 | com SNS: cenário 2 (3/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (2PC_RESOLVIDA_POR_CONSULTA); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO', '2PC_RESOLVIDA_POR_CONSULTA'] |
| 38 | com SNS: cenário 2 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 39 | com SNS: cenário 3 (1/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 40 | com SNS: cenário 3 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 41 | com SNS: cenário 3 (2/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': 'f5e12102-8ec5-4977-b302-f753a7b09753', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 42 | com SNS: cenário 3 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 43 | com SNS: cenário 3 (3/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '66a30188-3ae1-450f-8fae-3630c855a463', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 44 | com SNS: cenário 3 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 45 | item 10: no cenário 2 (participante caiu) a coordenadora decidiu ABORT e o publicou: os 3 comprovantes ABORT existem | OK | ['481df458-0c4d-4b53-a785-232c4d772e2c', '8a6be9a9-204b-4229-80d4-37e448579db8', 'd26ac3bc-3fae-4136-abd5-81e6a75fe279'] |
| 46 | no cenário 3 (coordenadora caiu antes de decidir) o aborto presumido da recuperação NÃO é publicado: nenhum evento NUVEM_* para esses txIds no log da coordenadora, e nenhum dos 3 tem comprovante (404). É o caso da Pergunta F3 | OK | API [404, 404, 404]; eventos NUVEM_* desses txIds: 0 |
| 47 | fim da Fase 5: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |

## Observações e medições

- Da transferência até o comprovante no S3 (1ª execução da Lambda, com a partida a frio do ambiente de execução): 4.5 s.
- A mensagem inválida não tem fila de mensagens mortas (DLQ): sem o purge, ela voltaria para a fila para sempre. O teste limpa a fila e o comprovante de teste (lote-...) no fim do item.
- soma final 2000.0 (inicial 2000.0); reservas 0.0; pendentes []; contas 880.0/1120.0

## pwsh serverless/empacotar.ps1

```

Name                      Length LastWriteTime
----                      ------ -------------
consultar-comprovante.zip   1917 01/12/2026 10:31:52
gerar-comprovante.zip       1881 01/12/2026 10:31:52
```

## Invoke-RestMethod http://localhost:4566/_localstack/health (serviços usados)

```
{
  "sns": "available",
  "sqs": "available",
  "lambda": "available",
  "s3": "available",
  "dynamodb": "available",
  "apigateway": "available",
  "iam": "available",
  "logs": "available"
}
```

## docker compose exec localstack sh /scripts/init.sh (1ª vez)

```
Criando (ou conferindo) tópico SNS, fila SQS e a inscrição entre eles...
Criando (ou conferindo) bucket S3 e tabela DynamoDB...
make_bucket: iceibank-comprovantes
Criando (ou atualizando) o papel (IAM) e as funções Lambda...
Ligando (ou conferindo) a fila à gerar-comprovante...
Criando (ou conferindo) o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)...
Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId>
```

## docker compose exec localstack awslocal s3 ls s3://iceibank-comprovantes/comprovantes/

```
2026-12-01 13:32:40        240 7472f359-e3d5-4e06-a420-5d28c78e9e42.json
```

## docker compose exec localstack awslocal dynamodb scan --table-name comprovantes

```
----------------------------------------------------------------
|                             Scan                             |
+-----------+----------------------------------------+---------+
| resultado |                 txId                   |  valor  |
+-----------+----------------------------------------+---------+
|  COMMIT   |  7472f359-e3d5-4e06-a420-5d28c78e9e42  |  100    |
+-----------+----------------------------------------+---------+
```

## GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId do COMMIT>

```
{
  "txId": "7472f359-e3d5-4e06-a420-5d28c78e9e42",
  "indice": {
    "emitidoEm": "2026-12-01T13:32:40.597Z",
    "idDestino": 1,
    "idOrigem": 0,
    "resultado": "COMMIT",
    "txId": "7472f359-e3d5-4e06-a420-5d28c78e9e42",
    "valor": 100
  },
  "comprovante": {
    "txId": "7472f359-e3d5-4e06-a420-5d28c78e9e42",
    "resultado": "COMMIT",
    "idOrigem": 0,
    "idDestino": 1,
    "valor": 100,
    "coordenador": 2,
    "decididaEm": "2026-12-01T13:32:38.218Z",
    "emitidoEm": "2026-12-01T13:32:40.597Z",
    "mensagem": "Transferencia concluida."
  }
}
```

## docker compose logs agencia-2 (NUVEM_*)

```
agencia-2-1  | [Vetor [6, 8, 16]] NUVEM_EVENTO_PUBLICADO {'txId': '7472f359-e3d5-4e06-a420-5d28c78e9e42', 'resultado': 'COMMIT', 'tentativa': 1}
agencia-2-1  | [Vetor [8, 12, 28]] NUVEM_EVENTO_PUBLICADO {'txId': '7d4950d3-66ef-4e9d-8e3e-1610a185649b', 'resultado': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [13, 16, 40]] NUVEM_PUBLICACAO_FALHOU {'txId': '7b735842-93dd-46ef-b165-98a94ae20005', 'erro': 'ReadTimeoutError', 'tentativa': 1}
agencia-2-1  | [Vetor [15, 18, 49]] NUVEM_PUBLICACAO_FALHOU {'txId': '4f795a97-2d3c-44d7-af6e-24f5c3e4e4b7', 'erro': 'EndpointConnectionError', 'tentativa': 1}
```

## com SNS: Log do cenário 2 (repetição 1)

```
agencia-2-1 | [Vetor [19, 23, 61]] 2PC_INICIO {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0}
agencia-2-1 | [Vetor [19, 23, 62]] 2PC_PREPARAR_ENVIADO {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0}}
agencia-2-1 | [Vetor [19, 23, 63]] 2PC_PREPARAR_ENVIADO {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0}}
agencia-1-1 | [Vetor [19, 27, 63]] 2PC_VOTO_SIM {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [Vetor [23, 23, 62]] 2PC_VOTO_SIM {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
agencia-2-1 | [Vetor [19, 27, 65]] 2PC_VOTO_TIMEOUT {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'agencia': 0}
agencia-2-1 | [Vetor [19, 27, 66]] 2PC_DECISAO_ABORT {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [19, 27, 67]] 2PC_DECISAO_ENVIADA {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [19, 27, 68]] 2PC_DECISAO_ENVIADA {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [19, 29, 68]] 2PC_ABORT_APLICADO {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 1120.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [19, 29, 70]] NUVEM_EVENTO_PUBLICADO {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'resultado': 'ABORT', 'tentativa': 1}
agencia-0-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.5:45858 - "GET /2pc/status/481df458-0c4d-4b53-a785-232c4d772e2c HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [25, 27, 66]] 2PC_ABORT_APLICADO {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 880.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [26, 27, 66]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'decisao': 'ABORT', 'coordenador': 2}
agencia-2-1 | [Vetor [28, 32, 81]] 2PC_CONCLUIDA {'txId': '481df458-0c4d-4b53-a785-232c4d772e2c', 'decisao': 'ABORT'}
```

## com SNS: Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [63, 70, 159]] 2PC_INICIO {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [63, 70, 160]] 2PC_PREPARAR_ENVIADO {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [63, 70, 161]] 2PC_PREPARAR_ENVIADO {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-1-1 | [Vetor [63, 75, 161]] 2PC_VOTO_SIM {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-0-1 | [Vetor [68, 70, 160]] 2PC_VOTO_SIM {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [63, 70, 162]] 2PC_ABORTO_PRESUMIDO {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | [Vetor [63, 70, 163]] 2PC_DECISAO_ENVIADA {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [63, 70, 164]] 2PC_DECISAO_ENVIADA {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [63, 77, 164]] 2PC_ABORT_APLICADO {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1120.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [70, 70, 163]] 2PC_ABORT_APLICADO {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 880.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [70, 77, 167]] 2PC_CONCLUIDA {'txId': '38ae6adb-f3a2-4773-8e60-50c18e4613c1', 'decisao': 'ABORT'}
agencia-2-1 | INFO:     172.18.0.5:58354 - "GET /2pc/status/38ae6adb-f3a2-4773-8e60-50c18e4613c1 HTTP/1.1" 200 OK
```
