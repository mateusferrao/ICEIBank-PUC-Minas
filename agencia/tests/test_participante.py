"""Sprint 4, Parte B: o participante do 2PC (voto, decisão, idempotência, falhas
injetadas e resolução de dúvida)."""
import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from src import config
from src.main import criar_app
from src.services import falhas
from tests.conftest import autenticar

H = {"x-token-interno": config.token_interno()}


@pytest.fixture
def pasta(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.delenv("FALHA_2PC", raising=False)
    return tmp_path


def _app(id_agencia=0, opcoes_2pc=None):
    c = TestClient(criar_app(id_agencia=id_agencia, bully=False,
                             opcoes_2pc=opcoes_2pc))
    return autenticar(c, "ana", "senha-ana")


def _com_conta(saldo=1000, id_conta=0):
    c = _app(id_conta % 3)
    assert c.post("/contas", json={"id": id_conta, "saldoInicial": saldo}).status_code == 201
    return c


def preparar(c, tx="teste-1", tipo="DEBITO", conta=0, valor=100, coord=2, **extra):
    return c.post("/2pc/preparar", headers=H, json={"txId": tx, "operacao": {"tipo": tipo, "idConta": conta,
                                                                             "valor": valor},
                                                    "coordenador": coord, **extra})


def decidir(c, tx="teste-1", decisao="COMMIT", **extra):
    return c.post("/2pc/decidir", headers=H, json={"txId": tx, "decisao": decisao, **extra})


def conta(c, id_conta=0):
    return c.get(f"/contas/{id_conta}").json()


# ------------------------------------------------------------------ tarefa 6.5
def test_tarefa_6_5_commit_duas_vezes_e_abort(pasta):
    c = _com_conta(1000)
    r = preparar(c)
    assert r.status_code == 200 and r.json()["voto"] == "SIM"
    assert (conta(c)["saldo"], conta(c)["reservado"], conta(c)["disponivel"]) == (1000.0, 100.0, 900.0)

    assert decidir(c).json()["ok"] is True
    assert decidir(c).json()["ok"] is True  # idempotente: a segunda não debita de novo
    assert (conta(c)["saldo"], conta(c)["reservado"]) == (900.0, 0.0)

    preparar(c, tx="teste-2")
    assert conta(c)["reservado"] == 100.0
    assert decidir(c, tx="teste-2", decisao="ABORT").json()["ok"] is True
    assert (conta(c)["saldo"], conta(c)["reservado"], conta(c)["disponivel"]) == (900.0, 0.0, 900.0)


def test_promessa_gravada_antes_de_responder_sim(pasta):
    c = _com_conta(1000)
    preparar(c)
    gravado = json.loads((pasta / "estado-agencia-0.json").read_text())
    assert gravado["participacoes"]["teste-1:DEBITO"]["estado"] == "PREPARADO"
    assert gravado["contas"]["0"]["reservado_centavos"] == 10000


def test_preparar_repetido_nao_reserva_duas_vezes(pasta):
    c = _com_conta(1000)
    assert preparar(c).json()["voto"] == "SIM"
    assert preparar(c).json()["voto"] == "SIM"
    assert conta(c)["reservado"] == 100.0


@pytest.mark.parametrize("caso,esperado", [
    ({"valor": 5000}, "SALDO_INSUFICIENTE"),
    ({"conta": 3}, "CONTA_INEXISTENTE"),
    ({"conta": 1}, "CONTA_DE_OUTRA_AGENCIA"),
    ({"usuario": "bruno"}, "ACESSO_NEGADO"),
    ({"vetorEsperado": [9, 9, 9]}, "CONFLITO_VETOR"),
])
def test_voto_nao_grava_aborto_sem_reservar(pasta, caso, esperado):
    c = _com_conta(1000)
    r = preparar(c, **caso).json()
    assert r["voto"] == "NAO" and r["codigo"] == esperado and r["motivo"]
    assert conta(c)["reservado"] == 0.0
    # repetido: continua NAO (gravado como ABORTADO)
    assert preparar(c, **caso).json()["voto"] == "NAO"


def test_saldo_reservado_na_sincronizacao_vira_codigo_proprio(pasta):
    c = _com_conta(1000)
    vetor = conta(c)["vetorAtual"]
    preparar(c, tx="a", valor=600)
    r = preparar(c, tx="b", valor=600, vetorEsperado=vetor).json()
    assert r["voto"] == "NAO" and r["codigo"] == "SALDO_RESERVADO"


def test_credito_vota_sim_sem_reservar_e_commit_soma(pasta):
    c = _com_conta(50, id_conta=0)
    assert preparar(c, tipo="CREDITO", valor=25).json()["voto"] == "SIM"
    assert conta(c)["reservado"] == 0.0 and conta(c)["saldo"] == 50.0
    decidir(c)
    assert conta(c)["saldo"] == 75.0


def test_mesma_agencia_participa_duas_vezes_da_mesma_transacao(pasta):
    c = _com_conta(1000, 0)
    c.post("/contas", json={"id": 3, "saldoInicial": 0})
    assert preparar(c, tx="t", conta=0, valor=40).json()["voto"] == "SIM"
    assert preparar(c, tx="t", tipo="CREDITO", conta=3, valor=40).json()["voto"] == "SIM"
    decidir(c, tx="t")
    assert conta(c, 0)["saldo"] == 960.0 and conta(c, 3)["saldo"] == 40.0
    assert conta(c, 0)["reservado"] == 0.0


def test_commit_muda_o_vetor_da_conta_e_a_reserva_nao(pasta):
    c = _com_conta(1000)
    v0 = conta(c)["vetorAtual"]
    preparar(c)
    assert conta(c)["vetorAtual"] == v0  # reservar não é mudança de saldo (DECISOES T16)
    decidir(c)
    assert conta(c)["vetorAtual"] != v0


def test_abort_de_transacao_desconhecida_grava_lapide(pasta):
    c = _com_conta(1000)
    assert decidir(c, tx="atrasada", decisao="ABORT").json()["ok"] is True
    r = preparar(c, tx="atrasada").json()  # o "preparar" chegou depois do ABORT
    assert r["voto"] == "NAO" and r["codigo"] == "JA_ABORTADA"
    assert conta(c)["reservado"] == 0.0


def test_commit_de_transacao_desconhecida_responde_409(pasta):
    c = _com_conta(1000)
    r = decidir(c, tx="nunca-vi")
    assert r.status_code == 409 and "desconhecida" in r.json()["erro"]


def test_vinculo_com_o_coordenador(pasta):
    """DECISOES T1: outra coordenadora não consegue votar nem decidir a mesma tx."""
    c = _com_conta(1000)
    assert preparar(c, coord=2).json()["voto"] == "SIM"
    r = preparar(c, coord=1).json()
    assert r["voto"] == "NAO" and r["codigo"] == "VINCULADA_A_OUTRO_COORDENADOR"
    assert decidir(c, decisao="ABORT", coordenador=1).status_code == 409
    assert conta(c)["reservado"] == 100.0  # a decisão da coordenadora errada foi ignorada
    assert decidir(c, decisao="COMMIT", coordenador=2).json()["ok"] is True
    assert conta(c)["saldo"] == 900.0


def test_rotas_do_participante_exigem_token(pasta):
    c = _com_conta(1000)
    corpo = {"txId": "x", "operacao": {"tipo": "DEBITO", "idConta": 0, "valor": 1}, "coordenador": 2}
    assert c.post("/2pc/preparar", json=corpo).status_code == 401
    assert c.post("/2pc/decidir", json={"txId": "x", "decisao": "ABORT"}).status_code == 401


@pytest.mark.parametrize("corpo", [
    {"txId": "x:y", "operacao": {"tipo": "DEBITO", "idConta": 0, "valor": 1}, "coordenador": 2},
    {"txId": "x", "operacao": {"tipo": "SAQUE", "idConta": 0, "valor": 1}, "coordenador": 2},
    {"txId": "x", "operacao": {"tipo": "DEBITO", "idConta": 0, "valor": 0}, "coordenador": 2},
    {"txId": "x", "operacao": {"tipo": "DEBITO", "idConta": 0, "valor": 1}, "coordenador": 7},
])
def test_corpo_invalido_do_preparar_da_422(pasta, corpo):
    c = _com_conta(1000)
    assert c.post("/2pc/preparar", headers=H, json=corpo).status_code == 422


def test_promessa_sobrevive_ao_reinicio(pasta):
    c = _com_conta(1000)
    preparar(c)
    reiniciada = _app(0)
    assert conta(reiniciada)["reservado"] == 100.0
    assert decidir(reiniciada).json()["ok"] is True
    assert conta(reiniciada)["saldo"] == 900.0


# ------------------------------------------------------------- falhas injetadas
@pytest.fixture
def queda(monkeypatch):
    def derrubar():
        raise falhas.QuedaInjetada()
    monkeypatch.setattr(falhas, "derrubar", derrubar)


def test_participante_cai_depois_de_votar_mas_a_promessa_ficou_gravada(pasta, queda, monkeypatch):
    c = _com_conta(1000)
    monkeypatch.setenv("FALHA_2PC", "participante-apos-votar")
    with pytest.raises(falhas.QuedaInjetada):
        preparar(c)
    assert (pasta / "falha-2pc-agencia-0-participante-apos-votar.consumida").exists()
    reiniciada = _app(0)
    assert conta(reiniciada)["reservado"] == 100.0  # estava em disco antes da queda
    # o ponto só dispara uma vez: agora responde normalmente
    assert preparar(reiniciada).json()["voto"] == "SIM"


def test_participante_cai_antes_de_aplicar_e_nada_foi_aplicado(pasta, queda, monkeypatch):
    c = _com_conta(1000)
    preparar(c)
    monkeypatch.setenv("FALHA_2PC", "participante-antes-de-aplicar")
    with pytest.raises(falhas.QuedaInjetada):
        decidir(c)
    reiniciada = _app(0)
    assert (conta(reiniciada)["saldo"], conta(reiniciada)["reservado"]) == (1000.0, 100.0)
    assert decidir(reiniciada).json()["ok"] is True  # a reentrega aplica depois
    assert conta(reiniciada)["saldo"] == 900.0


def test_ponto_de_falha_de_outra_variavel_nao_derruba(pasta, queda, monkeypatch):
    c = _com_conta(1000)
    monkeypatch.setenv("FALHA_2PC", "coordenador-apos-decidir")
    assert preparar(c).json()["voto"] == "SIM"


# ------------------------------------------------------------ resolução de dúvida
def _app_com_coordenador_falso(respostas: list):
    """Agência 0 cujo cliente HTTP do participante fala com um coordenador falso:
    cada consulta ao /2pc/status consome a próxima resposta da lista."""
    def tratar(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-token-interno"] == config.token_interno()
        resp = respostas.pop(0) if respostas else None
        if resp is None:
            raise httpx.ConnectError("coordenador fora do ar")
        return httpx.Response(200, json=resp)
    return _app(0, {"participante": {"criar_cliente": lambda: httpx.AsyncClient(transport=httpx.MockTransport(tratar)),
                                     "intervalo": 3600, "idade_minima": 0}})


def _resolver(c):
    async def rodar():
        await c.app.state.participante.iniciar()
        try:
            await c.app.state.participante.resolver_em_duvida()
        finally:
            await c.app.state.participante.parar()
    asyncio.run(rodar())


def test_em_duvida_fica_bloqueado_e_depois_resolve_por_consulta(pasta):
    c = _com_conta(1000)
    preparar(c)
    respostas = [None, None, {"decisao": "EM_ANDAMENTO"}, {"decisao": "ABORT"}]
    falso = _app_com_coordenador_falso(respostas)
    for _ in range(3):
        _resolver(falso)
    tipos = [e["tipo"] for e in falso.app.state.registro.ler_eventos()]
    assert tipos.count("2PC_BLOQUEADA_AGUARDANDO_COORDENADOR") == 1  # avisa uma vez só
    assert conta(falso)["reservado"] == 100.0  # em dúvida: não decide sozinho
    _resolver(falso)
    assert "2PC_RESOLVIDA_POR_CONSULTA" in [e["tipo"] for e in falso.app.state.registro.ler_eventos()]
    assert (conta(falso)["saldo"], conta(falso)["reservado"]) == (1000.0, 0.0)


def test_resolucao_por_consulta_com_commit(pasta):
    c = _com_conta(1000)
    preparar(c)
    falso = _app_com_coordenador_falso([{"decisao": "COMMIT"}])
    _resolver(falso)
    assert (conta(falso)["saldo"], conta(falso)["reservado"]) == (900.0, 0.0)


def test_transacoes_lista_participacoes(pasta):
    c = _com_conta(1000)
    preparar(c)
    r = c.get("/2pc/transacoes", headers=H).json()
    assert r["participacoes"][0]["txId"] == "teste-1" and r["participacoes"][0]["estado"] == "PREPARADO"


def test_duas_transferencias_simultaneas_da_mesma_conta_nao_passam_do_saldo(pasta):
    """Pergunta 6.6-4: com a reserva, o segundo voto já vê só o disponível."""
    c = _com_conta(100)
    assert preparar(c, tx="t1", valor=80).json()["voto"] == "SIM"
    r = preparar(c, tx="t2", valor=80).json()
    assert r["voto"] == "NAO" and r["codigo"] == "SALDO_INSUFICIENTE"
    decidir(c, tx="t1")
    assert (conta(c)["saldo"], conta(c)["reservado"]) == (20.0, 0.0)


def test_decisao_repetida_aplica_zero(pasta):
    c = _com_conta(1000)
    preparar(c)
    assert decidir(c).json()["aplicadas"] == 1
    assert decidir(c).json()["aplicadas"] == 0


def test_em_andamento_nao_e_bloqueio(pasta):
    """Se a coordenadora responde EM_ANDAMENTO (ainda votando), não é bloqueio:
    só a falta de resposta é (como no roteiro)."""
    c = _com_conta(1000)
    preparar(c)
    falso = _app_com_coordenador_falso([{"decisao": "EM_ANDAMENTO"}, {"decisao": "EM_ANDAMENTO"}])
    _resolver(falso)
    _resolver(falso)
    assert "2PC_BLOQUEADA_AGUARDANDO_COORDENADOR" not in [e["tipo"] for e in falso.app.state.registro.ler_eventos()]


def test_nao_por_reserva_diz_saldo_disponivel(pasta):
    c = _com_conta(1000)
    preparar(c, tx="a", valor=700)
    assert "disponível" in preparar(c, tx="b", valor=700).json()["motivo"]


# ------------------------------------------------- achados da revisão técnica
def test_troca_de_coordenadora_no_meio_nao_trava_o_dinheiro(pasta):
    """Revisão técnica, bug 1: a transação inteira (não só cada operação) fica
    ligada à coordenadora A. A nova líder B não consegue votar nem decidir."""
    c = _com_conta(1000, 0)
    c.post("/contas", json={"id": 3, "saldoInicial": 0})
    assert preparar(c, tx="x", conta=0, valor=100, coord=2).json()["voto"] == "SIM"
    r = preparar(c, tx="x", tipo="CREDITO", conta=3, valor=100, coord=1).json()
    assert r["voto"] == "NAO" and r["codigo"] == "VINCULADA_A_OUTRO_COORDENADOR"
    assert decidir(c, tx="x", decisao="ABORT", coordenador=1).json()["codigo"] == "VINCULADA_A_OUTRO_COORDENADOR"
    assert decidir(c, tx="x", decisao="ABORT", coordenador=2).json()["aplicadas"] == 1
    assert conta(c, 0)["reservado"] == 0.0


def test_preparar_atrasado_de_transacao_ja_abortada_vota_nao(pasta):
    """Revisão técnica, bug 2: o crédito já foi abortado aqui; o débito atrasado
    não pode reservar."""
    c = _com_conta(1000, 0)
    c.post("/contas", json={"id": 3, "saldoInicial": 0})
    preparar(c, tx="z", tipo="CREDITO", conta=3, valor=100)
    decidir(c, tx="z", decisao="ABORT", coordenador=2)
    r = preparar(c, tx="z", conta=0, valor=100).json()
    assert r["voto"] == "NAO" and r["codigo"] == "JA_ABORTADA"
    assert conta(c, 0)["reservado"] == 0.0


def test_decisao_que_contradiz_o_aplicado_e_recusada(pasta):
    c = _com_conta(1000)
    preparar(c, valor=5000)  # NAO: saldo insuficiente
    r = decidir(c, decisao="COMMIT")
    assert r.status_code == 409 and r.json()["codigo"] == "DECISAO_CONFLITANTE"
    preparar(c, tx="ok")
    decidir(c, tx="ok", decisao="COMMIT")
    assert decidir(c, tx="ok", decisao="ABORT").json()["codigo"] == "DECISAO_CONFLITANTE"
    assert conta(c)["saldo"] == 900.0


def test_mesmo_txid_com_outra_operacao_vota_nao(pasta):
    c = _com_conta(1000)
    preparar(c, valor=100)
    r = preparar(c, valor=200).json()
    assert r["voto"] == "NAO" and r["codigo"] == "OPERACAO_DIFERENTE"
    assert conta(c)["reservado"] == 100.0


def test_codigos_do_409_do_decidir(pasta):
    c = _com_conta(1000)
    assert decidir(c, tx="nada").json()["codigo"] == "TRANSACAO_DESCONHECIDA"


def test_ponto_de_falha_vale_por_agencia(pasta, queda, monkeypatch):
    """Revisão técnica, risco 7: o marcador leva o id da agência do app."""
    c = _com_conta(1000)
    monkeypatch.setattr(falhas, "ponto_ativo", lambda id_agencia: "participante-apos-votar" if id_agencia == 0 else "")
    with pytest.raises(falhas.QuedaInjetada):
        preparar(c)
    assert (pasta / "falha-2pc-agencia-0-participante-apos-votar.consumida").exists()


def test_preparado_lido_do_disco_ao_subir_consulta_a_coordenadora_na_hora(pasta):
    """Seção 8.2: a agência que caiu depois de votar SIM, ao voltar, pergunta à
    coordenadora logo na subida (2PC_RESOLVIDA_POR_CONSULTA), sem esperar a idade
    mínima que vale para um voto recente (auditoria final, R3)."""
    c = _com_conta(1000)
    preparar(c)
    respostas = [{"decisao": "ABORT"}]

    def tratar(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=respostas.pop(0))
    reiniciada = _app(0, {"participante": {
        "criar_cliente": lambda: httpx.AsyncClient(transport=httpx.MockTransport(tratar)),
        "intervalo": 3600, "idade_minima": 3600}})  # a idade mínima não vale para o que veio do disco
    _resolver(reiniciada)
    tipos = [e["tipo"] for e in reiniciada.app.state.registro.ler_eventos()]
    assert "2PC_RESOLVIDA_POR_CONSULTA" in tipos and respostas == []
    assert (conta(reiniciada)["saldo"], conta(reiniciada)["reservado"]) == (1000.0, 0.0)


def test_voto_recente_nao_e_consultado_antes_da_idade_minima(pasta):
    """Um PREPARADO criado depois da subida continua esperando a idade mínima."""
    perguntas = []

    def tratar(request: httpx.Request) -> httpx.Response:
        perguntas.append(request.url.path)
        return httpx.Response(200, json={"decisao": "ABORT"})
    c = _app(0, {"participante": {"criar_cliente": lambda: httpx.AsyncClient(transport=httpx.MockTransport(tratar)),
                                  "intervalo": 3600, "idade_minima": 3600}})
    assert c.post("/contas", json={"id": 0, "saldoInicial": 1000}).status_code == 201
    preparar(c)
    _resolver(c)
    assert perguntas == []
