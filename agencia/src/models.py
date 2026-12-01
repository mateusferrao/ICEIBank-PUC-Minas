"""Schemas de entrada e saída (Pydantic) e a conversão de dinheiro.

A API fala em reais, do mesmo jeito que os exemplos do roteiro ({"valor": 25}),
mas por dentro tudo é guardado e somado em centavos (inteiro). Assim eu evito o
erro clássico de ponto flutuante em banco (0.1 + 0.2) sem mudar a interface que o
roteiro espera.
"""
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StrictInt, field_validator

from .config import NUMERO_AGENCIAS


def reais_para_centavos(valor: float) -> int:
    """Converte reais (float) para centavos (int), arredondando para 2 casas."""
    centavos = (Decimal(str(valor)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(centavos)


def centavos_para_reais(centavos: int) -> float:
    """Converte centavos (int) para reais (float com 2 casas)."""
    return float(Decimal(centavos) / 100)


# ---------------------------------------------------------------------------
# Entradas
# ---------------------------------------------------------------------------
# Valores em reais: finitos (sem inf/NaN, que antes davam erro 500 na conversão
# para centavos), com teto, e que não virem zero ao arredondar para centavos.
_VALOR_MAXIMO = 1_000_000_000.0


def _positivo_em_centavos(valor: float) -> float:
    if reais_para_centavos(valor) <= 0:
        raise ValueError("o valor precisa ser de pelo menos R$ 0,01")
    return valor


class CriarContaIn(BaseModel):
    id: int = Field(..., ge=0, description="Identificador da conta (define a agência por id % 3)")
    # Sprint 4: com tamanho máximo, porque o nome vai para o estado gravado em
    # disco a cada mudança (um nome gigante deixaria toda gravação lenta).
    nomeAluno: str | None = Field(None, max_length=100)
    saldoInicial: float = Field(0, ge=0, le=_VALOR_MAXIMO, allow_inf_nan=False, description="Saldo inicial em reais")


class ValorIn(BaseModel):
    valor: float = Field(..., gt=0, le=_VALOR_MAXIMO, allow_inf_nan=False, description="Valor da operação em reais")

    _centavos = field_validator("valor")(_positivo_em_centavos)


class TransferenciaIn(BaseModel):
    idOrigem: int = Field(..., ge=0)
    idDestino: int = Field(..., ge=0)
    valor: float = Field(..., gt=0, le=_VALOR_MAXIMO, allow_inf_nan=False, description="Valor da transferência em reais")

    _centavos = field_validator("valor")(_positivo_em_centavos)


class LoginIn(BaseModel):
    usuario: str
    senha: str


# ---------------------------------------------------------------------------
# Bully (Sprint 3): mensagens entre agências
# ---------------------------------------------------------------------------
# Um vetor do relógio vetorial: exatamente uma posição por agência, inteiros >= 0.
# StrictInt recusa "1", 1.0 e true. É a mesma validação que o consumidor de
# créditos faz na mensagem do RabbitMQ.
ContadorVetor = Annotated[StrictInt, Field(ge=0, le=10**12)]
Vetor = Annotated[list[ContadorVetor], Field(min_length=NUMERO_AGENCIAS, max_length=NUMERO_AGENCIAS)]
IdAgencia = Annotated[StrictInt, Field(ge=0, lt=NUMERO_AGENCIAS)]


class EleicaoIn(BaseModel):
    origemId: IdAgencia
    vetorEnvio: Vetor
    epoca: Annotated[StrictInt, Field(ge=0, le=10**9)] = 0


class CoordenadorIn(BaseModel):
    liderId: IdAgencia
    vetorEnvio: Vetor
    epoca: Annotated[StrictInt, Field(ge=0, le=10**9)] = 0


# ---------------------------------------------------------------------------
# Sincronização offline-first (Sprint 3, Parte E)
# ---------------------------------------------------------------------------
class SincronizarIn(BaseModel):
    """Operação que o app fez sem conexão e agora envia para a agência.

    `vetorConhecido` é o vetor da conta que o app tinha guardado quando leu a
    conta pela última vez. A agência só aplica se a conta não mudou desde então
    (decisão D21: o vetor comparado é o da conta). Transferência (D25) precisa de
    `idDestino`."""
    tipo: Literal["DEPOSITO", "SAQUE", "TRANSFERENCIA"]
    valor: float = Field(..., gt=0, le=_VALOR_MAXIMO, allow_inf_nan=False)
    vetorConhecido: Vetor
    idDestino: int | None = Field(None, ge=0)

    _centavos = field_validator("valor")(_positivo_em_centavos)


# ---------------------------------------------------------------------------
# 2PC (Sprint 4): mensagens internas entre agências
# ---------------------------------------------------------------------------
# txId: um UUID nas transações reais; letras, números, "-" e "_" para aceitar
# também os testes manuais do roteiro ("teste-1").
TxId = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,100}$")]


class OperacaoIn(BaseModel):
    tipo: Literal["DEBITO", "CREDITO"]
    idConta: Annotated[StrictInt, Field(ge=0)]
    valor: float = Field(..., gt=0, le=_VALOR_MAXIMO, allow_inf_nan=False)

    _centavos = field_validator("valor")(_positivo_em_centavos)


class PrepararIn(BaseModel):
    txId: TxId
    operacao: OperacaoIn
    coordenador: IdAgencia
    vetorEnvio: Vetor | None = None
    # Opcionais, mandados pela coordenadora no débito: o dono que pediu a
    # transferência (posse) e o vetor que o app conhecia (sincronização offline).
    usuario: Annotated[str, Field(max_length=50)] | None = None
    vetorEsperado: Vetor | None = None


class DecidirIn(BaseModel):
    txId: TxId
    decisao: Literal["COMMIT", "ABORT"]
    coordenador: IdAgencia | None = None
    vetorEnvio: Vetor | None = None
