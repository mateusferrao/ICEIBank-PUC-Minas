"""Auditoria final (bug 2): duas coordenadoras que delegam uma para a outra deixam o cliente com
409 EM_ANDAMENTO para sempre.

A líder antiga (2) começa o txId T: o "preparar" do débito chega à agência 0
(ligada à 2), o do crédito atrasa na rede. A nova líder (1) recebe o reenvio de
T (mesma chave): o débito responde VINCULADA(2) e o crédito vota SIM e fica
ligado à 1; a 1 delega à 2. Quando o "preparar" atrasado da 2 chega à agência 1,
recebe VINCULADA(1), e a 2 delega à 1. As duas gravam ABORT (sem dinheiro preso),
mas cada uma diz que a dona é a outra: `_perguntar_status` dá um salto, vê
`coordenadaPor` de novo e devolve None; o cliente recebe 409 EM_ANDAMENTO
("tente de novo mais tarde") em todas as tentativas, e nunca o resultado.
"""
import asyncio

import httpx

from src.controllers import transferencias_controller as tc
from src.main import criar_app
from tests.rede2pc import host


class Rot(httpx.AsyncBaseTransport):
    def __init__(self):
        self.apps = {}
        self.segurar = None  # (predicado, asyncio.Event)

    async def handle_async_request(self, request):
        if self.segurar and self.segurar[0](request):
            await self.segurar[1].wait()
        alvo = f"{request.url.host}:{request.url.port}"
        return await httpx.ASGITransport(app=self.apps[alvo]).handle_async_request(request)


def test_delegacao_mutua_nao_deixa_o_cliente_sem_resultado_para_sempre(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.delenv("FALHA_2PC", raising=False)

    async def cenario():
        rot = Rot()
        cli = lambda: httpx.AsyncClient(transport=rot)  # noqa: E731
        apps = {}
        for i in (0, 1, 2):
            apps[i] = criar_app(i, bully=False, opcoes_2pc={
                "coordenador": {"criar_cliente": cli, "timeout": 5.0},
                "participante": {"criar_cliente": cli, "intervalo": 3600, "idade_minima": 3600}})
            rot.apps[host(i)] = apps[i]
        apps[0].state.contas.salvar({"id": 0, "dono": "ana", "saldo_centavos": 10000, "reservado_centavos": 0,
                                     "vetor": [0, 0, 0]})
        apps[1].state.contas.salvar({"id": 1, "dono": "ana", "saldo_centavos": 0, "reservado_centavos": 0,
                                     "vetor": [0, 0, 0]})
        tx = "tx-mutua"
        liberar = asyncio.Event()

        def credito_da_2(req):
            return (req.url.path == "/2pc/preparar" and f"{req.url.host}:{req.url.port}" == host(1)
                    and b'"coordenador":2' in req.content.replace(b" ", b""))
        rot.segurar = (credito_da_2, liberar)

        antiga = asyncio.create_task(apps[2].state.coordenador.coordenar(
            tx_id=tx, id_origem=0, id_destino=1, valor=10, usuario="ana"))
        for _ in range(200):
            if f"{tx}:DEBITO" in apps[0].state.duravel.participacoes:
                break
            await asyncio.sleep(0.01)
        # Reenvio de T pela nova líder (1).
        st_nova, corpo_nova = await apps[1].state.coordenador.coordenar(
            tx_id=tx, id_origem=0, id_destino=1, valor=10, usuario="ana")
        assert st_nova == 409 and corpo_nova["coordenadorDaTransacao"] == 2
        liberar.set()  # o "preparar" atrasado da 2 chega
        st_antiga, corpo_antiga = await antiga
        assert st_antiga == 409 and corpo_antiga["coordenadorDaTransacao"] == 1

        conta0 = apps[0].state.contas.obter(0)
        assert (conta0["saldo_centavos"], conta0["reservado_centavos"]) == (10000, 0)  # nada preso

        # O cliente repete com a mesma chave (a líder atual é a 1): várias vezes.
        resultados = []
        for _ in range(3):
            st, corpo = await tc.executar(apps[1].state, tx_id=tx, id_origem=0, id_destino=1, valor=10.0,
                                          usuario="ana")
            resultados.append((st, corpo.get("codigo"), corpo.get("coordenadorDaTransacao")))
        assert resultados[-1][0] == 422, f"o cliente nunca recebe o resultado (ABORT): {resultados}"
        assert all(r[0] == 422 for r in resultados), resultados  # já na 1ª tentativa, sempre o mesmo
        for a in apps.values():
            await a.state.coordenador.parar()
            await a.state.participante.parar()

    asyncio.run(cenario())
