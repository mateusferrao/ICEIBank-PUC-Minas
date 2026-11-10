"""Gera as evidências oficiais do Sprint 3 e o vídeo, numa sessão gravada só.

Tudo roda num X virtual (Xvfb :99, 1920x1080) e o vídeo é uma gravação contínua da
tela (ffmpeg x11grab), sem cortes nem montagem. Um terminal de legenda, no canto,
mostra o passo atual.

1. agencia/demo-sprint3.ps1 -CapturarPrints num xterm: os prints de terminal
   (eleicao-inicial, conflito-sincronizacao, failover, funcionalidade-adicional-terminal,
   historico-lideranca), com as 3 janelas de agência ao lado.
2. App (Flutter web, Chromium com janela) à esquerda e um terminal com Get-Date e o
   /bully/lider das 3 agências à direita: app-lider-atual, app-offline,
   app-sincronizacao, app-failover, funcionalidade-adicional.

Uso (de dentro de agencia/): .venv/bin/python ../e2e/gravar_evidencias.py
Pré-requisitos: Xvfb, xterm, ImageMagick (import), ffmpeg, pwsh, RabbitMQ local e
app_mobile/build/web (flutter build web --release --no-web-resources-cdn --dart-define=E2E=true).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cluster import AGENCIA, RAIZ, Cluster, esperar, url  # noqa: E402

EVID = RAIZ / "evidencias" / "sprint3"
LEGENDA = Path("/tmp/iceibank-legenda.txt")
DISPLAY = ":99"
os.environ["TZ"] = "America/Sao_Paulo"
time.tzset()
ENV_X = {**os.environ, "DISPLAY": DISPLAY, "TZ": "America/Sao_Paulo"}
# xterm precisa de um locale UTF-8 que exista (C.UTF-8); o pwsh usa pt-BR nas datas.
ENV_XTERM = {**ENV_X, "LC_ALL": "C.UTF-8"}
PWSH_PT = "env -u LC_ALL LANG=pt_BR.UTF-8 pwsh -NoProfile"


def legenda(texto: str) -> None:
    with LEGENDA.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')}  {texto}\n")
    print(texto)


def xterm(titulo: str, geometria: str, comando: str, fs: int = 10, **kw) -> subprocess.Popen:
    return subprocess.Popen(["xterm", "-u8", "-T", titulo, "-geometry", geometria, "-fa", "Monospace", "-fs", str(fs),
                             "-bg", kw.get("bg", "black"), "-fg", kw.get("fg", "white"), "-e", "bash", "-c", comando],
                            env=ENV_XTERM, cwd=AGENCIA)


def main() -> int:
    if subprocess.run(["pgrep", "-f", f"Xvfb {DISPLAY}"], capture_output=True).returncode != 0:
        subprocess.Popen(["Xvfb", DISPLAY, "-screen", "0", "1920x1080x24"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        time.sleep(1)
    shutil.rmtree(EVID, ignore_errors=True)
    EVID.mkdir(parents=True)
    LEGENDA.write_text("", encoding="utf-8")
    cap = xterm("Legenda", "92x9+985+862", f"tail -f {LEGENDA}", fs=11, bg="#1b3a5c")
    video = EVID / "video-sprint3.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-video_size", "1920x1080",
                           "-framerate", "8", "-i", DISPLAY, "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "30", "-pix_fmt", "yuv420p", str(video)],
                          stdin=subprocess.PIPE, env=ENV_X)
    web = None
    try:
        legenda("ICEIBank - Sprint 3: Bully, heartbeat, offline-first e renúncia da líder (gravação real)")
        legenda("Parte 1: demo-sprint3.ps1 no PowerShell 7 (Linux), 3 agências em janelas à direita")
        fim = Path("/tmp/iceibank-demo.fim")
        fim.unlink(missing_ok=True)
        demo = xterm("Demo Sprint 3", "118x62+0+0",
                     f"{PWSH_PT} -File ./demo-sprint3.ps1 -CapturarPrints -SegurarSegundos 6; echo $? > {fim}; sleep 3")
        demo.wait(timeout=600)
        legenda(f"Parte 1 terminou (código {fim.read_text().strip() if fim.exists() else '?'}).")

        legenda("Parte 2: app Flutter (web, Chromium) à esquerda; terminal com Get-Date e /bully/lider à direita")
        Cluster.limpar_logs()
        Cluster.limpar_filas()
        web = subprocess.Popen([sys.executable, "-m", "http.server", "5600"], cwd=RAIZ / "app_mobile" / "build" / "web",
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with Cluster() as c:
            class Controle(BaseHTTPRequestHandler):
                def do_GET(self):
                    acao, agencia = self.path.strip("/").split("/")
                    getattr(c, acao)(int(agencia))
                    self.send_response(200)
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()

                def log_message(self, *a):
                    pass

            controle = ThreadingHTTPServer(("127.0.0.1", 5999), Controle)
            threading.Thread(target=controle.serve_forever, daemon=True).start()
            for i in range(3):
                c.subir(i)
            esperar(lambda: all(httpx.get(f"{url(i)}/bully/lider").json()["liderAtual"] == 2 for i in range(3)),
                    timeout=20, descricao="eleição")
            painel = xterm("Terminal", "92x40+520+0", f"{PWSH_PT} -File ../e2e/painel_terminal.ps1", fs=12)
            try:
                r = subprocess.run(["node", str(RAIZ / "e2e" / "evidencias_app.js"), str(EVID), str(LEGENDA)],
                                   env={**ENV_X, "NODE_PATH": "/opt/node-tools/node_modules"}, timeout=400)
            finally:
                painel.terminate()
                controle.shutdown()
                controle.server_close()
        legenda("Fim da gravação.")
        time.sleep(2)
        return r.returncode
    finally:
        if web:
            web.terminate()
        ff.communicate(b"q", timeout=60)
        cap.terminate()
        print(f"vídeo: {video} ({video.stat().st_size / 1e6:.1f} MB)" if video.exists() else "sem vídeo")
        print(sorted(p.name for p in EVID.iterdir()))


if __name__ == "__main__":
    sys.exit(main())
