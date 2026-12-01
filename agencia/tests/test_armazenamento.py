"""Sprint 4, Parte A: estado durável, gravação atômica, reinício e token interno."""
import json
import os

import pytest
from fastapi.testclient import TestClient

from src import config
from src.main import criar_app
from src.services.armazenamento import EstadoDuravel
from tests.conftest import autenticar


def _app(id_agencia=0, usuario="ana"):
    c = TestClient(criar_app(id_agencia=id_agencia, bully=False))
    if usuario:
        autenticar(c, usuario, f"senha-{usuario}")
    return c


@pytest.fixture
def pasta(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    return tmp_path


def test_salvar_e_carregar_mantem_tipos(pasta):
    e = EstadoDuravel(0)
    e.contas[3] = {"id": 3, "saldo_centavos": 100, "reservado_centavos": 0}
    e.idempotencia["op:ana:3:k"] = {"status": "CONCLUIDA", "resposta": {"x": 1}, "impressao": ["SAQUE", 10, None]}
    e.salvar()

    de_novo = EstadoDuravel(0)
    assert list(de_novo.contas) == [3]  # a chave volta a ser int, não "3"
    assert de_novo.contas[3]["saldo_centavos"] == 100
    assert de_novo.idempotencia["op:ana:3:k"]["impressao"] == ["SAQUE", 10, None]
    assert not (pasta / "estado-agencia-0.json.tmp").exists()  # o temporário virou o definitivo


def test_temporario_pela_metade_nao_estraga_o_estado(pasta):
    """Uma queda no meio da escrita deixa só o .tmp incompleto. O arquivo
    definitivo continua inteiro, porque ele só é trocado pelo rename."""
    e = EstadoDuravel(1)
    e.contas[1] = {"id": 1, "saldo_centavos": 500, "reservado_centavos": 0}
    e.salvar()
    (pasta / "estado-agencia-1.json.tmp").write_text('{"contas": {"1": {"id": 1, "saldo_cent', encoding="utf-8")

    assert EstadoDuravel(1).contas[1]["saldo_centavos"] == 500


def test_arquivo_de_cada_agencia_e_separado(pasta):
    EstadoDuravel(0).salvar()
    EstadoDuravel(2).salvar()
    assert sorted(p.name for p in pasta.iterdir()) == ["estado-agencia-0.json", "estado-agencia-2.json"]


def test_falha_ao_gravar_derruba_a_agencia(pasta, monkeypatch):
    chamado = []
    e = EstadoDuravel(0, ao_falhar_gravacao=chamado.append)

    def replace_quebrado(*_):
        raise OSError("disco cheio")
    monkeypatch.setattr(os, "replace", replace_quebrado)
    e.salvar()
    assert chamado and "FALHA AO GRAVAR O ESTADO" in chamado[0]


def test_conta_e_saldo_sobrevivem_ao_reinicio(pasta):
    c = _app()
    assert c.post("/contas", json={"id": 0, "saldoInicial": 100}).status_code == 201
    assert c.post("/contas/0/depositar", json={"valor": 25}).status_code == 200

    reiniciada = _app()
    r = reiniciada.get("/contas/0")
    assert r.status_code == 200
    assert r.json()["saldo"] == 125.0
    gravado = json.loads((pasta / "estado-agencia-0.json").read_text(encoding="utf-8"))
    assert set(gravado) >= {"contas", "coordenacoes", "participacoes"}  # chaves do roteiro (5.2)


def test_reenvio_com_a_mesma_chave_depois_do_reinicio_nao_aplica_de_novo(pasta):
    c = _app()
    c.post("/contas", json={"id": 0, "saldoInicial": 100})
    h = {"Idempotency-Key": "saque-1"}
    primeira = c.post("/contas/0/sacar", json={"valor": 30}, headers=h)
    assert primeira.status_code == 200

    reiniciada = _app()
    de_novo = reiniciada.post("/contas/0/sacar", json={"valor": 30}, headers=h)
    assert de_novo.status_code == 200
    assert de_novo.json() == primeira.json()
    assert reiniciada.get("/contas/0").json()["saldo"] == 70.0  # uma vez só
    # mesma chave, outra operação: continua recusado depois do reinício
    assert reiniciada.post("/contas/0/sacar", json={"valor": 31}, headers=h).status_code == 422


def test_relogio_nao_volta_atras_se_o_log_se_perdeu(pasta):
    """A agência caiu depois de gravar o estado e antes de escrever no log: o
    relógio é restaurado também pelos vetores das contas (DECISOES, regra T3)."""
    c = _app()
    vetor = c.post("/contas", json={"id": 0, "saldoInicial": 1}).json()["vetorAtual"]
    (pasta / "eventos-agencia-0.jsonl").unlink()

    reiniciada = _app()
    assert reiniciada.app.state.relogio.atual()[0] >= vetor[0]
    novo = reiniciada.post("/contas/0/depositar", json={"valor": 1}).json()["vetorAtual"]
    assert novo[0] > vetor[0]


def test_linha_cortada_no_log_nao_impede_a_subida(pasta):
    c = _app()
    c.post("/contas", json={"id": 0, "saldoInicial": 1})
    with open(pasta / "eventos-agencia-0.jsonl", "a", encoding="utf-8") as f:
        f.write('{"agencia": "agencia-0", "tipo": "DEPOS')  # queda no meio da escrita
    reiniciada = _app()
    assert reiniciada.get("/contas/0").status_code == 200


def test_conta_mostra_reservado_e_disponivel(pasta):
    c = _app()
    r = c.post("/contas", json={"id": 0, "saldoInicial": 100}).json()
    assert r["reservado"] == 0.0 and r["disponivel"] == 100.0
    c.app.state.contas.obter(0)["reservado_centavos"] = 4000  # como um voto SIM de 40
    r = c.get("/contas/0").json()
    assert (r["saldo"], r["reservado"], r["disponivel"]) == (100.0, 40.0, 60.0)


def test_saque_respeita_o_disponivel_e_responde_422(pasta):
    c = _app()
    c.post("/contas", json={"id": 0, "saldoInicial": 100})
    c.app.state.contas.obter(0)["reservado_centavos"] = 4000
    r = c.post("/contas/0/sacar", json={"valor": 70})
    assert r.status_code == 422
    # O saldo dá, o disponível não: a mensagem diz que há dinheiro reservado.
    assert r.json()["detail"] == ("Saldo disponível insuficiente: R$ 60,00 disponíveis; R$ 40,00 reservados por uma "
                                  "transferência em andamento.")
    assert c.get("/contas/0").json()["saldo"] == 100.0
    # Sem saldo de verdade, a mensagem é a de sempre.
    assert c.post("/contas/0/sacar", json={"valor": 150}).json()["detail"] == "Saldo insuficiente."
    assert c.post("/contas/0/sacar", json={"valor": 60}).status_code == 200


def test_saque_sincronizado_bloqueado_por_reserva_responde_409(pasta):
    """S4-D12: o saldo dá, mas parte está reservada; é passageiro, então 409 (o
    app mantém a pendência). Sem saldo de verdade, continua 422."""
    c = _app()
    vetor = c.post("/contas", json={"id": 0, "saldoInicial": 100}).json()["vetorAtual"]
    c.app.state.contas.obter(0)["reservado_centavos"] = 4000
    corpo = {"tipo": "SAQUE", "valor": 70, "vetorConhecido": vetor}
    r = c.post("/contas/0/sincronizar", json=corpo, headers={"Idempotency-Key": "s1"})
    assert r.status_code == 409 and r.json()["codigo"] == "SALDO_RESERVADO"
    assert c.post("/contas/0/sincronizar", json={**corpo, "valor": 150}).status_code == 422
    c.app.state.contas.obter(0)["reservado_centavos"] = 0
    # a chave não ficou "queimada" pelo 409: depois que a reserva sai, aplica
    assert c.post("/contas/0/sincronizar", json=corpo, headers={"Idempotency-Key": "s1"}).status_code == 200


def test_agencia_nao_sobe_sem_token_interno(pasta, monkeypatch):
    monkeypatch.setenv("TOKEN_INTERNO", "")
    with pytest.raises(RuntimeError, match="TOKEN_INTERNO"):
        criar_app(id_agencia=0, bully=False)


def test_hosts_das_agencias_pelo_nome_do_servico(monkeypatch):
    monkeypatch.setattr(config, "_HOSTS", ["agencia-0", "agencia-1", "agencia-2"])
    monkeypatch.delenv("AGENCIA_1_HOST", raising=False)
    assert config._host(1) == "agencia-1"
    monkeypatch.setenv("AGENCIA_1_HOST", "outro")
    assert config._host(1) == "outro"


def test_rota_interna_2pc_transacoes_exige_token(pasta):
    """Tarefa 5.9, passo 5: sem o token, 401; com o token, 200 (sem JWT)."""
    c = _app(usuario=None)
    r = c.get("/2pc/transacoes")
    assert r.status_code == 401 and r.json()["detail"] == "Token interno ausente ou inválido."
    assert c.get("/2pc/transacoes", headers={"x-token-interno": "errado"}).status_code == 401
    r = c.get("/2pc/transacoes", headers={"x-token-interno": config.token_interno()})
    assert r.status_code == 200
    assert r.json()["coordenacoes"] == [] and r.json()["participacoes"] == []


def test_nome_estranho_nao_derruba_a_gravacao(pasta):
    """Revisão técnica (B1): um caractere UTF-16 solto no nome fazia o encode do
    estado falhar e derrubava a agência. Agora o arquivo é gravado em ASCII."""
    c = _app()
    r = c.post("/contas", content=b'{"id":0,"nomeAluno":"\\ud800 Ana","saldoInicial":1}',
               headers={"Content-Type": "application/json"})
    assert r.status_code in (201, 422)  # aceita (e grava em ASCII) ou recusa na validação
    assert c.post("/contas", json={"id": 3, "nomeAluno": "Ana", "saldoInicial": 1}).status_code == 201
    assert _app().get("/contas/3").status_code == 200  # a agência seguiu de pé e gravou o estado


def test_nome_da_conta_tem_tamanho_maximo(pasta):
    c = _app()
    assert c.post("/contas", json={"id": 0, "nomeAluno": "x" * 101}).status_code == 422


def test_mensagem_de_falha_de_gravacao_nao_mostra_o_estado(pasta, monkeypatch):
    chamado = []
    e = EstadoDuravel(0, ao_falhar_gravacao=chamado.append)
    e.contas[0] = {"id": 0, "dono": "ana", "saldo_centavos": 123456}

    def replace_quebrado(*_):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(os, "replace", replace_quebrado)
    e.salvar()
    assert "123456" not in chamado[0] and "ana" not in chamado[0]
    assert "OSError" in chamado[0]


@pytest.mark.parametrize("token", ["   ", "çenha-não-ascii"])
def test_token_interno_vazio_ou_nao_ascii_impede_a_subida(pasta, monkeypatch, token):
    monkeypatch.setenv("TOKEN_INTERNO", token)
    with pytest.raises(RuntimeError, match="TOKEN_INTERNO"):
        criar_app(id_agencia=0, bully=False)


@pytest.mark.parametrize("valor", ["", "x", "-1"])
def test_agencia_id_invalido_impede_a_subida(pasta, monkeypatch, valor):
    monkeypatch.setenv("AGENCIA_ID", valor)
    with pytest.raises(RuntimeError, match="AGENCIA_ID"):
        criar_app(bully=False)
