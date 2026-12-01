"""Rotas do Bully (Sprint 3, Partes A e B).

- POST /bully/eleicao: uma agência de ID menor pede eleição. A resposta 200 é o "OK".
- POST /bully/coordenador: a nova líder se anuncia.
- GET /bully/lider: quem esta agência acha que é a líder. É público, porque o app e
  o heartbeat das outras agências consultam.
- POST /bully/renunciar: funcionalidade adicional (D23). Um operador (D26) pede à
  líder que deixe a liderança por um tempo.

/bully/eleicao e /bully/coordenador são internas e exigem o x-token-interno (Sprint 4, seção 5.5
e decisão S4-D4). No Sprint 3 elas usavam um JWT de serviço que também dizia QUAL
agência mandou; o segredo compartilhado não diz, então a checagem "o token é de
outra agência" deixou de existir (perda discutida na Pergunta A4).
"""
from fastapi import HTTPException, Request

from ..models import CoordenadorIn, EleicaoIn
from ..respostas import JSONResponseUTF8
from ..security import OperadorAutenticado, TokenInterno
from ..services.bully import RenunciaRecusada


def _bully(request: Request):
    bully = getattr(request.app.state, "bully", None)
    if bully is None:
        raise HTTPException(status_code=503, detail="Eleição de líder desativada nesta agência.")
    return bully


async def lider(request: Request) -> dict:
    return _bully(request).estado()


async def eleicao(request: Request, body: EleicaoIn, _: TokenInterno) -> dict:
    bully = _bully(request)
    if body.origemId >= bully.id:
        raise HTTPException(status_code=400, detail="Só uma agência de ID menor pode pedir eleição a esta.")
    return bully.receber_eleicao(body.origemId, body.vetorEnvio, body.epoca)


async def renunciar(request: Request, operador: OperadorAutenticado):
    bully = _bully(request)
    try:
        return await bully.renunciar(operador)
    except RenunciaRecusada as erro:
        cabecalhos = {"Retry-After": str(max(1, round(erro.tentar_em)))} if erro.tentar_em else None
        return JSONResponseUTF8(status_code=erro.status, headers=cabecalhos,
                                content={"detail": erro.mensagem, **bully.estado()})


async def coordenador(request: Request, body: CoordenadorIn, _: TokenInterno) -> dict:
    bully = _bully(request)
    if body.liderId == bully.id:
        raise HTTPException(status_code=400, detail="Uma agência não anuncia liderança para si mesma.")
    return bully.receber_coordenador(body.liderId, body.vetorEnvio, body.epoca)
