"""E2E da Fase 5: renúncia da líder (funcionalidade adicional, D23/D26), com as 3
agências reais, o PowerShell (pwsh) e o app no Flutter web.

1. Backend pelo PowerShell: o operador pede a renúncia da Agência 2; mede quanto
   tempo a 1 leva para assumir e a 2 para retomar; confere a época nas 3.
2. Erros: 401 sem token, 403 para cliente, 409 em quem não é líder, 429 no cooldown.
3. Operações bancárias continuam durante a renúncia.
4. App (Playwright): o operador pede pelo painel; print funcionalidade-adicional.png.
5. 409 quando ninguém pode assumir (só a 2 no ar).
6. historico_lideranca.py mostra a renúncia.

Uso (de dentro de agencia/): .venv/bin/python ../e2e/fase5_renuncia.py docs/sprint3/e2e/fase5-renuncia.md
Pré-requisito: app_mobile/build/web (flutter build web --release --no-web-resources-cdn --dart-define=E2E=true)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cluster import AGENCIA, PYTHON, RAIZ, Cluster, Relatorio, esperar, url  # noqa: E402
from fase1_bully import pwsh  # noqa: E402

NODE_PATH = "/opt/node-tools/node_modules"
# Os prints do Sprint 3 já entregues ficam intactos: numa regressão posterior
# (E2E_PRINTS=<pasta>), os prints vão para outra pasta.
PRINTS = Path(os.environ["E2E_PRINTS"]) if os.environ.get("E2E_PRINTS") else RAIZ / "docs" / "sprint3" / "e2e" / "prints"


def estado(i: int) -> dict | None:
    try:
        return httpx.get(f"{url(i)}/bully/lider", timeout=1).json()
    except (httpx.HTTPError, ValueError):
        return None


def todas_com(lider: int, ids=(0, 1, 2)) -> bool:
    es = [estado(i) for i in ids]
    return all(e and e["liderAtual"] == lider and not e["emEleicao"] for e in es) and len({e["epoca"] for e in es}) == 1


def token(usuario: str) -> str:
    return httpx.post(f"{url(0)}/auth/login", json={"usuario": usuario, "senha": f"senha-{usuario}"}).json()["token"]


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E da Fase 5: renúncia da líder (funcionalidade adicional)")
    Cluster.limpar_logs()
    Cluster.limpar_filas()
    PRINTS.mkdir(parents=True, exist_ok=True)
    web = subprocess.Popen([sys.executable, "-m", "http.server", "5600"], cwd=RAIZ / "app_mobile" / "build" / "web",
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        with Cluster() as c:
            for i in range(3):
                c.subir(i)
            esperar(lambda: todas_com(2), timeout=20, descricao="eleição inicial")
            e0 = estado(2)["epoca"]
            rel.nota(f"Subida: Agência 2 líder na época {e0}. Prazo da renúncia: 15 s; intervalo mínimo entre "
                     "renúncias da mesma agência: 30 s depois do fim (valores padrão do config).")

            # ---------------------------------------------- 1. pelo PowerShell
            tela = pwsh(
                "$PSStyle.OutputRendering = 'PlainText'; Get-Date; "
                "$t = (Invoke-RestMethod -Method Post -Uri http://localhost:4000/auth/login -ContentType 'application/json' "
                "-Body '{\"usuario\":\"operador\",\"senha\":\"senha-operador\"}').token; "
                "Invoke-RestMethod -Method Post -Uri http://localhost:4002/bully/renunciar "
                "-Headers @{Authorization = \"Bearer $t\"} | Format-List | Out-String -Width 220")
            t0 = time.monotonic()
            rel.anexar("PowerShell: o operador pede a renúncia da Agência 2", tela)
            rel.checar("POST /bully/renunciar (operador) na líder 2 → 200 e a 2 passa a recusar a liderança",
                       "renunciou à liderança" in tela and "recusandoLideranca     : True" in tela, tela[-300:])
            ok1 = True
            try:
                esperar(lambda: todas_com(1), timeout=15, passo=0.1, descricao="1 assume")
            except AssertionError:
                ok1 = False
            t_assume = time.monotonic() - t0
            rel.checar(f"a Agência 1 assume nas 3 agências em {t_assume:.1f} s (pelo heartbeat de 3 s)", ok1,
                       json.dumps([estado(i) for i in range(3)], ensure_ascii=False))
            rel.checar(f"época sobe para {e0 + 1}, igual nas 3", {estado(i)["epoca"] for i in range(3)} == {e0 + 1})
            e2 = estado(2)
            rel.checar("a Agência 2 continua no ar, aceitou a 1 (ID menor) e mostra o tempo que falta",
                       e2["liderAtual"] == 1 and e2["recusandoLideranca"] and e2["recusaRestanteSegundos"] > 0, json.dumps(e2))

            # ---------------------------------------------- 3. banco continua
            ta = token("ana")
            r = httpx.post(f"{url(0)}/contas", json={"id": 0, "saldoInicial": 100}, headers={"Authorization": f"Bearer {ta}"})
            r2 = httpx.post(f"{url(0)}/contas/0/depositar", json={"valor": 5}, headers={"Authorization": f"Bearer {ta}"})
            rel.checar("durante a renúncia, criar conta e depositar funcionam normalmente (a líder não coordena o banco)",
                       r.status_code == 201 or r.status_code == 200 and r2.status_code == 200 and r2.json()["saldo"] == 105,
                       f"{r.status_code} {r2.status_code} {r2.text[:120]}")

            ok2 = True
            try:
                esperar(lambda: todas_com(2) and estado(2)["epoca"] == e0 + 2, timeout=25, passo=0.1, descricao="2 retoma")
            except AssertionError:
                ok2 = False
            t_retoma = time.monotonic() - t0
            rel.checar(f"no fim do prazo a Agência 2 retoma sozinha ({t_retoma:.1f} s depois do pedido), época {e0 + 2} nas 3",
                       ok2, json.dumps([estado(i) for i in range(3)], ensure_ascii=False))
            rel.nota(f"Medição (pwsh): a 1 assumiu {t_assume:.1f} s depois do pedido; a 2 retomou {t_retoma:.1f} s depois "
                     "(prazo de 15 s + a eleição dela).")

            # ---------------------------------------------- 2. erros
            r = httpx.post(f"{url(2)}/bully/renunciar")
            rel.checar("sem token → 401", r.status_code == 401, r.text)
            tela = pwsh(
                "$PSStyle.OutputRendering = 'PlainText'; "
                "$t = (Invoke-RestMethod -Method Post -Uri http://localhost:4000/auth/login -ContentType 'application/json' "
                "-Body '{\"usuario\":\"ana\",\"senha\":\"senha-ana\"}').token; "
                "try { Invoke-RestMethod -Method Post -Uri http://localhost:4002/bully/renunciar "
                "-Headers @{Authorization = \"Bearer $t\"} } catch { "
                "'HTTP ' + $_.Exception.Response.StatusCode.value__; ($_.ErrorDetails.Message | ConvertFrom-Json).detail }")
            rel.anexar("PowerShell: a ana (cliente) tenta pedir a renúncia", tela)
            rel.checar("cliente (ana) → 403 \"Só um operador pode pedir a renúncia da líder.\"",
                       "HTTP 403" in tela and "Só um operador" in tela, tela)
            to = token("operador")
            r = httpx.post(f"{url(0)}/bully/renunciar", headers={"Authorization": f"Bearer {to}"})
            rel.checar("operador na Agência 0 (não é a líder) → 409 dizendo quem é a líder",
                       r.status_code == 409 and "não é a líder" in r.json()["detail"], r.text)
            r = httpx.post(f"{url(2)}/bully/renunciar", headers={"Authorization": f"Bearer {to}"})
            rel.checar("operador na 2 logo depois de ela retomar → 429 com Retry-After (cooldown)",
                       r.status_code == 429 and int(r.headers.get("Retry-After", "0")) >= 1, f"{r.status_code} {r.text} "
                       f"Retry-After={r.headers.get('Retry-After')}")
            espera = int(r.headers.get("Retry-After", "30")) + 1
            rel.checar("o 429 não mexeu na liderança", todas_com(2) and estado(2)["epoca"] == e0 + 2)

            # ---------------------------------------------- 4. app
            rel.nota(f"Esperando {espera} s (fim do cooldown) para o pedido pelo app...")
            time.sleep(espera)
            saida = Path(tempfile.mkdtemp()) / "app.json"
            subprocess.run(["node", str(RAIZ / "e2e" / "fase5_renuncia.js"), str(saida), str(PRINTS), str(e0 + 2)],
                           env={**os.environ, "NODE_PATH": NODE_PATH}, timeout=300)
            for item in json.loads(saida.read_text()):
                if item.get("nota"):
                    rel.nota(item["descricao"])
                else:
                    rel.checar("App: " + item["descricao"], item["ok"], item["detalhe"])
            rel.checar(f"backend depois do app: Agência 2 líder na época {e0 + 4} nas 3",
                       todas_com(2) and estado(2)["epoca"] == e0 + 4, json.dumps([estado(i) for i in range(3)]))

            # ---------------------------------------------- 5. ninguém pode assumir
            # ---------------------------------------------- 5a. reinício no meio
            r = httpx.post(f"{url(2)}/bully/renunciar", headers={"Authorization": f"Bearer {to}"})
            if r.status_code == 429:
                time.sleep(int(r.headers.get("Retry-After", "30")) + 1)
                r = httpx.post(f"{url(2)}/bully/renunciar", headers={"Authorization": f"Bearer {to}"})
            rel.checar("nova renúncia da 2 (depois do cooldown) → 200", r.status_code == 200, r.text[:200])
            t_ren = time.monotonic()
            esperar(lambda: todas_com(1), timeout=10, descricao="1 assume")
            c.derrubar(2)
            c.subir(2)
            time.sleep(2)
            e2 = estado(2)
            rel.checar("a 2 reinicia no meio da renúncia e continua recusando (lido do log): a 1 segue líder",
                       e2 and e2["recusandoLideranca"] and estado(0)["liderAtual"] == 1 and estado(1)["liderAtual"] == 1,
                       json.dumps(e2))
            esperar(lambda: todas_com(2), timeout=25, descricao="2 retoma no fim do prazo")
            dt = time.monotonic() - t_ren
            rel.checar(f"e retoma só no fim do prazo original de 15 s ({dt:.1f} s depois do pedido, com o reinício no meio)",
                       14 <= dt <= 20, f"{dt:.1f} s")
            r = httpx.post(f"{url(2)}/bully/renunciar", headers={"Authorization": f"Bearer {to}"})
            rel.checar("o cooldown também sobreviveu ao reinício → 429", r.status_code == 429, r.text[:200])

            # O cooldown (429) é conferido antes do "ninguém pode assumir" (409).
            c.derrubar(0)
            c.derrubar(1)
            esperar(lambda: (estado(2) or {}).get("liderAtual") == 2 and not estado(2)["emEleicao"], timeout=15)
            tok2 = token_em(2, "operador")
            r = httpx.post(f"{url(2)}/bully/renunciar", headers={"Authorization": f"Bearer {tok2}"})
            if r.status_code == 429:
                rel.nota(f"Cooldown ainda ativo na 2 (429); esperando {r.headers.get('Retry-After')} s para o caso do 409.")
                time.sleep(int(r.headers.get("Retry-After", "30")) + 1)
                r = httpx.post(f"{url(2)}/bully/renunciar", headers={"Authorization": f"Bearer {tok2}"})
            rel.checar("só a 2 no ar → 409 (a renúncia deixaria o sistema sem líder) e nada muda",
                       r.status_code == 409 and "sem líder" in r.json()["detail"] and estado(2)["liderAtual"] == 2, r.text)

            # ---------------------------------------------- 6. histórico
            hist = subprocess.run([str(PYTHON), "historico_lideranca.py"], cwd=AGENCIA, capture_output=True, text=True,
                                  env={**os.environ, "TZ": "America/Sao_Paulo"}).stdout
            linha = "\n".join(l for l in hist.splitlines() if "renúncia" in l or "é a líder" in l or "Total" in l)
            rel.anexar("historico_lideranca.py (linha do tempo e resumo)", linha)
            rel.checar("historico_lideranca.py mostra as três renúncias da Agência 2 (pwsh, app e a do reinício) na linha do tempo",
                       hist.count("renúncia: Agência 2 deixou a liderança") == 3 and "3 renúncias" in hist, linha[-400:])
    except Exception:
        rel.checar("roteiro executou até o fim", False, traceback.format_exc())
    finally:
        web.terminate()
    rel.nota(f"Prints em {PRINTS.relative_to(RAIZ) if PRINTS.is_relative_to(RAIZ) else PRINTS}: funcionalidade-adicional.png e -cooldown.png "
             "(Flutter web no Chromium; não são do Android).")
    if caminho:
        rel.gravar(RAIZ / caminho)
    print(f"\nFalhas: {rel.falhas}")
    return 1 if rel.falhas else 0


def token_em(i: int, usuario: str) -> str:
    return httpx.post(f"{url(i)}/auth/login", json={"usuario": usuario, "senha": f"senha-{usuario}"}).json()["token"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
