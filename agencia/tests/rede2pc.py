"""Rede de agências em memória para os testes do 2PC (Sprint 4).

As agências conversam por HTTP (2PC e Bully). Nos testes, o cliente HTTP de cada
uma recebe este transporte, que entrega a requisição direto ao app FastAPI da
agência de destino (ASGI), sem rede de verdade. Uma agência "fora do ar" levanta
ConnectError, como se a porta estivesse fechada.
"""
import asyncio

import httpx
from fastapi import FastAPI

from src import config


def host(i: int) -> str:
    u = httpx.URL(config.AGENCIAS[i]["url"])
    return f"{u.host}:{u.port}"


class Roteador(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self.apps: dict[str, FastAPI] = {}
        self.fora: set[str] = set()
        self.atraso: dict[str, float] = {}

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        alvo = f"{request.url.host}:{request.url.port}"
        if alvo in self.fora or alvo not in self.apps:
            raise httpx.ConnectError("agência fora do ar", request=request)
        if alvo in self.atraso:
            await asyncio.sleep(self.atraso[alvo])
        return await httpx.ASGITransport(app=self.apps[alvo]).handle_async_request(request)


def opcoes_2pc(rot: Roteador, **extra) -> dict:
    """Clientes do coordenador e do participante pelo roteador. Sem lifespan, os
    laços de reentrega e de dúvida não rodam; os testes chamam à mão."""
    cliente = lambda: httpx.AsyncClient(transport=rot)  # noqa: E731
    return {"coordenador": {"criar_cliente": cliente, "timeout": 1.0, **extra.get("coordenador", {})},
            "participante": {"criar_cliente": cliente, "intervalo": 3600, "idade_minima": 0,
                             **extra.get("participante", {})}}
