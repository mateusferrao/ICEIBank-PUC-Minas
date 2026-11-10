"""Rotas do Bully (Sprint 3, Partes A e B).

- POST /bully/eleicao: uma agência de ID menor pede eleição. A resposta 200 é o "OK".
- POST /bully/coordenador: a nova líder se anuncia.
- GET /bully/lider: quem esta agência acha que é a líder. É público, porque o app e
  o heartbeat das outras agências consultam.

As duas rotas POST exigem o token de serviço (decisão D7). O roteiro as deixa
abertas e pergunta, na 5.5-3, se isso é um problema. Aqui elas são protegidas, e a
agência do token precisa ser a mesma que aparece na mensagem.
"""
from fastapi import HTTPException, Request

from ..models import CoordenadorIn, EleicaoIn
from ..security import AgenciaAutenticada


def _bully(request: Request):
    bully = getattr(request.app.state, "bully", None)
    if bully is None:
        raise HTTPException(status_code=503, detail="Eleição de líder desativada nesta agência.")
    return bully


async def lider(request: Request) -> dict:
    return _bully(request).estado()


async def eleicao(request: Request, body: EleicaoIn, agencia: AgenciaAutenticada) -> dict:
    bully = _bully(request)
    if agencia != body.origemId:
        raise HTTPException(status_code=403, detail="O token de serviço é de outra agência.")
    if body.origemId >= bully.id:
        raise HTTPException(status_code=400, detail="Só uma agência de ID menor pode pedir eleição a esta.")
    return bully.receber_eleicao(body.origemId, body.vetorEnvio, body.epoca)


async def coordenador(request: Request, body: CoordenadorIn, agencia: AgenciaAutenticada) -> dict:
    bully = _bully(request)
    if agencia != body.liderId:
        raise HTTPException(status_code=403, detail="O token de serviço é de outra agência.")
    if body.liderId == bully.id:
        raise HTTPException(status_code=400, detail="Uma agência não anuncia liderança para si mesma.")
    return bully.receber_coordenador(body.liderId, body.vetorEnvio, body.epoca)
