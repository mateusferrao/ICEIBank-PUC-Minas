"""E2E da Fase 2 do Sprint 4 (Parte B): o participante do 2PC, com as 3 agências
em docker compose. Faz a tarefa 6.5 no PowerShell real e derruba o participante
nos dois pontos de falha dele (FALHA_2PC), com o reinício automático do Docker.

Uso (da raiz do repositório):
    agencia/.venv/bin/python e2e/s4_fase2.py docs/sprint4/e2e/fase2-parte-b.md
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import traceback
from pathlib import Path

import httpx

from compose import (CARREGAR_TOKEN, Relatorio, compose, esperar_lider, esperar_no_ar, eventos, interno, login, pwsh, subir_do_zero, tipos, url)

TAREFA_65 = r'''
Get-Date
''' + CARREGAR_TOKEN + r'''
$h = @{ "x-token-interno" = $env:TOKEN_INTERNO }
$login = Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}'
$auth = @{ Authorization = "Bearer $($login.token)" }
$corpo = '{"txId":"teste-1","operacao":{"tipo":"DEBITO","idConta":0,"valor":100},"coordenador":2}'
Invoke-RestMethod -Uri "http://localhost:4000/2pc/preparar" -Method Post -ContentType "application/json" -Headers $h -Body $corpo | Format-List
Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Method Get -Headers $auth | Format-List
$d = '{"txId":"teste-1","decisao":"COMMIT"}'
Invoke-RestMethod -Uri "http://localhost:4000/2pc/decidir" -Method Post -ContentType "application/json" -Headers $h -Body $d | Format-List
Invoke-RestMethod -Uri "http://localhost:4000/2pc/decidir" -Method Post -ContentType "application/json" -Headers $h -Body $d | Format-List
Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Method Get -Headers $auth | Format-List
$corpo2 = '{"txId":"teste-2","operacao":{"tipo":"DEBITO","idConta":0,"valor":100},"coordenador":2}'
Invoke-RestMethod -Uri "http://localhost:4000/2pc/preparar" -Method Post -ContentType "application/json" -Headers $h -Body $corpo2 | Format-List
Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Method Get -Headers $auth | Format-List
$d2 = '{"txId":"teste-2","decisao":"ABORT"}'
Invoke-RestMethod -Uri "http://localhost:4000/2pc/decidir" -Method Post -ContentType "application/json" -Headers $h -Body $d2 | Format-List
Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Method Get -Headers $auth | Format-List
'''


def conta(i: int, id_conta: int) -> dict:
    return httpx.get(f"{url(i)}/contas/{id_conta}", headers=login(i), timeout=5).json()


def preparar(i, tx, tipo="DEBITO", id_conta=0, valor=100, coord=2, **extra):
    return httpx.post(f"{url(i)}/2pc/preparar", headers=interno(), timeout=10, json={
        "txId": tx, "operacao": {"tipo": tipo, "idConta": id_conta, "valor": valor}, "coordenador": coord, **extra})


def decidir(i, tx, decisao="COMMIT", **extra):
    return httpx.post(f"{url(i)}/2pc/decidir", headers=interno(), timeout=10,
                      json={"txId": tx, "decisao": decisao, **extra})


def reinicios(servico: str) -> int:
    cid = compose("ps", "-q", servico).strip()
    r = subprocess.run(["docker", "inspect", "-f", "{{.RestartCount}}", cid], capture_output=True, text=True)
    return int(r.stdout.strip() or 0)


def soma() -> float:
    return round(conta(0, 0)["saldo"] + conta(0, 3)["saldo"] + conta(1, 1)["saldo"], 2)


def roteiro(rel: Relatorio) -> None:
    subir_do_zero()
    rel.checar("3 agências no ar e Bully na líder 2", esperar_lider(2))
    for i, (id_conta, saldo) in enumerate(((0, 1000), (1, 500))):
        httpx.post(f"{url(id_conta % 3)}/contas", json={"id": id_conta, "saldoInicial": saldo}, headers=login(id_conta % 3))
    httpx.post(f"{url(0)}/contas", json={"id": 3, "saldoInicial": 0}, headers=login(0))

    # --- tarefa 6.5 com a agência 2 (a "coordenadora" do corpo) PARADA --------------
    compose("stop", "agencia-2")
    tela = pwsh(TAREFA_65)
    rel.anexar("Tarefa 6.5 no PowerShell (agência 2 parada)", tela)
    c = conta(0, 0)
    rel.checar("6.5: COMMIT do teste-1 aplicado uma vez (2 envios), ABORT do teste-2 liberou a reserva: saldo 900, reservado 0",
               (c["saldo"], c["reservado"], c["disponivel"]) == (900.0, 0.0, 900.0), str(c))
    rel.checar("6.5: a tela mostra reservado 100 e disponivel 900 logo depois do preparar",
               tela.count("reservado  : 100") >= 1 and "disponivel : 900" in tela, "ver anexo")
    ev = eventos(0)
    sims = [e for e in ev if e["tipo"] == "2PC_VOTO_SIM"]
    commits = [e for e in ev if e["tipo"] == "2PC_COMMIT_APLICADO"]
    aborts = [e for e in ev if e["tipo"] == "2PC_ABORT_APLICADO"]
    rel.checar("log da agência 0: 2 votos SIM, 1 COMMIT aplicado e 1 ABORT aplicado (o 2º COMMIT não aplicou de novo)",
               (len(sims), len(commits), len(aborts)) == (2, 1, 1), f"{len(sims)}/{len(commits)}/{len(aborts)}")
    compose("start", "agencia-2")
    esperar_no_ar((2,))

    # --- idempotência e votos NAO -------------------------------------------------
    rel.checar("preparar repetido (mesma txId) vota SIM de novo sem reservar duas vezes",
               preparar(0, "rep").json()["voto"] == "SIM" and preparar(0, "rep").json()["voto"] == "SIM"
               and conta(0, 0)["reservado"] == 100.0, str(conta(0, 0)))
    decidir(0, "rep", "ABORT")
    for desc, kw, codigo in (("saldo insuficiente", {"valor": 5000}, "SALDO_INSUFICIENTE"),
                             ("conta inexistente", {"id_conta": 6}, "CONTA_INEXISTENTE"),
                             ("conta de outra agência", {"id_conta": 1}, "CONTA_DE_OUTRA_AGENCIA")):
        r = preparar(0, f"nao-{codigo}", **kw).json()
        rel.checar(f"voto NAO por {desc} ({codigo}), sem reservar", r["voto"] == "NAO" and r["codigo"] == codigo
                   and conta(0, 0)["reservado"] == 0.0, json.dumps(r, ensure_ascii=False))
    estado_json = compose("exec", "-T", "agencia-0", "cat", "/dados/estado-agencia-0.json")
    rel.checar("o voto NAO fica gravado como ABORTADO no estado da agência",
               '"nao-SALDO_INSUFICIENTE:DEBITO": {' in estado_json and '"ABORTADO"' in estado_json)

    # --- mesma agência participa duas vezes ---------------------------------------
    a = preparar(0, "mesma", "DEBITO", 0, 40).json()["voto"]
    b = preparar(0, "mesma", "CREDITO", 3, 40).json()["voto"]
    decidir(0, "mesma")
    rel.checar("transação com débito e crédito na mesma agência (chave txId:tipo): os dois votos SIM e o COMMIT move 40",
               (a, b, conta(0, 0)["saldo"], conta(0, 3)["saldo"]) == ("SIM", "SIM", 860.0, 40.0),
               str((a, b, conta(0, 0)["saldo"], conta(0, 3)["saldo"])))

    # --- lápide, vínculo, decisão desconhecida, token --------------------------------
    decidir(0, "atrasada", "ABORT")
    r = preparar(0, "atrasada").json()
    rel.checar("ABORT antes do preparar grava lápide: o preparar atrasado vota NAO (JA_ABORTADA)",
               r["voto"] == "NAO" and r["codigo"] == "JA_ABORTADA", json.dumps(r))
    preparar(0, "vinc", coord=2)
    r = preparar(0, "vinc", coord=1).json()
    ignorada = decidir(0, "vinc", "COMMIT", coordenador=1)
    rel.checar("transação ligada à coordenadora 2: preparar da 1 recebe NAO e a decisão da 1 é ignorada (409)",
               r["codigo"] == "VINCULADA_A_OUTRO_COORDENADOR" and ignorada.status_code == 409
               and conta(0, 0)["reservado"] == 100.0, f"{r['codigo']} / {ignorada.status_code}")
    decidir(0, "vinc", "ABORT", coordenador=2)
    r = decidir(0, "nunca-vi", "COMMIT")
    rel.checar("COMMIT de transação desconhecida: 409", r.status_code == 409, r.text)
    r = httpx.post(f"{url(0)}/2pc/preparar", json={"txId": "x", "operacao": {"tipo": "DEBITO", "idConta": 0, "valor": 1},
                                                   "coordenador": 2}, timeout=5)
    rel.checar("/2pc/preparar e /2pc/decidir sem token: 401", r.status_code == 401
               and httpx.post(f"{url(0)}/2pc/decidir", json={"txId": "x", "decisao": "ABORT"}).status_code == 401)

    # --- Bully 6.4: COORDENADOR de ID menor recusado --------------------------------
    r = httpx.post(f"{url(2)}/bully/coordenador", headers=interno(), timeout=5,
                   json={"liderId": 0, "vetorEnvio": [50, 0, 0], "epoca": 999})
    rel.checar("seção 6.4: a agência 2 recusa um COORDENADOR de ID menor (0) e volta a liderar",
               r.json().get("aceito") is False and esperar_lider(2, timeout=20), r.text)

    total = soma()
    rel.checar("soma dos saldos (contas 0, 3 e 1) = 1500 - 100 do teste-1 da tarefa 6.5 (COMMIT de um débito "
               "chamado à mão, sem crédito) = 1400; a transação 'mesma' só moveu dinheiro entre 0 e 3; nenhuma reserva presa",
               total == 1400.0 and conta(0, 0)["reservado"] == 0.0, str(total))

    # --- falha: participante cai depois de votar ------------------------------------
    # Aqui o teste faz o papel da coordenadora 2, então a agência 2 de verdade fica
    # parada, como na tarefa 6.5. Ao voltar, a agência 0 pergunta logo à coordenadora
    # gravada (seção 8.2; auditoria final, R3). Com a 2 no ar, ela responderia ABORT
    # (não conhece a transação) e a reserva sairia antes da verificação.
    compose("stop", "agencia-2")
    compose("up", "-d", "agencia-0", env={"FALHA_2PC_0": "participante-apos-votar"})
    esperar_no_ar((0,))
    antes = reinicios("agencia-0")
    try:
        r = preparar(0, "queda-voto", valor=70)
        resposta = f"{r.status_code} {r.text}"
    except httpx.HTTPError as erro:
        resposta = f"sem resposta ({type(erro).__name__})"
    rel.checar("participante-apos-votar: o coordenador (aqui, o teste) não recebe o voto", resposta.startswith("sem resposta"),
               resposta)
    esperar_no_ar((0,), timeout=60)
    depois = reinicios("agencia-0")
    rel.checar("restart: on-failure reiniciou o container sozinho (RestartCount subiu)", depois > antes,
               f"{antes} -> {depois}")
    rel.anexar("docker compose logs agencia-0 (queda injetada e reinício)",
               "\n".join(ln for ln in compose("logs", "--no-color", "--tail", "60", "agencia-0", checar=False).splitlines()
                         if "FALHA INJETADA" in ln or "2PC_" in ln or "pronta" in ln or "Uvicorn running" in ln))
    rel.checar("a promessa estava em disco: depois do reinício a conta 0 tem 70 reservados",
               conta(0, 0)["reservado"] == 70.0, str(conta(0, 0)))
    compose("start", "agencia-2")
    esperar_no_ar((2,), timeout=60)
    time.sleep(8)  # a próxima consulta do participante (a cada 3 s)
    # A agência 2 tem /2pc/status e não conhece 'queda-voto' (quem "coordenou" foi
    # este teste): responde ABORT por aborto presumido, e o participante resolve a
    # dúvida sozinho. Na Fase 2, sem a rota, ele ficava BLOQUEADO (ver DECISOES,
    # "Tarefa 6.5 numa agência com o 2PC completo").
    novos = tipos(0)
    rel.checar("em dúvida, ele pergunta à coordenadora 2; com a Parte C no ar ela não conhece a transação e "
               "responde ABORT (aborto presumido): 2PC_RESOLVIDA_POR_CONSULTA e os 70 liberados",
               "2PC_RESOLVIDA_POR_CONSULTA" in novos and conta(0, 0)["reservado"] == 0.0,
               str([t for t in novos if t.startswith("2PC_")][-4:]))
    ls = compose("exec", "-T", "agencia-0", "sh", "-c", "ls /dados")
    rel.checar("marcador falha-2pc-agencia-0-participante-apos-votar.consumida no volume (não cai de novo)",
               "falha-2pc-agencia-0-participante-apos-votar.consumida" in ls, ls.replace("\n", " "))
    rel.checar("com o marcador, um novo preparar responde normalmente",
               preparar(0, "depois-da-queda", valor=1).json()["voto"] == "SIM")
    decidir(0, "depois-da-queda", "ABORT")
    decidir(0, "queda-voto", "ABORT", coordenador=2)
    rel.checar("a decisão ABORT libera os 70 reservados", conta(0, 0)["reservado"] == 0.0, str(conta(0, 0)))

    # --- falha: participante cai antes de aplicar -----------------------------------
    compose("stop", "agencia-2")  # de novo, o teste é a coordenadora (ver acima)
    compose("up", "-d", "agencia-0", env={"FALHA_2PC_0": "participante-antes-de-aplicar"})
    esperar_no_ar((0,))
    preparar(0, "queda-aplicar", valor=30)
    antes = reinicios("agencia-0")
    try:
        r = decidir(0, "queda-aplicar")
        resposta = f"{r.status_code}"
    except httpx.HTTPError as erro:
        resposta = f"sem resposta ({type(erro).__name__})"
    esperar_no_ar((0,), timeout=60)
    c = conta(0, 0)
    rel.checar("participante-antes-de-aplicar: caiu com a decisão em mãos, reiniciou, e nada foi aplicado "
               "(saldo 860, reservado 30)", resposta.startswith("sem resposta") and reinicios("agencia-0") > antes
               and (c["saldo"], c["reservado"]) == (860.0, 30.0), f"{resposta}; {c}")
    r = decidir(0, "queda-aplicar")
    c = conta(0, 0)
    rel.checar("a decisão reenviada é aplicada uma vez: saldo 830, reservado 0",
               r.status_code == 200 and (c["saldo"], c["reservado"]) == (830.0, 0.0), str(c))
    compose("up", "-d", "agencia-0")  # sem FALHA_2PC
    compose("start", "agencia-2")
    esperar_no_ar((0, 2))
    rel.checar("soma final: 1400 - 30 (o COMMIT de 'queda-aplicar', outro débito chamado à mão) = 1370",
               soma() == 1370.0, str(soma()))
    tr = httpx.get(f"{url(0)}/2pc/transacoes", headers=interno(), timeout=5).json()
    estados = sorted({p["estado"] for p in tr["participacoes"]})
    rel.checar("/2pc/transacoes lista as participações com os estados PREPARADO/COMMITADO/ABORTADO/LAPIDE",
               set(estados) <= {"COMMITADO", "ABORTADO", "LAPIDE", "PREPARADO"} and "COMMITADO" in estados,
               str(estados))


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E Sprint 4 - Fase 2 (Parte B): participante do 2PC", ambiente="docs/sprint4/AMBIENTE.md")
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
