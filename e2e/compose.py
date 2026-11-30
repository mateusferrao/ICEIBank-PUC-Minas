"""Controle das 3 agências em containers (docker compose) nos E2E do Sprint 4.

Ferramenta de validação usada no container Linux da IA. Faz o que o aluno faz no
PowerShell com `docker compose ...`, mas de dentro de um script, e reaproveita o
`Relatorio` do Sprint 3 (e2e/cluster.py) para gravar o relatório em
docs/sprint4/e2e/.

Não faz parte do produto. No Windows, o demo-sprint4.ps1 faz o papel deste
arquivo.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import httpx

from cluster import Relatorio, esperar  # noqa: F401  (reexportados para os roteiros)

RAIZ = Path(__file__).resolve().parents[1]
AGENCIAS = ("agencia-0", "agencia-1", "agencia-2")


def _env_do_arquivo() -> dict:
    """Lê o .env da raiz sem mostrar nada (ele tem segredos)."""
    valores = {}
    caminho = RAIZ / ".env"
    if caminho.exists():
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            if "=" in linha and not linha.lstrip().startswith("#"):
                k, v = linha.split("=", 1)
                valores[k.strip()] = v.strip().strip('"').strip("'")
    return valores


TOKEN_INTERNO = _env_do_arquivo().get("TOKEN_INTERNO", "")


def url(i: int) -> str:
    return f"http://localhost:{4000 + i}"


def compose(*args: str, env: dict | None = None, timeout: int = 600, checar: bool = True) -> str:
    ambiente = {**os.environ, **(env or {})}
    r = subprocess.run(["docker", "compose", *args], cwd=RAIZ, capture_output=True, text=True,
                       timeout=timeout, env=ambiente)
    saida = r.stdout + r.stderr
    if checar and r.returncode != 0:
        raise RuntimeError(f"docker compose {' '.join(args)} falhou ({r.returncode}):\n{saida[-2000:]}")
    return saida


def health(i: int) -> dict | None:
    try:
        r = httpx.get(f"{url(i)}/health", timeout=1.5)
        return r.json() if r.status_code == 200 else None
    except httpx.HTTPError:
        return None


def esperar_no_ar(ids=(0, 1, 2), timeout: float = 60) -> None:
    fim = time.monotonic() + timeout
    while time.monotonic() < fim:
        if all(health(i) for i in ids):
            return
        time.sleep(0.5)
    raise RuntimeError(f"agências {ids} não ficaram prontas em {timeout}s")


def lider(i: int) -> dict | None:
    try:
        return httpx.get(f"{url(i)}/bully/lider", timeout=1.5).json()
    except (httpx.HTTPError, ValueError):
        return None


def esperar_lider(alvo: int, ids=(0, 1, 2), timeout: float = 30) -> bool:
    fim = time.monotonic() + timeout
    while time.monotonic() < fim:
        estados = [lider(i) for i in ids]
        if all(e and e["liderAtual"] == alvo and not e["emEleicao"] for e in estados) \
                and len({e["epoca"] for e in estados}) == 1:
            return True
        time.sleep(0.3)
    return False


def subir_do_zero(env: dict | None = None) -> None:
    """Derruba tudo, apaga os volumes (estado e logs) e sobe as 3 agências."""
    compose("down", "-v", "--remove-orphans", env=env)
    compose("up", "--build", "-d", *AGENCIAS, env=env)
    esperar_no_ar()


def login(i: int, usuario: str = "ana") -> dict:
    r = httpx.post(f"{url(i)}/auth/login", json={"usuario": usuario, "senha": f"senha-{usuario}"}, timeout=5)
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['token']}"}


def interno() -> dict:
    return {"x-token-interno": TOKEN_INTERNO}


def eventos(i: int) -> list[dict]:
    """O log de eventos da agência, lido de dentro do volume dela."""
    r = subprocess.run(["docker", "compose", "exec", "-T", AGENCIAS[i], "cat", f"/dados/eventos-agencia-{i}.jsonl"],
                       cwd=RAIZ, capture_output=True, text=True, timeout=30)
    linhas = [ln for ln in r.stdout.splitlines() if ln.strip()]
    saida = []
    for ln in linhas:
        try:
            saida.append(json.loads(ln))
        except json.JSONDecodeError:
            pass
    return saida


def tipos(i: int) -> list[str]:
    return [e["tipo"] for e in eventos(i)]


def logs(servico: str, desde: str | None = None) -> str:
    args = ["logs", "--no-color", servico]
    if desde:
        args[1:1] = ["--since", desde]
    return compose(*args, checar=False)


# Como o aluno carrega o segredo do .env no PowerShell (o docker compose lê o .env
# sozinho, o PowerShell não). O valor nunca é impresso na tela.
CARREGAR_TOKEN = ("$env:TOKEN_INTERNO = ((Get-Content .env | Where-Object { $_ -like 'TOKEN_INTERNO=*' }) "
                  "-split '=', 2)[1].Trim('\"', \"'\")")
ESPERAR_AGENCIA = ("do { Start-Sleep -Milliseconds 500 } until "
                   "($(try { Invoke-RestMethod -Uri \"http://localhost:{porta}/health\" -TimeoutSec 2 } catch { $null }))")


def pwsh(script: str, timeout: int = 120) -> str:
    """Roda um script no PowerShell real, com o fuso e a cultura do aluno."""
    env = {"TZ": "America/Sao_Paulo", "POWERSHELL_TELEMETRY_OPTOUT": "1", "PATH": os.environ["PATH"],
           "HOME": os.environ.get("HOME", "/root"), "LANG": "pt_BR.UTF-8"}
    r = subprocess.run(["pwsh", "-NoProfile", "-c", "$PSStyle.OutputRendering = 'PlainText'; " + script],
                       capture_output=True, text=True, timeout=timeout, env=env, cwd=RAIZ)
    return r.stdout + r.stderr
