# E2E Sprint 4 - Fase 5 (Parte F): nuvem local com LocalStack

Execução real em 01/12/2026 00:16:07 até 00:19:10 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 44/44 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | item 2: serverless/empacotar.ps1 gera os dois .zip (gerar-comprovante e consultar-comprovante) | OK | Name                      Length LastWriteTime ----                      ------ ------------- consultar-comprovante.zip   1574 01/12/2026 00:16:14 gerar-comprovante.zip       1281 01/12/2026 00:16:14 |
| 2 | item 3: as 3 agências e o LocalStack no ar; Bully na líder 2 | OK |  |
| 3 | item 3: /_localstack/health mostra disponíveis todos os serviços usados (SNS, SQS, Lambda, S3, DynamoDB, API Gateway, IAM, Logs) | OK | {'sns': 'available', 'sqs': 'available', 'lambda': 'available', 's3': 'available', 'dynamodb': 'available', 'apigateway': 'available', 'iam': 'available', 'logs': 'available'} |
| 4 | licença ativada com o token da conta (LOCALSTACK_AUTH_TOKEN do .env) | OK | versão 2026.11.1:49cd90b5, edição pro |
| 5 | item 4: init.sh cria tópico, fila, inscrição, bucket, tabela, papel, as duas funções, a ligação fila -> Lambda e o API Gateway | OK | a à gerar-comprovante... Criando o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)... Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId> |
| 6 | init.sh pode rodar de novo sem erro (idempotente) | OK | a à gerar-comprovante... Criando o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)... Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId> |
| 7 | rodar o init.sh duas vezes não duplica a inscrição SNS -> SQS | OK | 1 |
| 8 | item 5: transferência entre agências (0 -> 1, 100): 200 COMMIT | OK | {'txId': '8b6d47b4-0426-41d6-b485-0f8f6491684a', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfirmacao': [], 'coordenador': 2, 'vetorDeci |
| 9 | a coordenadora (2) registra NUVEM_EVENTO_PUBLICADO | OK | ['2PC_DECISAO_ENVIADA', '2PC_DECISAO_ENVIADA', 'NUVEM_EVENTO_PUBLICADO', '2PC_CONCLUIDA'] |
| 10 | o comprovante aparece no S3 (comprovantes/<txId>.json) com resultado COMMIT, valor, contas, coordenador e mensagem | OK | {'txId': '8b6d47b4-0426-41d6-b485-0f8f6491684a', 'resultado': 'COMMIT', 'idOrigem': 0, 'idDestino': 1, 'valor': 100, 'coordenador': 2, 'decididaEm': '2026-12-01T03:16:56.181745+00:00', 'emitidoEm': '2026-12-01T03:17:02.921Z', 'mensagem': 'Transferencia concluida.'} |
| 11 | e o índice no DynamoDB (tabela comprovantes, chave txId) | OK | {'emitidoEm': '2026-12-01T03:17:02.921Z', 'idDestino': '1', 'idOrigem': '0', 'resultado': 'COMMIT', 'txId': '8b6d47b4-0426-41d6-b485-0f8f6491684a', 'valor': '100'} |
| 12 | os comandos literais do item 5 mostram o comprovante (s3 ls e dynamodb scan) | OK | 2026-12-01 03:17:02        248 8b6d47b4-0426-41d6-b485-0f8f6491684a.json |
| 13 | item 6: transferência com saldo insuficiente: 422 ABORT | OK |  |
| 14 | o comprovante do ABORT existe no S3 e no DynamoDB, com resultado ABORT e a mensagem de não realizada | OK | {'txId': 'a823b058-b7cf-421e-a719-c68e85f6a62c', 'resultado': 'ABORT', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000, 'coordenador': 2, 'decididaEm': '2026-12-01T03:17:08.364503+00:00', 'emitidoEm': '2026-12-01T03:17:08.405Z', 'mensagem': 'Transferencia nao realizada.'} |
| 15 | item 7: GET /comprovantes/{txId} (API Gateway -> consultar-comprovante) com o txId real: 200, índice do DynamoDB e comprovante do S3 | OK | {"txId": "8b6d47b4-0426-41d6-b485-0f8f6491684a", "indice": {"emitidoEm": "2026-12-01T03:17:02.921Z", "idDestino": 1, "idOrigem": 0, "resultado": "COMMIT", "txId": "8b6d47b4-0426-41d6-b485-0f8f6491684a", "valor": 100}, "comprovante": {"txId": "8b6d47b4-0426-41d6-b485-0f8f6491684a", "resultado": "COMM |
| 16 | GET do ABORT: 200 com resultado ABORT | OK | {"txId": "a823b058-b7cf-421e-a719-c68e85f6a62c", "indice": {"emitidoEm": "2026-12-01T03:17:08.405Z", "idDestino": 1, "idOrigem": 0, "resultado": "ABORT", "txId": "a823b058-b7cf-421e-a719-c68e85f6a62c" |
| 17 | GET de um txId que não existe: 404 com mensagem | OK | {"erro": "Comprovante não encontrado.", "txId": "f4b6f084-fc92-4f35-955b-8b6d00c132fb"} |
| 18 | GET com txId fora do formato: 400 | OK | {"erro": "txId inválido.", "txId": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"} |
| 19 | a mesma consulta pelo PowerShell (Invoke-RestMethod) devolve o comprovante | OK | {   "txId": "8b6d47b4-0426-41d6-b485-0f8f6491684a",   "indice": {     "emitidoEm": "2026-12-01T03:17:02.921Z",     "idDestino": 1,     "idOrigem": 0,     "resul |
| 20 | 10.2: o mesmo evento entregue mais 2 vezes (publicado de novo no SNS) é processado sem duplicar: o índice no DynamoDB continua um só e com o emitidoEm da 1ª vez (attribute_not_exists) | OK | emitidoEm no DynamoDB 2026-12-01T03:17:02.921Z -> 2026-12-01T03:17:02.921Z; itens na tabela: 2 |
| 21 | 10.2: num lote com uma mensagem inválida, a válida é gravada e só a inválida volta para a fila (batchItemFailures) | OK | válida no DynamoDB: True; mensagens ainda na fila: 1 |
| 22 | o log da Lambda registra 'falha ao processar' para a mensagem inválida | OK | START RequestId: 581210d8-4243-4992-9469-829ab238a5d4 Version: $LATEST 	END RequestId: 581210d8-4243-4992-9469-829ab238a5d4 	REPORT RequestId: 581210d8-4243-4992-9469-829ab238a5d4	Duration: 95.39 ms	B |
| 23 | item 8: com o LocalStack parado, a transferência conclui normalmente (200 COMMIT), sem esperar a nuvem | OK | 200; 0.19 s |
| 24 | nos logs da coordenadora aparece NUVEM_PUBLICACAO_FALHOU | OK | {'txId': '4a9f141a-ade6-4685-9ae1-8fe515402f20', 'erro': 'EndpointConnectionError'} |
| 25 | item 8: com o LocalStack de volta (e o init.sh rodado de novo), o comprovante daquela transferência NÃO existe (404): o evento se perdeu, a publicação é melhor esforço | OK | 404 {"erro": "Comprovante não encontrado.", "txId": "4a9f141a-ade6-4685-9ae1-8fe515402f20"} |
| 26 | e os comprovantes de antes também sumiram: o LocalStack não guarda estado entre reinícios | OK | antes do init.sh, a API respondia 404; depois, 404 |
| 27 | com SNS: cenário 2 (1/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 28 | com SNS: cenário 2 (1/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 29 | com SNS: cenário 2 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 890.0/1110.0, pendentes [] |
| 30 | com SNS: cenário 2 (2/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '64af7920-dfd5-4662-a9c4-794408751725', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 31 | com SNS: cenário 2 (2/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 32 | com SNS: cenário 2 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 890.0/1110.0, pendentes [] |
| 33 | com SNS: cenário 2 (3/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '7c71c234-6e86-4077-b035-1a8f439c427a', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 34 | com SNS: cenário 2 (3/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 35 | com SNS: cenário 2 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 890.0/1110.0, pendentes [] |
| 36 | com SNS: cenário 3 (1/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 37 | com SNS: cenário 3 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 890.0/1110.0, pendentes [] |
| 38 | com SNS: cenário 3 (2/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '1f3e9423-d99b-4a09-b4fe-26024918fdbf', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 39 | com SNS: cenário 3 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 890.0/1110.0, pendentes [] |
| 40 | com SNS: cenário 3 (3/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '0c84690f-2565-4a14-a8ee-22c7b29ac38e', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 41 | com SNS: cenário 3 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 890.0/1110.0, pendentes [] |
| 42 | item 10: no cenário 2 (participante caiu) a coordenadora decidiu ABORT e o publicou: os 3 comprovantes ABORT existem | OK | ['e080ef0c-51ff-490d-9a15-10a7d838f83f', '64af7920-dfd5-4662-a9c4-794408751725', '7c71c234-6e86-4077-b035-1a8f439c427a'] |
| 43 | no cenário 3 (coordenadora caiu antes de decidir) o aborto presumido da recuperação NÃO é publicado: nenhum dos 3 tem comprovante (404). É o caso da Pergunta F3 | OK | [404, 404, 404] |
| 44 | fim da Fase 5: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 890.0/1110.0, pendentes [] |

## Observações e medições

- Da transferência até o comprovante no S3 (1ª execução da Lambda, com a partida a frio do ambiente de execução): 9.4 s.
- Na reentrega, o JSON do S3 é regravado (o PutObject não é condicional; o emitidoEm dele muda), e o índice do DynamoDB, não. O comprovante continua um só por txId.
- A mensagem inválida não tem fila de mensagens mortas (DLQ): sem o purge, ela voltaria para a fila para sempre. O teste limpa a fila e o comprovante de teste (lote-...) no fim do item.
- soma final 2000.0 (inicial 2000.0); reservas 0.0; pendentes []; contas 890.0/1110.0

## pwsh serverless/empacotar.ps1

```

Name                      Length LastWriteTime
----                      ------ -------------
consultar-comprovante.zip   1574 01/12/2026 00:16:14
gerar-comprovante.zip       1281 01/12/2026 00:16:14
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
Criando tópico SNS, fila SQS e a inscrição entre eles...
Criando bucket S3 e tabela DynamoDB...
make_bucket: iceibank-comprovantes
Criando o papel (IAM) e as funções Lambda...
Ligando a fila à gerar-comprovante...
Criando o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)...
Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId>
```

## docker compose exec localstack awslocal s3 ls s3://iceibank-comprovantes/comprovantes/

```
2026-12-01 03:17:02        248 8b6d47b4-0426-41d6-b485-0f8f6491684a.json
```

## docker compose exec localstack awslocal dynamodb scan --table-name comprovantes

```
----------------------------------------------------------------
|                             Scan                             |
+-----------+----------------------------------------+---------+
| resultado |                 txId                   |  valor  |
+-----------+----------------------------------------+---------+
|  COMMIT   |  8b6d47b4-0426-41d6-b485-0f8f6491684a  |  100    |
+-----------+----------------------------------------+---------+
```

## GET http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId do COMMIT>

```
{
  "txId": "8b6d47b4-0426-41d6-b485-0f8f6491684a",
  "indice": {
    "emitidoEm": "2026-12-01T03:17:02.921Z",
    "idDestino": 1,
    "idOrigem": 0,
    "resultado": "COMMIT",
    "txId": "8b6d47b4-0426-41d6-b485-0f8f6491684a",
    "valor": 100
  },
  "comprovante": {
    "txId": "8b6d47b4-0426-41d6-b485-0f8f6491684a",
    "resultado": "COMMIT",
    "idOrigem": 0,
    "idDestino": 1,
    "valor": 100,
    "coordenador": 2,
    "decididaEm": "2026-12-01T03:16:56.181745+00:00",
    "emitidoEm": "2026-12-01T03:17:02.921Z",
    "mensagem": "Transferencia concluida."
  }
}
```

## docker compose logs agencia-2 (NUVEM_*)

```
agencia-2-1  | [Vetor [7, 8, 17]] NUVEM_EVENTO_PUBLICADO {'txId': '8b6d47b4-0426-41d6-b485-0f8f6491684a', 'resultado': 'COMMIT'}
agencia-2-1  | [Vetor [11, 14, 32]] NUVEM_EVENTO_PUBLICADO {'txId': 'a823b058-b7cf-421e-a719-c68e85f6a62c', 'resultado': 'ABORT'}
agencia-2-1  | [Vetor [14, 16, 41]] NUVEM_PUBLICACAO_FALHOU {'txId': '4a9f141a-ade6-4685-9ae1-8fe515402f20', 'erro': 'EndpointConnectionError'}
```

## com SNS: Log do cenário 2 (repetição 1)

```
agencia-2-1 | [Vetor [18, 21, 53]] 2PC_INICIO {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0}
agencia-2-1 | [Vetor [18, 21, 54]] 2PC_PREPARAR_ENVIADO {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0}}
agencia-2-1 | [Vetor [18, 21, 55]] 2PC_PREPARAR_ENVIADO {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0}}
agencia-1-1 | [Vetor [18, 25, 55]] 2PC_VOTO_SIM {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [Vetor [22, 21, 54]] 2PC_VOTO_SIM {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
agencia-2-1 | [Vetor [18, 25, 57]] 2PC_VOTO_TIMEOUT {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'agencia': 0}
agencia-2-1 | [Vetor [18, 25, 58]] 2PC_DECISAO_ABORT {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [18, 25, 59]] 2PC_DECISAO_ENVIADA {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [18, 25, 60]] 2PC_DECISAO_ENVIADA {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [18, 27, 60]] 2PC_ABORT_APLICADO {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 1110.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [18, 27, 62]] NUVEM_EVENTO_PUBLICADO {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'resultado': 'ABORT'}
agencia-0-1 | INFO:     Application startup complete.
agencia-0-1 | [Vetor [24, 27, 63]] 2PC_ABORT_APLICADO {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 890.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [24, 27, 65]] 2PC_CONCLUIDA {'txId': 'e080ef0c-51ff-490d-9a15-10a7d838f83f', 'decisao': 'ABORT'}
```

## com SNS: Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [58, 68, 151]] 2PC_INICIO {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [58, 68, 152]] 2PC_PREPARAR_ENVIADO {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [58, 68, 153]] 2PC_PREPARAR_ENVIADO {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-1-1 | [Vetor [58, 73, 153]] 2PC_VOTO_SIM {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-0-1 | [Vetor [63, 68, 152]] 2PC_VOTO_SIM {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [58, 68, 154]] 2PC_ABORTO_PRESUMIDO {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.3:44842 - "GET /2pc/status/bbd97788-ad8a-4625-9a08-769ab1203862 HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [65, 68, 154]] 2PC_ABORT_APLICADO {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 890.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [58, 68, 158]] 2PC_DECISAO_ENVIADA {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [58, 68, 159]] 2PC_DECISAO_ENVIADA {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [58, 76, 159]] 2PC_ABORT_APLICADO {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1110.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [65, 76, 162]] 2PC_CONCLUIDA {'txId': 'bbd97788-ad8a-4625-9a08-769ab1203862', 'decisao': 'ABORT'}
```
