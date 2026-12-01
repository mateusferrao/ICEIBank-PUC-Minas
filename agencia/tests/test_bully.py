"""Testes do Bully (Sprint 3, Partes A e B).

As 3 agências rodam de verdade (app FastAPI, lifespan, ServicoBully e relógio
vetorial), todas no mesmo event loop. A rede entre elas é um transporte HTTP falso
(`RoteadorAsgi`) que entrega cada requisição direto para a app da agência de
destino. Para "derrubar" uma agência, o roteador passa a recusar conexões com ela,
o mesmo efeito de fechar o terminal. Para deixá-la lenta, ele atrasa as respostas.

Os tempos são encurtados (timeout de 0,2 s, heartbeat de 0,1 s) para os testes
rodarem rápido. A lógica é a mesma que roda com 1 s / 3 s.
"""
import asyncio
from contextlib import AsyncExitStack

import httpx
import pytest
from fastapi import FastAPI

from src import config
from src.main import criar_app
from src.services import auth_service

TEMPOS = {"timeout": 0.2, "intervalo_heartbeat": 0.1, "atraso_inicial": 0.02}


def _host(i: int) -> str:
    u = httpx.URL(config.AGENCIAS[i]["url"])
    return f"{u.host}:{u.port}"


class RoteadorAsgi(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self.apps: dict[str, FastAPI] = {}
        self.fora: set[str] = set()
        self.atraso: dict[str, float] = {}
        self.atraso_resposta: dict[str, float] = {}

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        host = f"{request.url.host}:{request.url.port}"
        if host in self.fora or host not in self.apps:
            raise httpx.ConnectError("agência fora do ar", request=request)
        if host in self.atraso:
            await asyncio.sleep(self.atraso[host])
        # Como na rede de verdade: se quem chamou desiste (timeout), a agência que
        # recebeu continua trabalhando (shield). `atraso_resposta` atrasa só a
        # volta da resposta.
        tarefa = asyncio.ensure_future(httpx.ASGITransport(app=self.apps[host]).handle_async_request(request))
        resposta = await asyncio.shield(tarefa)
        if host in self.atraso_resposta:
            await asyncio.sleep(self.atraso_resposta[host])
        return resposta


class RedeBully:
    def __init__(self) -> None:
        self.rot = RoteadorAsgi()
        self.pilhas: dict[int, AsyncExitStack] = {}
        self.apps: dict[int, FastAPI] = {}

    async def subir(self, i: int, opcoes_2pc: dict | None = None, **tempos) -> FastAPI:
        opcoes = {**TEMPOS, **tempos, "criar_cliente": lambda: httpx.AsyncClient(transport=self.rot)}
        cliente = lambda: httpx.AsyncClient(transport=self.rot)  # noqa: E731
        o2 = opcoes_2pc or {}
        app = criar_app(i, bully=opcoes, opcoes_2pc={
            "coordenador": {"criar_cliente": cliente, "timeout": 0.5, "intervalo_reentrega": 0.2,
                            **o2.get("coordenador", {})},
            "participante": {"criar_cliente": cliente, "intervalo": 0.2, "idade_minima": 0.6,
                             **o2.get("participante", {})},
            **{k: v for k, v in o2.items() if k not in ("coordenador", "participante")}})
        pilha = AsyncExitStack()
        await pilha.enter_async_context(app.router.lifespan_context(app))
        self.rot.apps[_host(i)] = app
        self.rot.fora.discard(_host(i))
        self.pilhas[i], self.apps[i] = pilha, app
        return app

    async def derrubar(self, i: int) -> None:
        self.rot.fora.add(_host(i))
        await self.pilhas.pop(i).aclose()
        self.apps.pop(i)

    async def fechar(self) -> None:
        for i in list(self.pilhas):
            await self.derrubar(i)

    def bully(self, i: int):
        return self.apps[i].state.bully

    def lideres(self) -> dict[int, int | None]:
        return {i: self.bully(i).lider for i in self.apps}

    def cliente(self, i: int) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=self.apps[i]), base_url="http://agencia")

    def eventos(self, i: int, tipo: str | None = None) -> list[dict]:
        reg = (self.apps[i] if i in self.apps else None)
        eventos = reg.state.registro.ler_eventos() if reg else []
        return [e for e in eventos if tipo is None or e["tipo"] == tipo]


def estavel(rede, esperado: dict) -> bool:
    """A eleição terminou de verdade: todas concordam no líder esperado, na mesma
    época, sem eleição nem espera por COORDENADOR em andamento e só com a tarefa
    do heartbeat rodando."""
    if rede.lideres() != esperado:
        return False
    bs = [rede.bully(i) for i in esperado]
    return (len({b.epoca_lider for b in bs}) == 1
            and all(not b.estado()["emEleicao"] and len(b._tarefas) == 1 for b in bs))


async def aguardar(condicao, timeout: float = 3.0, descricao: str = "condição"):
    limite = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < limite:
        if condicao():
            return
        await asyncio.sleep(0.02)
    raise AssertionError(f"tempo esgotado: {descricao}")


def rodar(cenario):
    async def _com_rede():
        rede = RedeBully()
        try:
            await cenario(rede)
        finally:
            await rede.fechar()
    asyncio.run(_com_rede())


@pytest.fixture(autouse=True)
def _log_temporario(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))


def svc(id_agencia: int | None = None) -> dict:
    """Cabeçalho das rotas internas (Sprint 4: x-token-interno no lugar do JWT de
    serviço do Sprint 3). O segredo é o mesmo para todas as agências, então o
    parâmetro só documenta quem estaria chamando."""
    return {"x-token-interno": config.token_interno()}


# --------------------------------------------------------------- Parte A
def test_tres_agencias_subindo_juntas_convergem_para_a_2():
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="eleição estável")
        epocas = {rede.bully(i).epoca_lider for i in range(3)}
        assert len(epocas) == 1, epocas
        assert rede.eventos(2, "TORNOU_LIDER"), "a 2 registrou TORNOU_LIDER"
        assert rede.eventos(0, "LIDER_ANUNCIADO") and rede.eventos(1, "LIDER_ANUNCIADO")
    rodar(cenario)


def test_subida_em_sequencia_cada_maior_toma_a_lideranca():
    async def cenario(rede):
        await rede.subir(0)
        await aguardar(lambda: rede.lideres() == {0: 0}, descricao="0 sozinha é líder")
        await rede.subir(1)
        await aguardar(lambda: rede.lideres() == {0: 1, 1: 1}, descricao="1 assume")
        await rede.subir(2)
        await aguardar(lambda: rede.lideres() == {0: 2, 1: 2, 2: 2}, descricao="2 assume")
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}))
        assert rede.bully(2).epoca_lider == rede.bully(0).epoca_lider == rede.bully(1).epoca_lider >= 3
    rodar(cenario)


def test_eleicao_registra_os_eventos_do_roteiro_com_vetor():
    """A 2 já é líder e a 0 e a 1 sobem depois: cada uma faz a própria eleição ao
    subir (como no roteiro), manda ELEICAO para as maiores e a 2 responde e se
    reanuncia."""
    async def cenario(rede):
        await rede.subir(2)
        await aguardar(lambda: rede.lideres() == {2: 2})
        await rede.subir(0)
        await rede.subir(1)
        await aguardar(lambda: rede.lideres() == {0: 2, 1: 2, 2: 2})
        await aguardar(lambda: rede.eventos(2, "ELEICAO_RECEBIDA"), descricao="2 recebe ELEICAO")
        todos = [e for i in range(3) for e in rede.eventos(i)]
        tipos = {e["tipo"] for e in todos}
        assert {"ELEICAO_INICIADA", "ELEICAO_ENVIADA", "ELEICAO_RECEBIDA", "TORNOU_LIDER",
                "COORDENADOR_ENVIADO", "LIDER_ANUNCIADO"} <= tipos
        assert all(len(e["timestampVetorial"]) == 3 for e in todos)
        # Regra 3 do relógio: quem recebe ELEICAO absorve o componente de quem enviou.
        for i in range(3):
            for e in rede.eventos(i, "ELEICAO_RECEBIDA"):
                assert e["timestampVetorial"][e["detalhes"]["de"]] >= 1
        # LIDER_ANUNCIADO traz o vetor de quem anunciou (componente da líder > 0).
        for i in (0, 1):
            for e in rede.eventos(i, "LIDER_ANUNCIADO"):
                assert e["timestampVetorial"][e["detalhes"]["liderId"]] >= 1
    rodar(cenario)


# --------------------------------------------------------------- Parte B
def test_failover_derrubar_a_lider_elege_a_1():
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="eleição estável")
        epoca_antes = rede.bully(0).epoca_lider
        await rede.derrubar(2)
        await aguardar(lambda: rede.lideres() == {0: 1, 1: 1}, descricao="0 e 1 concordam na 1")
        detectou = rede.eventos(0, "LIDER_NAO_RESPONDEU") + rede.eventos(1, "LIDER_NAO_RESPONDEU")
        assert detectou and detectou[0]["detalhes"]["liderAtual"] == 2
        assert rede.bully(0).epoca_lider == rede.bully(1).epoca_lider > epoca_antes
    rodar(cenario)


def test_agencia_derrubada_volta_e_retoma_a_lideranca_com_epoca_maior():
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="eleição estável")
        await rede.derrubar(2)
        await aguardar(lambda: rede.lideres() == {0: 1, 1: 1})
        epoca_da_1 = rede.bully(1).epoca_lider
        maior_no_log_da_2 = max(e["detalhes"]["epoca"] for e in rede.eventos(1, "LIDER_ANUNCIADO"))
        app2 = await rede.subir(2)
        # A época da 2 foi reconstruída do próprio log (não volta a zero).
        assert app2.state.bully.epoca >= maior_no_log_da_2
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="2 retoma")
        assert rede.bully(2).epoca_lider > epoca_da_1
    rodar(cenario)


def test_so_a_0_no_ar_vira_lider_dela_mesma():
    async def cenario(rede):
        await rede.subir(0)
        await aguardar(lambda: rede.lideres() == {0: 0})
        assert rede.eventos(0, "TORNOU_LIDER")
    rodar(cenario)


def test_duas_quedas_sobra_a_0_e_ela_assume():
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="eleição estável")
        await rede.derrubar(2)
        await rede.derrubar(1)
        await aguardar(lambda: rede.lideres() == {0: 0}, descricao="0 assume sozinha")
    rodar(cenario)


def test_heartbeat_bem_sucedido_nao_registra_evento_nem_avanca_o_vetor():
    """Critério de aceite AC-HB: o heartbeat que dá certo não mexe no relógio."""
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="eleição estável")
        antes = {i: (rede.apps[i].state.relogio.atual(), len(rede.eventos(i))) for i in range(3)}
        await asyncio.sleep(1.2)  # cerca de 12 heartbeats de cada agência
        depois = {i: (rede.apps[i].state.relogio.atual(), len(rede.eventos(i))) for i in range(3)}
        assert antes == depois
    rodar(cenario)


def test_ok_sem_coordenador_faz_nova_eleicao():
    """A maior responde OK à eleição e cai antes de anunciar."""
    async def cenario(rede):
        muda = FastAPI()

        @muda.post("/bully/eleicao")
        async def _ok():
            return {"ok": True}  # responde, mas nunca manda COORDENADOR

        rede.rot.apps[_host(2)] = muda
        await rede.subir(1)
        await aguardar(lambda: rede.eventos(1, "ELEICAO_SEM_COORDENADOR"), descricao="1 percebe a falta do anúncio")
        assert rede.bully(1).lider is None
        rede.rot.fora.add(_host(2))  # agora a 2 cai de vez
        await aguardar(lambda: rede.lideres() == {1: 1}, descricao="1 assume")
    rodar(cenario)


def test_coordenador_de_id_menor_e_recusado_e_a_maior_se_reelege():
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="eleição estável")
        async with rede.cliente(2) as c:
            r = await c.post("/bully/coordenador", headers=svc(1),
                             json={"liderId": 1, "vetorEnvio": [0, 50, 0], "epoca": 999})
        assert r.status_code == 200 and r.json()["aceito"] is False
        assert rede.eventos(2, "COORDENADOR_REJEITADO")
        await aguardar(lambda: rede.lideres() == {0: 2, 1: 2, 2: 2})
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}))
        assert rede.bully(2).epoca_lider > 999  # a 2 se reelege numa época mais nova que a do anúncio
    rodar(cenario)


def test_anuncio_atrasado_de_id_menor_e_ignorado_mas_epoca_nova_e_aceita():
    async def cenario(rede):
        await rede.subir(0, intervalo_heartbeat=60)  # sem heartbeat no meio da injeção de estado
        b0 = rede.bully(0)
        await aguardar(lambda: b0.lider == 0)
        await asyncio.sleep(0.1)
        b0.lider, b0.epoca, b0.epoca_lider = 2, 5, 5  # a 0 conhece a líder 2 na época 5
        async with rede.cliente(0) as c:
            r = await c.post("/bully/coordenador", headers=svc(1),
                             json={"liderId": 1, "vetorEnvio": [0, 3, 0], "epoca": 5})
            assert r.json()["aceito"] is False and b0.lider == 2
            r = await c.post("/bully/coordenador", headers=svc(1),
                             json={"liderId": 1, "vetorEnvio": [0, 4, 0], "epoca": 6})
            assert r.json()["aceito"] is True and b0.lider == 1 and b0.epoca == 6
        assert rede.eventos(0, "COORDENADOR_IGNORADO")
    rodar(cenario)


def test_visao_divergente_e_corrigida_pelo_heartbeat():
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="eleição estável")
        rede.bully(0).lider = 1  # a 0 ficou com uma visão errada (a 1 está viva e diz 2)
        await aguardar(lambda: rede.eventos(0, "LIDER_DIVERGENTE"), descricao="heartbeat detecta")
        await aguardar(lambda: rede.lideres() == {0: 2, 1: 2, 2: 2})
    rodar(cenario)


def test_rede_lenta_acima_do_timeout_parece_queda():
    """Pergunta 6.4-3: a 2 está viva, mas responde depois do timeout."""
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="eleição estável")
        rede.rot.atraso[_host(2)] = 0.5  # timeout é 0,2 s
        await aguardar(lambda: rede.eventos(0, "LIDER_NAO_RESPONDEU") or rede.eventos(1, "LIDER_NAO_RESPONDEU"),
                       descricao="falso positivo de queda")
        rede.rot.atraso.clear()
        await aguardar(lambda: rede.lideres() == {0: 2, 1: 2, 2: 2}, timeout=5, descricao="volta a convergir")
    rodar(cenario)


# ----------------------------------------------------- segurança das rotas
def test_rotas_do_bully_exigem_token_interno():
    """Sprint 4 (seção 5.5): sem o x-token-interno, ou com um valor errado, as
    rotas internas do Bully respondem 401. Um JWT (de usuário) não serve."""
    async def cenario(rede):
        await rede.subir(2)
        corpo = {"origemId": 1, "vetorEnvio": [0, 1, 0], "epoca": 0}
        usuario = {"Authorization": f"Bearer {auth_service.emitir_token_usuario('ana')}"}
        async with rede.cliente(2) as c:
            assert (await c.post("/bully/eleicao", json=corpo)).status_code == 401
            assert (await c.post("/bully/eleicao", json=corpo, headers=usuario)).status_code == 401
            assert (await c.post("/bully/eleicao", json=corpo,
                                 headers={"x-token-interno": "errado"})).status_code == 401
            assert (await c.post("/bully/eleicao", json=corpo,
                                 headers={"x-token-interno": ""})).status_code == 401
            assert (await c.post("/bully/coordenador", json={"liderId": 1, "vetorEnvio": [0, 1, 0]})).status_code == 401
            assert (await c.post("/bully/eleicao", json={**corpo, "origemId": 2},
                                 headers=svc())).status_code == 400
            for vetor in ([0, 1], [0, "1", 0], [0, -1, 0], [0, 1.0, 0]):
                r = await c.post("/bully/eleicao", json={**corpo, "vetorEnvio": vetor}, headers=svc())
                assert r.status_code == 422, vetor
            assert (await c.post("/bully/eleicao", json=corpo, headers=svc())).status_code == 200
            # O token interno não serve nas rotas de usuário.
            assert (await c.post("/contas", json={"id": 2}, headers=svc())).status_code == 401
            # GET /bully/lider continua público.
            assert (await c.get("/bully/lider")).status_code == 200
    rodar(cenario)


def test_get_lider_e_publico_e_mostra_o_estado():
    async def cenario(rede):
        await rede.subir(0)
        await aguardar(lambda: rede.bully(0).lider == 0)
        async with rede.cliente(0) as c:
            r = await c.get("/bully/lider")
        assert r.status_code == 200
        assert r.json() == {"idAgencia": 0, "liderAtual": 0, "epoca": rede.bully(0).epoca_lider, "emEleicao": False,
                            "recusandoLideranca": False, "recusaRestanteSegundos": None,
                            "prazoRenunciaSegundos": rede.bully(0).renuncia_s}
    rodar(cenario)


def test_token_recusado_por_segredo_diferente_fica_no_log():
    async def cenario(rede):
        await rede.subir(2)
        await aguardar(lambda: rede.bully(2).lider == 2)
        await asyncio.sleep(0.3)  # o anúncio da 2 termina antes de a 0 subir
        # a 0 sobe com outro TOKEN_INTERNO
        await rede.subir(0, token_interno=lambda: "outro-segredo")
        await aguardar(lambda: rede.eventos(0, "BULLY_TOKEN_RECUSADO"), descricao="recusa registrada")
        assert rede.bully(0).lider != 0  # não vira uma segunda líder
    rodar(cenario)


def test_bully_desligado_responde_503():
    from fastapi.testclient import TestClient
    app = criar_app(0, bully=False)
    assert TestClient(app).get("/bully/lider").status_code == 503


def test_lider_que_congelou_e_volta_nao_fica_lider_dividida():
    """A 2 congela (pausa do processo, sem cair): as outras elegem a 1. Quando a 2
    volta, ela ainda acha que é a líder. O heartbeat da líder pergunta às outras e
    descobre uma época mais nova, então a 2 se reelege e todas voltam a concordar."""
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), descricao="eleição estável")
        b2 = rede.bully(2)
        congelada = b2._parado
        rede.rot.fora.add(_host(2))           # a 2 some da rede...
        b2._parado = True                     # ...e o heartbeat dela para (processo congelado)
        await aguardar(lambda: rede.bully(0).lider == 1 and rede.bully(1).lider == 1, descricao="1 assume")
        await aguardar(lambda: not b2._tarefas, descricao="heartbeat antigo da 2 parou")
        assert b2.lider == 2                  # congelada, ela ainda se acha líder
        rede.rot.fora.discard(_host(2))       # a 2 volta, achando que ainda é a líder
        b2._parado = congelada
        b2._agendar(b2._laco_heartbeat())
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), timeout=5, descricao="convergem de novo")
    rodar(cenario)


def test_duas_lideres_na_mesma_epoca_convergem_para_a_maior():
    """Achado da revisão: 1 e 2 líderes na mesma época, com o anúncio da 2 perdido.
    A líder 1 vê que a 2 (maior) está viva e chama eleição; todas acabam na 2."""
    async def cenario(rede):
        await asyncio.gather(rede.subir(0), rede.subir(1), rede.subir(2))
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}))
        e = rede.bully(2).epoca_lider
        for i in (0, 1):
            rede.bully(i).lider, rede.bully(i).epoca_lider = 1, e  # visão injetada: líder 1, mesma época
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), timeout=5, descricao="convergência na 2")
    rodar(cenario)


def test_reanuncio_da_mesma_lider_nao_incrementa_a_epoca():
    async def cenario(rede):
        await rede.subir(2)
        await aguardar(lambda: estavel(rede, {2: 2}))
        e = rede.bully(2).epoca_lider
        await rede.subir(0)  # a 0 sobe, faz eleição, a 2 responde e se reanuncia
        await aguardar(lambda: estavel(rede, {0: 2, 2: 2}))
        assert rede.bully(2).epoca_lider == rede.bully(0).epoca_lider == e
    rodar(cenario)


def test_anuncio_atrasado_de_lider_morta_com_epoca_velha_e_ignorado():
    async def cenario(rede):
        await rede.subir(0, intervalo_heartbeat=60)  # sem heartbeat no meio da injeção de estado
        b0 = rede.bully(0)
        await aguardar(lambda: estavel(rede, {0: 0}))
        b0.lider, b0.epoca, b0.epoca_lider = 1, 7, 7
        async with rede.cliente(0) as c:
            r = await c.post("/bully/coordenador", headers=svc(2),
                             json={"liderId": 2, "vetorEnvio": [0, 0, 5], "epoca": 6})
        assert r.json()["aceito"] is False and b0.lider == 1
    rodar(cenario)


def test_resposta_invalida_de_outra_agencia_nao_mata_o_heartbeat():
    async def cenario(rede):
        estranha = FastAPI()

        @estranha.get("/bully/lider")
        async def _lista():
            return [1, 2]  # JSON que não é um objeto

        @estranha.post("/bully/eleicao")
        async def _erro():
            return [1]

        rede.rot.apps[_host(2)] = estranha
        await rede.subir(1)
        await aguardar(lambda: rede.eventos(1, "ELEICAO_INICIADA"), descricao="1 elege")
        await asyncio.sleep(0.5)
        assert len(rede.bully(1)._tarefas) >= 1  # o heartbeat continua vivo
    rodar(cenario)


def test_token_recusado_faz_backoff_e_nao_entra_em_laco():
    async def cenario(rede):
        await rede.subir(2)
        await aguardar(lambda: estavel(rede, {2: 2}))
        await asyncio.sleep(0.3)

        await rede.subir(0, token_interno=lambda: "outro-segredo")
        await asyncio.sleep(1.5)  # 15 heartbeats
        assert len(rede.eventos(0, "ELEICAO_INICIADA")) <= 4
    rodar(cenario)
