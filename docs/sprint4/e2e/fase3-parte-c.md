# E2E Sprint 4 - Fase 3 (Parte C): coordenador e transferência pelo 2PC

Execução real em 30/11/2026 21:23:51 até 21:24:32 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 25/25 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências no ar (imagem reconstruída sem aio-pika) e Bully na líder 2 | OK |  |
| 2 | 7.3-2/3: transferência 0->1 de 100 pela agência 0: COMMIT; conta 0 = 900 e conta 1 = 600 | OK | {0: 900.0, 1: 600.0, 3: 0.0, 4: 200.0} |
| 3 | 7.3-4: saldo insuficiente: 422 com ABORT e o motivo, sem mudar saldos | OK |  |
| 4 | 7.3-5: destino 99 inexistente (pela agência 1): 422 ABORT CONTA_INEXISTENTE e o débito não ficou | OK |  |
| 5 | docker compose logs mostram as duas fases (preparar/votar e decidir/aplicar) | OK | ['2PC_INICIO', '2PC_PREPARAR_ENVIADO', '2PC_VOTO_SIM', '2PC_DECISAO_COMMIT', '2PC_DECISAO_ENVIADA', '2PC_COMMIT_APLICADO', '2PC_CONCLUIDA', '2PC_VOTO_NAO', '2PC_DECISAO_ABORT'] |
| 6 | destino 99 com entrada na agência 0 (destino local): 404 antes de abrir transação | OK | {"detail":"Conta de destino não encontrada."} |
| 7 | transferência entre contas da mesma agência (0 -> 3) também é 2PC: COMMIT, a agência 0 vota duas vezes | OK | {"txId":"cc159122-e7dc-49f0-b219-dc67a7094562","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"mensagem":"Transferência concluída (2PC: débito e crédito con |
| 8 | entrada pela agência 2 (a líder) para origem na 0: COMMIT | OK | {"txId":"441e08ec-6c4f-440e-955a-31791747cd07","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"mensagem":"Transferência concluída (2PC: débito e crédito con |
| 9 | bruno tenta usar a conta 0 (da ana) com entrada na agência da origem: 403 | OK | {"detail":"Acesso negado: esta conta não pertence ao usuário autenticado."} |
| 10 | bruno tenta pela agência 1: o participante da origem recusa (422 ACESSO_NEGADO), nada muda | OK | {"txId":"608c0506-13ef-4d4d-ad6d-6f39bdb9029e","resultado":"ABORT","motivos":["Acesso negado: a conta de origem não pertence ao usuário."],"codigos":["ACESSO_NEGADO"],"pendentesDeConfirmacao":[],"coor |
| 11 | mesma Idempotency-Key reenviada por outra agência de entrada: mesmo txId, um débito só | OK | 200 200 180.0 |
| 12 | mesma chave com outro valor: 422 CHAVE_REUTILIZADA | OK | {"detail":"Esta Idempotency-Key já foi usada para outra transferência.","codigo":"CHAVE_REUTILIZADA"} |
| 13 | 5 transferências simultâneas de 20 da conta 3 (saldo 50): no máximo 2 COMMIT, sem saldo negativo e sem reserva presa | OK | respostas [200, 200, 422, 422, 422]; conta 3 {'id': 3, 'nomeAluno': 'Ana', 'saldo': 10.0, 'reservado': 0.0, 'disponivel': 10.0, 'vetorAtual': [42, 33, 101], 'dono': 'ana'} |
| 14 | agência 1 parada: transferência 0->1 aborta por timeout (422 NAO_RESPONDEU) e a reserva é liberada | OK | {"txId":"ee86b75d-9fa8-41df-b3b9-0bba27972c38","resultado":"ABORT","motivos":["A agência 1 não respondeu a tempo."],"codigos":["NAO_RESPONDEU"],"pendentesDeConfirmacao":[1],"coordenador":2,"detail":"Transferência não realizada: A agência 1 não respon |
| 15 | quando a agência 1 volta, a reentrega entrega o ABORT e a coordenação fica CONCLUIDA | OK |  |
| 16 | líder 2 parada: as agências 0 e 1 elegem a 1 | OK |  |
| 17 | com a 1 na liderança, a transferência é coordenada por ela (coordenador = 1) | OK | {"txId":"781ff4c0-4735-41d9-bffb-fa5e99dd8150","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":1,"mensagem":"Transferência concluída (2PC: débito e crédito con |
| 18 | a 2 volta e retoma a liderança | OK |  |
| 19 | /sincronizar com TRANSFERENCIA passa pelo 2PC e aplica uma vez (reenvio igual) | OK | {"id":0,"nomeAluno":"Ana","saldo":828.0,"reservado":0.0,"disponivel":828.0,"vetorAtual":[67,75,161],"dono":"ana","mensagem":"Transferência concluída (2PC: débito e crédito confirmados).","txId":"68046 |
| 20 | /sincronizar com vetor antigo: 409 CONFLITO_VETOR, sem transferir | OK | {"erro":"Conflito detectado: o estado da conta mudou desde a última sincronização do app.","detail":"Conflito: a conta mudou desde a última vez que o app a leu.","codigo":"CONFLITO_VETOR","relacao":"A |
| 21 | tarefa 6.5 com a agência 2 no ar: ela não conhece 'teste-65-no-ar' e responde ABORT (aborto presumido); o participante libera a reserva sozinho (DECISOES, observações) | OK | reservado logo depois: 100.0 |
| 22 | o COMMIT manual que chega depois é recusado (409 DECISAO_CONFLITANTE), e não um 'ok' falso | OK | {"erro":"Decisão COMMIT contradiz o estado desta transação neste participante.","codigo":"DECISAO_CONFLITANTE"} |
| 23 | /2pc/transacoes na líder: todas as coordenações terminaram (CONCLUIDA) | OK | ['CONCLUIDA'] |
| 24 | mesclar_logs.py (logs copiados dos volumes com docker compose cp) lista pares causais decisão -> aplicação pelo txId | OK | === Pares CAUSAIS decisao (coordenadora) -> aplicacao (participante) do 2PC (22) === |
| 25 | invariante: a soma dos saldos não mudou (1700.0) e nenhuma reserva ficou presa | OK | soma 1700.0; saldos {0: 828.0, 1: 682.0, 3: 10.0, 4: 180.0} |

## Observações e medições

- saldos iniciais {0: 1000.0, 1: 500.0, 3: 0.0, 4: 200.0} (soma 1700.0)
- Sprint 2 (mesmo caso, 0 -> conta inexistente em outra agência): o débito era aplicado e o crédito ia para a DLQ sem estorno (docs/sprint4/e2e/fase1-regressao-s1-s2.md, conciliação: conta 0 = 69,70 com o débito de 5 que não voltou). No 2PC o voto NAO do destino aborta antes de qualquer débito.

## Tarefa 7.3 no PowerShell (entrada pela agência 0, que não é a líder)

```

segunda-feira, 30 de novembro de 2026 21:24:08


txId                   : aceea31f-84c1-4337-aa00-28cf9abaadf7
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
vetorAtual : {7, 5, 10}
dono       : ana


id         : 1
nomeAluno  : Ana
saldo      : 600
reservado  : 0
disponivel : 600
vetorAtual : {5, 7, 11}
dono       : ana

Status: 422

{
  "txId": "981a00b5-69dc-4170-9cbb-984cb52ae048",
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
      7,
      5,
      10
    ],
    "dono": "ana"
  }
}
Status: 422

{
  "txId": "51c65a07-1501-4c17-b29a-c1615a3169e6",
  "resultado": "ABORT",
  "motivos": [
    "Conta n\u00E3o encontrada nesta ag\u00EAncia."
  ],
  "codigos": [
    "CONTA_INEXISTENTE"
  ],
  "pendentesDeConfirmacao": [],
  "coordenador": 2,
  "detail": "Transfer\u00EAncia n\u00E3o realizada: Conta n\u00E3o encontrada nesta ag\u00EAncia.",
  "mensagem": "Transfer\u00EAncia n\u00E3o realizada: Conta n\u00E3o encontrada nesta ag\u00EAncia."
}

id         : 0
nomeAluno  : Ana
saldo      : 900
reservado  : 0
disponivel : 900
vetorAtual : {7, 5, 10}
dono       : ana
```

## docker compose logs (eventos 2PC da tarefa 7.3)

```
agencia-1-1  | [Vetor [0, 5, 6]] 2PC_VOTO_SIM {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 100.0, 'coordenador': 2}
agencia-1-1  | [Vetor [5, 7, 11]] 2PC_COMMIT_APLICADO {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 100.0, 'coordenador': 2, 'novoSaldo': 600.0, 'reservado': 0.0}
agencia-1-1  | [Vetor [7, 9, 17]] 2PC_VOTO_SIM {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 5000.0, 'coordenador': 2}
agencia-1-1  | [Vetor [9, 11, 22]] 2PC_ABORT_APLICADO {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 5000.0, 'coordenador': 2, 'novoSaldo': 600.0, 'reservado': 0.0}
agencia-0-1  | [Vetor [5, 0, 5]] 2PC_VOTO_SIM {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 100.0, 'coordenador': 2}
agencia-0-1  | [Vetor [7, 5, 10]] 2PC_COMMIT_APLICADO {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 100.0, 'coordenador': 2, 'novoSaldo': 900.0, 'reservado': 0.0}
agencia-0-1  | [Vetor [9, 7, 16]] 2PC_VOTO_NAO {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 5000.0, 'coordenador': 2, 'motivo': 'Saldo insuficiente.', 'codigo': 'SALDO_INSUFICIENTE'}
agencia-0-1  | [Vetor [12, 11, 27]] 2PC_VOTO_SIM {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2}
agencia-0-1  | [Vetor [14, 11, 28]] 2PC_VOTO_NAO {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'tipo': 'CREDITO', 'idConta': 99, 'valor': 30.0, 'coordenador': 2, 'motivo': 'Conta não encontrada nesta agência.', 'codigo': 'CONTA_INEXISTENTE'}
agencia-0-1  | [Vetor [16, 11, 32]] 2PC_ABORT_APLICADO {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 900.0, 'reservado': 0.0}
agencia-2-1  | [Vetor [0, 0, 4]] 2PC_INICIO {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'idOrigem': 0, 'idDestino': 1, 'valor': 100.0}
agencia-2-1  | [Vetor [0, 0, 5]] 2PC_PREPARAR_ENVIADO {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 100.0}}
agencia-2-1  | [Vetor [0, 0, 6]] 2PC_PREPARAR_ENVIADO {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 100.0}}
agencia-2-1  | [Vetor [5, 5, 9]] 2PC_DECISAO_COMMIT {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'idOrigem': 0, 'idDestino': 1, 'valor': 100.0, 'decisao': 'COMMIT'}
agencia-2-1  | [Vetor [5, 5, 10]] 2PC_DECISAO_ENVIADA {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'para': 0, 'decisao': 'COMMIT'}
agencia-2-1  | [Vetor [5, 5, 11]] 2PC_DECISAO_ENVIADA {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'para': 1, 'decisao': 'COMMIT'}
agencia-2-1  | [Vetor [7, 7, 14]] 2PC_CONCLUIDA {'txId': 'aceea31f-84c1-4337-aa00-28cf9abaadf7', 'decisao': 'COMMIT'}
agencia-2-1  | [Vetor [7, 7, 15]] 2PC_INICIO {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000.0}
agencia-2-1  | [Vetor [7, 7, 16]] 2PC_PREPARAR_ENVIADO {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 5000.0}}
agencia-2-1  | [Vetor [7, 7, 17]] 2PC_PREPARAR_ENVIADO {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 5000.0}}
agencia-2-1  | [Vetor [9, 9, 20]] 2PC_DECISAO_ABORT {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000.0, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [9, 9, 21]] 2PC_DECISAO_ENVIADA {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'para': 0, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [9, 9, 22]] 2PC_DECISAO_ENVIADA {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'para': 1, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [9, 11, 25]] 2PC_CONCLUIDA {'txId': '981a00b5-69dc-4170-9cbb-984cb52ae048', 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [9, 11, 26]] 2PC_INICIO {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'idOrigem': 0, 'idDestino': 99, 'valor': 30.0}
agencia-2-1  | [Vetor [9, 11, 27]] 2PC_PREPARAR_ENVIADO {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0}}
agencia-2-1  | [Vetor [9, 11, 28]] 2PC_PREPARAR_ENVIADO {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'para': 0, 'operacao': {'tipo': 'CREDITO', 'idConta': 99, 'valor': 30.0}}
agencia-2-1  | [Vetor [14, 11, 31]] 2PC_DECISAO_ABORT {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'idOrigem': 0, 'idDestino': 99, 'valor': 30.0, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [14, 11, 32]] 2PC_DECISAO_ENVIADA {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'para': 0, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [14, 11, 33]] 2PC_DECISAO_ENVIADA {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'para': 0, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [16, 11, 36]] 2PC_CONCLUIDA {'txId': '51c65a07-1501-4c17-b29a-c1615a3169e6', 'decisao': 'ABORT'}
```
