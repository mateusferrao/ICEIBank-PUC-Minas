"""Rotas internas do 2PC (Sprint 4, seção 6.3), chamadas só por outras agências.

Todas exigem o x-token-interno (security.TokenInterno). As rotas internas do Bully
ficam em bully_controller.py.
"""
from fastapi import Request

from ..models import DecidirIn, PrepararIn
from ..respostas import JSONResponseUTF8
from ..security import TokenInterno


async def preparar(request: Request, body: PrepararIn, _: TokenInterno) -> dict:
    """POST /2pc/preparar (fase 1): o participante vota SIM ou NAO."""
    return request.app.state.participante.preparar(body.model_dump())


async def decidir(request: Request, body: DecidirIn, _: TokenInterno):
    """POST /2pc/decidir (fase 2): aplica ou descarta. 409 se a transação é
    desconhecida e a decisão é COMMIT (seção 6.3)."""
    r = request.app.state.participante.decidir(body.model_dump())
    return JSONResponseUTF8(status_code=409 if "erro" in r else 200, content=r)


async def status(request: Request, txId: str, _: TokenInterno) -> dict:
    """GET /2pc/status/{txId}: o participante em dúvida pergunta "qual foi a
    decisão?". Desconhecida: ABORT (aborto presumido); em votação: EM_ANDAMENTO."""
    return request.app.state.coordenador.status_de(txId)


async def transacoes(request: Request, _: TokenInterno) -> dict:
    """GET /2pc/transacoes: as transações que esta agência conhece, como
    coordenadora e como participante, e o vetor atual (usado pelo transacoes.py)."""
    estado = request.app.state
    return {
        "agencia": estado.id_agencia,
        "coordenacoes": list(estado.duravel.coordenacoes.values()),
        "participacoes": list(estado.duravel.participacoes.values()),
        "outbox": list(estado.duravel.outbox.values()),  # eventos de comprovante ainda não aceitos pelo SNS
        "vetor": estado.relogio.atual(),
    }
