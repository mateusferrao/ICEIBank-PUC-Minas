"""Lambda consultar-comprovante (Parte F, tarefa 10.6.7), testada sem rede:
os clientes do boto3 são trocados por Stubbers do botocore."""
from __future__ import annotations

import importlib.util
import io
import json
from pathlib import Path

import boto3
import pytest
from botocore.response import StreamingBody
from botocore.stub import Stubber

ARQUIVO = Path(__file__).resolve().parents[2] / "serverless" / "consultar-comprovante" / "lambda_function.py"


@pytest.fixture
def lambda_(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    spec = importlib.util.spec_from_file_location("consultar_comprovante", ARQUIVO)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    dynamo, s3 = boto3.client("dynamodb"), boto3.client("s3")
    modulo._clientes.update(dynamodb=dynamo, s3=s3)
    with Stubber(dynamo) as sd, Stubber(s3) as ss:
        yield modulo, sd, ss


def _evento(tx_id):
    return {"pathParameters": {"txId": tx_id}, "httpMethod": "GET"}


def _corpo(json_):
    texto = json.dumps(json_).encode()
    return StreamingBody(io.BytesIO(texto), len(texto))


def test_existe_devolve_200_com_indice_e_comprovante_e_converte_decimal(lambda_):
    modulo, sd, ss = lambda_
    sd.add_response("get_item", {"Item": {"txId": {"S": "tx-1"}, "resultado": {"S": "COMMIT"},
                                          "valor": {"N": "100"}, "taxa": {"N": "0.5"}}},
                    {"TableName": "comprovantes", "Key": {"txId": {"S": "tx-1"}}})
    ss.add_response("get_object", {"Body": _corpo({"txId": "tx-1", "mensagem": "Transferencia concluida."})},
                    {"Bucket": "iceibank-comprovantes", "Key": "comprovantes/tx-1.json"})
    r = modulo.handler(_evento("tx-1"), None)
    corpo = json.loads(r["body"])
    assert r["statusCode"] == 200 and r["headers"]["Content-Type"].startswith("application/json")
    assert corpo["indice"] == {"txId": "tx-1", "resultado": "COMMIT", "valor": 100, "taxa": 0.5}
    assert isinstance(corpo["indice"]["valor"], int)  # Decimal('100') vira 100, não 100.0 nem erro
    assert corpo["comprovante"]["mensagem"] == "Transferencia concluida."


def test_nao_existe_devolve_404(lambda_):
    modulo, sd, _ = lambda_
    sd.add_response("get_item", {}, {"TableName": "comprovantes", "Key": {"txId": {"S": "nada"}}})
    r = modulo.handler(_evento("nada"), None)
    corpo = json.loads(r["body"])
    assert r["statusCode"] == 404 and corpo["erro"] == "Comprovante não encontrado." and corpo["txId"] == "nada"
    assert "alguns segundos" in corpo["observacao"]


@pytest.mark.parametrize("tx_id", ["", "a/b", "x" * 101, "../comprovantes"])
def test_txid_invalido_devolve_400_sem_consultar_nada(lambda_, tx_id):
    modulo, sd, ss = lambda_
    r = modulo.handler(_evento(tx_id), None)
    assert r["statusCode"] == 400
    sd.assert_no_pending_responses()
    ss.assert_no_pending_responses()


def test_sem_path_parameters_devolve_400(lambda_):
    modulo, _, _ = lambda_
    assert modulo.handler({"pathParameters": None}, None)["statusCode"] == 400


def test_indice_sem_json_no_s3_devolve_so_o_indice(lambda_):
    modulo, sd, ss = lambda_
    sd.add_response("get_item", {"Item": {"txId": {"S": "tx-2"}, "resultado": {"S": "ABORT"}}},
                    {"TableName": "comprovantes", "Key": {"txId": {"S": "tx-2"}}})
    ss.add_client_error("get_object", service_error_code="NoSuchKey", http_status_code=404)
    r = modulo.handler(_evento("tx-2"), None)
    assert r["statusCode"] == 200 and json.loads(r["body"])["comprovante"] is None


def test_outro_erro_do_s3_nao_e_escondido(lambda_):
    modulo, sd, ss = lambda_
    sd.add_response("get_item", {"Item": {"txId": {"S": "tx-3"}}},
                    {"TableName": "comprovantes", "Key": {"txId": {"S": "tx-3"}}})
    ss.add_client_error("get_object", service_error_code="AccessDenied", http_status_code=403)
    with pytest.raises(Exception, match="AccessDenied"):
        modulo.handler(_evento("tx-3"), None)


def test_tabela_inexistente_devolve_503_com_o_que_fazer(lambda_):
    modulo, sd, _ = lambda_
    sd.add_client_error("get_item", service_error_code="ResourceNotFoundException", http_status_code=400)
    r = modulo.handler(_evento("tx-4"), None)
    assert r["statusCode"] == 503 and "init.sh" in json.loads(r["body"])["erro"]


def test_json_corrompido_no_s3_devolve_500_com_corpo(lambda_):
    modulo, sd, ss = lambda_
    sd.add_response("get_item", {"Item": {"txId": {"S": "tx-5"}}},
                    {"TableName": "comprovantes", "Key": {"txId": {"S": "tx-5"}}})
    ss.add_response("get_object", {"Body": StreamingBody(io.BytesIO(b"{quebrado"), 9)},
                    {"Bucket": "iceibank-comprovantes", "Key": "comprovantes/tx-5.json"})
    r = modulo.handler(_evento("tx-5"), None)
    assert r["statusCode"] == 500 and json.loads(r["body"])["txId"] == "tx-5"


def test_txid_com_sublinhado_e_aceito_como_nas_agencias(lambda_):
    """As agências aceitam '_' no txId (models.TxId, ex.: o "teste_1" do 6.5); a
    consulta precisa aceitar o mesmo formato, senão o comprovante existe e dá 400."""
    modulo, sd, _ = lambda_
    sd.add_response("get_item", {}, {"TableName": "comprovantes", "Key": {"txId": {"S": "teste_1"}}})
    assert modulo.handler(_evento("teste_1"), None)["statusCode"] == 404
