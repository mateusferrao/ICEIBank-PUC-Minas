# Imagem de uma agência do ICEIBank (Sprint 4, seção 5.6). O mesmo código roda 3
# vezes (containers diferentes), identificado por AGENCIA_ID.
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY mesclar_logs.py historico_lideranca.py ./
ENV PYTHONPATH=/app

# Estado durável (contas, transações) e log de eventos ficam aqui. No
# docker-compose cada agência monta o seu volume nomeado nesta pasta, e é isso que
# faz o estado sobreviver quando o container é recriado.
ENV DATA_DIR=/dados
VOLUME /dados

# Sem buffer na saída: os eventos aparecem na hora no `docker compose logs`, e as
# últimas linhas não se perdem quando a agência cai de propósito (Parte D).
ENV PYTHONUNBUFFERED=1

# Cada agência escuta em PORTA_BASE + AGENCIA_ID (4000, 4001, 4002). Sem
# PORTA_BASE, vale 4000 + OFFSET, como no config.py.
EXPOSE 4000 4001 4002
CMD ["sh", "-c", "exec python -m uvicorn src.main:app --host 0.0.0.0 --port $(( ${PORTA_BASE:-$((4000 + ${OFFSET:-0}))} + ${AGENCIA_ID:-0} ))"]
