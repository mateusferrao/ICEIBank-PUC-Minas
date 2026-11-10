"""Emite e valida os tokens JWT (Parte F).

Há dois tipos de token:
- "usuario": identifica uma pessoa logada (o campo `sub` é o username). É o que o
  frontend e o app usam.
- "svc" (serviço): identifica uma agência (`sub` = "agencia-N"). Existia no
  Sprint 1 para a chamada REST entre agências, saiu no Sprint 2 (o crédito passou
  a ir pelo RabbitMQ) e volta no Sprint 3 para as mensagens do Bully, que são HTTP
  entre agências. Dura 60 s, porque é gerado a cada mensagem.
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


def emitir_token_servico(id_agencia: int) -> str:
    payload = {
        "sub": f"agencia-{id_agencia}",
        "tipo": "svc",
        "iat": _agora(),
        "exp": _agora() + timedelta(seconds=config.TOKEN_SERVICO_SEGUNDOS),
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
