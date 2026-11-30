"""Controller de transferências (Parte D do Sprint 1, mensageria no Sprint 2) e
idempotência (funcionalidade adicional do Sprint 1).

A transferência local continua igual. Na transferência entre agências, o Sprint 1
chamava a outra agência por REST. Agora a origem debita, publica um evento na
exchange do RabbitMQ e responde. Quem aplica o crédito é a agência de destino, de
forma assíncrona, quando consumir a mensagem (ver creditos_consumer.py).

Por isso a resposta 200 significa só "o broker aceitou a mensagem". Se a
publicação falhar, o débito é estornado e a resposta é 503.

A idempotência segue valendo: o cliente manda um cabeçalho `Idempotency-Key`, e a
chave vira o `messageId` da mensagem. Um reenvio com a mesma chave não debita nem
publica de novo, e o consumidor ignora um `messageId` já creditado.
"""
import uuid
from typing import Annotated

from fastapi import Header, HTTPException, Request

from .. import config
from ..models import TransferenciaIn, reais_para_centavos
from ..security import UsuarioAutenticado, garantir_posse
from ..services.conta_repository import saldo_disponivel_centavos
from ..services.idempotencia import Idempotencia, validar_chave_cliente
from ..services.mensageria import FalhaPublicacao, routing_key_creditar

ChaveIdempotencia = Annotated[str | None, Header(alias="Idempotency-Key")]


def _estornar(estado, origem: dict, valor_centavos: int, detalhes: dict, motivo: str,
              vetor_antes: list[int], vetor_debito: list[int]) -> None:
    """Desfaz o débito local e deixa o estorno registrado no log.

    Sprint 3 (D21): se nada mais mexeu na conta desde o débito, ela volta a ter o
    vetor de antes. O saldo voltou ao que era, então para o app é como se a conta
    não tivesse mudado (sem isso, o app levaria um 409 por uma transferência que
    nem aconteceu)."""
    origem["saldo_centavos"] += valor_centavos
    if origem.get("vetor") == vetor_debito:
        origem["vetor"] = vetor_antes
    estado.duravel.salvar()
    estado.registro.registrar("TRANSFERENCIA_ESTORNADA", estado.relogio.evento_local(), {**detalhes, "motivo": motivo})


def _id_mensagem(usuario: str, chave: str | None) -> str:
    """messageId da mensagem no RabbitMQ. Com chave, é derivado dela de forma
    determinística (um reenvio gera o mesmo id e o consumidor descarta a cópia),
    mas por usuário: a mesma chave usada por duas pessoas não colide."""
    if chave is None:
        return str(uuid.uuid4())
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"iceibank:transferencia:{usuario}:{chave}"))


async def transferir(
    request: Request,
    body: TransferenciaIn,
    usuario: UsuarioAutenticado,
    idempotency_key: ChaveIdempotencia = None,
) -> dict:
    estado = request.app.state
    store: Idempotencia = estado.idempotencia
    validar_chave_cliente(idempotency_key)

    # Posse antes de olhar a chave (Sprint 3, revisão): senão alguém com a chave de
    # outra pessoa receberia a resposta guardada dela.
    origem = estado.contas.obter(body.idOrigem)
    if origem is None:
        raise HTTPException(status_code=404, detail="Conta de origem não encontrada nesta agência.")
    garantir_posse(origem, usuario)

    # Reenvio de uma chave que já foi vista (namespace por usuário).
    chave = f"tr:{usuario}:{idempotency_key}" if idempotency_key else None
    if chave:
        registro = store.obter(chave)
        if registro is not None:
            if registro["status"] == Idempotencia.EM_ANDAMENTO:
                raise HTTPException(status_code=409, detail="Transferência com esta chave ainda em andamento.")
            if registro["status"] == Idempotencia.CONCLUIDA:
                estado.registro.registrar(
                    "TRANSFERENCIA_IDEMPOTENTE_REPETIDA", estado.relogio.evento_local(),
                    {"idempotencyKey": idempotency_key},
                )
                return registro["resposta"]

    # Validações. Elas dão sempre o mesmo resultado, então não precisam ser guardadas.
    _validar(estado, body, origem)

    valor_centavos = reais_para_centavos(body.valor)
    if chave:
        store.marcar_em_andamento(chave)
    try:
        resposta = await _executar(estado, body, origem, valor_centavos, _id_mensagem(usuario, idempotency_key))
    except BaseException:
        # Nada foi concluído: libera a chave para o cliente poder tentar de novo.
        if chave:
            store.remover(chave)
        raise
    if chave:
        store.concluir(chave, resposta)
    estado.duravel.salvar()  # débito, crédito local e chave gravados juntos
    return resposta


def _validar(estado, body: TransferenciaIn, origem: dict) -> None:
    if body.idOrigem == body.idDestino:
        raise HTTPException(status_code=400, detail="Origem e destino devem ser contas diferentes.")
    if saldo_disponivel_centavos(origem) < reais_para_centavos(body.valor):
        raise HTTPException(status_code=400, detail="Saldo insuficiente.")
    # Destino na mesma agência: confere antes de debitar (antes, debitava e depois
    # estornava, o que deixava um débito e um estorno no extrato à toa).
    if config.agencia_responsavel(body.idDestino) == estado.id_agencia and not estado.contas.existe(body.idDestino):
        raise HTTPException(status_code=404, detail="Conta de destino não encontrada.")


async def transferir_de(estado, body: TransferenciaIn, origem: dict, usuario: str, chave: str | None) -> dict:
    """Transferência chamada pelo /sincronizar (Sprint 3, D25). A posse e a chave
    de idempotência já foram conferidas por quem chama; aqui ficam as validações e
    a execução, iguais às do /transferencias."""
    _validar(estado, body, origem)
    if chave:
        estado.idempotencia.marcar_em_andamento(chave)
    try:
        return await _executar(estado, body, origem, reais_para_centavos(body.valor),
                               _id_mensagem(usuario, f"sync:{chave}" if chave else None))
    except BaseException:
        if chave:
            estado.idempotencia.remover(chave)
        raise


async def _executar(estado, body: TransferenciaIn, origem: dict, valor_centavos: int, message_id: str) -> dict:
    """Executa a transferência. A resposta traz `contaOrigem` (Sprint 3): o estado
    da conta de origem logo depois do débito, com o vetor novo, para o app
    atualizar o cache. Ela é montada antes do `await` da publicação, para não pegar
    uma operação que entre no meio."""
    from .contas_controller import conta_para_resposta  # import local: evita ciclo

    detalhes = {
        "idOrigem": body.idOrigem, "idDestino": body.idDestino, "valor": body.valor, "messageId": message_id,
    }
    agencia_destino = config.agencia_responsavel(body.idDestino)

    # Débito local (acontece sempre)
    vetor_antes = list(origem.get("vetor") or [])
    vetor_debito = estado.relogio.evento_local()
    origem["saldo_centavos"] -= valor_centavos
    origem["vetor"] = vetor_debito
    # Sem salvar() aqui (Sprint 4): quem chama grava UMA vez, junto com a chave de
    # idempotência. Este caminho (débito + RabbitMQ) é o do Sprint 2 e sai na
    # Parte C; a janela de queda durante o publish é justamente o defeito que o
    # 2PC resolve.
    estado.registro.registrar("TRANSFERENCIA_DEBITO", vetor_debito, detalhes)

    # Crédito na mesma agência (o destino já foi conferido em _validar)
    if agencia_destino == estado.id_agencia:
        destino = estado.contas.obter(body.idDestino)
        vetor_credito = estado.relogio.evento_local()
        destino["saldo_centavos"] += valor_centavos
        destino["vetor"] = vetor_credito
        estado.registro.registrar("TRANSFERENCIA_CREDITO", vetor_credito, detalhes)
        return {"mensagem": "Transferência concluída (mesma agência).", "contaOrigem": conta_para_resposta(origem)}

    # Entre agências: publica o evento e deixa o destino consumir quando puder.
    conta_depois_do_debito = conta_para_resposta(origem)
    vetor_envio = estado.relogio.ao_enviar()
    mensagem = {
        "messageId": message_id,
        "idConta": body.idDestino,
        "valorCentavos": valor_centavos,
        "vetorEnvio": vetor_envio,
        "origemAgencia": estado.id_agencia,
        "idOrigem": body.idOrigem,
        "idDestino": body.idDestino,
    }
    try:
        await estado.broker.publicar(routing_key_creditar(agencia_destino), mensagem, message_id)
    except FalhaPublicacao as erro:
        _estornar(estado, origem, valor_centavos, detalhes, f"falha ao publicar: {erro}", vetor_antes, vetor_debito)
        raise HTTPException(
            status_code=503,
            detail="Broker indisponível. A transferência não foi realizada e o débito foi estornado.",
        ) from erro
    estado.registro.registrar("TRANSFERENCIA_PUBLICADA", vetor_envio, {**detalhes, "agenciaDestino": agencia_destino})
    return {"mensagem": "Transferência publicada para a agência de destino (entrega assíncrona).",
            "contaOrigem": conta_depois_do_debito}
