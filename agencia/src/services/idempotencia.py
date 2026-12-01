"""Respostas já dadas, por chave de idempotência (funcionalidade adicional do
Sprint 1).

A chave vem do cliente (cabeçalho Idempotency-Key) e vale para criar conta,
depositar, sacar e sincronizar. Um reenvio com a mesma chave e a mesma operação
devolve a resposta original, sem aplicar de novo; com outra operação, 422.

Desde o Sprint 4, os registros ficam no estado durável (`estado.idempotencia`) e
são gravados no mesmo `salvar()` da mudança de saldo: um reenvio depois de um
reinício também é reconhecido. As transferências não passam por aqui: nelas, a
chave vira o txId do 2PC (`coordenador.derivar_tx_id`), e o registro da
coordenação faz esse papel.
"""


import re

from fastapi import HTTPException

_CHAVE_VALIDA = re.compile(r"[A-Za-z0-9_-]{1,100}")


def validar_chave_cliente(chave: str | None) -> None:
    """A Idempotency-Key vem do cliente: só letras, números, '-' e '_', até 100
    caracteres (um UUID serve). Sem ':', o cliente não consegue montar uma chave
    que imite as internas, no formato "op:usuario:conta:chave"."""
    if chave is not None and not _CHAVE_VALIDA.fullmatch(chave):
        raise HTTPException(status_code=422, detail="Idempotency-Key inválida: use até 100 letras, números, '-' ou '_'.")


class Idempotencia:
    CONCLUIDA = "CONCLUIDA"

    def __init__(self, persistidos: dict[str, dict] | None = None) -> None:
        self._persistidos: dict[str, dict] = persistidos if persistidos is not None else {}

    def obter(self, chave: str) -> dict | None:
        return self._persistidos.get(chave)

    def concluir(self, chave: str, resposta: dict, impressao: tuple | list | None = None) -> None:
        """`impressao` identifica a operação (Sprint 3): um reenvio com a mesma
        chave e outra operação é recusado em vez de devolver a resposta errada.
        Guardada como lista, porque é assim que ela volta do JSON depois de um
        reinício. Quem chama grava o estado (`estado.salvar()`) em seguida."""
        self._persistidos[chave] = {"status": self.CONCLUIDA, "resposta": resposta,
                                    "impressao": list(impressao) if impressao is not None else None}
