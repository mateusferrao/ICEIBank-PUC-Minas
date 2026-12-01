"""Parte F (seção 10.3): a coordenadora publica cada decisão no SNS, em
segundo plano e com timeout curto. A nuvem fora do ar não afeta o 2PC."""
from __future__ import annotations

import asyncio
import json
import re
import time

from src.services import falhas
from src.services.eventos_nuvem import EventosNuvem, criar_eventos_nuvem
from tests.test_bully import _log_temporario, aguardar, rodar  # noqa: F401  (pasta de dados nova por teste)
from tests.test_coordenador import conta, criar, queda, subir_tres, transferir  # noqa: F401

TOPICO = "arn:aws:sns:us-east-1:000000000000:iceibank-transferencias-concluidas"


class SnsFalso:
    def __init__(self, erro: Exception | None = None, atraso: float = 0.0, inscrito: bool = True):
        self.publicados: list[dict] = []
        self.erro, self.atraso, self.inscrito = erro, atraso, inscrito
        self.consultas_de_inscricao = 0

    def list_subscriptions_by_topic(self, TopicArn):  # noqa: N803
        self.consultas_de_inscricao += 1
        if self.erro:
            raise self.erro
        return {"Subscriptions": [{"Endpoint": "arn:aws:sqs:us-east-1:000000000000:comprovantes"}]
                if self.inscrito else []}

    def publish(self, TopicArn, Message):  # noqa: N803 - mesma assinatura do boto3
        if self.atraso:
            time.sleep(self.atraso)  # roda numa thread (asyncio.to_thread)
        if self.erro:
            raise self.erro
        self.publicados.append({"TopicArn": TopicArn, "evento": json.loads(Message)})
        return {"MessageId": "m-1"}


def opcoes(sns, outbox: bool = True, intervalo: float = 60.0) -> dict:
    """Por padrão, o laço do outbox praticamente não roda (60 s): cada teste chama
    drenar() quando quer uma passada."""
    return {"eventos_nuvem": lambda estado: EventosNuvem(estado, TOPICO, criar_cliente=lambda: sns,
                                                         outbox=outbox, intervalo=intervalo)}


def test_sem_sns_topic_arn_nao_publica_nada(monkeypatch):
    monkeypatch.delenv("SNS_TOPIC_ARN", raising=False)
    assert criar_eventos_nuvem(object()) is None
    monkeypatch.setenv("SNS_TOPIC_ARN", "  ")
    assert criar_eventos_nuvem(object()) is None


def test_commit_e_abort_sao_publicados_com_o_evento_do_roteiro():
    sns = SnsFalso()

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        ok = await transferir(rede, 0, 0, 1, 30)
        nao = await transferir(rede, 0, 0, 1, 500)  # saldo insuficiente
        assert ok.status_code == 200 and nao.status_code == 422
        await rede.apps[2].state.coordenador.eventos_nuvem.aguardar()
        eventos = {p["evento"]["txId"]: p["evento"] for p in sns.publicados}
        assert all(p["TopicArn"] == TOPICO for p in sns.publicados)
        assert eventos[ok.json()["txId"]]["resultado"] == "COMMIT"
        assert eventos[nao.json()["txId"]]["resultado"] == "ABORT"
        ev = eventos[ok.json()["txId"]]
        assert (ev["idOrigem"], ev["idDestino"], ev["valor"], ev["coordenador"]) == (0, 1, 30.0, 2)
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", ev["decididaEm"])  # como toISOString()
        publicados = rede.eventos(2, "NUVEM_EVENTO_PUBLICADO")
        assert {e["detalhes"]["txId"] for e in publicados} == set(eventos)
    rodar(cenario)


def test_nuvem_fora_do_ar_nao_afeta_a_transferencia():
    from botocore.exceptions import EndpointConnectionError
    sns = SnsFalso(erro=EndpointConnectionError(endpoint_url="http://localstack:4566"))

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 30)
        assert r.status_code == 200 and r.json()["resultado"] == "COMMIT"
        await rede.apps[2].state.coordenador.eventos_nuvem.aguardar()
        falhou = rede.eventos(2, "NUVEM_PUBLICACAO_FALHOU")
        assert falhou and falhou[-1]["detalhes"] == {"txId": r.json()["txId"], "erro": "EndpointConnectionError",
                                                     "tentativa": 1, "pendenteNoOutbox": True}
        assert (await conta(rede, 0))["saldo"] == 70.0 and (await conta(rede, 1))["saldo"] == 30.0
    rodar(cenario)


def test_publicacao_lenta_nao_atrasa_a_resposta():
    sns = SnsFalso(atraso=1.5)

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        inicio = time.monotonic()
        r = await transferir(rede, 0, 0, 1, 30)
        duracao = time.monotonic() - inicio
        assert r.status_code == 200 and duracao < 1.0, duracao  # a resposta não esperou o SNS
        await rede.apps[2].state.coordenador.eventos_nuvem.aguardar()
        assert len(sns.publicados) == 1
    rodar(cenario)


def test_modo_do_roteiro_recuperacao_nao_publica_o_aborto_presumido(queda):
    """OUTBOX=0, como no roteiro (Pergunta F3): a decisão tomada pela recuperação
    não é publicada; esse comprovante nunca é gerado."""
    sns = SnsFalso()

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns, outbox=False))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        queda.setattr(falhas, "ponto_ativo", lambda i: "coordenador-antes-de-decidir" if i == 2 else "")
        try:
            await rede.apps[2].state.coordenador.coordenar(tx_id="t-pres", id_origem=0, id_destino=1, valor=10,
                                                           usuario="ana")
        except falhas.QuedaInjetada:
            pass
        await rede.derrubar(2)
        await rede.subir(2, opcoes_2pc=opcoes(sns, outbox=False))
        assert rede.eventos(2, "2PC_ABORTO_PRESUMIDO")
        await asyncio.sleep(0.3)
        assert sns.publicados == [] and rede.apps[2].state.duravel.outbox == {}
    rodar(cenario)


def test_boto3_de_verdade_com_endpoint_fora_do_ar_falha_rapido(monkeypatch):
    """O cliente real (boto3) com os timeouts do módulo: contra uma porta
    fechada, a publicação falha em poucos segundos e vira log, sem exceção."""
    monkeypatch.setenv("AWS_ENDPOINT_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")

    class Estado:
        class registro:  # noqa: N801
            eventos: list = []

            @classmethod
            def registrar(cls, tipo, vetor, detalhes):
                cls.eventos.append((tipo, detalhes))

        class relogio:  # noqa: N801
            @staticmethod
            def evento_local():
                return [0, 0, 1]

        class duravel:  # noqa: N801
            outbox: dict = {}

    eventos = EventosNuvem(Estado, TOPICO, outbox=False)  # uma tentativa, como no roteiro

    async def publicar():
        inicio = time.monotonic()
        ok = await eventos._publicar({"txId": "t-real", "resultado": "COMMIT"}, pelo_outbox=False)
        return ok, time.monotonic() - inicio

    ok, duracao = asyncio.run(publicar())
    assert ok is False and duracao < 5, duracao
    assert Estado.registro.eventos[-1][0] == "NUVEM_PUBLICACAO_FALHOU"
    assert Estado.registro.eventos[-1][1]["erro"] == "EndpointConnectionError"


def test_criar_o_cliente_do_boto3_nao_trava_o_event_loop():
    """Revisão técnica (Fase 5): o import do boto3 e a criação do cliente levam
    centenas de ms; isso roda na thread, não no event loop, então nem a 1ª
    transferência espera por eles."""
    sns = SnsFalso()

    def cliente_lento():
        time.sleep(1.0)
        return sns

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc={
            "eventos_nuvem": lambda estado: EventosNuvem(estado, TOPICO, criar_cliente=cliente_lento,
                                                         intervalo=60)})
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        inicio = time.monotonic()
        r = await transferir(rede, 0, 0, 1, 30)
        r2 = await transferir(rede, 0, 0, 1, 5)  # a 2ª também não espera o cliente ficar pronto
        assert r.status_code == r2.status_code == 200 and time.monotonic() - inicio < 0.9
        await rede.apps[2].state.coordenador.eventos_nuvem.aguardar()
        assert len(sns.publicados) == 2
    rodar(cenario)


def test_outbox_so_com_a_nuvem_ligada_e_a_entrada_sai_quando_o_sns_aceita():
    from botocore.exceptions import EndpointConnectionError
    sns_ok, sns_fora = SnsFalso(), SnsFalso(erro=EndpointConnectionError(endpoint_url="http://localstack:4566"))

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns_ok))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        coord = rede.apps[2].state.coordenador
        ok = await transferir(rede, 0, 0, 1, 10)
        await coord.eventos_nuvem.aguardar()
        assert ok.json()["txId"] not in rede.apps[2].state.duravel.outbox  # publicado: a entrada saiu
        coord.eventos_nuvem = EventosNuvem(rede.apps[2].state, TOPICO, criar_cliente=lambda: sns_fora, outbox=True)
        falhou = await transferir(rede, 0, 0, 1, 10)
        await coord.eventos_nuvem.aguardar()
        entrada = rede.apps[2].state.duravel.outbox[falhou.json()["txId"]]
        assert entrada["estado"] == "PENDENTE" and entrada["tentativas"] == 1  # fica para o outbox (Fase 6)
        coord.eventos_nuvem = None  # nuvem desligada: a decisão não guarda evento nenhum
        sem = await transferir(rede, 0, 0, 1, 10)
        assert sem.status_code == 200 and sem.json()["txId"] not in rede.apps[2].state.duravel.outbox
    rodar(cenario)


def test_decidida_em_do_evento_e_o_instante_gravado_com_a_decisao():
    sns = SnsFalso()

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 10)
        await rede.apps[2].state.coordenador.eventos_nuvem.aguardar()
        from datetime import datetime, timezone
        gravado = rede.apps[2].state.duravel.coordenacoes[r.json()["txId"]]["decididaEm"]
        esperado = datetime.fromtimestamp(gravado, timezone.utc).isoformat(timespec="milliseconds")
        assert sns.publicados[0]["evento"]["decididaEm"] == esperado.replace("+00:00", "Z")
    rodar(cenario)
