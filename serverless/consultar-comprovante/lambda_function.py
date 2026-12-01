"""Lambda "consultar-comprovante" (Sprint 4, Parte F, tarefa 10.6, item 7).

Exposta por um API Gateway REST (integração proxy): GET /comprovantes/{txId}.
Dado o txId de uma transferência, devolve o comprovante:
- 200 com o índice do DynamoDB (tabela `comprovantes`, chave txId) e o
  comprovante completo do S3 (`comprovantes/<txId>.json`), gravados pela
  Lambda `gerar-comprovante`;
- 404 se não existe comprovante para esse txId;
- 400 se o txId não tem o formato esperado;
- 503 se a tabela não existe (LocalStack reiniciado sem rodar o init.sh de novo);
- 500 se o JSON do S3 está corrompido.
Sem esses dois últimos, a exceção viraria um 502 genérico do API Gateway.

O DynamoDB devolve números como Decimal, que o json padrão não serializa: a
conversão fica em `_para_json`. No LocalStack, AWS_ENDPOINT_URL é injetado no
ambiente da função e o boto3 o usa sozinho; na AWS real ele não existe.
"""
from __future__ import annotations

import json
import os
import re
from decimal import Decimal

import boto3
from boto3.dynamodb.types import TypeDeserializer
from botocore.config import Config
from botocore.exceptions import ClientError

BUCKET = os.environ.get("BUCKET", "iceibank-comprovantes")
TABELA = os.environ.get("TABELA", "comprovantes")
TX_ID = re.compile(r"[A-Za-z0-9_-]{1,100}")  # o mesmo formato que as agências aceitam (models.TxId)
_DESSERIALIZAR = TypeDeserializer()

_clientes: dict = {}


def _s3():
    if "s3" not in _clientes:
        # Contra um endpoint local, o S3 precisa de endereçamento por caminho
        # (o mesmo forcePathStyle da gerar-comprovante).
        estilo = Config(s3={"addressing_style": "path"}) if os.environ.get("AWS_ENDPOINT_URL") else None
        _clientes["s3"] = boto3.client("s3", config=estilo)
    return _clientes["s3"]


def _dynamodb():
    if "dynamodb" not in _clientes:
        _clientes["dynamodb"] = boto3.client("dynamodb")
    return _clientes["dynamodb"]


def _para_json(valor):
    if isinstance(valor, Decimal):
        return int(valor) if valor == valor.to_integral_value() else float(valor)
    raise TypeError(f"tipo não serializável: {type(valor).__name__}")


def _resposta(status: int, corpo: dict) -> dict:
    return {"statusCode": status, "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps(corpo, default=_para_json, ensure_ascii=False)}


def handler(event, context):
    tx_id = ((event or {}).get("pathParameters") or {}).get("txId") or ""
    if not TX_ID.fullmatch(tx_id):
        return _resposta(400, {"erro": "txId inválido.", "txId": tx_id})

    try:
        item = _dynamodb().get_item(TableName=TABELA, Key={"txId": {"S": tx_id}}).get("Item")
    except ClientError as erro:
        if erro.response.get("Error", {}).get("Code") != "ResourceNotFoundException":
            raise
        # O LocalStack foi reiniciado e o init.sh ainda não rodou de novo.
        return _resposta(503, {"erro": f"A tabela {TABELA} não existe: rode o localstack/init.sh.", "txId": tx_id})
    if not item:
        return _resposta(404, {"erro": "Comprovante não encontrado.", "txId": tx_id,
                                "observacao": "O comprovante é gerado alguns segundos depois da transferência; "
                                              "se ela acabou de acontecer, tente de novo."})
    indice = {chave: _DESSERIALIZAR.deserialize(valor) for chave, valor in item.items()}

    try:
        objeto = _s3().get_object(Bucket=BUCKET, Key=f"comprovantes/{tx_id}.json")
        comprovante = json.loads(objeto["Body"].read())
    except ValueError:
        return _resposta(500, {"erro": "O comprovante gravado no S3 não é um JSON válido.", "txId": tx_id})
    except ClientError as erro:
        if erro.response.get("Error", {}).get("Code") not in ("NoSuchKey", "404"):
            raise
        comprovante = None  # o índice existe, mas o JSON não: devolve só o índice

    return _resposta(200, {"txId": tx_id, "indice": indice, "comprovante": comprovante})
