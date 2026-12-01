"""Publicação do resultado de cada transferência no SNS (Sprint 4, Parte F, seção
10.3) e o padrão outbox (funcionalidade adicional do Sprint 4).

Equivalente em Python do `eventosNuvem.js` do roteiro. A coordenadora chama
`publicar_decisao` logo depois de gravar a decisão. A publicação fica FORA do
caminho crítico do 2PC:
- roda em segundo plano (a resposta ao cliente não espera por ela);
- cada tentativa tem timeout curto (2 s para conectar e 2 s para ler) e o boto3
  não tenta de novo sozinho;
- se a nuvem estiver fora do ar, a transferência não é afetada. O log registra
  NUVEM_EVENTO_PUBLICADO ou NUVEM_PUBLICACAO_FALHOU.

Dois modos, escolhidos pela variável OUTBOX:

- OUTBOX=0 (o modo do roteiro, "melhor esforço"): uma única tentativa, logo depois
  da decisão. Se falhar, o comprovante daquela transferência nunca é gerado, e a
  recuperação (aborto presumido) não publica nada.

- OUTBOX=1 (padrão; a funcionalidade adicional): o evento é gravado no MESMO
  salvar() da decisão (`estado.outbox`, ver coordenador._decidir). Um publicador
  em segundo plano reenvia cada entrada pendente, a cada OUTBOX_INTERVALO_S, até o
  SNS aceitar, e só então a apaga (gravando). Como a entrada está em disco, ela
  sobrevive a uma queda da agência, e o aborto presumido da recuperação também é
  publicado. Antes de publicar, confere se o tópico tem alguma inscrição: logo
  depois de o LocalStack reiniciar (ele não guarda estado), o tópico pode existir
  sem a fila inscrita, e um evento publicado ali iria para ninguém. Um evento
  pode sair duas vezes (a agência cai entre publicar e apagar a entrada); a Lambda
  é idempotente, então isso é inofensivo: entrega "pelo menos uma vez".

Só fica ativo se SNS_TOPIC_ARN estiver definido. O endpoint vem de
AWS_ENDPOINT_URL (no compose, http://localstack:4566), lido pelo próprio boto3.
"""
from __future__ import annotations

import asyncio
import traceback
import json
import os
import threading
import time
from typing import Callable

INSCRICAO_VALIDA_S = 10.0  # por quanto tempo vale a última conferência de "o tópico tem inscrição"


def topico_configurado() -> str:
    return os.environ.get("SNS_TOPIC_ARN", "").strip()


def outbox_ligado() -> bool:
    return os.environ.get("OUTBOX", "1").strip().lower() not in ("0", "false", "nao", "não", "no", "off")


def _intervalo_padrao() -> float:
    try:
        intervalo = float(os.environ.get("OUTBOX_INTERVALO_S", "3"))
    except ValueError:
        intervalo = 3.0
    return max(intervalo, 0.5)  # 0 faria o laço girar sem parar


# Erros que dizem "a nuvem não está disponível agora" (e não "este evento tem
# problema"): ao ver um deles, a passada do publicador para, em vez de esperar o
# timeout de cada entrada pendente, uma atrás da outra.
_INDISPONIVEL = {"EndpointConnectionError", "ConnectTimeoutError", "ReadTimeoutError", "ConnectionClosedError",
                 "TopicoSemInscricao"}


def _nuvem_indisponivel(erro: Exception) -> bool:
    if type(erro).__name__ in _INDISPONIVEL:
        return True
    codigo = getattr(erro, "response", {}).get("Error", {}).get("Code") if hasattr(erro, "response") else None
    return codigo in ("NotFound", "NotFoundException")  # o tópico não existe (LocalStack sem o init.sh)


def _cliente_sns():
    import boto3  # import aqui: sem SNS_TOPIC_ARN, a agência nem carrega o boto3
    from botocore.config import Config

    # O compose (como o roteiro, que usa o SDK de JavaScript) define AWS_REGION; o
    # boto3 só lê AWS_DEFAULT_REGION sozinho, então a região é passada aqui.
    regiao = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
    return boto3.client("sns", region_name=regiao,
                        config=Config(connect_timeout=2, read_timeout=2,
                                      retries={"max_attempts": 0, "mode": "standard"}))


class TopicoSemInscricao(Exception):
    """O tópico existe, mas nenhuma fila está inscrita: publicar agora seria perder o evento."""


class EventosNuvem:
    def __init__(self, estado, topico: str, criar_cliente: Callable | None = None,
                 outbox: bool | None = None, intervalo: float | None = None):
        self.estado = estado
        self.topico = topico
        self.outbox = outbox_ligado() if outbox is None else outbox
        self.intervalo = _intervalo_padrao() if intervalo is None else intervalo
        self._criar_cliente = criar_cliente or _cliente_sns
        self._cliente = None
        self._trava = threading.Lock()
        self._inscricao_ok_ate = 0.0
        self._tarefas: set[asyncio.Task] = set()
        self._em_andamento: set[str] = set()  # txIds sendo publicados agora (decisão ou laço)
        self._ultimo_erro: Exception | None = None
        self._laco: asyncio.Task | None = None

    # ------------------------------------------------------------------ envio
    def _enviar(self, mensagem: str) -> None:
        """Roda numa thread: cria o cliente na 1ª vez (o import do boto3 e a criação
        do cliente levam centenas de ms e não podem travar o event loop), confere
        a inscrição (só no modo outbox) e publica."""
        with self._trava:
            if self._cliente is None:
                self._cliente = self._criar_cliente()
            cliente = self._cliente
        if self.outbox and time.monotonic() >= self._inscricao_ok_ate:
            inscricoes = cliente.list_subscriptions_by_topic(TopicArn=self.topico).get("Subscriptions", [])
            if not inscricoes:
                raise TopicoSemInscricao(self.topico)
            self._inscricao_ok_ate = time.monotonic() + INSCRICAO_VALIDA_S
        cliente.publish(TopicArn=self.topico, Message=mensagem)

    def publicar_decisao(self, evento: dict) -> None:
        """1ª tentativa, logo depois da decisão. Agenda e volta na hora (não bloqueia o 2PC)."""
        self._agendar(self._publicar(evento, pelo_outbox=False))

    def _agendar(self, corrotina) -> None:
        tarefa = asyncio.get_running_loop().create_task(corrotina)
        self._tarefas.add(tarefa)  # guarda a referência até terminar
        tarefa.add_done_callback(self._fim_da_tarefa)

    def _fim_da_tarefa(self, tarefa: asyncio.Task) -> None:
        self._tarefas.discard(tarefa)
        if not tarefa.cancelled() and tarefa.exception() is not None:
            # Uma falha ao REGISTRAR o resultado (por exemplo, disco) não pode sumir.
            print(f"[eventos_nuvem] erro ao registrar a publicação: {type(tarefa.exception()).__name__}", flush=True)

    async def _publicar(self, evento: dict, pelo_outbox: bool) -> bool | None:
        """True: publicado. False: falhou. None: não tentou (outra tentativa já cuida
        dele, ou ele já foi publicado)."""
        tx_id = evento["txId"]
        estado = self.estado
        if tx_id in self._em_andamento:
            return None  # a outra tentativa (decisão ou laço) cuida dele
        if self.outbox and tx_id not in estado.duravel.outbox:
            # Já publicado: a passada do laço trabalha com uma cópia da lista, e a
            # 1ª tentativa pode ter publicado e apagado a entrada nesse meio tempo.
            return None
        self._em_andamento.add(tx_id)
        try:
            try:
                # O boto3 é síncrono: tudo roda numa thread para não travar o event loop.
                await asyncio.to_thread(self._enviar, json.dumps(evento, ensure_ascii=False))
            except Exception as erro:  # noqa: BLE001 - qualquer falha da nuvem só vira log
                self._inscricao_ok_ate = 0.0  # depois de uma falha, confere a inscrição de novo
                entrada = estado.duravel.outbox.get(tx_id)
                if entrada is not None:
                    # O contador fica na entrada (vai para o disco e sobrevive a reinícios).
                    falhas = entrada["tentativas"] = entrada.get("tentativas", 0) + 1
                else:
                    falhas = 1  # sem outbox (OUTBOX=0): uma tentativa só
                self._ultimo_erro = erro
                # Com a nuvem fora por muito tempo, o laço tenta a cada poucos
                # segundos: o log (e a gravação do contador) só na 1ª e a cada 20.
                if falhas == 1 or falhas % 20 == 0:
                    if entrada is not None:
                        estado.duravel.salvar()
                    codigo = "TOPICO_SEM_INSCRICAO" if isinstance(erro, TopicoSemInscricao) else type(erro).__name__
                    estado.registro.registrar("NUVEM_PUBLICACAO_FALHOU", estado.relogio.evento_local(), {
                        "txId": tx_id, "erro": codigo, "tentativa": falhas,
                        **({"pendenteNoOutbox": True} if entrada is not None else {})})
                return False
            # Publicado: a entrada do outbox não é mais necessária.
            entrada = estado.duravel.outbox.pop(tx_id, None)
            if entrada is not None:
                estado.duravel.salvar()
            tentativas = (entrada or {}).get("tentativas", 0) + 1
            estado.registro.registrar("NUVEM_EVENTO_PUBLICADO", estado.relogio.evento_local(), {
                "txId": tx_id, "resultado": evento["resultado"], "tentativa": tentativas,
                **({"pelo": "outbox"} if pelo_outbox else {})})
            return True
        finally:
            self._em_andamento.discard(tx_id)

    # ------------------------------------------------------- publicador do outbox
    async def drenar(self) -> int:
        """Uma passada pelo outbox: tenta publicar cada entrada pendente. Devolve
        quantas foram publicadas."""
        publicadas = 0
        for tx_id, entrada in list(self.estado.duravel.outbox.items()):
            if entrada.get("estado") != "PENDENTE":
                continue
            resultado = await self._publicar(entrada["evento"], pelo_outbox=True)
            if resultado:
                publicadas += 1
            elif resultado is False and _nuvem_indisponivel(self._ultimo_erro):
                break  # a nuvem está fora: as outras esperam a próxima passada
        return publicadas

    async def _laco_outbox(self) -> None:
        while True:
            await asyncio.sleep(self.intervalo)
            try:
                await self.drenar()
            except Exception as erro:  # noqa: BLE001 - o laço não pode morrer
                print(f"[eventos_nuvem] erro no publicador do outbox: {type(erro).__name__}", flush=True)
                traceback.print_exc()

    async def iniciar(self) -> None:
        if self.outbox:
            self._laco = asyncio.create_task(self._laco_outbox())

    async def parar(self) -> None:
        if self._laco is not None:
            self._laco.cancel()
            try:
                await self._laco
            except asyncio.CancelledError:
                pass
            self._laco = None
        await self.aguardar()

    async def aguardar(self) -> None:
        """Testes e desligamento: espera as publicações em andamento."""
        if self._tarefas:
            await asyncio.gather(*list(self._tarefas), return_exceptions=True)


def criar_eventos_nuvem(estado, criar_cliente: Callable | None = None) -> EventosNuvem | None:
    topico = topico_configurado()
    return EventosNuvem(estado, topico, criar_cliente) if topico else None
