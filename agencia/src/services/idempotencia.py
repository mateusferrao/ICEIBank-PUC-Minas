"""Guarda o estado das transferências por chave de idempotência (funcionalidade
adicional).

A chave vem do cliente. Cada agência tem o seu registro em memória:
- na agência de origem, evita aplicar o débito duas vezes se a requisição for
  reenviada;
- na agência de destino, evita aplicar o crédito remoto duas vezes se a chamada
  entre agências for repetida por causa de um retry de rede.

Estados possíveis:
- EM_ANDAMENTO: a operação está sendo processada (uma cópia concorrente recebe 409).
- CONCLUIDA: terminou bem, e um reenvio devolve a resposta guardada.
- FALHOU: o crédito remoto falhou (a falha conhecida). Um reenvio não debita de
  novo, só tenta o crédito outra vez.
"""


import re

from fastapi import HTTPException

_CHAVE_VALIDA = re.compile(r"[A-Za-z0-9_-]{1,100}")


def validar_chave_cliente(chave: str | None) -> None:
    """A Idempotency-Key vem do cliente (Sprint 3, revisão): só letras, números,
    '-' e '_', até 100 caracteres (um UUID serve). Sem ':', o cliente não consegue
    montar uma chave que imite as internas ("op:...", "tr:...", "credito:...")."""
    if chave is not None and not _CHAVE_VALIDA.fullmatch(chave):
        raise HTTPException(status_code=422, detail="Idempotency-Key inválida: use até 100 letras, números, '-' ou '_'.")


class Idempotencia:
    EM_ANDAMENTO = "EM_ANDAMENTO"
    CONCLUIDA = "CONCLUIDA"
    FALHOU = "FALHOU"

    def __init__(self) -> None:
        self._registros: dict[str, dict] = {}

    def obter(self, chave: str) -> dict | None:
        return self._registros.get(chave)

    def marcar_em_andamento(self, chave: str, contexto: dict | None = None) -> None:
        self._registros[chave] = {"status": self.EM_ANDAMENTO, "contexto": contexto}

    def concluir(self, chave: str, resposta: dict, impressao: tuple | None = None) -> None:
        """`impressao` identifica a operação (Sprint 3): um reenvio com a mesma
        chave e outra operação é recusado em vez de devolver a resposta errada."""
        self._registros[chave] = {"status": self.CONCLUIDA, "resposta": resposta, "impressao": impressao}

    def falhar(self, chave: str, contexto: dict) -> None:
        self._registros[chave] = {"status": self.FALHOU, "contexto": contexto}

    def remover(self, chave: str) -> None:
        self._registros.pop(chave, None)
