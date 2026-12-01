import { S3Client, PutObjectCommand } from '@aws-sdk/client-s3';
import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import { DynamoDBDocumentClient, GetCommand, PutCommand } from '@aws-sdk/lib-dynamodb';

// Função Lambda acionada por uma fila SQS. Cada mensagem é o resultado de uma
// transferência (publicado pela agência coordenadora via SNS). Para cada uma:
//   1. grava o comprovante (JSON) em um bucket S3;
//   2. registra um índice no DynamoDB, com chave txId.
// SQS entrega "pelo menos uma vez", então a função precisa ser IDEMPOTENTE.
//
// Diferença do código do roteiro (auditoria final, bug 7; docs/sprint4/DECISOES.md):
// o índice no DynamoDB (escrita condicional) é gravado ANTES do S3, e o S3 recebe
// o comprovante com o emitidoEm do índice. Assim uma reentrega não troca o
// comprovante já emitido, e S3 e DynamoDB nunca divergem. Mensagem sem txId ou
// resultado válidos é descartada (com log), em vez de gravar "undefined.json" e
// voltar para a fila para sempre.
const BUCKET = process.env.BUCKET || 'iceibank-comprovantes';
const TABELA = process.env.TABELA || 'comprovantes';
const ENDPOINT = process.env.AWS_ENDPOINT_URL; // definido no LocalStack; ausente na AWS real

const s3 = new S3Client({ forcePathStyle: Boolean(ENDPOINT) });
const dynamo = DynamoDBDocumentClient.from(new DynamoDBClient({}));

const TX_ID = /^[A-Za-z0-9_-]{1,100}$/; // o mesmo formato que as agências aceitam

function montarComprovante(ev, emitidoEm) {
  return {
    ...ev,
    emitidoEm,
    mensagem: ev.resultado === 'COMMIT' ? 'Transferencia concluida.' : 'Transferencia nao realizada.',
  };
}

function lerEvento(corpo) {
  const externo = JSON.parse(corpo);
  // Sem "raw message delivery", o SNS embrulha o evento em um envelope com o campo Message.
  return externo.Message ? JSON.parse(externo.Message) : externo;
}

export async function handler(event) {
  const falhas = [];
  for (const registro of event.Records) {
    try {
      const ev = lerEvento(registro.body);
      if (typeof ev.txId !== 'string' || !TX_ID.test(ev.txId) || !['COMMIT', 'ABORT'].includes(ev.resultado)) {
        // Não adianta tentar de novo: a mensagem está errada. Descarta, com log.
        console.error('mensagem descartada (sem txId ou resultado validos)', registro.messageId, registro.body);
        continue;
      }
      let emitidoEm = new Date().toISOString();
      try {
        await dynamo.send(
          new PutCommand({
            TableName: TABELA,
            Item: { txId: ev.txId, resultado: ev.resultado, valor: ev.valor, idOrigem: ev.idOrigem, idDestino: ev.idDestino, emitidoEm },
            ConditionExpression: 'attribute_not_exists(txId)', // reentrega da mesma mensagem: ignora
          })
        );
      } catch (erro) {
        if (erro.name !== 'ConditionalCheckFailedException') throw erro;
        // Já emitido: vale o primeiro. O S3 é regravado com o mesmo conteúdo (repara
        // um S3 que falhou na 1ª vez), e um resultado diferente não troca nada.
        const { Item: existente } = await dynamo.send(new GetCommand({ TableName: TABELA, Key: { txId: ev.txId } }));
        if (!existente || existente.resultado !== ev.resultado) {
          console.warn('comprovante ja emitido com outro resultado; mantido o primeiro', ev.txId);
          continue;
        }
        emitidoEm = existente.emitidoEm;
      }
      await s3.send(
        new PutObjectCommand({
          Bucket: BUCKET,
          Key: `comprovantes/${ev.txId}.json`,
          Body: JSON.stringify(montarComprovante(ev, emitidoEm)),
          ContentType: 'application/json',
        })
      );
    } catch (erro) {
      console.error('falha ao processar', registro.messageId, erro);
      falhas.push({ itemIdentifier: registro.messageId }); // só esta mensagem volta para a fila
    }
  }
  return { batchItemFailures: falhas };
}
