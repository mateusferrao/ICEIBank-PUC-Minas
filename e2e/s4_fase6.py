"""E2E da Fase 6 do Sprint 4: a funcionalidade adicional (padrão outbox).

Com as 3 agências e o LocalStack reais (docker compose, profile `nuvem`):
- LocalStack parado: as transferências concluem e os eventos ficam pendentes no
  outbox da coordenadora (visíveis no transacoes.py);
- LocalStack de volta, mas vazio (sem o init.sh): continuam pendentes, mesmo
  quando o tópico existe e não tem a fila inscrita;
- init.sh: os comprovantes aparecem sozinhos e o outbox zera;
- coordenadora cai depois de gravar a decisão e antes de publicar: o comprovante
  sai depois do reinício;
- aborto presumido (cenário 3 da Parte D): agora tem comprovante;
- nenhuma duplicata; e com OUTBOX=0 (modo do roteiro) o evento se perde.

Uso (da raiz do repositório):
    agencia/.venv/bin/python e2e/s4_fase6.py docs/sprint4/e2e/fase6-outbox.md
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

import httpx

from compose import RAIZ, Relatorio, compose, esperar_lider, esperar_no_ar, eventos, interno, login, pwsh, url
from s4_fase4 import (cenario_3, conta, desligar_falhas, em_duvida, esperar, invariante, ligar_falha, reinicios,
                      soma, transferir)
from s4_fase5 import TOPICO, aws, api, esperar_localstack, init_sh, item_dynamo, nuvem

INICIAIS = {0: 1000.0, 1: 1000.0}


def outbox(i: int = 2) -> list[dict]:
    try:
        return httpx.get(f"{url(i)}/2pc/transacoes", headers=interno(), timeout=5).json().get("outbox", [])
    except (httpx.HTTPError, ValueError):
        return [{"txId": "?", "erro": "agência fora do ar"}]


def transacoes_py() -> str:
    r = subprocess.run([str(RAIZ / "agencia" / ".venv" / "bin" / "python"), "transacoes.py"],
                       cwd=RAIZ / "agencia", capture_output=True, text=True, timeout=30)
    return r.stdout + r.stderr


def itens_na_tabela() -> int:
    saida = aws("dynamodb", "scan", "--table-name", "comprovantes", "--select", "COUNT", "--query", "Count",
                "--output", "text").strip()
    return int(saida) if saida.isdigit() else -1


def agencias_com(outbox_valor: str) -> None:
    """Recria as 3 agências com OUTBOX=<valor> (o LocalStack não é tocado)."""
    compose("up", "-d", "agencia-0", "agencia-1", "agencia-2", env={"OUTBOX": outbox_valor})
    esperar_no_ar()
    esperar_lider(2, timeout=60)


def roteiro(rel: Relatorio) -> None:
    compose("down", "-v", "--remove-orphans", checar=False)
    nuvem("down", "-v", "--remove-orphans", checar=False)
    pwsh("./serverless/empacotar.ps1")
    nuvem("up", "--build", "-d")
    esperar_no_ar()
    rel.checar("agências e LocalStack no ar; Bully na líder 2", esperar_localstack() and esperar_lider(2))
    codigo, _ = init_sh()
    rel.checar("init.sh criou os recursos", codigo == 0)
    logs_2 = compose("logs", "--no-color", "agencia-2", checar=False)
    rel.checar("a agência diz ao subir que publica com outbox (OUTBOX=1 é o padrão)",
               "com outbox: reenvia até o SNS aceitar" in logs_2,
               next((ln for ln in logs_2.splitlines() if "nuvem:" in ln), "").strip())
    for c, s in INICIAIS.items():
        assert httpx.post(f"{url(c % 3)}/contas", json={"id": c, "saldoInicial": s},
                          headers=login(c % 3)).status_code == 201
    total = soma()
    todos: list[str] = []

    # --- caminho normal: publicado na hora, nada fica no outbox -------------------------
    st, corpo = transferir(0, 10)
    todos.append(corpo["txId"])
    rel.checar("caminho normal: a transferência gera o comprovante e o outbox fica vazio",
               st == 200 and esperar(lambda: api(corpo["txId"]).status_code == 200, 90, 2) and outbox() == [],
               f"outbox: {outbox()}")

    # --- LocalStack parado: os eventos esperam no outbox -------------------------------
    nuvem("stop", "localstack")
    feitos = []
    for valor in (20, 30, 5000):  # 2 COMMIT e 1 ABORT (saldo insuficiente)
        inicio = time.monotonic()
        st, corpo = transferir(0, valor)
        feitos.append((st, corpo["txId"], time.monotonic() - inicio))
    todos = [t for _, t, _ in feitos]  # o LocalStack vai reiniciar e perder o comprovante anterior
    rel.checar("com o LocalStack parado, as 3 transferências concluem normalmente (200, 200, 422 ABORT) e rápido",
               [s for s, _, _ in feitos] == [200, 200, 422] and max(d for _, _, d in feitos) < 2,
               str([(s, round(d, 2)) for s, _, d in feitos]))
    falhas_log = {e["detalhes"]["txId"]: e["detalhes"] for e in eventos(2) if e["tipo"] == "NUVEM_PUBLICACAO_FALHOU"}
    rel.checar("a 1ª tentativa de cada um falhou e o log da coordenadora diz que o evento ficou no outbox "
               "(NUVEM_PUBLICACAO_FALHOU com pendenteNoOutbox)",
               all(falhas_log.get(t, {}).get("pendenteNoOutbox") is True for _, t, _ in feitos),
               str([falhas_log.get(t) for _, t, _ in feitos])[:300])
    pendentes = {e["txId"] for e in outbox()}
    rel.checar("os 3 eventos estão PENDENTE no outbox da coordenadora (2), gravados com a decisão",
               pendentes == {t for _, t, _ in feitos}, str(outbox())[:300])
    saida = transacoes_py()
    rel.anexar("transacoes.py com o LocalStack parado (o outbox da agência 2)", saida)
    rel.checar("o transacoes.py mostra '[outbox] 3 evento(s) de comprovante pendente(s)' na agência 2",
               "[outbox] 3 evento(s) de comprovante pendente(s)" in saida,
               next((ln for ln in saida.splitlines() if "[outbox]" in ln), "").strip())

    # --- LocalStack de volta, mas vazio: continuam pendentes --------------------------------
    nuvem("start", "localstack")
    esperar_localstack()
    time.sleep(8)  # mais de duas passadas do publicador (3 s)
    rel.checar("LocalStack de volta, mas vazio (sem o init.sh, nem o tópico existe): os 3 continuam pendentes",
               len(outbox()) == 3, f"pendentes: {len(outbox())}")
    aws("sns", "create-topic", "--name", "iceibank-transferencias-concluidas")
    time.sleep(8)
    tentativas = [e.get("tentativas") for e in outbox()]
    rel.checar("com o tópico criado mas SEM a fila inscrita, o publicador não publica 'para ninguém': os 3 "
               "continuam pendentes (ele confere a inscrição antes de publicar)",
               len(outbox()) == 3, f"pendentes: {len(outbox())}; tentativas de cada um até agora: {tentativas}")

    # --- init.sh: os comprovantes aparecem sozinhos --------------------------------------
    ev2 = len(eventos(2))
    codigo, _ = init_sh()
    # Transferências novas enquanto o publicador ainda esvazia o acúmulo: a 1ª
    # tentativa delas e a passada do laço não podem publicar o mesmo evento duas vezes.
    durante = [transferir(0, v)[1].get("txId") for v in (1, 2)]
    todos += [t for t in durante if t]
    zerou = esperar(lambda: outbox() == [], 30, 1)
    rel.checar("depois do init.sh, o publicador entrega os 3 eventos sozinho e o outbox zera (com 2 transferências "
               "novas feitas no meio da drenagem)", codigo == 0 and zerou and all(durante), f"pendentes: {outbox()}")
    pelo_outbox = [e["detalhes"] for e in eventos(2)[ev2:]
                   if e["tipo"] == "NUVEM_EVENTO_PUBLICADO" and e["detalhes"].get("pelo") == "outbox"]
    rel.checar("o log da coordenadora registra NUVEM_EVENTO_PUBLICADO pelo outbox para os 3, com o número da tentativa",
               {d["txId"] for d in pelo_outbox} == {t for _, t, _ in feitos},
               str([(d["txId"][:8], d["tentativa"]) for d in pelo_outbox]))
    respostas = {t: api(t) for _, t, _ in feitos}
    apareceram = esperar(lambda: all(api(t).status_code == 200 for _, t, _ in feitos), 90, 2)
    resultados = [(api(t).json().get("indice") or {}).get("resultado") for _, t, _ in feitos]
    rel.checar("os 3 comprovantes existem (API 200): COMMIT, COMMIT e ABORT, sem ninguém repetir nada",
               apareceram and resultados == ["COMMIT", "COMMIT", "ABORT"], str(resultados))
    rel.nota(f"logo depois de o outbox zerar, a API respondia {[r.status_code for r in respostas.values()]} para os 3 "
             "(a Lambda grava o comprovante alguns segundos depois de o SNS aceitar o evento).")

    # --- coordenadora cai depois de decidir e antes de publicar (Pergunta F3) --------------
    ligar_falha(2, "coordenador-apos-decidir")
    esperar_lider(2, timeout=40)
    antes = reinicios("agencia-2")
    chave = f"fase6-f3-{time.time():.0f}"
    st, corpo = transferir(0, 15, chave)
    voltou = esperar(lambda: reinicios("agencia-2") > antes, 30)
    esperar_no_ar((2,))
    esperar_lider(2, timeout=40)  # a 2 reiniciada provoca eleição: repetir antes daria 503 SEM_LIDER
    st2, corpo2 = transferir(0, 15, chave)
    tx_f3 = corpo2.get("txId") if isinstance(corpo2, dict) else None
    if tx_f3 is None:
        rel.checar("a repetição com a mesma chave devolve o txId", False, f"{st2} {str(corpo2)[:200]}")
        return
    pelo_outbox_f3 = esperar(lambda: any(e["tipo"] == "NUVEM_EVENTO_PUBLICADO" and e["detalhes"]["txId"] == tx_f3
                                         and e["detalhes"].get("pelo") == "outbox" for e in eventos(2)), 30, 1)
    todos.append(tx_f3)
    gerado = esperar(lambda: api(tx_f3).status_code == 200, 90, 2)
    rel.checar("a coordenadora caiu depois de GRAVAR a decisão e antes de publicar; ao voltar, o publicador do "
               "outbox publica e o comprovante COMMIT aparece (no modo do roteiro ele nunca seria gerado)",
               voltou and st2 == 200 and gerado and pelo_outbox_f3
               and api(tx_f3).json()["indice"]["resultado"] == "COMMIT",
               f"1ª resposta {st} (a 2 voltou dentro da espera da agência de entrada, como no cenário 4 da Parte D); "
               f"reinícios {antes}->{reinicios('agencia-2')}; NUVEM_EVENTO_PUBLICADO pelo outbox depois do reinício: "
               f"{pelo_outbox_f3}; API {api(tx_f3).status_code}")
    rel.anexar("Log da coordenadora (agência 2): a decisão gravada, a queda e a publicação pelo outbox depois do reinício",
               "\n".join(ln for ln in compose("logs", "--no-color", "agencia-2", checar=False).splitlines()
                         if tx_f3 in ln and ("2PC_DECISAO" in ln or "NUVEM_" in ln) or "FALHA INJETADA" in ln
                         or "nuvem:" in ln)[-2500:])
    desligar_falhas()

    # --- aborto presumido (cenário 3 da Parte D): agora tem comprovante ---------------------
    tx_c3 = cenario_3(rel, total, repeticoes=1, prefixo="com outbox: ")
    todos += [t for t in tx_c3 if t]
    abort_c3 = esperar(lambda: all((api(t).json().get("indice") or {}).get("resultado") == "ABORT"
                                   for t in tx_c3 if t), 90, 2)
    rel.checar("o aborto presumido da recuperação (cenário 3) ganha comprovante ABORT: na Fase 5, sem o outbox, "
               "a API respondia 404", abort_c3, str([api(t).status_code for t in tx_c3 if t]))

    # --- nenhuma duplicata ----------------------------------------------------------------
    # A tabela tem txId como chave: ela nunca teria duas linhas para o mesmo txId.
    # A prova de que nada foi publicado duas vezes está no log da coordenadora.
    unicos = {t for t in todos if t}
    esperar(lambda: itens_na_tabela() == len(unicos), 60, 2)
    publicacoes = [e["detalhes"]["txId"] for e in eventos(2) if e["tipo"] == "NUVEM_EVENTO_PUBLICADO"
                   and e["detalhes"]["txId"] in unicos]
    repetidos = {t for t in publicacoes if publicacoes.count(t) > 1}
    rel.checar("um comprovante por transferência feita desde que o LocalStack voltou (o reinício apagou o de antes), "
               "e cada evento foi publicado UMA vez (NUVEM_EVENTO_PUBLICADO no log da coordenadora)",
               itens_na_tabela() == len(unicos) and not repetidos and set(publicacoes) == unicos,
               f"itens na tabela: {itens_na_tabela()}; txIds: {len(unicos)}; publicações: {len(publicacoes)}; "
               f"repetidos: {sorted(repetidos)}")

    # --- OUTBOX=0: o modo do roteiro (o evento se perde) -------------------------------
    agencias_com("0")
    logs_2 = compose("logs", "--no-color", "agencia-2", checar=False)
    rel.checar("com OUTBOX=0, a agência diz que está no modo melhor esforço", "melhor esforço, OUTBOX=0" in logs_2)
    nuvem("stop", "localstack")
    st, corpo = transferir(0, 7)
    tx_perdido = corpo.get("txId")
    sem_outbox = outbox() == []
    nuvem("start", "localstack")
    esperar_localstack()
    init_sh()
    time.sleep(10)
    rel.checar("OUTBOX=0: com o LocalStack parado a transferência conclui, nada fica no outbox, e depois do init.sh "
               "o comprovante NÃO existe (404): o evento se perdeu, como na Fase 5",
               st == 200 and sem_outbox and api(tx_perdido).status_code == 404, f"API {api(tx_perdido).status_code}")
    agencias_com("1")

    invariante(rel, "fim da Fase 6", total)
    rel.nota(f"soma final {soma()} (inicial {total}); pendentes 2PC {em_duvida()}; outbox {outbox()}")


def main(caminho: str | None) -> int:
    os.environ["SNS_TOPIC_ARN"] = TOPICO
    os.environ.pop("OUTBOX", None)  # o padrão do compose (1)
    rel = Relatorio("E2E Sprint 4 - Fase 6: funcionalidade adicional (padrão outbox)",
                    ambiente="docs/sprint4/AMBIENTE.md")
    try:
        roteiro(rel)
    except Exception:  # noqa: BLE001
        rel.checar("roteiro executou até o fim sem exceção", False, traceback.format_exc()[-1500:])
    finally:
        nuvem("up", "-d", checar=False)
    if caminho:
        rel.gravar(Path(caminho).resolve())
    print(f"\n{len(rel.linhas) - rel.falhas}/{len(rel.linhas)} OK")
    return 1 if rel.falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
