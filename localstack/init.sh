#!/bin/sh
# Cria, dentro do LocalStack, os recursos "AWS" do ICEIBank (Sprint 4, Parte F).
# Rode a cada vez que o LocalStack subir (ele não guarda estado entre reinícios):
#   docker compose exec localstack sh /scripts/init.sh
#
# É o script da seção 10.5 do roteiro, com três acréscimos:
# - pode rodar de novo sem erro (cada recurso é criado só se ainda não existe, e
#   o código das funções é atualizado a partir dos .zip);
# - a segunda função, consultar-comprovante (Python), exposta por um API Gateway
#   REST em GET /comprovantes/{txId};
# - o API Gateway é criado com o id fixo "iceibank" (tag _custom_id_ do
#   LocalStack), para a URL não mudar a cada vez que o LocalStack sobe.
set -e
CONTA=000000000000
REGIAO=us-east-1
TOPICO_ARN=arn:aws:sns:$REGIAO:$CONTA:iceibank-transferencias-concluidas
FILA_ARN=arn:aws:sqs:$REGIAO:$CONTA:comprovantes
PAPEL_ARN=arn:aws:iam::$CONTA:role/lambda-role
API_ID=iceibank

# Os .zip vêm de serverless/build (montado em /serverless). Sem eles, o erro do
# AWS CLI ("Unable to load paramfile") não diz o que fazer.
for zip in gerar-comprovante consultar-comprovante; do
  if [ ! -f "/serverless/$zip.zip" ]; then
    echo "Falta /serverless/$zip.zip: rode serverless/empacotar.ps1 e depois este script de novo." >&2
    exit 1
  fi
done

echo "Criando (ou conferindo) tópico SNS, fila SQS e a inscrição entre eles..."
awslocal sns create-topic --name iceibank-transferencias-concluidas >/dev/null
awslocal sqs create-queue --queue-name comprovantes >/dev/null
# Como na ligação fila -> função (mais abaixo): a consulta vai para uma variável,
# para uma falha dela parar o script em vez de inscrever a fila de novo (o que
# duplicaria cada evento).
INSCRICOES=$(awslocal sns list-subscriptions-by-topic --topic-arn "$TOPICO_ARN" \
  --query "length(Subscriptions[?Endpoint=='$FILA_ARN'])" --output text) || {
  echo "Não consegui consultar a inscrição tópico -> fila." >&2; exit 1; }
if [ "$INSCRICOES" = "0" ]; then
  awslocal sns subscribe \
    --topic-arn "$TOPICO_ARN" \
    --protocol sqs \
    --notification-endpoint "$FILA_ARN" \
    --attributes RawMessageDelivery=true >/dev/null
fi

echo "Criando (ou conferindo) bucket S3 e tabela DynamoDB..."
awslocal s3api head-bucket --bucket iceibank-comprovantes >/dev/null 2>&1 \
  || awslocal s3 mb s3://iceibank-comprovantes
if ! awslocal dynamodb describe-table --table-name comprovantes >/dev/null 2>&1; then
  awslocal dynamodb create-table \
    --table-name comprovantes \
    --attribute-definitions AttributeName=txId,AttributeType=S \
    --key-schema AttributeName=txId,KeyType=HASH \
    --billing-mode PAY_PER_REQUEST >/dev/null
fi
awslocal dynamodb wait table-exists --table-name comprovantes

echo "Criando (ou atualizando) o papel (IAM) e as funções Lambda..."
awslocal iam get-role --role-name lambda-role >/dev/null 2>&1 \
  || awslocal iam create-role \
       --role-name lambda-role \
       --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}' >/dev/null

# funcao <nome> <runtime> <handler> <zip>: cria a função ou atualiza o código dela.
funcao() {
  if awslocal lambda get-function --function-name "$1" >/dev/null 2>&1; then
    # Se uma execução anterior parou com a função ainda "Pending", atualizar já
    # daria ResourceConflictException: espera ela ficar ativa antes.
    awslocal lambda wait function-active-v2 --function-name "$1"
    awslocal lambda update-function-code --function-name "$1" --zip-file "fileb://$4" >/dev/null
    awslocal lambda wait function-updated-v2 --function-name "$1"
  else
    awslocal lambda create-function \
      --function-name "$1" \
      --runtime "$2" \
      --handler "$3" \
      --role "$PAPEL_ARN" \
      --zip-file "fileb://$4" \
      --environment "Variables={BUCKET=iceibank-comprovantes,TABELA=comprovantes}" >/dev/null
  fi
  awslocal lambda wait function-active-v2 --function-name "$1"
}
funcao gerar-comprovante nodejs20.x index.handler /serverless/gerar-comprovante.zip
funcao consultar-comprovante python3.12 lambda_function.handler /serverless/consultar-comprovante.zip

echo "Ligando (ou conferindo) a fila à gerar-comprovante..."
# A contagem vai para uma variável: se o comando falhar dentro de $(...), o set -e
# não para o script, e a ligação seria pulada em silêncio.
LIGACOES=$(awslocal lambda list-event-source-mappings --function-name gerar-comprovante \
  --event-source-arn "$FILA_ARN" --query 'length(EventSourceMappings)' --output text) || {
  echo "Não consegui consultar a ligação fila -> gerar-comprovante." >&2; exit 1; }
if [ "$LIGACOES" = "0" ]; then
  awslocal lambda create-event-source-mapping \
    --function-name gerar-comprovante \
    --event-source-arn "$FILA_ARN" \
    --batch-size 5 \
    --function-response-types ReportBatchItemFailures >/dev/null
fi

echo "Criando (ou conferindo) o API Gateway (GET /comprovantes/{txId} -> consultar-comprovante)..."
# A API só está completa quando o estágio "prod" existe (é o último passo). Se uma
# execução anterior parou no meio, a API incompleta é apagada e criada de novo.
if ! awslocal apigateway get-stage --rest-api-id "$API_ID" --stage-name prod >/dev/null 2>&1; then
  awslocal apigateway delete-rest-api --rest-api-id "$API_ID" >/dev/null 2>&1 || true
  awslocal lambda remove-permission --function-name consultar-comprovante \
    --statement-id apigateway-get >/dev/null 2>&1 || true
  awslocal apigateway create-rest-api --name iceibank-comprovantes \
    --tags "{\"_custom_id_\":\"$API_ID\"}" >/dev/null
  RAIZ=$(awslocal apigateway get-resources --rest-api-id "$API_ID" --query "items[?path=='/'].id" --output text)
  COMPROVANTES=$(awslocal apigateway create-resource --rest-api-id "$API_ID" --parent-id "$RAIZ" \
    --path-part comprovantes --query id --output text)
  TXID=$(awslocal apigateway create-resource --rest-api-id "$API_ID" --parent-id "$COMPROVANTES" \
    --path-part '{txId}' --query id --output text)
  awslocal apigateway put-method --rest-api-id "$API_ID" --resource-id "$TXID" \
    --http-method GET --authorization-type NONE >/dev/null
  awslocal apigateway put-integration --rest-api-id "$API_ID" --resource-id "$TXID" \
    --http-method GET --type AWS_PROXY --integration-http-method POST \
    --uri "arn:aws:apigateway:$REGIAO:lambda:path/2015-03-31/functions/arn:aws:lambda:$REGIAO:$CONTA:function:consultar-comprovante/invocations" >/dev/null
  awslocal lambda add-permission --function-name consultar-comprovante \
    --statement-id apigateway-get --action lambda:InvokeFunction \
    --principal apigateway.amazonaws.com \
    --source-arn "arn:aws:execute-api:$REGIAO:$CONTA:$API_ID/*/GET/comprovantes/*" >/dev/null
  awslocal apigateway create-deployment --rest-api-id "$API_ID" --stage-name prod >/dev/null
fi

echo "Pronto. Comprovantes: GET http://localhost:4566/_aws/execute-api/$API_ID/prod/comprovantes/<txId>"
