"""Funcionalidade adicional do Sprint 4: o padrão outbox para os eventos de
comprovante. A decisão e o evento são gravados juntos; o publicador reenvia até
o SNS aceitar (inclusive depois de uma queda), só publica se o tópico tem
inscrição, e o aborto presumido da recuperação também ganha comprovante."""
from __future__ import annotations

import asyncio

from botocore.exceptions import EndpointConnectionError

from src.services import falhas
from src.services.eventos_nuvem import EventosNuvem
from tests.test_bully import _log_temporario, aguardar, rodar  # noqa: F401  (pasta de dados nova por teste)
from tests.test_coordenador import conta, criar, queda, subir_tres, transferir  # noqa: F401
from tests.test_eventos_nuvem import TOPICO, SnsFalso, opcoes

FORA = EndpointConnectionError(endpoint_url="http://localstack:4566")


def outbox(rede, i=2) -> dict:
    return rede.apps[i].state.duravel.outbox


def test_nuvem_fora_deixa_o_evento_pendente_e_o_publicador_entrega_quando_ela_volta():
    sns = SnsFalso(erro=FORA)

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 30)
        tx = r.json()["txId"]
        coord = rede.apps[2].state.coordenador.eventos_nuvem
        await coord.aguardar()
        assert r.status_code == 200 and outbox(rede)[tx]["estado"] == "PENDENTE"
        assert await coord.drenar() == 0 and tx in outbox(rede)  # ainda fora: continua pendente
        sns.erro = None  # a nuvem volta
        assert await coord.drenar() == 1
        assert tx not in outbox(rede) and [p["evento"]["txId"] for p in sns.publicados] == [tx]
        publicado = rede.eventos(2, "NUVEM_EVENTO_PUBLICADO")[-1]["detalhes"]
        assert publicado == {"txId": tx, "resultado": "COMMIT", "tentativa": 3, "pelo": "outbox"}
    rodar(cenario)


def test_o_laco_entrega_sozinho():
    sns = SnsFalso(erro=FORA)

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns, intervalo=0.2))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 30)
        await asyncio.sleep(0.5)
        assert r.json()["txId"] in outbox(rede)
        sns.erro = None
        await aguardar(lambda: not outbox(rede), timeout=3, descricao="o laço do outbox publicar")
        assert len(sns.publicados) == 1
    rodar(cenario)


def test_topico_sem_inscricao_nao_publica_e_espera():
    """LocalStack reiniciado sem o init.sh: o tópico pode existir sem a fila. Publicar
    ali perderia o evento; ele fica pendente até a inscrição voltar."""
    sns = SnsFalso(inscrito=False)

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 30)
        tx = r.json()["txId"]
        coord = rede.apps[2].state.coordenador.eventos_nuvem
        await coord.aguardar()
        assert sns.publicados == [] and tx in outbox(rede)
        assert rede.eventos(2, "NUVEM_PUBLICACAO_FALHOU")[-1]["detalhes"]["erro"] == "TOPICO_SEM_INSCRICAO"
        sns.inscrito = True  # o init.sh rodou de novo
        assert await coord.drenar() == 1 and tx not in outbox(rede)
    rodar(cenario)


def test_coordenadora_cai_com_o_evento_pendente_e_publica_ao_voltar(queda):
    """A entrada está no disco: depois do reinício, o publicador a encontra."""
    sns = SnsFalso(erro=FORA)

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 30)
        tx = r.json()["txId"]
        await rede.apps[2].state.coordenador.eventos_nuvem.aguardar()
        await rede.derrubar(2)
        sns.erro = None
        await rede.subir(2, opcoes_2pc=opcoes(sns))
        assert tx in outbox(rede)  # veio do disco
        assert await rede.apps[2].state.coordenador.eventos_nuvem.drenar() == 1
        assert [p["evento"]["txId"] for p in sns.publicados] == [tx]
    rodar(cenario)


def test_coordenadora_cai_depois_de_decidir_e_antes_de_publicar(queda):
    """O caso da Pergunta F3: a decisão foi gravada, a coordenadora caiu antes de
    publicar. Com o outbox, o comprovante sai depois do reinício."""
    sns = SnsFalso()

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        queda.setattr(falhas, "ponto_ativo", lambda i: "coordenador-apos-decidir" if i == 2 else "")
        try:
            await rede.apps[2].state.coordenador.coordenar(tx_id="t-f3", id_origem=0, id_destino=1, valor=10,
                                                           usuario="ana")
        except falhas.QuedaInjetada:
            pass
        assert sns.publicados == [] and "t-f3" in outbox(rede)
        await rede.derrubar(2)
        await rede.subir(2, opcoes_2pc=opcoes(sns))
        assert await rede.apps[2].state.coordenador.eventos_nuvem.drenar() == 1
        assert sns.publicados[0]["evento"]["resultado"] == "COMMIT"
    rodar(cenario)


def test_aborto_presumido_da_recuperacao_ganha_comprovante(queda):
    sns = SnsFalso()

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        queda.setattr(falhas, "ponto_ativo", lambda i: "coordenador-antes-de-decidir" if i == 2 else "")
        try:
            await rede.apps[2].state.coordenador.coordenar(tx_id="t-pres", id_origem=0, id_destino=1, valor=10,
                                                           usuario="ana")
        except falhas.QuedaInjetada:
            pass
        await rede.derrubar(2)
        await rede.subir(2, opcoes_2pc=opcoes(sns))
        assert outbox(rede)["t-pres"]["evento"]["resultado"] == "ABORT"
        assert await rede.apps[2].state.coordenador.eventos_nuvem.drenar() == 1
        assert sns.publicados[0]["evento"]["txId"] == "t-pres"
    rodar(cenario)


def test_decisao_e_laco_nao_publicam_o_mesmo_evento_ao_mesmo_tempo():
    sns = SnsFalso(atraso=0.5)

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        await transferir(rede, 0, 0, 1, 30)  # a 1ª tentativa está em andamento (0,5 s)
        coord = rede.apps[2].state.coordenador.eventos_nuvem
        assert await coord.drenar() == 0  # o laço pula o txId em andamento
        await coord.aguardar()
        assert len(sns.publicados) == 1 and outbox(rede) == {}
    rodar(cenario)


def test_nuvem_fora_por_muito_tempo_nao_enche_o_log():
    sns = SnsFalso(erro=FORA)

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        await transferir(rede, 0, 0, 1, 30)
        coord = rede.apps[2].state.coordenador.eventos_nuvem
        await coord.aguardar()
        for _ in range(24):
            await coord.drenar()
        tentativas = [e["detalhes"]["tentativa"] for e in rede.eventos(2, "NUVEM_PUBLICACAO_FALHOU")]
        assert tentativas == [1, 20]  # 25 tentativas, 2 linhas no log
        assert next(iter(outbox(rede).values()))["tentativas"] == 25
    rodar(cenario)


def test_modo_do_roteiro_outbox_0_nao_guarda_nem_reenvia():
    sns = SnsFalso(erro=FORA)

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=opcoes(sns, outbox=False))
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 30)
        coord = rede.apps[2].state.coordenador.eventos_nuvem
        await coord.aguardar()
        assert r.status_code == 200 and outbox(rede) == {}
        sns.erro = None
        assert await coord.drenar() == 0 and sns.publicados == []  # o evento se perdeu, como no roteiro
    rodar(cenario)


def test_variavel_outbox_escolhe_o_modo(monkeypatch):
    monkeypatch.delenv("OUTBOX", raising=False)
    assert EventosNuvem(None, TOPICO).outbox is True
    monkeypatch.setenv("OUTBOX", "0")
    assert EventosNuvem(None, TOPICO).outbox is False
