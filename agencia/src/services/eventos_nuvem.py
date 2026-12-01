"""Publicação do resultado de cada transferência no SNS (Sprint 4, Parte F, seção 10.3).

Equivalente em Python do `eventosNuvem.js` do roteiro. A coordenadora chama
`publicar_decisao` logo depois de gravar a decisão. É uma notificação "melhor
esforço", FORA do caminho crítico do 2PC:
- roda em segundo plano (a resposta ao cliente não espera por ela);
- tem timeout curto (2 s para conectar e 2 s para ler) e nenhuma nova tentativa;
- se a nuvem estiver fora do ar, a transferência não é afetada: só o comprovante
  deixa de ser gerado. O log registra NUVEM_EVENTO_PUBLICADO ou
  NUVEM_PUBLICACAO_FALHOU.

Só fica ativo se SNS_TOPIC_ARN estiver definido. O endpoint vem de
AWS_ENDPOINT_URL (no compose, http://localstack:4566), lido pelo próprio boto3.
"""
from __future__ import annotations

import asyncio
import json
import os
import threading
from typing import Callable


def topico_configurado() -> str:
    return os.environ.get("SNS_TOPIC_ARN", "").strip()


def _cliente_sns():
    import boto3  # import aqui: sem SNS_TOPIC_ARN, a agência nem carrega o boto3
    from botocore.config import Config

    # O compose (como o roteiro, que usa o SDK de JavaScript) define AWS_REGION; o
    # boto3 só lê AWS_DEFAULT_REGION sozinho, então a região é passada aqui.
    regiao = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
    return boto3.client("sns", region_name=regiao,
                        config=Config(connect_timeout=2, read_timeout=2,
                                      retries={"max_attempts": 0, "mode": "standard"}))


class EventosNuvem:
    def __init__(self, estado, topico: str, criar_cliente: Callable | None = None):
        self.estado = estado
        self.topico = topico
        self._criar_cliente = criar_cliente or _cliente_sns
        self._cliente = None
        self._trava = threading.Lock()
        self._tarefas: set[asyncio.Task] = set()

    def _enviar(self, mensagem: str) -> None:
        """Roda numa thread: cria o cliente na 1ª vez (o import do boto3 e a criação
        do cliente levam centenas de ms e não podem travar o event loop) e publica."""
        with self._trava:
            if self._cliente is None:
                self._cliente = self._criar_cliente()
            cliente = self._cliente
        cliente.publish(TopicArn=self.topico, Message=mensagem)

    def publicar_decisao(self, evento: dict) -> None:
        """Agenda a publicação e volta na hora (não bloqueia o 2PC)."""
        tarefa = asyncio.get_running_loop().create_task(self._publicar(evento))
        self._tarefas.add(tarefa)  # guarda a referência até terminar
        tarefa.add_done_callback(self._fim_da_tarefa)

    def _fim_da_tarefa(self, tarefa: asyncio.Task) -> None:
        self._tarefas.discard(tarefa)
        if not tarefa.cancelled() and tarefa.exception() is not None:
            # Uma falha ao REGISTRAR o resultado (por exemplo, disco) não pode sumir.
            print(f"[eventos_nuvem] erro ao registrar a publicação: {type(tarefa.exception()).__name__}", flush=True)

    async def _publicar(self, evento: dict) -> bool:
        estado = self.estado
        try:
            # O boto3 é síncrono: tudo roda numa thread para não travar o event loop.
            await asyncio.to_thread(self._enviar, json.dumps(evento, ensure_ascii=False))
        except Exception as erro:  # noqa: BLE001 - qualquer falha da nuvem só vira log
            entrada = estado.duravel.outbox.get(evento["txId"])
            if entrada is not None:
                entrada["tentativas"] = entrada.get("tentativas", 0) + 1
                estado.duravel.salvar()  # a entrada fica PENDENTE (ver o outbox, funcionalidade adicional)
            estado.registro.registrar("NUVEM_PUBLICACAO_FALHOU", estado.relogio.evento_local(),
                                      {"txId": evento["txId"], "erro": type(erro).__name__})
            return False
        # Publicado: a entrada do outbox não é mais necessária.
        if estado.duravel.outbox.pop(evento["txId"], None) is not None:
            estado.duravel.salvar()
        estado.registro.registrar("NUVEM_EVENTO_PUBLICADO", estado.relogio.evento_local(),
                                  {"txId": evento["txId"], "resultado": evento["resultado"]})
        return True

    async def aguardar(self) -> None:
        """Testes e desligamento: espera as publicações em andamento."""
        if self._tarefas:
            await asyncio.gather(*list(self._tarefas), return_exceptions=True)


def criar_eventos_nuvem(estado, criar_cliente: Callable | None = None) -> EventosNuvem | None:
    topico = topico_configurado()
    return EventosNuvem(estado, topico, criar_cliente) if topico else None
