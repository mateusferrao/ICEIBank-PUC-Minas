"""Controller de contas (Parte C): criar, consultar, depositar, sacar.

Toda operação que muda o estado ganha um timestamp do relógio vetorial e é
gravada no event log. Sprint 4: as contas ficam no estado durável, e toda
mudança chama `estado.duravel.salvar()` UMA vez, depois de mexer no saldo e na
chave de idempotência, e antes de responder (gravação atômica, seção 5.2).

Deixei os endpoints como `async def` de propósito. Assim eles rodam no event loop
único do Uvicorn, sem threadpool, e como não tem `await` entre ler e escrever o
saldo, uma operação numa conta não é interrompida por outra requisição.
"""
from typing import Annotated

from fastapi import Header, HTTPException, Request
from ..respostas import JSONResponseUTF8 as JSONResponse

from .. import config
from ..models import (CriarContaIn, SincronizarIn, TransferenciaIn, ValorIn, centavos_para_reais,
                      reais_para_centavos)
from ..security import UsuarioAutenticado, garantir_posse
from ..services.conta_repository import saldo_disponivel_centavos
from ..services.coordenador import derivar_tx_id
from ..services.idempotencia import validar_chave_cliente
from ..services.vetorial import comparar

ChaveIdempotencia = Annotated[str | None, Header(alias="Idempotency-Key")]


def _brl(centavos: int) -> str:
    """1234567 -> '12.345,67' (formato brasileiro, como nas mensagens de validação)."""
    reais, resto = divmod(abs(centavos), 100)
    texto = f"{reais:,}".replace(",", ".") + f",{resto:02d}"
    return ("-" if centavos < 0 else "") + texto


def conta_para_resposta(conta: dict, vetor: list[int] | None = None) -> dict:
    """Monta a versão pública da conta: saldo em reais, sem os campos internos.

    `vetorAtual` (Sprint 3) é o vetor do último evento que alterou ESTA conta
    (decisão D21). É o que o app guarda e devolve no /sincronizar. O vetor da
    agência inteira continua no /health."""
    resposta = {
        "id": conta["id"],
        "nomeAluno": conta.get("nomeAluno"),
        "saldo": centavos_para_reais(conta["saldo_centavos"]),
        # Sprint 4 (seção 5.4): quanto está travado por transferências 2PC em
        # andamento e quanto pode ser gasto agora.
        "reservado": centavos_para_reais(conta.get("reservado_centavos", 0)),
        "disponivel": centavos_para_reais(saldo_disponivel_centavos(conta)),
        "vetorAtual": list(vetor if vetor is not None else (conta.get("vetor") or [0] * config.NUMERO_AGENCIAS)),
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
def _vetor_comparado(estado, conta: dict) -> list[int]:
    """Vetor que o /sincronizar compara com o vetorConhecido do app.

    Padrão (D21): o vetor da conta. Com SYNC_VETOR=agencia, a agência usa o vetor
    da agência inteira, exatamente como o exemplo do roteiro (9.3). Esse modo existe
    só para comparar os dois comportamentos (pergunta 9.6-2)."""
    if config.SYNC_VETOR == "agencia":
        return estado.relogio.atual()
    return list(conta.get("vetor") or [0] * config.NUMERO_AGENCIAS)


def _resposta_com_vetor_do_modo(estado, conta: dict) -> dict:
    return conta_para_resposta(conta, _vetor_comparado(estado, conta) if config.SYNC_VETOR == "agencia" else None)


def _chave(usuario: str, id_conta: int, chave: str) -> str:
    return f"op:{usuario}:{id_conta}:{chave}"


def _impressao(tipo: str, valor_centavos: int, id_destino: int | None = None) -> list:
    # Lista, não tupla: é assim que ela volta do arquivo de estado (JSON) depois de
    # um reinício, e a comparação precisa continuar valendo.
    return [tipo, valor_centavos, id_destino]


def _reenvio(estado, chave: str | None, impressao: list) -> dict | None:
    """Se a chave já foi usada, devolve a resposta original (sem mexer no relógio)."""
    if chave is None:
        return None
    registro = estado.idempotencia.obter(chave)
    if registro is None:
        return None
    if list(registro.get("impressao") or []) != list(impressao):
        raise HTTPException(status_code=422, detail="Esta Idempotency-Key já foi usada para outra operação.")
    return registro["resposta"]


async def criar_conta(request: Request, body: CriarContaIn, usuario: UsuarioAutenticado) -> dict:
    estado = request.app.state
    if config.USUARIOS.get(usuario, {}).get("papel") == "operador":
        # D26: o operador cuida da eleição, não tem contas.
        raise HTTPException(status_code=403, detail="O operador não tem contas: entre com um usuário cliente.")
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
        "reservado_centavos": 0,
        "vetor": ts,
    }
    estado.contas.salvar(conta)
    estado.duravel.salvar_com_log(estado.registro, [
        ("CRIAR_CONTA", ts, {"id": body.id, "nomeAluno": body.nomeAluno, "saldoInicial": body.saldoInicial})])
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
    return _resposta_com_vetor_do_modo(request.app.state, conta)


def _obter_minha(estado, id: int, usuario: str) -> dict:
    conta = estado.contas.obter(id)
    if conta is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada nesta agência.")
    garantir_posse(conta, usuario)
    return conta


def _aplicar(estado, conta: dict, valor_reais: float, sinal: int) -> tuple[list[int], dict]:
    """Aplica depósito (sinal=+1) ou saque (-1) e devolve (vetor, detalhes) para o
    log. Quem chama guarda a chave de idempotência e grava o estado ANTES de
    escrever no log: se algo falhar depois, um reenvio não aplica de novo.

    Sprint 4 (seção 5.4, decisão S4-D8): o saque olha o saldo DISPONÍVEL (saldo
    menos o reservado por transferências 2PC em andamento) e responde 422."""
    valor_centavos = reais_para_centavos(valor_reais)
    if sinal < 0 and saldo_disponivel_centavos(conta) < valor_centavos:
        reservado = conta.get("reservado_centavos", 0)
        if reservado and conta["saldo_centavos"] >= valor_centavos:
            # O dinheiro existe, mas parte dele está em dúvida (reservada por uma
            # transferência 2PC em andamento): o cliente precisa saber o porquê.
            raise HTTPException(status_code=422, detail=(
                f"Saldo disponível insuficiente: R$ {_brl(saldo_disponivel_centavos(conta))} disponíveis; "
                f"R$ {_brl(reservado)} reservados por uma transferência em andamento."))
        raise HTTPException(status_code=422, detail="Saldo insuficiente.")
    ts = estado.relogio.evento_local()
    conta["saldo_centavos"] += sinal * valor_centavos
    conta["vetor"] = ts
    return ts, {"id": conta["id"], "valor": valor_reais, "novoSaldo": centavos_para_reais(conta["saldo_centavos"])}


async def _deposito_ou_saque(request: Request, id: int, body: ValorIn, usuario: str,
                             idempotency_key: str | None, tipo: str):
    estado = request.app.state
    validar_chave_cliente(idempotency_key)
    conta = _obter_minha(estado, id, usuario)
    chave = _chave(usuario, id, idempotency_key) if idempotency_key else None
    impressao = _impressao(tipo, reais_para_centavos(body.valor))
    anterior = _reenvio(estado, chave, impressao)
    if anterior is not None:
        return anterior
    # Sem `await` entre ler e alterar o saldo: nenhuma outra requisição entra no meio.
    ts, detalhes = _aplicar(estado, conta, body.valor, +1 if tipo == "DEPOSITO" else -1)
    resposta = conta_para_resposta(conta)
    if chave:
        estado.idempotencia.concluir(chave, resposta, impressao)
        detalhes["idempotencyKey"] = idempotency_key
    # Saldo, chave de idempotência e o evento do log gravados juntos.
    estado.duravel.salvar_com_log(estado.registro, [(tipo, ts, detalhes)])
    return resposta


async def depositar(request: Request, id: int, body: ValorIn, usuario: UsuarioAutenticado,
                    idempotency_key: ChaveIdempotencia = None):
    return await _deposito_ou_saque(request, id, body, usuario, idempotency_key, "DEPOSITO")


async def sacar(request: Request, id: int, body: ValorIn, usuario: UsuarioAutenticado,
                idempotency_key: ChaveIdempotencia = None):
    return await _deposito_ou_saque(request, id, body, usuario, idempotency_key, "SAQUE")


async def listar_contas(request: Request, usuario: UsuarioAutenticado) -> dict:
    """GET /contas (Sprint 3, decisão D15): as contas do usuário NESTA agência.

    Cada agência só conhece a própria partição. O app consulta as 3 e junta."""
    estado = request.app.state
    contas = sorted((c for c in estado.contas.todas() if c.get("dono") == usuario), key=lambda c: c["id"])
    return {"agencia": estado.id_agencia, "contas": [_resposta_com_vetor_do_modo(estado, c) for c in contas]}


async def sincronizar(request: Request, id: int, body: SincronizarIn, usuario: UsuarioAutenticado,
                      idempotency_key: ChaveIdempotencia = None):
    """POST /contas/{id}/sincronizar (Sprint 3, Parte E): aplica uma operação que
    o app fez offline, só se a conta não mudou desde a última leitura do app.

    A ordem das checagens evita vazar dados: 404 (conta) -> 403 (posse) -> reenvio
    com a mesma chave -> comparação de vetores -> aplicação. Entre comparar e
    aplicar não há `await` (exceto na transferência, protegida pela chave)."""
    from . import transferencias_controller  # import local: evita ciclo de import

    estado = request.app.state
    validar_chave_cliente(idempotency_key)
    conta = _obter_minha(estado, id, usuario)
    valor_centavos = reais_para_centavos(body.valor)
    chave = _chave(usuario, id, idempotency_key) if idempotency_key else None
    impressao = _impressao(body.tipo, valor_centavos, body.idDestino if body.tipo == "TRANSFERENCIA" else None)
    anterior = _reenvio(estado, chave, impressao)
    if anterior is not None:
        return anterior

    if body.tipo == "TRANSFERENCIA" and body.idDestino is None:
        raise HTTPException(status_code=422, detail="Transferência precisa de idDestino.")
    if body.tipo != "TRANSFERENCIA" and body.idDestino is not None:
        raise HTTPException(status_code=422, detail="idDestino só vale para transferência.")

    tx_id = None
    ja_votou = False
    if body.tipo == "TRANSFERENCIA":
        tx_id = derivar_tx_id(usuario, "sync", f"{id}:{idempotency_key}" if idempotency_key else None)
        # Reenvio de uma transferência que já chegou à votação (ex.: depois de um 503
        # RESULTADO_INCERTO): o débito é desta agência, então a participação dela diz
        # se o txId já foi votado. Nesse caso o vetor da conta pode ter mudado pelo
        # próprio COMMIT, e comparar daria um conflito falso; quem responde é a
        # coordenação, com o resultado real (auditoria final, bug 3).
        ja_votou = idempotency_key is not None and bool(estado.participante.da_transacao(tx_id))

    vetor_conta = _vetor_comparado(estado, conta)
    relacao = comparar(body.vetorConhecido, vetor_conta)
    if relacao != "IGUAIS" and not ja_votou:
        # A conta mudou desde a última leitura do app: não aplica às cegas e devolve
        # o estado real para o app decidir (no app: Reaplicar ou Descartar).
        estado.registro.registrar(
            "SINCRONIZACAO_CONFLITO", estado.relogio.evento_local(),
            {"id": id, "tipo": body.tipo, "valor": body.valor, "vetorConhecido": body.vetorConhecido,
             "vetorConta": vetor_conta, "relacao": relacao},
        )
        # O vetor da resposta é lido DEPOIS de registrar o conflito. No modo do
        # roteiro (vetor da agência), o próprio registro avança o vetor, e um
        # vetorAtual lido antes faria o "Reaplicar" dar 409 de novo, para sempre.
        vetor_resposta = _vetor_comparado(estado, conta)
        return JSONResponse(status_code=409, content={
            "erro": "Conflito detectado: o estado da conta mudou desde a última sincronização do app.",
            "detail": "Conflito: a conta mudou desde a última vez que o app a leu.",
            "codigo": "CONFLITO_VETOR",
            "relacao": relacao,
            "vetorConhecido": body.vetorConhecido,
            "vetorAtual": vetor_resposta,
            "contaAtual": conta_para_resposta(conta, vetor_resposta),
        })

    extra = {"tipo": body.tipo, "idempotencyKey": idempotency_key, "vetorConhecido": body.vetorConhecido}
    if (body.tipo == "SAQUE" and conta["saldo_centavos"] >= valor_centavos
            and saldo_disponivel_centavos(conta) < valor_centavos):
        # Sprint 4 (decisão S4-D12): o saldo dá, mas parte dele está reservada por
        # uma transferência 2PC que ainda não terminou. É passageiro: 409 (e não
        # 422) para o app manter a pendência e tentar de novo em seguida.
        return JSONResponse(status_code=409, content={
            "detail": "Parte do saldo está reservada por uma transferência em andamento. Tente de novo em instantes.",
            "codigo": "SALDO_RESERVADO",
            "contaAtual": _resposta_com_vetor_do_modo(estado, conta),
        })
    if body.tipo in ("DEPOSITO", "SAQUE"):
        ts, detalhes = _aplicar(estado, conta, body.valor, +1 if body.tipo == "DEPOSITO" else -1)
        resposta = _resposta_com_vetor_do_modo(estado, conta)
        if chave:
            estado.idempotencia.concluir(chave, resposta, impressao)
        estado.duravel.salvar_com_log(estado.registro, [("SINCRONIZACAO_OFFLINE", ts, {**detalhes, **extra})])
        return resposta

    # Transferência (D25): Sprint 4, o mesmo 2PC do /transferencias. O vetor que o
    # app conhecia vai junto até o participante da origem, que confere de novo, de
    # forma atômica, na hora de reservar (DECISOES, regra T16): entre a conferência
    # acima e o voto há esperas de rede.
    transferencia = TransferenciaIn(idOrigem=id, idDestino=body.idDestino, valor=body.valor)
    transferencias_controller.validar_antes(estado, transferencia, usuario)
    status, corpo = await transferencias_controller.executar(
        estado, tx_id=tx_id, id_origem=id, id_destino=body.idDestino,
        valor=transferencias_controller.centavos_ok(body.valor), usuario=usuario,
        vetor_esperado=body.vetorConhecido if config.SYNC_VETOR == "conta" else None)
    status, corpo = transferencias_controller.montar_resposta(estado, status, corpo, id)
    codigos = corpo.get("codigos") or []
    if status == 422 and "CONFLITO_VETOR" in codigos:
        vetor_resposta = _vetor_comparado(estado, conta)
        return JSONResponse(status_code=409, content={
            "erro": "Conflito detectado: o estado da conta mudou desde a última sincronização do app.",
            "detail": "Conflito: a conta mudou desde a última vez que o app a leu.",
            "codigo": "CONFLITO_VETOR", "relacao": comparar(body.vetorConhecido, vetor_resposta),
            "vetorConhecido": body.vetorConhecido, "vetorAtual": vetor_resposta,
            "contaAtual": conta_para_resposta(conta, vetor_resposta), "txId": tx_id})
    # SALDO_RESERVADO numa TRANSFERÊNCIA sincronizada fica 422: a chave já virou
    # um ABORT gravado (txId), e repetir com ela não mudaria o resultado.
    if status != 200:
        return JSONResponse(status_code=status, content=corpo)
    resposta = {**_resposta_com_vetor_do_modo(estado, conta), "mensagem": corpo["mensagem"], "txId": tx_id}
    if chave:
        estado.idempotencia.concluir(chave, resposta, impressao)
    estado.duravel.salvar_com_log(estado.registro, [(
        "SINCRONIZACAO_OFFLINE", estado.relogio.evento_local(),
        {"id": id, **extra, "idDestino": body.idDestino, "valor": body.valor, "txId": tx_id})])
    return resposta
