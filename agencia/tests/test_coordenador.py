"""Sprint 4, Parte C: o coordenador, a nova transferência e a recuperação, com as
3 agências em memória e a líder eleita pelo Bully (a 2)."""
import asyncio

import pytest

from src import config
from src.services import falhas
from src.services.auth_service import emitir_token_usuario
from src.services.coordenador import PREPARANDO
from tests.test_bully import RedeBully, _log_temporario, aguardar, estavel, rodar  # noqa: F401

H = {"x-token-interno": config.token_interno()}


def auth(usuario="ana", papel="cliente"):
    return {"Authorization": f"Bearer {emitir_token_usuario(usuario, papel=papel)}"}


async def subir_tres(rede, **kw):
    for i in (0, 1, 2):
        await rede.subir(i, **kw)
    await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), timeout=5, descricao="líder 2")


async def criar(rede, id_conta, saldo, usuario="ana"):
    async with rede.cliente(id_conta % 3) as c:
        r = await c.post("/contas", json={"id": id_conta, "saldoInicial": saldo}, headers=auth(usuario))
        assert r.status_code == 201, r.text


async def conta(rede, id_conta, usuario="ana"):
    async with rede.cliente(id_conta % 3) as c:
        return (await c.get(f"/contas/{id_conta}", headers=auth(usuario))).json()


async def transferir(rede, entrada, origem, destino, valor, usuario="ana", chave=None):
    h = {**auth(usuario), **({"Idempotency-Key": chave} if chave else {})}
    async with rede.cliente(entrada) as c:
        return await c.post("/transferencias", json={"idOrigem": origem, "idDestino": destino, "valor": valor},
                            headers=h, timeout=20)


def coordenacoes(rede, i):
    return rede.apps[i].state.duravel.coordenacoes


def test_transferencia_entre_agencias_coordenada_pela_lider():
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 30)  # entrada na 0, que não é a líder
        assert r.status_code == 200, r.text
        corpo = r.json()
        assert corpo["resultado"] == "COMMIT" and corpo["coordenador"] == 2
        assert corpo["contaOrigem"]["saldo"] == 70.0 and corpo["contaOrigem"]["reservado"] == 0.0
        assert (await conta(rede, 1))["saldo"] == 30.0
        coord = coordenacoes(rede, 2)[corpo["txId"]]
        assert coord["estado"] == "CONCLUIDA" and coord["decisao"] == "COMMIT"
        tipos2 = [e["tipo"] for e in rede.eventos(2)]
        for t in ("2PC_INICIO", "2PC_PREPARAR_ENVIADO", "2PC_DECISAO_COMMIT", "2PC_DECISAO_ENVIADA", "2PC_CONCLUIDA"):
            assert t in tipos2, t
        assert rede.eventos(0, "2PC_VOTO_SIM") and rede.eventos(1, "2PC_COMMIT_APLICADO")
    rodar(cenario)


def test_entrada_por_agencia_que_nao_e_a_da_origem_e_posse():
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 1, 0, 1, 10)  # entrada na 1; a origem (0) é da agência 0
        assert r.status_code == 200 and "contaOrigem" not in r.json()
        assert (await conta(rede, 0))["saldo"] == 90.0
        r = await transferir(rede, 1, 0, 1, 10, usuario="bruno")  # a conta 0 é da ana
        assert r.status_code == 422 and r.json()["codigos"] == ["ACESSO_NEGADO"]
        assert (await conta(rede, 0))["saldo"] == 90.0
    rodar(cenario)


def test_destino_inexistente_aborta_sem_debitar():
    """Tarefa 7.3.5: no Sprint 2 este era o caso em que o dinheiro sumia."""
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        r = await transferir(rede, 0, 0, 100, 30)  # conta 100 seria da agência 1 e não existe
        assert r.status_code == 422 and r.json()["codigos"] == ["CONTA_INEXISTENTE"]
        c = await conta(rede, 0)
        assert (c["saldo"], c["reservado"]) == (100.0, 0.0)
    rodar(cenario)


def test_saldo_insuficiente_aborta_sem_efeito():
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 10)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 50)
        assert r.status_code == 422 and r.json()["motivos"] == ["Saldo insuficiente."]
        assert (await conta(rede, 0))["saldo"] == 10.0 and (await conta(rede, 1))["saldo"] == 0.0
    rodar(cenario)


def test_mesma_chave_por_outra_agencia_de_entrada_e_a_mesma_transacao():
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r1 = await transferir(rede, 0, 0, 1, 25, chave="k-unica")
        r2 = await transferir(rede, 1, 0, 1, 25, chave="k-unica")  # reenvio por outra agência
        assert r1.json()["txId"] == r2.json()["txId"] and r2.status_code == 200
        assert (await conta(rede, 0))["saldo"] == 75.0  # um débito só
        r3 = await transferir(rede, 0, 0, 1, 26, chave="k-unica")
        assert r3.status_code == 422 and r3.json()["codigo"] == "CHAVE_REUTILIZADA"
    rodar(cenario)


def test_coordenar_numa_agencia_que_nao_e_lider_da_409():
    async def cenario(rede):
        await subir_tres(rede)
        async with rede.cliente(1) as c:
            r = await c.post("/2pc/coordenar", headers=H, json={"txId": "x", "idOrigem": 0, "idDestino": 1,
                                                                "valor": 1, "usuario": "ana"})
        assert r.status_code == 409 and r.json()["codigo"] == "NAO_SOU_LIDER"
        async with rede.cliente(2) as c:
            assert (await c.post("/2pc/coordenar", json={"txId": "x", "idOrigem": 0, "idDestino": 1,
                                                         "valor": 1})).status_code == 401
    rodar(cenario)


def test_lider_inacessivel_da_503_e_nada_e_aplicado():
    async def cenario(rede):
        for i in (0, 1, 2):
            await rede.subir(i, intervalo_heartbeat=30)  # a 0 demora a perceber a queda
        await aguardar(lambda: rede.lideres() == {0: 2, 1: 2, 2: 2}, timeout=5)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        rede.rot.fora.add(next(h for h, a in rede.rot.apps.items() if a is rede.apps[2]))
        r = await transferir(rede, 0, 0, 1, 10)
        assert r.status_code == 503 and r.json()["codigo"] == "COORDENADOR_INACESSIVEL"
        assert (await conta(rede, 0))["saldo"] == 100.0
    rodar(cenario)


def test_participante_fora_na_votacao_aborta_por_timeout():
    """Cenário 8.1: a agência do crédito está fora; o voto dela não chega (NAO),
    a decisão é ABORT e a reserva do débito é liberada."""
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        await rede.derrubar(1)
        r = await transferir(rede, 0, 0, 1, 40)
        assert r.status_code == 422 and r.json()["codigos"] == ["NAO_RESPONDEU"]
        c = await conta(rede, 0)
        assert (c["saldo"], c["reservado"]) == (100.0, 0.0)
        assert rede.eventos(2, "2PC_VOTO_TIMEOUT")
        tx = r.json()["txId"]
        assert coordenacoes(rede, 2)[tx]["estado"] == "DECIDIDA"  # falta a 1 confirmar
        await rede.subir(1)
        await aguardar(lambda: coordenacoes(rede, 2)[tx]["estado"] == "CONCLUIDA", timeout=5,
                       descricao="reentrega do ABORT")
    rodar(cenario)


@pytest.fixture
def queda(monkeypatch):
    def derrubar():
        raise falhas.QuedaInjetada()
    monkeypatch.setattr(falhas, "derrubar", derrubar)
    return monkeypatch


def test_coordenador_cai_antes_de_decidir_aborto_presumido(queda):
    """Cenário 8.3: votos SIM, reservas feitas, a líder cai antes de decidir. Ao
    voltar, recuperar() decide ABORT; os participantes perguntam e liberam."""
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        queda.setattr(falhas, "ponto_ativo", lambda i: "coordenador-antes-de-decidir" if i == 2 else "")
        with pytest.raises(falhas.QuedaInjetada):
            await rede.apps[2].state.coordenador.coordenar(tx_id="t83", id_origem=0, id_destino=1, valor=40,
                                                           usuario="ana")
        assert (await conta(rede, 0))["reservado"] == 40.0  # em dúvida
        await rede.derrubar(2)
        await rede.subir(2)  # reinício: recuperar() roda no lifespan
        assert rede.eventos(2, "2PC_ABORTO_PRESUMIDO")
        await aguardar(lambda: rede.apps[0].state.contas.obter(0)["reservado_centavos"] == 0, timeout=6,
                       descricao="participante pergunta e libera")
        # Chega pelo caminho que vier primeiro: a reentrega do ABORT presumido ou a
        # consulta do participante em dúvida (os dois estão na seção 8.3).
        assert rede.eventos(0, "2PC_ABORT_APLICADO")
        assert (await conta(rede, 0))["saldo"] == 100.0 and (await conta(rede, 1))["saldo"] == 0.0
        # Quem perguntar depois (cliente repetindo a chave, agência de entrada)
        # recebe o motivo do aborto presumido, e não uma lista vazia.
        coord = rede.apps[2].state.coordenador
        assert coord.status_de("t83")["presumido"] is True
        resumo = coord.resumo(coord._coordenacoes["t83"])
        assert resumo["codigos"] == ["ABORTO_PRESUMIDO"] and "aborto presumido" in resumo["motivos"][0]
        # A marca sobrevive a mais um reinício (vem do disco, não da memória).
        await rede.derrubar(2)
        await rede.subir(2)
        assert rede.apps[2].state.coordenador.status_de("t83")["presumido"] is True
        # A agência de entrada transforma isso em 422 com o motivo do aborto presumido.
        from src.controllers.transferencias_controller import _perguntar_status
        status, corpo = await _perguntar_status(rede.apps[0].state, 2, "t83",
                                                rede.apps[2].state.coordenador._coordenacoes["t83"]["impressao"])
        assert status == 422 and corpo["codigos"] == ["ABORTO_PRESUMIDO"]
        # Uma transação que a coordenadora nem conhece NÃO vira ABORT definitivo
        # para o cliente (ela pode ter caído antes de gravar): fica incerta.
        assert await _perguntar_status(rede.apps[0].state, 2, "nunca-vista", ["ana", 0, 1, 1000]) is None
    rodar(cenario)


def test_coordenador_cai_depois_de_decidir_commit_e_entrega_ao_voltar(queda):
    """Cenário 8.4: a decisão COMMIT já estava gravada; ao voltar, a reentrega
    completa a transferência (o cliente tinha visto um erro)."""
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        queda.setattr(falhas, "ponto_ativo", lambda i: "coordenador-apos-decidir" if i == 2 else "")
        with pytest.raises(falhas.QuedaInjetada):
            await rede.apps[2].state.coordenador.coordenar(tx_id="t84", id_origem=0, id_destino=1, valor=40,
                                                           usuario="ana")
        await rede.derrubar(2)
        await rede.subir(2)
        await aguardar(lambda: coordenacoes(rede, 2)["t84"]["estado"] == "CONCLUIDA", timeout=6,
                       descricao="reentrega do COMMIT")
        assert (await conta(rede, 0))["saldo"] == 60.0 and (await conta(rede, 1))["saldo"] == 40.0
        assert not rede.eventos(2, "2PC_ABORTO_PRESUMIDO")
    rodar(cenario)


def test_decisao_aplicada_pela_agencia_de_entrada_fica_causalmente_depois_da_decisao(queda):
    """Revisão da Fase 4 (log do cenário 8.4): a agência de entrada aplica a
    decisão que soube pelo /2pc/status (regra T7). O vetor do evento aplicado
    tem que ser >= o vetor da decisão na coordenadora; antes, o status não
    levava vetor e as duas apareciam como concorrentes no log."""
    from src.controllers.transferencias_controller import _perguntar_status, montar_resposta
    devagar = {"coordenador": {"intervalo_reentrega": 60}, "participante": {"idade_minima": 60}}

    async def cenario(rede):
        await subir_tres(rede, opcoes_2pc=devagar)  # sem reentrega nem consulta: só a agência de entrada aplica
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        queda.setattr(falhas, "ponto_ativo", lambda i: "coordenador-apos-decidir" if i == 2 else "")
        with pytest.raises(falhas.QuedaInjetada):
            await rede.apps[2].state.coordenador.coordenar(tx_id="t-vetor", id_origem=0, id_destino=1, valor=10,
                                                           usuario="ana")
        await rede.derrubar(2)
        await rede.subir(2, opcoes_2pc=devagar)
        impressao = rede.apps[2].state.coordenador._coordenacoes["t-vetor"]["impressao"]
        status, corpo = await _perguntar_status(rede.apps[0].state, 2, "t-vetor", impressao)
        assert status == 200
        montar_resposta(rede.apps[0].state, status, corpo, 0)
        decisao = rede.eventos(2, "2PC_DECISAO_COMMIT")[-1]["timestampVetorial"]
        aplicado = rede.eventos(0, "2PC_COMMIT_APLICADO")[-1]["timestampVetorial"]
        assert all(a >= d for a, d in zip(aplicado, decisao)), (aplicado, decisao)
    rodar(cenario)


def test_status_desconhecida_aborta_e_em_votacao_esta_em_andamento():
    async def cenario(rede):
        await subir_tres(rede)
        coord = rede.apps[2].state.coordenador
        assert coord.status_de("nunca")["decisao"] == "ABORT"
        coordenacoes(rede, 2)["vot"] = {"txId": "vot", "estado": PREPARANDO, "decisao": None, "participantes": []}
        assert coord.status_de("vot")["decisao"] == "EM_ANDAMENTO"
        async with rede.cliente(2) as c:
            assert (await c.get("/2pc/status/nunca")).status_code == 401
            assert (await c.get("/2pc/status/nunca", headers=H)).json()["decisao"] == "ABORT"
        # S4-D13: com transação em votação, a renúncia é recusada
        async with rede.cliente(2) as c:
            r = await c.post("/bully/renunciar", headers=auth("operador", "operador"))
        assert r.status_code == 409 and "votação" in r.json()["detail"]
        del coordenacoes(rede, 2)["vot"]
    rodar(cenario)


def test_sincronizacao_offline_de_transferencia_pelo_2pc():
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        v = (await conta(rede, 0))["vetorAtual"]
        corpo = {"tipo": "TRANSFERENCIA", "valor": 20, "vetorConhecido": v, "idDestino": 1}
        async with rede.cliente(0) as c:
            r = await c.post("/contas/0/sincronizar", json=corpo, headers={**auth(), "Idempotency-Key": "s1"})
            assert r.status_code == 200 and r.json()["saldo"] == 80.0
            again = await c.post("/contas/0/sincronizar", json=corpo, headers={**auth(), "Idempotency-Key": "s1"})
            assert again.json()["saldo"] == 80.0
            # vetor antigo: conflito (409), sem transferir
            velho = await c.post("/contas/0/sincronizar", json={**corpo, "valor": 1},
                                 headers={**auth(), "Idempotency-Key": "s2"})
            assert velho.status_code == 409 and velho.json()["codigo"] == "CONFLITO_VETOR"
        assert (await conta(rede, 1))["saldo"] == 20.0
    rodar(cenario)


def test_sem_lider_da_503_sem_lider_e_nada_e_aplicado():
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        b0 = rede.bully(0)
        b0.eleicao_em_andamento = True  # como no meio de uma eleição
        try:
            r = await transferir(rede, 0, 0, 1, 10)
        finally:
            b0.eleicao_em_andamento = False
        assert r.status_code == 503 and r.json()["codigo"] == "SEM_LIDER"
        assert (await conta(rede, 0))["saldo"] == 100.0 and not coordenacoes(rede, 2)
    rodar(cenario)


def test_resposta_que_nao_chega_vira_resultado_incerto_e_o_reenvio_da_o_resultado(monkeypatch):
    """O pedido saiu para a líder e a resposta não chegou no prazo: 503
    RESULTADO_INCERTO (pode ter acontecido). Repetir com a mesma chave devolve o
    resultado real, sem transferir duas vezes."""
    from src.controllers import transferencias_controller as tc
    monkeypatch.setattr(tc, "TIMEOUT_ENCAMINHAR_S", 0.3)
    monkeypatch.setattr(tc, "ESPERA_RESULTADO_INCERTO_S", 0.3)

    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        lider = next(h for h, a in rede.rot.apps.items() if a is rede.apps[2])
        rede.rot.atraso_resposta[lider] = 2.5  # a resposta da líder (e o status) demora mais que os prazos
        r = await transferir(rede, 0, 0, 1, 10, chave="incerta")
        assert r.status_code == 503 and r.json()["codigo"] == "RESULTADO_INCERTO" and r.json()["txId"]
        assert "mesma Idempotency-Key" in r.json()["detail"] and "agência 2" in r.json()["detail"]
        del rede.rot.atraso_resposta[lider]
        # a lentidão também atrasou os heartbeats: espera o Bully se acertar de novo
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), timeout=10, descricao="líder 2 de novo")
        de_novo = await transferir(rede, 0, 0, 1, 10, chave="incerta")
        assert de_novo.status_code == 200 and de_novo.json()["txId"] == r.json()["txId"], de_novo.text
        assert (await conta(rede, 0))["saldo"] == 90.0  # uma vez só
    rodar(cenario)


def test_resultado_incerto_sem_chave_nao_manda_repetir(monkeypatch):
    """Revisão de produto (Fase 4): sem Idempotency-Key o txId é sorteado, então
    repetir criaria outra transferência. O 503 manda NÃO repetir e conferir o extrato."""
    from src.controllers import transferencias_controller as tc
    monkeypatch.setattr(tc, "TIMEOUT_ENCAMINHAR_S", 0.3)
    monkeypatch.setattr(tc, "ESPERA_RESULTADO_INCERTO_S", 0.3)

    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        lider = next(h for h, a in rede.rot.apps.items() if a is rede.apps[2])
        rede.rot.atraso_resposta[lider] = 2.5
        r = await transferir(rede, 0, 0, 1, 10)
        assert r.status_code == 503 and r.json()["codigo"] == "RESULTADO_INCERTO"
        assert "NÃO repita" in r.json()["detail"] and r.json()["txId"] in r.json()["detail"]
        del rede.rot.atraso_resposta[lider]
        await aguardar(lambda: estavel(rede, {0: 2, 1: 2, 2: 2}), timeout=10, descricao="líder 2 de novo")
    rodar(cenario)


def test_nova_lider_nao_grava_abort_falso_para_transacao_de_outra():
    """Revisão técnica (Fase 3), bug 2: a transação está ligada à coordenadora 2
    (líder anterior). A agência 1, como nova líder, recebe o mesmo txId: não grava
    decisão nem comprovante; delega e responde 409 com a dona."""
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        async with rede.cliente(0) as c:  # o voto que a líder antiga (2) já tinha recebido
            await c.post("/2pc/preparar", headers=H, json={"txId": "tx-antiga", "coordenador": 2, "usuario": "ana",
                                                          "operacao": {"tipo": "DEBITO", "idConta": 0, "valor": 10}})
        status, corpo = await rede.apps[1].state.coordenador.coordenar(
            tx_id="tx-antiga", id_origem=0, id_destino=1, valor=10, usuario="ana")
        assert status == 409 and corpo["coordenadorDaTransacao"] == 2
        assert "tx-antiga" not in rede.apps[1].state.duravel.outbox  # nenhum comprovante ABORT
        assert not rede.eventos(1, "2PC_DECISAO_ABORT") and rede.eventos(1, "2PC_DELEGADA_A_OUTRA_COORDENADORA")
        st = rede.apps[1].state.coordenador.status_de("tx-antiga")
        assert st["coordenadaPor"] == 2
        assert (await conta(rede, 0))["reservado"] == 10.0  # a reserva é da 2: nada foi desfeito por engano
    rodar(cenario)


def test_chave_reutilizada_com_outro_valor_depois_de_troca_de_lider_da_422():
    """Revisão técnica (Fase 3), bug 3: a impressão do pedido é conferida também
    quando o resultado vem da coordenadora antiga."""
    async def cenario(rede):
        await subir_tres(rede)
        await criar(rede, 0, 100)
        await criar(rede, 1, 0)
        r = await transferir(rede, 0, 0, 1, 10, chave="K2")
        assert r.status_code == 200
        from src.controllers.transferencias_controller import _perguntar_status
        estado0 = rede.apps[0].state
        tx = r.json()["txId"]
        res = await _perguntar_status(estado0, 2, tx, ["ana", 0, 1, 5500])
        assert res[0] == 422 and res[1]["codigo"] == "CHAVE_REUTILIZADA"
        res = await _perguntar_status(estado0, 2, tx, ["ana", 0, 1, 1000])
        assert res[0] == 200
    rodar(cenario)
