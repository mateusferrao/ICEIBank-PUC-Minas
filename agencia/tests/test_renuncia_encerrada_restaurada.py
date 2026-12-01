"""Auditoria final (bug 6): a renúncia que já tinha sido ENCERRADA volta depois de um reinício.

main.criar_app restaura a renúncia a partir do último LIDER_RENUNCIOU do log e
ignora um RENUNCIA_ENCERRADA posterior (fim antecipado: "nenhuma outra agência no
ar"). Se a agência reinicia dentro do prazo original, ela volta a recusar a
liderança, embora a renúncia tenha terminado e ela já tenha reassumido.
"""
import asyncio

import httpx

from src.main import criar_app
from src.services import vetorial  # noqa: F401


class SemRede(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request):
        raise httpx.ConnectError("fora", request=request)


def test_renuncia_encerrada_nao_volta_no_reinicio(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    opcoes = {"criar_cliente": lambda: httpx.AsyncClient(transport=SemRede()), "timeout": 0.05,
              "intervalo_heartbeat": 3600, "atraso_inicial": 3600, "renuncia_s": 60}
    app = criar_app(2, bully=opcoes)
    reg, rel = app.state.registro, app.state.relogio
    reg.registrar("LIDER_RENUNCIOU", rel.evento_local(), {"idAgencia": 2, "epoca": 1, "recusaSegundos": 60,
                                                           "operador": "operador", "candidatas": [0, 1]})
    reg.registrar("RENUNCIA_ENCERRADA", rel.evento_local(), {"idAgencia": 2, "motivo": "nenhuma outra agência no ar"})
    reg.registrar("TORNOU_LIDER", rel.evento_local(), {"idAgencia": 2, "epoca": 2})

    async def reiniciar():
        app2 = criar_app(2, bully=opcoes)  # reinício
        b = app2.state.bully
        await b.iniciar()
        try:
            return b.recusando()
        finally:
            await b.parar()

    assert asyncio.run(reiniciar()) is False, "a agência voltou a recusar a liderança de uma renúncia já encerrada"
