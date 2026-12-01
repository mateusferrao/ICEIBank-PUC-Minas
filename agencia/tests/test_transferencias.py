"""Transferências (Sprint 4: toda transferência é um 2PC).

Os testes com várias agências e a líder do Bully estão em test_coordenador.py.
"""


def test_transferencia_local_mesma_agencia(cliente):
    # contas 0 e 3 pertencem ambas à agência 0 (3 % 3 == 0): ela participa duas vezes
    cliente.post("/contas", json={"id": 0, "saldoInicial": 100})
    cliente.post("/contas", json={"id": 3, "saldoInicial": 0})

    r = cliente.post("/transferencias", json={"idOrigem": 0, "idDestino": 3, "valor": 30})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["resultado"] == "COMMIT" and "2PC" in corpo["mensagem"] and corpo["txId"]
    assert corpo["contaOrigem"]["saldo"] == 70.0
    assert cliente.get("/contas/0").json()["saldo"] == 70.0
    assert cliente.get("/contas/3").json()["saldo"] == 30.0


def test_transferencia_local_saldo_insuficiente_aborta_com_422(cliente):
    cliente.post("/contas", json={"id": 0, "saldoInicial": 10})
    cliente.post("/contas", json={"id": 3, "saldoInicial": 0})
    r = cliente.post("/transferencias", json={"idOrigem": 0, "idDestino": 3, "valor": 50})
    assert r.status_code == 422
    corpo = r.json()
    assert corpo["resultado"] == "ABORT" and corpo["motivos"] == ["Saldo insuficiente."]
    assert "Saldo insuficiente" in corpo["detail"]
    c = cliente.get("/contas/0").json()
    assert (c["saldo"], c["reservado"]) == (10.0, 0.0)  # sem efeito residual


def test_destino_inexistente_mesma_agencia_404_antes_do_2pc(cliente):
    cliente.post("/contas", json={"id": 0, "saldoInicial": 100})
    # conta 3 é da agência 0 mas não existe -> 404 sem abrir transação
    r = cliente.post("/transferencias", json={"idOrigem": 0, "idDestino": 3, "valor": 30})
    assert r.status_code == 404
    assert cliente.get("/contas/0").json()["saldo"] == 100.0


def test_origem_igual_destino_400(cliente):
    cliente.post("/contas", json={"id": 0, "saldoInicial": 100})
    assert cliente.post("/transferencias", json={"idOrigem": 0, "idDestino": 0, "valor": 1}).status_code == 400
