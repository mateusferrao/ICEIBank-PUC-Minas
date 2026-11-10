"""E2E da Fase 2: sincronização offline-first no backend (Parte E), com as 3
agências reais e RabbitMQ real.

- Tarefa 9.5 executada no PowerShell real, com Invoke-RestMethod. A saída vai
  anexada ao relatório e é o conteúdo da evidência conflito-sincronizacao.png.
- Medição de antes e depois (D21): eventos que não têm relação com a conta (outra
  conta, eleição de líder) avançam o vetor da agência. Com a comparação do
  roteiro (vetor da agência) isso daria 409; com o vetor da conta, não dá.
- Idempotência (D22), transferência pelo sync (D25), GET /contas, erros e
  conciliação de saldos.

Uso (de dentro de agencia/): .venv/bin/python ../e2e/fase2_sync.py docs/sprint3/e2e/fase2-sync.md
"""
from __future__ import annotations

import subprocess
import sys
import time
import traceback
import uuid
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cluster import AGENCIA, RAIZ, Cluster, Relatorio, esperar, url  # noqa: E402

sys.path.insert(0, str(AGENCIA))
from src.services.vetorial import comparar  # noqa: E402

PS_9_5 = r'''
$PSStyle.OutputRendering = "PlainText"
Get-Date
$login = Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}'
$h = @{ Authorization = "Bearer $($login.token)" }

"--- 1. Cria a conta 30 e consulta: a resposta agora traz vetorAtual"
Invoke-RestMethod -Uri "http://localhost:4000/contas" -Method Post -Headers $h -ContentType "application/json" -Body '{"id":30,"saldoInicial":100}' | Out-Null
$conta = Invoke-RestMethod -Uri "http://localhost:4000/contas/30" -Method Get -Headers $h
$conta | Format-List
$vetorAntigo = $conta.vetorAtual

"--- 2. Deposito direto (mudanca 'enquanto o app estava offline')"
Invoke-RestMethod -Uri "http://localhost:4000/contas/30/depositar" -Method Post -Headers $h -ContentType "application/json" -Body '{"valor":10}' | Format-List

"--- 3. Sincroniza com o vetor ANTIGO ($($vetorAntigo -join ',')): esperado 409"
$corpo = @{ tipo = "DEPOSITO"; valor = 25; vetorConhecido = $vetorAntigo } | ConvertTo-Json -Compress
try {
  Invoke-RestMethod -Uri "http://localhost:4000/contas/30/sincronizar" -Method Post -Headers $h -ContentType "application/json" -Body $corpo
} catch {
  "HTTP " + [int]$_.Exception.Response.StatusCode
  $conflito = $_.ErrorDetails.Message | ConvertFrom-Json
  $conflito | Format-List erro, relacao, vetorConhecido, vetorAtual
  "contaAtual: " + ($conflito.contaAtual | ConvertTo-Json -Compress)
}

"--- 5. Sincroniza de novo com o vetorAtual do 409: esperado sucesso"
$corpo = @{ tipo = "DEPOSITO"; valor = 25; vetorConhecido = $conflito.vetorAtual } | ConvertTo-Json -Compress
Invoke-RestMethod -Uri "http://localhost:4000/contas/30/sincronizar" -Method Post -Headers $h -ContentType "application/json" -Body $corpo | Format-List
'''


def login(i: int, u: str, s: str) -> dict:
    t = httpx.post(f"{url(i)}/auth/login", json={"usuario": u, "senha": s}).json()["token"]
    return {"Authorization": f"Bearer {t}"}


def sync(i, conta, h, tipo, valor, vetor, chave=None, **extra):
    hh = {**h, **({"Idempotency-Key": chave} if chave else {})}
    return httpx.post(f"{url(i)}/contas/{conta}/sincronizar", headers=hh,
                      json={"tipo": tipo, "valor": valor, "vetorConhecido": vetor, **extra})


def conta(i, n, h):
    return httpx.get(f"{url(i)}/contas/{n}", headers=h).json()


def roteiro(rel: Relatorio, c: Cluster) -> None:
    for i in range(3):
        c.subir(i)
    esperar(lambda: all(httpx.get(f"{url(i)}/bully/lider").json()["liderAtual"] == 2 for i in range(3)),
            timeout=15, descricao="eleição")

    # ------------------------------------------------------------ tarefa 9.5
    saida = subprocess.run(["pwsh", "-NoProfile", "-c", PS_9_5], capture_output=True, text=True, timeout=120,
                           env={"TZ": "America/Sao_Paulo", "POWERSHELL_TELEMETRY_OPTOUT": "1",
                                "PATH": "/usr/bin:/bin", "HOME": "/root"})
    tela = saida.stdout + saida.stderr
    rel.anexar("Tarefa 9.5 no PowerShell (Invoke-RestMethod real)", tela)
    rel.checar("9.5 passo 1: GET /contas/30 traz vetorAtual", "vetorAtual" in tela)
    rel.checar("9.5 passo 3: sincronizar com o vetor antigo devolve 409 com erro, vetorConhecido, vetorAtual e contaAtual",
               "HTTP 409" in tela and "Conflito detectado" in tela and "contaAtual" in tela)
    h = login(0, "ana", "senha-ana")
    rel.checar("9.5 passo 5: sincronizar com o vetorAtual do 409 aplica; saldo final 100 + 10 + 25 = 135",
               conta(0, 30, h)["saldo"] == 135, str(conta(0, 30, h)["saldo"]))

    # ------------------------------- D21: medição antes e depois (por conta x agência)
    httpx.post(f"{url(0)}/contas", headers=h, json={"id": 0, "saldoInicial": 100})
    httpx.post(f"{url(0)}/contas", headers=h, json={"id": 3, "saldoInicial": 0})
    v_conta = conta(0, 0, h)["vetorAtual"]
    v_agencia = httpx.get(f"{url(0)}/health").json()["vetor"]
    httpx.post(f"{url(0)}/contas/3/depositar", headers=h, json={"valor": 7})       # outra conta
    c.derrubar(2)                                                                  # eleição: mexe no relógio
    esperar(lambda: httpx.get(f"{url(0)}/bully/lider").json()["liderAtual"] == 1, timeout=15, descricao="eleição")
    c.subir(2)
    esperar(lambda: httpx.get(f"{url(0)}/bully/lider").json()["liderAtual"] == 2, timeout=15, descricao="retomada")
    v_agencia_depois = httpx.get(f"{url(0)}/health").json()["vetor"]
    relacao_roteiro = comparar(v_agencia, v_agencia_depois)
    r = sync(0, 0, h, "DEPOSITO", 10, v_conta)
    rel.checar("D21: depósito em OUTRA conta + eleição de líder não causam 409 na conta 0 (vetor da conta)",
               r.status_code == 200 and r.json()["saldo"] == 110, f"HTTP {r.status_code}")
    rel.checar("D21: a comparação do roteiro (vetor da agência) teria recusado (relação != IGUAIS)",
               relacao_roteiro != "IGUAIS", f"agência {v_agencia} -> {v_agencia_depois} ({relacao_roteiro})")
    rel.nota(f"Medição D21: vetor da agência 0 foi de {v_agencia} para {v_agencia_depois} só com um depósito "
             f"na conta 3 e uma eleição de líder ({relacao_roteiro}: o exemplo do roteiro daria 409). O vetor da "
             f"conta 0 continuou {v_conta}, e a sincronização foi aplicada (HTTP 200).")

    # ------------------------------------------------------- encadeamento
    v = conta(0, 0, h)["vetorAtual"]
    r1 = sync(0, 0, h, "DEPOSITO", 5, v, "fila-1")
    r2 = sync(0, 0, h, "SAQUE", 15, r1.json()["vetorAtual"], "fila-2")
    rel.checar("duas pendências encadeadas (vetor da resposta anterior) aplicam sem 409",
               r1.status_code == r2.status_code == 200 and r2.json()["saldo"] == 100)

    # -------------------------------------------------- idempotência (D22)
    chave = str(uuid.uuid4())
    v = conta(0, 0, h)["vetorAtual"]
    online = httpx.post(f"{url(0)}/contas/0/depositar", headers={**h, "Idempotency-Key": chave}, json={"valor": 20})
    fila = sync(0, 0, h, "DEPOSITO", 20, v, chave)
    rel.checar("D22: /depositar com timeout reenviado pela fila (/sincronizar, mesma chave) aplica uma vez só",
               online.status_code == fila.status_code == 200 and fila.json() == online.json()
               and conta(0, 0, h)["saldo"] == 120)
    rel.checar("mesma chave com outra operação -> 422", sync(0, 0, h, "SAQUE", 20, v, chave).status_code == 422)

    # ------------------------------------------- transferência pelo sync (D25)
    hb = login(1, "bruno", "senha-bruno")
    httpx.post(f"{url(1)}/contas", headers=hb, json={"id": 1, "saldoInicial": 0})
    v = conta(0, 0, h)["vetorAtual"]
    r = sync(0, 0, h, "TRANSFERENCIA", 30, v, "tr-1", idDestino=1)
    esperar(lambda: conta(1, 1, hb)["saldo"] == 30, timeout=10, descricao="crédito remoto")
    rel.checar("D25: transferência sincronizada da conta 0 (agência 0) para a 1 (agência 1, via RabbitMQ)",
               r.status_code == 200 and r.json()["saldo"] == 90, r.json().get("mensagem", ""))
    r = sync(0, 0, h, "TRANSFERENCIA", 30, v, "tr-1", idDestino=1)
    time.sleep(1)
    rel.checar("reenvio da transferência sincronizada não transfere de novo",
               r.status_code == 200 and conta(0, 0, h)["saldo"] == 90 and conta(1, 1, hb)["saldo"] == 30)
    v1 = conta(1, 1, hb)["vetorAtual"]
    rel.checar("o crédito recebido mudou o vetor da conta 1 (um sync com vetor anterior daria 409)",
               sync(1, 1, hb, "DEPOSITO", 1, [0, 0, 0]).status_code == 409 and v1 != [0, 0, 0])

    # ----------------------------------------------------------------- erros
    v = conta(0, 0, h)["vetorAtual"]
    codigos = {
        "sem token": httpx.post(f"{url(0)}/contas/0/sincronizar",
                                json={"tipo": "DEPOSITO", "valor": 1, "vetorConhecido": v}).status_code,
        "conta de outro dono": sync(1, 1, h, "DEPOSITO", 1, v1).status_code,
        "conta inexistente": sync(0, 99, h, "DEPOSITO", 1, v).status_code,
        "saldo insuficiente": sync(0, 0, h, "SAQUE", 10_000, v).status_code,
        "tipo inválido": sync(0, 0, h, "PIX", 1, v).status_code,
        "vetor de tamanho errado": sync(0, 0, h, "DEPOSITO", 1, [1, 2]).status_code,
        "valor infinito": httpx.post(f"{url(0)}/contas/0/sincronizar", headers={**h, "Content-Type": "application/json"},
                                     content=b'{"tipo":"DEPOSITO","valor":1e400,"vetorConhecido":[0,0,0]}').status_code,
        "transferência sem destino": sync(0, 0, h, "TRANSFERENCIA", 1, v).status_code,
    }
    esperado = {"sem token": 401, "conta de outro dono": 403, "conta inexistente": 404, "saldo insuficiente": 400,
                "tipo inválido": 422, "vetor de tamanho errado": 422, "valor infinito": 422,
                "transferência sem destino": 422}
    rel.checar("erros do /sincronizar: 401, 403, 404, 400 e 422 nos casos certos", codigos == esperado, str(codigos))
    r = sync(1, 1, h, "DEPOSITO", 1, [0, 0, 0])
    rel.checar("403 não vaza saldo nem contaAtual de quem não é dono", "saldo" not in r.text and "contaAtual" not in r.text)

    # ----------------------------------------------------------- GET /contas
    ids = {}
    for i in range(3):
        resp = httpx.get(f"{url(i)}/contas", headers=h).json()
        ids[i] = [x["id"] for x in resp["contas"]]
    rel.checar("GET /contas em cada agência lista só as contas de ana daquela partição",
               ids == {0: [0, 3, 30], 1: [], 2: []}, str(ids))

    # ------------------------------------------------------------- conciliação
    finais = {30: conta(0, 30, h)["saldo"], 0: conta(0, 0, h)["saldo"], 3: conta(0, 3, h)["saldo"],
              1: conta(1, 1, hb)["saldo"]}
    rel.checar("conciliação: conta 30 = 135; conta 0 = 100+10+5-15+20-30 = 90; conta 3 = 7; conta 1 = 30",
               finais == {30: 135, 0: 90, 3: 7, 1: 30}, str(finais))


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E da Fase 2: sincronização offline-first no backend (agências reais)")
    Cluster.limpar_logs()
    Cluster.limpar_filas()
    try:
        with Cluster() as c:
            roteiro(rel, c)
    except Exception:
        rel.checar("roteiro executou até o fim sem exceção", False, traceback.format_exc()[-600:])
    if caminho:
        rel.gravar(RAIZ / caminho)
    print(f"\nFalhas: {rel.falhas}")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
