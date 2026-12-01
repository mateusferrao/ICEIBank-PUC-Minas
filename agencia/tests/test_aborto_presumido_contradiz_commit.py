"""Auditoria final (bug 1): o aborto presumido da líder antiga contradiz o COMMIT da nova líder.

A líder 2 grava a coordenação PREPARANDO do txId T e cai ANTES de qualquer
"preparar" chegar aos participantes (nenhum deles fica ligado a ela). O cliente
recebe 503 RESULTADO_INCERTO e repete com a MESMA Idempotency-Key; a nova líder
(1) coordena T do zero e dá COMMIT (o dinheiro se move). Quando a 2 volta,
`recuperar()` grava ABORT presumido para T (e, com o outbox, gera um comprovante
ABORT para o mesmo txId). A partir daí, repetir com a mesma chave quando a 2 é a
líder devolve 422 "Transferência não realizada" para uma transferência que
ACONTECEU: o cliente pode repetir com outra chave e transferir duas vezes.
A entrega do ABORT presumido ainda recebe VINCULADA_A_OUTRO_COORDENADOR dos
participantes, e a 2 ignora essa prova de que a transação tem outra dona.
"""
from src.services import coordenador as coord_mod
from src.services.falhas import QuedaInjetada


def _saldo(cli, id_conta):
    return cli.get(f"/contas/{id_conta}").json()["saldo"]


def test_reenvio_depois_do_aborto_presumido_nao_contradiz_o_commit(rede, monkeypatch):
    a0, a1, a2 = rede.subir(0), rede.subir(1), rede.subir(2)
    assert a0.post("/contas", json={"id": 0, "saldoInicial": 100}).status_code == 201
    assert a1.post("/contas", json={"id": 1, "saldoInicial": 0}).status_code == 201
    corpo = {"idOrigem": 0, "idDestino": 1, "valor": 30}
    h = {"Idempotency-Key": "chave-T"}

    # 1) A líder 2 grava PREPARANDO e cai antes de mandar os "preparar".
    async def cai_antes_de_enviar(self, coord, p, vetor_esperado):
        raise QuedaInjetada("queda logo depois de gravar PREPARANDO")
    with monkeypatch.context() as m:
        m.setattr(coord_mod.Coordenador, "_pedir_voto", cai_antes_de_enviar)
        try:
            a2.post("/transferencias", json=corpo, headers=h)
        except QuedaInjetada:
            pass
    rede.derrubar(2)

    # 2) O cliente repete com a mesma chave; a nova líder (1) coordena: COMMIT.
    r = a1.post("/transferencias", json=corpo, headers=h)
    assert r.status_code == 200, r.text
    tx = r.json()["txId"]
    assert _saldo(a0, 0) == 70.0 and _saldo(a1, 1) == 30.0

    # 3) A 2 volta (recuperação do lifespan) e volta a ser a líder.
    a2 = rede.subir(2)
    a2.app.state.coordenador.recuperar()
    st = a2.app.state.coordenador.status_de(tx)

    # 4) O cliente repete de novo com a mesma chave pela líder 2.
    de_novo = a2.post("/transferencias", json=corpo, headers=h)
    assert _saldo(a0, 0) == 70.0  # o dinheiro já se moveu (COMMIT da 1)
    assert de_novo.status_code != 422, (
        f"a líder 2 responde {de_novo.status_code} {de_novo.json().get('codigos')} "
        f"'{de_novo.json().get('detail')}' para uma transferência COMMITADA; status_de={st}")
    # Depois da correção: a 2 descobre, ao entregar o ABORT presumido, que a 1 é a
    # dona do txId, e o cliente recebe o resultado real.
    assert de_novo.status_code == 200 and de_novo.json()["resultado"] == "COMMIT", de_novo.text
    st = a2.app.state.coordenador.status_de(tx)
    assert st.get("coordenadaPor") == 1
    assert tx not in a2.app.state.duravel.outbox  # o comprovante ABORT não é publicado
