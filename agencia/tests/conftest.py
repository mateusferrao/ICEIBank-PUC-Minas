"""Fixtures de teste: cria apps de agência isolados (estado e log num diretório
temporário) e já autenticados via JWT.

A partir da Parte F todas as rotas de conta exigem token. Por isso os clientes
de teste fazem login e passam a enviar o cabeçalho Authorization automaticamente.
Passe usuario=None para obter um cliente SEM autenticação (testes de 401).

Sprint 4: a transferência é um 2PC por HTTP entre as agências. Os apps dos
testes falam entre si pelo `Roteador` (tests/rede2pc.py), sem rede de verdade.
Sem Bully (bully=False), a agência que recebe o pedido coordena.
"""
import pytest
from fastapi.testclient import TestClient

from src.main import criar_app
from tests.rede2pc import Roteador, host, opcoes_2pc


def autenticar(client: TestClient, usuario: str, senha: str) -> TestClient:
    r = client.post("/auth/login", json={"usuario": usuario, "senha": senha})
    assert r.status_code == 200, r.text
    client.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    return client


@pytest.fixture
def roteador():
    return Roteador()


@pytest.fixture
def app_agencia(tmp_path, monkeypatch, roteador):
    """Fábrica: app_agencia(id, usuario, senha) -> TestClient (autenticado)."""
    monkeypatch.setenv("DATA_DIR", str(tmp_path))  # estado e log por teste
    monkeypatch.delenv("FALHA_2PC", raising=False)

    def _criar(id_agencia: int = 0, usuario: str | None = "ana", senha: str = "senha-ana") -> TestClient:
        app = criar_app(id_agencia=id_agencia, bully=False, opcoes_2pc=opcoes_2pc(roteador))
        roteador.apps[host(id_agencia)] = app
        client = TestClient(app)
        if usuario is not None:
            autenticar(client, usuario, senha)
        return client

    return _criar


@pytest.fixture
def cliente(app_agencia):
    """TestClient da agência 0, autenticado como 'ana'."""
    return app_agencia(0)


class Rede:
    """Três agências que conversam pelo mesmo Roteador. `subir(i)` cria a agência
    i (a mesma pasta de dados: subir de novo é um reinício) e `derrubar` a deixa
    fora do ar para as outras."""

    def __init__(self, roteador: Roteador) -> None:
        self.rot = roteador

    def subir(self, id_agencia: int, usuario: str = "ana", senha: str = "senha-ana", **extra) -> TestClient:
        app = criar_app(id_agencia=id_agencia, bully=False, opcoes_2pc=opcoes_2pc(self.rot, **extra))
        self.rot.apps[host(id_agencia)] = app
        self.rot.fora.discard(host(id_agencia))
        return autenticar(TestClient(app), usuario, senha)

    def derrubar(self, id_agencia: int) -> None:
        self.rot.fora.add(host(id_agencia))


@pytest.fixture
def rede(tmp_path, monkeypatch, roteador):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.delenv("FALHA_2PC", raising=False)
    return Rede(roteador)
