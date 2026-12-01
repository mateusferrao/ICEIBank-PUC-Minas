"""Auditoria final (bug 4): o relógio vetorial da coordenadora volta atrás depois de um reinício.

`Coordenador._entregar_a` faz `relogio.ao_enviar()` a cada tentativa de entrega,
mas só registra no log a 1ª tentativa e depois a cada 20. Quando a decisão chega
ao participante e a resposta se perde (timeout), a reentrega manda vetores novos
que o participante funde no relógio dele, e nada disso fica no log/estado da
coordenadora. Se ela reiniciar, o relógio é reconstruído (main.py) com um valor
MENOR do que o que as outras agências já viram dela: eventos novos dela reusam
contadores e parecem "ANTES" de eventos que aconteceram antes deles.
"""
import asyncio

import httpx

from src.main import criar_app
from src.services.vetorial import comparar
from tests.test_bully import _host, aguardar, rodar, _log_temporario  # noqa: F401
from tests.test_coordenador import auth, criar, subir_tres, transferir


def test_reinicio_da_coordenadora_nao_volta_o_relogio_para_tras():
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        rot = rede.rot
        original = rot.handle_async_request
        h1 = _host(1)

        async def resposta_da_decisao_se_perde(request):
            if request.url.path == "/2pc/decidir" and f"{request.url.host}:{request.url.port}" == h1:
                await original(request)              # o participante recebe e aplica
                raise httpx.ReadTimeout("resposta perdida", request=request)
            return await original(request)

        rot.handle_async_request = resposta_da_decisao_se_perde
        r = await transferir(rede, 0, 0, 1, 10)
        assert r.status_code == 200, r.text
        # A reentrega (a cada 0,2 s) manda a decisão de novo várias vezes.
        await asyncio.sleep(2.0)
        # Um evento qualquer na agência 1 grava o vetor que ela já recebeu da 2.
        async with rede.cliente(1) as c:
            d = await c.post("/contas/1/depositar", json={"valor": 1}, headers=auth())
        assert d.status_code == 200
        visto_pela_1 = d.json()["vetorAtual"]
        await rede.derrubar(2)  # a coordenadora cai
        # Reinício: o relógio é reconstruído do log e do estado durável.
        reiniciada = criar_app(2, bully=False)
        restaurado = reiniciada.state.relogio.atual()
        assert restaurado[2] >= visto_pela_1[2], (
            f"relógio da agência 2 voltou para trás: restaurado {restaurado}, mas a agência 1 "
            f"já registrou {visto_pela_1}; o próximo evento da 2 ({[*restaurado[:2], restaurado[2] + 1]}) "
            f"seria {comparar([*restaurado[:2], restaurado[2] + 1], visto_pela_1)} do depósito já feito")
    rodar(cenario)
