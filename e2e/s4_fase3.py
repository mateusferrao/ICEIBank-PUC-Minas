"""E2E da Fase 3 do Sprint 4 (Parte C): coordenador, nova transferência pelo 2PC
e recuperação, com as 3 agências em docker compose.

Uso (da raiz do repositório):
    agencia/.venv/bin/python e2e/s4_fase3.py docs/sprint4/e2e/fase3-parte-c.md
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

import httpx

from compose import (RAIZ, Relatorio, compose, esperar, esperar_lider, esperar_no_ar, eventos, interno, login,
                     pwsh, subir_do_zero, tipos, url)

TAREFA_73 = r'''
Get-Date
$login = Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}'
$auth = @{ Authorization = "Bearer $($login.token)" }
Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body '{"idOrigem":0,"idDestino":1,"valor":100}' | Format-List
Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Method Get -Headers $auth | Format-List
$login1 = Invoke-RestMethod -Uri "http://localhost:4001/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}'
Invoke-RestMethod -Uri "http://localhost:4001/contas/1" -Method Get -Headers @{ Authorization = "Bearer $($login1.token)" } | Format-List
try { Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body '{"idOrigem":0,"idDestino":1,"valor":5000}' }
catch { "Status: " + [int]$_.Exception.Response.StatusCode; $_.ErrorDetails.Message }
try { Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body '{"idOrigem":0,"idDestino":99,"valor":30}' }
catch { "Status: " + [int]$_.Exception.Response.StatusCode; $_.ErrorDetails.Message }
Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Method Get -Headers $auth | Format-List
'''

CONTAS = {0: 1000.0, 1: 500.0, 3: 0.0, 4: 200.0}  # dono: ana (0, 1, 3) e bruno (4)


def dono(c: int) -> str:
    return "bruno" if c == 4 else "ana"


def conta(c: int) -> dict:
    return httpx.get(f"{url(c % 3)}/contas/{c}", headers=login(c % 3, dono(c)), timeout=5).json()


def saldos() -> dict:
    return {c: conta(c)["saldo"] for c in CONTAS}


def reservas() -> float:
    return sum(conta(c)["reservado"] for c in CONTAS)


def soma() -> float:
    return round(sum(saldos().values()), 2)


def transferir(entrada: int, origem: int, destino: int, valor: float, usuario: str = "ana",
               chave: str | None = None) -> httpx.Response:
    h = {**login(entrada, usuario), **({"Idempotency-Key": chave} if chave else {})}
    return httpx.post(f"{url(entrada)}/transferencias", json={"idOrigem": origem, "idDestino": destino,
                                                               "valor": valor}, headers=h, timeout=30)


def transacoes(i: int) -> dict:
    return httpx.get(f"{url(i)}/2pc/transacoes", headers=interno(), timeout=5).json()


def roteiro(rel: Relatorio) -> None:
    subir_do_zero()
    rel.checar("3 agências no ar (imagem reconstruída sem aio-pika) e Bully na líder 2", esperar_lider(2))
    for c, s in CONTAS.items():
        r = httpx.post(f"{url(c % 3)}/contas", json={"id": c, "saldoInicial": s}, headers=login(c % 3, dono(c)))
        assert r.status_code == 201, r.text
    total = soma()
    rel.nota(f"saldos iniciais {saldos()} (soma {total})")

    # --- tarefa 7.3 no PowerShell ----------------------------------------------------
    inicio_logs = time.strftime("%Y-%m-%dT%H:%M:%S")
    tela = pwsh(TAREFA_73)
    rel.anexar("Tarefa 7.3 no PowerShell (entrada pela agência 0, que não é a líder)", tela)
    rel.checar("7.3-2/3: transferência 0->1 de 100 pela agência 0: COMMIT; conta 0 = 900 e conta 1 = 600",
               (conta(0)["saldo"], conta(1)["saldo"]) == (900.0, 600.0) and "resultado              : COMMIT" in tela,
               str(saldos()))
    rel.checar("7.3-4: saldo insuficiente: 422 com ABORT e o motivo, sem mudar saldos",
               "Status: 422" in tela and "Saldo insuficiente" in tela and conta(0)["saldo"] == 900.0)
    rel.checar("7.3-5: destino 99 inexistente (pela agência 0, como no roteiro): 422 ABORT CONTA_INEXISTENTE "
               "e o débito não ficou",
               "CONTA_INEXISTENTE" in tela and conta(0)["saldo"] == 900.0 and conta(0)["reservado"] == 0.0)
    logs = compose("logs", "--no-color", "--since", inicio_logs, checar=False)
    fases = [t for t in ("2PC_INICIO", "2PC_PREPARAR_ENVIADO", "2PC_VOTO_SIM", "2PC_DECISAO_COMMIT",
                         "2PC_DECISAO_ENVIADA", "2PC_COMMIT_APLICADO", "2PC_CONCLUIDA", "2PC_VOTO_NAO",
                         "2PC_DECISAO_ABORT") if t in logs]
    rel.checar("docker compose logs mostram as duas fases (preparar/votar e decidir/aplicar)", len(fases) == 9, str(fases))
    rel.anexar("docker compose logs (eventos 2PC da tarefa 7.3)",
               "\n".join(ln for ln in logs.splitlines() if "2PC_" in ln)[:6000])

    # --- destino inexistente em outra agência e comparação com o Sprint 2 ------------
    r = transferir(1, 0, 100, 30)
    rel.checar("destino 100 inexistente (da agência 1) com entrada pela agência 1: também 422 ABORT CONTA_INEXISTENTE",
               r.status_code == 422 and r.json().get("codigos") == ["CONTA_INEXISTENTE"]
               and conta(0)["saldo"] == 900.0, r.text[:200])
    rel.nota("Sprint 2 (mesmo caso, 0 -> conta inexistente em outra agência): o débito era aplicado e o crédito ia "
             "para a DLQ sem estorno (docs/sprint4/e2e/fase1-regressao-s1-s2.md, conciliação: conta 0 = 69,70 com "
             "o débito de 5 que não voltou). No 2PC o voto NAO do destino aborta antes de qualquer débito.")

    # --- mesma agência, entrada por outra agência, posse -------------------------------
    r = transferir(0, 0, 3, 50)
    rel.checar("transferência entre contas da mesma agência (0 -> 3) também é 2PC: COMMIT, a agência 0 vota duas vezes",
               r.status_code == 200 and (conta(0)["saldo"], conta(3)["saldo"]) == (850.0, 50.0), r.text[:200])
    r = transferir(2, 0, 1, 10)
    rel.checar("entrada pela agência 2 (a líder) para origem na 0: COMMIT", r.status_code == 200
               and (conta(0)["saldo"], conta(1)["saldo"]) == (840.0, 610.0), r.text[:200])
    r = transferir(0, 0, 4, 10, usuario="bruno")
    rel.checar("bruno tenta usar a conta 0 (da ana) com entrada na agência da origem: 403", r.status_code == 403, r.text)
    r = transferir(1, 0, 4, 10, usuario="bruno")
    rel.checar("bruno tenta pela agência 1: o participante da origem recusa (422 ACESSO_NEGADO), nada muda",
               r.status_code == 422 and r.json().get("codigos") == ["ACESSO_NEGADO"] and conta(0)["saldo"] == 840.0,
               r.text[:200])

    # --- a líder é coordenadora e participa duas vezes (Pergunta 7.4-3) -------------------
    httpx.post(f"{url(2)}/contas", json={"id": 2, "saldoInicial": 100}, headers=login(2))
    httpx.post(f"{url(2)}/contas", json={"id": 5, "saldoInicial": 0}, headers=login(2))
    CONTAS.update({2: 100.0, 5: 0.0})
    total += 100.0
    r = transferir(2, 2, 5, 30)
    rel.checar("transferência 2 -> 5 (as duas contas na líder 2): ela coordena e participa duas vezes; COMMIT",
               r.status_code == 200 and (conta(2)["saldo"], conta(5)["saldo"]) == (70.0, 30.0), r.text[:200])

    # --- idempotência ------------------------------------------------------------------
    a = transferir(0, 4, 1, 20, usuario="bruno", chave="fase3-k1")
    b = transferir(2, 4, 1, 20, usuario="bruno", chave="fase3-k1")
    rel.checar("mesma Idempotency-Key reenviada por outra agência de entrada: mesmo txId, um débito só",
               a.status_code == b.status_code == 200 and a.json()["txId"] == b.json()["txId"]
               and conta(4)["saldo"] == 180.0, f"{a.status_code} {b.status_code} {conta(4)['saldo']}")
    c = transferir(0, 4, 1, 21, usuario="bruno", chave="fase3-k1")
    rel.checar("mesma chave com outro valor: 422 CHAVE_REUTILIZADA", c.status_code == 422
               and c.json().get("codigo") == "CHAVE_REUTILIZADA", c.text)

    # --- concorrência na mesma conta -------------------------------------------------------
    antes = conta(3)["saldo"]  # 50
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        rs = list(pool.map(lambda _: transferir(0, 3, 1, 20).status_code, range(5)))
    rel.checar("5 transferências simultâneas de 20 da conta 3 (saldo 50): no máximo 2 COMMIT, sem saldo negativo "
               "e sem reserva presa", rs.count(200) == 2 and conta(3)["saldo"] == antes - 40
               and conta(3)["reservado"] == 0.0, f"respostas {sorted(rs)}; conta 3 {conta(3)}")

    # --- participante fora na votação (cenário 8.1) ------------------------------------
    compose("stop", "agencia-1")
    r = transferir(0, 0, 1, 15)
    rel.checar("agência 1 parada: transferência 0->1 aborta por timeout (422 NAO_RESPONDEU) e a reserva é liberada",
               r.status_code == 422 and r.json().get("codigos") == ["NAO_RESPONDEU"] and conta(0)["reservado"] == 0.0,
               r.text[:250])
    tx = r.json()["txId"]
    compose("start", "agencia-1")
    esperar_no_ar((1,))
    ok = esperar(lambda: next((c for c in transacoes(2)["coordenacoes"] if c["txId"] == tx), {}).get("estado")
                 == "CONCLUIDA", timeout=20, descricao="reentrega do ABORT")
    rel.checar("quando a agência 1 volta, a reentrega entrega o ABORT e a coordenação fica CONCLUIDA", bool(ok))

    # --- troca de líder ---------------------------------------------------------------------
    compose("stop", "agencia-2")
    rel.checar("líder 2 parada: as agências 0 e 1 elegem a 1", esperar_lider(1, ids=(0, 1), timeout=20))
    r = transferir(0, 0, 1, 5)
    rel.checar("com a 1 na liderança, a transferência é coordenada por ela (coordenador = 1)",
               r.status_code == 200 and r.json().get("coordenador") == 1, r.text[:200])
    compose("start", "agencia-2")
    rel.checar("a 2 volta e retoma a liderança", esperar_lider(2, timeout=30))

    # --- sincronização offline de transferência --------------------------------------
    v = conta(0)["vetorAtual"]
    h = {**login(0), "Idempotency-Key": "fase3-sync"}
    corpo = {"tipo": "TRANSFERENCIA", "valor": 7, "vetorConhecido": v, "idDestino": 1}
    r = httpx.post(f"{url(0)}/contas/0/sincronizar", json=corpo, headers=h, timeout=30)
    rel.checar("/sincronizar com TRANSFERENCIA passa pelo 2PC e aplica uma vez (reenvio igual)",
               r.status_code == 200 and httpx.post(f"{url(0)}/contas/0/sincronizar", json=corpo, headers=h,
                                                   timeout=30).json()["saldo"] == r.json()["saldo"], r.text[:200])
    r = httpx.post(f"{url(0)}/contas/0/sincronizar", json={**corpo, "valor": 1}, headers={**login(0),
                   "Idempotency-Key": "fase3-sync-2"}, timeout=30)
    rel.checar("/sincronizar com vetor antigo: 409 CONFLITO_VETOR, sem transferir", r.status_code == 409
               and r.json().get("codigo") == "CONFLITO_VETOR", r.text[:200])

    # --- tarefa 6.5 com a coordenadora no ar (aborto presumido) ---------------------
    r = httpx.post(f"{url(0)}/2pc/preparar", headers=interno(), timeout=10, json={
        "txId": "teste-65-no-ar", "operacao": {"tipo": "DEBITO", "idConta": 0, "valor": 100}, "coordenador": 2})
    reservado = conta(0)["reservado"]
    liberou = esperar(lambda: conta(0)["reservado"] == 0.0, timeout=20, descricao="aborto presumido")
    rel.checar("tarefa 6.5 com a agência 2 no ar: ela não conhece 'teste-65-no-ar' e responde ABORT "
               "(aborto presumido); o participante libera a reserva sozinho (DECISOES, observações)",
               r.json().get("voto") == "SIM" and reservado == 100.0 and bool(liberou)
               and "2PC_RESOLVIDA_POR_CONSULTA" in tipos(0), f"reservado logo depois: {reservado}")
    d = httpx.post(f"{url(0)}/2pc/decidir", headers=interno(), timeout=10,
                   json={"txId": "teste-65-no-ar", "decisao": "COMMIT"})
    rel.checar("o COMMIT manual que chega depois é recusado (409 DECISAO_CONFLITANTE), e não um 'ok' falso",
               d.status_code == 409 and d.json().get("codigo") == "DECISAO_CONFLITANTE", d.text)

    # --- observabilidade e invariante ---------------------------------------------------
    coords = transacoes(2)["coordenacoes"]
    rel.checar("/2pc/transacoes na líder: todas as coordenações terminaram (CONCLUIDA)",
               coords and all(c["estado"] == "CONCLUIDA" for c in coords),
               str(sorted({c["estado"] for c in coords})))
    pasta = Path(tempfile.mkdtemp(prefix="iceibank-logs-"))
    for i in range(3):
        compose("cp", f"agencia-{i}:/dados/eventos-agencia-{i}.jsonl", str(pasta))
    m = subprocess.run([str(RAIZ / "agencia" / ".venv" / "bin" / "python"), "mesclar_logs.py", "--sem-bully"],
                       cwd=RAIZ / "agencia", capture_output=True, text=True, env={**os.environ, "DATA_DIR": str(pasta)})
    causais = next((ln for ln in m.stdout.splitlines() if "Pares CAUSAIS" in ln), "")
    rel.checar("mesclar_logs.py (logs copiados dos volumes com docker compose cp) lista pares causais "
               "decisão -> aplicação pelo txId", m.returncode == 0 and "(0)" not in causais and causais, causais)
    final = soma()
    rel.checar(f"invariante: a soma dos saldos não mudou ({total}) e nenhuma reserva ficou presa",
               final == total and reservas() == 0.0, f"soma {final}; saldos {saldos()}")


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E Sprint 4 - Fase 3 (Parte C): coordenador e transferência pelo 2PC",
                    ambiente="docs/sprint4/AMBIENTE.md")
    try:
        roteiro(rel)
    except Exception:  # noqa: BLE001
        rel.checar("roteiro executou até o fim sem exceção", False, traceback.format_exc()[-1500:])
    finally:
        compose("up", "-d", "agencia-0", "agencia-1", "agencia-2", checar=False)
    if caminho:
        rel.gravar(Path(caminho).resolve())
    print(f"\n{len(rel.linhas) - rel.falhas}/{len(rel.linhas)} OK")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
