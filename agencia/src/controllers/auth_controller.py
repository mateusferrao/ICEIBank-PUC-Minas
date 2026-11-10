"""Controller de autenticação (Parte F): login e emissão de token JWT."""
from fastapi import HTTPException

from .. import config
from ..models import LoginIn
from ..services import auth_service


def login(body: LoginIn) -> dict:
    # `def` (e não `async def`) de propósito: o FastAPI roda esta função numa
    # thread à parte. O Argon2 leva cerca de 65 ms por senha e, dentro do event
    # loop, umas 16 tentativas de login em paralelo travariam a agência por mais de
    # 1 s. Aí o heartbeat das outras agências acharia que ela caiu (Sprint 3).
    usuario = config.USUARIOS.get(body.usuario)
    if usuario is None or not config.verificar_senha(body.senha, usuario["senha_hash"]):
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos.")

    papel = usuario.get("papel", "cliente")
    token = auth_service.emitir_token_usuario(body.usuario, papel=papel)
    return {
        "papel": papel,
        "token": token,
        "tipo": "Bearer",
        "usuario": body.usuario,
        "expira_em_minutos": config.TOKEN_USUARIO_MINUTOS,
    }
