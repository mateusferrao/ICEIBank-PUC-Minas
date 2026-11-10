"""Controller de contas (Parte C): criar, consultar, depositar, sacar.

Toda operação que muda o estado ganha um timestamp do relógio vetorial e é
gravada no event log. As contas ficam em memória (no ContaRepository dentro do
app.state).

Deixei os endpoints como `async def` de propósito. Assim eles rodam no event loop
único do Uvicorn, sem threadpool, e como não tem `await` entre ler e escrever o
saldo, uma operação numa conta não é interrompida por outra requisição.
"""
from typing import Annotated

from fastapi import Header, HTTPException, Request
from fastapi.responses import JSONResponse

from .. import config
from ..models import (CriarContaIn, SincronizarIn, TransferenciaIn, ValorIn, centavos_para_reais,
                      reais_para_centavos)
from ..security import UsuarioAutenticado, garantir_posse
from ..services.idempotencia import Idempotencia
from ..services.vetorial import comparar

ChaveIdempotencia = Annotated[str | None, Header(alias="Idempotency-Key")]


def conta_para_resposta(conta: dict) -> dict:
    """Monta a versão pública da conta: saldo em reais, sem os campos internos.

    `vetorAtual` (Sprint 3) é o vetor do último evento que alterou ESTA conta
    (decisão D21). É o que o app guarda e devolve no /sincronizar. O vetor da
    agência inteira continua no /health."""
    resposta = {
        "id": conta["id"],
        "nomeAluno": conta.get("nomeAluno"),
        "saldo": centavos_para_reais(conta["saldo_centavos"]),
        "vetorAtual": list(conta.get("vetor") or [0] * config.NUMERO_AGENCIAS),
    }
    if conta.get("dono") is not None:
        resposta["dono"] = conta["dono"]
    return resposta


# ---------------------------------------------------------------------------
# Idempotência de depósito, saque e sincronização (Sprint 3, decisão D22)
# ---------------------------------------------------------------------------
# O app gera uma chave quando a pessoa toca em "confirmar". Se a resposta se perde
# (timeout), a mesma chave vai de novo, pelo /depositar ou pelo /sincronizar, e a
# operação é aplicada uma vez só. A impressão digital (tipo, centavos, destino)
# não inclui o endpoint nem o vetorConhecido, para valer entre os dois caminhos.
def _chave(usuario: str, id_conta: int, chave: str) -> str:
    return f"op:{usuario}:{id_conta}:{chave}"


def _impressao(tipo: str, valor_centavos: int, id_destino: int | None = None) -> tuple:
    return (tipo, valor_centavos, id_destino)


def _reenvio(estado, chave: str | None, impressao: tuple) -> dict | None:
    """Se a chave já foi usada, devolve a resposta original (sem mexer no relógio)."""
    if chave is None:
        return None
    registro = estado.idempotencia.obter(chave)
    if registro is None:
        return None
    if registro["status"] == Idempotencia.EM_ANDAMENTO:
        raise HTTPException(status_code=409, detail="Operação com esta chave ainda em andamento.")
    if registro.get("impressao") != impressao:
        raise HTTPException(status_code=422, detail="Esta Idempotency-Key já foi usada para outra operação.")
    return registro["resposta"]


async def criar_conta(request: Request, body: CriarContaIn, usuario: UsuarioAutenticado) -> dict:
    estado = request.app.state
    if config.agencia_responsavel(body.id) != estado.id_agencia:
        raise HTTPException(
            status_code=400,
            detail=f"Conta {body.id} não pertence a esta agência (responsável: agência {config.agencia_responsavel(body.id)}).",
        )
    if estado.contas.existe(body.id):
        raise HTTPException(status_code=409, detail="Conta já existe.")

    ts = estado.relogio.evento_local()
    # O dono é sempre o usuário logado, cada um só cria conta para si mesmo.
    conta = {
        "id": body.id,
        "nomeAluno": body.nomeAluno or config.USUARIOS.get(usuario, {}).get("nome", usuario),
        "dono": usuario,
        "saldo_centavos": reais_para_centavos(body.saldoInicial),
        "vetor": ts,
    }
    estado.contas.salvar(conta)
    estado.registro.registrar(
        "CRIAR_CONTA", ts, {"id": body.id, "nomeAluno": body.nomeAluno, "saldoInicial": body.saldoInicial}
    )
    return conta_para_resposta(conta)


async def extrato(request: Request, id: int, usuario: UsuarioAutenticado) -> dict:
    """Histórico dos eventos de uma conta (nesta agência).

    É um endpoint só de leitura, para o frontend. Ele reaproveita o event log que
    já está gravado e filtra os eventos que citam essa conta.
    """
    estado = request.app.state
    conta = estado.contas.obter(id)
    if conta is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada nesta agência.")
    garantir_posse(conta, usuario)

    def referencia(detalhes: dict) -> bool:
        return id in (
            detalhes.get("id"),
            detalhes.get("idConta"),
            detalhes.get("idOrigem"),
            detalhes.get("idDestino"),
        )

    eventos = [e for e in estado.registro.ler_eventos() if referencia(e.get("detalhes", {}))]
    return {"conta": id, "eventos": eventos}


async def consultar_saldo(request: Request, id: int, usuario: UsuarioAutenticado) -> dict:
    conta = request.app.state.contas.obter(id)
    if conta is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada nesta agência.")
    garantir_posse(conta, usuario)
    return conta_para_resposta(conta)


def _obter_minha(estado, id: int, usuario: str) -> dict:
    conta = estado.contas.obter(id)
    if conta is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada nesta agência.")
    garantir_posse(conta, usuario)
    return conta


def _aplicar_deposito(estado, conta: dict, valor_reais: float, tipo_evento: str, extra: dict) -> None:
    ts = estado.relogio.evento_local()
    conta["saldo_centavos"] += reais_para_centavos(valor_reais)
    conta["vetor"] = ts
    estado.registro.registrar(tipo_evento, ts, {"id": conta["id"], "valor": valor_reais,
                                                 "novoSaldo": centavos_para_reais(conta["saldo_centavos"]), **extra})


def _aplicar_saque(estado, conta: dict, valor_reais: float, tipo_evento: str, extra: dict) -> None:
    valor_centavos = reais_para_centavos(valor_reais)
    if conta["saldo_centavos"] < valor_centavos:
        raise HTTPException(status_code=400, detail="Saldo insuficiente.")
    ts = estado.relogio.evento_local()
    conta["saldo_centavos"] -= valor_centavos
    conta["vetor"] = ts
    estado.registro.registrar(tipo_evento, ts, {"id": conta["id"], "valor": valor_reais,
                                                 "novoSaldo": centavos_para_reais(conta["saldo_centavos"]), **extra})


async def depositar(request: Request, id: int, body: ValorIn, usuario: UsuarioAutenticado,
                    idempotency_key: ChaveIdempotencia = None) -> dict:
    estado = request.app.state
    conta = _obter_minha(estado, id, usuario)
    chave = _chave(usuario, id, idempotency_key) if idempotency_key else None
    impressao = _impressao("DEPOSITO", reais_para_centavos(body.valor))
    anterior = _reenvio(estado, chave, impressao)
    if anterior is not None:
        return anterior
    # Sem `await` entre ler e alterar o saldo: nenhuma outra requisição entra no meio.
    _aplicar_deposito(estado, conta, body.valor, "DEPOSITO", {"idempotencyKey": idempotency_key} if chave else {})
    resposta = conta_para_resposta(conta)
    if chave:
        estado.idempotencia.concluir(chave, resposta, impressao)
    return resposta


async def sacar(request: Request, id: int, body: ValorIn, usuario: UsuarioAutenticado,
                idempotency_key: ChaveIdempotencia = None) -> dict:
    estado = request.app.state
    conta = _obter_minha(estado, id, usuario)
    chave = _chave(usuario, id, idempotency_key) if idempotency_key else None
    impressao = _impressao("SAQUE", reais_para_centavos(body.valor))
    anterior = _reenvio(estado, chave, impressao)
    if anterior is not None:
        return anterior
    _aplicar_saque(estado, conta, body.valor, "SAQUE", {"idempotencyKey": idempotency_key} if chave else {})
    resposta = conta_para_resposta(conta)
    if chave:
        estado.idempotencia.concluir(chave, resposta, impressao)
    return resposta


async def listar_contas(request: Request, usuario: UsuarioAutenticado) -> dict:
    """GET /contas (Sprint 3, decisão D15): as contas do usuário NESTA agência.

    Cada agência só conhece a própria partição. O app consulta as 3 e junta."""
    estado = request.app.state
    contas = sorted((c for c in estado.contas.todas() if c.get("dono") == usuario), key=lambda c: c["id"])
    return {"agencia": estado.id_agencia, "contas": [conta_para_resposta(c) for c in contas]}


async def sincronizar(request: Request, id: int, body: SincronizarIn, usuario: UsuarioAutenticado,
                      idempotency_key: ChaveIdempotencia = None):
    """POST /contas/{id}/sincronizar (Sprint 3, Parte E): aplica uma operação que
    o app fez offline, só se a conta não mudou desde a última leitura do app.

    A ordem das checagens evita vazar dados: 404 (conta) -> 403 (posse) -> reenvio
    com a mesma chave -> comparação de vetores -> aplicação. Entre comparar e
    aplicar não há `await` (exceto na transferência, protegida pela chave)."""
    from . import transferencias_controller  # import local: evita ciclo de import

    estado = request.app.state
    conta = _obter_minha(estado, id, usuario)
    valor_centavos = reais_para_centavos(body.valor)
    chave = _chave(usuario, id, idempotency_key) if idempotency_key else None
    impressao = _impressao(body.tipo, valor_centavos, body.idDestino if body.tipo == "TRANSFERENCIA" else None)
    anterior = _reenvio(estado, chave, impressao)
    if anterior is not None:
        return anterior

    if body.tipo == "TRANSFERENCIA" and body.idDestino is None:
        raise HTTPException(status_code=422, detail="Transferência precisa de idDestino.")

    vetor_conta = list(conta.get("vetor") or [0] * config.NUMERO_AGENCIAS)
    relacao = comparar(body.vetorConhecido, vetor_conta)
    if relacao != "IGUAIS":
        # A conta mudou desde a última leitura do app: não aplica às cegas e devolve
        # o estado real para o app decidir (no app: Reaplicar ou Descartar).
        estado.registro.registrar(
            "SINCRONIZACAO_CONFLITO", estado.relogio.evento_local(),
            {"id": id, "tipo": body.tipo, "valor": body.valor, "vetorConhecido": body.vetorConhecido,
             "vetorConta": vetor_conta, "relacao": relacao},
        )
        return JSONResponse(status_code=409, content={
            "erro": "Conflito detectado: o estado da conta mudou desde a última sincronização do app.",
            "detail": "Conflito: a conta mudou desde a última vez que o app a leu.",
            "relacao": relacao,
            "vetorConhecido": body.vetorConhecido,
            "vetorAtual": vetor_conta,
            "contaAtual": conta_para_resposta(conta),
        })

    extra = {"tipo": body.tipo, "idempotencyKey": idempotency_key, "vetorConhecido": body.vetorConhecido}
    if body.tipo == "DEPOSITO":
        _aplicar_deposito(estado, conta, body.valor, "SINCRONIZACAO_OFFLINE", extra)
        resposta = conta_para_resposta(conta)
    elif body.tipo == "SAQUE":
        _aplicar_saque(estado, conta, body.valor, "SINCRONIZACAO_OFFLINE", extra)
        resposta = conta_para_resposta(conta)
    else:
        # Transferência (D25): o mesmo caminho do /transferencias (débito local,
        # crédito local ou mensagem no RabbitMQ para a agência de destino).
        transferencia = TransferenciaIn(idOrigem=id, idDestino=body.idDestino, valor=body.valor)
        resultado = await transferencias_controller.transferir_de(estado, transferencia, conta, chave)
        estado.registro.registrar("SINCRONIZACAO_OFFLINE", estado.relogio.evento_local(),
                                  {"id": id, **extra, "idDestino": body.idDestino, "valor": body.valor})
        resposta = {**conta_para_resposta(conta), "mensagem": resultado["mensagem"]}
    if chave:
        estado.idempotencia.concluir(chave, resposta, impressao)
    return resposta
