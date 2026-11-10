"""E2E da Fase 1: Bully, heartbeat e histórico, com as 3 agências reais.

Roda os mesmos passos das tarefas 5.4, 6.3 e 7.2 do roteiro, mais os casos de borda
apontados na revisão, e mede o que as respostas 5.5, 6.4 e 7.3 precisam:
- quantas eleições acontecem na "tempestade" da subida;
- quanto tempo o failover leva.

As consultas a /bully/lider usam exatamente o comando do roteiro
(Invoke-RestMethod), executado de verdade no PowerShell (pwsh).

Uso (de dentro de agencia/): .venv/bin/python ../e2e/fase1_bully.py docs/sprint3/e2e/fase1-bully.md
"""
from __future__ import annotations

import json
import statistics
import subprocess
import sys
import time
import traceback
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cluster import AGENCIA, PYTHON, RAIZ, Cluster, Relatorio, esperar, eventos, url  # noqa: E402

sys.path.insert(0, str(AGENCIA))
from src.services import auth_service  # noqa: E402


def lider(i: int):
    try:
        return httpx.get(f"{url(i)}/bully/lider", timeout=1).json()
    except httpx.HTTPError:
        return None


def lideres(ids) -> dict:
    return {i: (lider(i) or {}).get("liderAtual") for i in ids}


def pwsh_lider(ids) -> dict:
    """Os comandos da tarefa 5.4, rodados no PowerShell real."""
    cmds = "; ".join(
        f'$r{i} = Invoke-RestMethod -Uri "http://localhost:{4000 + i}/bully/lider" -Method Get' for i in ids)
    saida = "@{" + "; ".join(f"a{i}=$r{i}" for i in ids) + "} | ConvertTo-Json -Compress"
    r = subprocess.run(["pwsh", "-NoProfile", "-c", f"{cmds}; {saida}"], capture_output=True, text=True, timeout=30)
    dados = json.loads(r.stdout)
    return {int(k[1:]): v["liderAtual"] for k, v in dados.items()}


def contar(tipo: str, ids=(0, 1, 2)) -> int:
    return sum(1 for i in ids for e in eventos(i) if e["tipo"] == tipo)


def roteiro(rel: Relatorio, c: Cluster) -> None:
    # ---------------------------------------------------------------- 5.4
    tempestades = []
    for rodada in range(5):
        Cluster.limpar_logs()
        t0 = time.monotonic()
        for i in range(3):
            c.subir(i, esperar=False)
        for i in range(3):
            c.esperar_pronta(i)
        esperar(lambda: lideres(range(3)) == {0: 2, 1: 2, 2: 2}, timeout=15, descricao="convergência")
        t_conv = time.monotonic() - t0
        time.sleep(2)
        tempestades.append({"conv": t_conv, "eleicoes": contar("ELEICAO_INICIADA"),
                            "tornou": contar("TORNOU_LIDER"), "mensagens": contar("ELEICAO_ENVIADA") + contar("COORDENADOR_ENVIADO")})
        if rodada < 4:
            c.parar_todas()
    rel.checar("tarefa 5.4: as 3 agências sobem juntas e convergem para a líder 2 (5 rodadas)",
               all(t["tornou"] >= 1 for t in tempestades), json.dumps(tempestades))
    rel.nota("Tempestade da subida simultânea (5 rodadas, Linux): "
             + "; ".join(f"rodada {n+1}: {t['eleicoes']} ELEICAO_INICIADA, {t['tornou']} TORNOU_LIDER, "
                         f"{t['mensagens']} difusões (ELEICAO/COORDENADOR), convergiu em {t['conv']:.2f}s desde o Popen"
                         for n, t in enumerate(tempestades)))
    visao = pwsh_lider(range(3))
    rel.checar("Invoke-RestMethod (pwsh) em /bully/lider nas 3 agências: todas dizem liderAtual = 2",
               visao == {0: 2, 1: 2, 2: 2}, str(visao))
    epocas = {i: lider(i)["epoca"] for i in range(3)}
    rel.checar("as 3 agências mostram a mesma época de liderança", len(set(epocas.values())) == 1, str(epocas))

    # ------------------------------------------------- AC-HB no sistema real
    vet_antes = {i: httpx.get(f"{url(i)}/health").json()["vetor"] for i in range(3)}
    n_antes = {i: len(eventos(i)) for i in range(3)}
    time.sleep(10)
    vet_depois = {i: httpx.get(f"{url(i)}/health").json()["vetor"] for i in range(3)}
    n_depois = {i: len(eventos(i)) for i in range(3)}
    rel.checar("AC-HB: 10 s de heartbeats (cerca de 3 por agência) não mudam vetor nem log",
               vet_antes == vet_depois and n_antes == n_depois, f"{vet_antes} -> {vet_depois}")

    # ---------------------------------------------------------- segurança
    corpo = {"origemId": 1, "vetorEnvio": [0, 1, 0], "epoca": 0}
    tok_usuario = httpx.post(f"{url(0)}/auth/login", json={"usuario": "ana", "senha": "senha-ana"}).json()["token"]
    codigos = {
        "sem token": httpx.post(f"{url(2)}/bully/eleicao", json=corpo).status_code,
        "token de usuário": httpx.post(f"{url(2)}/bully/eleicao", json=corpo,
                                       headers={"Authorization": f"Bearer {tok_usuario}"}).status_code,
        "svc de outra agência": httpx.post(f"{url(2)}/bully/eleicao", json=corpo,
                                           headers={"Authorization": f"Bearer {auth_service.emitir_token_servico(0)}"}).status_code,
        "vetor inválido": httpx.post(f"{url(2)}/bully/eleicao", json={**corpo, "vetorEnvio": [1]},
                                     headers={"Authorization": f"Bearer {auth_service.emitir_token_servico(1)}"}).status_code,
    }
    rel.checar("POST /bully/eleicao: 401 sem token e com token de usuário, 403 com svc de outra agência, 422 com vetor inválido",
               codigos == {"sem token": 401, "token de usuário": 401, "svc de outra agência": 403, "vetor inválido": 422},
               str(codigos))
    epoca_atual = lider(2)["epoca"]
    r = httpx.post(f"{url(2)}/bully/coordenador", json={"liderId": 0, "vetorEnvio": [9, 0, 0], "epoca": epoca_atual + 1},
                   headers={"Authorization": f"Bearer {auth_service.emitir_token_servico(0)}"})
    rel.checar("COORDENADOR forjado de ID menor (0) é recusado pela 2, que se reelege",
               r.status_code == 200 and r.json()["aceito"] is False, r.text)
    esperar(lambda: lideres(range(3)) == {0: 2, 1: 2, 2: 2}, timeout=10, descricao="reconvergência")
    rel.checar("depois do anúncio forjado, as 3 voltam a concordar na 2", True)

    # ---------------------------------------------------------------- 6.3
    tempos = []
    for rodada in range(5):
        t0 = time.monotonic()
        c.derrubar(2)
        esperar(lambda: lideres((0, 1)) == {0: 1, 1: 1}, timeout=15, passo=0.05, descricao="failover")
        tempos.append(time.monotonic() - t0)
        if rodada == 0:
            visao = pwsh_lider((0, 1))
            rel.checar("tarefa 6.3: líder 2 derrubada -> Invoke-RestMethod nas 2 restantes diz liderAtual = 1",
                       visao == {0: 1, 1: 1}, str(visao))
        t1 = time.monotonic()
        c.subir(2)
        esperar(lambda: lideres(range(3)) == {0: 2, 1: 2, 2: 2}, timeout=15, passo=0.05, descricao="retomada")
        if rodada == 0:
            rel.checar("tarefa 6.3 passo 6: a 2 volta e retoma a liderança", True,
                       f"em {time.monotonic() - t1:.2f}s desde o Popen")
    rel.checar("failover em até 8 s (heartbeat 3 s + timeout 1 s + eleição), 5 quedas da líder",
               max(tempos) <= 8, ", ".join(f"{t:.2f}s" for t in tempos))
    rel.nota(f"Failover (SIGKILL na líder 2 até 0 e 1 concordarem na 1), 5 medições: mínimo {min(tempos):.2f}s, "
             f"média {statistics.mean(tempos):.2f}s, máximo {max(tempos):.2f}s.")
    deteccoes = [e for i in (0, 1) for e in eventos(i) if e["tipo"] == "LIDER_NAO_RESPONDEU"]
    rel.checar("as quedas aparecem no log como LIDER_NAO_RESPONDEU com liderAtual = 2",
               deteccoes and all(e["detalhes"]["liderAtual"] == 2 for e in deteccoes), f"{len(deteccoes)} eventos")

    # ---------------------------- líder congelada (SIGSTOP) e volta: sem divisão
    c.suspender(2)
    t0 = time.monotonic()
    esperar(lambda: lideres((0, 1)) == {0: 1, 1: 1}, timeout=15, descricao="1 assume com a 2 congelada")
    t_cong = time.monotonic() - t0
    c.retomar(2)
    esperar(lambda: lideres(range(3)) == {0: 2, 1: 2, 2: 2}, timeout=15, descricao="sem líder dividida")
    rel.checar("líder 2 congelada (SIGSTOP): 0 e 1 elegem a 1; ao descongelar (SIGCONT) não fica liderança dividida",
               True, f"1 assumiu em {t_cong:.2f}s; depois todas na 2")
    epocas = {i: lider(i)["epoca"] for i in range(3)}
    rel.checar("época igual nas 3 depois do congelamento", len(set(epocas.values())) == 1, str(epocas))

    # --------------------------------------------- só a 0, e religar fora de ordem
    c.derrubar(2)
    c.derrubar(1)
    esperar(lambda: lideres((0,)) == {0: 0}, timeout=15, descricao="0 sozinha")
    rel.checar("com 1 e 2 fora, a 0 vira líder dela mesma", True)
    c.subir(1)
    esperar(lambda: lideres((0, 1)) == {0: 1, 1: 1}, timeout=15, descricao="1 assume ao voltar")
    rel.checar("religando a 1: ela toma a liderança da 0", True)
    c.parar_todas()
    for i in (1, 0, 2):
        c.subir(i)
        time.sleep(0.5)
    esperar(lambda: lideres(range(3)) == {0: 2, 1: 2, 2: 2}, timeout=15, descricao="fora de ordem")
    rel.checar("todas fora e religadas fora de ordem (1, 0, 2): convergem na 2", True)

    # ---------------------------------------------------------------- 7.2
    h = subprocess.run([str(PYTHON), "historico_lideranca.py"], cwd=AGENCIA, capture_output=True, text=True)
    linhas = [l for l in h.stdout.splitlines() if l.startswith("A partir de")]
    rel.checar("historico_lideranca.py roda e mostra a linha do tempo de líderes",
               h.returncode == 0 and len(linhas) >= 5, f"{len(linhas)} entradas")
    sequencia = [int(l.split("Agência ")[1].split()[0]) for l in linhas]
    tem_queda = any(a == 2 and b == 1 for a, b in zip(sequencia, sequencia[1:]))
    rel.checar("a linha do tempo mostra a sequência líder 2 -> queda -> líder 1 -> 2 de novo, e termina na 2 (líder real)",
               tem_queda and sequencia[-1] == 2, " -> ".join(map(str, sequencia[-12:])))
    resumo = h.stdout.split("=== Resumo ===")[-1].strip().replace("\n", "; ")
    rel.nota(f"Resumo do historico_lideranca.py nesta execução: {resumo}")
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
        rel.checar("roteiro executou até o fim sem exceção", False, traceback.format_exc()[-500:])
    if caminho:
        rel.gravar(RAIZ / caminho)
    print(f"\nFalhas: {rel.falhas}")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
