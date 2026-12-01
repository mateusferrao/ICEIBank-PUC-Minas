"""Repositório de contas.

Sprint 4: as contas deixam de viver só na memória. O repositório agora é uma
visão sobre `estado.contas` (o dicionário do EstadoDuravel, gravado em disco).
Os controllers continuam sem saber como as contas são guardadas, que era a ideia
desde o Sprint 1. Quem muda uma conta chama `estado.salvar()` depois.

Uma conta é um dict: {"id", "nomeAluno", "dono", "saldo_centavos",
"reservado_centavos", "vetor"}. `reservado_centavos` (Sprint 4) é o dinheiro
travado por transferências 2PC que ainda não terminaram.
"""


class ContaRepository:
    def __init__(self, contas: dict[int, dict] | None = None) -> None:
        self._contas: dict[int, dict] = contas if contas is not None else {}

    def existe(self, id_conta: int) -> bool:
        return id_conta in self._contas

    def obter(self, id_conta: int) -> dict | None:
        return self._contas.get(id_conta)

    def salvar(self, conta: dict) -> dict:
        self._contas[conta["id"]] = conta
        return conta

    def todas(self) -> list[dict]:
        return list(self._contas.values())

    def quantidade(self) -> int:
        return len(self._contas)


def saldo_disponivel_centavos(conta: dict) -> int:
    """Saldo que pode ser gasto agora (seção 5.3): o saldo menos o que está
    reservado por transações distribuídas que ainda não terminaram."""
    return conta["saldo_centavos"] - conta.get("reservado_centavos", 0)
