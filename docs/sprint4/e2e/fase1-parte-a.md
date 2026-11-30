# E2E Sprint 4 - Fase 1 (Parte A): persistência, containers e token interno

Execução real em 30/11/2026 20:53:04 até 20:53:37 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 30/30 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | docker compose up --build sobe as 3 agências (State running) | OK | SERVICE     STATE     STATUS        PORTS / agencia-0   running   Up 1 second   0.0.0.0:4000->4000/tcp, 4001-4002/tcp / agencia-1   running   Up 1 second   4000/tcp, 4002/tcp, 0.0.0.0:4001->4001/tcp / agencia-2   running   Up 1 second   4000-4001/tcp, 0.0.0.0:4002->4002/tcp /  |
| 2 | Bully converge para a agência 2 dentro dos containers (token interno entre elas) | OK | [{'agencia': 0, 'vetor': [4, 3, 8], 'contas': 0}, {'agencia': 1, 'vetor': [2, 5, 8], 'contas': 0}, {'agencia': 2, 'vetor': [2, 3, 8], 'contas': 0}] |
| 3 | conta 0 criada na agência 0 com saldo 1000, reservado 0 e disponivel 1000 | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 1000.0, 'reservado': 0.0, 'disponivel': 1000.0, 'vetorAtual': [5, 3, 8], 'dono': 'ana'} |
| 4 | contas 1 e 2 criadas nas agências 1 e 2 | OK |  |
| 5 | soma inicial dos saldos = 1750 | OK | 1750.0 |
| 6 | o volume /dados guarda estado-agencia-0.json e eventos-agencia-0.jsonl, sem .tmp sobrando | OK |  |
| 7 | um volume nomeado por agência (dados-0, dados-1, dados-2) | OK | 71211da5ad7c460fe6514e4b049025f8694e8fdd9f45feddcaa528fed6fd0199 beacbcf79f92a218cab9de46e80c1073ccbac27f4a77812d98c852b989522ae3 iceibank-puc-minas_dados-0 iceibank-puc-minas_dados-1 iceibank-puc-minas_dados-2  |
| 8 | depois de docker compose restart agencia-0 a conta 0 continua com 1050 | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 1050.0, 'reservado': 0.0, 'disponivel': 1050.0, 'vetorAtual': [6, 3, 8], 'dono': 'ana'} (restart em 2.4s) |
| 9 | reenvio do mesmo depósito (mesma Idempotency-Key) depois do restart não aplica de novo | OK | {"id":0,"nomeAluno":"Ana","saldo":1050.0,"reservado":0.0,"disponivel":1050.0,"vetorAtual":[6,3,8],"dono":"ana"} |
| 10 | relógio vetorial não volta atrás depois do restart (vetor da conta cresce) | OK | antes [6, 3, 8], depois [11, 9, 17] |
| 11 | GET /2pc/transacoes sem token: 401 'Token interno ausente ou inválido.' | OK | {"detail":"Token interno ausente ou inválido."} |
| 12 | com um token errado: 401 | OK | 401 |
| 13 | com o token do .env (e sem JWT): 200 com coordenacoes, participacoes e vetor | OK | {"agencia":0,"coordenacoes":[],"participacoes":[],"vetor":[12,9,17]} |
| 14 | um JWT de usuário não serve na rota interna: 401 | OK | 401 |
| 15 | POST /bully/eleicao sem token: 401 | OK | 401 |
| 16 | POST /bully/coordenador sem token: 401 | OK | 401 |
| 17 | GET /bully/lider continua público (200 sem token) | OK | {"idAgencia":1,"liderAtual":2,"epoca":1,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null,"prazoRenunciaSegundos":15.0} |
| 18 | saque acima do disponível: 422 'Saldo insuficiente.' e o saldo não muda | OK | {"detail":"Saldo insuficiente."} |
| 19 | saque dentro do disponível: 200 | OK | {"id":2,"nomeAluno":"Ana","saldo":200.0,"reservado":0.0,"disponivel":200.0,"vetorAtual":[8,9,18],"dono":"ana"} |
| 20 | um estado-agencia-1.json.tmp pela metade (queda no meio da escrita) não estraga o estado | OK |  |
| 21 | uma linha cortada no fim do log não impede a agência de subir | OK | conta 2 continua com 250 |
| 22 | a linha ignorada fica avisada no log da agência | OK |  |
| 23 | docker compose down + up (sem -v): as contas continuam (soma 1750) | OK | 1750.0 |
| 24 | o log de eventos também sobreviveu (CRIAR_CONTA continua no volume) | OK |  |
| 25 | Bully volta a convergir para a 2 depois do down/up | OK |  |
| 26 | agência com TOKEN_INTERNO diferente: as outras recusam (BULLY_TOKEN_RECUSADO) e ela não vira líder | OK | 8 recusas; visão da 0: {'idAgencia': 0, 'liderAtual': None, 'epoca': 0, 'emEleicao': True, 'recusandoLideranca': False, 'recusaRestanteSegundos': None, 'prazoRenunciaSegundos': 15.0} |
| 27 | com o token certo de volta, as 3 concordam de novo na líder 2 | OK |  |
| 28 | docker compose sem TOKEN_INTERNO recusa com 'defina TOKEN_INTERNO no arquivo .env' | OK | e: defina TOKEN_INTERNO no arquivo .env error while interpolating services.agencia-2.environment.TOKEN_INTERNO: required variable TOKEN_INTERNO is missing a value: defina TOKEN_INTERNO no arquivo .env |
| 29 | a imagem da agência sem TOKEN_INTERNO não sobe (sai com erro e explica) | OK | código 1 |
| 30 | docker compose down -v (apaga os volumes) + up: a conta 0 some (404) — base da Pergunta A2 | OK | {"detail":"Conta não encontrada nesta agência."} |

## Observações e medições

- imagem testada sem TOKEN_INTERNO: iceibank-puc-minas-agencia-0; saída: ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
RuntimeError: Defina TOKEN_INTERNO (segredo compartilhado entre as agências), por exemplo no arquivo .env da raiz do repositório.

## docker compose ps (3 agências no ar)

```
SERVICE     STATE     STATUS        PORTS
agencia-0   running   Up 1 second   0.0.0.0:4000->4000/tcp, 4001-4002/tcp
agencia-1   running   Up 1 second   4000/tcp, 4002/tcp, 0.0.0.0:4001->4001/tcp
agencia-2   running   Up 1 second   4000-4001/tcp, 0.0.0.0:4002->4002/tcp
```

## Tarefa 5.9 passo 3 no PowerShell (adaptado: JWT e corpo deste projeto)

```

segunda-feira, 30 de novembro de 2026 20:53:08


id         : 0
nomeAluno  : Ana
saldo      : 1000
reservado  : 0
disponivel : 1000
vetorAtual : {5, 3, 8}
dono       : ana


id         : 1
nomeAluno  : Ana
saldo      : 500
reservado  : 0
disponivel : 500
vetorAtual : {2, 6, 8}
dono       : ana


id         : 2
nomeAluno  : Ana
saldo      : 250
reservado  : 0
disponivel : 250
vetorAtual : {2, 3, 9}
dono       : ana


id         : 0
nomeAluno  : Ana
saldo      : 1000
reservado  : 0
disponivel : 1000
vetorAtual : {5, 3, 8}
dono       : ana
```

## ls -la /dados na agência 0 (volume dados-0)

```
total 16
drwxr-xr-x 2 root root 4096 Nov 30 20:53 .
drwxr-xr-x 1 root root 4096 Nov 30 20:53 ..
-rw-r--r-- 1 root root  209 Nov 30 20:53 estado-agencia-0.json
-rw-r--r-- 1 root root  935 Nov 30 20:53 eventos-agencia-0.jsonl
```

## Tarefa 5.9 passo 4: docker compose restart agencia-0 e a conta continua lá

```

segunda-feira, 30 de novembro de 2026 20:53:09


id         : 0
nomeAluno  : Ana
saldo      : 1050
reservado  : 0
disponivel : 1050
vetorAtual : {6, 3, 8}
dono       : ana

 Container iceibank-puc-minas-agencia-0-1 Restarting 
 Container iceibank-puc-minas-agencia-0-1 Started
```

## Tarefa 5.9 passo 5: /2pc/transacoes sem e com x-token-interno

```

segunda-feira, 30 de novembro de 2026 20:53:12
Status: 401

{
  "detail": "Token interno ausente ou inv\u00E1lido."
}
{"agencia":0,"coordenacoes":[],"participacoes":[],"vetor":[12,9,17]}
```
