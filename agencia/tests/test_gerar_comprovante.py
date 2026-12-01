"""Lambda gerar-comprovante (serverless/gerar-comprovante/index.mjs), rodada no
Node com S3 e DynamoDB falsos, numa pasta temporária (auditoria final, bug 7):

1. reentrega (SQS e o outbox entregam "pelo menos uma vez"): o comprovante no S3
   e o índice no DynamoDB ficam com o mesmo emitidoEm, o da 1ª entrega;
2. um segundo resultado para o mesmo txId não troca o comprovante já emitido;
3. mensagem sem txId: nada é gravado e ela não volta para a fila.

Precisa do `node`; sem ele, os testes são pulados.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ORIGINAL = Path(__file__).resolve().parents[2] / "serverless" / "gerar-comprovante" / "index.mjs"
NODE = shutil.which("node") or ("/opt/node22/bin/node" if Path("/opt/node22/bin/node").exists() else None)

FALSOS = {
    "client-s3": """
export const S3_OBJETOS = (globalThis.S3_OBJETOS ??= {});
export class PutObjectCommand { constructor(input) { this.input = input; } }
export class S3Client { constructor() {} async send(cmd) { S3_OBJETOS[cmd.input.Key] = JSON.parse(cmd.input.Body); return {}; } }
""",
    "client-dynamodb": "export class DynamoDBClient { constructor() {} }\n",
    "lib-dynamodb": """
export const TABELA = (globalThis.TABELA ??= {});
export class PutCommand { constructor(input) { this.input = input; } }
export class GetCommand { constructor(input) { this.input = input; } }
export const DynamoDBDocumentClient = { from() { return { async send(cmd) {
  if (cmd instanceof GetCommand) return { Item: TABELA[cmd.input.Key.txId] };
  const item = cmd.input.Item;
  if (typeof item.txId !== 'string') { const e = new Error('Missing the key txId'); e.name = 'ValidationException'; throw e; }
  if (TABELA[item.txId]) { const e = new Error('conditional'); e.name = 'ConditionalCheckFailedException'; throw e; }
  TABELA[item.txId] = item; return {};
} }; } };
""",
}

CENARIO = """
import { handler } from './index.mjs';
const caso = process.argv[2];
const msg = (o) => ({ messageId: 'm' + Math.random(), body: JSON.stringify(o) });
const ev = { txId: 't1', resultado: 'COMMIT', idOrigem: 0, idDestino: 1, valor: 10, coordenador: 2, decididaEm: '2026-01-01T00:00:00.000Z' };
const espera = () => new Promise((r) => setTimeout(r, 20));
let saida = {};
if (caso === 'reentrega') {
  await handler({ Records: [msg(ev)] }); await espera();
  await handler({ Records: [msg(ev)] });
  saida = { s3: globalThis.S3_OBJETOS['comprovantes/t1.json'].emitidoEm, dynamo: globalThis.TABELA['t1'].emitidoEm };
} else if (caso === 'outro-resultado') {
  await handler({ Records: [msg(ev)] }); await espera();
  const r = await handler({ Records: [msg({ ...ev, resultado: 'ABORT' })] });
  saida = { s3: globalThis.S3_OBJETOS['comprovantes/t1.json'].resultado, dynamo: globalThis.TABELA['t1'].resultado,
            falhas: r.batchItemFailures.length };
} else if (caso === 'sem-txid') {
  const r = await handler({ Records: [msg({ resultado: 'COMMIT' })] });
  saida = { falhas: r.batchItemFailures.length, chavesS3: Object.keys(globalThis.S3_OBJETOS) };
}
console.log(JSON.stringify(saida));
"""


def rodar(tmp_path, caso):
    for nome, codigo in FALSOS.items():
        pasta = tmp_path / "node_modules" / "@aws-sdk" / nome
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "package.json").write_text(json.dumps({"name": f"@aws-sdk/{nome}", "type": "module",
                                                        "main": "index.js"}))
        (pasta / "index.js").write_text(codigo)
    shutil.copy(ORIGINAL, tmp_path / "index.mjs")
    (tmp_path / "cenario.mjs").write_text(CENARIO)
    r = subprocess.run([NODE, "cenario.mjs", caso], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


pytestmark = pytest.mark.skipif(NODE is None, reason="node não instalado")


def test_reentrega_nao_muda_o_comprovante_ja_emitido(tmp_path):
    r = rodar(tmp_path, "reentrega")
    assert r["s3"] == r["dynamo"], f"S3 e DynamoDB divergem depois da reentrega: {r}"


def test_segundo_resultado_para_o_mesmo_txid_nao_troca_o_comprovante(tmp_path):
    r = rodar(tmp_path, "outro-resultado")
    assert r == {"s3": "COMMIT", "dynamo": "COMMIT", "falhas": 0}, r


def test_mensagem_sem_txid_nao_grava_nada_e_nao_volta_para_a_fila(tmp_path):
    r = rodar(tmp_path, "sem-txid")
    assert r == {"falhas": 0, "chavesS3": []}, r
