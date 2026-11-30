"""Registro de eventos em arquivo .jsonl (Parte B).

Cada agência grava cada evento numa linha JSON (`eventos-<agencia>.jsonl`). Esses
arquivos são a base da linha do tempo unificada (mesclar_logs.py).

Cada evento guarda dois tempos:
- timestampVetorial: o relógio vetorial, usado para ordenar a linha do tempo e
  descobrir quais eventos são concorrentes;
- horaParede: o relógio físico da máquina, só para comparação. Ele nunca é usado
  para nenhuma decisão do sistema.
"""
import json
import os
import threading
from datetime import datetime, timezone

from .armazenamento import diretorio_dados


class RegistroEventos:
    """Sprint 4: o arquivo fica em DATA_DIR (no Docker, o volume /dados), junto do
    estado durável, para sobreviver quando o container é recriado."""

    def __init__(self, nome_agencia: str, pasta: str | None = None) -> None:
        self.nome_agencia = nome_agencia
        pasta = pasta or diretorio_dados()
        os.makedirs(pasta, exist_ok=True)
        self.caminho_arquivo = os.path.join(pasta, f"eventos-{nome_agencia}.jsonl")
        self._lock = threading.Lock()

    def registrar(self, tipo: str, timestamp_vetorial: list[int], detalhes: dict) -> dict:
        evento = {
            "agencia": self.nome_agencia,
            "tipo": tipo,
            "timestampVetorial": timestamp_vetorial,
            "horaParede": datetime.now(timezone.utc).isoformat(),
            "detalhes": detalhes,
        }
        linha = json.dumps(evento, ensure_ascii=False) + "\n"
        with self._lock:
            with open(self.caminho_arquivo, "a", encoding="utf-8") as arquivo:
                arquivo.write(linha)
        print(f"[Vetor {timestamp_vetorial}] {tipo} {detalhes}", flush=True)
        return evento

    def ler_eventos(self) -> list[dict]:
        """Lê todos os eventos já registrados por esta agência (o próprio .jsonl)."""
        if not os.path.exists(self.caminho_arquivo):
            return []
        eventos: list[dict] = []
        with open(self.caminho_arquivo, encoding="utf-8") as arquivo:
            for linha in arquivo:
                linha = linha.strip()
                if not linha:
                    continue
                try:
                    eventos.append(json.loads(linha))
                except json.JSONDecodeError:
                    # Linha cortada por uma queda no meio da escrita (o log não é
                    # gravado de forma atômica). Ignora em vez de impedir a subida.
                    print(f"[{self.nome_agencia}] linha do log ignorada (incompleta): {linha[:80]!r}", flush=True)
        return eventos
