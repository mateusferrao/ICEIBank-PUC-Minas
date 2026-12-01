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
- A participação guarda QUEM é o coordenador. Um "preparar" da mesma transação
  vindo de outro coordenador recebe NAO, e a decisão de outro coordenador é
  ignorada. Sem isso, uma troca de líder no meio da transação poderia produzir duas
  decisões diferentes para o mesmo txId.
- Um ABORT de uma transação desconhecida grava uma LÁPIDE: se o "preparar" chegar
  atrasado, ele vota NAO e não reserva dinheiro.
- No débito, o participante confere a posse da conta (quando o coordenador manda o
  usuário) e, na sincronização offline, o vetor que o app conhecia.

Sem `await` entre ler e alterar o estado: preparar e decidir são síncronos, então
nenhuma outra requisição entra no meio (event loop único).
"""
from __future__ import annotations

import asyncio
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


def chave_participacao(tx_id: str, tipo: str) -> str:
    return f"{tx_id}:{tipo}"


class Participante:
    def __init__(self, estado, *, criar_cliente: Callable[[], httpx.AsyncClient] | None = None,
                 intervalo: float = INTERVALO_RESOLUCAO_S, timeout: float = TIMEOUT_CONSULTA_S) -> None:
        # `estado` é o app.state: duravel, contas, relogio, registro, id_agencia.
        self.estado = estado
        self.intervalo = intervalo
        self.timeout = timeout
        self._criar_cliente = criar_cliente or (lambda: httpx.AsyncClient(trust_env=False))
        self._cliente: httpx.AsyncClient | None = None
        self._tarefa: asyncio.Task | None = None
        self._avisou_bloqueio: set[str] = set()
        self._resolvendo = False

    # ------------------------------------------------------------- ajudantes
    @property
    def _participacoes(self) -> dict[str, dict]:
        return self.estado.duravel.participacoes

    def _detalhes(self, p: dict, **extra) -> dict:
        op = p.get("operacao") or {}
        return {"txId": p["txId"], "tipo": op.get("tipo"), "idConta": op.get("idConta"),
                "valor": op.get("valor"), "coordenador": p.get("coordenador"), **extra}

    def _responder(self, voto: str, vetor: list[int], p: dict) -> dict:
        resposta = {"voto": voto, "vetorEnvio": vetor}
        if voto == "NAO":
            resposta["motivo"] = p.get("motivo")
            resposta["codigo"] = p.get("codigo")
        return resposta

    # --------------------------------------------------------------- fase 1
    def preparar(self, corpo: dict) -> dict:
        """POST /2pc/preparar. `corpo`: txId, operacao {tipo, idConta, valor (reais)},
        coordenador, vetorEnvio e, opcionais, usuario (posse do débito) e
        vetorEsperado (sincronização offline)."""
        estado = self.estado
        if corpo.get("vetorEnvio"):
            estado.relogio.ao_receber(corpo["vetorEnvio"])
        tx_id = corpo["txId"]
        operacao = dict(corpo["operacao"])
        tipo = operacao["tipo"]
        coordenador = corpo["coordenador"]
        chave = chave_participacao(tx_id, tipo)

        lapide = self._participacoes.get(chave_participacao(tx_id, LAPIDE))
        existente = self._participacoes.get(chave)
        if existente is not None:
            if existente.get("coordenador") != coordenador:
                return self._votar_nao_sem_gravar(existente, coordenador)
            # Idempotência: o coordenador pode repetir a pergunta.
            voto = "NAO" if existente["estado"] == ABORTADO else "SIM"
            return self._responder(voto, estado.relogio.ao_enviar(), existente)

        p = {"txId": tx_id, "coordenador": coordenador, "operacao": operacao, "estado": None,
             "usuario": corpo.get("usuario")}
        p["operacao"]["valorCentavos"] = reais_para_centavos(operacao["valor"])
        motivo, codigo = self._motivo_para_nao(p, lapide, corpo.get("vetorEsperado"))

        if motivo:
            p.update(estado=ABORTADO, motivo=motivo, codigo=codigo)
            vetor = estado.relogio.ao_enviar()
            p["vetor"] = vetor
            self._participacoes[chave] = p
            estado.duravel.salvar()
            estado.registro.registrar("2PC_VOTO_NAO", vetor, self._detalhes(p, motivo=motivo, codigo=codigo))
            return self._responder("NAO", vetor, p)

        conta = estado.contas.obter(operacao["idConta"])
        if tipo == "DEBITO":
            # O dinheiro fica "travado": continua no saldo, mas sai do disponível.
            conta["reservado_centavos"] = conta.get("reservado_centavos", 0) + p["operacao"]["valorCentavos"]
        vetor = estado.relogio.ao_enviar()
        p.update(estado=PREPARADO, vetor=vetor)
        self._participacoes[chave] = p
        estado.duravel.salvar()  # promessa durável ANTES de responder SIM
        estado.registro.registrar("2PC_VOTO_SIM", vetor, self._detalhes(p))
        falhar("participante-apos-votar")  # caiu depois de se comprometer, antes de responder
        return self._responder("SIM", vetor, p)

    def _votar_nao_sem_gravar(self, existente: dict, coordenador: int) -> dict:
        """A transação já está ligada a outro coordenador (regra T1): NAO, sem mexer
        na participação que existe."""
        vetor = self.estado.relogio.ao_enviar()
        motivo = (f"Transação já votada para o coordenador {existente.get('coordenador')}; "
                  f"recusada para o coordenador {coordenador}.")
        self.estado.registro.registrar("2PC_VOTO_NAO", vetor, self._detalhes(
            existente, motivo=motivo, codigo="VINCULADA_A_OUTRO_COORDENADOR", pedidoPor=coordenador))
        return {"voto": "NAO", "motivo": motivo, "codigo": "VINCULADA_A_OUTRO_COORDENADOR",
                "coordenadorDaTransacao": existente.get("coordenador"), "vetorEnvio": vetor}

    def _motivo_para_nao(self, p: dict, lapide: dict | None, vetor_esperado) -> tuple[str | None, str | None]:
        estado = self.estado
        op = p["operacao"]
        if lapide is not None:
            return "A decisão ABORT desta transação chegou antes do voto.", "JA_ABORTADA"
        if config.agencia_responsavel(op["idConta"]) != estado.id_agencia:
            return "Conta não pertence a esta agência.", "CONTA_DE_OUTRA_AGENCIA"
        conta = estado.contas.obter(op["idConta"])
        if conta is None:
            return "Conta não encontrada nesta agência.", "CONTA_INEXISTENTE"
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
        coordenador que decidiu. Devolve {"ok": True, ...} ou {"erro": ...}."""
        estado = self.estado
        if corpo.get("vetorEnvio"):
            estado.relogio.ao_receber(corpo["vetorEnvio"])
        tx_id, decisao = corpo["txId"], corpo["decisao"]
        coordenador = corpo.get("coordenador")

        minhas = [p for p in self._participacoes.values() if p["txId"] == tx_id and p["estado"] != LAPIDE]
        if not minhas:
            if decisao == "ABORT":
                # Lápide (regra T6): se o "preparar" chegar atrasado, ele vota NAO.
                chave = chave_participacao(tx_id, LAPIDE)
                if chave not in self._participacoes:
                    vetor = estado.relogio.evento_local()
                    self._participacoes[chave] = {"txId": tx_id, "coordenador": coordenador, "operacao": None,
                                                  "estado": LAPIDE, "vetor": vetor,
                                                  "motivo": "ABORT recebido antes de qualquer voto."}
                    estado.duravel.salvar()
                    estado.registro.registrar("2PC_LAPIDE_ABORT", vetor, {"txId": tx_id, "coordenador": coordenador})
                return {"ok": True, "vetorEnvio": estado.relogio.ao_enviar()}
            return {"erro": "Transação desconhecida por este participante."}

        if coordenador is not None and any(p.get("coordenador") != coordenador for p in minhas):
            # Decisão de um coordenador que não é o desta transação (regra T1): ignora.
            estado.registro.registrar("2PC_DECISAO_IGNORADA", estado.relogio.evento_local(),
                                      {"txId": tx_id, "decisao": decisao, "de": coordenador,
                                       "coordenador": minhas[0].get("coordenador")})
            return {"erro": "Decisão de um coordenador que não é o desta transação."}

        pendentes = [p for p in minhas if p["estado"] == PREPARADO]
        if pendentes:
            falhar("participante-antes-de-aplicar")  # caiu com a decisão em mãos, sem aplicá-la
        aplicados = []
        for p in pendentes:
            conta = estado.contas.obter(p["operacao"]["idConta"])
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
        if aplicados:
            # Saldo, reserva e estado da transação mudam juntos, numa gravação só.
            estado.duravel.salvar()
            for p, vetor, conta in aplicados:
                estado.registro.registrar(f"2PC_{decisao}_APLICADO", vetor, self._detalhes(
                    p, novoSaldo=centavos_para_reais(conta["saldo_centavos"]),
                    reservado=centavos_para_reais(conta.get("reservado_centavos", 0))))
            self._avisou_bloqueio.discard(tx_id)
        # `aplicadas`: quantas operações esta decisão aplicou agora. Numa decisão
        # repetida é 0, e isso mostra a idempotência (Pergunta 6.6-2).
        return {"ok": True, "aplicadas": len(aplicados), "vetorEnvio": estado.relogio.ao_enviar()}

    # ----------------------------------------------------- resolução de dúvida
    async def resolver_em_duvida(self) -> None:
        """Votou SIM e a decisão não chegou: pergunta ao coordenador GRAVADO na
        participação (nunca à líder atual), até ter COMMIT ou ABORT."""
        if self._resolvendo or self._cliente is None:
            return
        self._resolvendo = True
        try:
            em_duvida = {}
            for p in list(self._participacoes.values()):
                if p["estado"] == PREPARADO:
                    em_duvida.setdefault(p["txId"], p["coordenador"])
            for tx_id, coordenador in em_duvida.items():
                decisao = await self._perguntar(coordenador, tx_id)
                if decisao in ("COMMIT", "ABORT"):
                    self.estado.registro.registrar("2PC_RESOLVIDA_POR_CONSULTA", self.estado.relogio.evento_local(),
                                                   {"txId": tx_id, "decisao": decisao, "coordenador": coordenador})
                    self.decidir({"txId": tx_id, "decisao": decisao, "coordenador": coordenador})
                elif decisao is None and tx_id not in self._avisou_bloqueio:
                    # Só é bloqueio quando a coordenadora NÃO responde. Se ela
                    # responde EM_ANDAMENTO, a votação ainda está correndo.
                    self._avisou_bloqueio.add(tx_id)
                    self.estado.registro.registrar(
                        "2PC_BLOQUEADA_AGUARDANDO_COORDENADOR", self.estado.relogio.evento_local(),
                        {"txId": tx_id, "coordenador": coordenador, "resposta": "sem resposta"})
        finally:
            self._resolvendo = False

    async def _perguntar(self, coordenador: int, tx_id: str) -> str | None:
        try:
            async with asyncio.timeout(self.timeout):
                r = await self._cliente.get(f"{config.url_agencia(coordenador)}/2pc/status/{tx_id}",
                                            headers={"x-token-interno": config.token_interno()},
                                            timeout=self.timeout)
            if r.status_code != 200:
                return None
            return r.json().get("decisao")
        except (httpx.HTTPError, asyncio.TimeoutError, ValueError):
            return None

    async def _laco(self) -> None:
        while True:
            try:
                await self.resolver_em_duvida()
            except Exception as erro:  # noqa: BLE001 - o laço não pode morrer
                print(f"[Agência {self.estado.id_agencia}] erro na resolução de dúvida: {type(erro).__name__}",
                      flush=True)
            await asyncio.sleep(self.intervalo)

    async def iniciar(self) -> None:
        self._cliente = self._criar_cliente()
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
