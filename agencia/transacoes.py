"""Estado das transações 2PC em cada agência (Sprint 4, Parte E, seção 9.1).

Equivalente em Python do `transacoes.js` do roteiro (o backend deste projeto é
Python desde o Sprint 1). Consulta GET /2pc/transacoes nas 3 agências, com o
x-token-interno, e mostra o que cada uma conhece como coordenadora e como
participante, e em que estado está.

Uso (PowerShell, na pasta agencia/, com as agências no ar em localhost e o
venv do projeto, que tem httpx e python-dotenv):
    $env:TOKEN_INTERNO = ((Get-Content ..\\.env | Where-Object { $_ -like 'TOKEN_INTERNO=*' }) -split '=', 2)[1]
    .venv\\Scripts\\python transacoes.py      # Windows (no Linux: .venv/bin/python)

Sem a variável, o script também procura o TOKEN_INTERNO no .env da raiz.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from src import config  # noqa: E402


def _reais(valor) -> str:
    return f"{valor:.2f}" if isinstance(valor, (int, float)) else str(valor)


_OPERACAO = {"DEBITO": "débito", "CREDITO": "crédito"}


def _voto(p: dict) -> str:
    """'débito@ag0=SIM', 'crédito@ag1=sem resposta', ... e se ainda falta a confirmação."""
    op = _OPERACAO.get((p.get("operacao") or {}).get("tipo"), "?")
    voto = p.get("voto")
    if voto is None:
        texto = "não registrado"  # a coordenadora caiu antes de gravar os votos (aborto presumido)
    elif voto == "NAO" and p.get("codigo") == "NAO_RESPONDEU":
        texto = "sem resposta"
    elif voto == "NAO" and p.get("codigo"):
        texto = f"NAO ({p['codigo']})"
    else:
        texto = voto
    falta = "" if p.get("confirmou") else " (ainda não confirmou a decisão)"
    return f"{op}@ag{p['agencia']}={texto}{falta}"


def mostrar(agencia: dict) -> list[str]:
    linhas = [f"\n=== Agência {agencia['id']} ({agencia['url']}) ==="]
    try:
        r = httpx.get(f"{agencia['url']}/2pc/transacoes", headers={"x-token-interno": config.token_interno()},
                      timeout=2.0)
    except httpx.HTTPError:
        return linhas + ["  fora do ar"]
    if r.status_code != 200:
        return linhas + [f"  resposta {r.status_code} (token interno correto?)"]
    try:
        dados = r.json()
    except ValueError:
        return linhas + ["  resposta inválida (não é JSON)"]
    if not isinstance(dados, dict):
        return linhas + ["  resposta inválida (o JSON não é um objeto)"]
    try:
        linhas += _detalhar(dados)
    except (AttributeError, KeyError, TypeError) as erro:  # um registro sem os campos esperados
        linhas.append(f"  resposta inesperada ({type(erro).__name__}: {erro}); as outras agências continuam")
    return linhas


def _id(registro: dict) -> str:
    return str(registro.get("txId", "?"))[:8]


def _detalhar(dados: dict) -> list[str]:
    linhas = []
    for c in dados.get("coordenacoes", []):
        cabeca = (f"  [coordenador]  {_id(c)}  {c.get('idOrigem')} -> {c.get('idDestino')} "
                  f"valor {_reais(c.get('valor'))}  ")
        if c.get("coordenadaPor") is not None:
            # Registro de uma agência que recebeu o txId depois (nova líder) e o
            # entregou à dona: ela não decide nem aplica nada desta transação.
            linhas.append(cabeca.replace("[coordenador] ", "[repassada]   ", 1)
                          + f"coordenada pela agência {c['coordenadaPor']} (só ela decide o resultado)")
            continue
        votos = "  ".join(_voto(p) for p in c.get("participantes", []))
        linhas.append(cabeca + f"estado={c.get('estado')}  decisao={c.get('decisao') or '-'}  votos: {votos}")
    for p in dados.get("participacoes", []):
        op = p.get("operacao") or {}
        if p.get("estado") == "LAPIDE":
            linhas.append(f"  [participante] {_id(p)}  (lápide: ABORT recebido sem ter votado)")
            continue
        motivo = f"  motivo: {p['motivo']}" if p.get("estado") == "ABORTADO" and p.get("motivo") else ""
        linhas.append(f"  [participante] {_id(p)}  {op.get('tipo')} conta {op.get('idConta')} "
                      f"valor {_reais(op.get('valor'))}  estado={p.get('estado')}  coordenador={p.get('coordenador')}{motivo}")
    pendentes = dados.get("outbox", [])
    if pendentes:
        # Funcionalidade adicional: comprovantes que a coordenadora ainda não
        # conseguiu entregar ao SNS (ela continua tentando).
        linhas.append(f"  [outbox] {len(pendentes)} evento(s) de comprovante pendente(s):")
        for e in pendentes:
            ev = e.get("evento") or {}
            linhas.append(f"    {_id(e)}  {ev.get('resultado')}  tentativas={e.get('tentativas', 0)}")
    if not dados.get("coordenacoes") and not dados.get("participacoes"):
        linhas.append("  (nenhuma transação)")
    return linhas


def main() -> None:
    if not config.token_interno():
        print("Defina TOKEN_INTERNO (variável de ambiente ou .env da raiz).")
        sys.exit(1)
    for agencia in config.AGENCIAS:
        print("\n".join(mostrar(agencia)))


if __name__ == "__main__":
    main()
