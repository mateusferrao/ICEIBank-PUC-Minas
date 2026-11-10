"""Testes da funcionalidade adicional: renúncia da líder (Sprint 3, D23 e D26).

Mesma rede falsa dos testes do Bully (3 agências reais no mesmo event loop).
"""
import asyncio

from src.services import auth_service
from tests.test_bully import aguardar, estavel, rodar, svc
from tests.test_bully import _log_temporario  # noqa: F401 (fixture autouse: log em pasta temporária)

RENUNCIA = {"renuncia_s": 0.8, "intervalo_renuncia_s": 1.0}


def operador() -> dict:
    return {"Authorization": f"Bearer {auth_service.emitir_token_usuario('operador', papel='operador')}"}


def cliente_ana() -> dict:
    return {"Authorization": f"Bearer {auth_service.emitir_token_usuario('ana')}"}


async def _tres(rede):
    await asyncio.gather(*(rede.subir(i, **RENUNCIA) for i in range(3)))
    await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="2 líder")
    return rede.bully(2).epoca_lider


def test_renuncia_a_1_assume_e_a_2_retoma_com_epocas_novas_iguais_nas_tres():
    async def cenario(rede):
        e = await _tres(rede)
        async with rede.cliente(2) as c:
            r = await c.post("/bully/renunciar", headers=operador())
        assert r.status_code == 200, r.text
        assert r.json()["recusandoLideranca"] is True and r.json()["candidatas"] == [0, 1]
        # A 1 assume (pelo heartbeat), e a 2 aceita o COORDENADOR de ID menor.
        await aguardar(lambda: rede.lideres() == {0: 1, 1: 1, 2: 1}, descricao="1 assume")
        assert {rede.bully(i).epoca_lider for i in range(3)} == {e + 1}
        assert rede.bully(2).recusando()
        # No fim do prazo, a 2 volta a ser candidata e retoma numa época nova.
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}) and rede.bully(2).epoca_lider == e + 2,
                       timeout=4, descricao="2 retoma")
        assert {rede.bully(i).epoca_lider for i in range(3)} == {e + 2}
        assert rede.eventos(2, "LIDER_RENUNCIOU")[0]["detalhes"]["operador"] == "operador"
        assert rede.eventos(2, "RENUNCIA_ENCERRADA")
        assert rede.eventos(0, "RENUNCIA_DETECTADA") or rede.eventos(1, "RENUNCIA_DETECTADA")
    rodar(cenario)


def test_durante_a_renuncia_a_lider_nova_nao_se_desmancha_por_ver_a_2_viva():
    async def cenario(rede):
        await _tres(rede)
        async with rede.cliente(2) as c:
            await c.post("/bully/renunciar", headers=operador())
        await aguardar(lambda: rede.lideres() == {0: 1, 1: 1, 2: 1}, descricao="1 assume")
        tornou = len(rede.eventos(1, "TORNOU_LIDER"))
        await asyncio.sleep(0.5)  # vários heartbeats com a 2 viva, mas recusando
        assert rede.lideres() == {0: 1, 1: 1, 2: 1}
        assert len(rede.eventos(1, "TORNOU_LIDER")) == tornou  # sem eleições repetidas
    rodar(cenario)


def test_sem_token_401_cliente_403_nao_lider_409_e_cooldown_429():
    async def cenario(rede):
        await _tres(rede)
        async with rede.cliente(2) as c:
            assert (await c.post("/bully/renunciar")).status_code == 401
            assert (await c.post("/bully/renunciar", headers=svc(1))).status_code == 401  # token de agência não serve
            r = await c.post("/bully/renunciar", headers=cliente_ana())
            assert r.status_code == 403, r.text
        async with rede.cliente(0) as c:
            r = await c.post("/bully/renunciar", headers=operador())
            assert r.status_code == 409 and "não é a líder" in r.json()["detail"]
        async with rede.cliente(2) as c:
            assert (await c.post("/bully/renunciar", headers=operador())).status_code == 200
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), timeout=4, descricao="2 retoma")
        async with rede.cliente(2) as c:
            r = await c.post("/bully/renunciar", headers=operador())
        assert r.status_code == 429, r.text
        assert int(r.headers["Retry-After"]) >= 1
        assert rede.lideres() == {0: 2, 1: 2, 2: 2}  # o 429 não mexeu em nada
    rodar(cenario)


def test_renuncia_recusada_quando_ninguem_pode_assumir():
    async def cenario(rede):
        await _tres(rede)
        await rede.derrubar(0)
        await rede.derrubar(1)
        await aguardar(lambda: rede.lideres() == {2: 2} and not rede.bully(2).estado()["emEleicao"],
                       descricao="só a 2")
        async with rede.cliente(2) as c:
            r = await c.post("/bully/renunciar", headers=operador())
        assert r.status_code == 409 and "sem líder" in r.json()["detail"], r.text
        assert rede.bully(2).lider == 2 and not rede.bully(2).recusando()
        assert not rede.eventos(2, "LIDER_RENUNCIOU")
    rodar(cenario)


def test_renuncia_da_1_quando_a_2_esta_fora_a_0_assume():
    async def cenario(rede):
        await _tres(rede)
        await rede.derrubar(2)
        await aguardar(lambda: estavel(rede, {0: 1, 1: 1}), timeout=4, descricao="1 líder")
        async with rede.cliente(1) as c:
            assert (await c.post("/bully/renunciar", headers=operador())).status_code == 200
        await aguardar(lambda: rede.lideres() == {0: 0, 1: 0}, descricao="0 assume")
        await aguardar(lambda: estavel(rede, {0: 1, 1: 1}), timeout=4, descricao="1 retoma")
    rodar(cenario)


def test_se_a_nova_lider_cai_durante_a_renuncia_a_0_assume_e_a_2_retoma_no_fim():
    async def cenario(rede):
        await _tres(rede)
        async with rede.cliente(2) as c:
            await c.post("/bully/renunciar", headers=operador())
        await aguardar(lambda: rede.lideres() == {0: 1, 1: 1, 2: 1}, descricao="1 assume")
        await rede.derrubar(1)
        await aguardar(lambda: rede.lideres() == {0: 0, 2: 0}, descricao="0 assume (a 2 ainda recusa)")
        await aguardar(lambda: estavel(rede, {0: 2, 2: 2}), timeout=4, descricao="2 retoma")
    rodar(cenario)


def test_login_do_operador_traz_o_papel_e_ele_nao_ve_contas():
    async def cenario(rede):
        await _tres(rede)
        async with rede.cliente(0) as c:
            r = await c.post("/auth/login", json={"usuario": "operador", "senha": "senha-operador"})
            assert r.status_code == 200 and r.json()["papel"] == "operador"
            tok = {"Authorization": f"Bearer {r.json()['token']}"}
            assert (await c.get("/contas", headers=tok)).json()["contas"] == []
            r = await c.post("/auth/login", json={"usuario": "ana", "senha": "senha-ana"})
            assert r.json()["papel"] == "cliente"
    rodar(cenario)
