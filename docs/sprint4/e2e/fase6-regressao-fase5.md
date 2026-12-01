# E2E Sprint 4 - Fase 5 (Parte F): nuvem local com LocalStack

Execução real em 01/12/2026 09:39:19 até 09:42:24 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 46/46 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | item 2: serverless/empacotar.ps1 gera os dois .zip (gerar-comprovante e consultar-comprovante) | OK | Name                      Length LastWriteTime ----                      ------ ------------- consultar-comprovante.zip   1888 01/12/2026 09:39:25 gerar-comprovante.zip       1281 01/12/2026 09:39:25 |
| 2 | item 3: as 3 agências e o LocalStack no ar; Bully na líder 2 | OK |  |
| 3 | item 3: /_localstack/health mostra disponíveis todos os serviços usados (SNS, SQS, Lambda, S3, DynamoDB, API Gateway, IAM, Logs) | OK | {'sns': 'available', 'sqs': 'available', 'lambda': 'available', 's3': 'available', 'dynamodb': 'available', 'apigateway': 'available', 'iam': 'available', 'logs': 'available'} |
| 4 | licença ativada com o token da conta (LOCALSTACK_AUTH_TOKEN do .env) | OK | versão 2026.11.1:49cd90b5, edição pro |
| 5 | item 4: init.sh cria tópico, fila, inscrição, bucket, tabela, papel, as duas funções, a ligação fila -> Lambda e o API Gateway | OK | vante... Criando (ou conferindo) o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)... Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId> |
| 6 | init.sh pode rodar de novo sem erro (idempotente) | OK | vante... Criando (ou conferindo) o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)... Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId> |
| 7 | rodar o init.sh duas vezes não duplica a inscrição SNS -> SQS | OK | 1 |
| 8 | item 5: transferência entre agências (0 -> 1, 100): 200 COMMIT | OK | {'txId': 'f4b80bb4-41ac-4df7-a88a-ca198071afc0', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfirmacao': [], 'coordenador': 2, 'vetorDeci |
| 9 | a coordenadora (2) registra NUVEM_EVENTO_PUBLICADO | OK | ['2PC_DECISAO_ENVIADA', '2PC_DECISAO_ENVIADA', '2PC_CONCLUIDA', 'NUVEM_EVENTO_PUBLICADO'] |
| 10 | o comprovante aparece no S3 (comprovantes/<txId>.json) com resultado COMMIT, valor, contas, coordenador e mensagem | OK | {'txId': 'f4b80bb4-41ac-4df7-a88a-ca198071afc0', 'resultado': 'COMMIT', 'idOrigem': 0, 'idDestino': 1, 'valor': 100, 'coordenador': 2, 'decididaEm': '2026-12-01T12:40:11.091Z', 'emitidoEm': '2026-12-01T12:40:12.912Z', 'mensagem': 'Transferencia concluida.'} |
| 11 | e o índice no DynamoDB (tabela comprovantes, chave txId) | OK | {'emitidoEm': '2026-12-01T12:40:12.912Z', 'idDestino': '1', 'idOrigem': '0', 'resultado': 'COMMIT', 'txId': 'f4b80bb4-41ac-4df7-a88a-ca198071afc0', 'valor': '100'} |
| 12 | os comandos do item 5 (s3 ls literal; dynamodb scan com --query/--output table só para caber na tela) mostram o comprovante | OK | 2026-12-01 12:40:12        240 f4b80bb4-41ac-4df7-a88a-ca198071afc0.json |
| 13 | item 6: transferência com saldo insuficiente: 422 ABORT | OK |  |
| 14 | o comprovante do ABORT existe no S3 e no DynamoDB, com resultado ABORT e a mensagem de não realizada | OK | {'txId': '1a6c997e-9cd9-4218-a0b7-0527bee91db6', 'resultado': 'ABORT', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000, 'coordenador': 2, 'decididaEm': '2026-12-01T12:40:18.243Z', 'emitidoEm': '2026-12-01T12:40:18.454Z', 'mensagem': 'Transferencia nao realizada.'} |
| 15 | item 7: GET /comprovantes/{txId} (API Gateway -> consultar-comprovante) com o txId real: 200, índice do DynamoDB e comprovante do S3 | OK | {"txId": "f4b80bb4-41ac-4df7-a88a-ca198071afc0", "indice": {"emitidoEm": "2026-12-01T12:40:12.912Z", "idDestino": 1, "idOrigem": 0, "resultado": "COMMIT", "txId": "f4b80bb4-41ac-4df7-a88a-ca198071afc0", "valor": 100}, "comprovante": {"txId": "f4b80bb4-41ac-4df7-a88a-ca198071afc0", "resultado": "COMM |
| 16 | GET do ABORT: 200 com resultado ABORT | OK | {"txId": "1a6c997e-9cd9-4218-a0b7-0527bee91db6", "indice": {"emitidoEm": "2026-12-01T12:40:18.454Z", "idDestino": 1, "idOrigem": 0, "resultado": "ABORT", "txId": "1a6c997e-9cd9-4218-a0b7-0527bee91db6" |
| 17 | GET de um txId que não existe: 404 com mensagem | OK | {"erro": "Comprovante não encontrado.", "txId": "9c19606f-0cec-4acf-bc11-94bac055e8ca", "observacao": "O comprovante é gerado alguns segundos depois da transferência; se ela acabou de acontecer, tente de novo."} |
| 18 | GET com txId fora do formato: 400 | OK | {"erro": "txId inválido.", "txId": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"} |
| 19 | a mesma consulta pelo PowerShell (Invoke-RestMethod) devolve o comprovante | OK | {   "txId": "f4b80bb4-41ac-4df7-a88a-ca198071afc0",   "indice": {     "emitidoEm": "2026-12-01T12:40:12.912Z",     "idDestino": 1,     "idOrigem": 0,     "resul |
| 20 | 10.2: o mesmo evento entregue mais 2 vezes (publicado de novo no SNS) é processado sem duplicar: o índice no DynamoDB continua um só e com o emitidoEm da 1ª vez (attribute_not_exists) | OK | emitidoEm no DynamoDB 2026-12-01T12:40:12.912Z -> 2026-12-01T12:40:12.912Z; itens na tabela: 2 |
| 21 | 10.2: num lote pela fila com uma mensagem inválida, a válida é gravada e só a inválida volta para a fila | OK | válida no DynamoDB: True; mensagens ainda na fila: 1 |
| 22 | o log da Lambda (CloudWatch Logs do LocalStack) registra 'falha ao processar' para a mensagem inválida | OK | 2026-12-01T12:40:28.131Z	fcbf5388-302a-4aa4-ba7c-417d023e5c74	ERROR	falha ao processar c9eb1e2e-b13b-494a-9de2-10efea1f92d1 SyntaxError: Unexpected token 'i', "isto nao e json" is not valid JSON |
| 23 | 10.2: invocando a gerar-comprovante com um lote de 2 registros (1 inválido), a resposta é {"batchItemFailures": [{"itemIdentifier": "msg-ruim"}]} e o registro válido é gravado | OK | {"batchItemFailures":[{"itemIdentifier":"msg-ruim"}]} |
| 24 | 10.3: com o LocalStack congelado (docker compose pause), a transferência responde na hora e a publicação desiste pelo timeout de leitura (2 s), sem nova tentativa | OK | resposta em 0.19 s; falha registrada até 2.4 s depois: {'txId': '30321888-2464-47a3-8f85-e55147fb7807', 'erro': 'ReadTimeoutError', 'tentativa': 1} |
| 25 | item 8: com o LocalStack parado, a transferência conclui normalmente (200 COMMIT), sem esperar a nuvem | OK | 200; 0.21 s |
| 26 | nos logs da coordenadora aparece NUVEM_PUBLICACAO_FALHOU | OK | {'txId': '9ef160a7-a738-4e38-acdf-beebd8441583', 'erro': 'EndpointConnectionError', 'tentativa': 1} |
| 27 | item 8: com o LocalStack de volta (e o init.sh rodado de novo), o comprovante daquela transferência NÃO existe (404): o evento se perdeu, a publicação é melhor esforço | OK | 404 {"erro": "Comprovante não encontrado.", "txId": "9ef160a7-a738-4e38-acdf-beebd8441583", "observacao": "O comprovante é g |
| 28 | e os comprovantes de antes também sumiram: o LocalStack não guarda estado entre reinícios | OK | antes do init.sh: 404 do LocalStack (a API ainda não existia); depois: 404 da consultar-comprovante |
| 29 | com SNS: cenário 2 (1/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 30 | com SNS: cenário 2 (1/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 31 | com SNS: cenário 2 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 32 | com SNS: cenário 2 (2/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '815a1012-3f51-4351-82bf-6404220d8c73', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 33 | com SNS: cenário 2 (2/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 34 | com SNS: cenário 2 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 35 | com SNS: cenário 2 (3/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': 'e5ed2ebd-a67c-45c2-ae6d-2c4f31852194', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 36 | com SNS: cenário 2 (3/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 37 | com SNS: cenário 2 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 38 | com SNS: cenário 3 (1/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 39 | com SNS: cenário 3 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 40 | com SNS: cenário 3 (2/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '7fc9150b-409c-4501-b9e4-385346ecd017', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 41 | com SNS: cenário 3 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 42 | com SNS: cenário 3 (3/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': 'd7236cf3-20ca-4694-8442-95e979bb73f5', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 43 | com SNS: cenário 3 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 44 | item 10: no cenário 2 (participante caiu) a coordenadora decidiu ABORT e o publicou: os 3 comprovantes ABORT existem | OK | ['491723dc-607d-4166-9f56-7c2eccde7243', '815a1012-3f51-4351-82bf-6404220d8c73', 'e5ed2ebd-a67c-45c2-ae6d-2c4f31852194'] |
| 45 | no cenário 3 (coordenadora caiu antes de decidir) o aborto presumido da recuperação NÃO é publicado: nenhum evento NUVEM_* para esses txIds no log da coordenadora, e nenhum dos 3 tem comprovante (404). É o caso da Pergunta F3 | OK | API [404, 404, 404]; eventos NUVEM_* desses txIds: 0 |
| 46 | fim da Fase 5: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |

## Observações e medições

- Da transferência até o comprovante no S3 (1ª execução da Lambda, com a partida a frio do ambiente de execução): 4.4 s.
- Na reentrega, o JSON do S3 é regravado (o PutObject não é condicional; o emitidoEm dele muda), e o índice do DynamoDB, não. O comprovante continua um só por txId.
- A mensagem inválida não tem fila de mensagens mortas (DLQ): sem o purge, ela voltaria para a fila para sempre. O teste limpa a fila e o comprovante de teste (lote-...) no fim do item.
- soma final 2000.0 (inicial 2000.0); reservas 0.0; pendentes []; contas 880.0/1120.0

## pwsh serverless/empacotar.ps1

```

Name                      Length LastWriteTime
----                      ------ -------------
consultar-comprovante.zip   1888 01/12/2026 09:39:25
gerar-comprovante.zip       1281 01/12/2026 09:39:25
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
2026-12-01 12:40:12        240 f4b80bb4-41ac-4df7-a88a-ca198071afc0.json
```

## docker compose exec localstack awslocal dynamodb scan --table-name comprovantes

```
----------------------------------------------------------------
|                             Scan                             |
+-----------+----------------------------------------+---------+
| resultado |                 txId                   |  valor  |
+-----------+----------------------------------------+---------+
|  COMMIT   |  f4b80bb4-41ac-4df7-a88a-ca198071afc0  |  100    |
+-----------+----------------------------------------+---------+
```

## GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId do COMMIT>

```
{
  "txId": "f4b80bb4-41ac-4df7-a88a-ca198071afc0",
  "indice": {
    "emitidoEm": "2026-12-01T12:40:12.912Z",
    "idDestino": 1,
    "idOrigem": 0,
    "resultado": "COMMIT",
    "txId": "f4b80bb4-41ac-4df7-a88a-ca198071afc0",
    "valor": 100
  },
  "comprovante": {
    "txId": "f4b80bb4-41ac-4df7-a88a-ca198071afc0",
    "resultado": "COMMIT",
    "idOrigem": 0,
    "idDestino": 1,
    "valor": 100,
    "coordenador": 2,
    "decididaEm": "2026-12-01T12:40:11.091Z",
    "emitidoEm": "2026-12-01T12:40:12.912Z",
    "mensagem": "Transferencia concluida."
  }
}
```

## docker compose logs agencia-2 (NUVEM_*)

```
agencia-2-1  | [Vetor [6, 8, 16]] NUVEM_EVENTO_PUBLICADO {'txId': 'f4b80bb4-41ac-4df7-a88a-ca198071afc0', 'resultado': 'COMMIT', 'tentativa': 1}
agencia-2-1  | [Vetor [8, 10, 26]] NUVEM_EVENTO_PUBLICADO {'txId': '1a6c997e-9cd9-4218-a0b7-0527bee91db6', 'resultado': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [13, 16, 40]] NUVEM_PUBLICACAO_FALHOU {'txId': '30321888-2464-47a3-8f85-e55147fb7807', 'erro': 'ReadTimeoutError', 'tentativa': 1}
agencia-2-1  | [Vetor [15, 18, 49]] NUVEM_PUBLICACAO_FALHOU {'txId': '9ef160a7-a738-4e38-acdf-beebd8441583', 'erro': 'EndpointConnectionError', 'tentativa': 1}
```

## com SNS: Log do cenário 2 (repetição 1)

```
agencia-2-1 | [Vetor [19, 23, 61]] 2PC_INICIO {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0}
agencia-2-1 | [Vetor [19, 23, 62]] 2PC_PREPARAR_ENVIADO {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0}}
agencia-2-1 | [Vetor [19, 23, 63]] 2PC_PREPARAR_ENVIADO {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0}}
agencia-1-1 | [Vetor [19, 27, 63]] 2PC_VOTO_SIM {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [Vetor [23, 23, 62]] 2PC_VOTO_SIM {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
agencia-2-1 | [Vetor [19, 27, 65]] 2PC_VOTO_TIMEOUT {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'agencia': 0}
agencia-2-1 | [Vetor [19, 27, 66]] 2PC_DECISAO_ABORT {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [19, 27, 67]] 2PC_DECISAO_ENVIADA {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [19, 27, 68]] 2PC_DECISAO_ENVIADA {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [19, 29, 68]] 2PC_ABORT_APLICADO {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 1120.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [19, 29, 70]] NUVEM_EVENTO_PUBLICADO {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'resultado': 'ABORT', 'tentativa': 1}
agencia-0-1 | INFO:     Application startup complete.
agencia-0-1 | [Vetor [25, 29, 71]] 2PC_ABORT_APLICADO {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 880.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [25, 29, 73]] 2PC_CONCLUIDA {'txId': '491723dc-607d-4166-9f56-7c2eccde7243', 'decisao': 'ABORT'}
```

## com SNS: Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [55, 65, 151]] 2PC_INICIO {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [55, 65, 152]] 2PC_PREPARAR_ENVIADO {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [55, 65, 153]] 2PC_PREPARAR_ENVIADO {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-1-1 | [Vetor [55, 75, 153]] 2PC_VOTO_SIM {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-0-1 | [Vetor [61, 72, 152]] 2PC_VOTO_SIM {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [55, 65, 154]] 2PC_ABORTO_PRESUMIDO {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.5:56086 - "GET /2pc/status/2c142d39-a697-4e87-992d-d0954bb8121a HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [63, 72, 154]] 2PC_ABORT_APLICADO {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 880.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [55, 65, 158]] 2PC_DECISAO_ENVIADA {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [55, 65, 159]] 2PC_DECISAO_ENVIADA {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [55, 78, 159]] 2PC_ABORT_APLICADO {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1120.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [63, 78, 162]] 2PC_CONCLUIDA {'txId': '2c142d39-a697-4e87-992d-d0954bb8121a', 'decisao': 'ABORT'}
```
