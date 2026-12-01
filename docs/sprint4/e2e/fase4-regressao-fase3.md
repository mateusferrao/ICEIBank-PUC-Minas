# E2E Sprint 4 - Fase 3 (Parte C): coordenador e transferência pelo 2PC

Execução real em 30/11/2026 22:34:41 até 22:35:20 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 26/26 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências no ar (imagem reconstruída sem aio-pika) e Bully na líder 2 | OK |  |
| 2 | 7.3-2/3: transferência 0->1 de 100 pela agência 0: COMMIT; conta 0 = 900 e conta 1 = 600 | OK | {0: 900.0, 1: 600.0, 3: 0.0, 4: 200.0} |
| 3 | 7.3-4: saldo insuficiente: 422 com ABORT e o motivo, sem mudar saldos | OK |  |
| 4 | 7.3-5: destino 99 inexistente (pela agência 0, como no roteiro): 422 ABORT CONTA_INEXISTENTE e o débito não ficou | OK |  |
| 5 | docker compose logs mostram as duas fases (preparar/votar e decidir/aplicar) | OK | ['2PC_INICIO', '2PC_PREPARAR_ENVIADO', '2PC_VOTO_SIM', '2PC_DECISAO_COMMIT', '2PC_DECISAO_ENVIADA', '2PC_COMMIT_APLICADO', '2PC_CONCLUIDA', '2PC_VOTO_NAO', '2PC_DECISAO_ABORT'] |
| 6 | destino 100 inexistente (da agência 1) com entrada pela agência 1: também 422 ABORT CONTA_INEXISTENTE | OK | {"txId":"32f7e3b7-d753-400f-b3a3-160f41c8c0d9","resultado":"ABORT","motivos":["Conta de destino 100 não encontrada."],"codigos":["CONTA_INEXISTENTE"],"pendentesDeConfirmacao":[],"coordenador":2,"detai |
| 7 | transferência entre contas da mesma agência (0 -> 3) também é 2PC: COMMIT, a agência 0 vota duas vezes | OK | {"txId":"bcf151ce-dc18-4480-9198-b99a1fc0f543","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"mensagem":"Transferência concluída (2PC: débito e crédito con |
| 8 | entrada pela agência 2 (a líder) para origem na 0: COMMIT | OK | {"txId":"283f452f-1158-4035-a24c-f3259c0d8ddb","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"mensagem":"Transferência concluída (2PC: débito e crédito con |
| 9 | bruno tenta usar a conta 0 (da ana) com entrada na agência da origem: 403 | OK | {"detail":"Acesso negado: esta conta não pertence ao usuário autenticado."} |
| 10 | bruno tenta pela agência 1: o participante da origem recusa (422 ACESSO_NEGADO), nada muda | OK | {"txId":"0a1effe7-18ee-479d-9762-c3ab98b1486a","resultado":"ABORT","motivos":["Acesso negado: a conta de origem não pertence ao usuário."],"codigos":["ACESSO_NEGADO"],"pendentesDeConfirmacao":[],"coor |
| 11 | transferência 2 -> 5 (as duas contas na líder 2): ela coordena e participa duas vezes; COMMIT | OK | {"txId":"b8ea745b-38f7-4060-9d81-20544381c85a","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"mensagem":"Transferência concluída (2PC: débito e crédito con |
| 12 | mesma Idempotency-Key reenviada por outra agência de entrada: mesmo txId, um débito só | OK | 200 200 180.0 |
| 13 | mesma chave com outro valor: 422 CHAVE_REUTILIZADA | OK | {"detail":"Esta Idempotency-Key já foi usada para outra transferência.","codigo":"CHAVE_REUTILIZADA"} |
| 14 | 5 transferências simultâneas de 20 da conta 3 (saldo 50): no máximo 2 COMMIT, sem saldo negativo e sem reserva presa | OK | respostas [200, 200, 422, 422, 422]; conta 3 {'id': 3, 'nomeAluno': 'Ana', 'saldo': 10.0, 'reservado': 0.0, 'disponivel': 10.0, 'vetorAtual': [47, 43, 139], 'dono': 'ana'} |
| 15 | agência 1 parada: transferência 0->1 aborta por timeout (422 NAO_RESPONDEU) e a reserva é liberada | OK | {"txId":"469f8a55-cca2-4e2e-8c40-3c8f1dd074c8","resultado":"ABORT","motivos":["A agência 1 não respondeu a tempo."],"codigos":["NAO_RESPONDEU"],"pendentesDeConfirmacao":[1],"coordenador":2,"detail":"Transferência não realizada: A agência 1 não respon |
| 16 | quando a agência 1 volta, a reentrega entrega o ABORT e a coordenação fica CONCLUIDA | OK |  |
| 17 | líder 2 parada: as agências 0 e 1 elegem a 1 | OK |  |
| 18 | com a 1 na liderança, a transferência é coordenada por ela (coordenador = 1) | OK | {"txId":"018bae14-d38a-4989-9691-1413bb60f888","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":1,"mensagem":"Transferência concluída (2PC: débito e crédito con |
| 19 | a 2 volta e retoma a liderança | OK |  |
| 20 | /sincronizar com TRANSFERENCIA passa pelo 2PC e aplica uma vez (reenvio igual) | OK | {"id":0,"nomeAluno":"Ana","saldo":828.0,"reservado":0.0,"disponivel":828.0,"vetorAtual":[74,88,203],"dono":"ana","mensagem":"Transferência concluída (2PC: débito e crédito confirmados).","txId":"68046 |
| 21 | /sincronizar com vetor antigo: 409 CONFLITO_VETOR, sem transferir | OK | {"erro":"Conflito detectado: o estado da conta mudou desde a última sincronização do app.","detail":"Conflito: a conta mudou desde a última vez que o app a leu.","codigo":"CONFLITO_VETOR","relacao":"A |
| 22 | tarefa 6.5 com a agência 2 no ar: ela não conhece 'teste-65-no-ar' e responde ABORT (aborto presumido); o participante libera a reserva sozinho (DECISOES, observações) | OK | reservado logo depois: 100.0 |
| 23 | o COMMIT manual que chega depois é recusado (409 DECISAO_CONFLITANTE), e não um 'ok' falso | OK | {"erro":"Decisão COMMIT contradiz o estado desta transação neste participante.","codigo":"DECISAO_CONFLITANTE"} |
| 24 | /2pc/transacoes na líder: todas as coordenações terminaram (CONCLUIDA) | OK | ['CONCLUIDA'] |
| 25 | mesclar_logs.py (logs copiados dos volumes com docker compose cp) lista pares causais decisão -> aplicação pelo txId | OK | === Pares CAUSAIS decisao (coordenadora) -> aplicacao (participante) do 2PC (23) === |
| 26 | invariante: a soma dos saldos não mudou (1800.0) e nenhuma reserva ficou presa | OK | soma 1800.0; saldos {0: 828.0, 1: 682.0, 3: 10.0, 4: 180.0, 2: 70.0, 5: 30.0} |

## Observações e medições

- saldos iniciais {0: 1000.0, 1: 500.0, 3: 0.0, 4: 200.0} (soma 1700.0)
- Sprint 2 (mesmo caso, 0 -> conta inexistente em outra agência): o débito era aplicado e o crédito ia para a DLQ sem estorno (docs/sprint4/e2e/fase1-regressao-s1-s2.md, conciliação: conta 0 = 69,70 com o débito de 5 que não voltou). No 2PC o voto NAO do destino aborta antes de qualquer débito.

## Tarefa 7.3 no PowerShell (entrada pela agência 0, que não é a líder)

```

segunda-feira, 30 de novembro de 2026 22:34:52


txId                   : 54307d00-9f7e-43e0-b507-6e9919ffe288
resultado              : COMMIT
motivos                : {}
codigos                : {}
pendentesDeConfirmacao : {}
coordenador            : 2
mensagem               : Transferência concluída (2PC: débito e crédito 
                         confirmados).
contaOrigem            : @{id=0; nomeAluno=Ana; saldo=900; reservado=0; 
                         disponivel=900; vetorAtual=System.Object[]; dono=ana}


id         : 0
nomeAluno  : Ana
saldo      : 900
reservado  : 0
disponivel : 900
vetorAtual : {10, 12, 19}
dono       : ana


id         : 1
nomeAluno  : Ana
saldo      : 600
reservado  : 0
disponivel : 600
vetorAtual : {8, 14, 20}
dono       : ana

Status: 422

{
  "txId": "8091c82a-2333-49c0-9bde-12deedc36cc0",
  "resultado": "ABORT",
  "motivos": [
    "Saldo insuficiente."
  ],
  "codigos": [
    "SALDO_INSUFICIENTE"
  ],
  "pendentesDeConfirmacao": [],
  "coordenador": 2,
  "detail": "Transfer\u00EAncia n\u00E3o realizada: Saldo insuficiente.",
  "mensagem": "Transfer\u00EAncia n\u00E3o realizada: Saldo insuficiente.",
  "contaOrigem": {
    "id": 0,
    "nomeAluno": "Ana",
    "saldo": 900.0,
    "reservado": 0.0,
    "disponivel": 900.0,
    "vetorAtual": [
      10,
      12,
      19
    ],
    "dono": "ana"
  }
}
Status: 422

{
  "txId": "970a9012-f577-4abc-9c84-113e9186cefb",
  "resultado": "ABORT",
  "motivos": [
    "Conta de destino 99 n\u00E3o encontrada."
  ],
  "codigos": [
    "CONTA_INEXISTENTE"
  ],
  "pendentesDeConfirmacao": [],
  "coordenador": 2,
  "detail": "Transfer\u00EAncia n\u00E3o realizada: Conta de destino 99 n\u00E3o encontrada.",
  "mensagem": "Transfer\u00EAncia n\u00E3o realizada: Conta de destino 99 n\u00E3o encontrada.",
  "contaOrigem": {
    "id": 0,
    "nomeAluno": "Ana",
    "saldo": 900.0,
    "reservado": 0.0,
    "disponivel": 900.0,
    "vetorAtual": [
      10,
      12,
      19
    ],
    "dono": "ana"
  }
}

id         : 0
nomeAluno  : Ana
saldo      : 900
reservado  : 0
disponivel : 900
vetorAtual : {10, 12, 19}
dono       : ana
```

## docker compose logs (eventos 2PC da tarefa 7.3)

```
agencia-2-1  | [Vetor [2, 6, 13]] 2PC_INICIO {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'idOrigem': 0, 'idDestino': 1, 'valor': 100.0}
agencia-2-1  | [Vetor [2, 6, 14]] 2PC_PREPARAR_ENVIADO {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 100.0}}
agencia-2-1  | [Vetor [2, 6, 15]] 2PC_PREPARAR_ENVIADO {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 100.0}}
agencia-2-1  | [Vetor [8, 12, 18]] 2PC_DECISAO_COMMIT {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'idOrigem': 0, 'idDestino': 1, 'valor': 100.0, 'decisao': 'COMMIT'}
agencia-2-1  | [Vetor [8, 12, 19]] 2PC_DECISAO_ENVIADA {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1  | [Vetor [8, 12, 20]] 2PC_DECISAO_ENVIADA {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1  | [Vetor [10, 14, 23]] 2PC_CONCLUIDA {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'decisao': 'COMMIT'}
agencia-2-1  | [Vetor [10, 14, 24]] 2PC_INICIO {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000.0}
agencia-2-1  | [Vetor [10, 14, 25]] 2PC_PREPARAR_ENVIADO {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 5000.0}}
agencia-2-1  | [Vetor [10, 14, 26]] 2PC_PREPARAR_ENVIADO {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 5000.0}}
agencia-2-1  | [Vetor [12, 16, 29]] 2PC_DECISAO_ABORT {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000.0, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [12, 16, 30]] 2PC_DECISAO_ENVIADA {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [12, 16, 31]] 2PC_DECISAO_ENVIADA {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [12, 18, 34]] 2PC_CONCLUIDA {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [12, 18, 35]] 2PC_INICIO {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'idOrigem': 0, 'idDestino': 99, 'valor': 30.0}
agencia-2-1  | [Vetor [12, 18, 36]] 2PC_PREPARAR_ENVIADO {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0}}
agencia-2-1  | [Vetor [12, 18, 37]] 2PC_PREPARAR_ENVIADO {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'para': 0, 'operacao': {'tipo': 'CREDITO', 'idConta': 99, 'valor': 30.0}}
agencia-2-1  | [Vetor [17, 18, 40]] 2PC_DECISAO_ABORT {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'idOrigem': 0, 'idDestino': 99, 'valor': 30.0, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [17, 18, 41]] 2PC_DECISAO_ENVIADA {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [17, 18, 42]] 2PC_DECISAO_ENVIADA {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [19, 18, 45]] 2PC_CONCLUIDA {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'decisao': 'ABORT'}
agencia-0-1  | [Vetor [8, 6, 14]] 2PC_VOTO_SIM {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 100.0, 'coordenador': 2}
agencia-0-1  | [Vetor [10, 12, 19]] 2PC_COMMIT_APLICADO {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 100.0, 'coordenador': 2, 'novoSaldo': 900.0, 'reservado': 0.0}
agencia-0-1  | [Vetor [12, 14, 25]] 2PC_VOTO_NAO {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 5000.0, 'coordenador': 2, 'motivo': 'Saldo insuficiente.', 'codigo': 'SALDO_INSUFICIENTE'}
agencia-0-1  | [Vetor [15, 18, 36]] 2PC_VOTO_SIM {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2}
agencia-0-1  | [Vetor [17, 18, 37]] 2PC_VOTO_NAO {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'tipo': 'CREDITO', 'idConta': 99, 'valor': 30.0, 'coordenador': 2, 'motivo': 'Conta de destino 99 não encontrada.', 'codigo': 'CONTA_INEXISTENTE'}
agencia-0-1  | [Vetor [19, 18, 41]] 2PC_ABORT_APLICADO {'txId': '970a9012-f577-4abc-9c84-113e9186cefb', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 900.0, 'reservado': 0.0}
agencia-1-1  | [Vetor [2, 12, 15]] 2PC_VOTO_SIM {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 100.0, 'coordenador': 2}
agencia-1-1  | [Vetor [8, 14, 20]] 2PC_COMMIT_APLICADO {'txId': '54307d00-9f7e-43e0-b507-6e9919ffe288', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 100.0, 'coordenador': 2, 'novoSaldo': 600.0, 'reservado': 0.0}
agencia-1-1  | [Vetor [10, 16, 26]] 2PC_VOTO_SIM {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 5000.0, 'coordenador': 2}
agencia-1-1  | [Vetor [12, 18, 31]] 2PC_ABORT_APLICADO {'txId': '8091c82a-2333-49c0-9bde-12deedc36cc0', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 5000.0, 'coordenador': 2, 'novoSaldo': 600.0, 'reservado': 0.0}
```
