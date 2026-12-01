"""Controller de transferências (Sprint 4, Parte C, seção 7.2): toda transferência
passa pelo Two-Phase Commit, coordenado pela líder do Bully.

Até o Sprint 3, a origem debitava e publicava o crédito no RabbitMQ: se a agência
caísse entre as duas etapas, ou o destino não existisse, o dinheiro sumia. Agora:
- qualquer agência recebe o pedido do cliente (POST /transferencias);
- quem COORDENA é a líder eleita; se a agência que recebeu não é a líder, ela
  encaminha o pedido (POST /2pc/coordenar, rota interna);
- as duas agências envolvidas (débito e crédito) são as participantes; entre
  contas da mesma agência, ela participa duas vezes (decisão S4-D6).

Respostas (seção 7.2 e DECISOES, "Códigos de status além dos do roteiro"):
- 200: COMMIT, a transferência aconteceu;
- 422: ABORT, com os motivos (saldo insuficiente, conta inexistente...);
- 400 / 404 / 403: validações antes de abrir a transação (como nos Sprints 1-3);
- 409 EM_ANDAMENTO: a mesma Idempotency-Key ainda está em votação;
- 503 SEM_LIDER ou COORDENADOR_INACESSIVEL: nada começou, pode tentar de novo;
- 503 RESULTADO_INCERTO: o pedido saiu e a resposta não veio. A transferência pode
  ter acontecido; repetir com a MESMA Idempotency-Key devolve o resultado real.

A Idempotency-Key define o txId (`coordenador.derivar_tx_id`): repetir o pedido
com a mesma chave é a mesma transação, mesmo que caia em outra agência de entrada.
"""
from __future__ import annotations

import asyncio
from typing import Annotated

import httpx
from fastapi import Header, HTTPException, Request
from pydantic import BaseModel, Field, StrictInt, model_validator

from .. import config
from ..models import TransferenciaIn, Vetor, reais_para_centavos
from ..respostas import JSONResponseUTF8 as JSONResponse
from ..security import TokenInterno, UsuarioAutenticado, garantir_posse
from ..services.coordenador import MOTIVO_ABORTO_PRESUMIDO, derivar_tx_id
from ..services.idempotencia import validar_chave_cliente
from ..services.participante import PREPARADO

ChaveIdempotencia = Annotated[str | None, Header(alias="Idempotency-Key")]

TIMEOUT_ENCAMINHAR_S = 15.0       # o mesmo do roteiro (7.2)
ESPERA_RESULTADO_INCERTO_S = 2.0  # quanto perguntar à líder antes de responder 503
MOTIVO_DELEGACAO_MUTUA = ("Duas líderes começaram esta transferência ao mesmo tempo e as duas a abortaram. "
                          "Nenhum valor foi movido.")


class CoordenarIn(BaseModel):
    """Corpo da rota interna /2pc/coordenar (agência de entrada -> líder)."""
    txId: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,100}$")]
    idOrigem: Annotated[StrictInt, Field(ge=0)]
    idDestino: Annotated[StrictInt, Field(ge=0)]
    valor: float = Field(..., gt=0, allow_inf_nan=False)
    usuario: Annotated[str, Field(min_length=1, max_length=50)]  # obrigatório: a posse é conferida no voto
    vetorEsperado: Vetor | None = None

    @model_validator(mode="after")
    def _contas_diferentes(self):
        if self.idOrigem == self.idDestino:
            raise ValueError("origem e destino devem ser contas diferentes")
        return self


def _sem_lider(detalhe: str) -> tuple[int, dict]:
    return 503, {"detail": detalhe, "codigo": "SEM_LIDER"}


async def executar(estado, *, tx_id: str, id_origem: int, id_destino: int, valor: float, usuario: str | None,
                   vetor_esperado: list[int] | None = None) -> tuple[int, dict]:
    """Leva a transação até a líder (ou coordena aqui, se esta agência é a líder).
    Devolve (status HTTP, corpo)."""
    bully = estado.bully
    if bully is None:
        lider = estado.id_agencia  # BULLY=0: a própria agência coordena (testes sem o Bully)
    else:
        lider = bully.lider
        if lider is None or bully.eleicao_em_andamento or (lider == estado.id_agencia and bully.recusando()):
            return _sem_lider("Sem líder eleita no momento (eleição em andamento). Nada foi aplicado; tente de novo.")
    pedido = {"tx_id": tx_id, "id_origem": id_origem, "id_destino": id_destino, "valor": valor,
              "usuario": usuario, "vetor_esperado": vetor_esperado}
    if lider == estado.id_agencia:
        status, corpo = await estado.coordenador.coordenar(**pedido)
    else:
        status, corpo = await _encaminhar(estado, lider, pedido)
    if status == 409 and corpo.get("coordenadorDaTransacao") is not None:
        # Uma líder anterior coordena esta transação: o resultado real é o dela.
        decidido = await _perguntar_status(estado, corpo["coordenadorDaTransacao"], tx_id, _impressao(pedido),
                                           visitadas={lider})
        if decidido is not None:
            return decidido
    return status, corpo


def _impressao(pedido: dict) -> list:
    return [pedido["usuario"], pedido["id_origem"], pedido["id_destino"], reais_para_centavos(pedido["valor"])]


async def _encaminhar(estado, lider: int, pedido: dict) -> tuple[int, dict]:
    corpo = {"txId": pedido["tx_id"], "idOrigem": pedido["id_origem"], "idDestino": pedido["id_destino"],
             "valor": pedido["valor"], "usuario": pedido["usuario"], "vetorEsperado": pedido["vetor_esperado"]}
    try:
        async with asyncio.timeout(TIMEOUT_ENCAMINHAR_S):
            r = await estado.coordenador.cliente.post(
                f"{config.url_agencia(lider)}/2pc/coordenar", json=corpo,
                headers={"x-token-interno": config.token_interno()}, timeout=TIMEOUT_ENCAMINHAR_S)
    except (httpx.ConnectError, httpx.ConnectTimeout):
        # O pedido nem chegou: com certeza nada foi aplicado.
        return 503, {"detail": f"A coordenadora (agência {lider}) está inacessível e este pedido não chegou a ela. "
                               "Tente de novo: a mesma transferência não é aplicada duas vezes.",
                     "codigo": "COORDENADOR_INACESSIVEL"}
    except (httpx.HTTPError, asyncio.TimeoutError):
        # O pedido saiu e a resposta não veio: pode ter acontecido.
        decidido = await _esperar_decisao(estado, lider, pedido["tx_id"], _impressao(pedido))
        if decidido is not None:
            return decidido
        return 503, {"detail": f"A coordenadora (agência {lider}) não respondeu a tempo e a transferência pode ter "
                               "sido concluída. Repita a transferência com a mesma Idempotency-Key para saber o "
                               "resultado: o reenvio com a mesma chave não transfere duas vezes.",
                     "codigo": "RESULTADO_INCERTO", "txId": pedido["tx_id"], "coordenador": lider}
    try:
        dados = r.json()
    except ValueError:
        dados = {"detail": f"Resposta inválida da coordenadora ({r.status_code})."}
    if r.status_code == 409 and dados.get("codigo") == "NAO_SOU_LIDER":
        return _sem_lider("A liderança mudou durante o pedido. Nada foi aplicado; tente de novo.")
    return r.status_code, dados


async def _perguntar_status(estado, agencia: int, tx_id: str, impressao: list,
                            saltos: int = 1, visitadas: set[int] | None = None) -> tuple[int, dict] | None:
    """O resultado definitivo de `tx_id` segundo a coordenadora `agencia`, ou None
    se ainda não há um. `visitadas`: as coordenadoras que já disseram "a dona é
    outra" nesta consulta."""
    visitadas = set(visitadas or ()) | {agencia}
    try:
        async with asyncio.timeout(2.0):
            r = await estado.coordenador.cliente.get(f"{config.url_agencia(agencia)}/2pc/status/{tx_id}",
                                                     headers={"x-token-interno": config.token_interno()}, timeout=2.0)
        dados = r.json() if r.status_code == 200 else {}
        decisao = dados.get("decisao")
    except (httpx.HTTPError, ValueError, AttributeError, asyncio.TimeoutError):
        return None
    if dados.get("coordenadaPor") is not None and dados["coordenadaPor"] in visitadas and decisao == "ABORT":
        # Delegação mútua (auditoria final, bug 2): duas líderes começaram o mesmo
        # txId e cada uma achou que a dona era a outra. Quem delega só aborta o que
        # está ligado a ela, então nenhuma deu COMMIT: o resultado é ABORT.
        return 422, {"txId": tx_id, "resultado": "ABORT", "motivos": [MOTIVO_DELEGACAO_MUTUA],
                     "codigos": ["DELEGACAO_MUTUA"], "coordenador": agencia, "consultadoNaCoordenadora": True,
                     "vetorDecisao": dados.get("vetorEnvio")}
    if dados.get("coordenadaPor") is not None and saltos > 0:
        # Essa agência não é a dona: pergunta a quem é.
        return await _perguntar_status(estado, dados["coordenadaPor"], tx_id, impressao, saltos - 1, visitadas)
    if decisao not in ("COMMIT", "ABORT") or dados.get("coordenadaPor") is not None:
        return None
    if "estado" not in dados:
        # "Transação desconhecida" (aborto presumido) serve para o participante,
        # mas não é resposta definitiva para o cliente: a coordenadora pode ter
        # caído antes de gravar o PREPARANDO, e repetir a chave abriria uma
        # coordenação nova que pode dar COMMIT. Fica incerto (503).
        return None
    if dados.get("entregaPendente"):
        # Aborto presumido que os participantes ainda não aceitaram: outra líder
        # pode ter coordenado o mesmo txId (auditoria final, bug 1). Fica incerto.
        return None
    if dados.get("impressao") is not None and dados["impressao"] != impressao:
        return 422, {"detail": "Esta Idempotency-Key já foi usada para outra transferência.",
                     "codigo": "CHAVE_REUTILIZADA", "txId": tx_id}
    presumido = decisao == "ABORT" and dados.get("presumido")
    return (200 if decisao == "COMMIT" else 422), {
        "txId": tx_id, "resultado": decisao,
        "motivos": [MOTIVO_ABORTO_PRESUMIDO] if presumido else [],
        "codigos": ["ABORTO_PRESUMIDO"] if presumido else [],
        "coordenador": agencia, "consultadoNaCoordenadora": True, "vetorDecisao": dados.get("vetorEnvio")}


async def _esperar_decisao(estado, agencia: int, tx_id: str, impressao: list) -> tuple[int, dict] | None:
    fim = asyncio.get_running_loop().time() + ESPERA_RESULTADO_INCERTO_S
    while asyncio.get_running_loop().time() < fim:
        decidido = await _perguntar_status(estado, agencia, tx_id, impressao)
        if decidido is not None:
            return decidido
        await asyncio.sleep(0.5)
    return None


def aplicar_decisao_local(estado, corpo: dict) -> None:
    """Regra T7: se esta agência participa e ainda não recebeu a decisão (ela
    estava a caminho), aplica agora, para devolver o saldo e o vetor certos."""
    if corpo.get("resultado") in ("COMMIT", "ABORT") and corpo.get("coordenador") is not None:
        if any(p["estado"] == PREPARADO for p in estado.participante.da_transacao(corpo["txId"])):
            estado.participante.decidir({"txId": corpo["txId"], "decisao": corpo["resultado"],
                                         "coordenador": corpo["coordenador"],
                                         "vetorEnvio": corpo.get("vetorDecisao")})


def montar_resposta(estado, status: int, corpo: dict, id_origem: int) -> tuple[int, dict]:
    from .contas_controller import conta_para_resposta  # import local: evita ciclo

    if status in (200, 422) and corpo.get("resultado") in ("COMMIT", "ABORT"):
        aplicar_decisao_local(estado, corpo)
        if status == 200:
            corpo = {**corpo, "mensagem": "Transferência concluída (2PC: débito e crédito confirmados)."}
        else:
            motivos = "; ".join(corpo.get("motivos") or []) or "a transação foi abortada"
            texto = f"Transferência não realizada: {motivos}"
            corpo = {**corpo, "detail": texto, "mensagem": texto}
        origem = estado.contas.obter(id_origem)
        if origem is not None:
            corpo["contaOrigem"] = conta_para_resposta(origem)
    return status, corpo


def validar_antes(estado, body: TransferenciaIn, usuario: str) -> None:
    """Validações que não precisam do 2PC (dão sempre o mesmo resultado)."""
    if body.idOrigem == body.idDestino:
        raise HTTPException(status_code=400, detail="Origem e destino devem ser contas diferentes.")
    if config.agencia_responsavel(body.idOrigem) == estado.id_agencia:
        origem = estado.contas.obter(body.idOrigem)
        if origem is None:
            raise HTTPException(status_code=404, detail="Conta de origem não encontrada nesta agência.")
        garantir_posse(origem, usuario)
    # O destino NÃO é conferido aqui (nem quando é desta agência): quem diz se ele
    # existe é o voto do participante, e o cliente recebe o 422 ABORT do 2PC,
    # como na tarefa 7.3-5 do roteiro.


async def transferir(request: Request, body: TransferenciaIn, usuario: UsuarioAutenticado,
                     idempotency_key: ChaveIdempotencia = None):
    """POST /transferencias (rota pública, com JWT)."""
    estado = request.app.state
    validar_chave_cliente(idempotency_key)
    validar_antes(estado, body, usuario)
    tx_id = derivar_tx_id(usuario, "tr", idempotency_key)
    status, corpo = await executar(estado, tx_id=tx_id, id_origem=body.idOrigem, id_destino=body.idDestino,
                                   valor=centavos_ok(body.valor), usuario=usuario)
    if status == 503 and corpo.get("codigo") == "RESULTADO_INCERTO" and not idempotency_key:
        # Sem chave, o txId foi sorteado: repetir criaria OUTRA transferência.
        corpo = {**corpo, "detail": (
            f"A coordenadora (agência {corpo.get('coordenador')}) não respondeu a tempo e a transferência pode ter "
            "sido concluída. Este pedido foi enviado sem Idempotency-Key: NÃO repita a transferência; confira o "
            f"saldo e o extrato da conta antes (txId {tx_id}).")}
    status, corpo = montar_resposta(estado, status, corpo, body.idOrigem)
    return JSONResponse(status_code=status, content=corpo)


def centavos_ok(valor: float) -> float:
    """O valor que circula entre as agências: em reais, já arredondado a centavos."""
    return reais_para_centavos(valor) / 100


async def coordenar_a_requisicao(request: Request, body: CoordenarIn, _: TokenInterno):
    """POST /2pc/coordenar (rota interna): outra agência pede para esta líder
    coordenar. Se esta agência não é (mais) a líder, recusa sem abrir nada."""
    estado = request.app.state
    bully = estado.bully
    if bully is not None and (bully.lider != estado.id_agencia or bully.recusando()):
        return JSONResponse(status_code=409, content={"detail": "Esta agência não é a líder.", "codigo": "NAO_SOU_LIDER",
                                                      "liderAtual": bully.lider})
    status, corpo = await estado.coordenador.coordenar(
        tx_id=body.txId, id_origem=body.idOrigem, id_destino=body.idDestino, valor=body.valor,
        usuario=body.usuario, vetor_esperado=body.vetorEsperado)
    return JSONResponse(status_code=status, content=corpo)
