"""Grava o vídeo do Sprint 4 (evidencias/sprint4/video-sprint4.mp4): uma gravação
contínua da tela (ffmpeg x11grab), sem cortes nem montagem, do
agencia/demo-sprint4.ps1 rodando de verdade.

Tela (Xvfb :99, 1920x1080):
- à esquerda, o PowerShell 7 com o demo (-SemPausa);
- à direita, em cima, os logs das agências (2PC_, NUVEM_, FALHA, Bully);
- à direita, embaixo, a legenda: o título e o passo atual, que o próprio demo
  escreve (variável DEMO_LEGENDA).

Neste ambiente de validação, o LocalStack precisa do proxy e da CA do container
(e2e/validacao/compose.nuvem.yml). O override entra pela variável COMPOSE_FILE,
que o `docker compose` lê sozinho: os comandos na tela continuam os do roteiro.

Uso (da raiz do repositório):
    agencia/.venv/bin/python e2e/gravar_video_s4.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
EVID = RAIZ / "evidencias" / "sprint4"
DISPLAY = ":99"
LEGENDA = Path("/tmp/iceibank-legenda-s4.txt")
FIM = Path("/tmp/iceibank-demo-s4.fim")
TEMPOS = Path("/tmp/iceibank-legenda-s4-tempos.txt")  # "m:ss texto": base da tabela do VIDEO.md
ENV_X = {**{k: v for k, v in os.environ.items() if k not in ("TOKEN_INTERNO", "SNS_TOPIC_ARN", "OUTBOX")},
         "DISPLAY": DISPLAY, "TZ": "America/Sao_Paulo", "LC_ALL": "C.UTF-8", "POWERSHELL_TELEMETRY_OPTOUT": "1",
         "COMPOSE_FILE": "docker-compose.yml:e2e/validacao/compose.nuvem.yml", "DEMO_LEGENDA": str(LEGENDA)}


def legenda(texto: str) -> None:
    with LEGENDA.open("a", encoding="utf-8") as f:
        f.write(texto + "\n")
    print(texto, flush=True)


def anotar_tempos(inicio: float, parar: threading.Event) -> None:
    """Anota em TEMPOS o instante do vídeo em que cada linha nova da legenda apareceu."""
    lidas = 0
    with TEMPOS.open("w", encoding="utf-8") as saida:
        while not parar.is_set():
            linhas = LEGENDA.read_text(encoding="utf-8").splitlines()
            for linha in linhas[lidas:]:
                t = int(time.monotonic() - inicio)
                saida.write(f"{t // 60}:{t % 60:02d} {linha}\n")
                saida.flush()
            lidas = len(linhas)
            time.sleep(0.5)


def xterm(titulo: str, geometria: str, comando: str, fs: int = 10, bg: str = "#0c0c0c",
          cwd: Path = RAIZ) -> subprocess.Popen:
    return subprocess.Popen(["xterm", "-u8", "-T", titulo, "-geometry", geometria, "-fa", "DejaVu Sans Mono",
                             "-fs", str(fs), "-bg", bg, "-fg", "#e8e8e8", "-e", "bash", "-c", comando],
                            env=ENV_X, cwd=cwd)


def main() -> int:
    EVID.mkdir(parents=True, exist_ok=True)
    LEGENDA.write_text("", encoding="utf-8")
    FIM.unlink(missing_ok=True)
    video = EVID / "video-sprint4.mp4"
    janelas = [xterm("Legenda", "100x11+1095+800", f"tail -n 9 -F {LEGENDA}", fs=11, bg="#1b3a5c")]
    # Os containers são recriados durante o demo: o laço reconecta o `logs -f`.
    filtro = "2PC_DECISAO|2PC_ABORTO|2PC_BLOQUEADA|2PC_RESOLVIDA|_APLICADO|NUVEM_|FALHA INJETADA|BULLY_NOVO_LIDER|nuvem:"
    janelas.append(xterm("docker compose logs -f", "100x50+1095+0",
                         f"while true; do docker compose logs -f --no-color --tail 0 agencia-0 agencia-1 agencia-2 "
                         f"2>/dev/null | grep --line-buffered -E '{filtro}'; sleep 1; done", fs=9))
    time.sleep(1.5)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-video_size", "1920x1080",
                           "-framerate", "8", "-i", DISPLAY, "-c:v", "libx264", "-preset", "veryfast", "-crf", "30",
                           "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE, env=ENV_X)
    parar = threading.Event()
    threading.Thread(target=anotar_tempos, args=(time.monotonic(), parar), daemon=True).start()
    try:
        legenda("ICEIBank - Sprint 4: 2PC, containers e nuvem local (gravação real, sem cortes)")
        legenda("agencia/demo-sprint4.ps1 no PowerShell 7 (Linux), 3 agências + LocalStack em docker compose")
        demo = xterm("Windows PowerShell", "132x66+0+0",
                     f"env -u LC_ALL LANG=pt_BR.UTF-8 pwsh -NoProfile -File ./demo-sprint4.ps1 -SemPausa; "
                     f"echo $? > {FIM}; sleep 5", cwd=RAIZ / "agencia")
        demo.wait(timeout=3600)
        codigo = FIM.read_text().strip() if FIM.exists() else "?"
        legenda(f"Fim do demo (código de saída {codigo}).")
        time.sleep(4)
    finally:
        time.sleep(1)
        parar.set()
        try:
            ff.communicate(input=b"q", timeout=60)
        except subprocess.TimeoutExpired:
            ff.kill()
        for j in janelas:
            j.terminate()
        subprocess.run(["pkill", "-f", "docker compose logs -f --no-color --tail 0"], capture_output=True)
    duracao = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                              str(video)], capture_output=True, text=True).stdout.strip()
    print(f"vídeo: {video} ({video.stat().st_size / 1e6:.1f} MB, {duracao} s); demo saiu com {codigo}; tempos: {TEMPOS}")
    return 0 if codigo == "0" else 1


if __name__ == "__main__":
    sys.exit(main())
