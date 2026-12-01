"""Estado das transações 2PC em cada agência (Sprint 4, Parte E, seção 9.1).

Equivalente em Python do `transacoes.js` do roteiro (o backend deste projeto é
Python desde o Sprint 1). Consulta GET /2pc/transacoes nas 3 agências, com o
x-token-interno, e mostra o que cada uma conhece como coordenadora e como
participante, e em que estado está.

Uso (PowerShell, na pasta agencia/, com as agências no ar em localhost):
    $env:TOKEN_INTERNO = ((Get-Content ..\\.env | Where-Object { $_ -like 'TOKEN_INTERNO=*' }) -split '=', 2)[1]
    python transacoes.py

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


def mostrar(agencia: dict) -> list[str]:
    linhas = [f"\n=== Agência {agencia['id']} ({agencia['url']}) ==="]
    try:
        r = httpx.get(f"{agencia['url']}/2pc/transacoes", headers={"x-token-interno": config.token_interno()},
                      timeout=2.0)
    except httpx.HTTPError:
        return linhas + ["  fora do ar"]
    if r.status_code != 200:
        return linhas + [f"  resposta {r.status_code} (token interno correto?)"]
    dados = r.json()
    for c in dados.get("coordenacoes", []):
        votos = " ".join(f"ag{p['agencia']}:{p['operacao']['tipo'][0]}={p.get('voto') or '-'}"
                         + ("" if p.get("confirmou") else "(nao confirmou)") for p in c.get("participantes", []))
        extra = f"  coordenada por {c['coordenadaPor']}" if c.get("coordenadaPor") is not None else ""
        linhas.append(f"  [coordenador]  {c['txId'][:8]}  {c.get('idOrigem')} -> {c.get('idDestino')} "
                      f"valor {_reais(c.get('valor'))}  estado={c['estado']}  decisao={c.get('decisao')}  {votos}{extra}")
    for p in dados.get("participacoes", []):
        op = p.get("operacao") or {}
        if p.get("estado") == "LAPIDE":
            linhas.append(f"  [participante] {p['txId'][:8]}  (lápide: ABORT chegou antes do voto)")
            continue
        motivo = f"  motivo: {p['motivo']}" if p.get("estado") == "ABORTADO" and p.get("motivo") else ""
        linhas.append(f"  [participante] {p['txId'][:8]}  {op.get('tipo')} conta {op.get('idConta')} "
                      f"valor {_reais(op.get('valor'))}  estado={p['estado']}  coordenador={p.get('coordenador')}{motivo}")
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
