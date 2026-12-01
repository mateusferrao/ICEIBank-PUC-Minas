"""Papel de COORDENADOR no 2PC (Sprint 4, Parte C, seção 7).

Quem coordena cada transferência é a líder eleita pelo Bully. Pontos críticos:
- a coordenação é GRAVADA como PREPARANDO antes do primeiro "preparar";
- votos em paralelo, com 2 s de prazo: sem resposta conta como NAO;
- COMMIT só se todos votaram SIM; a decisão é gravada ANTES de ser comunicada
  (o "ponto sem volta");
- a decisão é entregue a todos; quem estiver fora recebe de novo a cada 3 s
  (reentrega) até confirmar;
- recuperar(), ao subir: o que estava PREPARANDO vira ABORT ("aborto presumido");
- status de uma transação desconhecida: ABORT; em votação: EM_ANDAMENTO.

Além do código de referência (DECISOES):
- o txId vem da Idempotency-Key do cliente (o mesmo pedido repetido é a mesma
  transação) e a coordenação guarda a "impressão" do pedido;
- depois de gravar a decisão, faz UMA tentativa curta de entrega e responde; o
  resto fica com a reentrega (regra T20);
- junto com a decisão, no mesmo salvar(), vai o evento do comprovante para a
  nuvem (outbox, Partes F e funcionalidade adicional).
"""
from __future__ import annotations

import asyncio
import traceback
import os
import time
import uuid
from datetime import datetime, timezone
from typing import Callable

import httpx

from .. import config
from ..models import centavos_para_reais, reais_para_centavos
from .falhas import falhar

PREPARANDO = "PREPARANDO"
DECIDIDA = "DECIDIDA"
CONCLUIDA = "CONCLUIDA"

TIMEOUT_VOTO_S = float(os.environ.get("COORDENADOR_TIMEOUT_S", "2"))
INTERVALO_REENTREGA_S = float(os.environ.get("COORDENADOR_REENTREGA_S", "3"))
MOTIVO_ABORTO_PRESUMIDO = ("A coordenadora caiu antes de decidir; ao voltar, abortou a transação (aborto "
                           "presumido). Nenhum valor foi movido.")
# Respostas 409 do participante que são definitivas: insistir não muda nada.
_RECUSAS_DEFINITIVAS = ("TRANSACAO_DESCONHECIDA", "VINCULADA_A_OUTRO_COORDENADOR", "DECISAO_CONFLITANTE")


def derivar_tx_id(usuario: str, espaco: str, chave: str | None) -> str:
    """txId da transação. Com Idempotency-Key, é sempre o mesmo para o mesmo
    usuário e a mesma chave (um reenvio é a MESMA transação); sem chave, é novo.
    `espaco` separa /transferencias ("tr") e /sincronizar ("sync")."""
    if chave is None:
        return str(uuid.uuid4())
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"iceibank:tx:{espaco}:{usuario}:{chave}"))


class Coordenador:
    def __init__(self, estado, *, criar_cliente: Callable[[], httpx.AsyncClient] | None = None,
                 timeout: float = TIMEOUT_VOTO_S, intervalo_reentrega: float = INTERVALO_REENTREGA_S) -> None:
        self.estado = estado
        self.timeout = timeout
        self.intervalo_reentrega = intervalo_reentrega
        self._criar_cliente = criar_cliente or (lambda: httpx.AsyncClient(trust_env=False))
        self._cliente: httpx.AsyncClient | None = None
        self._tarefa: asyncio.Task | None = None
        self._reentregando = False
        self._em_entrega: set[str] = set()  # entregas em curso no próprio coordenar()
        self.eventos_nuvem = None  # Parte F: publica o comprovante (com o outbox, até o SNS aceitar); ver main.py

    # ------------------------------------------------------------- ajudantes
    @property
    def _coordenacoes(self) -> dict[str, dict]:
        return self.estado.duravel.coordenacoes

    @property
    def id(self) -> int:
        return self.estado.id_agencia

    def _cabecalho(self) -> dict:
        return {"x-token-interno": config.token_interno()}

    @property
    def cliente(self) -> httpx.AsyncClient:
        """Cliente HTTP para as outras agências (criado no primeiro uso)."""
        if self._cliente is None:
            self._cliente = self._criar_cliente()
        return self._cliente

    def votacao_aberta(self) -> bool:
        """Há alguma transação em votação (PREPARANDO)? A renúncia da líder espera."""
        return any(c["estado"] == PREPARANDO for c in self._coordenacoes.values())

    def resumo(self, coord: dict) -> dict:
        nao = [p for p in coord["participantes"] if p.get("voto") != "SIM"]
        if any(p.get("codigo") != "JA_ABORTADA" for p in nao):
            # Na mesma agência, o NAO de uma operação faz a outra votar NAO como
            # "já abortada": para o cliente, só o motivo de verdade interessa.
            nao = [p for p in nao if p.get("codigo") != "JA_ABORTADA"]
        motivos = [p.get("motivo") for p in nao if p.get("motivo")]
        codigos = [p.get("codigo") for p in nao if p.get("codigo")]
        if coord.get("presumido"):
            motivos, codigos = [MOTIVO_ABORTO_PRESUMIDO], ["ABORTO_PRESUMIDO"]
        return {
            "txId": coord["txId"],
            "resultado": coord["decisao"],
            "motivos": motivos,
            "codigos": codigos,
            "pendentesDeConfirmacao": [p["agencia"] for p in coord["participantes"] if not p.get("confirmou")],
            "coordenador": self.id,
            # Vetor do evento da decisão: quem aplicar a decisão a partir desta
            # resposta (agência de entrada, regra T7) funde o vetor antes, e a
            # aplicação fica causalmente depois da decisão no log.
            "vetorDecisao": coord.get("vetorDecisao"),
        }

    # ------------------------------------------------------------- coordenar
    async def coordenar(self, *, tx_id: str, id_origem: int, id_destino: int, valor: float,
                        usuario: str | None, vetor_esperado: list[int] | None = None) -> tuple[int, dict]:
        """Conduz a transação inteira. Devolve (status HTTP, corpo)."""
        estado = self.estado
        centavos = reais_para_centavos(valor)
        impressao = [usuario, id_origem, id_destino, centavos]
        existente = self._coordenacoes.get(tx_id)
        if existente is not None:
            if existente.get("impressao") != impressao:
                return 422, {"detail": "Esta Idempotency-Key já foi usada para outra transferência.",
                             "codigo": "CHAVE_REUTILIZADA"}
            if existente["estado"] == PREPARANDO:
                return 409, {"detail": "Esta transferência ainda está em votação. Tente de novo em instantes.",
                             "codigo": "EM_ANDAMENTO",
                             "txId": tx_id}
            if self._aborto_presumido_sem_confirmar(existente) and tx_id not in self._em_entrega:
                # Aborto presumido ainda não entregue: a líder que assumiu enquanto esta
                # caía pode ter coordenado o mesmo txId (e dado COMMIT). Antes de
                # responder, entrega o ABORT: um participante ligado a outra
                # coordenadora o recusa e diz quem é a dona (auditoria final, bug 1).
                self._em_entrega.add(tx_id)
                try:
                    await self._entregar(existente)
                finally:
                    self._em_entrega.discard(tx_id)
            if existente.get("coordenadaPor") is not None:
                return 409, self._de_outra(existente)
            if self._aborto_presumido_sem_confirmar(existente):
                return 409, {"detail": "A coordenadora ainda está confirmando esta transferência com as agências "
                                       "participantes. Tente de novo em instantes com a mesma Idempotency-Key "
                                       "(não será transferido duas vezes).",
                             "codigo": "EM_ANDAMENTO", "txId": tx_id}
            return self._status_http(existente), self.resumo(existente)

        valor = centavos_para_reais(centavos)
        vetor = estado.relogio.evento_local()
        coord = {
            "txId": tx_id, "estado": PREPARANDO, "decisao": None, "impressao": impressao, "usuario": usuario,
            "idOrigem": id_origem, "idDestino": id_destino, "valor": valor, "criadaEm": time.time(), "vetor": vetor,
            "participantes": [
                {"agencia": config.agencia_responsavel(id_origem),
                 "operacao": {"tipo": "DEBITO", "idConta": id_origem, "valor": valor},
                 "voto": None, "motivo": None, "codigo": None, "confirmou": False},
                {"agencia": config.agencia_responsavel(id_destino),
                 "operacao": {"tipo": "CREDITO", "idConta": id_destino, "valor": valor},
                 "voto": None, "motivo": None, "codigo": None, "confirmou": False},
            ],
        }
        self._coordenacoes[tx_id] = coord
        estado.duravel.salvar()  # gravada ANTES do primeiro "preparar"
        estado.registro.registrar("2PC_INICIO", vetor, {"txId": tx_id, "idOrigem": id_origem,
                                                        "idDestino": id_destino, "valor": valor})

        # FASE 1: votação, em paralelo. Qualquer erro inesperado num voto vira NAO
        # (_pedir_voto), para a transação nunca ficar PREPARANDO para sempre.
        await asyncio.gather(*(self._pedir_voto(coord, p, vetor_esperado) for p in coord["participantes"]))
        falhar("coordenador-antes-de-decidir", self.id)

        vinculadas = [p for p in coord["participantes"] if p.get("codigo") == "VINCULADA_A_OUTRO_COORDENADOR"]
        if vinculadas:
            # Outra agência (uma líder anterior) é a dona desta transação (DECISOES,
            # regra T1). Esta agência NÃO decide por ela: só desfaz o que porventura
            # ficou ligado a ela mesma, sem comprovante e sem "2PC_DECISAO_*".
            self._delegar(coord, vinculadas)
            self._em_entrega.add(tx_id)
            try:
                await self._entregar(coord)
            finally:
                self._em_entrega.discard(tx_id)
            return 409, self._de_outra(coord)

        # DECISÃO: COMMIT só se todos votaram SIM. Gravar é o ponto sem volta.
        self._decidir(coord, "COMMIT" if all(p["voto"] == "SIM" for p in coord["participantes"]) else "ABORT")
        falhar("coordenador-apos-decidir", self.id)
        if self.eventos_nuvem is not None:
            # Parte F: 1ª tentativa de publicar o comprovante, fora do caminho
            # crítico (em segundo plano). No modo do roteiro (OUTBOX=0) é a única,
            # e a recuperação não publica; com o outbox, o publicador continua
            # tentando e também publica o aborto presumido da recuperação.
            entrada = self.estado.duravel.outbox.get(tx_id)
            self.eventos_nuvem.publicar_decisao(entrada["evento"] if entrada else self.evento_comprovante(coord))

        # FASE 2: uma tentativa curta de entrega; o resto fica com a reentrega.
        self._em_entrega.add(tx_id)
        try:
            await self._entregar(coord)
        finally:
            self._em_entrega.discard(tx_id)
        return self._status_http(coord), self.resumo(coord)

    def _delegar(self, coord: dict, vinculadas: list[dict]) -> None:
        estado = self.estado
        dona = next((p.get("coordenadorDaTransacao") for p in vinculadas
                     if p.get("coordenadorDaTransacao") is not None), None)
        for p in vinculadas:
            p["confirmou"] = True  # não é desta agência entregar nada a eles
        vetor = estado.relogio.evento_local()
        coord.update(decisao="ABORT", estado=DECIDIDA, coordenadaPor=dona, vetorDecisao=vetor,
                     decididaEm=time.time())
        estado.duravel.salvar()
        estado.registro.registrar("2PC_DELEGADA_A_OUTRA_COORDENADORA", vetor,
                                  {"txId": coord["txId"], "coordenadora": dona})

    @staticmethod
    def _de_outra(coord: dict) -> dict:
        return {"detail": (f"Esta transferência é coordenada pela agência {coord.get('coordenadaPor')}, que a "
                           "iniciou; só ela sabe o resultado. Ele fica disponível quando ela responder: tente de "
                           "novo mais tarde com a mesma Idempotency-Key (não será transferido duas vezes)."),
                "codigo": "EM_ANDAMENTO",
                "txId": coord["txId"], "coordenadorDaTransacao": coord.get("coordenadaPor")}

    @staticmethod
    def _aborto_presumido_sem_confirmar(coord: dict) -> bool:
        """O ABORT presumido só é o resultado da transferência depois que os
        participantes o aceitam: até lá, outra coordenadora pode ser a dona."""
        return bool(coord.get("presumido")) and coord.get("coordenadaPor") is None and not all(
            p.get("confirmou") for p in coord["participantes"])

    @staticmethod
    def _status_http(coord: dict) -> int:
        return 200 if coord["decisao"] == "COMMIT" else 422

    def _decidir(self, coord: dict, decisao: str, presumido: bool = False) -> None:
        estado = self.estado
        vetor = estado.relogio.evento_local()
        coord.update(decisao=decisao, estado=DECIDIDA, vetorDecisao=vetor, decididaEm=time.time())
        if presumido:
            coord["presumido"] = True
        if self.eventos_nuvem is not None and self.eventos_nuvem.outbox:
            # Outbox (funcionalidade adicional): o evento do comprovante vai no
            # MESMO salvar() da decisão. O publicador (eventos_nuvem.py) o reenvia
            # até o SNS aceitar, inclusive depois de uma queda; a entrada sai quando
            # ele aceita. No modo do roteiro (OUTBOX=0) ou sem a nuvem, nada é guardado.
            estado.duravel.outbox[coord["txId"]] = {"txId": coord["txId"], "estado": "PENDENTE", "tentativas": 0,
                                                   "evento": self.evento_comprovante(coord)}
        estado.duravel.salvar()
        tipo = "2PC_ABORTO_PRESUMIDO" if presumido else f"2PC_DECISAO_{decisao}"
        estado.registro.registrar(tipo, vetor, {"txId": coord["txId"], "idOrigem": coord["idOrigem"],
                                                "idDestino": coord["idDestino"], "valor": coord["valor"],
                                                "decisao": decisao})

    def evento_comprovante(self, coord: dict) -> dict:
        """O que vai para a nuvem (seção 10.3), com o valor em reais."""
        return {"txId": coord["txId"], "resultado": coord["decisao"], "idOrigem": coord["idOrigem"],
                "idDestino": coord["idDestino"], "valor": coord["valor"], "coordenador": self.id,
                # O instante gravado com a decisão, no formato do new Date().toISOString()
                # do roteiro (UTC com "Z").
                "decididaEm": datetime.fromtimestamp(coord["decididaEm"], timezone.utc)
                .isoformat(timespec="milliseconds").replace("+00:00", "Z")}

    def _receber_vetor(self, vetor) -> None:
        """Só junta ao relógio um vetor bem formado (3 inteiros >= 0)."""
        if (isinstance(vetor, list) and len(vetor) == config.NUMERO_AGENCIAS
                and all(isinstance(x, int) and not isinstance(x, bool) and x >= 0 for x in vetor)):
            self.estado.relogio.ao_receber(vetor)

    async def _pedir_voto(self, coord: dict, p: dict, vetor_esperado) -> None:
        estado = self.estado
        tx_id = coord["txId"]
        vetor = estado.relogio.ao_enviar()
        estado.registro.registrar("2PC_PREPARAR_ENVIADO", vetor, {"txId": tx_id, "para": p["agencia"],
                                                                   "operacao": p["operacao"]})
        corpo = {"txId": tx_id, "operacao": p["operacao"], "coordenador": self.id, "vetorEnvio": vetor}
        if p["operacao"]["tipo"] == "DEBITO":
            corpo["usuario"] = coord.get("usuario")
            if vetor_esperado is not None:
                corpo["vetorEsperado"] = vetor_esperado
        try:
            async with asyncio.timeout(self.timeout):
                r = await self.cliente.post(f"{config.url_agencia(p['agencia'])}/2pc/preparar", json=corpo,
                                            headers=self._cabecalho(), timeout=self.timeout)
            dados = r.json()
            if r.status_code != 200 or not isinstance(dados, dict) or dados.get("voto") not in ("SIM", "NAO"):
                p.update(voto="NAO", motivo=f"A agência {p['agencia']} recusou o pedido de voto "
                                            f"(HTTP {r.status_code}).", codigo="VOTO_INVALIDO")
                return
            self._receber_vetor(dados.get("vetorEnvio"))
            p.update(voto=dados["voto"], motivo=dados.get("motivo"), codigo=dados.get("codigo"))
            if dados.get("coordenadorDaTransacao") is not None:
                p["coordenadorDaTransacao"] = dados["coordenadorDaTransacao"]
        except (httpx.HTTPError, TimeoutError, ValueError):  # rede, prazo ou resposta que não é JSON
            # Sem resposta dentro do prazo conta como NAO.
            p.update(voto="NAO", motivo=f"A agência {p['agencia']} não respondeu a tempo.", codigo="NAO_RESPONDEU")
            estado.registro.registrar("2PC_VOTO_TIMEOUT", estado.relogio.evento_local(),
                                      {"txId": tx_id, "agencia": p["agencia"]})
        except Exception:  # noqa: BLE001 - erro do próprio código: também NAO (seguro), mas visível
            traceback.print_exc()
            p.update(voto="NAO", motivo=f"Erro interno ao pedir o voto da agência {p['agencia']}.",
                     codigo="ERRO_INTERNO")

    # ------------------------------------------------------------- entregar
    async def _entregar(self, coord: dict) -> None:
        pendentes = [p for p in coord["participantes"] if not p.get("confirmou")]
        if pendentes:
            await asyncio.gather(*(self._entregar_a(coord, p) for p in pendentes))
        mudou = any(p.get("confirmou") for p in pendentes)
        if all(p.get("confirmou") for p in coord["participantes"]) and coord["estado"] == DECIDIDA:
            coord["estado"] = CONCLUIDA
            vetor = self.estado.relogio.evento_local()
            self.estado.duravel.salvar()
            self.estado.registro.registrar("2PC_CONCLUIDA", vetor, {"txId": coord["txId"], "decisao": coord["decisao"]})
        elif mudou:
            self.estado.duravel.salvar()  # guarda quem já confirmou

    async def _entregar_a(self, coord: dict, p: dict) -> None:
        estado = self.estado
        vetor = estado.relogio.ao_enviar()
        p["tentativas"] = p.get("tentativas", 0) + 1
        if p["tentativas"] == 1 or p["tentativas"] % 20 == 0:
            # A reentrega tenta a cada 3 s; o log registra a 1ª e depois a cada 20.
            estado.registro.registrar("2PC_DECISAO_ENVIADA", vetor, {"txId": coord["txId"], "para": p["agencia"],
                                                                      "decisao": coord["decisao"],
                                                                      "tentativa": p["tentativas"]})
        else:
            # As outras tentativas não vão para o log, mas o vetor delas chega ao
            # participante: ele é gravado no estado ANTES de sair, para o relógio
            # não voltar atrás num reinício (regra T3; auditoria final, bug 4).
            p["vetorEnvio"] = vetor
            estado.duravel.salvar()
        corpo = {"txId": coord["txId"], "decisao": coord["decisao"], "coordenador": self.id, "vetorEnvio": vetor}
        try:
            async with asyncio.timeout(self.timeout):
                r = await self.cliente.post(f"{config.url_agencia(p['agencia'])}/2pc/decidir", json=corpo,
                                            headers=self._cabecalho(), timeout=self.timeout)
            dados = r.json() if r.content else {}
        except (httpx.HTTPError, TimeoutError, ValueError):  # participante fora do ar: a reentrega tenta de novo
            return
        except Exception:  # noqa: BLE001 - erro do próprio código: mostra e deixa a reentrega tentar
            traceback.print_exc()
            return
        if isinstance(dados, dict):
            self._receber_vetor(dados.get("vetorEnvio"))
        if r.status_code == 200:
            p["confirmou"] = True
        elif r.status_code == 409 and isinstance(dados, dict) and dados.get("codigo") in _RECUSAS_DEFINITIVAS:
            # Recusa definitiva: insistir não muda nada. Fica registrada e encerra.
            p["confirmou"] = True
            p["recusa"] = dados.get("codigo")
            dona = dados.get("coordenadorDaTransacao")
            if (dados.get("codigo") == "VINCULADA_A_OUTRO_COORDENADOR" and coord.get("presumido")
                    and dona is not None and coord.get("coordenadaPor") is None):
                # O aborto presumido não vale: outra líder coordenou este txId enquanto
                # esta estava fora (bug 1 da auditoria). O resultado é o da dona; o
                # comprovante ABORT deste aborto não deve ser publicado.
                coord["coordenadaPor"] = dona
                estado.duravel.outbox.pop(coord["txId"], None)
                estado.registro.registrar("2PC_DELEGADA_A_OUTRA_COORDENADORA", estado.relogio.evento_local(),
                                          {"txId": coord["txId"], "coordenadora": dona,
                                           "motivo": "aborto presumido recusado pelo participante"})
            estado.registro.registrar("2PC_ENTREGA_RECUSADA", estado.relogio.evento_local(),
                                      {"txId": coord["txId"], "para": p["agencia"], "codigo": dados.get("codigo")})

    async def reentregar_pendentes(self) -> None:
        if self._reentregando:
            return
        self._reentregando = True
        try:
            for coord in list(self._coordenacoes.values()):
                if coord["estado"] == DECIDIDA and coord["txId"] not in self._em_entrega:
                    await self._entregar(coord)
        finally:
            self._reentregando = False

    # ------------------------------------------------------- recuperar / status
    def recuperar(self) -> int:
        """Ao subir, ANTES de aceitar requisições: o que estava em votação quando a
        agência caiu nunca teve decisão; por segurança, ABORT (aborto presumido)."""
        n = 0
        for coord in list(self._coordenacoes.values()):
            if coord["estado"] == PREPARANDO:
                self._decidir(coord, "ABORT", presumido=True)
                n += 1
        return n

    def status_de(self, tx_id: str) -> dict:
        """Resposta à pergunta de um participante em dúvida: "qual foi a decisão?"."""
        coord = self._coordenacoes.get(tx_id)
        if coord is None:
            return {"txId": tx_id, "decisao": "ABORT", "observacao": "transação desconhecida (aborto presumido)"}
        if coord["decisao"] is None:
            return {"txId": tx_id, "decisao": "EM_ANDAMENTO"}
        resposta = {"txId": tx_id, "decisao": coord["decisao"], "estado": coord["estado"],
                    "impressao": coord.get("impressao")}
        if coord.get("presumido"):
            resposta["presumido"] = True
            if self._aborto_presumido_sem_confirmar(coord):
                resposta["entregaPendente"] = True  # para o cliente, ainda não é definitivo
        if coord.get("vetorDecisao"):
            resposta["vetorEnvio"] = coord["vetorDecisao"]  # o participante em dúvida funde (ver acima)
        if coord.get("coordenadaPor") is not None:
            # Esta agência só abortou o que estava ligado a ela; o resultado da
            # transferência é o da coordenadora dona.
            resposta["coordenadaPor"] = coord["coordenadaPor"]
        return resposta

    # ------------------------------------------------------------- ciclo de vida
    async def _laco(self) -> None:
        while True:
            # Entrega logo ao subir (o aborto presumido da recuperação), e depois a cada intervalo.
            try:
                await self.reentregar_pendentes()
            except Exception as erro:  # noqa: BLE001 - o laço não pode morrer
                print(f"[Agência {self.id}] erro na reentrega: {type(erro).__name__}", flush=True)
                traceback.print_exc()
            await asyncio.sleep(self.intervalo_reentrega)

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
