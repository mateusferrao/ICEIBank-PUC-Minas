"""Dependências de segurança do FastAPI (Parte F).

- get_current_user: exige um token de usuário válido e devolve o username.
- garantir_posse: é a autorização, a operação só vale para o dono da conta.
- exigir_token_interno: rotas internas (Bully e 2PC, Sprint 4). Exige o segredo
  compartilhado entre as agências no cabeçalho x-token-interno (seção 5.5).

Token faltando, inválido ou expirado sempre resulta em HTTP 401.
"""
import hmac
from typing import Annotated

from fastapi import Depends, Header, HTTPException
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


async def exigir_token_interno(
    x_token_interno: Annotated[str | None, Header(alias="x-token-interno")] = None,
) -> None:
    """Sprint 4 (S4-D4): substitui o JWT de serviço do Sprint 3. A comparação usa
    hmac.compare_digest, que leva o mesmo tempo acerte ou erre, para não deixar
    alguém descobrir o segredo medindo o tempo da resposta."""
    esperado = config.token_interno()
    if not x_token_interno or not esperado or not hmac.compare_digest(
        x_token_interno.encode("utf-8"), esperado.encode("utf-8")
    ):
        raise HTTPException(status_code=401, detail="Token interno ausente ou inválido.")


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
TokenInterno = Annotated[None, Depends(exigir_token_interno)]
OperadorAutenticado = Annotated[str, Depends(get_operador)]
