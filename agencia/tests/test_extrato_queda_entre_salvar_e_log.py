"""Auditoria final (bug 5): queda entre `duravel.salvar()` e `registro.registrar()`.

Depósito/saque (e a aplicação do 2PC no participante) gravam o estado e SÓ DEPOIS
escrevem o evento no log. Se a agência cai entre as duas coisas, o saldo mudou,
mas o evento nunca é escrito: o reenvio com a mesma chave devolve a resposta
guardada sem registrar nada, e a decisão reentregue do 2PC volta com aplicadas=0.
O /extrato (feito só do log) fica sem o movimento para sempre.
"""
from src.services.falhas import QuedaInjetada


def test_extrato_nao_perde_deposito_aplicado_quando_a_agencia_cai_antes_do_log(rede, monkeypatch):
    a0 = rede.subir(0)
    assert a0.post("/contas", json={"id": 0, "saldoInicial": 0}).status_code == 201
    registro = a0.app.state.registro
    original = registro.registrar

    def cai_no_log(tipo, vetor, detalhes):
        if tipo == "DEPOSITO":
            raise QuedaInjetada("caiu depois de salvar, antes do log")
        return original(tipo, vetor, detalhes)

    with monkeypatch.context() as m:
        m.setattr(registro, "registrar", cai_no_log)
        try:
            a0.post("/contas/0/depositar", json={"valor": 50}, headers={"Idempotency-Key": "dep-1"})
        except QuedaInjetada:
            pass
    a0 = rede.subir(0)  # reinício (mesma pasta de dados)
    r = a0.post("/contas/0/depositar", json={"valor": 50}, headers={"Idempotency-Key": "dep-1"})
    assert r.status_code == 200 and a0.get("/contas/0").json()["saldo"] == 50.0
    tipos = [e["tipo"] for e in a0.get("/contas/0/extrato").json()["eventos"]]
    assert "DEPOSITO" in tipos, f"saldo 50,00 mas o extrato não tem o depósito: {tipos}"
