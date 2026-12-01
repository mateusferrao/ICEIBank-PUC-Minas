"""Injeção de falhas para os testes da Parte D (Sprint 4, seção 6.1).

Derruba a agência num ponto exato do protocolo 2PC, UMA única vez. Um arquivo
marcador no volume (DATA_DIR) impede que ela caia de novo toda vez que o Docker a
reinicia, o que viraria um laço de quedas.

Uso (PowerShell, com docker compose):
    docker compose down
    $env:FALHA_2PC_0 = "participante-apos-votar"
    docker compose up -d

Para repetir um cenário, apague o marcador:
    docker compose exec agencia-0 sh -c "rm -f /dados/falha-*"

A queda é `os._exit(1)`: o processo termina na hora, sem rodar finally nem o
shutdown do uvicorn (como uma queda de verdade), e com código 1, para o
`restart: on-failure` do compose reiniciar o container. Nos testes, `derrubar` é
trocado por uma função que lança QuedaInjetada.
"""
from __future__ import annotations

import os
import sys

from .armazenamento import diretorio_dados

PONTOS = (
    "participante-apos-votar",        # gravou a promessa (voto SIM), antes de responder
    "participante-antes-de-aplicar",  # recebeu a decisão, antes de aplicá-la
    "coordenador-antes-de-decidir",   # depois da fase 1, antes de gravar a decisão
    "coordenador-apos-decidir",       # gravou a decisão, antes de entregá-la
)


class QuedaInjetada(BaseException):
    """Usada só nos testes, no lugar do os._exit."""


def _derrubar_de_verdade() -> None:
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(1)


derrubar = _derrubar_de_verdade


def ponto_ativo(id_agencia: int) -> str:
    """O ponto de falha ligado para esta agência. Num container há uma agência só,
    e FALHA_2PC basta. Os testes com várias agências no mesmo processo trocam esta
    função para ligar o ponto em uma agência só."""
    return os.environ.get("FALHA_2PC", "")


def marcador(ponto: str, id_agencia: int) -> str:
    return os.path.join(diretorio_dados(), f"falha-2pc-agencia-{id_agencia}-{ponto}.consumida")


def falhar(ponto: str, id_agencia: int) -> None:
    if ponto_ativo(id_agencia) != ponto:
        return
    caminho = marcador(ponto, id_agencia)
    if os.path.exists(caminho):
        return
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as arquivo:
        from datetime import datetime, timezone
        arquivo.write(datetime.now(timezone.utc).isoformat())
        arquivo.flush()
        os.fsync(arquivo.fileno())
    print(f"[FALHA INJETADA] {ponto}: derrubando a agência {id_agencia} agora",
          file=sys.stderr, flush=True)
    derrubar()
