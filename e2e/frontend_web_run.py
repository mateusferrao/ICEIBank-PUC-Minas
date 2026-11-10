"""Roda o E2E do frontend web (e2e/frontend_web.js) com as 3 agências reais.

Sobe as agências e serve frontend/ na porta 5500. Depois dirige o navegador com
Playwright (Node) e grava o relatório em Markdown.

Uso (de dentro de agencia/): .venv/bin/python ../e2e/frontend_web_run.py docs/sprint3/e2e/<arquivo>.md
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cluster import RAIZ, Cluster, Relatorio  # noqa: E402

NODE_PATH = "/opt/node-tools/node_modules"


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E do frontend web (navegador real)")
    Cluster.limpar_logs()
    Cluster.limpar_filas()
    servidor = subprocess.Popen([sys.executable, "-m", "http.server", "5500"], cwd=RAIZ / "frontend",
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    saida = Path(tempfile.mkdtemp()) / "frontend.json"
    try:
        with Cluster() as c:
            for i in range(3):
                c.subir(i)
            # As contas 1 e 7 são de outro dono; a 1 recebe a transferência entre agências.
            import httpx
            tb = httpx.post("http://localhost:4001/auth/login", json={"usuario": "bruno", "senha": "senha-bruno"}).json()["token"]
            httpx.post("http://localhost:4001/contas", json={"id": 1, "saldoInicial": 0},
                       headers={"Authorization": f"Bearer {tb}"})
            subprocess.run(["node", str(RAIZ / "e2e" / "frontend_web.js"), str(saida)],
                           env={**os.environ, "NODE_PATH": NODE_PATH}, timeout=180)
            for r in json.loads(saida.read_text()):
                rel.checar(r["descricao"], r["ok"], r["detalhe"])
    finally:
        servidor.terminate()
    if caminho:
        rel.gravar(RAIZ / caminho)
    print(f"\nFalhas: {rel.falhas}")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
