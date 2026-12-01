"""E2E da Fase 5 do Sprint 4 (Parte F): nuvem local com LocalStack.

As 3 agências e o LocalStack sobem em docker compose (profile `nuvem`). O
roteiro roda de verdade: SNS -> SQS -> Lambda gerar-comprovante -> S3 +
DynamoDB, e a 2ª Lambda (consultar-comprovante) atrás do API Gateway. Cobre
todos os itens da tarefa 10.6 e as três decisões de projeto da 10.2 (nuvem fora
do caminho crítico, entrega "pelo menos uma vez" e batchItemFailures).

Aqui o LocalStack usa também e2e/validacao/compose.nuvem.yml (proxy e CA deste
container; não faz parte do projeto do aluno).

Uso (da raiz do repositório):
    agencia/.venv/bin/python e2e/s4_fase5.py docs/sprint4/e2e/fase5-nuvem.md
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback
import uuid
from pathlib import Path

import httpx

from compose import RAIZ, Relatorio, compose, esperar_lider, esperar_no_ar, eventos, login, pwsh, url
from s4_fase4 import (cenario_2, cenario_3, conta, em_duvida, esperar, invariante, reservas, soma,
                      tipos_desde, transferir)

TOPICO = "arn:aws:sns:us-east-1:000000000000:iceibank-transferencias-concluidas"
FILA = "http://localhost:4566/000000000000/comprovantes"  # QueueUrl no formato do LocalStack
API = "http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/"
ARQUIVOS = ["-f", "docker-compose.yml", "-f", "e2e/validacao/compose.nuvem.yml", "--profile", "nuvem"]
INICIAIS = {0: 1000.0, 1: 1000.0}


def nuvem(*args: str, checar: bool = True, timeout: int = 600) -> str:
    return compose(*ARQUIVOS, *args, checar=checar, timeout=timeout)


def aws(*args: str) -> str:
    """awslocal dentro do container do LocalStack (como nos comandos do roteiro)."""
    return compose("exec", "-T", "localstack", "awslocal", *args, checar=False)


def saude() -> dict:
    try:
        return httpx.get("http://localhost:4566/_localstack/health", timeout=3).json()
    except (httpx.HTTPError, ValueError):
        return {}


def esperar_localstack(timeout: float = 120) -> bool:
    return esperar(lambda: saude().get("services", {}).get("lambda") in ("available", "running"), timeout, 2)


def init_sh() -> tuple[int, str]:
    r = __import__("subprocess").run(["docker", "compose", "exec", "-T", "localstack", "sh", "/scripts/init.sh"],
                                     cwd=RAIZ, capture_output=True, text=True, timeout=600)
    return r.returncode, r.stdout + r.stderr


def item_dynamo(tx_id: str) -> dict | None:
    saida = aws("dynamodb", "get-item", "--table-name", "comprovantes", "--key",
                json.dumps({"txId": {"S": tx_id}}), "--output", "json")
    try:
        item = json.loads(saida or "{}").get("Item")
    except ValueError:
        return None
    return {k: next(iter(v.values())) for k, v in item.items()} if item else None


def objeto_s3(tx_id: str) -> dict | None:
    saida = aws("s3", "cp", f"s3://iceibank-comprovantes/comprovantes/{tx_id}.json", "-")
    try:
        return json.loads(saida)
    except ValueError:
        return None


def api(tx_id: str) -> httpx.Response:
    return httpx.get(API + tx_id, timeout=30)


def mensagens_na_fila() -> int:
    saida = aws("sqs", "get-queue-attributes", "--queue-url", FILA, "--attribute-names",
                "ApproximateNumberOfMessages", "ApproximateNumberOfMessagesNotVisible", "--output", "json")
    try:
        atributos = json.loads(saida)["Attributes"]
    except (ValueError, KeyError):
        return -1
    return int(atributos["ApproximateNumberOfMessages"]) + int(atributos["ApproximateNumberOfMessagesNotVisible"])


def logs_lambda(filtro: str) -> str:
    return aws("logs", "filter-log-events", "--log-group-name", "/aws/lambda/gerar-comprovante",
               "--filter-pattern", filtro, "--query", "events[].message", "--output", "text")


def roteiro(rel: Relatorio) -> None:
    # --- 10.6, itens 1-4: empacotar, subir e criar os recursos ------------------------
    compose("down", "-v", "--remove-orphans", checar=False)
    nuvem("down", "-v", "--remove-orphans", checar=False)
    empacota = pwsh("./serverless/empacotar.ps1")
    rel.anexar("pwsh serverless/empacotar.ps1", empacota)
    rel.checar("item 2: serverless/empacotar.ps1 gera os dois .zip (gerar-comprovante e consultar-comprovante)",
               (RAIZ / "serverless/build/gerar-comprovante.zip").exists()
               and (RAIZ / "serverless/build/consultar-comprovante.zip").exists(), empacota.strip()[-200:])
    nuvem("up", "--build", "-d")
    esperar_no_ar()
    rel.checar("item 3: as 3 agências e o LocalStack no ar; Bully na líder 2", esperar_localstack() and esperar_lider(2))
    saida = pwsh('Invoke-RestMethod -Uri "http://localhost:4566/_localstack/health" | ConvertTo-Json -Depth 3')
    servicos = saude().get("services", {})
    usados = ("sns", "sqs", "lambda", "s3", "dynamodb", "apigateway", "iam", "logs")
    rel.anexar("Invoke-RestMethod http://localhost:4566/_localstack/health (serviços usados)",
               json.dumps({k: servicos.get(k) for k in usados}, indent=2))
    rel.checar("item 3: /_localstack/health mostra disponíveis todos os serviços usados (SNS, SQS, Lambda, S3, "
               "DynamoDB, API Gateway, IAM, Logs)",
               all(servicos.get(k) in ("available", "running") for k in usados) and '"lambda"' in saida,
               str({k: servicos.get(k) for k in usados}))
    info = httpx.get("http://localhost:4566/_localstack/info", timeout=5).json()
    rel.checar("licença ativada com o token da conta (LOCALSTACK_AUTH_TOKEN do .env)",
               info.get("is_license_activated") is True, f"versão {info.get('version')}, edição {info.get('edition')}")
    codigo, saida = init_sh()
    rel.anexar("docker compose exec localstack sh /scripts/init.sh (1ª vez)", saida)
    rel.checar("item 4: init.sh cria tópico, fila, inscrição, bucket, tabela, papel, as duas funções, a ligação "
               "fila -> Lambda e o API Gateway", codigo == 0 and "Pronto." in saida, saida.strip()[-200:])
    codigo2, saida2 = init_sh()
    rel.checar("init.sh pode rodar de novo sem erro (idempotente)", codigo2 == 0 and "Pronto." in saida2,
               saida2.strip()[-200:])
    inscricoes = aws("sns", "list-subscriptions-by-topic", "--topic-arn", TOPICO, "--query",
                     "length(Subscriptions)", "--output", "text").strip()
    rel.checar("rodar o init.sh duas vezes não duplica a inscrição SNS -> SQS", inscricoes == "1", inscricoes)

    for c, s in INICIAIS.items():
        assert httpx.post(f"{url(c % 3)}/contas", json={"id": c, "saldoInicial": s},
                          headers=login(c % 3)).status_code == 201
    total = soma()

    # --- item 5: transferência COMMIT -> comprovante no S3 e no DynamoDB -------------
    ev2 = len(eventos(2))
    inicio = time.monotonic()
    st, corpo = transferir(0, 100)
    tx_ok = corpo.get("txId") if isinstance(corpo, dict) else None
    rel.checar("item 5: transferência entre agências (0 -> 1, 100): 200 COMMIT", st == 200 and corpo["resultado"] == "COMMIT",
               str(corpo)[:160])
    rel.checar("a coordenadora (2) registra NUVEM_EVENTO_PUBLICADO",
               esperar(lambda: "NUVEM_EVENTO_PUBLICADO" in tipos_desde(2, ev2), 15), str(tipos_desde(2, ev2)[-4:]))
    no_s3 = esperar(lambda: objeto_s3(tx_ok) is not None, 120, 2)
    atraso = time.monotonic() - inicio
    comp = objeto_s3(tx_ok) or {}
    rel.checar("o comprovante aparece no S3 (comprovantes/<txId>.json) com resultado COMMIT, valor, contas, "
               "coordenador e mensagem", no_s3 and comp.get("resultado") == "COMMIT" and comp.get("valor") == 100
               and (comp.get("idOrigem"), comp.get("idDestino"), comp.get("coordenador")) == (0, 1, 2)
               and comp.get("mensagem") == "Transferencia concluida." and comp.get("emitidoEm"), str(comp))
    rel.nota(f"Da transferência até o comprovante no S3 (1ª execução da Lambda, com a partida a frio do "
             f"ambiente de execução): {atraso:.1f} s.")
    item = item_dynamo(tx_ok)
    rel.checar("e o índice no DynamoDB (tabela comprovantes, chave txId)",
               item is not None and item.get("resultado") == "COMMIT" and item.get("valor") == "100", str(item))
    listagem = pwsh("docker compose exec localstack awslocal s3 ls s3://iceibank-comprovantes/comprovantes/")
    varredura = pwsh("docker compose exec localstack awslocal dynamodb scan --table-name comprovantes "
                     "--query 'Items[].{txId:txId.S,resultado:resultado.S,valor:valor.N}' --output table")
    rel.anexar("docker compose exec localstack awslocal s3 ls s3://iceibank-comprovantes/comprovantes/", listagem)
    rel.anexar("docker compose exec localstack awslocal dynamodb scan --table-name comprovantes", varredura)
    rel.checar("os comandos do item 5 (s3 ls literal; dynamodb scan com --query/--output table só para "
               "caber na tela) mostram o comprovante",
               f"{tx_ok}.json" in listagem and tx_ok in varredura, listagem.strip()[-160:])

    # --- item 6: transferência abortada -------------------------------------------
    st, corpo = transferir(0, 5000)
    tx_abort = corpo.get("txId") if isinstance(corpo, dict) else None
    rel.checar("item 6: transferência com saldo insuficiente: 422 ABORT", st == 422 and corpo["resultado"] == "ABORT")
    rel.checar("o comprovante do ABORT existe no S3 e no DynamoDB, com resultado ABORT e a mensagem de não realizada",
               esperar(lambda: (objeto_s3(tx_abort) or {}).get("resultado") == "ABORT", 60, 2)
               and (item_dynamo(tx_abort) or {}).get("resultado") == "ABORT"
               and objeto_s3(tx_abort).get("mensagem") == "Transferencia nao realizada.",
               str(objeto_s3(tx_abort)))

    # --- item 7: a 2ª Lambda pelo API Gateway ---------------------------------------
    r = api(tx_ok)
    rel.checar("item 7: GET /comprovantes/{txId} (API Gateway -> consultar-comprovante) com o txId real: 200, "
               "índice do DynamoDB e comprovante do S3", r.status_code == 200 and r.json()["indice"]["resultado"] == "COMMIT"
               and r.json()["comprovante"]["txId"] == tx_ok and r.json()["indice"]["valor"] == 100, r.text[:300])
    rel.anexar(f"GET {API}<txId do COMMIT>", json.dumps(r.json(), ensure_ascii=False, indent=2))
    r = api(tx_abort)
    rel.checar("GET do ABORT: 200 com resultado ABORT", r.status_code == 200 and r.json()["indice"]["resultado"] == "ABORT",
               r.text[:200])
    desconhecido = str(uuid.uuid4())
    r = api(desconhecido)
    rel.checar("GET de um txId que não existe: 404 com mensagem", r.status_code == 404
               and r.json()["erro"] == "Comprovante não encontrado." and r.json()["txId"] == desconhecido, r.text)
    r = api("x" * 101)
    rel.checar("GET com txId fora do formato: 400", r.status_code == 400, r.text)
    saida = pwsh(f'Invoke-RestMethod -Uri "{API}{tx_ok}" | ConvertTo-Json -Depth 4')
    rel.checar("a mesma consulta pelo PowerShell (Invoke-RestMethod) devolve o comprovante", tx_ok in saida,
               saida.strip()[:160])

    # --- 10.2: entrega "pelo menos uma vez" -> a Lambda é idempotente ------------------
    antes = item_dynamo(tx_ok)
    s3_antes = objeto_s3(tx_ok)
    evento = {k: s3_antes[k] for k in ("txId", "resultado", "idOrigem", "idDestino", "valor", "coordenador",
                                       "decididaEm")}
    aws("sns", "publish", "--topic-arn", TOPICO, "--message", json.dumps(evento))
    aws("sns", "publish", "--topic-arn", TOPICO, "--message", json.dumps(evento))
    time.sleep(5)  # a Lambda consome as 2 mensagens
    processou = esperar(lambda: mensagens_na_fila() == 0, 60, 2)
    depois = item_dynamo(tx_ok)
    s3_depois = objeto_s3(tx_ok) or {}
    contagem = aws("dynamodb", "scan", "--table-name", "comprovantes", "--select", "COUNT", "--query", "Count",
                   "--output", "text").strip()
    rel.checar("10.2: o mesmo evento entregue mais 2 vezes (publicado de novo no SNS) é processado sem duplicar: "
               "o índice no DynamoDB continua um só e com o emitidoEm da 1ª vez (attribute_not_exists)",
               processou and depois == antes and contagem == "2",
               f"emitidoEm no DynamoDB {antes.get('emitidoEm')} -> {depois.get('emitidoEm')}; itens na tabela: {contagem}")
    rel.checar("10.2: o comprovante no S3 também não muda na reentrega (mesmo emitidoEm do índice; auditoria "
               "final, bug 7: a Lambda grava o DynamoDB antes do S3)",
               s3_depois.get("emitidoEm") == s3_antes["emitidoEm"] == depois.get("emitidoEm"),
               f"S3 {s3_antes.get('emitidoEm')} -> {s3_depois.get('emitidoEm')}; DynamoDB {depois.get('emitidoEm')}")

    # --- 10.2: falha parcial no lote -> batchItemFailures ------------------------------
    tx_lote = f"lote-{uuid.uuid4()}"
    bom = {**evento, "txId": tx_lote}
    entradas = [{"Id": "ruim", "MessageBody": "isto nao e json"}, {"Id": "bom", "MessageBody": json.dumps(bom)}]
    aws("sqs", "send-message-batch", "--queue-url", FILA, "--entries", json.dumps(entradas))
    processou_bom = esperar(lambda: item_dynamo(tx_lote) is not None, 60, 2)
    time.sleep(8)
    na_fila = mensagens_na_fila()
    falhas_log = logs_lambda('"falha ao processar"')
    rel.checar("10.2: num lote pela fila com uma mensagem inválida, a válida é gravada e só a inválida volta para "
               "a fila", processou_bom and na_fila == 1,
               f"válida no DynamoDB: {processou_bom}; mensagens ainda na fila: {na_fila}")
    trecho_falha = next((ln for ln in falhas_log.splitlines() if "falha ao processar" in ln), "")
    rel.checar("o log da Lambda (CloudWatch Logs do LocalStack) registra 'falha ao processar' para a mensagem "
               "inválida", "falha ao processar" in falhas_log, trecho_falha.strip()[:200])
    # A prova direta: invocar a Lambda com um evento SQS de 2 registros, um ruim e
    # um bom. A resposta tem que listar SÓ o ruim em batchItemFailures.
    tx_direto = f"lote-{uuid.uuid4()}"
    lote = {"Records": [{"messageId": "msg-ruim", "body": "isto nao e json"},
                        {"messageId": "msg-boa", "body": json.dumps({**evento, "txId": tx_direto})}]}
    compose("exec", "-T", "localstack", "awslocal", "lambda", "invoke", "--function-name", "gerar-comprovante",
            "--payload", json.dumps(lote), "/tmp/resposta-lote.json",  # AWS CLI v1 na imagem: payload em texto
            checar=False)
    resposta = compose("exec", "-T", "localstack", "cat", "/tmp/resposta-lote.json", checar=False)
    try:
        resposta_json = json.loads(resposta)
    except ValueError:
        resposta_json = None
    rel.checar("10.2: invocando a gerar-comprovante com um lote de 2 registros (1 inválido), a resposta é "
               "{\"batchItemFailures\": [{\"itemIdentifier\": \"msg-ruim\"}]} e o registro válido é gravado",
               resposta_json == {"batchItemFailures": [{"itemIdentifier": "msg-ruim"}]}
               and item_dynamo(tx_direto) is not None, resposta.strip()[:200])
    aws("sqs", "purge-queue", "--queue-url", FILA)
    for tx_teste in (tx_lote, tx_direto):
        aws("dynamodb", "delete-item", "--table-name", "comprovantes", "--key", json.dumps({"txId": {"S": tx_teste}}))
        aws("s3", "rm", f"s3://iceibank-comprovantes/comprovantes/{tx_teste}.json")
    rel.nota("A mensagem inválida não tem fila de mensagens mortas (DLQ): sem o purge, ela voltaria para a fila "
             "para sempre. O teste limpa a fila e o comprovante de teste (lote-...) no fim do item.")

    # --- timeout: o LocalStack congelado (aceita a conexão e não responde) ----------------
    nuvem("pause", "localstack")
    ev2 = len(eventos(2))
    inicio = time.monotonic()
    st, corpo = transferir(0, 10)
    duracao = time.monotonic() - inicio
    tx_pausa = corpo.get("txId") if isinstance(corpo, dict) else None
    falhou = esperar(lambda: "NUVEM_PUBLICACAO_FALHOU" in tipos_desde(2, ev2), 15, 0.2)
    limite = time.monotonic() - inicio
    detalhe = next((e["detalhes"] for e in eventos(2)[ev2:] if e["tipo"] == "NUVEM_PUBLICACAO_FALHOU"), {})
    nuvem("unpause", "localstack")
    rel.checar("10.3: com o LocalStack congelado (docker compose pause), a transferência responde na hora e a "
               "publicação desiste pelo timeout de leitura (2 s), sem nova tentativa",
               st == 200 and duracao < 1.5 and falhou and detalhe.get("txId") == tx_pausa
               and "Timeout" in detalhe.get("erro", "") and limite < 6,
               f"resposta em {duracao:.2f} s; falha registrada até {limite:.1f} s depois: {detalhe}")

    # --- item 8: a nuvem fora do caminho crítico -----------------------------------------
    nuvem("stop", "localstack")
    ev2 = len(eventos(2))
    inicio = time.monotonic()
    st, corpo = transferir(0, 10)
    duracao = time.monotonic() - inicio
    tx_fora = corpo.get("txId") if isinstance(corpo, dict) else None
    rel.checar("item 8: com o LocalStack parado, a transferência conclui normalmente (200 COMMIT), sem esperar a nuvem",
               st == 200 and corpo["resultado"] == "COMMIT" and duracao < 3, f"{st}; {duracao:.2f} s")
    falhou = esperar(lambda: "NUVEM_PUBLICACAO_FALHOU" in tipos_desde(2, ev2), 15)
    detalhe = next((e["detalhes"] for e in eventos(2)[ev2:] if e["tipo"] == "NUVEM_PUBLICACAO_FALHOU"), {})
    rel.checar("nos logs da coordenadora aparece NUVEM_PUBLICACAO_FALHOU", falhou and detalhe.get("txId") == tx_fora,
               str(detalhe))
    rel.anexar("docker compose logs agencia-2 (NUVEM_*)",
               "\n".join(ln for ln in compose("logs", "--no-color", "agencia-2", checar=False).splitlines()
                         if "NUVEM_" in ln)[-1500:])
    nuvem("start", "localstack")
    esperar_localstack()
    sem_init = api(tx_ok).status_code  # sem o init.sh, nem a API existe (404 do próprio LocalStack)
    codigo, _ = init_sh()
    r_fora, r_antigo = api(tx_fora), api(tx_ok)
    rel.checar("item 8: com o LocalStack de volta (e o init.sh rodado de novo), o comprovante daquela transferência "
               "NÃO existe (404): o evento se perdeu, a publicação é melhor esforço",
               codigo == 0 and r_fora.status_code == 404, f"{r_fora.status_code} {r_fora.text[:120]}")
    rel.checar("e os comprovantes de antes também sumiram: o LocalStack não guarda estado entre reinícios",
               r_antigo.status_code == 404 and "Comprovante não encontrado." in r_antigo.text,
               f"antes do init.sh: {sem_init} do LocalStack (a API ainda não existia); depois: {r_antigo.status_code} "
               "da consultar-comprovante")

    # --- item 10: cenários 2 e 3 da Parte D com o SNS ativo ---------------------------
    esperar_lider(2, timeout=40)
    tx_c2 = cenario_2(rel, total, prefixo="com SNS: ")
    tx_c3 = cenario_3(rel, total, prefixo="com SNS: ")
    ok_c2 = [esperar(lambda t=t: (item_dynamo(t) or {}).get("resultado") == "ABORT", 60, 2) for t in tx_c2 if t]
    rel.checar("item 10: no cenário 2 (participante caiu) a coordenadora decidiu ABORT e o publicou: os 3 "
               "comprovantes ABORT existem", len(ok_c2) == 3 and all(ok_c2), str(tx_c2))
    publicados_c3 = [e for e in eventos(2) if e["tipo"].startswith("NUVEM_") and e["detalhes"].get("txId") in tx_c3]
    sem = [api(t).status_code for t in tx_c3 if t]
    rel.checar("no cenário 3 (coordenadora caiu antes de decidir) o aborto presumido da recuperação NÃO é "
               "publicado: nenhum evento NUVEM_* para esses txIds no log da coordenadora, e nenhum dos 3 tem "
               "comprovante (404). É o caso da Pergunta F3", sem == [404, 404, 404] and not publicados_c3,
               f"API {sem}; eventos NUVEM_* desses txIds: {len(publicados_c3)}")
    invariante(rel, "fim da Fase 5", total)
    rel.nota(f"soma final {soma()} (inicial {total}); reservas {reservas()}; pendentes {em_duvida()}; "
             f"contas {conta(0)['saldo']}/{conta(1)['saldo']}")


def main(caminho: str | None) -> int:
    os.environ["SNS_TOPIC_ARN"] = TOPICO  # como no item 1 da tarefa (no .env do aluno)
    # A Parte F é testada no modo do roteiro (melhor esforço): com o outbox (a
    # funcionalidade adicional, padrão OUTBOX=1) o item 8 teria outra resposta.
    os.environ["OUTBOX"] = "0"
    rel = Relatorio("E2E Sprint 4 - Fase 5 (Parte F): nuvem local com LocalStack", ambiente="docs/sprint4/AMBIENTE.md")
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
