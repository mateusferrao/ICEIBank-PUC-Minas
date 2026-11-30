"""Emite e valida os tokens JWT (Parte F).

O token "usuario" identifica uma pessoa logada (o campo `sub` é o username). É o
que o frontend e o app usam.

O token de serviço ("svc"), usado pelo Bully no Sprint 3, saiu no Sprint 4: as
rotas internas passaram a usar o segredo compartilhado x-token-interno, como pede
o roteiro (decisão S4-D4, ver security.exigir_token_interno).
"""
from datetime import datetime, timedelta, timezone

import jwt

from .. import config


def _agora() -> datetime:
    return datetime.now(tz=timezone.utc)


def emitir_token_usuario(usuario: str, minutos: int | None = None, papel: str = "cliente") -> str:
    if minutos is None:
        minutos = config.TOKEN_USUARIO_MINUTOS
    payload = {
        "sub": usuario,
        "tipo": "usuario",
        "papel": papel,
        "iat": _agora(),
        "exp": _agora() + timedelta(minutes=minutos),
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITMO)


def decodificar_token(token: str, tolerancia_segundos: int = 0) -> dict | None:
    """Devolve o conteúdo do token se ele for válido, ou None se for inválido ou
    estiver expirado."""
    try:
        return jwt.decode(
            token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITMO], leeway=tolerancia_segundos
        )
    except jwt.PyJWTError:
        return None
