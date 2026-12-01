# E2E Sprint 4 - Fase 4 (Partes D e E): cenários de falha do 2PC e transacoes.py

Execução real em 30/11/2026 22:06:54 até 22:09:25 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 43/43 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências no ar e Bully na líder 2 | OK |  |
| 2 | 9.2-1: transacoes.py mostra a coordenação na líder 2 (CONCLUIDA/COMMIT) e as participações COMMITADO nas agências 0 (DEBITO) e 1 (CREDITO) | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] 9095af8b  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 1 (http://127.0.0.1:4001) === /   [participante] 9095af8b  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 2 (http://127.0.0.1:4002) === /   [coordenador]  9095af8b  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  |
| 3 | cenário 1 (1/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '6d3ecd6c-e781-4f1a-9f76-d8fcebd69a3d', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 4 | cenário 1 (1/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0 |
| 5 | cenário 1 (2/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '6fb70b30-7220-4616-8826-a959cd95f217', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 6 | cenário 1 (2/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0 |
| 7 | cenário 1 (3/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '39ee81aa-56f7-4539-bd4d-4997c6e3eb59', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 8 | cenário 1 (3/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0 |
| 9 | cenário 2 (1/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': 'd7271e2b-29d4-4bd4-800a-5a47c801f072', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 10 | cenário 2 (1/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 11 | cenário 2 (1/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0 |
| 12 | cenário 2 (2/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '835055b2-d58d-43aa-9641-6e9de2467473', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 13 | cenário 2 (2/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 14 | cenário 2 (2/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0 |
| 15 | cenário 2 (3/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': 'b388bc71-957e-4f3f-9f22-007d586dd3b9', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 16 | cenário 2 (3/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 17 | cenário 2 (3/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0 |
| 18 | cenário 3 (1/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '945ce401-d513-47da-959a-fbb74bf58fd8', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0 |
| 19 | cenário 3 (1/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0 |
| 20 | cenário 3 (2/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '24b72778-f30e-442c-893f-dc750754a1e4', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0 |
| 21 | cenário 3 (2/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0 |
| 22 | cenário 3 (3/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '42dc40aa-ea16-44dc-a262-f2fc3f9032e1', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0 |
| 23 | cenário 3 (3/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0 |
| 24 | cenário 4 (1/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, a reentrega aplicou o COMMIT; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '05d937f8-6d7d-53ad-8a3f-d6b2ef4fc41f', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1010.0 -> 1040.0 |
| 25 | cenário 4 (1/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 960.0/1040.0 |
| 26 | cenário 4 (2/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, a reentrega aplicou o COMMIT; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '0df9dcc0-db16-5918-bdb8-9d14cb28f231', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1040.0 -> 1070.0 |
| 27 | cenário 4 (2/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 930.0/1070.0 |
| 28 | cenário 4 (3/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, a reentrega aplicou o COMMIT; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '03343abe-2ad9-5639-a45c-83679f82eb9a', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1070.0 -> 1100.0 |
| 29 | cenário 4 (3/3): invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 900.0/1100.0 |
| 30 | cenário 4b: a líder caiu depois de gravar o COMMIT e ficou fora; o cliente recebeu 503 RESULTADO_INCERTO (o erro do roteiro 8.4) | OK | 503 {'detail': 'A coordenadora não respondeu a tempo e a transferência pode ter sido concluída. Tente a mesma transferência de novo para saber o resultado: o reenvio não transfere duas vezes.', 'codigo':  |
| 31 | cenário 4b: repetir com a mesma chave enquanto a 2 está fora (a 1 virou líder) NÃO cria outra transferência: a resposta não é 200 e os saldos não mudam | OK | 409 {'detail': 'Esta transferência está sendo coordenada por outra agência.', 'codigo': 'EM_ANDAMENTO', 'txId': '7f7bbaad-3729-5da9-a29e-600ddb84bf91', 'coordenadorDaTransacao': 2}; conta 1 = 1100.0 |
| 32 | cenário 4b: enquanto a 2 está fora, o crédito não foi aplicado e o débito está reservado (a decisão COMMIT só existe no disco da 2) | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 900.0, 'reservado': 15.0, 'disponivel': 885.0, 'vetorAtual': [116, 157, 276], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1100.0, 'reservado': 0.0, 'disponivel': 1100.0, 'vetorAtual': [115, 163, 285], 'dono': 'ana'} |
| 33 | cenário 4b: com a 2 de volta, ela entrega o COMMIT gravado (a transferência se completa) e o cliente, repetindo a chave, descobre o resultado real: 200 COMMIT, uma única vez | OK | 200 {'txId': '7f7bbaad-3729-5da9-a29e-600ddb84bf91', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfirmacao': [], 'coordenador': 2, 'mensagem'; conta 1 1100.0 -> 1115.0 |
| 34 | cenário 4b: invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 885.0/1115.0 |
| 35 | participante-antes-de-aplicar: a 1 caiu com o COMMIT em mãos, sem aplicar; reiniciou e a reentrega aplicou o crédito uma vez | OK | 200 pendentes=[1]; conta 1 1115.0 -> 1135.0 |
| 36 | participante-antes-de-aplicar: invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0 |
| 37 | cenário 5: a líder 2 caiu antes de decidir e NÃO voltou (restart desligado para o cenário) | OK | 503 |
| 38 | cenário 5: a agência 0 registra 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR; a conta 0 tem reservado > 0 e disponivel < saldo | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 60.0, 'disponivel': 805.0, 'vetorAtual': [134, 193, 323], 'dono': 'ana'} |
| 39 | cenário 5: um saque que precisaria do dinheiro reservado é recusado (422), com a mensagem dizendo que há valor reservado | OK | {"detail":"Saldo insuficiente: R$ 60.00 estão reservados por uma transferência em andamento."} |
| 40 | 9.2-2: durante o bloqueio, transacoes.py mostra a agência 2 fora do ar e as participações PREPARADO nas agências 0 e 1 | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] 9095af8b  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /   [participante] 6d3ecd6c  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [participante] 6fb70b30  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [partici |
| 41 | cenário 5: depois de alguns segundos, continua preso (os participantes não decidem sozinhos) | OK |  |
| 42 | cenário 5: com a 2 de volta (aborto presumido), o bloqueio termina e a reserva é liberada | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [134, 193, 323], 'dono': 'ana'} |
| 43 | cenário 5: invariante (soma = 2000.0, nenhuma reserva presa até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0 |

## Observações e medições

- soma final 2000.0 (inicial 2000.0); contas {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [134, 193, 323], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1135.0, 'reservado': 0.0, 'disponivel': 1135.0, 'vetorAtual': [134, 198, 331], 'dono': 'ana'}

## transacoes.py depois de uma transferência bem-sucedida (9.2-1)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 9095af8b  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [participante] 9095af8b  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  9095af8b  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  ag0:D=SIM ag1:C=SIM
```

## transacoes.py durante o bloqueio (9.2-2)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 9095af8b  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 6d3ecd6c  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 6fb70b30  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 39ee81aa  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] d7271e2b  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 835055b2  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] b388bc71  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 945ce401  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 24b72778  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 42dc40aa  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 05d937f8  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 0df9dcc0  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 03343abe  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7f7bbaad  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 72577393  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] f3753249  DEBITO conta 0 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [coordenador]  7f7bbaad  0 -> 1 valor 15.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=NAO ag1:C=NAO  coordenada por 2
  [participante] 9095af8b  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 6d3ecd6c  (lápide: ABORT chegou antes do voto)
  [participante] 6fb70b30  (lápide: ABORT chegou antes do voto)
  [participante] 39ee81aa  (lápide: ABORT chegou antes do voto)
  [participante] d7271e2b  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 835055b2  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] b388bc71  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 945ce401  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 24b72778  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 42dc40aa  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 05d937f8  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 0df9dcc0  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 03343abe  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7f7bbaad  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 72577393  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] f3753249  CREDITO conta 1 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  fora do ar
```

## transacoes.py no fim

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 9095af8b  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 6d3ecd6c  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 6fb70b30  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 39ee81aa  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] d7271e2b  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 835055b2  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] b388bc71  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 945ce401  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 24b72778  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 42dc40aa  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 05d937f8  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 0df9dcc0  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 03343abe  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7f7bbaad  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 72577393  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] f3753249  DEBITO conta 0 valor 60.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 1 (http://127.0.0.1:4001) ===
  [coordenador]  7f7bbaad  0 -> 1 valor 15.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=NAO ag1:C=NAO  coordenada por 2
  [participante] 9095af8b  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 6d3ecd6c  (lápide: ABORT chegou antes do voto)
  [participante] 6fb70b30  (lápide: ABORT chegou antes do voto)
  [participante] 39ee81aa  (lápide: ABORT chegou antes do voto)
  [participante] d7271e2b  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 835055b2  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] b388bc71  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 945ce401  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 24b72778  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 42dc40aa  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 05d937f8  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 0df9dcc0  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 03343abe  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7f7bbaad  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 72577393  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] f3753249  CREDITO conta 1 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  9095af8b  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  ag0:D=SIM ag1:C=SIM
  [coordenador]  6d3ecd6c  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=SIM ag1:C=NAO
  [coordenador]  6fb70b30  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=SIM ag1:C=NAO
  [coordenador]  39ee81aa  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=SIM ag1:C=NAO
  [coordenador]  d7271e2b  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=NAO ag1:C=SIM
  [coordenador]  835055b2  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=NAO ag1:C=SIM
  [coordenador]  b388bc71  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=NAO ag1:C=SIM
  [coordenador]  945ce401  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=- ag1:C=-
  [coordenador]  24b72778  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=- ag1:C=-
  [coordenador]  42dc40aa  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  ag0:D=- ag1:C=-
  [coordenador]  05d937f8  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  ag0:D=SIM ag1:C=SIM
  [coordenador]  0df9dcc0  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  ag0:D=SIM ag1:C=SIM
  [coordenador]  03343abe  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  ag0:D=SIM ag1:C=SIM
  [coordenador]  7f7bbaad  0 -> 1 valor 15.00  estado=CONCLUIDA  decisao=COMMIT  ag0:D=SIM ag1:C=SIM
  [coordenador]  72577393  0 -> 1 valor 20.00  estado=CONCLUIDA  decisao=COMMIT  ag0:D=SIM ag1:C=SIM
  [coordenador]  f3753249  0 -> 1 valor 60.00  estado=DECIDIDA  decisao=ABORT  ag0:D=-(nao confirmou) ag1:C=-(nao confirmou)
```
