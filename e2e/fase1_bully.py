"""E2E da Fase 1: Bully, heartbeat e histórico, com as 3 agências reais.

Roda as tarefas 5.4, 6.3 e 7.2 do roteiro e os casos de borda apontados nas
revisões. Também mede os números que as respostas 5.5, 6.4 e 7.3 precisam.

As consultas a /bully/lider usam o comando do roteiro (Invoke-RestMethod),
executado de verdade no PowerShell (pwsh). A saída real vai anexada ao relatório.

Uso (de dentro de agencia/): .venv/bin/python ../e2e/fase1_bully.py docs/sprint3/e2e/fase1-bully.md
"""
from __future__ import annotations

import json
import statistics
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cluster import AGENCIA, PYTHON, RAIZ, SAIDA, Cluster, Relatorio, esperar, eventos, url  # noqa: E402

sys.path.insert(0, str(AGENCIA))
from dotenv import load_dotenv  # noqa: E402

from src import config  # noqa: E402

load_dotenv(RAIZ / ".env")  # o mesmo TOKEN_INTERNO que as agências leem
INTERNO = {"x-token-interno": config.token_interno()}


def lider(i: int):
    try:
        return httpx.get(f"{url(i)}/bully/lider", timeout=1).json()
    except (httpx.HTTPError, ValueError):
        return None


def lideres(ids) -> dict:
    return {i: (lider(i) or {}).get("liderAtual") for i in ids}


def estavel(ids, alvo) -> bool:
    estados = [lider(i) for i in ids]
    return (all(e and e["liderAtual"] == alvo and not e["emEleicao"] for e in estados)
            and len({e["epoca"] for e in estados}) == 1)


def pwsh(script: str) -> str:
    r = subprocess.run(["pwsh", "-NoProfile", "-c", script], capture_output=True, text=True, timeout=60,
                       env={"TZ": "America/Sao_Paulo", "POWERSHELL_TELEMETRY_OPTOUT": "1", "PATH": "/usr/bin:/bin",
                            "HOME": "/root"})
    return r.stdout + r.stderr


def pwsh_lider(ids) -> tuple[dict, str]:
    """Os comandos da tarefa 5.4, no PowerShell real. Devolve (dados, saída da tela)."""
    tela = pwsh("$PSStyle.OutputRendering = 'PlainText'; Get-Date; " + "; ".join(
        f'Invoke-RestMethod -Uri "http://localhost:{4000 + i}/bully/lider" -Method Get | Format-Table' for i in ids))
    dados = json.loads(pwsh("@{" + "; ".join(
        f'a{i}=(Invoke-RestMethod -Uri "http://localhost:{4000 + i}/bully/lider" -Method Get)' for i in ids)
        + "} | ConvertTo-Json -Compress"))
    return {int(k[1:]): v["liderAtual"] for k, v in dados.items()}, tela


def contar(tipo: str, ids=(0, 1, 2)) -> int:
    return sum(1 for i in ids for e in eventos(i) if e["tipo"] == tipo)


def historico() -> str:
    return subprocess.run([str(PYTHON), "historico_lideranca.py"], cwd=AGENCIA, capture_output=True, text=True,
                          env={"TZ_HISTORICO": "America/Sao_Paulo", "PATH": "/usr/bin:/bin"}).stdout


def cenario_roteiro(rel: Relatorio, c: Cluster) -> None:
    """5.4 -> 6.3 -> religar -> 7.2, do jeito que o aluno faz: 3 terminais abertos
    com alguns segundos de diferença, logs limpos."""
    Cluster.limpar_logs()
    for i in range(3):
        c.subir(i)
        time.sleep(2)
    esperar(lambda: estavel(range(3), 2), timeout=15, descricao="convergência na 2")
    visao, tela = pwsh_lider(range(3))
    rel.checar("5.4 (subida em 3 terminais, 2 s de intervalo): Invoke-RestMethod nas 3 dizem liderAtual = 2",
               visao == {0: 2, 1: 2, 2: 2}, str(visao))
    rel.anexar("Tarefa 5.4: Invoke-RestMethod nas 3 agências (pwsh real)", tela)
    tornou = [e["detalhes"]["idAgencia"] for i in range(3) for e in eventos(i) if e["tipo"] == "TORNOU_LIDER"]
    rel.checar("5.4 passo 4: a subida escalonada mostra mais de um TORNOU_LIDER antes de convergir (0, 1, 2)",
               sorted(tornou) == [0, 1, 2], f"TORNOU_LIDER de {sorted(tornou)}")

    c.derrubar(2)
    t0 = time.monotonic()
    esperar(lambda: estavel((0, 1), 1), timeout=15, passo=0.05, descricao="failover")
    visao, tela = pwsh_lider((0, 1))
    rel.checar("6.3: líder 2 derrubada -> Invoke-RestMethod nas 2 restantes dizem liderAtual = 1",
               visao == {0: 1, 1: 1}, f"{visao}, em {time.monotonic() - t0:.2f}s")
    rel.anexar("Tarefa 6.3: depois de derrubar a líder 2 (pwsh real)", tela)

    c.subir(2)
    esperar(lambda: estavel(range(3), 2), timeout=15, descricao="retomada")
    rel.checar("6.3 passo 6: a 2 volta e retoma a liderança", True)

    saida = historico()
    rel.anexar("Tarefa 7.2: saída do historico_lideranca.py", saida)
    linhas = saida.split("=== Linha do tempo de líderes ===")[1].split("=== Resumo ===")[0].strip().splitlines()
    resumo = []
    for l in linhas:
        item = "queda" if "queda" in l else l.split("Agência ")[1].split()[0]
        if not resumo or resumo[-1] != item:  # 0 e 1 podem registrar a mesma queda em segundos diferentes
            resumo.append(item)
    esperado = ["0", "1", "2", "queda", "1", "2"]
    rel.checar("7.2: linha do tempo = líder inicial (0 -> 1 -> 2) -> queda -> nova líder 1 -> 2 de volta",
               resumo == esperado, " -> ".join(resumo))
    rel.checar("histórico em hora de parede sem inversões causais", "(inversões causais nesta ordem: 0)" in saida)


def roteiro(rel: Relatorio, c: Cluster) -> None:
    cenario_roteiro(rel, c)
    c.parar_todas()

    # ------------------------------------------- 5.4 em subida simultânea x5
    tempestades = []
    for rodada in range(5):
        Cluster.limpar_logs()
        t0 = time.monotonic()
        for i in range(3):
            c.subir(i, esperar=False)
        for i in range(3):
            c.esperar_pronta(i)
        esperar(lambda: estavel(range(3), 2), timeout=15, descricao="convergência")
        tempestades.append({"conv": round(time.monotonic() - t0, 2), "eleicoes": contar("ELEICAO_INICIADA"),
                            "tornou": contar("TORNOU_LIDER")})
        if rodada < 4:
            c.parar_todas()
    rel.checar("5.4 com as 3 subindo ao mesmo tempo (5 rodadas): convergem sempre na 2", True, json.dumps(tempestades))
    rel.nota("Subida simultânea (5 rodadas): " + "; ".join(
        f"rodada {n + 1}: {t['eleicoes']} ELEICAO_INICIADA e {t['tornou']} TORNOU_LIDER, estável em {t['conv']}s"
        for n, t in enumerate(tempestades)))

    # ------------------------------------------------- AC-HB e log de acesso
    vet_antes = {i: httpx.get(f"{url(i)}/health").json()["vetor"] for i in range(3)}
    n_antes = {i: len(eventos(i)) for i in range(3)}
    deslocamento = {i: (SAIDA / f"agencia-{i}.out").stat().st_size for i in range(3)}
    time.sleep(10)
    vet_depois = {i: httpx.get(f"{url(i)}/health").json()["vetor"] for i in range(3)}
    rel.checar("AC-HB: 10 s de heartbeats não mudam vetor nem log",
               vet_antes == vet_depois and n_antes == {i: len(eventos(i)) for i in range(3)},
               f"{vet_antes} -> {vet_depois}")
    def trecho(i):
        with open(SAIDA / f"agencia-{i}.out", "rb") as f:
            f.seek(deslocamento[i])
            return f.read().decode(errors="ignore")
    linhas_hb = sum(trecho(i).count('"GET /bully/lider') for i in range(3))
    rel.checar("o terminal das agências não mostra os GET /bully/lider do heartbeat (10 s, ~9 heartbeats)",
               linhas_hb == 0, f"{linhas_hb} linhas")

    # ---------------------------------------------------------- segurança
    corpo = {"origemId": 1, "vetorEnvio": [0, 1, 0], "epoca": 0}
    tok = httpx.post(f"{url(0)}/auth/login", json={"usuario": "ana", "senha": "senha-ana"}).json()["token"]
    codigos = {
        "sem token": httpx.post(f"{url(2)}/bully/eleicao", json=corpo).status_code,
        "token de usuário": httpx.post(f"{url(2)}/bully/eleicao", json=corpo,
                                       headers={"Authorization": f"Bearer {tok}"}).status_code,
        "token interno errado": httpx.post(f"{url(2)}/bully/eleicao", json=corpo, headers={
            "x-token-interno": "errado"}).status_code,
        "vetor inválido": httpx.post(f"{url(2)}/bully/eleicao", json={**corpo, "vetorEnvio": [1]},
                                     headers=INTERNO).status_code,
    }
    # Sprint 4: o JWT de serviço deu lugar ao x-token-interno (S4-D4). A checagem
    # "token de outra agência" (403) não existe mais: o segredo é o mesmo nas três.
    rel.checar("POST /bully/eleicao: 401 sem token, com token de usuário e com token interno errado; 422 vetor inválido",
               codigos == {"sem token": 401, "token de usuário": 401, "token interno errado": 401, "vetor inválido": 422},
               str(codigos))
    epoca = lider(2)["epoca"]
    r = httpx.post(f"{url(2)}/bully/coordenador", json={"liderId": 0, "vetorEnvio": [9, 0, 0], "epoca": epoca + 1},
                   headers=INTERNO)
    rel.checar("COORDENADOR forjado de ID menor (0) é recusado pela 2", r.json().get("aceito") is False, r.text)
    esperar(lambda: estavel(range(3), 2), timeout=10, descricao="reconvergência")
    rel.checar("depois do anúncio forjado, as 3 voltam a concordar na 2, numa época mais nova",
               lider(0)["epoca"] > epoca, f"época {epoca} -> {lider(0)['epoca']}")

    n_antes = contar("LIDER_NAO_RESPONDEU")
    with ThreadPoolExecutor(32) as pool:
        list(pool.map(lambda _: httpx.post(f"{url(2)}/auth/login", json={"usuario": "ana", "senha": "x"}, timeout=10),
                      range(64)))
    time.sleep(4)
    rel.checar("64 logins (Argon2) em paralelo na líder não fazem as outras acharem que ela caiu",
               contar("LIDER_NAO_RESPONDEU") == n_antes and estavel(range(3), 2))

    # ---------------------------------------------------------------- 6.3 x5
    tempos = []
    for _ in range(5):
        t0 = time.monotonic()
        c.derrubar(2)
        esperar(lambda: estavel((0, 1), 1), timeout=15, passo=0.05, descricao="failover")
        tempos.append(time.monotonic() - t0)
        c.subir(2)
        esperar(lambda: estavel(range(3), 2), timeout=15, passo=0.05, descricao="retomada")
        time.sleep(1.3)  # varia a fase do heartbeat entre as medições
    rel.checar("failover em até 8 s (heartbeat 3 s + timeout 1 s + eleição), 5 quedas da líder",
               max(tempos) <= 8, ", ".join(f"{t:.2f}s" for t in tempos))
    rel.nota(f"Failover com heartbeat de 3 s (SIGKILL na líder 2 até 0 e 1 estáveis na 1), 5 medições: "
             f"mínimo {min(tempos):.2f}s, média {statistics.mean(tempos):.2f}s, máximo {max(tempos):.2f}s. "
             "Limite teórico: até 3 s esperando o próximo heartbeat, mais a eleição.")

    # ------------- 6.4-3: líder viva mas sem responder por 6 s
    # Uma pausa só elege outra agência se durar mais que: a espera pelo próximo
    # heartbeat (0 a 3 s) + o timeout dele (1 s) + o timeout da ELEICAO enviada à
    # própria líder pausada (1 s). Se ela volta antes disso, responde OK à ELEICAO e
    # só se reanuncia (mesma época). Ou seja: de 2 s a 5 s, conforme a fase do
    # heartbeat. Com 3,5 s ou 4,5 s o teste passava ou não por sorte; 6 s > 5 s.
    antes = contar("TORNOU_LIDER")
    c.suspender(2)
    time.sleep(6)
    c.retomar(2)
    esperar(lambda: estavel(range(3), 2), timeout=15, descricao="recupera depois da lentidão")
    houve = contar("TORNOU_LIDER") - antes
    rel.checar("6.4-3: líder viva mas sem responder por 6 s gera eleição desnecessária (a 1 assume) e depois "
               "a 2 retoma", houve >= 2, f"{houve} TORNOU_LIDER (a 1 se elege, a 2 retoma)")
    rel.nota(f"Líder viva mas parada 6 s (SIGSTOP/SIGCONT, simula resposta mais lenta que o timeout): {houve} "
             "TORNOU_LIDER. As outras confundiram lenta com morta e a 1 se elegeu; quando a 2 voltou, ela retomou.")

    # ----------------------------- líder congelada por mais tempo (sem divisão)
    c.suspender(2)
    t0 = time.monotonic()
    esperar(lambda: estavel((0, 1), 1), timeout=15, descricao="1 assume com a 2 congelada")
    t_cong = time.monotonic() - t0
    c.retomar(2)
    esperar(lambda: estavel(range(3), 2), timeout=15, descricao="sem líder dividida")
    rel.checar("líder 2 congelada (SIGSTOP): 0 e 1 elegem a 1; ao descongelar não fica liderança dividida", True,
               f"1 assumiu em {t_cong:.2f}s; depois todas na 2")
    rel.nota(f"Líder congelada (processo existe mas não responde): a 1 assumiu em {t_cong:.2f}s "
             "(espera do heartbeat + timeout de 1 s + eleição).")

    # --------------------------------------------- só a 0, e religar fora de ordem
    c.derrubar(2)
    c.derrubar(1)
    esperar(lambda: estavel((0,), 0), timeout=15, descricao="0 sozinha")
    rel.checar("com 1 e 2 fora, a 0 vira líder dela mesma", True)
    c.subir(1)
    esperar(lambda: estavel((0, 1), 1), timeout=15, descricao="1 assume ao voltar")
    rel.checar("religando a 1: ela toma a liderança da 0", True)
    c.parar_todas()
    for i in (1, 0, 2):
        c.subir(i)
        time.sleep(0.5)
    esperar(lambda: estavel(range(3), 2), timeout=15, descricao="fora de ordem")
    rel.checar("todas fora e religadas fora de ordem (1, 0, 2): convergem na 2", True)
    c.parar_todas()

    # -------------------------------------------- heartbeat de 0,5 s (pergunta 6.4-1)
    rapido = Cluster(env_extra={"BULLY_HEARTBEAT_S": "0.5"})
    for i in range(3):
        rapido.subir(i)
    esperar(lambda: estavel(range(3), 2), timeout=15, descricao="convergência (rápido)")
    tempos_r = []
    for _ in range(3):
        t0 = time.monotonic()
        rapido.derrubar(2)
        esperar(lambda: estavel((0, 1), 1), timeout=15, passo=0.02, descricao="failover rápido")
        tempos_r.append(time.monotonic() - t0)
        rapido.subir(2)
        esperar(lambda: estavel(range(3), 2), timeout=15, descricao="retomada rápida")
    rapido.parar_todas()
    rel.checar("com BULLY_HEARTBEAT_S=0.5 o failover fica mais rápido", max(tempos_r) < 3,
               ", ".join(f"{t:.2f}s" for t in tempos_r))
    rel.nota(f"Heartbeat de 0,5 s: failover entre {min(tempos_r):.2f}s e {max(tempos_r):.2f}s (3 medições), "
             "com 6x mais requisições de heartbeat que o padrão de 3 s.")

    # ------------------------------------------------ BULLY=0 (demo do Sprint 2)
    sem = Cluster(env_extra={"BULLY": "0"})
    sem.subir(0)
    r = httpx.get(f"{url(0)}/bully/lider")
    sem.parar_todas()
    rel.checar("BULLY=0 sobe a agência sem eleição (para o demo do Sprint 2): /bully/lider -> 503", r.status_code == 503)

    m = subprocess.run([str(PYTHON), "mesclar_logs.py", "--sem-bully"], cwd=AGENCIA, capture_output=True, text=True)
    rel.checar("mesclar_logs.py --sem-bully esconde os eventos da eleição",
               m.returncode == 0 and "ELEICAO" not in m.stdout and "LIDER" not in m.stdout)


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E da Fase 1: Bully, heartbeat e histórico (agências reais)")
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
