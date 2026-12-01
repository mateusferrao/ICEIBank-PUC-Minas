"""Auditoria final (bug 8): transacoes.py quebrava com traceback quando a resposta é JSON mas
não é o objeto esperado (lista, texto, ou campos faltando), em vez de mostrar
"resposta inválida" como já faz para corpo que não é JSON."""
import importlib.util
from pathlib import Path

import httpx
import pytest

spec = importlib.util.spec_from_file_location("transacoes", Path(__file__).resolve().parents[1] / "transacoes.py")
transacoes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transacoes)

AG = {"id": 0, "url": "http://127.0.0.1:1"}


@pytest.mark.parametrize("payload", [
    [],                                                     # JSON, mas lista
    "ok",                                                   # JSON, mas texto
    {"coordenacoes": [{"estado": "DECIDIDA"}]},             # coordenação sem txId
    {"participacoes": [{"txId": "abc"}]},                   # participação sem estado
    {"outbox": [{"evento": {}}]},                           # entrada do outbox sem txId
])
def test_payload_inesperado_nao_derruba_o_script(monkeypatch, payload):
    monkeypatch.setattr(transacoes.httpx, "get",
                        lambda *a, **k: httpx.Response(200, json=payload, request=httpx.Request("GET", AG["url"])))
    linhas = transacoes.mostrar(AG)  # não deve lançar exceção
    assert linhas and linhas[0].startswith("\n=== Agência 0")
