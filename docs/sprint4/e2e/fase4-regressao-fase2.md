# E2E Sprint 4 - Fase 2 (Parte B): participante do 2PC

Execução real em 30/11/2026 22:34:03 até 22:34:41 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 27/27 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências no ar e Bully na líder 2 | OK |  |
| 2 | 6.5: COMMIT do teste-1 aplicado uma vez (2 envios), ABORT do teste-2 liberou a reserva: saldo 900, reservado 0 | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 900.0, 'reservado': 0.0, 'disponivel': 900.0, 'vetorAtual': [8, 3, 8], 'dono': 'ana'} |
| 3 | 6.5: a tela mostra reservado 100 e disponivel 900 logo depois do preparar | OK | ver anexo |
| 4 | log da agência 0: 2 votos SIM, 1 COMMIT aplicado e 1 ABORT aplicado (o 2º COMMIT não aplicou de novo) | OK | 2/1/1 |
| 5 | preparar repetido (mesma txId) vota SIM de novo sem reservar duas vezes | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 900.0, 'reservado': 100.0, 'disponivel': 800.0, 'vetorAtual': [8, 3, 8], 'dono': 'ana'} |
| 6 | voto NAO por saldo insuficiente (SALDO_INSUFICIENTE), sem reservar | OK | {"voto": "NAO", "motivo": "Saldo insuficiente.", "codigo": "SALDO_INSUFICIENTE", "vetorEnvio": [18, 11, 11]} |
| 7 | voto NAO por conta inexistente (CONTA_INEXISTENTE), sem reservar | OK | {"voto": "NAO", "motivo": "Conta de origem 6 não encontrada.", "codigo": "CONTA_INEXISTENTE", "vetorEnvio": [19, 11, 11]} |
| 8 | voto NAO por conta de outra agência (CONTA_DE_OUTRA_AGENCIA), sem reservar | OK | {"voto": "NAO", "motivo": "Conta não pertence a esta agência.", "codigo": "CONTA_DE_OUTRA_AGENCIA", "vetorEnvio": [20, 11, 11]} |
| 9 | o voto NAO fica gravado como ABORTADO no estado da agência | OK |  |
| 10 | transação com débito e crédito na mesma agência (chave txId:tipo): os dois votos SIM e o COMMIT move 40 | OK | ('SIM', 'SIM', 860.0, 40.0) |
| 11 | ABORT antes do preparar grava lápide: o preparar atrasado vota NAO (JA_ABORTADA) | OK | {"voto": "NAO", "motivo": "Esta transa\u00e7\u00e3o j\u00e1 foi abortada neste participante.", "codigo": "JA_ABORTADA", "vetorEnvio": [26, 11, 11]} |
| 12 | transação ligada à coordenadora 2: preparar da 1 recebe NAO e a decisão da 1 é ignorada (409) | OK | VINCULADA_A_OUTRO_COORDENADOR / 409 |
| 13 | COMMIT de transação desconhecida: 409 | OK | {"erro":"Transação desconhecida por este participante.","codigo":"TRANSACAO_DESCONHECIDA"} |
| 14 | /2pc/preparar e /2pc/decidir sem token: 401 | OK |  |
| 15 | seção 6.4: a agência 2 recusa um COORDENADOR de ID menor (0) e volta a liderar | OK | {"aceito":false,"idAgencia":2,"liderAtual":2,"epoca":3,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null,"prazoRenunciaSegundos":15.0} |
| 16 | soma dos saldos (contas 0, 3 e 1) = 1500 - 100 do teste-1 da tarefa 6.5 (COMMIT de um débito chamado à mão, sem crédito) = 1400; a transação 'mesma' só moveu dinheiro entre 0 e 3; nenhuma reserva presa | OK | 1400.0 |
| 17 | participante-apos-votar: o coordenador (aqui, o teste) não recebe o voto | OK | sem resposta (RemoteProtocolError) |
| 18 | restart: on-failure reiniciou o container sozinho (RestartCount subiu) | OK | 0 -> 1 |
| 19 | a promessa estava em disco: depois do reinício a conta 0 tem 70 reservados | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 860.0, 'reservado': 70.0, 'disponivel': 790.0, 'vetorAtual': [23, 11, 11], 'dono': 'ana'} |
| 20 | em dúvida, ele pergunta à coordenadora 2; com a Parte C no ar ela não conhece a transação e responde ABORT (aborto presumido): 2PC_RESOLVIDA_POR_CONSULTA e os 70 liberados | OK | ['2PC_ABORT_APLICADO', '2PC_VOTO_SIM', '2PC_ABORT_APLICADO', '2PC_RESOLVIDA_POR_CONSULTA'] |
| 21 | marcador falha-2pc-agencia-0-participante-apos-votar.consumida no volume (não cai de novo) | OK | estado-agencia-0.json eventos-agencia-0.jsonl falha-2pc-agencia-0-participante-apos-votar.consumida  |
| 22 | com o marcador, um novo preparar responde normalmente | OK |  |
| 23 | a decisão ABORT libera os 70 reservados | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 860.0, 'reservado': 0.0, 'disponivel': 860.0, 'vetorAtual': [23, 11, 11], 'dono': 'ana'} |
| 24 | participante-antes-de-aplicar: caiu com a decisão em mãos, reiniciou, e nada foi aplicado (saldo 860, reservado 30) | OK | sem resposta (RemoteProtocolError); {'id': 0, 'nomeAluno': 'Ana', 'saldo': 860.0, 'reservado': 30.0, 'disponivel': 830.0, 'vetorAtual': [23, 11, 11], 'dono': 'ana'} |
| 25 | a decisão reenviada é aplicada uma vez: saldo 830, reservado 0 | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 830.0, 'reservado': 0.0, 'disponivel': 830.0, 'vetorAtual': [66, 21, 31], 'dono': 'ana'} |
| 26 | soma final: 1400 - 30 (o COMMIT de 'queda-aplicar', outro débito chamado à mão) = 1370 | OK | 1370.0 |
| 27 | /2pc/transacoes lista as participações com os estados PREPARADO/COMMITADO/ABORTADO/LAPIDE | OK | ['ABORTADO', 'COMMITADO', 'LAPIDE'] |

## Tarefa 6.5 no PowerShell (agência 2 parada)

```

segunda-feira, 30 de novembro de 2026 22:34:08


voto       : SIM
vetorEnvio : {7, 3, 8}


id         : 0
nomeAluno  : Ana
saldo      : 1000
reservado  : 100
disponivel : 900
vetorAtual : {5, 3, 8}
dono       : ana


ok         : True
aplicadas  : 1
vetorEnvio : {8, 3, 8}


ok         : True
aplicadas  : 0
vetorEnvio : {8, 3, 8}


id         : 0
nomeAluno  : Ana
saldo      : 900
reservado  : 0
disponivel : 900
vetorAtual : {8, 3, 8}
dono       : ana


voto       : SIM
vetorEnvio : {9, 3, 8}


id         : 0
nomeAluno  : Ana
saldo      : 900
reservado  : 100
disponivel : 800
vetorAtual : {8, 3, 8}
dono       : ana


ok         : True
aplicadas  : 1
vetorEnvio : {10, 3, 8}


id         : 0
nomeAluno  : Ana
saldo      : 900
reservado  : 0
disponivel : 900
vetorAtual : {8, 3, 8}
dono       : ana
```

## docker compose logs agencia-0 (queda injetada e reinício)

```
agencia-0-1  | [Agência 0] pronta
agencia-0-1  | INFO:     Uvicorn running on http://0.0.0.0:4000 (Press CTRL+C to quit)
agencia-0-1  | [Vetor [52, 11, 15]] 2PC_VOTO_SIM {'txId': 'queda-voto', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
agencia-0-1  | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
agencia-0-1  | [Agência 0] pronta
agencia-0-1  | INFO:     Uvicorn running on http://0.0.0.0:4000 (Press CTRL+C to quit)
```
