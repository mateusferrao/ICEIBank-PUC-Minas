"""E2E de regressão dos Sprints 1 e 2, com as 3 agências reais e RabbitMQ real.

Cobre o que o projeto já entregava e precisa continuar funcionando no Sprint 3:
- JWT: login inválido, token de uma agência aceito em outra, e 401 sem token, com
  token adulterado e com token expirado, em todas as rotas de conta;
- posse (403) em todas as rotas de conta;
- partição (400);
- duplicidade (409);
- depósito, saque e saldo insuficiente;
- transferência local, incluindo estorno quando o destino não existe;
- transferência entre agências pelo RabbitMQ;
- idempotência local e entre agências;
- origem igual ao destino;
- extrato com vetor;
- destino fora do ar (mensagem retida);
- DLQ depois de 3 tentativas;
- relógio reconstruído do log;
- mesclar_logs.py e ver_filas.py.

No fim, confere o saldo de todas as contas contra as operações feitas.

O frontend web é testado à parte, no navegador (e2e/frontend_web.js).

Uso (de dentro de agencia/, com o venv):
    .venv/bin/python ../e2e/regressao_s1_s2.py [docs/sprint3/e2e/<arquivo>.md]
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
import traceback
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import jwt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cluster import AGENCIA, PYTHON, RABBITMQ_URL, RAIZ, Cluster, Relatorio, esperar, eventos, url  # noqa: E402

sys.path.insert(0, str(AGENCIA))
from src.config import JWT_SECRET  # noqa: E402  (o mesmo segredo que as agências usam)
from src.controllers.transferencias_controller import _id_mensagem  # noqa: E402


def login(i: int, usuario: str, senha: str) -> str:
    r = httpx.post(f"{url(i)}/auth/login", json={"usuario": usuario, "senha": senha}, timeout=5)
    r.raise_for_status()
    return r.json()["token"]


def h(token: str, **extra) -> dict:
    return {"Authorization": f"Bearer {token}", **extra}


def saldo(i: int, conta: int, token: str) -> float | None:
    r = httpx.get(f"{url(i)}/contas/{conta}", headers=h(token), timeout=5)
    return r.json()["saldo"] if r.status_code == 200 else None


def token_manual(sub: str, minutos: int) -> str:
    agora = datetime.now(timezone.utc)
    return jwt.encode({"sub": sub, "tipo": "usuario", "iat": agora - timedelta(hours=2),
                       "exp": agora + timedelta(minutes=minutos)}, JWT_SECRET, algorithm="HS256")


def linha_fila(nome: str, esperado: str, timeout: float = 15) -> str:
    """Lê a fila pelo ver_filas.py. A API de gerenciamento do RabbitMQ atualiza as
    estatísticas a cada ~5 s, então consulta de novo até ver o valor esperado."""
    def ler():
        saida = subprocess.run([str(PYTHON), "ver_filas.py"], cwd=AGENCIA, capture_output=True, text=True,
                               env={"RABBITMQ_URL": RABBITMQ_URL, "PATH": "/usr/bin:/bin"}).stdout
        return next((l for l in saida.splitlines() if l.split()[:1] == [nome]), "")
    try:
        return esperar(lambda: (l := ler()) and l.split()[1] == esperado and l, timeout=timeout, passo=1)
    except AssertionError:
        return ler()


def esperou(rel: Relatorio, descricao: str, condicao, timeout: float = 10) -> bool:
    try:
        esperar(condicao, timeout=timeout, descricao=descricao)
        return rel.checar(descricao, True)
    except AssertionError as erro:
        return rel.checar(descricao, False, str(erro))


def roteiro(rel: Relatorio, c: Cluster) -> None:
    for i in range(3):
        c.subir(i)
    rel.checar("3 agências sobem e respondem /health", all(
        httpx.get(f"{url(i)}/health").json()["agencia"] == i for i in range(3)))

    # --- JWT ---------------------------------------------------------------
    r = httpx.post(f"{url(0)}/auth/login", json={"usuario": "ana", "senha": "errada"})
    rel.checar("login com senha errada -> 401", r.status_code == 401, str(r.status_code))
    ana = login(0, "ana", "senha-ana")
    bruno = login(1, "bruno", "senha-bruno")

    # --- contas e partição -------------------------------------------------
    r = httpx.post(f"{url(0)}/contas", json={"id": 0, "saldoInicial": 100}, headers=h(ana))
    rel.checar("ana cria conta 0 na agência 0 (201)", r.status_code == 201, r.text)
    r = httpx.post(f"{url(0)}/contas", json={"id": 3, "saldoInicial": 50}, headers=h(ana))
    rel.checar("ana cria conta 3 na agência 0 (201)", r.status_code == 201)
    r = httpx.post(f"{url(1)}/contas", json={"id": 1, "saldoInicial": 10}, headers=h(bruno))
    rel.checar("bruno cria conta 1 na agência 1 (201)", r.status_code == 201)
    r = httpx.post(f"{url(1)}/contas", json={"id": 4, "saldoInicial": 0}, headers=h(bruno))
    rel.checar("bruno cria conta 4 na agência 1 (201)", r.status_code == 201)

    ana_via_2 = login(2, "ana", "senha-ana")
    r = httpx.get(f"{url(0)}/contas/0", headers=h(ana_via_2))
    rel.checar("token emitido pela agência 2 é aceito pela agência 0 (segredo compartilhado)",
               r.status_code == 200, str(r.status_code))
    valido_manual = token_manual("ana", 10)
    rel.checar("token assinado manualmente com o segredo do projeto é aceito (prova o segredo do teste)",
               httpx.get(f"{url(0)}/contas/0", headers=h(valido_manual)).status_code == 200)
    vencido = token_manual("ana", -60)
    rotas = [("GET", "/contas/0", None), ("GET", "/contas/0/extrato", None),
             ("POST", "/contas/0/depositar", {"valor": 1}), ("POST", "/contas/0/sacar", {"valor": 1}),
             ("POST", "/transferencias", {"idOrigem": 0, "idDestino": 3, "valor": 1}),
             ("POST", "/contas", {"id": 6, "saldoInicial": 0})]
    for nome, cab in (("sem token", {}), ("token adulterado", h(ana + "x")), ("token expirado", h(vencido))):
        codigos = [httpx.request(m, f"{url(0)}{p}", json=b, headers=cab).status_code for m, p, b in rotas]
        rel.checar(f"{nome} -> 401 em todas as rotas de conta", set(codigos) == {401}, str(codigos))

    r = httpx.post(f"{url(0)}/contas", json={"id": 1, "saldoInicial": 0}, headers=h(ana))
    rel.checar("conta 1 na agência 0 -> 400 (partição)", r.status_code == 400, r.json().get("detail", ""))
    r = httpx.post(f"{url(0)}/contas", json={"id": 0, "saldoInicial": 0}, headers=h(ana))
    rel.checar("conta 0 duplicada -> 409", r.status_code == 409)
    alheias = [httpx.get(f"{url(1)}/contas/1", headers=h(ana)).status_code,
               httpx.get(f"{url(1)}/contas/1/extrato", headers=h(ana)).status_code,
               httpx.post(f"{url(1)}/contas/1/depositar", json={"valor": 1}, headers=h(ana)).status_code,
               httpx.post(f"{url(1)}/contas/1/sacar", json={"valor": 1}, headers=h(ana)).status_code,
               httpx.post(f"{url(1)}/transferencias", json={"idOrigem": 1, "idDestino": 0, "valor": 1},
                          headers=h(ana)).status_code]
    rel.checar("ana em conta de bruno -> 403 em consulta, extrato, depósito, saque e transferência",
               set(alheias) == {403}, str(alheias))
    rel.checar("conta inexistente -> 404", httpx.get(f"{url(0)}/contas/99", headers=h(ana)).status_code == 404)

    # --- depósito e saque ---------------------------------------------------
    r = httpx.post(f"{url(0)}/contas/0/depositar", json={"valor": 25}, headers=h(ana))
    rel.checar("depósito de 25 na conta 0 -> saldo 125", r.json().get("saldo") == 125.0, r.text)
    r1 = httpx.post(f"{url(0)}/contas/0/sacar", json={"valor": 0.1}, headers=h(ana))
    r2 = httpx.post(f"{url(0)}/contas/0/sacar", json={"valor": 0.2}, headers=h(ana))
    rel.checar("saques de 0,10 e 0,20 -> 124,90 e 124,70 (sem erro de ponto flutuante)",
               r1.json().get("saldo") == 124.9 and r2.json().get("saldo") == 124.7, f"{r1.text} {r2.text}")
    r = httpx.post(f"{url(0)}/contas/0/sacar", json={"valor": 1000}, headers=h(ana))
    # Sprint 4 (S4-D8): saque acima do disponível passou de 400 para 422.
    rel.checar("saque acima do saldo -> 422 'Saldo insuficiente.'",
               r.status_code == 422 and r.json()["detail"] == "Saldo insuficiente.")
    r = httpx.post(f"{url(0)}/contas/0/depositar", json={"valor": -5}, headers=h(ana))
    rel.checar("depósito negativo -> 422", r.status_code == 422)

    # --- transferências locais ----------------------------------------------
    chave_local = str(uuid.uuid4())
    r = httpx.post(f"{url(0)}/transferencias", json={"idOrigem": 0, "idDestino": 3, "valor": 20},
                   headers=h(ana, **{"Idempotency-Key": chave_local}))
    rel.checar("transferência local 0->3 (mesma agência)", "mesma agência" in r.json().get("mensagem", ""), r.text)
    r = httpx.post(f"{url(0)}/transferencias", json={"idOrigem": 0, "idDestino": 3, "valor": 20},
                   headers=h(ana, **{"Idempotency-Key": chave_local}))
    rel.checar("reenvio da transferência local com a mesma chave não transfere de novo",
               saldo(0, 0, ana) == 104.7 and saldo(0, 3, ana) == 70, f"{saldo(0, 0, ana)} / {saldo(0, 3, ana)}")
    r = httpx.post(f"{url(0)}/transferencias", json={"idOrigem": 0, "idDestino": 9, "valor": 5}, headers=h(ana))
    debitos = [e for e in eventos(0) if e["tipo"] == "TRANSFERENCIA_DEBITO" and e["detalhes"]["idDestino"] == 9]
    rel.checar("destino local inexistente -> 404 sem débito (Sprint 3: conferido antes de debitar; "
               "no Sprint 2 havia débito + estorno)",
               r.status_code == 404 and saldo(0, 0, ana) == 104.7 and not debitos)
    r = httpx.post(f"{url(0)}/transferencias", json={"idOrigem": 0, "idDestino": 3, "valor": 9999}, headers=h(ana))
    rel.checar("transferência acima do saldo -> 400", r.status_code == 400)
    r = httpx.post(f"{url(0)}/transferencias", json={"idOrigem": 0, "idDestino": 0, "valor": 1}, headers=h(ana))
    rel.checar("origem == destino -> 400", r.status_code == 400)

    # --- transferência entre agências ----------------------------------------
    chave = str(uuid.uuid4())
    r1 = httpx.post(f"{url(0)}/transferencias", json={"idOrigem": 0, "idDestino": 1, "valor": 30},
                    headers=h(ana, **{"Idempotency-Key": chave}))
    rel.checar("transferência 0->1 entre agências publicada (200)", r1.status_code == 200,
               r1.json().get("mensagem", ""))
    esperou(rel, "crédito assíncrono aplicado: conta 1 = 40", lambda: saldo(1, 1, bruno) == 40)
    r2 = httpx.post(f"{url(0)}/transferencias", json={"idOrigem": 0, "idDestino": 1, "valor": 30},
                    headers=h(ana, **{"Idempotency-Key": chave}))
    time.sleep(1)
    rel.checar("reenvio com a mesma Idempotency-Key devolve a mesma resposta e não debita de novo",
               r2.json() == r1.json() and saldo(0, 0, ana) == 74.7 and saldo(1, 1, bruno) == 40)
    # Sprint 3: o messageId é derivado da chave e do usuário (a mesma chave usada
    # por duas pessoas não colide no consumidor).
    mid = _id_mensagem("ana", chave)
    debito = next(e for e in eventos(0) if e["tipo"] == "TRANSFERENCIA_DEBITO" and e["detalhes"]["messageId"] == mid)
    credito = next((e for e in eventos(1) if e["tipo"] == "TRANSFERENCIA_CREDITO_REMOTO"), None)
    rel.checar("vetor do crédito na agência 1 é posterior ao do débito na agência 0 (causalidade)",
               credito is not None and all(a <= b for a, b in zip(debito["timestampVetorial"], credito["timestampVetorial"])),
               f"débito {debito['timestampVetorial']} -> crédito {credito and credito['timestampVetorial']}")

    ext = httpx.get(f"{url(0)}/contas/0/extrato", headers=h(ana)).json()["eventos"]
    rel.checar("extrato da conta 0 traz eventos com timestampVetorial",
               len(ext) >= 5 and all(len(e["timestampVetorial"]) == 3 for e in ext), f"{len(ext)} eventos")

    # --- destino fora do ar: mensagem retida --------------------------------
    vetor_antes = httpx.get(f"{url(1)}/health").json()["vetor"]
    c.derrubar(1)
    # Sprint 4: as contas sobrevivem ao reinício (estado em disco). A conta ausente
    # da DLQ passa a ser a 7, que nunca existiu (antes era a 4, que sumia da memória).
    r = httpx.post(f"{url(0)}/transferencias", json={"idOrigem": 0, "idDestino": 7, "valor": 5}, headers=h(ana))
    rel.checar("agência 1 fora do ar: transferência 0->7 ainda responde 200", r.status_code == 200)
    linha = linha_fila("fila-agencia-1", "1")
    rel.checar("ver_filas.py mostra 1 mensagem retida em fila-agencia-1", linha.split()[1:2] == ["1"], linha.strip())

    # --- volta (a conta 7 não existe) -> 3 tentativas -> DLQ ----------------
    c.subir(1)
    vetor_depois = httpx.get(f"{url(1)}/health").json()["vetor"]
    rel.checar("agência 1 reiniciada reconstrói o relógio do log (vetor não volta a zero)",
               all(b >= a for a, b in zip(vetor_antes, vetor_depois)), f"{vetor_antes} -> {vetor_depois}")
    esperou(rel, "agência 1 volta, a conta 7 não existe e a mensagem vai para a DLQ",
            lambda: any(e["tipo"] == "CREDITO_REMOTO_DLQ" for e in eventos(1)), timeout=15)
    tentativas = [e for e in eventos(1) if e["tipo"] == "CREDITO_REMOTO_FALHOU"]
    rel.checar("3 tentativas (CREDITO_REMOTO_FALHOU) antes da DLQ", len(tentativas) == 3, str(len(tentativas)))
    linha = linha_fila("fila-agencia-1.dlq", "1")
    rel.checar("fila-agencia-1.dlq com 1 mensagem", linha.split()[1:2] == ["1"], linha.strip())

    # --- mesclar_logs -------------------------------------------------------
    m = subprocess.run([str(PYTHON), "mesclar_logs.py"], cwd=AGENCIA, capture_output=True, text=True)
    causais = re.search(r"Pares CAUSAIS .*\((\d+)\)", m.stdout)
    concorrentes = re.search(r"Pares de eventos CONCORRENTES .*\((\d+)\)", m.stdout)
    rel.checar("mesclar_logs.py: 1 par causal débito->crédito (o 0->1; o 0->7 foi para a DLQ) com o messageId certo",
               m.returncode == 0 and causais and causais.group(1) == "1" and mid in m.stdout,
               causais.group(0) if causais else m.stderr[-200:])
    rel.checar("mesclar_logs.py lista a seção de pares concorrentes", bool(concorrentes),
               concorrentes.group(0) if concorrentes else "")

    # --- conciliação final de saldos ------------------------------------------
    finais = {0: saldo(0, 0, ana), 3: saldo(0, 3, ana), 1: saldo(1, 1, bruno), 4: saldo(1, 4, bruno)}
    rel.checar("conciliação: conta 0 = 100+25-0,1-0,2-20-30-5 = 69,70 (o débito do 0->7 não volta: dívida do Sprint 2, "
               "resolvida pelo 2PC na Fase 3); conta 3 = 50+20 = 70; conta 1 = 10+30 = 40 e conta 4 = 0, mantidas "
               "depois do reinício da agência 1 (estado em disco, Sprint 4)",
               finais == {0: 69.7, 3: 70.0, 1: 40.0, 4: 0.0}, str(finais))


def main(caminho_relatorio: str | None) -> int:
    rel = Relatorio("E2E de regressão dos Sprints 1 e 2")
    Cluster.limpar_logs()
    Cluster.limpar_filas()
    try:
        with Cluster() as c:
            roteiro(rel, c)
    except Exception:
        rel.checar("roteiro executou até o fim sem exceção", False, traceback.format_exc()[-400:])
    rel.nota("Saídas das agências em /tmp/iceibank-e2e/agencia-N.out; logs em agencia/data/.")
    if caminho_relatorio:
        rel.gravar(RAIZ / caminho_relatorio)
    print(f"\nFalhas: {rel.falhas}")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
