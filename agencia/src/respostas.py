"""Classe de resposta JSON com charset explícito (Sprint 3).

O Windows PowerShell 5.1 (o terminal do roteiro) lê uma resposta
"application/json" sem charset como ISO-8859-1, e os acentos das mensagens saem
quebrados ("sincronizaÃ§Ã£o"). Com "; charset=utf-8" ele lê certo.
"""
from fastapi.responses import JSONResponse


class JSONResponseUTF8(JSONResponse):
    media_type = "application/json; charset=utf-8"
