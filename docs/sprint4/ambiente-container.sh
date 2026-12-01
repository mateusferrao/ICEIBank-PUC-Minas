#!/usr/bin/env bash
# Prepara (ou reergue) o ambiente de validação do Sprint 4 usado pela IA no
# container Linux da sessão. Pode rodar várias vezes: cada passo confere se já
# foi feito.
#
# NÃO faz parte do projeto do aluno. No Windows o aluno usa o Docker Desktop, e
# o Dockerfile/docker-compose.yml do repositório funcionam sem nada disto. Este
# script existe porque aqui (1) o daemon do Docker não sobe sozinho e (2) toda
# saída para a internet passa por um proxy TLS com CA própria. Ver AMBIENTE.md.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
VALIDACAO="${VALIDACAO_DIR:-/tmp/iceibank-validacao}"
mkdir -p "$VALIDACAO"

# 1. Daemon do Docker (sem systemd). O dockerd herda HTTPS_PROXY para baixar
#    imagens pelo proxy da sessão.
if ! docker info >/dev/null 2>&1; then
  (setsid dockerd > "$VALIDACAO/dockerd.log" 2>&1 &)
  for _ in $(seq 1 30); do sleep 1; docker info >/dev/null 2>&1 && break; done
  docker info >/dev/null 2>&1 || { echo "dockerd não subiu (ver $VALIDACAO/dockerd.log)"; exit 1; }
fi
echo "Docker: $(docker version --format '{{.Server.Version}}')"

# 2. Imagem base python:3.11-slim que confia na CA do proxy. A original fica
#    guardada como iceibank-validacao/python-original:3.11-slim e a versão com
#    a CA recebe a tag python:3.11-slim, que o Dockerfile do aluno usa sem mudar.
if ! docker image inspect iceibank-validacao/python-ca:3.11-slim >/dev/null 2>&1; then
  docker pull -q python:3.11-slim
  docker tag python:3.11-slim iceibank-validacao/python-original:3.11-slim
  cp /root/.ccr/ca-bundle.crt "$VALIDACAO/bundle.crt"
  cp "$REPO/e2e/validacao/Dockerfile.python-ca" "$VALIDACAO/Dockerfile"
  docker build -q -t iceibank-validacao/python-ca:3.11-slim "$VALIDACAO" >/dev/null
fi
docker tag iceibank-validacao/python-ca:3.11-slim python:3.11-slim
cp /root/.ccr/ca-bundle.crt "$VALIDACAO/bundle.crt"

# 3. Encaminhador do bridge do Docker (172.17.0.1:3128) para o proxy local da
#    sessão: só o container do LocalStack usa, para ativar a licença em
#    api.localstack.cloud (o DNS externo não resolve fora do proxy).
PROXY_LOCAL="${HTTPS_PROXY#http://}"
if ! (echo > /dev/tcp/172.17.0.1/3128) 2>/dev/null; then
  (setsid socat TCP-LISTEN:3128,bind=172.17.0.1,fork,reuseaddr "TCP:${PROXY_LOCAL}" > "$VALIDACAO/socat.log" 2>&1 &)
  sleep 1
fi
echo "Encaminhador do proxy: 172.17.0.1:3128 -> ${PROXY_LOCAL}"

# 4. Imagens usadas na Parte F (LocalStack e runtimes das Lambdas).
for img in localstack/localstack:latest public.ecr.aws/lambda/nodejs:20 public.ecr.aws/lambda/python:3.12; do
  docker image inspect "$img" >/dev/null 2>&1 || docker pull -q "$img"
done

# 5. Python do backend (testes unitários e scripts fora dos containers).
if [ ! -x "$REPO/agencia/.venv/bin/python" ]; then
  /usr/bin/python3.11 -m venv "$REPO/agencia/.venv"
fi
"$REPO/agencia/.venv/bin/pip" install -q -r "$REPO/agencia/requirements.txt" || echo "AVISO: pip install falhou"

# 6. Xvfb para prints e vídeo (Fase 7).
if ! pgrep -x Xvfb >/dev/null; then
  (setsid Xvfb :99 -screen 0 1920x1080x24 > "$VALIDACAO/xvfb.log" 2>&1 &)
fi

echo "Pronto. Exporte: DISPLAY=:99 TZ=America/Sao_Paulo POWERSHELL_TELEMETRY_OPTOUT=1 PATH=/opt/flutter/bin:\$PATH"
