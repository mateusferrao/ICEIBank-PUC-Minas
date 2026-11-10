"""Testes da sincronização offline-first (Sprint 3, Parte E) e da idempotência de
depósito/saque (decisões D5, D6, D21, D22, D25)."""
import uuid

from src.services.vetorial import comparar
from tests.conftest import autenticar


def _criar(c, id_conta=0, saldo=100):
    r = c.post("/contas", json={"id": id_conta, "saldoInicial": saldo})
    assert r.status_code == 201, r.text
    return r.json()


def _sync(c, id_conta, tipo, valor, vetor, chave=None, **extra):
    headers = {"Idempotency-Key": chave} if chave else {}
    return c.post(f"/contas/{id_conta}/sincronizar",
                  json={"tipo": tipo, "valor": valor, "vetorConhecido": vetor, **extra}, headers=headers)


# ------------------------------------------------------------ vetor por conta
def test_respostas_de_conta_trazem_vetor_atual_da_conta(cliente):
    criada = _criar(cliente)
    assert len(criada["vetorAtual"]) == 3 and criada["vetorAtual"][0] >= 1
    consultada = cliente.get("/contas/0").json()
    assert consultada["vetorAtual"] == criada["vetorAtual"]
    depois = cliente.post("/contas/0/depositar", json={"valor": 5}).json()
    assert comparar(criada["vetorAtual"], depois["vetorAtual"]) == "ANTES"
    assert cliente.get("/contas/0").json()["vetorAtual"] == depois["vetorAtual"]


def test_tarefa_9_5_vetor_antigo_da_409_e_o_vetor_do_409_aplica(cliente):
    _criar(cliente, saldo=100)
    vetor_lido = cliente.get("/contas/0").json()["vetorAtual"]                 # 1. app lê a conta
    cliente.post("/contas/0/depositar", json={"valor": 10})                     # 2. muda "por fora"
    r = _sync(cliente, 0, "DEPOSITO", 25, vetor_lido)                           # 3. sync com vetor antigo
    assert r.status_code == 409
    corpo = r.json()
    assert corpo["vetorConhecido"] == vetor_lido and corpo["relacao"] == "ANTES"
    assert corpo["contaAtual"]["saldo"] == 110 and corpo["vetorAtual"] == corpo["contaAtual"]["vetorAtual"]
    assert set(corpo) >= {"erro", "vetorConhecido", "vetorAtual", "contaAtual"}
    r = _sync(cliente, 0, "DEPOSITO", 25, corpo["vetorAtual"])                  # 5. com o vetor do 409
    assert r.status_code == 200 and r.json()["saldo"] == 135


def test_iguais_aplica_deposito_e_saque_e_registra_sincronizacao_offline(cliente):
    v = _criar(cliente, saldo=100)["vetorAtual"]
    r = _sync(cliente, 0, "DEPOSITO", 10, v)
    assert r.status_code == 200 and r.json()["saldo"] == 110
    r = _sync(cliente, 0, "SAQUE", 30, r.json()["vetorAtual"])
    assert r.status_code == 200 and r.json()["saldo"] == 80
    tipos = [e["tipo"] for e in cliente.app.state.registro.ler_eventos()]
    assert tipos.count("SINCRONIZACAO_OFFLINE") == 2


def test_vetor_depois_ou_concorrente_tambem_da_409(cliente):
    v = _criar(cliente)["vetorAtual"]
    futuro = [x + 5 for x in v]
    assert _sync(cliente, 0, "DEPOSITO", 1, futuro).json()["relacao"] == "DEPOIS"
    concorrente = [v[0] - 1, v[1] + 1, v[2]]
    assert _sync(cliente, 0, "DEPOSITO", 1, concorrente).json()["relacao"] == "CONCORRENTES"
    assert cliente.get("/contas/0").json()["saldo"] == 100


def test_evento_em_outra_conta_nao_gera_conflito(cliente):
    """D21: com o vetor da agência inteira (como no exemplo do roteiro) isto daria 409."""
    v0 = _criar(cliente, 0)["vetorAtual"]
    vetor_agencia_antes = cliente.get("/health").json()["vetor"]
    _criar(cliente, 3)
    cliente.post("/contas/3/depositar", json={"valor": 50})
    vetor_agencia_depois = cliente.get("/health").json()["vetor"]
    assert comparar(vetor_agencia_antes, vetor_agencia_depois) == "ANTES"  # o roteiro recusaria
    r = _sync(cliente, 0, "DEPOSITO", 10, v0)
    assert r.status_code == 200 and r.json()["saldo"] == 110


def test_duas_pendencias_encadeadas_aplicam_sem_conflito(cliente):
    v = _criar(cliente)["vetorAtual"]
    r1 = _sync(cliente, 0, "DEPOSITO", 10, v, chave="op-1")
    r2 = _sync(cliente, 0, "SAQUE", 5, r1.json()["vetorAtual"], chave="op-2")
    assert r1.status_code == r2.status_code == 200 and r2.json()["saldo"] == 105


def test_conflito_nao_altera_o_vetor_da_conta(cliente):
    v = _criar(cliente)["vetorAtual"]
    cliente.post("/contas/0/depositar", json={"valor": 1})
    atual = cliente.get("/contas/0").json()["vetorAtual"]
    r = _sync(cliente, 0, "DEPOSITO", 1, v)
    assert r.status_code == 409 and cliente.get("/contas/0").json()["vetorAtual"] == atual


# ------------------------------------------------------------------ erros
def test_erros_do_sincronizar(cliente, app_agencia):
    v = _criar(cliente, saldo=10)["vetorAtual"]
    assert _sync(cliente, 0, "SAQUE", 50, v).status_code == 400
    assert _sync(cliente, 0, "PIX", 5, v).status_code == 422
    assert _sync(cliente, 99, "DEPOSITO", 5, v).status_code == 404
    assert _sync(cliente, 0, "DEPOSITO", 5, [1, 2]).status_code == 422
    assert _sync(cliente, 0, "DEPOSITO", 5, [1, "2", 3]).status_code == 422
    assert _sync(cliente, 0, "DEPOSITO", -1, v).status_code == 422
    assert _sync(cliente, 0, "DEPOSITO", 0.001, v).status_code == 422
    assert _sync(cliente, 0, "TRANSFERENCIA", 5, v).status_code == 422  # sem idDestino
    sem_token = app_agencia(0, usuario=None)
    sem_token.app = cliente.app
    assert sem_token.post("/contas/0/sincronizar", json={"tipo": "DEPOSITO", "valor": 1, "vetorConhecido": v}).status_code == 401


def test_conta_de_outro_dono_da_403_sem_vazar_dados(cliente):
    from fastapi.testclient import TestClient
    v = _criar(cliente)["vetorAtual"]
    bruno = autenticar(TestClient(cliente.app), "bruno", "senha-bruno")
    r = _sync(bruno, 0, "DEPOSITO", 5, [0, 0, 0])  # vetor errado de propósito
    assert r.status_code == 403
    assert "contaAtual" not in r.text and "saldo" not in r.text
    assert cliente.get("/contas/0").json()["saldo"] == 100 and v


def test_valor_infinito_nao_derruba_a_agencia(cliente):
    _criar(cliente)
    r = cliente.post("/contas/0/depositar", content=b'{"valor": 1e400}',
                     headers={"Content-Type": "application/json"})
    assert r.status_code == 422


# ----------------------------------------------------------- idempotência
def test_reenvio_do_sync_devolve_a_mesma_resposta_sem_aplicar_de_novo(cliente):
    v = _criar(cliente)["vetorAtual"]
    chave = str(uuid.uuid4())
    r1 = _sync(cliente, 0, "DEPOSITO", 10, v, chave)
    vetor_agencia = cliente.get("/health").json()["vetor"]
    r2 = _sync(cliente, 0, "DEPOSITO", 10, v, chave)  # resposta perdida, app reenvia
    assert r1.status_code == r2.status_code == 200 and r1.json() == r2.json()
    assert cliente.get("/contas/0").json()["saldo"] == 110
    assert cliente.get("/health").json()["vetor"] == vetor_agencia  # o reenvio não mexe no relógio


def test_mesma_chave_com_outra_operacao_da_422(cliente):
    v = _criar(cliente)["vetorAtual"]
    _sync(cliente, 0, "DEPOSITO", 10, v, "k")
    assert _sync(cliente, 0, "DEPOSITO", 11, v, "k").status_code == 422
    assert _sync(cliente, 0, "SAQUE", 10, v, "k").status_code == 422


def test_deposito_online_com_timeout_reenviado_pela_fila_aplica_uma_vez(cliente):
    """D22: o app manda /depositar com a chave, a resposta se perde, e a operação
    vai para a fila e é reenviada pelo /sincronizar com a mesma chave."""
    v = _criar(cliente)["vetorAtual"]
    chave = str(uuid.uuid4())
    online = cliente.post("/contas/0/depositar", json={"valor": 20}, headers={"Idempotency-Key": chave})
    assert online.status_code == 200
    pela_fila = _sync(cliente, 0, "DEPOSITO", 20, v, chave)   # vetor de antes do depósito
    assert pela_fila.status_code == 200 and pela_fila.json() == online.json()
    assert cliente.get("/contas/0").json()["saldo"] == 120


def test_chave_de_outro_usuario_ou_conta_nao_colide(cliente):
    from fastapi.testclient import TestClient
    _criar(cliente, 0)
    _criar(cliente, 3)
    cliente.post("/contas/0/depositar", json={"valor": 1}, headers={"Idempotency-Key": "x"})
    r = cliente.post("/contas/3/depositar", json={"valor": 1}, headers={"Idempotency-Key": "x"})
    assert r.status_code == 200 and r.json()["saldo"] == 101
    bruno = autenticar(TestClient(cliente.app), "bruno", "senha-bruno")
    assert bruno.post("/contas", json={"id": 6, "saldoInicial": 0}).status_code == 201
    assert bruno.post("/contas/6/depositar", json={"valor": 2}, headers={"Idempotency-Key": "x"}).json()["saldo"] == 2


def test_resposta_de_erro_nao_fica_guardada_na_chave(cliente):
    v = _criar(cliente, saldo=10)["vetorAtual"]
    assert _sync(cliente, 0, "SAQUE", 50, v, "s").status_code == 400
    cliente.post("/contas/0/depositar", json={"valor": 100})
    novo = cliente.get("/contas/0").json()["vetorAtual"]
    assert _sync(cliente, 0, "SAQUE", 50, novo, "s").status_code == 200


# ---------------------------------------------------- GET /contas e transferência
def test_get_contas_lista_so_as_do_usuario_nesta_agencia(cliente):
    from fastapi.testclient import TestClient
    _criar(cliente, 0)
    _criar(cliente, 3)
    bruno = autenticar(TestClient(cliente.app), "bruno", "senha-bruno")
    bruno.post("/contas", json={"id": 6, "saldoInicial": 0})
    corpo = cliente.get("/contas").json()
    assert corpo["agencia"] == 0 and [c["id"] for c in corpo["contas"]] == [0, 3]
    assert all(len(c["vetorAtual"]) == 3 for c in corpo["contas"])
    assert [c["id"] for c in bruno.get("/contas").json()["contas"]] == [6]


def test_sync_transferencia_local_e_entre_agencias(rede):
    a0 = rede.subir(0)
    a1 = rede.subir(1, "ana", "senha-ana")
    assert a0.post("/contas", json={"id": 0, "saldoInicial": 100}).status_code == 201
    assert a0.post("/contas", json={"id": 3, "saldoInicial": 0}).status_code == 201
    assert a1.post("/contas", json={"id": 1, "saldoInicial": 0}).status_code == 201
    v = a0.get("/contas/0").json()["vetorAtual"]
    r = _sync(a0, 0, "TRANSFERENCIA", 30, v, "t1", idDestino=3)
    assert r.status_code == 200 and r.json()["saldo"] == 70 and "mesma agência" in r.json()["mensagem"]
    assert a0.get("/contas/3").json()["saldo"] == 30
    r = _sync(a0, 0, "TRANSFERENCIA", 20, r.json()["vetorAtual"], "t2", idDestino=1)
    assert r.status_code == 200 and r.json()["saldo"] == 50
    assert a1.get("/contas/1").json()["saldo"] == 20
    # reenvio não transfere de novo
    assert _sync(a0, 0, "TRANSFERENCIA", 20, v, "t2", idDestino=1).json()["saldo"] == 50
    assert a1.get("/contas/1").json()["saldo"] == 20
    # vetor antigo: conflito; origem == destino: 400
    assert _sync(a0, 0, "TRANSFERENCIA", 1, v, idDestino=3).status_code == 409
    atual = a0.get("/contas/0").json()["vetorAtual"]
    assert _sync(a0, 0, "TRANSFERENCIA", 1, atual, idDestino=0).status_code == 400


def test_credito_remoto_atualiza_o_vetor_da_conta_de_destino(rede):
    a0 = rede.subir(0)
    a1 = rede.subir(1, "bruno", "senha-bruno")
    a0.post("/contas", json={"id": 0, "saldoInicial": 50})
    a1.post("/contas", json={"id": 1, "saldoInicial": 0})
    v1 = a1.get("/contas/1").json()["vetorAtual"]
    a0.post("/transferencias", json={"idOrigem": 0, "idDestino": 1, "valor": 5})
    depois = a1.get("/contas/1").json()
    assert depois["saldo"] == 5 and comparar(v1, depois["vetorAtual"]) == "ANTES"
    assert _sync(a1, 1, "DEPOSITO", 1, v1).status_code == 409  # mudou "por fora": crédito recebido
