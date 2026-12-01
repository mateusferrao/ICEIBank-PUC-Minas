"""Auditoria final (bug 3): /contas/{id}/sincronizar (TRANSFERENCIA) depois de um 503 RESULTADO_INCERTO.

A transferência sincronizada foi COMMITADA na líder, mas a resposta não chegou
(503 RESULTADO_INCERTO). O contrato diz: repita com a MESMA Idempotency-Key para
saber o resultado real. No /sincronizar, o reenvio compara o vetorConhecido com
o vetor da conta ANTES de consultar a transação: como o COMMIT mudou o vetor da
conta, o reenvio recebe 409 CONFLITO_VETOR, como se nada tivesse sido aplicado.
"""
from tests.test_bully import aguardar, estavel, rodar, _log_temporario  # noqa: F401
from tests.test_coordenador import auth, conta, criar, subir_tres


def test_reenvio_do_sync_transferencia_apos_resultado_incerto_devolve_o_resultado(monkeypatch):
    from src.controllers import transferencias_controller as tc
    monkeypatch.setattr(tc, "TIMEOUT_ENCAMINHAR_S", 0.3)
    monkeypatch.setattr(tc, "ESPERA_RESULTADO_INCERTO_S", 0.3)

    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        vetor = (await conta(rede, 0))["vetorAtual"]
        corpo = {"tipo": "TRANSFERENCIA", "valor": 10, "vetorConhecido": vetor, "idDestino": 1}
        h = {**auth(), "Idempotency-Key": "sync-incerta"}
        lider = next(hh for hh, a in rede.rot.apps.items() if a is rede.apps[2])
        rede.rot.atraso_resposta[lider] = 2.5
        async with rede.cliente(0) as c:
            r = await c.post("/contas/0/sincronizar", json=corpo, headers=h, timeout=20)
        assert r.status_code == 503 and r.json()["codigo"] == "RESULTADO_INCERTO", r.text
        del rede.rot.atraso_resposta[lider]
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), timeout=10, descricao="líder 2 de novo")
        await aguardar(lambda: rede.apps[0].state.contas.obter(0)["saldo_centavos"] == 9000, timeout=5,
                       descricao="COMMIT aplicado na origem")
        # O app repete com a MESMA chave e o MESMO corpo, como o 503 manda.
        async with rede.cliente(0) as c:
            de_novo = await c.post("/contas/0/sincronizar", json=corpo, headers=h, timeout=20)
        assert de_novo.status_code == 200, (de_novo.status_code, de_novo.json().get("codigo"))
        assert (await conta(rede, 0))["saldo"] == 90.0
    rodar(cenario)
