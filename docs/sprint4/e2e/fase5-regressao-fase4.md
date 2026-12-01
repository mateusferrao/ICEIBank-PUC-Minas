# E2E Sprint 4 - Fase 4 (Partes D e E): cenários de falha do 2PC e transacoes.py

Execução real em 01/12/2026 00:40:12 até 00:43:05 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 43/43 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências no ar e Bully na líder 2 | OK |  |
| 2 | 9.2-1: transacoes.py mostra a coordenação na líder 2 (CONCLUIDA/COMMIT) e as participações COMMITADO nas agências 0 (DEBITO) e 1 (CREDITO) | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] b38a0b3d  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 1 (http://127.0.0.1:4001) === /   [participante] b38a0b3d  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 2 (http://127.0.0.1:4002) === /   [coordenador]  b38a0b3d  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  |
| 3 | cenário 1 (1/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 4 | cenário 1 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 5 | cenário 1 (2/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '4564d686-7a3a-4e34-99d9-c55672abcb04', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 6 | cenário 1 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 7 | cenário 1 (3/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': 'f600572f-828d-4ddb-a524-1744c2167639', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 8 | cenário 1 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 9 | cenário 2 (1/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 10 | cenário 2 (1/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 11 | cenário 2 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 12 | cenário 2 (2/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '8c7e6849-bcea-451c-b836-807117cfe657', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 13 | cenário 2 (2/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 14 | cenário 2 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 15 | cenário 2 (3/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '941c34f0-2f76-476f-b608-d5651597eeb8', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 16 | cenário 2 (3/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 17 | cenário 2 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 18 | cenário 3 (1/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 19 | cenário 3 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 20 | cenário 3 (2/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '1740a03f-d6e8-464a-86d2-89b70f14beed', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 21 | cenário 3 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 22 | cenário 3 (3/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': 'fa421da5-10d2-404f-ac5d-e731664c7408', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 23 | cenário 3 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 24 | cenário 4 (1/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1010.0 -> 1040.0 |
| 25 | cenário 4 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 960.0/1040.0, pendentes [] |
| 26 | cenário 4 (2/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '1e85e30a-7395-5148-a125-aae72dd3e5ce', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1040.0 -> 1070.0 |
| 27 | cenário 4 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 930.0/1070.0, pendentes [] |
| 28 | cenário 4 (3/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '9180997f-1d79-5340-9807-7f921dbaa267', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1070.0 -> 1100.0 |
| 29 | cenário 4 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 900.0/1100.0, pendentes [] |
| 30 | cenário 4b: a líder caiu depois de gravar o COMMIT e ficou fora; o cliente recebeu 503 RESULTADO_INCERTO (o erro do roteiro 8.4) | OK | 503 {'detail': 'A coordenadora (agência 2) não respondeu a tempo e a transferência pode ter sido concluída. Repita a transferência com a mesma Idempotency-Key para saber o resultado: o reenvio com a mesma |
| 31 | cenário 4b: com a 2 fora, a 1 virou líder; repetir com a mesma chave NÃO cria outra transferência: 409 EM_ANDAMENTO apontando a coordenadora 2, e nenhum saldo ou reserva muda | OK | líder 1: True; 409 {'detail': 'Esta transferência é coordenada pela agência 2, que a iniciou; só ela sabe o resultado. Ele fica disponível quando ela responder: tente de novo mais tarde com a mesma Idempotency-Key (não será transferido duas vezes).', 'codigo': 'EM_ANDAMENTO', 't; conta 1 = 1100.0 |
| 32 | cenário 4b: enquanto a 2 está fora, o crédito não foi aplicado e o débito está reservado (a decisão COMMIT só existe no disco da 2) | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 900.0, 'reservado': 15.0, 'disponivel': 885.0, 'vetorAtual': [125, 159, 268], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1100.0, 'reservado': 0.0, 'disponivel': 1100.0, 'vetorAtual': [123, 162, 273], 'dono': 'ana'} |
| 33 | cenário 4b: com a 2 de volta, ela entrega o COMMIT gravado (a transferência se completa) e o cliente, repetindo a chave, descobre o resultado real: 200 COMMIT, uma única vez | OK | 200 {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfirmacao': [0, 1], 'coordenador': 2, 'vetor; conta 1 1100.0 -> 1115.0 |
| 34 | cenário 4b: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 885.0/1115.0, pendentes [] |
| 35 | participante-antes-de-aplicar: a 1 caiu com o COMMIT em mãos, sem aplicar; reiniciou e o crédito foi aplicado uma vez | OK | 200 pendentes=[1]; conta 1 1115.0 -> 1135.0 |
| 36 | participante-antes-de-aplicar: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0, pendentes [] |
| 37 | cenário 5: a líder 2 caiu antes de decidir e NÃO voltou (restart desligado para o cenário) | OK | 503 |
| 38 | cenário 5: as agências participantes (0 e 1) registram 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR; a conta 0 tem reservado > 0 e disponivel < saldo | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 60.0, 'disponivel': 805.0, 'vetorAtual': [156, 203, 311], 'dono': 'ana'} |
| 39 | cenário 5: um saque que precisaria do dinheiro reservado é recusado (422), com a mensagem dizendo que há valor reservado | OK | {"detail":"Saldo disponível insuficiente: R$ 805,00 disponíveis; R$ 60,00 reservados por uma transferência em andamento."} |
| 40 | 9.2-2: durante o bloqueio, transacoes.py mostra a agência 2 fora do ar e as participações PREPARADO nas agências 0 e 1 | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] b38a0b3d  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /   [participante] 98c6d165  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [participante] 4564d686  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [partici |
| 41 | cenário 5: depois de alguns segundos, continua preso (os participantes não decidem sozinhos) | OK |  |
| 42 | cenário 5: com a 2 de volta (aborto presumido), o bloqueio termina e a reserva é liberada | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [156, 203, 311], 'dono': 'ana'} |
| 43 | cenário 5: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0, pendentes [] |

## Observações e medições

- soma final 2000.0 (inicial 2000.0); contas {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [156, 203, 311], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1135.0, 'reservado': 0.0, 'disponivel': 1135.0, 'vetorAtual': [156, 208, 319], 'dono': 'ana'}

## transacoes.py depois de uma transferência bem-sucedida (9.2-1)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] b38a0b3d  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [participante] b38a0b3d  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  b38a0b3d  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
```

## Log do cenário 1 (repetição 1)

```
agencia-2-1 | [Vetor [6, 6, 15]] 2PC_INICIO {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'idOrigem': 0, 'idDestino': 1, 'valor': 50.0}
agencia-2-1 | [Vetor [6, 6, 16]] 2PC_PREPARAR_ENVIADO {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0}}
agencia-2-1 | [Vetor [6, 6, 17]] 2PC_PREPARAR_ENVIADO {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 50.0}}
agencia-2-1 | [Vetor [6, 6, 18]] 2PC_VOTO_TIMEOUT {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'agencia': 1}
agencia-0-1 | [Vetor [8, 6, 16]] 2PC_VOTO_SIM {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0, 'coordenador': 2}
agencia-2-1 | [Vetor [8, 6, 20]] 2PC_DECISAO_ABORT {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'idOrigem': 0, 'idDestino': 1, 'valor': 50.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [8, 6, 21]] 2PC_DECISAO_ENVIADA {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [8, 6, 22]] 2PC_DECISAO_ENVIADA {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-0-1 | [Vetor [10, 6, 21]] 2PC_ABORT_APLICADO {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-1-1 | INFO:     Application startup complete.
agencia-1-1 | [Vetor [10, 11, 28]] 2PC_LAPIDE_ABORT {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'coordenador': 2}
agencia-2-1 | [Vetor [10, 11, 30]] 2PC_CONCLUIDA {'txId': '98c6d165-7a59-4378-8515-7ef621591009', 'decisao': 'ABORT'}
```

## Log do cenário 2 (repetição 1)

```
agencia-0-1 | INFO:     Application startup complete.
agencia-2-1 | [Vetor [23, 24, 73]] 2PC_INICIO {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0}
agencia-2-1 | [Vetor [23, 24, 74]] 2PC_PREPARAR_ENVIADO {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0}}
agencia-2-1 | [Vetor [23, 24, 75]] 2PC_PREPARAR_ENVIADO {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0}}
agencia-1-1 | [Vetor [23, 28, 75]] 2PC_VOTO_SIM {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [Vetor [27, 24, 74]] 2PC_VOTO_SIM {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
agencia-2-1 | [Vetor [23, 28, 77]] 2PC_VOTO_TIMEOUT {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'agencia': 0}
agencia-2-1 | [Vetor [23, 28, 78]] 2PC_DECISAO_ABORT {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [23, 28, 79]] 2PC_DECISAO_ENVIADA {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [23, 28, 80]] 2PC_DECISAO_ENVIADA {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [23, 30, 80]] 2PC_ABORT_APLICADO {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 1010.0, 'reservado': 0.0}
agencia-0-1 | INFO:     Application startup complete.
agencia-0-1 | [Vetor [33, 33, 90]] 2PC_ABORT_APLICADO {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [33, 33, 92]] 2PC_CONCLUIDA {'txId': '7c670104-7ea8-412a-bf2b-c1ac58092e6d', 'decisao': 'ABORT'}
```

## Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [63, 71, 168]] 2PC_INICIO {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [63, 71, 169]] 2PC_PREPARAR_ENVIADO {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [63, 71, 170]] 2PC_PREPARAR_ENVIADO {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-1-1 | [Vetor [63, 76, 170]] 2PC_VOTO_SIM {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-0-1 | [Vetor [68, 71, 169]] 2PC_VOTO_SIM {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [63, 71, 171]] 2PC_ABORTO_PRESUMIDO {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.3:38308 - "GET /2pc/status/ed20d503-e53b-454a-bbde-5d7b9c63d7ae HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [70, 71, 171]] 2PC_ABORT_APLICADO {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [63, 71, 175]] 2PC_DECISAO_ENVIADA {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [63, 71, 176]] 2PC_DECISAO_ENVIADA {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [63, 79, 176]] 2PC_ABORT_APLICADO {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1010.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [70, 79, 179]] 2PC_CONCLUIDA {'txId': 'ed20d503-e53b-454a-bbde-5d7b9c63d7ae', 'decisao': 'ABORT'}
```

## Log do cenário 4 (repetição 1)

```
agencia-2-1 | [Vetor [89, 108, 222]] 2PC_INICIO {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'idOrigem': 0, 'idDestino': 1, 'valor': 30.0}
agencia-2-1 | [Vetor [89, 108, 223]] 2PC_PREPARAR_ENVIADO {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0}}
agencia-2-1 | [Vetor [89, 108, 224]] 2PC_PREPARAR_ENVIADO {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0}}
agencia-1-1 | [Vetor [89, 122, 224]] 2PC_VOTO_SIM {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0, 'coordenador': 2}
agencia-0-1 | [Vetor [97, 119, 223]] 2PC_VOTO_SIM {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2}
agencia-2-1 | [Vetor [97, 122, 227]] 2PC_DECISAO_COMMIT {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'idOrigem': 0, 'idDestino': 1, 'valor': 30.0, 'decisao': 'COMMIT'}
agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.3:43436 - "GET /2pc/status/9ce12861-5c02-5d99-bc72-e3b3793c364c HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [99, 122, 227]] 2PC_COMMIT_APLICADO {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 960.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [97, 122, 231]] 2PC_DECISAO_ENVIADA {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [97, 122, 232]] 2PC_DECISAO_ENVIADA {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-1-1 | [Vetor [97, 125, 232]] 2PC_COMMIT_APLICADO {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 1040.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [99, 125, 235]] 2PC_CONCLUIDA {'txId': '9ce12861-5c02-5d99-bc72-e3b3793c364c', 'decisao': 'COMMIT'}
```

## Log do cenário 4b

```
agencia-2-1 | [Vetor [130, 170, 284]] 2PC_INICIO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0}
agencia-2-1 | [Vetor [130, 170, 285]] 2PC_PREPARAR_ENVIADO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0}}
agencia-2-1 | [Vetor [130, 170, 286]] 2PC_PREPARAR_ENVIADO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0}}
agencia-1-1 | [Vetor [130, 174, 286]] 2PC_VOTO_SIM {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 2}
agencia-0-1 | [Vetor [135, 170, 285]] 2PC_VOTO_SIM {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 2}
agencia-2-1 | [Vetor [135, 174, 289]] 2PC_DECISAO_COMMIT {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0, 'decisao': 'COMMIT'}
agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-1-1 | [Vetor [138, 180, 286]] 2PC_INICIO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0}
agencia-1-1 | [Vetor [138, 181, 286]] 2PC_PREPARAR_ENVIADO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0}}
agencia-1-1 | [Vetor [138, 182, 286]] 2PC_PREPARAR_ENVIADO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0}}
agencia-1-1 | [Vetor [138, 184, 286]] 2PC_VOTO_NAO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 1, 'motivo': 'Transação ligada à coordenadora 2; recusada para a 1.', 'codigo': 'VINCULADA_A_OUTRO_COORDENADOR', 'semGravar': True}
agencia-0-1 | [Vetor [141, 181, 286]] 2PC_VOTO_NAO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 1, 'motivo': 'Transação ligada à coordenadora 2; recusada para a 1.', 'codigo': 'VINCULADA_A_OUTRO_COORDENADOR', 'semGravar': True}
agencia-1-1 | [Vetor [141, 187, 286]] 2PC_DELEGADA_A_OUTRA_COORDENADORA {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'coordenadora': 2}
agencia-1-1 | [Vetor [141, 188, 286]] 2PC_CONCLUIDA {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.4:39592 - "GET /2pc/status/7a1a0d65-838c-560f-a29c-c6b644fcd37d HTTP/1.1" 200 OK
agencia-1-1 | [Vetor [141, 191, 292]] 2PC_COMMIT_APLICADO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 2, 'novoSaldo': 1115.0, 'reservado': 0.0}
agencia-1-1 | [Vetor [141, 192, 292]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'decisao': 'COMMIT', 'coordenador': 2}
agencia-2-1 | INFO:     172.18.0.3:36912 - "GET /2pc/status/7a1a0d65-838c-560f-a29c-c6b644fcd37d HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [144, 181, 292]] 2PC_COMMIT_APLICADO {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 2, 'novoSaldo': 885.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [145, 181, 292]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'decisao': 'COMMIT', 'coordenador': 2}
agencia-2-1 | [Vetor [135, 174, 293]] 2PC_DECISAO_ENVIADA {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [135, 174, 294]] 2PC_DECISAO_ENVIADA {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [144, 191, 297]] 2PC_CONCLUIDA {'txId': '7a1a0d65-838c-560f-a29c-c6b644fcd37d', 'decisao': 'COMMIT'}
```

## Log do ponto participante-antes-de-aplicar

```
agencia-2-1 | [Vetor [149, 200, 305]] 2PC_INICIO {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0}
agencia-2-1 | [Vetor [149, 200, 306]] 2PC_PREPARAR_ENVIADO {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0}}
agencia-2-1 | [Vetor [149, 200, 307]] 2PC_PREPARAR_ENVIADO {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0}}
agencia-0-1 | [Vetor [154, 200, 306]] 2PC_VOTO_SIM {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0, 'coordenador': 2}
agencia-1-1 | [Vetor [149, 203, 307]] 2PC_VOTO_SIM {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0, 'coordenador': 2}
agencia-2-1 | [Vetor [154, 203, 310]] 2PC_DECISAO_COMMIT {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0, 'decisao': 'COMMIT'}
agencia-2-1 | [Vetor [154, 203, 311]] 2PC_DECISAO_ENVIADA {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [154, 203, 312]] 2PC_DECISAO_ENVIADA {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-0-1 | [Vetor [156, 203, 311]] 2PC_COMMIT_APLICADO {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0, 'coordenador': 2, 'novoSaldo': 865.0, 'reservado': 0.0}
agencia-1-1 | [FALHA INJETADA] participante-antes-de-aplicar: derrubando a agência 1 agora
agencia-1-1 | INFO:     Application startup complete.
agencia-1-1 | [Vetor [156, 208, 319]] 2PC_COMMIT_APLICADO {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0, 'coordenador': 2, 'novoSaldo': 1135.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [156, 208, 321]] 2PC_CONCLUIDA {'txId': '9aefd2a6-d8de-4527-8cfc-77035a98c973', 'decisao': 'COMMIT'}
```

## transacoes.py durante o bloqueio (9.2-2)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] b38a0b3d  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 98c6d165  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 4564d686  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] f600572f  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 7c670104  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8c7e6849  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 941c34f0  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] ed20d503  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 1740a03f  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] fa421da5  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 9ce12861  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 1e85e30a  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 9180997f  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7a1a0d65  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 9aefd2a6  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 537981cc  DEBITO conta 0 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [repassada]    7a1a0d65  0 -> 1 valor 15.00  coordenada pela agência 2 (só ela decide o resultado)
  [participante] b38a0b3d  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 98c6d165  (lápide: ABORT recebido sem ter votado)
  [participante] 4564d686  (lápide: ABORT recebido sem ter votado)
  [participante] f600572f  (lápide: ABORT recebido sem ter votado)
  [participante] 7c670104  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8c7e6849  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 941c34f0  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] ed20d503  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 1740a03f  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] fa421da5  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 9ce12861  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 1e85e30a  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 9180997f  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7a1a0d65  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 9aefd2a6  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 537981cc  CREDITO conta 1 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  fora do ar
```

## Log do cenário 5 (bloqueio)

```
agencia-2-1 | [Vetor [156, 210, 329]] 2PC_INICIO {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'idOrigem': 0, 'idDestino': 1, 'valor': 60.0}
agencia-2-1 | [Vetor [156, 210, 330]] 2PC_PREPARAR_ENVIADO {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0}}
agencia-2-1 | [Vetor [156, 210, 331]] 2PC_PREPARAR_ENVIADO {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0}}
agencia-0-1 | [Vetor [165, 216, 330]] 2PC_VOTO_SIM {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0, 'coordenador': 2}
agencia-1-1 | [Vetor [161, 219, 331]] 2PC_VOTO_SIM {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-1-1 | [Vetor [168, 225, 331]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'coordenador': 2, 'resposta': 'sem resposta'}
agencia-0-1 | [Vetor [170, 224, 331]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'coordenador': 2, 'resposta': 'sem resposta'}
agencia-2-1 | [Vetor [156, 210, 332]] 2PC_ABORTO_PRESUMIDO {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'idOrigem': 0, 'idDestino': 1, 'valor': 60.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.4:59404 - "GET /2pc/status/537981cc-b585-4a30-933d-ee6b7a3b8484 HTTP/1.1" 200 OK
agencia-1-1 | [Vetor [168, 227, 332]] 2PC_ABORT_APLICADO {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0, 'coordenador': 2, 'novoSaldo': 1135.0, 'reservado': 0.0}
agencia-1-1 | [Vetor [168, 228, 332]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'decisao': 'ABORT', 'coordenador': 2}
agencia-2-1 | INFO:     172.18.0.3:60052 - "GET /2pc/status/537981cc-b585-4a30-933d-ee6b7a3b8484 HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [173, 224, 335]] 2PC_ABORT_APLICADO {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0, 'coordenador': 2, 'novoSaldo': 865.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [174, 224, 335]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'decisao': 'ABORT', 'coordenador': 2}
agencia-2-1 | [Vetor [156, 210, 336]] 2PC_DECISAO_ENVIADA {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [156, 210, 337]] 2PC_DECISAO_ENVIADA {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [173, 227, 340]] 2PC_CONCLUIDA {'txId': '537981cc-b585-4a30-933d-ee6b7a3b8484', 'decisao': 'ABORT'}
```

## transacoes.py no fim

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] b38a0b3d  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 98c6d165  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 4564d686  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] f600572f  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 7c670104  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8c7e6849  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 941c34f0  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] ed20d503  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 1740a03f  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] fa421da5  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 9ce12861  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 1e85e30a  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 9180997f  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7a1a0d65  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 9aefd2a6  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 537981cc  DEBITO conta 0 valor 60.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 1 (http://127.0.0.1:4001) ===
  [repassada]    7a1a0d65  0 -> 1 valor 15.00  coordenada pela agência 2 (só ela decide o resultado)
  [participante] b38a0b3d  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 98c6d165  (lápide: ABORT recebido sem ter votado)
  [participante] 4564d686  (lápide: ABORT recebido sem ter votado)
  [participante] f600572f  (lápide: ABORT recebido sem ter votado)
  [participante] 7c670104  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8c7e6849  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 941c34f0  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] ed20d503  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 1740a03f  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] fa421da5  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 9ce12861  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 1e85e30a  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 9180997f  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7a1a0d65  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 9aefd2a6  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 537981cc  CREDITO conta 1 valor 60.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  b38a0b3d  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  98c6d165  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  4564d686  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  f600572f  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  7c670104  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  8c7e6849  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  941c34f0  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  ed20d503  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  1740a03f  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  fa421da5  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  9ce12861  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  1e85e30a  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  9180997f  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  7a1a0d65  0 -> 1 valor 15.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  9aefd2a6  0 -> 1 valor 20.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  537981cc  0 -> 1 valor 60.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
```
