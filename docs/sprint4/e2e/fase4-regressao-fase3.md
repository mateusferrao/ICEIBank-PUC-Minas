# E2E Sprint 4 - Fase 3 (Parte C): coordenador e transferência pelo 2PC

Execução real em 30/11/2026 22:58:07 até 22:58:38 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 26/26 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências no ar (imagem reconstruída sem aio-pika) e Bully na líder 2 | OK |  |
| 2 | 7.3-2/3: transferência 0->1 de 100 pela agência 0: COMMIT; conta 0 = 900 e conta 1 = 600 | OK | {0: 900.0, 1: 600.0, 3: 0.0, 4: 200.0} |
| 3 | 7.3-4: saldo insuficiente: 422 com ABORT e o motivo, sem mudar saldos | OK |  |
| 4 | 7.3-5: destino 99 inexistente (pela agência 0, como no roteiro): 422 ABORT CONTA_INEXISTENTE e o débito não ficou | OK |  |
| 5 | docker compose logs mostram as duas fases (preparar/votar e decidir/aplicar) | OK | ['2PC_INICIO', '2PC_PREPARAR_ENVIADO', '2PC_VOTO_SIM', '2PC_DECISAO_COMMIT', '2PC_DECISAO_ENVIADA', '2PC_COMMIT_APLICADO', '2PC_CONCLUIDA', '2PC_VOTO_NAO', '2PC_DECISAO_ABORT'] |
| 6 | destino 100 inexistente (da agência 1) com entrada pela agência 1: também 422 ABORT CONTA_INEXISTENTE | OK | {"txId":"c8c0b2de-ce7c-4909-99d7-45177d4fcb8a","resultado":"ABORT","motivos":["Conta de destino 100 não encontrada."],"codigos":["CONTA_INEXISTENTE"],"pendentesDeConfirmacao":[],"coordenador":2,"vetor |
| 7 | transferência entre contas da mesma agência (0 -> 3) também é 2PC: COMMIT, a agência 0 vota duas vezes | OK | {"txId":"f71c4d57-674e-447a-9922-c6ffd21cd128","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"vetorDecisao":[28,17,58],"mensagem":"Transferência concluída  |
| 8 | entrada pela agência 2 (a líder) para origem na 0: COMMIT | OK | {"txId":"9f9c738e-0ac1-41f2-932f-236fa6859f93","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"vetorDecisao":[34,20,69],"mensagem":"Transferência concluída  |
| 9 | bruno tenta usar a conta 0 (da ana) com entrada na agência da origem: 403 | OK | {"detail":"Acesso negado: esta conta não pertence ao usuário autenticado."} |
| 10 | bruno tenta pela agência 1: o participante da origem recusa (422 ACESSO_NEGADO), nada muda | OK | {"txId":"4b403a8c-6060-4e45-beb9-69bdacc93d55","resultado":"ABORT","motivos":["Acesso negado: a conta de origem não pertence ao usuário."],"codigos":["ACESSO_NEGADO"],"pendentesDeConfirmacao":[],"coor |
| 11 | transferência 2 -> 5 (as duas contas na líder 2): ela coordena e participa duas vezes; COMMIT | OK | {"txId":"4dbf4d17-d511-4879-84d8-9a2a82cd8e57","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":2,"vetorDecisao":[38,26,97],"mensagem":"Transferência concluída  |
| 12 | mesma Idempotency-Key reenviada por outra agência de entrada: mesmo txId, um débito só | OK | 200 200 180.0 |
| 13 | mesma chave com outro valor: 422 CHAVE_REUTILIZADA | OK | {"detail":"Esta Idempotency-Key já foi usada para outra transferência.","codigo":"CHAVE_REUTILIZADA"} |
| 14 | 5 transferências simultâneas de 20 da conta 3 (saldo 50): no máximo 2 COMMIT, sem saldo negativo e sem reserva presa | OK | respostas [200, 200, 422, 422, 422]; conta 3 {'id': 3, 'nomeAluno': 'Ana', 'saldo': 10.0, 'reservado': 0.0, 'disponivel': 10.0, 'vetorAtual': [49, 42, 139], 'dono': 'ana'} |
| 15 | agência 1 parada: transferência 0->1 aborta por timeout (422 NAO_RESPONDEU) e a reserva é liberada | OK | {"txId":"7dd480b1-8539-4e2f-84ca-64e131415859","resultado":"ABORT","motivos":["A agência 1 não respondeu a tempo."],"codigos":["NAO_RESPONDEU"],"pendentesDeConfirmacao":[1],"coordenador":2,"vetorDecisao":[58,54,178],"detail":"Transferência não realiz |
| 16 | quando a agência 1 volta, a reentrega entrega o ABORT e a coordenação fica CONCLUIDA | OK |  |
| 17 | líder 2 parada: as agências 0 e 1 elegem a 1 | OK |  |
| 18 | com a 1 na liderança, a transferência é coordenada por ela (coordenador = 1) | OK | {"txId":"5865f8f2-53a6-4575-b0ab-f7b73d22a982","resultado":"COMMIT","motivos":[],"codigos":[],"pendentesDeConfirmacao":[],"coordenador":1,"vetorDecisao":[67,72,186],"mensagem":"Transferência concluída |
| 19 | a 2 volta e retoma a liderança | OK |  |
| 20 | /sincronizar com TRANSFERENCIA passa pelo 2PC e aplica uma vez (reenvio igual) | OK | {"id":0,"nomeAluno":"Ana","saldo":828.0,"reservado":0.0,"disponivel":828.0,"vetorAtual":[74,82,198],"dono":"ana","mensagem":"Transferência concluída (2PC: débito e crédito confirmados).","txId":"68046 |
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

segunda-feira, 30 de novembro de 2026 22:58:13


txId                   : da64bdbc-9184-4798-94ed-797d96f6535b
resultado              : COMMIT
motivos                : {}
codigos                : {}
pendentesDeConfirmacao : {}
coordenador            : 2
vetorDecisao           : {8, 9, 14}
mensagem               : Transferência concluída (2PC: débito e crédito 
                         confirmados).
contaOrigem            : @{id=0; nomeAluno=Ana; saldo=900; reservado=0; 
                         disponivel=900; vetorAtual=System.Object[]; dono=ana}


id         : 0
nomeAluno  : Ana
saldo      : 900
reservado  : 0
disponivel : 900
vetorAtual : {10, 9, 15}
dono       : ana


id         : 1
nomeAluno  : Ana
saldo      : 600
reservado  : 0
disponivel : 600
vetorAtual : {8, 11, 16}
dono       : ana

Status: 422

{
  "txId": "ca344f7d-18e7-4e88-b84f-2f54d91ddab2",
  "resultado": "ABORT",
  "motivos": [
    "Saldo insuficiente."
  ],
  "codigos": [
    "SALDO_INSUFICIENTE"
  ],
  "pendentesDeConfirmacao": [],
  "coordenador": 2,
  "vetorDecisao": [
    12,
    13,
    25
  ],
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
      9,
      15
    ],
    "dono": "ana"
  }
}
Status: 422

{
  "txId": "bca32036-6213-4013-a1ab-2ac5e36aa8e4",
  "resultado": "ABORT",
  "motivos": [
    "Conta de destino 99 n\u00E3o encontrada."
  ],
  "codigos": [
    "CONTA_INEXISTENTE"
  ],
  "pendentesDeConfirmacao": [],
  "coordenador": 2,
  "vetorDecisao": [
    17,
    15,
    36
  ],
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
      9,
      15
    ],
    "dono": "ana"
  }
}

id         : 0
nomeAluno  : Ana
saldo      : 900
reservado  : 0
disponivel : 900
vetorAtual : {10, 9, 15}
dono       : ana
```

## docker compose logs (eventos 2PC da tarefa 7.3)

```
agencia-1-1  | [Vetor [2, 9, 11]] 2PC_VOTO_SIM {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 100.0, 'coordenador': 2}
agencia-1-1  | [Vetor [8, 11, 16]] 2PC_COMMIT_APLICADO {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 100.0, 'coordenador': 2, 'novoSaldo': 600.0, 'reservado': 0.0}
agencia-1-1  | [Vetor [10, 13, 22]] 2PC_VOTO_SIM {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 5000.0, 'coordenador': 2}
agencia-1-1  | [Vetor [12, 15, 27]] 2PC_ABORT_APLICADO {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 5000.0, 'coordenador': 2, 'novoSaldo': 600.0, 'reservado': 0.0}
agencia-0-1  | [Vetor [8, 3, 10]] 2PC_VOTO_SIM {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 100.0, 'coordenador': 2}
agencia-0-1  | [Vetor [10, 9, 15]] 2PC_COMMIT_APLICADO {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 100.0, 'coordenador': 2, 'novoSaldo': 900.0, 'reservado': 0.0}
agencia-0-1  | [Vetor [12, 11, 21]] 2PC_VOTO_NAO {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 5000.0, 'coordenador': 2, 'motivo': 'Saldo insuficiente.', 'codigo': 'SALDO_INSUFICIENTE'}
agencia-0-1  | [Vetor [15, 15, 32]] 2PC_VOTO_SIM {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2}
agencia-0-1  | [Vetor [17, 15, 33]] 2PC_VOTO_NAO {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'tipo': 'CREDITO', 'idConta': 99, 'valor': 30.0, 'coordenador': 2, 'motivo': 'Conta de destino 99 não encontrada.', 'codigo': 'CONTA_INEXISTENTE'}
agencia-0-1  | [Vetor [19, 15, 37]] 2PC_ABORT_APLICADO {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 900.0, 'reservado': 0.0}
agencia-2-1  | [Vetor [2, 3, 9]] 2PC_INICIO {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'idOrigem': 0, 'idDestino': 1, 'valor': 100.0}
agencia-2-1  | [Vetor [2, 3, 10]] 2PC_PREPARAR_ENVIADO {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 100.0}}
agencia-2-1  | [Vetor [2, 3, 11]] 2PC_PREPARAR_ENVIADO {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 100.0}}
agencia-2-1  | [Vetor [8, 9, 14]] 2PC_DECISAO_COMMIT {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'idOrigem': 0, 'idDestino': 1, 'valor': 100.0, 'decisao': 'COMMIT'}
agencia-2-1  | [Vetor [8, 9, 15]] 2PC_DECISAO_ENVIADA {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1  | [Vetor [8, 9, 16]] 2PC_DECISAO_ENVIADA {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1  | [Vetor [10, 11, 19]] 2PC_CONCLUIDA {'txId': 'da64bdbc-9184-4798-94ed-797d96f6535b', 'decisao': 'COMMIT'}
agencia-2-1  | [Vetor [10, 11, 20]] 2PC_INICIO {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000.0}
agencia-2-1  | [Vetor [10, 11, 21]] 2PC_PREPARAR_ENVIADO {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 5000.0}}
agencia-2-1  | [Vetor [10, 11, 22]] 2PC_PREPARAR_ENVIADO {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 5000.0}}
agencia-2-1  | [Vetor [12, 13, 25]] 2PC_DECISAO_ABORT {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'idOrigem': 0, 'idDestino': 1, 'valor': 5000.0, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [12, 13, 26]] 2PC_DECISAO_ENVIADA {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [12, 13, 27]] 2PC_DECISAO_ENVIADA {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [12, 15, 30]] 2PC_CONCLUIDA {'txId': 'ca344f7d-18e7-4e88-b84f-2f54d91ddab2', 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [12, 15, 31]] 2PC_INICIO {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'idOrigem': 0, 'idDestino': 99, 'valor': 30.0}
agencia-2-1  | [Vetor [12, 15, 32]] 2PC_PREPARAR_ENVIADO {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0}}
agencia-2-1  | [Vetor [12, 15, 33]] 2PC_PREPARAR_ENVIADO {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'para': 0, 'operacao': {'tipo': 'CREDITO', 'idConta': 99, 'valor': 30.0}}
agencia-2-1  | [Vetor [17, 15, 36]] 2PC_DECISAO_ABORT {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'idOrigem': 0, 'idDestino': 99, 'valor': 30.0, 'decisao': 'ABORT'}
agencia-2-1  | [Vetor [17, 15, 37]] 2PC_DECISAO_ENVIADA {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [17, 15, 38]] 2PC_DECISAO_ENVIADA {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1  | [Vetor [19, 15, 41]] 2PC_CONCLUIDA {'txId': 'bca32036-6213-4013-a1ab-2ac5e36aa8e4', 'decisao': 'ABORT'}
```
