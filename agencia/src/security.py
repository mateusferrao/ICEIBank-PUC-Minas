"""Dependências de segurança do FastAPI (Parte F).

- get_current_user: exige um token de usuário válido e devolve o username.
- garantir_posse: é a autorização, a operação só vale para o dono da conta.
- get_agencia_servico: exige um token de serviço (tipo "svc") e devolve o id da
  agência que mandou a mensagem. Usado nas rotas internas do Bully.

Token faltando, inválido ou expirado sempre resulta em HTTP 401.
"""
import re
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import config
from .services import auth_service

# Uso auto_error=False para eu mesmo retornar 401 (o padrão do HTTPBearer é 403
# quando o cabeçalho falta).
_bearer = HTTPBearer(auto_error=False)

_CredOpcional = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def _decodificar_ou_401(
    cred: HTTPAuthorizationCredentials | None, tipo_esperado: str, tolerancia_segundos: int = 0
) -> dict:
    if cred is None:
        raise HTTPException(status_code=401, detail="Token ausente.")
    payload = auth_service.decodificar_token(cred.credentials, tolerancia_segundos)
    if payload is None:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado.")
    if payload.get("tipo") != tipo_esperado:
        raise HTTPException(status_code=401, detail="Tipo de token incorreto para esta rota.")
    return payload


async def get_current_user(cred: _CredOpcional) -> str:
    return _decodificar_ou_401(cred, "usuario")["sub"]


async def get_agencia_servico(cred: _CredOpcional) -> int:
    payload = _decodificar_ou_401(cred, "svc", config.TOKEN_SERVICO_TOLERANCIA_SEGUNDOS)
    casamento = re.fullmatch(r"agencia-([0-9]{1,3})", str(payload.get("sub", "")))
    if casamento is None:
        raise HTTPException(status_code=401, detail="Token de serviço sem agência válida.")
    return int(casamento.group(1))


async def get_operador(cred: _CredOpcional) -> str:
    """Token de usuário com o papel "operador" (decisão D26). Outro usuário: 403."""
    payload = _decodificar_ou_401(cred, "usuario")
    if payload.get("papel") != "operador":
        raise HTTPException(status_code=403, detail="Só um operador pode pedir a renúncia da líder.")
    return payload["sub"]


def garantir_posse(conta: dict, usuario: str) -> None:
    if conta.get("dono") != usuario:
        raise HTTPException(
            status_code=403,
            detail="Acesso negado: esta conta não pertence ao usuário autenticado.",
        )


UsuarioAutenticado = Annotated[str, Depends(get_current_user)]
AgenciaAutenticada = Annotated[int, Depends(get_agencia_servico)]
OperadorAutenticado = Annotated[str, Depends(get_operador)]
