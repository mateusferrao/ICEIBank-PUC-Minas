#!/usr/bin/env bash
# Prepara (ou reergue) o ambiente de testes de ponta a ponta usado pela IA no
# container Linux da sessão. Pode rodar várias vezes seguidas: cada passo confere
# se já foi feito antes de repetir.
#
# Este script NÃO faz parte do projeto do aluno. No Windows o aluno usa o
# CloudAMQP, o Python dele e o Flutter instalado pelo site oficial. Ver
# docs/sprint3/AMBIENTE.md.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"

# 1. RabbitMQ local (Ubuntu noble 3.12.1). O container não tem systemd, então o
#    servidor é iniciado em background.
if ! command -v rabbitmq-server >/dev/null; then
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq rabbitmq-server
fi
rabbitmq-plugins enable --offline rabbitmq_management >/dev/null
if ! rabbitmqctl status >/dev/null 2>&1; then
  (setsid rabbitmq-server > /tmp/rabbitmq.out 2>&1 &)
  for _ in $(seq 1 30); do
    sleep 2
    rabbitmqctl await_startup >/dev/null 2>&1 && break
  done
  rabbitmqctl status >/dev/null 2>&1 || { echo "RabbitMQ não subiu (ver /tmp/rabbitmq.out)"; exit 1; }
fi
echo "RabbitMQ: $(rabbitmqctl version 2>/dev/null)"

# 2. PowerShell (repositório da Microsoft), para rodar os mesmos comandos
#    Invoke-RestMethod do roteiro e o demo-sprint3.ps1.
if ! command -v pwsh >/dev/null; then
  curl -fsSLo /tmp/pmp.deb https://packages.microsoft.com/config/ubuntu/24.04/packages-microsoft-prod.deb
  dpkg -i /tmp/pmp.deb >/dev/null
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq powershell
fi
echo "pwsh: $(pwsh -NoProfile -c '$PSVersionTable.PSVersion.ToString()')"

# 3. Python 3.11 (o mesmo do Dockerfile) com as dependências do backend.
if [ ! -x "$REPO/agencia/.venv/bin/python" ]; then
  /usr/bin/python3.11 -m venv "$REPO/agencia/.venv"
fi
"$REPO/agencia/.venv/bin/pip" install -q -r "$REPO/agencia/requirements.txt" \
  || echo "AVISO: pip install falhou (sem rede?); seguindo com o venv existente"
echo "Python: $("$REPO/agencia/.venv/bin/python" --version)"

# 4. Flutter SDK (stable). Baixado de storage.googleapis.com, com conferência
#    do sha256 publicado no releases_linux.json.
if [ ! -x /opt/flutter/bin/flutter ]; then
  mkdir -p /opt/dl
  meta=$(curl -fsS https://storage.googleapis.com/flutter_infra_release/releases/releases_linux.json | python3 -c "
import json,sys
d=json.load(sys.stdin); h=d['current_release']['stable']
r=[x for x in d['releases'] if x['hash']==h][0]
print(d['base_url']+'/'+r['archive'], r['sha256'])")
  url=${meta% *}; sha=${meta#* }
  curl -fL -C - --retry 5 -o /opt/dl/flutter.tar.xz "$url"
  echo "$sha  /opt/dl/flutter.tar.xz" | sha256sum -c -
  tar --no-same-owner -xJf /opt/dl/flutter.tar.xz -C /opt
  git config --global --add safe.directory /opt/flutter
  /opt/flutter/bin/flutter config --no-analytics >/dev/null
  /opt/flutter/bin/dart --disable-analytics >/dev/null
fi
echo "Flutter: $(/opt/flutter/bin/flutter --version --no-version-check 2>/dev/null | head -1)"

# 5. Tela virtual (Xvfb), usada nos prints e na gravação do vídeo.
#    Xvfb, xterm, ImageMagick, ffmpeg, Chromium e Playwright já vêm no container
#    da sessão; este script não os instala.
if [ ! -S /tmp/.X11-unix/X99 ]; then
  rm -f /tmp/.X99-lock
  (Xvfb :99 -screen 0 1600x900x24 > /tmp/xvfb.log 2>&1 &)
  sleep 1
fi
[ -S /tmp/.X11-unix/X99 ] && echo "Xvfb em :99" || echo "AVISO: Xvfb não subiu (ver /tmp/xvfb.log)"

echo "Ambiente pronto. Variáveis úteis:"
echo "  export PATH=/opt/flutter/bin:\$PATH DISPLAY=:99 TZ=America/Sao_Paulo POWERSHELL_TELEMETRY_OPTOUT=1"
echo "  export RABBITMQ_URL=amqp://guest:guest@localhost:5672/   # só nos scripts de E2E, nunca no .env"
