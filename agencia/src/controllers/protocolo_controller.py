"""Rotas internas do 2PC (Sprint 4, seção 6.3), chamadas só por outras agências.

Todas exigem o x-token-interno (security.TokenInterno). As rotas internas do Bully
ficam em bully_controller.py.
"""
from fastapi import Request

from ..security import TokenInterno


async def transacoes(request: Request, _: TokenInterno) -> dict:
    """GET /2pc/transacoes: as transações que esta agência conhece, como
    coordenadora e como participante, e o vetor atual (usado pelo transacoes.py)."""
    estado = request.app.state
    return {
        "agencia": estado.id_agencia,
        "coordenacoes": list(estado.duravel.coordenacoes.values()),
        "participacoes": list(estado.duravel.participacoes.values()),
        "vetor": estado.relogio.atual(),
    }
