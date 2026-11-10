"""E2E da Fase 4: o modo offline-first do app (build web) contra as 3 agências reais.

Igual ao runner da Fase 3, com o roteiro e2e/fase4_offline.js e uma ação de controle
a mais: /por-fora/<conta>/<valor> deposita na conta pela API, "por outro caminho"
(tarefa 10.2 passo 5).

Fase 3 (base):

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


def _rodar(rel: Relatorio, modo: str, env: dict, esperado: float, conta_texto: str, saida: Path) -> None:
    Cluster.limpar_logs()
    Cluster.limpar_filas()
    with Cluster(env_extra=env) as c:
        class Controle(BaseHTTPRequestHandler):
            def do_GET(self):  # /derrubar/2, /subir/2, /suspender/1, /retomar/1, /por-fora/0/50
                partes = self.path.strip("/").split("/")
                if partes[0] == "por-fora":
                    t = httpx.post(f"{url(0)}/auth/login", json={"usuario": "ana", "senha": "senha-ana"}).json()["token"]
                    conta, valor = int(partes[1]), float(partes[2])
                    httpx.post(f"http://localhost:{4000 + conta % 3}/contas/{conta}/depositar", json={"valor": valor},
                               headers={"Authorization": f"Bearer {t}"})
                    self.send_response(200)
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(b"ok")
                    return
                acao, agencia = partes
                if acao not in ("derrubar", "subir", "suspender", "retomar"):
                    self.send_response(404)
                    self.end_headers()
                    return
                getattr(c, acao)(int(agencia))
                if acao == "subir":
                    esperar(lambda: httpx.get(f"{url(0)}/bully/lider").json()["liderAtual"] is not None, timeout=15)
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
        try:
            subprocess.run(["node", str(RAIZ / "e2e" / "fase4_offline.js"), str(saida), str(PRINTS), modo],
                           env={**os.environ, "NODE_PATH": NODE_PATH}, timeout=600)
        finally:
            controle.shutdown()
            controle.server_close()
        for r in json.loads(saida.read_text()):
            if r.get("nota"):
                rel.nota(r["descricao"])
            else:
                rel.checar(r["descricao"], r["ok"], r["detalhe"])
        ta = httpx.post(f"{url(0)}/auth/login", json={"usuario": "ana", "senha": "senha-ana"}).json()["token"]
        final = httpx.get(f"{url(0)}/contas/0", headers={"Authorization": f"Bearer {ta}"}).json().get("saldo")
        rel.checar(f"conciliação no backend ({modo}): conta 0 = {conta_texto} = {esperado}", final == esperado, str(final))


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E da Fase 4: app Flutter offline-first (web) com as agências reais")
    PRINTS.mkdir(parents=True, exist_ok=True)
    web = subprocess.Popen([sys.executable, "-m", "http.server", "5600"], cwd=RAIZ / "app_mobile" / "build" / "web",
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    saida = Path(tempfile.mkdtemp()) / "app.json"
    try:
        # Dois clusters: os cenários principais com o token normal, e o do token que
        # expira (401 com pendência na fila) num cluster com token de 1 minuto. Com um
        # só cluster de token curto, o token venceria no meio dos outros cenários.
        for modo, env, esperado, conta_texto in (
            ("principal", {}, round(100 + 25 + 10 - 5 + 50 + 10 + 0.01 + 1 + 2, 2),
             "100+25 (offline) +10-5 (encadeadas) +10+50 (conflito reaplicado + 50 por fora) +0,01 (por fora) "
             "+1 (agência parada) +2 (reload); o depósito descartado (7) não entrou"),
            ("token", {"TOKEN_USUARIO_MINUTOS": "1"}, 103.0, "100 + 3 (feito antes do token expirar, enviado depois do login)"),
        ):
            rel.nota(f"Cluster '{modo}'" + (" (token de usuário de 1 minuto)" if env else " (token normal)") + ":")
            _rodar(rel, modo, env, esperado, conta_texto, saida)
    finally:
        web.terminate()
    rel.nota(f"Prints da execução em {PRINTS.relative_to(RAIZ)} (Flutter web no Chromium; não são do Android).")
    if caminho:
        rel.gravar(RAIZ / caminho)
    print(f"\nFalhas: {rel.falhas}")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
