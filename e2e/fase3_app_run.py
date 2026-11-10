"""E2E da Fase 3: o app Flutter (build web) no Chromium contra as 3 agências reais.

Sobe as agências (uvicorn + RabbitMQ) e serve o build web do app na porta 5600.
Abre também um servidor de controle na porta 5999, que o roteiro do navegador
(e2e/fase3_app.js) chama para derrubar e religar agências no meio do teste. Assim
dá para fazer a tarefa 8.2 passo 4: derrubar a líder com o app aberto, sem tocar
em nada na tela.

Uso (de dentro de agencia/): .venv/bin/python ../e2e/fase3_app_run.py docs/sprint3/e2e/fase3-app.md
Pré-requisito: app_mobile/build/web gerado com
    flutter build web --release --no-web-resources-cdn --dart-define=E2E=true
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cluster import RAIZ, Cluster, Relatorio, esperar, url  # noqa: E402

NODE_PATH = "/opt/node-tools/node_modules"
PRINTS = RAIZ / "docs" / "sprint3" / "e2e" / "prints"


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E da Fase 3: app Flutter (web) com as agências reais")
    Cluster.limpar_logs()
    Cluster.limpar_filas()
    PRINTS.mkdir(parents=True, exist_ok=True)
    web = subprocess.Popen([sys.executable, "-m", "http.server", "5600"], cwd=RAIZ / "app_mobile" / "build" / "web",
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    saida = Path(tempfile.mkdtemp()) / "app.json"
    try:
        # Token curto (1 min) para o roteiro testar o 401 de token expirado no fim.
        with Cluster(env_extra={"TOKEN_USUARIO_MINUTOS": "1"}) as c:
            class Controle(BaseHTTPRequestHandler):
                def do_GET(self):  # /derrubar/2, /subir/2, /suspender/1, /retomar/1
                    acao, agencia = self.path.strip("/").split("/")
                    if acao not in ("derrubar", "subir", "suspender", "retomar"):
                        self.send_response(404)
                        self.end_headers()
                        return
                    getattr(c, acao)(int(agencia))
                    if acao == "subir":
                        esperar(lambda: httpx.get(f"{url(0)}/bully/lider").json()["liderAtual"] is not None,
                                timeout=15)
                    self.send_response(200)
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(b"ok")

                def log_message(self, *a):
                    pass

            controle = ThreadingHTTPServer(("127.0.0.1", 5999), Controle)
            threading.Thread(target=controle.serve_forever, daemon=True).start()
            for i in range(3):
                c.subir(i)
            esperar(lambda: all(httpx.get(f"{url(i)}/bully/lider").json()["liderAtual"] == 2 for i in range(3)),
                    timeout=15, descricao="eleição")
            tb = httpx.post(f"{url(1)}/auth/login", json={"usuario": "bruno", "senha": "senha-bruno"}).json()["token"]
            httpx.post(f"{url(1)}/contas", json={"id": 1, "saldoInicial": 0}, headers={"Authorization": f"Bearer {tb}"})
            try:
                subprocess.run(["node", str(RAIZ / "e2e" / "fase3_app.js"), str(saida), str(PRINTS)],
                               env={**os.environ, "NODE_PATH": NODE_PATH}, timeout=600)
            finally:
                controle.shutdown()
            for r in json.loads(saida.read_text()):
                if r.get("nota"):
                    rel.nota(r["descricao"])
                else:
                    rel.checar(r["descricao"], r["ok"], r["detalhe"])
            ta = httpx.post(f"{url(0)}/auth/login", json={"usuario": "ana", "senha": "senha-ana"}).json()["token"]
            h = {"Authorization": f"Bearer {ta}"}
            finais = {n: httpx.get(f"{url(0)}/contas/{n}", headers=h).json().get("saldo") for n in (0, 3)}
            # Os tokens deste teste duram 1 minuto: login de novo para conferir.
            tb = httpx.post(f"{url(1)}/auth/login", json={"usuario": "bruno", "senha": "senha-bruno"}).json()["token"]
            hb = {"Authorization": f"Bearer {tb}"}
            finais[1] = httpx.get(f"{url(1)}/contas/1", headers=hb).json().get("saldo")
            rel.checar("conciliação no backend: conta 0 = 100+25-20-5+10 (uma vez só) = 110; conta 3 = 20; "
                       "conta 1 (bruno) = 5", finais == {0: 110.0, 3: 20.0, 1: 5.0}, str(finais))
    finally:
        web.terminate()
    rel.nota(f"Prints da execução em {PRINTS.relative_to(RAIZ)} (Flutter web no Chromium; não são do Android).")
    if caminho:
        rel.gravar(RAIZ / caminho)
    print(f"\nFalhas: {rel.falhas}")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
