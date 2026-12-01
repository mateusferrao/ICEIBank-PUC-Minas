"""Papel de PARTICIPANTE no 2PC (Sprint 4, Parte B, seção 6).

Cada agência envolvida numa transferência responde a "preparar" (fase 1, voto) e
"decidir" (fase 2, decisão). Numa transferência entre contas da MESMA agência, ela
participa duas vezes da mesma transação (débito e crédito). Por isso a chave da
participação é `txId:tipo`.

Regras (seção 6):
- Votar SIM num débito reserva o valor e GRAVA EM DISCO antes de responder: é uma
  promessa, e ela precisa sobreviver a uma queda.
- Votar NAO grava o aborto e não reserva nada.
- A decisão aplica (COMMIT move o dinheiro) ou descarta (ABORT libera a reserva).
- Tudo é idempotente: a mesma pergunta ou a mesma decisão duas vezes não duplica
  o efeito (a rede pode repetir mensagens).
- Quem votou SIM e não recebeu a decisão está EM DÚVIDA: não decide sozinho;
  pergunta ao coordenador, repetidamente, até ter resposta.

Além do roteiro (DECISOES, regras T1, T6, T15 e T16):
- A TRANSAÇÃO (o txId inteiro, não só cada operação) fica ligada à coordenadora
  que a abriu. Um "preparar" do mesmo txId vindo de outra coordenadora recebe NAO,
  e a decisão de outra coordenadora é recusada. Sem isso, uma troca de líder no
  meio da transação poderia produzir duas decisões diferentes para o mesmo txId.
- Um ABORT de uma transação desconhecida grava uma LÁPIDE; e uma transação que
  este participante já sabe abortada (lápide ou outra operação ABORTADA) recebe
  NAO num "preparar" atrasado, sem reservar dinheiro.
- Uma decisão que contradiz o que já foi aplicado (COMMIT de algo abortado, ou o
  contrário) é recusada com 409 e um `codigo`, para a coordenadora não insistir.
- A consulta de quem está em dúvida só começa depois de um tempo mínimo desde o
  voto (a coordenadora ainda pode estar votando ou entregando).
- No débito, o participante confere a posse da conta (quando o coordenador manda o
  usuário) e, na sincronização offline, o vetor que o app conhecia.

Sem `await` entre ler e alterar o estado: preparar e decidir são síncronos, então
nenhuma outra requisição entra no meio (event loop único).
"""
from __future__ import annotations

import asyncio
import traceback
import os
import time
from typing import Callable

import httpx

from .. import config
from ..models import centavos_para_reais, reais_para_centavos
from .conta_repository import saldo_disponivel_centavos
from .falhas import falhar

PREPARADO = "PREPARADO"
COMMITADO = "COMMITADO"
ABORTADO = "ABORTADO"
LAPIDE = "LAPIDE"

INTERVALO_RESOLUCAO_S = 3.0
TIMEOUT_CONSULTA_S = 2.0
# Quanto esperar depois do voto antes de perguntar à coordenadora: mais que o
# prazo de voto (2 s) somado a uma tentativa de entrega (2 s). Antes disso a
# transação está "em andamento", e não "em dúvida".
IDADE_MINIMA_DUVIDA_S = float(os.environ.get("PARTICIPANTE_IDADE_MINIMA_S", "6"))


def chave_participacao(tx_id: str, tipo: str) -> str:
    return f"{tx_id}:{tipo}"


class Participante:
    def __init__(self, estado, *, criar_cliente: Callable[[], httpx.AsyncClient] | None = None,
                 intervalo: float = INTERVALO_RESOLUCAO_S, timeout: float = TIMEOUT_CONSULTA_S,
                 idade_minima: float = IDADE_MINIMA_DUVIDA_S) -> None:
        # `estado` é o app.state: duravel, contas, relogio, registro, id_agencia.
        self.estado = estado
        self.intervalo = intervalo
        self.timeout = timeout
        self.idade_minima = idade_minima
        self._criar_cliente = criar_cliente or (lambda: httpx.AsyncClient(trust_env=False))
        self._cliente: httpx.AsyncClient | None = None
        self._tarefa: asyncio.Task | None = None
        self._avisou_bloqueio: set[str] = set()
        self._resolvendo = False
        # PREPARADO lido do disco ao subir: a agência caiu depois de votar, então a
        # transação já está em dúvida e a consulta à coordenadora é imediata, sem
        # esperar `idade_minima` (seção 8.2 do roteiro; auditoria final, R3).
        self._da_subida: set[str] = {p["txId"] for p in self._participacoes.values() if p["estado"] == PREPARADO}

    # ------------------------------------------------------------- ajudantes
    @property
    def _participacoes(self) -> dict[str, dict]:
        return self.estado.duravel.participacoes

    def da_transacao(self, tx_id: str) -> list[dict]:
        return [p for p in self._participacoes.values() if p["txId"] == tx_id]

    def _detalhes(self, p: dict, **extra) -> dict:
        op = p.get("operacao") or {}
        return {"txId": p["txId"], "tipo": op.get("tipo"), "idConta": op.get("idConta"),
                "valor": op.get("valor"), "coordenador": p.get("coordenador"), **extra}

    def _falhar(self, ponto: str) -> None:
        falhar(ponto, self.estado.id_agencia)

    # --------------------------------------------------------------- fase 1
    def preparar(self, corpo: dict) -> dict:
        """POST /2pc/preparar. `corpo`: txId, operacao {tipo, idConta, valor (reais)},
        coordenador, vetorEnvio e, opcionais, usuario (posse do débito) e
        vetorEsperado (sincronização offline)."""
        estado = self.estado
        if corpo.get("vetorEnvio"):
            estado.relogio.ao_receber(corpo["vetorEnvio"])
        tx_id = corpo["txId"]
        operacao = {k: v for k, v in dict(corpo["operacao"]).items() if k in ("tipo", "idConta", "valor")}
        operacao["valorCentavos"] = reais_para_centavos(operacao["valor"])
        tipo = operacao["tipo"]
        coordenador = corpo["coordenador"]
        chave = chave_participacao(tx_id, tipo)
        da_tx = self.da_transacao(tx_id)

        dona = next((p.get("coordenador") for p in da_tx if p.get("coordenador") is not None), None)
        if dona is not None and dona != coordenador:
            return self._nao_sem_gravar(tx_id, operacao, coordenador, "VINCULADA_A_OUTRO_COORDENADOR",
                                        f"Transação ligada à coordenadora {dona}; recusada para a {coordenador}.",
                                        coordenadorDaTransacao=dona)

        existente = self._participacoes.get(chave)
        if existente is not None:
            if (existente["operacao"]["idConta"], existente["operacao"]["valorCentavos"]) != \
                    (operacao["idConta"], operacao["valorCentavos"]):
                return self._nao_sem_gravar(tx_id, operacao, coordenador, "OPERACAO_DIFERENTE",
                                            "Este txId já foi votado para outra operação.")
            # Idempotência: o coordenador pode repetir a pergunta. Responde o mesmo
            # voto, com o vetor já gravado (sem criar evento novo).
            resposta = {"voto": "NAO" if existente["estado"] == ABORTADO else "SIM",
                        "vetorEnvio": existente.get("vetor") or estado.relogio.atual(), "repetido": True}
            if resposta["voto"] == "NAO":
                resposta.update(motivo=existente.get("motivo"), codigo=existente.get("codigo"))
            return resposta

        p = {"txId": tx_id, "coordenador": coordenador, "operacao": operacao, "estado": None,
             "usuario": corpo.get("usuario"), "votoEm": time.time()}
        motivo, codigo = self._motivo_para_nao(p, da_tx, corpo.get("vetorEsperado"))

        if motivo:
            vetor = estado.relogio.ao_enviar()
            p.update(estado=ABORTADO, motivo=motivo, codigo=codigo, vetor=vetor)
            self._participacoes[chave] = p
            estado.duravel.salvar()
            estado.registro.registrar("2PC_VOTO_NAO", vetor, self._detalhes(p, motivo=motivo, codigo=codigo))
            return {"voto": "NAO", "motivo": motivo, "codigo": codigo, "vetorEnvio": vetor}

        conta = estado.contas.obter(operacao["idConta"])
        if tipo == "DEBITO":
            # O dinheiro fica "travado": continua no saldo, mas sai do disponível.
            conta["reservado_centavos"] = conta.get("reservado_centavos", 0) + operacao["valorCentavos"]
        vetor = estado.relogio.ao_enviar()
        p.update(estado=PREPARADO, vetor=vetor)
        self._participacoes[chave] = p
        estado.duravel.salvar()  # promessa durável ANTES de responder SIM
        estado.registro.registrar("2PC_VOTO_SIM", vetor, self._detalhes(p))
        self._falhar("participante-apos-votar")  # caiu depois de se comprometer, antes de responder
        return {"voto": "SIM", "vetorEnvio": vetor}

    def _nao_sem_gravar(self, tx_id: str, operacao: dict, coordenador: int, codigo: str, motivo: str,
                        **extra) -> dict:
        """NAO para um pedido que não pode mexer na participação que já existe."""
        vetor = self.estado.relogio.evento_local()
        self.estado.registro.registrar("2PC_VOTO_NAO", vetor, {
            "txId": tx_id, "tipo": operacao["tipo"], "idConta": operacao["idConta"], "valor": operacao["valor"],
            "coordenador": coordenador, "motivo": motivo, "codigo": codigo, "semGravar": True})
        return {"voto": "NAO", "motivo": motivo, "codigo": codigo, "vetorEnvio": vetor, **extra}

    def _motivo_para_nao(self, p: dict, da_tx: list[dict], vetor_esperado) -> tuple[str | None, str | None]:
        estado = self.estado
        op = p["operacao"]
        if any(x["estado"] in (LAPIDE, ABORTADO) for x in da_tx):
            return "Esta transação já foi abortada neste participante.", "JA_ABORTADA"
        if config.agencia_responsavel(op["idConta"]) != estado.id_agencia:
            return "Conta não pertence a esta agência.", "CONTA_DE_OUTRA_AGENCIA"
        conta = estado.contas.obter(op["idConta"])
        if conta is None:
            qual = "origem" if op["tipo"] == "DEBITO" else "destino"
            return f"Conta de {qual} {op['idConta']} não encontrada.", "CONTA_INEXISTENTE"
        if op["tipo"] != "DEBITO":
            return None, None
        if p.get("usuario") is not None and conta.get("dono") != p["usuario"]:
            return "Acesso negado: a conta de origem não pertence ao usuário.", "ACESSO_NEGADO"
        if vetor_esperado is not None and list(vetor_esperado) != list(conta.get("vetor") or []):
            return "A conta mudou desde a última leitura do app.", "CONFLITO_VETOR"
        if saldo_disponivel_centavos(conta) < op["valorCentavos"]:
            if vetor_esperado is not None and conta["saldo_centavos"] >= op["valorCentavos"]:
                return ("Parte do saldo está reservada por uma transferência em andamento.",
                        "SALDO_RESERVADO")
            if conta["saldo_centavos"] >= op["valorCentavos"]:
                return "Saldo disponível insuficiente (parte do saldo está reservada).", "SALDO_INSUFICIENTE"
            return "Saldo insuficiente.", "SALDO_INSUFICIENTE"
        return None, None

    # --------------------------------------------------------------- fase 2
    def decidir(self, corpo: dict) -> dict:
        """POST /2pc/decidir. `corpo`: txId, decisao (COMMIT/ABORT), vetorEnvio e o
        coordenador que decidiu. Devolve {"ok": True, "aplicadas": n, ...} ou
        {"erro", "codigo"} (409): TRANSACAO_DESCONHECIDA, VINCULADA_A_OUTRO_COORDENADOR
        ou DECISAO_CONFLITANTE. Os três são definitivos: insistir não muda nada."""
        estado = self.estado
        if corpo.get("vetorEnvio"):
            estado.relogio.ao_receber(corpo["vetorEnvio"])
        tx_id, decisao = corpo["txId"], corpo["decisao"]
        coordenador = corpo.get("coordenador")
        da_tx = self.da_transacao(tx_id)

        if not da_tx:
            if decisao == "COMMIT":
                return {"erro": "Transação desconhecida por este participante.", "codigo": "TRANSACAO_DESCONHECIDA"}
            # Lápide (regra T6): se o "preparar" chegar atrasado, ele vota NAO.
            vetor = estado.relogio.evento_local()
            self._participacoes[chave_participacao(tx_id, LAPIDE)] = {
                "txId": tx_id, "coordenador": coordenador, "operacao": None, "estado": LAPIDE, "vetor": vetor,
                "motivo": "ABORT recebido antes de qualquer voto."}
            estado.duravel.salvar()
            estado.registro.registrar("2PC_LAPIDE_ABORT", vetor, {"txId": tx_id, "coordenador": coordenador})
            return {"ok": True, "aplicadas": 0, "vetorEnvio": vetor}

        dona = next((p.get("coordenador") for p in da_tx if p.get("coordenador") is not None), None)
        if coordenador is not None and dona is not None and coordenador != dona:
            # Decisão de quem não é a coordenadora desta transação (regra T1): recusa.
            estado.registro.registrar("2PC_DECISAO_IGNORADA", estado.relogio.evento_local(),
                                      {"txId": tx_id, "decisao": decisao, "de": coordenador, "coordenador": dona})
            return {"erro": "Decisão de uma coordenadora que não é a desta transação.",
                    "codigo": "VINCULADA_A_OUTRO_COORDENADOR", "coordenadorDaTransacao": dona}

        reais = [p for p in da_tx if p["estado"] != LAPIDE]
        contraria = ABORTADO if decisao == "COMMIT" else COMMITADO
        if any(p["estado"] == contraria for p in reais) or (decisao == "COMMIT" and not reais):
            estado.registro.registrar("2PC_DECISAO_IGNORADA", estado.relogio.evento_local(),
                                      {"txId": tx_id, "decisao": decisao, "motivo": "contradiz o que já foi aplicado"})
            return {"erro": f"Decisão {decisao} contradiz o estado desta transação neste participante.",
                    "codigo": "DECISAO_CONFLITANTE"}

        pendentes = [p for p in reais if p["estado"] == PREPARADO]
        if not pendentes:
            ultimo = max((p.get("vetorDecisao") or p.get("vetor") or [0] for p in reais), default=None)
            return {"ok": True, "aplicadas": 0, "vetorEnvio": ultimo or estado.relogio.atual()}

        self._falhar("participante-antes-de-aplicar")  # caiu com a decisão em mãos, sem aplicá-la
        contas = {p["operacao"]["idConta"]: estado.contas.obter(p["operacao"]["idConta"]) for p in pendentes}
        if any(c is None for c in contas.values()):  # não deveria acontecer: o voto conferiu a conta
            return {"erro": "Conta da transação não existe mais.", "codigo": "CONTA_INEXISTENTE"}
        aplicados = []
        for p in pendentes:
            conta = contas[p["operacao"]["idConta"]]
            valor = p["operacao"]["valorCentavos"]
            vetor = estado.relogio.evento_local()
            if decisao == "COMMIT":
                if p["operacao"]["tipo"] == "DEBITO":
                    conta["saldo_centavos"] -= valor
                    conta["reservado_centavos"] = conta.get("reservado_centavos", 0) - valor
                else:
                    conta["saldo_centavos"] += valor
                conta["vetor"] = vetor  # D21: o vetor da conta é o do último evento que mudou o saldo
                p["estado"] = COMMITADO
            else:
                if p["operacao"]["tipo"] == "DEBITO":
                    conta["reservado_centavos"] = conta.get("reservado_centavos", 0) - valor
                p["estado"] = ABORTADO
                p.setdefault("motivo", "Decisão ABORT do coordenador.")
            p["vetorDecisao"] = vetor
            aplicados.append((p, vetor, conta))
        # Saldo, reserva e estado da transação mudam juntos, numa gravação só.
        # O evento do log vai na mesma gravação (o extrato vem do log).
        estado.duravel.salvar_com_log(estado.registro, [
            (f"2PC_{decisao}_APLICADO", vetor, self._detalhes(
                p, novoSaldo=centavos_para_reais(conta["saldo_centavos"]),
                reservado=centavos_para_reais(conta.get("reservado_centavos", 0))))
            for p, vetor, conta in aplicados])
        self._avisou_bloqueio.discard(tx_id)
        # `aplicadas`: quantas operações esta decisão aplicou agora. Numa decisão
        # repetida é 0, e isso mostra a idempotência (Pergunta 6.6-2).
        return {"ok": True, "aplicadas": len(aplicados), "vetorEnvio": aplicados[-1][1]}

    # ----------------------------------------------------- resolução de dúvida
    async def resolver_em_duvida(self) -> None:
        """Votou SIM e a decisão não chegou: pergunta à coordenadora GRAVADA na
        transação (nunca à líder atual), até ter COMMIT ou ABORT. Só pergunta depois
        de `idade_minima` desde o voto; as consultas são feitas em paralelo."""
        if self._resolvendo:
            return
        if self._cliente is None:
            self._cliente = self._criar_cliente()
        self._resolvendo = True
        try:
            agora = time.time()
            em_duvida: dict[str, int] = {}
            for p in list(self._participacoes.values()):
                if p["estado"] == PREPARADO and (agora - p.get("votoEm", 0) >= self.idade_minima
                                                 or p["txId"] in self._da_subida):
                    em_duvida.setdefault(p["txId"], p["coordenador"])
            respostas = await asyncio.gather(*(self._perguntar(c, tx) for tx, c in em_duvida.items()))
            for (tx_id, coordenador), resposta in zip(em_duvida.items(), respostas):
                decisao = resposta.get("decisao") if resposta else None
                if resposta and resposta.get("vetorEnvio"):
                    self.estado.relogio.ao_receber(resposta["vetorEnvio"])
                if decisao in ("COMMIT", "ABORT"):
                    r = self.decidir({"txId": tx_id, "decisao": decisao, "coordenador": coordenador})
                    if r.get("aplicadas"):  # pode já ter chegado pela entrega normal enquanto esperava
                        self.estado.registro.registrar(
                            "2PC_RESOLVIDA_POR_CONSULTA", self.estado.relogio.evento_local(),
                            {"txId": tx_id, "decisao": decisao, "coordenador": coordenador})
                elif resposta is None and tx_id not in self._avisou_bloqueio:
                    # Só é bloqueio quando a coordenadora NÃO responde. Se ela responde
                    # EM_ANDAMENTO, a votação ainda está correndo.
                    self._avisou_bloqueio.add(tx_id)
                    self.estado.registro.registrar(
                        "2PC_BLOQUEADA_AGUARDANDO_COORDENADOR", self.estado.relogio.evento_local(),
                        {"txId": tx_id, "coordenador": coordenador, "resposta": "sem resposta"})
        finally:
            self._resolvendo = False

    async def _perguntar(self, coordenador: int, tx_id: str) -> dict | None:
        try:
            async with asyncio.timeout(self.timeout):
                r = await self._cliente.get(f"{config.url_agencia(coordenador)}/2pc/status/{tx_id}",
                                            headers={"x-token-interno": config.token_interno()},
                                            timeout=self.timeout)
            corpo = r.json() if r.status_code == 200 else None
            return corpo if isinstance(corpo, dict) else None
        except (httpx.HTTPError, asyncio.TimeoutError, ValueError):
            return None

    async def _laco(self) -> None:
        while True:
            try:
                await self.resolver_em_duvida()
            except Exception as erro:  # noqa: BLE001 - o laço não pode morrer
                print(f"[Agência {self.estado.id_agencia}] erro na resolução de dúvida: {type(erro).__name__}",
                      flush=True)
                traceback.print_exc()
            await asyncio.sleep(self.intervalo)

    async def iniciar(self) -> None:
        self._tarefa = asyncio.create_task(self._laco())

    async def parar(self) -> None:
        if self._tarefa is not None:
            self._tarefa.cancel()
            try:
                await self._tarefa
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
        if self._cliente is not None:
            await self._cliente.aclose()
            self._cliente = None
