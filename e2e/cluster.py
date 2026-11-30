"""Controle das 3 agências reais nos testes de ponta a ponta (E2E).

Ferramenta de validação usada no container Linux: sobe cada agência com uvicorn
de verdade (o mesmo comando do RESPOSTAS.md), contra um RabbitMQ real. A partir
daí consegue:

- esperar a agência ficar pronta;
- derrubar a agência com SIGKILL, o equivalente a fechar o terminal no Windows;
- suspender e retomar o processo (SIGSTOP/SIGCONT). Isso deixa a agência
  inacessível sem perder o estado em memória;
- limpar os logs e as filas antes de cada cenário.

Também traz um registro simples de verificações, que vira o relatório Markdown
em docs/sprint3/e2e/.

Não faz parte do produto. No Windows, o demo-sprint3.ps1 faz o papel deste
arquivo.
"""
from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

RAIZ = Path(__file__).resolve().parents[1]
AGENCIA = RAIZ / "agencia"
PYTHON = AGENCIA / ".venv" / "bin" / "python"
DADOS = AGENCIA / "data"
SAIDA = Path(os.environ.get("E2E_SAIDA", "/tmp/iceibank-e2e"))
RABBITMQ_URL = os.environ.get("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
FUSO = ZoneInfo("America/Sao_Paulo")


def url(i: int) -> str:
    return f"http://localhost:{4000 + i}"


class Cluster:
    def __init__(self, env_extra: dict | None = None):
        self.procs: dict[int, subprocess.Popen] = {}
        self.env_extra = env_extra or {}
        SAIDA.mkdir(parents=True, exist_ok=True)

    # -- preparação ---------------------------------------------------------
    @staticmethod
    def limpar_logs() -> None:
        """Apaga agencia/data/*.jsonl. CUIDADO: são os logs reais das agências (e a
        fonte do historico_lideranca.py). Só faz sentido no container de validação,
        antes de cada roteiro E2E."""
        DADOS.mkdir(exist_ok=True)
        # Sprint 4: o estado durável (contas, transações) e os marcadores de falha
        # também ficam aqui e sobrevivem ao reinício; cada roteiro começa do zero.
        for padrao in ("*.jsonl", "estado-agencia-*.json", "estado-agencia-*.json.tmp", "falha-*"):
            for f in DADOS.glob(padrao):
                f.unlink()

    @staticmethod
    def limpar_filas() -> None:
        filas = [f"fila-agencia-{i}{s}" for i in range(3) for s in ("", ".dlq")]
        for fila in filas:
            subprocess.run(["rabbitmqctl", "-q", "purge_queue", fila], capture_output=True)

    # -- ciclo de vida -------------------------------------------------------
    @staticmethod
    def porta_ocupada(i: int) -> bool:
        with socket.socket() as s:
            s.settimeout(0.3)
            return s.connect_ex(("127.0.0.1", 4000 + i)) == 0

    def subir(self, i: int, esperar: bool = True, env: dict | None = None) -> None:
        if i in self.procs:
            raise RuntimeError(f"agência {i} já está rodando neste cluster")
        if self.porta_ocupada(i):
            # Sem isso, um processo que sobrou de uma execução anterior responderia
            # o /health e o teste rodaria contra ele sem perceber.
            raise RuntimeError(f"porta {4000 + i} já está em uso (processo antigo?): `fuser -k {4000 + i}/tcp`")
        ambiente = {**os.environ, "AGENCIA_ID": str(i), "RABBITMQ_URL": RABBITMQ_URL, "OFFSET": "0",
                    **self.env_extra, **(env or {})}
        with open(SAIDA / f"agencia-{i}.out", "ab") as saida:
            self.procs[i] = subprocess.Popen(
                [str(PYTHON), "-m", "uvicorn", "src.main:app", "--port", str(4000 + i)],
                cwd=AGENCIA, env=ambiente, stdout=saida, stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        if esperar:
            self.esperar_pronta(i)

    def esperar_pronta(self, i: int, timeout: float = 20) -> None:
        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            if i in self.procs and self.procs[i].poll() is not None:
                raise RuntimeError(f"agência {i} terminou ao subir (ver {SAIDA}/agencia-{i}.out)")
            try:
                if httpx.get(f"{url(i)}/health", timeout=0.5).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.1)
        raise RuntimeError(f"agência {i} não ficou pronta em {timeout}s (ver {SAIDA}/agencia-{i}.out)")

    def derrubar(self, i: int) -> None:
        """SIGKILL no grupo do processo: equivale a fechar o terminal."""
        p = self.procs.pop(i, None)
        if p is None:
            return
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait(timeout=10)

    def pid(self, i: int) -> int:
        return self.procs[i].pid

    def suspender(self, i: int) -> None:
        os.killpg(self.procs[i].pid, signal.SIGSTOP)

    def retomar(self, i: int) -> None:
        os.killpg(self.procs[i].pid, signal.SIGCONT)

    def parar_todas(self) -> None:
        for i in list(self.procs):
            self.derrubar(i)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.parar_todas()


# -- leitura de logs ---------------------------------------------------------
def eventos(i: int) -> list[dict]:
    f = DADOS / f"eventos-agencia-{i}.jsonl"
    if not f.exists():
        return []
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def esperar(condicao, timeout: float = 10, passo: float = 0.1, descricao: str = "condição"):
    limite = time.monotonic() + timeout
    ultimo = None
    while time.monotonic() < limite:
        ultimo = condicao()
        if ultimo:
            return ultimo
        time.sleep(passo)
    raise AssertionError(f"tempo esgotado esperando {descricao} (último valor: {ultimo!r})")


# -- relatório --------------------------------------------------------------
class Relatorio:
    """Junta as verificações de um roteiro E2E e grava um Markdown."""

    def __init__(self, titulo: str, ambiente: str = "docs/sprint3/AMBIENTE.md"):
        self.titulo = titulo
        self.ambiente = ambiente
        self.linhas: list[tuple[str, bool, str]] = []
        self.notas: list[str] = []
        self.anexos: list[tuple[str, str]] = []
        self.inicio = datetime.now(FUSO)

    def checar(self, descricao: str, ok: bool, detalhe: str = "") -> bool:
        self.linhas.append((descricao, bool(ok), detalhe))
        print(f"[{'OK ' if ok else 'FALHOU'}] {descricao}" + (f" — {detalhe}" if detalhe else ""))
        return ok

    def nota(self, texto: str) -> None:
        self.notas.append(texto)
        print(f"[nota] {texto}")

    def anexar(self, titulo: str, texto: str) -> None:
        """Saída real (terminal) que vai inteira para o relatório, num bloco de código."""
        self.anexos.append((titulo, texto.rstrip()))

    @property
    def falhas(self) -> int:
        return sum(1 for _, ok, _ in self.linhas if not ok)

    def gravar(self, caminho: Path) -> None:
        fim = datetime.now(FUSO)
        partes = [
            f"# {self.titulo}",
            "",
            f"Execução real em {self.inicio:%d/%m/%Y %H:%M:%S} até {fim:%H:%M:%S} (America/Sao_Paulo), "
            f"no container Linux de validação. Ambiente: {self.ambiente}.",
            "",
            f"**Resultado: {len(self.linhas) - self.falhas}/{len(self.linhas)} verificações OK.**",
            "",
            "| # | Verificação | Resultado | Detalhe |",
            "|---|---|---|---|",
        ]
        def limpo(t: str, n: int = 700) -> str:
            t = t.replace("|", "\\|").replace("\r", " ").replace("\n", " ")
            return t if len(t) <= n else t[:n] + "…"
        for n, (d, ok, det) in enumerate(self.linhas, 1):
            d, det = limpo(d), limpo(det)
            partes.append(f"| {n} | {d} | {'OK' if ok else '**FALHOU**'} | {det} |")
        if self.notas:
            partes += ["", "## Observações e medições", ""] + [f"- {n}" for n in self.notas]
        for titulo, texto in self.anexos:
            partes += ["", f"## {titulo}", "", "```", texto, "```"]
        caminho.parent.mkdir(parents=True, exist_ok=True)
        texto = "\n".join(partes) + "\n"
        # Sprint 4: os segredos do .env (token interno, token do LocalStack) nunca
        # vão para um relatório versionado, mesmo que apareçam numa saída anexada.
        for segredo in _segredos_do_env():
            texto = texto.replace(segredo, "<segredo do .env>")
        caminho.write_text(texto, encoding="utf-8")


def _segredos_do_env() -> list[str]:
    arquivo = RAIZ / ".env"
    if not arquivo.exists():
        return []
    valores = []
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        if "=" in linha and not linha.lstrip().startswith("#"):
            chave, valor = linha.split("=", 1)
            valor = valor.strip().strip('"').strip("'")
            if "TOKEN" in chave.upper() and len(valor) >= 4:
                valores.append(valor)
    return valores
