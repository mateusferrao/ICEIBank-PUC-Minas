# E2E Sprint 4 - Fase 5 (Parte F): nuvem local com LocalStack

Execução real em 01/12/2026 00:47:08 até 00:50:14 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 46/46 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | item 2: serverless/empacotar.ps1 gera os dois .zip (gerar-comprovante e consultar-comprovante) | OK | Name                      Length LastWriteTime ----                      ------ ------------- consultar-comprovante.zip   1888 01/12/2026 00:47:12 gerar-comprovante.zip       1281 01/12/2026 00:47:12 |
| 2 | item 3: as 3 agências e o LocalStack no ar; Bully na líder 2 | OK |  |
| 3 | item 3: /_localstack/health mostra disponíveis todos os serviços usados (SNS, SQS, Lambda, S3, DynamoDB, API Gateway, IAM, Logs) | OK | {'sns': 'available', 'sqs': 'available', 'lambda': 'available', 's3': 'available', 'dynamodb': 'available', 'apigateway': 'available', 'iam': 'available', 'logs': 'available'} |
| 4 | licença ativada com o token da conta (LOCALSTACK_AUTH_TOKEN do .env) | OK | versão 2026.11.1:49cd90b5, edição pro |
| 5 | item 4: init.sh cria tópico, fila, inscrição, bucket, tabela, papel, as duas funções, a ligação fila -> Lambda e o API Gateway | OK | vante... Criando (ou conferindo) o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)... Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId> |
| 6 | init.sh pode rodar de novo sem erro (idempotente) | OK | vante... Criando (ou conferindo) o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)... Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId> |
| 7 | rodar o init.sh duas vezes não duplica a inscrição SNS -> SQS | OK | 1 |
| 8 | item 5: transferência entre agências (0 -> 1, 100): 200 COMMIT | OK | {'txId': '1cc12c7d-ba60-4a22-b767-ab39cd6b3538', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfirmacao': [], 'coordenador': 2, 'vetorDeci |
| 9 | a coordenadora (2) registra NUVEM_EVENTO_PUBLICADO | OK | ['2PC_DECISAO_ENVIADA', '2PC_DECISAO_ENVIADA', '2PC_CONCLUIDA', 'NUVEM_EVENTO_PUBLICADO'] |
| 10 | o comprovante aparece no S3 (comprovantes/<txId>.json) com resultado COMMIT, valor, contas, coordenador e mensagem | OK | {'txId': '1cc12c7d-ba60-4a22-b767-ab39cd6b3538', 'resultado': 'COMMIT', 'idOrigem': 0, 'idDestino': 1, 'valor': 100, 'coordenador': 2, 'decididaEm': '2026-12-01T03:47:55.897Z', 'emitidoEm': '2026-12-01T03:48:00.396Z', 'mensagem': 'Transferencia concluida.'} |
| 11 | e o índice no DynamoDB (tabela comprovantes, chave txId) | OK | {'emitidoEm': '2026-12-01T03:48:00.396Z', 'idDestino': '1', 'idOrigem': '0', 'resultado': 'COMMIT', 'txId': '1cc12c7d-ba60-4a22-b767-ab39cd6b3538', 'valor': '100'} |
| 12 | os comandos do item 5 (s3 ls literal; dynamodb scan com --query/--output table só para caber na tela) mostram o comprovante | OK | 2026-12-01 03:48:00        240 1cc12c7d-ba60-4a22-b767-ab39cd6b3538.json |
| 13 | item 6: transferência com saldo insuficiente: 422 ABORT | OK |  |
| 14 | o comprovante do ABORT existe no S3 e no DynamoDB, com resultado ABORT e a mensagem de não realizada | OK | {'txId': '95a45a42-f4ca-4ad6-b24e-6805188b32be', 'resultado': 'ABORT', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000, 'coordenador': 2, 'decididaEm': '2026-12-01T03:48:06.223Z', 'emitidoEm': '2026-12-01T03:48:08.284Z', 'mensagem': 'Transferencia nao realizada.'} |
| 15 | item 7: GET /comprovantes/{txId} (API Gateway -> consultar-comprovante) com o txId real: 200, índice do DynamoDB e comprovante do S3 | OK | {"txId": "1cc12c7d-ba60-4a22-b767-ab39cd6b3538", "indice": {"emitidoEm": "2026-12-01T03:48:00.396Z", "idDestino": 1, "idOrigem": 0, "resultado": "COMMIT", "txId": "1cc12c7d-ba60-4a22-b767-ab39cd6b3538", "valor": 100}, "comprovante": {"txId": "1cc12c7d-ba60-4a22-b767-ab39cd6b3538", "resultado": "COMM |
| 16 | GET do ABORT: 200 com resultado ABORT | OK | {"txId": "95a45a42-f4ca-4ad6-b24e-6805188b32be", "indice": {"emitidoEm": "2026-12-01T03:48:08.284Z", "idDestino": 1, "idOrigem": 0, "resultado": "ABORT", "txId": "95a45a42-f4ca-4ad6-b24e-6805188b32be" |
| 17 | GET de um txId que não existe: 404 com mensagem | OK | {"erro": "Comprovante não encontrado.", "txId": "fc875ece-b73b-4b41-9619-803baeac2acd", "observacao": "O comprovante é gerado alguns segundos depois da transferência; se ela acabou de acontecer, tente de novo."} |
| 18 | GET com txId fora do formato: 400 | OK | {"erro": "txId inválido.", "txId": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"} |
| 19 | a mesma consulta pelo PowerShell (Invoke-RestMethod) devolve o comprovante | OK | {   "txId": "1cc12c7d-ba60-4a22-b767-ab39cd6b3538",   "indice": {     "emitidoEm": "2026-12-01T03:48:00.396Z",     "idDestino": 1,     "idOrigem": 0,     "resul |
| 20 | 10.2: o mesmo evento entregue mais 2 vezes (publicado de novo no SNS) é processado sem duplicar: o índice no DynamoDB continua um só e com o emitidoEm da 1ª vez (attribute_not_exists) | OK | emitidoEm no DynamoDB 2026-12-01T03:48:00.396Z -> 2026-12-01T03:48:00.396Z; itens na tabela: 2 |
| 21 | 10.2: num lote pela fila com uma mensagem inválida, a válida é gravada e só a inválida volta para a fila | OK | válida no DynamoDB: True; mensagens ainda na fila: 1 |
| 22 | o log da Lambda (CloudWatch Logs do LocalStack) registra 'falha ao processar' para a mensagem inválida | OK | 2026-12-01T03:48:18.486Z	910a879c-f83d-4428-af8a-61dd87f463b8	ERROR	falha ao processar fa18581a-4a7c-47c6-add7-b80142b98c51 SyntaxError: Unexpected token 'i', "isto nao e json" is not valid JSON |
| 23 | 10.2: invocando a gerar-comprovante com um lote de 2 registros (1 inválido), a resposta é {"batchItemFailures": [{"itemIdentifier": "msg-ruim"}]} e o registro válido é gravado | OK | {"batchItemFailures":[{"itemIdentifier":"msg-ruim"}]} |
| 24 | 10.3: com o LocalStack congelado (docker compose pause), a transferência responde na hora e a publicação desiste pelo timeout de leitura (2 s), sem nova tentativa | OK | resposta em 0.17 s; falha registrada até 2.4 s depois: {'txId': '94660ef8-e53f-4ad9-ba95-43ba11b88f2d', 'erro': 'ReadTimeoutError'} |
| 25 | item 8: com o LocalStack parado, a transferência conclui normalmente (200 COMMIT), sem esperar a nuvem | OK | 200; 0.19 s |
| 26 | nos logs da coordenadora aparece NUVEM_PUBLICACAO_FALHOU | OK | {'txId': '4540bf39-2ed9-4f42-8d0b-1c98e38077d5', 'erro': 'EndpointConnectionError'} |
| 27 | item 8: com o LocalStack de volta (e o init.sh rodado de novo), o comprovante daquela transferência NÃO existe (404): o evento se perdeu, a publicação é melhor esforço | OK | 404 {"erro": "Comprovante não encontrado.", "txId": "4540bf39-2ed9-4f42-8d0b-1c98e38077d5", "observacao": "O comprovante é g |
| 28 | e os comprovantes de antes também sumiram: o LocalStack não guarda estado entre reinícios | OK | antes do init.sh: 404 do LocalStack (a API ainda não existia); depois: 404 da consultar-comprovante |
| 29 | com SNS: cenário 2 (1/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 30 | com SNS: cenário 2 (1/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 31 | com SNS: cenário 2 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 32 | com SNS: cenário 2 (2/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '75f22e5e-90cb-43f9-9eda-8fa230985900', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 33 | com SNS: cenário 2 (2/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 34 | com SNS: cenário 2 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 35 | com SNS: cenário 2 (3/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': 'eaf4fe74-0683-4bf6-a41f-37c9e21da14f', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 36 | com SNS: cenário 2 (3/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 37 | com SNS: cenário 2 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 38 | com SNS: cenário 3 (1/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 39 | com SNS: cenário 3 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 40 | com SNS: cenário 3 (2/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '640e5a17-4b89-4b63-bf27-c23963adba26', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 41 | com SNS: cenário 3 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 42 | com SNS: cenário 3 (3/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '9b831eaa-c7de-48e4-b17f-d09c054c2b39', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 43 | com SNS: cenário 3 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |
| 44 | item 10: no cenário 2 (participante caiu) a coordenadora decidiu ABORT e o publicou: os 3 comprovantes ABORT existem | OK | ['71125ed8-befe-4534-a1d4-5b2115f8927c', '75f22e5e-90cb-43f9-9eda-8fa230985900', 'eaf4fe74-0683-4bf6-a41f-37c9e21da14f'] |
| 45 | no cenário 3 (coordenadora caiu antes de decidir) o aborto presumido da recuperação NÃO é publicado: nenhum evento NUVEM_* para esses txIds no log da coordenadora, e nenhum dos 3 tem comprovante (404). É o caso da Pergunta F3 | OK | API [404, 404, 404]; eventos NUVEM_* desses txIds: 0 |
| 46 | fim da Fase 5: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 880.0/1120.0, pendentes [] |

## Observações e medições

- Da transferência até o comprovante no S3 (1ª execução da Lambda, com a partida a frio do ambiente de execução): 7.0 s.
- Na reentrega, o JSON do S3 é regravado (o PutObject não é condicional; o emitidoEm dele muda), e o índice do DynamoDB, não. O comprovante continua um só por txId.
- A mensagem inválida não tem fila de mensagens mortas (DLQ): sem o purge, ela voltaria para a fila para sempre. O teste limpa a fila e o comprovante de teste (lote-...) no fim do item.
- soma final 2000.0 (inicial 2000.0); reservas 0.0; pendentes []; contas 880.0/1120.0

## pwsh serverless/empacotar.ps1

```

Name                      Length LastWriteTime
----                      ------ -------------
consultar-comprovante.zip   1888 01/12/2026 00:47:12
gerar-comprovante.zip       1281 01/12/2026 00:47:12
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
2026-12-01 03:48:00        240 1cc12c7d-ba60-4a22-b767-ab39cd6b3538.json
```

## docker compose exec localstack awslocal dynamodb scan --table-name comprovantes

```
----------------------------------------------------------------
|                             Scan                             |
+-----------+----------------------------------------+---------+
| resultado |                 txId                   |  valor  |
+-----------+----------------------------------------+---------+
|  COMMIT   |  1cc12c7d-ba60-4a22-b767-ab39cd6b3538  |  100    |
+-----------+----------------------------------------+---------+
```

## GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId do COMMIT>

```
{
  "txId": "1cc12c7d-ba60-4a22-b767-ab39cd6b3538",
  "indice": {
    "emitidoEm": "2026-12-01T03:48:00.396Z",
    "idDestino": 1,
    "idOrigem": 0,
    "resultado": "COMMIT",
    "txId": "1cc12c7d-ba60-4a22-b767-ab39cd6b3538",
    "valor": 100
  },
  "comprovante": {
    "txId": "1cc12c7d-ba60-4a22-b767-ab39cd6b3538",
    "resultado": "COMMIT",
    "idOrigem": 0,
    "idDestino": 1,
    "valor": 100,
    "coordenador": 2,
    "decididaEm": "2026-12-01T03:47:55.897Z",
    "emitidoEm": "2026-12-01T03:48:00.396Z",
    "mensagem": "Transferencia concluida."
  }
}
```

## docker compose logs agencia-2 (NUVEM_*)

```
agencia-2-1  | [Vetor [9, 10, 20]] NUVEM_EVENTO_PUBLICADO {'txId': '1cc12c7d-ba60-4a22-b767-ab39cd6b3538', 'resultado': 'COMMIT'}
agencia-2-1  | [Vetor [11, 14, 32]] NUVEM_EVENTO_PUBLICADO {'txId': '95a45a42-f4ca-4ad6-b24e-6805188b32be', 'resultado': 'ABORT'}
agencia-2-1  | [Vetor [16, 18, 44]] NUVEM_PUBLICACAO_FALHOU {'txId': '94660ef8-e53f-4ad9-ba95-43ba11b88f2d', 'erro': 'ReadTimeoutError'}
agencia-2-1  | [Vetor [20, 22, 56]] NUVEM_PUBLICACAO_FALHOU {'txId': '4540bf39-2ed9-4f42-8d0b-1c98e38077d5', 'erro': 'EndpointConnectionError'}
```

## com SNS: Log do cenário 2 (repetição 1)

```
agencia-2-1 | [Vetor [22, 25, 65]] 2PC_INICIO {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0}
agencia-2-1 | [Vetor [22, 25, 66]] 2PC_PREPARAR_ENVIADO {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0}}
agencia-2-1 | [Vetor [22, 25, 67]] 2PC_PREPARAR_ENVIADO {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0}}
agencia-1-1 | [Vetor [22, 29, 67]] 2PC_VOTO_SIM {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [Vetor [26, 25, 66]] 2PC_VOTO_SIM {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
agencia-2-1 | [Vetor [22, 29, 69]] 2PC_VOTO_TIMEOUT {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'agencia': 0}
agencia-2-1 | [Vetor [22, 29, 70]] 2PC_DECISAO_ABORT {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [22, 29, 71]] 2PC_DECISAO_ENVIADA {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [22, 29, 72]] 2PC_DECISAO_ENVIADA {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [22, 31, 72]] 2PC_ABORT_APLICADO {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 1120.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [22, 31, 74]] NUVEM_EVENTO_PUBLICADO {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'resultado': 'ABORT'}
agencia-0-1 | INFO:     Application startup complete.
agencia-0-1 | [Vetor [32, 34, 83]] 2PC_ABORT_APLICADO {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 880.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [32, 34, 85]] 2PC_CONCLUIDA {'txId': '71125ed8-befe-4534-a1d4-5b2115f8927c', 'decisao': 'ABORT'}
```

## com SNS: Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [60, 72, 163]] 2PC_INICIO {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [60, 72, 164]] 2PC_PREPARAR_ENVIADO {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [60, 72, 165]] 2PC_PREPARAR_ENVIADO {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-1-1 | [Vetor [60, 82, 165]] 2PC_VOTO_SIM {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-0-1 | [Vetor [66, 79, 164]] 2PC_VOTO_SIM {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [60, 72, 166]] 2PC_ABORTO_PRESUMIDO {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.4:43534 - "GET /2pc/status/ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8 HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [69, 87, 166]] 2PC_ABORT_APLICADO {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 880.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [60, 72, 170]] 2PC_DECISAO_ENVIADA {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [60, 72, 171]] 2PC_DECISAO_ENVIADA {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [60, 90, 171]] 2PC_ABORT_APLICADO {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1120.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [69, 90, 174]] 2PC_CONCLUIDA {'txId': 'ceb59a64-ca3d-4b02-a942-cfa06f3d2bb8', 'decisao': 'ABORT'}
```
