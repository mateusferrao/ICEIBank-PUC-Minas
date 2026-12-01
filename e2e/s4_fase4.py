"""E2E da Fase 4 do Sprint 4 (Partes D e E): os cenários de falha da seção 8,
com as 3 agências em docker compose e quedas injetadas (FALHA_2PC_N), cada um
repetido 3 vezes, conferindo o invariante (soma dos saldos constante e nenhuma
reserva presa) depois de cada repetição. Também roda o transacoes.py.

Uso (da raiz do repositório):
    agencia/.venv/bin/python e2e/s4_fase4.py docs/sprint4/e2e/fase4-falhas.md
"""
from __future__ import annotations

import subprocess
import sys
import time
import traceback
from pathlib import Path

import httpx

from compose import (RAIZ, Relatorio, compose, esperar_lider, esperar_no_ar, eventos, interno, login,
                     subir_do_zero, url)

REPETICOES = 3
INICIAIS = {0: 1000.0, 1: 1000.0}


def conta(c: int) -> dict:
    return httpx.get(f"{url(c % 3)}/contas/{c}", headers=login(c % 3), timeout=5).json()


def soma() -> float:
    return round(sum(conta(c)["saldo"] for c in INICIAIS), 2)


def reservas() -> float:
    return round(sum(conta(c)["reservado"] for c in INICIAIS), 2)


def transferir(entrada: int, valor: float, chave: str | None = None) -> tuple[int, dict | str]:
    h = {**login(entrada), **({"Idempotency-Key": chave} if chave else {})}
    try:
        r = httpx.post(f"{url(entrada)}/transferencias", json={"idOrigem": 0, "idDestino": 1, "valor": valor},
                       headers=h, timeout=30)
        try:
            return r.status_code, r.json()
        except ValueError:
            return r.status_code, r.text
    except httpx.HTTPError as erro:
        return 0, f"sem resposta ({type(erro).__name__})"


def cid(servico: str) -> str:
    return compose("ps", "-aq", servico).strip()  # -a: também quando o container está parado


def reinicios(servico: str) -> int:
    r = subprocess.run(["docker", "inspect", "-f", "{{.RestartCount}}", cid(servico)], capture_output=True, text=True)
    return int(r.stdout.strip() or 0)


def ligar_falha(agencia: int, ponto: str) -> None:
    """Como na seção 8: recria o container com FALHA_2PC_N e apaga o marcador."""
    compose("up", "-d", f"agencia-{agencia}", env={f"FALHA_2PC_{agencia}": ponto})
    esperar_no_ar((agencia,))
    compose("exec", "-T", f"agencia-{agencia}", "sh", "-c", "rm -f /dados/falha-*")


def desligar_falhas() -> None:
    compose("up", "-d", "agencia-0", "agencia-1", "agencia-2")
    esperar_no_ar()


def esperar(cond, timeout: float, passo: float = 0.5) -> bool:
    fim = time.monotonic() + timeout
    while time.monotonic() < fim:
        try:
            if cond():
                return True
        except (httpx.HTTPError, KeyError, ValueError):
            pass
        time.sleep(passo)
    return False


def tipos_desde(i: int, n: int) -> list[str]:
    return [e["tipo"] for e in eventos(i)[n:]]


def em_duvida() -> list[str]:
    """Tudo o que ainda não terminou nas 3 agências: participações PREPARADO e
    coordenações próprias (não repassadas) que não estão CONCLUIDA. Os créditos
    não reservam dinheiro, então só a soma e as reservas não pegariam um crédito
    pendurado."""
    pendentes = []
    for i in (0, 1, 2):
        try:
            dados = httpx.get(f"{url(i)}/2pc/transacoes", headers=interno(), timeout=5).json()
        except (httpx.HTTPError, ValueError):
            pendentes.append(f"ag{i}: fora do ar")
            continue
        pendentes += [f"ag{i}:{p['txId'][:8]}:{p['estado']}" for p in dados["participacoes"] if p["estado"] == "PREPARADO"]
        pendentes += [f"ag{i}:{c['txId'][:8]}:{c['estado']}" for c in dados["coordenacoes"]
                      if c.get("coordenadaPor") is None and c["estado"] != "CONCLUIDA"]
    return pendentes


def invariante(rel: Relatorio, cenario: str, total: float, esperado_soma: float | None = None) -> None:
    alvo = total if esperado_soma is None else esperado_soma
    ok = esperar(lambda: reservas() == 0.0 and soma() == alvo and not em_duvida(), timeout=40)
    rel.checar(f"{cenario}: invariante (soma = {alvo}, nenhuma reserva presa e nenhuma transação em dúvida "
               "ou sem confirmar até 40 s depois de tudo voltar)",
               ok, seguro(lambda: f"soma {soma()}, reservas {reservas()}, contas {conta(0)['saldo']}/"
                                  f"{conta(1)['saldo']}, pendentes {em_duvida()}"))


def seguro(montar) -> str:
    """Monta o detalhe de uma verificação sem derrubar o roteiro se uma agência
    estiver fora (aí a verificação falha, mas o relatório sai)."""
    try:
        return montar()
    except (httpx.HTTPError, KeyError, ValueError) as erro:
        return f"(detalhe indisponível: {type(erro).__name__})"


def agora() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())  # Z: o --since não depende do fuso do host


def trecho(rel: Relatorio, titulo: str, desde: str, tx_id: str | None) -> None:
    """Anexa ao relatório as linhas reais de `docker compose logs` desta
    repetição (desde `desde`): as do txId, as quedas injetadas e os reinícios,
    em ordem de tempo."""
    saida = compose("logs", "--no-color", "--timestamps", "--since", desde, "agencia-0", "agencia-1", "agencia-2",
                    checar=False)
    linhas = []
    for ln in saida.splitlines():
        if (tx_id and tx_id in ln) or "FALHA INJETADA" in ln or "Application startup complete" in ln:
            servico, _, resto = ln.partition("|")
            carimbo, _, texto = resto.strip().partition(" ")
            linhas.append((carimbo, f"{servico.strip()} | {texto}"))
    rel.anexar(titulo, "\n".join(t for _, t in sorted(linhas)) or "(nenhuma linha)")


def transacoes_py() -> str:
    r = subprocess.run([str(RAIZ / "agencia" / ".venv" / "bin" / "python"), "transacoes.py"],
                       cwd=RAIZ / "agencia", capture_output=True, text=True, timeout=30)
    return r.stdout + r.stderr


def cenario_2(rel: Relatorio, total: float, repeticoes: int = REPETICOES, prefixo: str = "") -> list:
    """Seção 8.2: participante (a 0) cai depois de votar SIM. Devolve o txId de cada repetição."""
    tx_ids: list = []
    for n in range(1, repeticoes + 1):
        ligar_falha(0, "participante-apos-votar")
        esperar_lider(2, timeout=30)  # a 0 recriada provoca eleição: espera acalmar antes de transferir
        desde = agora()
        antes, ev0 = reinicios("agencia-0"), len(eventos(0))
        st, corpo = transferir(1, 70)  # entrada pela 1: a 0 é a que vai cair
        voltou = esperar(lambda: reinicios("agencia-0") > antes, timeout=30)
        esperar_no_ar((0,))
        rel.checar(f"{prefixo}cenário 2 ({n}/{repeticoes}): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto "
                   "(conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure)",
                   st == 422 and voltou, f"{st} {str(corpo)[:160]}; reinícios {antes}->{reinicios('agencia-0')}")
        resolveu = esperar(lambda: conta(0)["reservado"] == 0.0, timeout=30)
        novos = tipos_desde(0, ev0)
        caminho = ("2PC_RESOLVIDA_POR_CONSULTA" if "2PC_RESOLVIDA_POR_CONSULTA" in novos
                   else "reentrega do ABORT pela coordenadora" if "2PC_ABORT_APLICADO" in novos else "?")
        rel.checar(f"{prefixo}cenário 2 ({n}/{repeticoes}): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT "
                   f"({caminho}); reserva liberada", resolveu and "2PC_VOTO_SIM" in novos and caminho != "?",
                   f"eventos novos na 0: {[t for t in novos if t.startswith('2PC_')]}")
        tx_ids.append(corpo.get("txId") if isinstance(corpo, dict) else None)
        invariante(rel, f"{prefixo}cenário 2 ({n}/{repeticoes})", total)
        if n == 1:
            trecho(rel, f"{prefixo}Log do cenário 2 (repetição 1)", desde, corpo.get("txId") if isinstance(corpo, dict) else None)
        desligar_falhas()
    return tx_ids


def cenario_3(rel: Relatorio, total: float, repeticoes: int = REPETICOES, prefixo: str = "") -> list:
    """Seção 8.3: coordenador (a líder 2) cai antes de decidir. Devolve o txId de cada repetição."""
    tx_ids: list = []
    for n in range(1, repeticoes + 1):
        esperar_lider(2, timeout=30)
        ligar_falha(2, "coordenador-antes-de-decidir")
        esperar_lider(2, timeout=30)
        desde = agora()
        antes, ev2, ev0, ev1 = reinicios("agencia-2"), len(eventos(2)), len(eventos(0)), len(eventos(1))
        st, corpo = transferir(0, 40)
        reservado_durante = conta(0)["reservado"]
        voltou = esperar(lambda: reinicios("agencia-2") > antes, timeout=30)
        esperar_no_ar((2,))
        presumido = esperar(lambda: "2PC_ABORTO_PRESUMIDO" in tipos_desde(2, ev2), timeout=30)
        liberou = esperar(lambda: conta(0)["reservado"] == 0.0, timeout=30)
        motivo_ok = st != 422 or (isinstance(corpo, dict) and corpo.get("codigos") == ["ABORTO_PRESUMIDO"])
        votaram = all("2PC_VOTO_SIM" in tipos_desde(i, ev) for i, ev in ((0, ev0), (1, ev1)))
        rel.checar(f"{prefixo}cenário 3 ({n}/{repeticoes}): a líder caiu depois dos votos SIM; o cliente recebeu {st} (422 com o "
                   "código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); "
                   "as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 "
                   "reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas",
                   st in (0, 422, 503) and motivo_ok and votaram and voltou and presumido and liberou,
                   f"resposta {st} {str(corpo)[:120]}; reservado logo depois: {reservado_durante}; caminho na 0: "
                   + ("consulta do próprio participante (2PC_RESOLVIDA_POR_CONSULTA)"
                      if "2PC_RESOLVIDA_POR_CONSULTA" in tipos_desde(0, ev0)
                      else "2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada "
                           "(a 0, regra T7) ou da reentrega; o log anexo mostra qual"))
        tx_ids.append(corpo.get("txId") if isinstance(corpo, dict) else None)
        invariante(rel, f"{prefixo}cenário 3 ({n}/{repeticoes})", total)
        if n == 1:
            trecho(rel, f"{prefixo}Log do cenário 3 (repetição 1)", desde, corpo.get("txId") if isinstance(corpo, dict) else None)
        desligar_falhas()
    return tx_ids


def roteiro(rel: Relatorio) -> None:
    subir_do_zero()
    rel.checar("3 agências no ar e Bully na líder 2", esperar_lider(2))
    for c, s in INICIAIS.items():
        assert httpx.post(f"{url(c % 3)}/contas", json={"id": c, "saldoInicial": s},
                          headers=login(c % 3)).status_code == 201
    total = soma()

    # --- Parte E: transacoes.py depois de uma transferência bem-sucedida ----------
    st, corpo = transferir(0, 10)
    saida = transacoes_py()
    rel.anexar("transacoes.py depois de uma transferência bem-sucedida (9.2-1)", saida)
    rel.checar("9.2-1: transacoes.py mostra a coordenação na líder 2 (CONCLUIDA/COMMIT) e as participações "
               "COMMITADO nas agências 0 (DEBITO) e 1 (CREDITO)",
               st == 200 and "[coordenador]" in saida and "estado=CONCLUIDA  decisao=COMMIT" in saida
               and "DEBITO conta 0" in saida and "CREDITO conta 1" in saida and "estado=COMMITADO" in saida,
               saida.replace("\n", " / ")[:400])

    # --- Cenário 1: participante fora do ar na fase 1 ------------------------------
    for n in range(1, REPETICOES + 1):
        desde = agora()
        compose("stop", "agencia-1")
        st, corpo = transferir(0, 50)
        rel.checar(f"cenário 1 ({n}/3): agência 1 parada; transferência para ela: 422 ABORT por timeout",
                   st == 422 and "NAO_RESPONDEU" in corpo.get("codigos", []) and conta(0)["reservado"] == 0.0,
                   str(corpo)[:200])
        compose("start", "agencia-1")
        esperar_no_ar((1,))
        invariante(rel, f"cenário 1 ({n}/3)", total)
        if n == 1:
            trecho(rel, "Log do cenário 1 (repetição 1)", desde, corpo.get("txId") if isinstance(corpo, dict) else None)

    cenario_2(rel, total)
    cenario_3(rel, total)

    # --- Cenário 4: coordenador cai depois de decidir COMMIT ---------------------------
    for n in range(1, REPETICOES + 1):
        esperar_lider(2, timeout=30)
        ligar_falha(2, "coordenador-apos-decidir")
        esperar_lider(2, timeout=30)
        desde = agora()
        antes, base1 = reinicios("agencia-2"), conta(1)["saldo"]
        chave = f"fase4-c4-{n}-{time.time():.0f}"
        st, corpo = transferir(0, 30, chave)
        voltou = esperar(lambda: reinicios("agencia-2") > antes, timeout=30)
        esperar_no_ar((2,))
        aplicou = esperar(lambda: conta(1)["saldo"] == base1 + 30, timeout=40)
        # A 2 volta e há uma eleição (503 SEM_LIDER enquanto ela corre): o cliente
        # repete quando há líder, com a mesma chave, para saber o resultado.
        esperar_lider(2, timeout=30)
        st2, corpo2 = transferir(0, 30, chave)
        depois = conta(1)["saldo"]
        rel.checar(f"cenário 4 ({n}/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi {st} "
                   "(503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); "
                   "ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem "
                   "transferir de novo", st in (0, 200, 503) and voltou and aplicou and st2 == 200
                   and isinstance(corpo2, dict) and corpo2.get("resultado") == "COMMIT"
                   and conta(1)["saldo"] == depois == base1 + 30,
                   f"1ª: {st} {str(corpo)[:140]}; repetição: {st2} {str(corpo2)[:120]}; conta 1 {base1} -> {conta(1)['saldo']}")
        invariante(rel, f"cenário 4 ({n}/3)", total)
        if n == 1:
            trecho(rel, "Log do cenário 4 (repetição 1)", desde, corpo2.get("txId") if isinstance(corpo2, dict) else None)
        desligar_falhas()

    # --- Cenário 4b: a líder cai depois do COMMIT e demora a voltar ------------------
    # Com o restart: on-failure a 2 volta em ~1 s, dentro da espera da agência de
    # entrada, e o cliente já recebe 200. Para ver o erro que o roteiro descreve
    # (8.4), a 2 fica fora mais tempo que essa espera.
    esperar_lider(2, timeout=30)
    ligar_falha(2, "coordenador-apos-decidir")
    esperar_lider(2, timeout=30)
    subprocess.run(["docker", "update", "--restart=no", cid("agencia-2")], capture_output=True)
    desde = agora()
    base0, base1 = conta(0)["saldo"], conta(1)["saldo"]
    chave = f"fase4-c4b-{time.time():.0f}"
    st, corpo = transferir(0, 15, chave)
    rel.checar("cenário 4b: a líder caiu depois de gravar o COMMIT e ficou fora; o cliente recebeu 503 "
               "RESULTADO_INCERTO (o erro do roteiro 8.4)", st == 503 and isinstance(corpo, dict)
               and corpo.get("codigo") == "RESULTADO_INCERTO", f"{st} {str(corpo)[:200]}")
    nova_lider = esperar_lider(1, ids=(0, 1), timeout=30)
    antes0 = conta(0)
    st_r, corpo_r = transferir(0, 15, chave)
    depois0 = conta(0)
    rel.checar("cenário 4b: com a 2 fora, a 1 virou líder; repetir com a mesma chave NÃO cria outra transferência: "
               "409 EM_ANDAMENTO apontando a coordenadora 2, e nenhum saldo ou reserva muda",
               nova_lider and st_r == 409 and isinstance(corpo_r, dict) and corpo_r.get("codigo") == "EM_ANDAMENTO"
               and corpo_r.get("coordenadorDaTransacao") == 2 and conta(1)["saldo"] == base1
               and (depois0["saldo"], depois0["reservado"]) == (antes0["saldo"], antes0["reservado"]),
               f"líder 1: {nova_lider}; {st_r} {str(corpo_r)[:260]}; conta 1 = {conta(1)['saldo']}")
    rel.checar("cenário 4b: enquanto a 2 está fora, o crédito não foi aplicado e o débito está reservado "
               "(a decisão COMMIT só existe no disco da 2)",
               conta(1)["saldo"] == base1 and conta(0)["reservado"] == 15.0, f"{conta(0)} {conta(1)}")
    subprocess.run(["docker", "update", "--restart=on-failure", cid("agencia-2")], capture_output=True)
    compose("start", "agencia-2")
    esperar_no_ar((2,))
    aplicou = esperar(lambda: conta(1)["saldo"] == base1 + 15 and conta(0)["saldo"] == base0 - 15, timeout=40)
    esperar_lider(2, timeout=30)
    st2, corpo2 = transferir(0, 15, chave)
    rel.checar("cenário 4b: com a 2 de volta, ela entrega o COMMIT gravado (a transferência se completa) e o "
               "cliente, repetindo a chave, descobre o resultado real: 200 COMMIT, uma única vez",
               aplicou and st2 == 200 and isinstance(corpo2, dict) and corpo2.get("resultado") == "COMMIT"
               and conta(1)["saldo"] == base1 + 15, f"{st2} {str(corpo2)[:160]}; conta 1 {base1} -> {conta(1)['saldo']}")
    invariante(rel, "cenário 4b", total)
    trecho(rel, "Log do cenário 4b", desde, corpo2.get("txId") if isinstance(corpo2, dict) else None)
    desligar_falhas()

    # --- Ponto participante-antes-de-aplicar ------------------------------------------
    ligar_falha(1, "participante-antes-de-aplicar")
    esperar_lider(2, timeout=30)
    desde = agora()
    antes, saldo1 = reinicios("agencia-1"), conta(1)["saldo"]
    st, corpo = transferir(0, 20)
    voltou = esperar(lambda: reinicios("agencia-1") > antes, timeout=30)
    esperar_no_ar((1,))
    aplicou = esperar(lambda: conta(1)["saldo"] == saldo1 + 20, timeout=40)
    rel.checar("participante-antes-de-aplicar: a 1 caiu com o COMMIT em mãos, sem aplicar; reiniciou e o "
               "crédito foi aplicado uma vez", st == 200 and voltou and aplicou,
               f"{st} pendentes={corpo.get('pendentesDeConfirmacao') if isinstance(corpo, dict) else corpo}; "
               f"conta 1 {saldo1} -> {conta(1)['saldo']}")
    invariante(rel, "participante-antes-de-aplicar", total)
    trecho(rel, "Log do ponto participante-antes-de-aplicar", desde,
           corpo.get("txId") if isinstance(corpo, dict) else None)
    desligar_falhas()

    # --- Cenário 5: o bloqueio -------------------------------------------------------
    esperar_lider(2, timeout=30)
    ligar_falha(2, "coordenador-antes-de-decidir")
    esperar_lider(2, timeout=30)
    subprocess.run(["docker", "update", "--restart=no", cid("agencia-2")], capture_output=True)
    desde = agora()
    ev0, ev1 = len(eventos(0)), len(eventos(1))
    st, corpo = transferir(0, 60)
    rel.checar("cenário 5: a líder 2 caiu antes de decidir e NÃO voltou (restart desligado para o cenário)",
               esperar(lambda: compose("ps", "-a", "--format", "{{.Service}} {{.State}}").count("agencia-2 exited") == 1,
                       timeout=20), str(st))
    bloqueou = esperar(lambda: all("2PC_BLOQUEADA_AGUARDANDO_COORDENADOR" in tipos_desde(i, ev)
                                   for i, ev in ((0, ev0), (1, ev1))), timeout=30)
    c0 = conta(0)
    rel.checar("cenário 5: as agências participantes (0 e 1) registram 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR; "
               "a conta 0 tem "
               "reservado > 0 e disponivel < saldo", bloqueou and c0["reservado"] == 60.0 and c0["disponivel"] < c0["saldo"],
               str(c0))
    saque = httpx.post(f"{url(0)}/contas/0/sacar", json={"valor": c0["disponivel"] + 1}, headers=login(0), timeout=10)
    rel.checar("cenário 5: um saque que precisaria do dinheiro reservado é recusado (422), com a mensagem "
               "dizendo que há valor reservado", saque.status_code == 422 and "reservados" in saque.text, saque.text)
    durante = transacoes_py()
    rel.anexar("transacoes.py durante o bloqueio (9.2-2)", durante)
    rel.checar("9.2-2: durante o bloqueio, transacoes.py mostra a agência 2 fora do ar e as participações "
               "PREPARADO nas agências 0 e 1", "fora do ar" in durante and durante.count("estado=PREPARADO") >= 2,
               durante.replace("\n", " / ")[:400])
    time.sleep(5)
    rel.checar("cenário 5: depois de alguns segundos, continua preso (os participantes não decidem sozinhos)",
               conta(0)["reservado"] == 60.0)
    subprocess.run(["docker", "update", "--restart=on-failure", cid("agencia-2")], capture_output=True)
    compose("start", "agencia-2")
    esperar_no_ar((2,))
    liberou = esperar(lambda: conta(0)["reservado"] == 0.0, timeout=40)
    rel.checar("cenário 5: com a 2 de volta (aborto presumido), o bloqueio termina e a reserva é liberada", liberou,
               str(conta(0)))
    invariante(rel, "cenário 5", total)
    trecho(rel, "Log do cenário 5 (bloqueio)", desde, corpo.get("txId") if isinstance(corpo, dict) else None)
    desligar_falhas()
    rel.anexar("transacoes.py no fim", transacoes_py())
    rel.nota(f"soma final {soma()} (inicial {total}); contas {conta(0)} {conta(1)}")


def main(caminho: str | None) -> int:
    rel = Relatorio("E2E Sprint 4 - Fase 4 (Partes D e E): cenários de falha do 2PC e transacoes.py",
                    ambiente="docs/sprint4/AMBIENTE.md")
    try:
        roteiro(rel)
    except Exception:  # noqa: BLE001
        rel.checar("roteiro executou até o fim sem exceção", False, traceback.format_exc()[-1500:])
    finally:
        try:
            subprocess.run(["docker", "update", "--restart=on-failure", cid("agencia-2")], capture_output=True)
        except Exception:  # noqa: BLE001
            pass
        compose("up", "-d", "agencia-0", "agencia-1", "agencia-2", checar=False)
    if caminho:
        rel.gravar(Path(caminho).resolve())
    print(f"\n{len(rel.linhas) - rel.falhas}/{len(rel.linhas)} OK")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
