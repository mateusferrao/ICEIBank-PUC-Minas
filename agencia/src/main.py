"""Ponto de entrada da agência (app factory).

O mesmo código roda 3 vezes, identificado pela variável de ambiente AGENCIA_ID.
Cada processo mantém seu próprio estado em memória (contas, relógio vetorial,
registro de eventos), guardado em `app.state`.

Executar:
    AGENCIA_ID=0 uvicorn src.main:app --port 4000
    AGENCIA_ID=1 uvicorn src.main:app --port 4001
    AGENCIA_ID=2 uvicorn src.main:app --port 4002
"""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
import traceback

from .respostas import JSONResponseUTF8

from . import config
from .controllers.creditos_consumer import criar_handler
from .routes import registrar_rotas
from .services.conta_repository import ContaRepository
from .services.event_log import RegistroEventos
from .services.idempotencia import Idempotencia
from .services.bully import TIPOS_BULLY, ServicoBully
from .services.mensageria import AioPikaBroker
from .services.vetorial import RelogioVetorial


# RABBITMQ_URL pode vir de um arquivo .env na raiz do repositório (fora do Git).
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def criar_app(id_agencia: int | None = None, criar_broker=None, bully: bool | dict = True) -> FastAPI:
    """`bully`: True liga a eleição de líder com os valores padrão (3 s / 1 s);
    False desliga (testes dos Sprints 1 e 2, que não querem HTTP entre agências);
    um dict passa parâmetros ao ServicoBully (testes do Bully: cliente HTTP falso
    e tempos curtos)."""
    if id_agencia is None:
        id_agencia = int(os.environ.get("AGENCIA_ID", "0"))

    if not any(a["id"] == id_agencia for a in config.AGENCIAS):
        raise RuntimeError(f"Agência {id_agencia} não configurada em config.py")

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        # Conecta ao broker e começa a consumir a fila desta agência.
        await _app.state.broker.iniciar(id_agencia, _app.state.handler_credito)
        # Bully depois do broker: a eleição inicial e o heartbeat ficam agendados
        # e começam quando a porta já estiver aberta (ver ServicoBully._subida).
        if _app.state.bully is not None:
            await _app.state.bully.iniciar()
        print(f"[Agência {id_agencia}] pronta")
        yield
        if _app.state.bully is not None:
            await _app.state.bully.parar()
        await _app.state.broker.fechar()

    # charset=utf-8 explícito: o Windows PowerShell 5.1 (o do roteiro) lê JSON sem
    # charset como ISO-8859-1 e mostraria "sincronizaÃ§Ã£o".
    app = FastAPI(title=f"ICEIBank - Agência {id_agencia}", lifespan=lifespan,
                  default_response_class=JSONResponseUTF8)

    # Erro de validação (422) sem ecoar o valor recebido: com {"valor": 1e400} o
    # valor vira inf, e o 422 padrão do FastAPI quebrava ao gerar o JSON (virava 500).
    @app.exception_handler(RequestValidationError)
    async def _validacao(_request, erro: RequestValidationError):
        detalhes = [{k: v for k, v in e.items() if k in ("type", "loc", "msg")} for e in erro.errors()]
        resumo = "; ".join(f"{'.'.join(str(x) for x in d['loc'][1:]) or 'corpo'}: {d['msg']}" for d in detalhes)
        return JSONResponseUTF8(status_code=422, content={"detail": detalhes, "mensagem": f"Dados inválidos ({resumo})."})

    # Erro inesperado vira JSON 500. Este middleware é registrado ANTES do CORS, e
    # por isso fica por dentro dele: a resposta 500 sai com o cabeçalho CORS. Sem
    # isso, no navegador (frontend web e app Flutter na web) um 500 parecia "agência
    # fora do ar", e o app colocaria a operação na fila offline à toa.
    @app.middleware("http")
    async def _erro_interno_em_json(request, call_next):
        try:
            return await call_next(request)
        except Exception:  # noqa: BLE001
            print(f"[Agência {id_agencia}] erro interno em {request.method} {request.url.path}:")
            traceback.print_exc()
            return JSONResponseUTF8(status_code=500, content={"detail": "Erro interno na agência."})

    # O frontend é servido de outra porta, então preciso do CORS para o navegador
    # conseguir chamar a API.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Estado por processo (em memória).
    app.state.id_agencia = id_agencia
    app.state.relogio = RelogioVetorial(id_agencia, config.NUMERO_AGENCIAS)
    app.state.registro = RegistroEventos(f"agencia-{id_agencia}")
    # O relógio é reconstruído a partir do log (que sobrevive ao reinício).
    eventos_log = app.state.registro.ler_eventos()
    for evento in eventos_log:
        vetor = evento.get("timestampVetorial")
        if vetor is not None and len(vetor) == config.NUMERO_AGENCIAS:
            app.state.relogio.restaurar(vetor)
    # Bully (Sprint 3). A época de liderança também é reconstruída do log, para uma
    # agência que reinicia não anunciar uma época menor que a que as outras já viram.
    app.state.bully = None
    if bully:
        epoca = max(
            (e.get("detalhes", {}).get("epoca", 0) for e in eventos_log
             if e.get("tipo") in TIPOS_BULLY and isinstance(e.get("detalhes", {}).get("epoca", 0), int)),
            default=0,
        )
        opcoes = bully if isinstance(bully, dict) else {}
        app.state.bully = ServicoBully(
            id_agencia, app.state.relogio, app.state.registro, epoca_inicial=epoca, **opcoes
        )
        # Renúncia em curso quando a agência caiu (D23): continua pelo tempo que falta.
        renuncias = [e for e in eventos_log if e.get("tipo") == "LIDER_RENUNCIOU"]
        if renuncias:
            d = renuncias[-1].get("detalhes", {})
            app.state.bully.restaurar_renuncia(renuncias[-1].get("horaParede"), d.get("recusaSegundos", 0))
    app.state.contas = ContaRepository()
    app.state.idempotencia = Idempotencia()
    # O broker só conecta no lifespan. A fábrica `criar_broker` existe para os
    # testes trocarem o RabbitMQ por um broker em memória.
    app.state.broker = (criar_broker or AioPikaBroker)()
    app.state.handler_credito = criar_handler(app)

    registrar_rotas(app)
    return app


class _SemHeartbeatNoLog(logging.Filter):
    """Esconde do log de acesso do uvicorn os GET /bully/lider que deram 200.

    São os heartbeats e o polling do app: várias linhas a cada 3 s, que encheriam o
    terminal e esconderiam os eventos que interessam nas demonstrações. Os eventos
    do Bully continuam aparecendo, porque saem pelo RegistroEventos. Para ver tudo,
    use BULLY_LOG_HEARTBEAT=1."""

    def filter(self, registro: logging.LogRecord) -> bool:
        mensagem = registro.getMessage()
        return not ('"GET /bully/lider' in mensagem and " 200" in mensagem)


if os.environ.get("BULLY_LOG_HEARTBEAT") != "1":
    logging.getLogger("uvicorn.access").addFilter(_SemHeartbeatNoLog())

# BULLY=0 sobe a agência sem eleição de líder. Serve para repetir as
# demonstrações do Sprint 2 exatamente como foram entregues (demo-sprint2.ps1).
app = criar_app(bully=os.environ.get("BULLY", "1") != "0")
