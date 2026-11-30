"""E2E da Fase 1 do Sprint 4 (Parte A): persistência atômica, containers com
volumes e rotas internas protegidas, com as 3 agências em docker compose.

Uso (da raiz do repositório, com o Docker no ar e o .env preenchido):
    agencia/.venv/bin/python e2e/s4_fase1.py docs/sprint4/e2e/fase1-parte-a.md
"""
from __future__ import annotations

import sys
import time
import traceback

import httpx
from pathlib import Path

from compose import (AGENCIAS, ESPERAR_AGENCIA, RAIZ, Relatorio, compose, esperar_lider, esperar_no_ar,
                     eventos, health, interno, login, pwsh, subir_do_zero, tipos, url)

TAREFA_59 = r'''
Get-Date
$login = Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}'
$auth = @{ Authorization = "Bearer $($login.token)" }
Invoke-RestMethod -Uri "http://localhost:4000/contas" -Method Post -ContentType "application/json" -Headers $auth -Body '{"id":0,"nomeAluno":"Ana","saldoInicial":1000}' | Format-List
Invoke-RestMethod -Uri "http://localhost:4001/contas" -Method Post -ContentType "application/json" -Headers $auth -Body '{"id":1,"nomeAluno":"Ana","saldoInicial":500}' | Format-List
Invoke-RestMethod -Uri "http://localhost:4002/contas" -Method Post -ContentType "application/json" -Headers $auth -Body '{"id":2,"nomeAluno":"Ana","saldoInicial":250}' | Format-List
Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Method Get -Headers $auth | Format-List
'''

TOKEN_401 = r'''
Get-Date
$env:TOKEN_INTERNO = ((Get-Content .env | Where-Object { $_ -like 'TOKEN_INTERNO=*' }) -split '=', 2)[1].Trim('"', "'")
try { Invoke-RestMethod -Uri "http://localhost:4000/2pc/transacoes" -Method Get }
catch { "Status: " + [int]$_.Exception.Response.StatusCode; $_.ErrorDetails.Message }
$h = @{ "x-token-interno" = $env:TOKEN_INTERNO }
Invoke-RestMethod -Uri "http://localhost:4000/2pc/transacoes" -Method Get -Headers $h | ConvertTo-Json -Compress
'''


def saldo(i: int, conta: int, auth: dict) -> dict:
    return httpx.get(f"{url(i)}/contas/{conta}", headers=auth, timeout=5).json()


def soma(auth: dict) -> float:
    return round(sum(saldo(i, i, auth)["saldo"] for i in range(3)), 2)


def roteiro(rel: Relatorio) -> None:
    subir_do_zero()
    ps = compose("ps", "--format", "table {{.Service}}\t{{.State}}\t{{.Status}}\t{{.Ports}}")
    rel.anexar("docker compose ps (3 agências no ar)", ps)
    rel.checar("docker compose up --build sobe as 3 agências (State running)",
               all(f"{a}" in ps for a in AGENCIAS) and ps.count("running") == 3, ps.replace("\n", " / "))
    rel.checar("Bully converge para a agência 2 dentro dos containers (token interno entre elas)",
               esperar_lider(2), str([health(i) for i in range(3)]))

    # --- tarefa 5.9, passo 3 (PowerShell real) ---------------------------------
    tela = pwsh(TAREFA_59)
    rel.anexar("Tarefa 5.9 passo 3 no PowerShell (adaptado: JWT e corpo deste projeto)", tela)
    auth = login(0)
    c0 = saldo(0, 0, auth)
    rel.checar("conta 0 criada na agência 0 com saldo 1000, reservado 0 e disponivel 1000",
               (c0.get("saldo"), c0.get("reservado"), c0.get("disponivel")) == (1000.0, 0.0, 1000.0), str(c0))
    rel.checar("contas 1 e 2 criadas nas agências 1 e 2",
               saldo(1, 1, auth).get("saldo") == 500.0 and saldo(2, 2, auth).get("saldo") == 250.0)
    total = soma(auth)
    rel.checar("soma inicial dos saldos = 1750", total == 1750.0, str(total))

    # --- dados no volume -----------------------------------------------------------
    ls = compose("exec", "-T", "agencia-0", "ls", "-la", "/dados")
    rel.anexar("ls -la /dados na agência 0 (volume dados-0)", ls)
    rel.checar("o volume /dados guarda estado-agencia-0.json e eventos-agencia-0.jsonl, sem .tmp sobrando",
               "estado-agencia-0.json" in ls and "eventos-agencia-0.jsonl" in ls and ".tmp" not in ls)
    import subprocess
    vols = subprocess.run(["docker", "volume", "ls", "--format", "{{.Name}}"], capture_output=True, text=True).stdout
    rel.checar("um volume nomeado por agência (dados-0, dados-1, dados-2)",
               all(f"dados-{i}" in vols for i in range(3)), vols.replace("\n", " "))

    # --- tarefa 5.9, passo 4: restart mantém o saldo -------------------------------
    h = {**auth, "Idempotency-Key": "fase1-deposito-1"}
    dep = httpx.post(f"{url(0)}/contas/0/depositar", json={"valor": 50}, headers=h, timeout=5)
    vetor_antes = dep.json()["vetorAtual"]
    t0 = time.monotonic()
    tela = pwsh('Get-Date; docker compose restart agencia-0; '
                + ESPERAR_AGENCIA.replace("{porta}", "4000") + '; '
                '$login = Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body \'{"usuario":"ana","senha":"senha-ana"}\'; '
                'Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Method Get -Headers @{ Authorization = "Bearer $($login.token)" } | Format-List')
    esperar_no_ar((0,))
    rel.anexar("Tarefa 5.9 passo 4: docker compose restart agencia-0 e a conta continua lá", tela)
    depois = saldo(0, 0, login(0))
    rel.checar("depois de docker compose restart agencia-0 a conta 0 continua com 1050",
               depois.get("saldo") == 1050.0, f"{depois} (restart em {time.monotonic() - t0:.1f}s)")
    rep = httpx.post(f"{url(0)}/contas/0/depositar", json={"valor": 50}, headers={**login(0), "Idempotency-Key": "fase1-deposito-1"}, timeout=5)
    rel.checar("reenvio do mesmo depósito (mesma Idempotency-Key) depois do restart não aplica de novo",
               rep.status_code == 200 and saldo(0, 0, login(0))["saldo"] == 1050.0, rep.text)
    novo = httpx.post(f"{url(0)}/contas/0/depositar", json={"valor": 1}, headers=login(0), timeout=5).json()["vetorAtual"]
    rel.checar("relógio vetorial não volta atrás depois do restart (vetor da conta cresce)",
               novo[0] > vetor_antes[0], f"antes {vetor_antes}, depois {novo}")
    httpx.post(f"{url(0)}/contas/0/sacar", json={"valor": 51}, headers=login(0), timeout=5)

    # --- tarefa 5.9, passo 5: token interno -----------------------------------------
    tela = pwsh(TOKEN_401)
    rel.anexar("Tarefa 5.9 passo 5: /2pc/transacoes sem e com x-token-interno", tela)
    sem = httpx.get(f"{url(0)}/2pc/transacoes", timeout=5)
    rel.checar("GET /2pc/transacoes sem token: 401 'Token interno ausente ou inválido.'",
               sem.status_code == 401 and sem.json().get("detail") == "Token interno ausente ou inválido.", sem.text)
    errado = httpx.get(f"{url(0)}/2pc/transacoes", headers={"x-token-interno": "errado-de-proposito"}, timeout=5)
    rel.checar("com um token errado: 401", errado.status_code == 401, str(errado.status_code))
    com = httpx.get(f"{url(0)}/2pc/transacoes", headers=interno(), timeout=5)
    rel.checar("com o token do .env (e sem JWT): 200 com coordenacoes, participacoes e vetor",
               com.status_code == 200 and set(com.json()) >= {"coordenacoes", "participacoes", "vetor"}, com.text)
    jwt = httpx.get(f"{url(0)}/2pc/transacoes", headers=auth, timeout=5)
    rel.checar("um JWT de usuário não serve na rota interna: 401", jwt.status_code == 401, str(jwt.status_code))
    for caminho, corpo in (("/bully/eleicao", {"origemId": 0, "vetorEnvio": [0, 0, 0], "epoca": 0}),
                           ("/bully/coordenador", {"liderId": 2, "vetorEnvio": [0, 0, 0], "epoca": 0})):
        r = httpx.post(f"{url(1)}{caminho}", json=corpo, timeout=5)
        rel.checar(f"POST {caminho} sem token: 401", r.status_code == 401, str(r.status_code))
    pub = httpx.get(f"{url(1)}/bully/lider", timeout=5)
    rel.checar("GET /bully/lider continua público (200 sem token)", pub.status_code == 200, pub.text)

    # --- saque respeita o disponível (422) ---------------------------------------
    r = httpx.post(f"{url(2)}/contas/2/sacar", json={"valor": 251}, headers=auth, timeout=5)
    rel.checar("saque acima do disponível: 422 'Saldo insuficiente.' e o saldo não muda",
               r.status_code == 422 and saldo(2, 2, auth)["saldo"] == 250.0, r.text)
    r = httpx.post(f"{url(2)}/contas/2/sacar", json={"valor": 50}, headers=auth, timeout=5)
    rel.checar("saque dentro do disponível: 200", r.status_code == 200 and r.json()["disponivel"] == 200.0, r.text)
    httpx.post(f"{url(2)}/contas/2/depositar", json={"valor": 50}, headers=auth, timeout=5)

    # --- queda no meio da escrita: .tmp pela metade -------------------------------
    compose("exec", "-T", "agencia-1", "sh", "-c",
            "printf '{\"contas\": {\"1\": {\"id\": 1, \"saldo_cent' > /dados/estado-agencia-1.json.tmp")
    compose("restart", "agencia-1")
    esperar_no_ar((1,))
    rel.checar("um estado-agencia-1.json.tmp pela metade (queda no meio da escrita) não estraga o estado",
               saldo(1, 1, login(1))["saldo"] == 500.0)

    # --- linha cortada no log ----------------------------------------------------
    compose("exec", "-T", "agencia-2", "sh", "-c",
            "printf '{\"agencia\": \"agencia-2\", \"tipo\": \"DEPOS' >> /dados/eventos-agencia-2.jsonl")
    compose("restart", "agencia-2")
    esperar_no_ar((2,))
    rel.checar("uma linha cortada no fim do log não impede a agência de subir",
               health(2) is not None and saldo(2, 2, login(2))["saldo"] == 250.0,
               "conta 2 continua com 250")
    rel.checar("a linha ignorada fica avisada no log da agência", "linha do log ignorada" in
               compose("logs", "--no-color", "agencia-2", checar=False))

    # --- down (sem -v) e up: os volumes ficam -------------------------------------
    compose("down")
    compose("up", "-d", *AGENCIAS)
    esperar_no_ar()
    auth = login(0)
    rel.checar("docker compose down + up (sem -v): as contas continuam (soma 1750)", soma(auth) == 1750.0, str(soma(auth)))
    rel.checar("o log de eventos também sobreviveu (CRIAR_CONTA continua no volume)", "CRIAR_CONTA" in tipos(0))
    rel.checar("Bully volta a convergir para a 2 depois do down/up", esperar_lider(2))

    # --- token interno diferente numa agência --------------------------------------
    compose("up", "-d", "agencia-0", env={"TOKEN_INTERNO": "segredo-diferente-so-na-0"})
    esperar_no_ar((0,))
    time.sleep(8)
    recusas = [e for e in eventos(0) if e["tipo"] == "BULLY_TOKEN_RECUSADO"]
    est0 = httpx.get(f"{url(0)}/bully/lider", timeout=5).json()
    rel.checar("agência com TOKEN_INTERNO diferente: as outras recusam (BULLY_TOKEN_RECUSADO) e ela não vira líder",
               bool(recusas) and est0["liderAtual"] != 0, f"{len(recusas)} recusas; visão da 0: {est0}")
    compose("up", "-d", "agencia-0")  # volta ao token do .env
    esperar_no_ar((0,))
    rel.checar("com o token certo de volta, as 3 concordam de novo na líder 2", esperar_lider(2, timeout=40))

    # --- sem TOKEN_INTERNO -------------------------------------------------------
    cfg = compose("--env-file", "/dev/null", "config", checar=False, env={"TOKEN_INTERNO": ""})
    rel.checar("docker compose sem TOKEN_INTERNO recusa com 'defina TOKEN_INTERNO no arquivo .env'",
               "defina TOKEN_INTERNO" in cfg, cfg.strip()[-200:])
    img = compose("config", "--images").split()
    imagem = next(i for i in img if i.endswith("agencia-0"))
    r = subprocess.run(["docker", "run", "--rm", "-e", "AGENCIA_ID=0", imagem],
                       capture_output=True, text=True, timeout=60)
    rel.checar("a imagem da agência sem TOKEN_INTERNO não sobe (sai com erro e explica)",
               r.returncode != 0 and "TOKEN_INTERNO" in (r.stdout + r.stderr), f"código {r.returncode}")
    rel.nota(f"imagem testada sem TOKEN_INTERNO: {imagem}; saída: {(r.stdout + r.stderr).strip()[-160:]}")

    # --- down -v: perder o volume perde as contas (Pergunta A2) ----------------------
    compose("down", "-v")
    compose("up", "-d", *AGENCIAS)
    esperar_no_ar()
    r = httpx.get(f"{url(0)}/contas/0", headers=login(0), timeout=5)
    rel.checar("docker compose down -v (apaga os volumes) + up: a conta 0 some (404) — base da Pergunta A2",
               r.status_code == 404, r.text)


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E Sprint 4 - Fase 1 (Parte A): persistência, containers e token interno",
                    ambiente="docs/sprint4/AMBIENTE.md")
    try:
        roteiro(rel)
    except Exception:  # noqa: BLE001
        rel.checar("roteiro executou até o fim sem exceção", False, traceback.format_exc()[-1500:])
    if caminho:
        rel.gravar(Path(caminho).resolve())
    print(f"\n{len(rel.linhas) - rel.falhas}/{len(rel.linhas)} OK")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
