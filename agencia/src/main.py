"""Ponto de entrada da agência (app factory).

O mesmo código roda 3 vezes, identificado pela variável de ambiente AGENCIA_ID.
Cada processo mantém seu próprio estado em memória (contas, relógio vetorial,
registro de eventos), guardado em `app.state`.

Sprint 4: o estado (contas, transações, chaves de idempotência) fica em disco,
num arquivo por agência em DATA_DIR (ver services/armazenamento.py). Sem a
variável TOKEN_INTERNO (segredo das rotas internas) a agência não sobe.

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
from starlette.exceptions import HTTPException as StarletteHTTPException
import traceback

from .respostas import JSONResponseUTF8

# O .env da raiz do repositório (fora do Git) é lido antes de tudo: dele vêm o
# TOKEN_INTERNO e, para a nuvem local, o SNS_TOPIC_ARN e o OUTBOX.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from . import config  # noqa: E402
from .routes import registrar_rotas
from .services import falhas
from .services.armazenamento import EstadoDuravel
from .services.conta_repository import ContaRepository
from .services.event_log import RegistroEventos
from .services.idempotencia import Idempotencia
from .services.bully import TIPOS_BULLY, ServicoBully
from .services.coordenador import Coordenador
from .services.eventos_nuvem import criar_eventos_nuvem
from .services.participante import Participante
from .services.vetorial import RelogioVetorial



def criar_app(id_agencia: int | None = None, bully: bool | dict = True,
              opcoes_2pc: dict | None = None) -> FastAPI:
    """`bully`: True liga a eleição de líder com os valores padrão (3 s / 1 s);
    False desliga (testes dos Sprints 1 e 2, que não querem HTTP entre agências);
    um dict passa parâmetros ao ServicoBully (testes do Bully: cliente HTTP falso
    e tempos curtos)."""
    if id_agencia is None:
        # Seção 5.8: sem um AGENCIA_ID válido a agência não sobe (antes, faltando a
        # variável, ela virava a agência 0 sem avisar).
        bruto = os.environ.get("AGENCIA_ID", "")
        if not bruto.strip().isdigit():
            raise RuntimeError("Defina AGENCIA_ID com 0, 1 ou 2.")
        id_agencia = int(bruto)

    if not any(a["id"] == id_agencia for a in config.AGENCIAS):
        raise RuntimeError(f"Agência {id_agencia} não configurada em config.py")
    if not config.token_interno().strip() or not config.token_interno().isascii():
        # Seção 5.8: sem o segredo compartilhado, as rotas internas ficariam abertas
        # (ou recusariam tudo). Melhor não subir.
        raise RuntimeError("Defina TOKEN_INTERNO (segredo compartilhado entre as agências), "
                           "por exemplo no arquivo .env da raiz do repositório.")

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        # 2PC: recuperação ANTES de aceitar requisições (seção 5.8): o que estava em
        # votação quando a agência caiu vira ABORT (aborto presumido). Depois, a
        # reentrega das decisões e a resolução de dúvida rodam em segundo plano.
        abortadas = _app.state.coordenador.recuperar()
        if abortadas:
            print(f"[Agência {id_agencia}] recuperação: {abortadas} transação(ões) com aborto presumido", flush=True)
        await _app.state.coordenador.iniciar()
        if _app.state.coordenador.eventos_nuvem is not None:
            await _app.state.coordenador.eventos_nuvem.iniciar()  # publicador do outbox
        await _app.state.participante.iniciar()
        # Bully depois do 2PC: a eleição inicial e o heartbeat ficam agendados
        # e começam quando a porta já estiver aberta (ver ServicoBully._subida).
        if _app.state.bully is not None:
            await _app.state.bully.iniciar()
        print(f"[Agência {id_agencia}] pronta")
        yield
        if _app.state.bully is not None:
            await _app.state.bully.parar()
        await _app.state.participante.parar()
        await _app.state.coordenador.parar()
        if _app.state.coordenador.eventos_nuvem is not None:
            await _app.state.coordenador.eventos_nuvem.parar()

    # charset=utf-8 explícito: o Windows PowerShell 5.1 (o do roteiro) lê JSON sem
    # charset como ISO-8859-1 e mostraria "sincronizaÃ§Ã£o".
    app = FastAPI(title=f"ICEIBank - Agência {id_agencia}", lifespan=lifespan,
                  default_response_class=JSONResponseUTF8)

    # Sprint 4: os erros HTTP (404, 403, 401...) também com charset=utf-8, para o
    # Windows PowerShell 5.1 mostrar "não" e não "nÃ£o".
    @app.exception_handler(StarletteHTTPException)
    async def _erro_http(_request, erro: StarletteHTTPException):
        return JSONResponseUTF8(status_code=erro.status_code, content={"detail": erro.detail},
                                headers=getattr(erro, "headers", None))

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

    # Estado da agência. Sprint 4: contas, transações e chaves de idempotência
    # vêm do arquivo durável (sobrevivem a um reinício do processo ou do container).
    app.state.id_agencia = id_agencia
    app.state.duravel = EstadoDuravel(id_agencia)
    app.state.relogio = RelogioVetorial(id_agencia, config.NUMERO_AGENCIAS)
    app.state.registro = RegistroEventos(f"agencia-{id_agencia}")
    if escritos := app.state.duravel.recuperar_log(app.state.registro):
        print(f"[Agência {id_agencia}] {escritos} evento(s) gravado(s) no estado e não no log: escritos agora",
              flush=True)
    # O relógio é reconstruído a partir do log e, no Sprint 4, também dos vetores
    # guardados no estado: se a agência caiu entre gravar o estado e escrever no
    # log, o relógio não volta para trás de um vetor que já foi entregue a alguém.
    eventos_log = app.state.registro.ler_eventos()
    vetores = [e.get("timestampVetorial") for e in eventos_log] + app.state.duravel.vetores()
    for vetor in vetores:
        if isinstance(vetor, list) and len(vetor) == config.NUMERO_AGENCIAS:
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
        # A última renúncia, se ela não foi encerrada antes do prazo (RENUNCIA_ENCERRADA
        # depois dela: "nenhuma outra agência no ar"); senão, ela voltaria no reinício.
        ultimo = next((e for e in reversed(eventos_log)
                       if e.get("tipo") in ("LIDER_RENUNCIOU", "RENUNCIA_ENCERRADA")), None)
        if ultimo is not None and ultimo.get("tipo") == "LIDER_RENUNCIOU":
            d = ultimo.get("detalhes", {})
            app.state.bully.restaurar_renuncia(ultimo.get("horaParede"), d.get("recusaSegundos", 0))
    app.state.contas = ContaRepository(app.state.duravel.contas)
    app.state.idempotencia = Idempotencia(app.state.duravel.idempotencia)
    # Sprint 4 (S4-D5): não há mais RabbitMQ. A transferência entre agências é um
    # 2PC por HTTP entre as agências (coordenador.py e participante.py).
    # 2PC (Sprint 4). `opcoes_2pc` serve aos testes (cliente HTTP falso, intervalos curtos).
    opcoes_2pc = opcoes_2pc or {}
    app.state.participante = Participante(app.state, **opcoes_2pc.get("participante", {}))
    app.state.coordenador = Coordenador(app.state, **opcoes_2pc.get("coordenador", {}))
    # Parte F: com SNS_TOPIC_ARN, a coordenadora publica cada decisão no SNS.
    app.state.coordenador.eventos_nuvem = (opcoes_2pc["eventos_nuvem"](app.state) if "eventos_nuvem" in opcoes_2pc
                                           else criar_eventos_nuvem(app.state))
    nuvem = app.state.coordenador.eventos_nuvem
    # Sem esta linha, o aluno que esqueceu o SNS_TOPIC_ARN só perceberia pela
    # falta de comprovantes.
    print(f"[Agência {id_agencia}] nuvem: " + (
        f"publicando as decisões em {nuvem.topico} "
        + ("(com outbox: reenvia até o SNS aceitar)" if nuvem.outbox else "(melhor esforço, OUTBOX=0)")
        if nuvem else "desligada (SNS_TOPIC_ARN vazio)"), flush=True)
    # Injeção de falhas (Parte D): diz qual ponto está armado. Um valor digitado
    # errado não derruba nada, e sem este aviso o cenário "não falharia" sem motivo.
    ponto = falhas.ponto_ativo(id_agencia)
    if ponto:
        print(f"[Agência {id_agencia}] FALHA_2PC=" + (
            f"{ponto}: esta agência vai cair nesse ponto (uma vez)" if ponto in falhas.PONTOS
            else f"{ponto!r} NÃO é um ponto conhecido; nada vai falhar. Use um de: {', '.join(falhas.PONTOS)}"),
            flush=True)
    parados = len(app.state.duravel.outbox)
    if parados and (nuvem is None or not nuvem.outbox):
        # Entradas gravadas com o outbox ligado continuam no disco, mas agora
        # ninguém as reenvia: avisa, em vez de deixá-las paradas em silêncio.
        print(f"[Agência {id_agencia}] nuvem: {parados} evento(s) de comprovante no outbox NÃO serão "
              "reenviados enquanto o outbox estiver desligado (ligue OUTBOX=1 e SNS_TOPIC_ARN).", flush=True)
    if app.state.bully is not None:
        # Renúncia (S4-D13): recusada enquanto houver transação em votação.
        app.state.bully.votacao_aberta = app.state.coordenador.votacao_aberta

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

# BULLY=0 sobe a agência sem eleição de líder: ela mesma coordena as próprias
# transferências 2PC (usado em testes que não precisam do Bully).
app = criar_app(bully=os.environ.get("BULLY", "1") != "0")
