# E2E Sprint 4 - Fase 4 (Partes D e E): cenários de falha do 2PC e transacoes.py

Execução real em 01/12/2026 10:49:29 até 10:52:08 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 43/43 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências no ar e Bully na líder 2 | OK |  |
| 2 | 9.2-1: transacoes.py mostra a coordenação na líder 2 (CONCLUIDA/COMMIT) e as participações COMMITADO nas agências 0 (DEBITO) e 1 (CREDITO) | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] 50cbecc2  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 1 (http://127.0.0.1:4001) === /   [participante] 50cbecc2  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 2 (http://127.0.0.1:4002) === /   [coordenador]  50cbecc2  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  |
| 3 | cenário 1 (1/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 4 | cenário 1 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 5 | cenário 1 (2/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '99763fe7-8264-48be-b756-2d110eab7670', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 6 | cenário 1 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 7 | cenário 1 (3/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': 'e9b26d8e-7f80-4ee4-bb63-baec71bcaa8f', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 8 | cenário 1 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 9 | cenário 2 (1/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 10 | cenário 2 (1/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (2PC_RESOLVIDA_POR_CONSULTA); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO', '2PC_RESOLVIDA_POR_CONSULTA'] |
| 11 | cenário 2 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 12 | cenário 2 (2/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '8dd0e6ef-0fd7-4666-a597-ee39b0e1ccf5', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 13 | cenário 2 (2/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (2PC_RESOLVIDA_POR_CONSULTA); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO', '2PC_RESOLVIDA_POR_CONSULTA'] |
| 14 | cenário 2 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 15 | cenário 2 (3/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '1efdc961-b1b5-41b1-9066-91e64846c66b', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 16 | cenário 2 (3/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (2PC_RESOLVIDA_POR_CONSULTA); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO', '2PC_RESOLVIDA_POR_CONSULTA'] |
| 17 | cenário 2 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 18 | cenário 3 (1/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 19 | cenário 3 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 20 | cenário 3 (2/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '525a1572-50af-4780-9aae-1a0019c0ec53', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 21 | cenário 3 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 22 | cenário 3 (3/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '5e435457-9f74-417e-9e3a-c61657580ac6', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 23 | cenário 3 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 24 | cenário 4 (1/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200 {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfir; conta 1 1010.0 -> 1040.0 |
| 25 | cenário 4 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 960.0/1040.0, pendentes [] |
| 26 | cenário 4 (2/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': 'f04a452c-051b-5178-8fb3-cb50378a6e1e', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200 {'txId': 'f04a452c-051b-5178-8fb3-cb50378a6e1e', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfir; conta 1 1040.0 -> 1070.0 |
| 27 | cenário 4 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 930.0/1070.0, pendentes [] |
| 28 | cenário 4 (3/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '2a9356c1-ce87-5f0b-8cf3-67de2add2bd7', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200 {'txId': '2a9356c1-ce87-5f0b-8cf3-67de2add2bd7', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfir; conta 1 1070.0 -> 1100.0 |
| 29 | cenário 4 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 900.0/1100.0, pendentes [] |
| 30 | cenário 4b: a líder caiu depois de gravar o COMMIT e ficou fora; o cliente recebeu 503 RESULTADO_INCERTO (o erro do roteiro 8.4) | OK | 503 {'detail': 'A coordenadora (agência 2) não respondeu a tempo e a transferência pode ter sido concluída. Repita a transferência com a mesma Idempotency-Key para saber o resultado: o reenvio com a mesma |
| 31 | cenário 4b: com a 2 fora, a 1 virou líder; repetir com a mesma chave NÃO cria outra transferência: 409 EM_ANDAMENTO apontando a coordenadora 2, e nenhum saldo ou reserva muda | OK | líder 1: True; 409 {'detail': 'Esta transferência é coordenada pela agência 2, que a iniciou; só ela sabe o resultado. Ele fica disponível quando ela responder: tente de novo mais tarde com a mesma Idempotency-Key (não será transferido duas vezes).', 'codigo': 'EM_ANDAMENTO', 't; conta 1 = 1100.0 |
| 32 | cenário 4b: enquanto a 2 está fora, o crédito não foi aplicado e o débito está reservado (a decisão COMMIT só existe no disco da 2) | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 900.0, 'reservado': 15.0, 'disponivel': 885.0, 'vetorAtual': [135, 178, 283], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1100.0, 'reservado': 0.0, 'disponivel': 1100.0, 'vetorAtual': [132, 180, 284], 'dono': 'ana'} |
| 33 | cenário 4b: com a 2 de volta, ela entrega o COMMIT gravado (a transferência se completa) e o cliente, repetindo a chave, descobre o resultado real: 200 COMMIT, uma única vez | OK | 200 {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfirmacao': [], 'coordenador': 2, 'vetorDeci; conta 1 1100.0 -> 1115.0 |
| 34 | cenário 4b: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 885.0/1115.0, pendentes [] |
| 35 | participante-antes-de-aplicar: a 1 caiu com o COMMIT em mãos, sem aplicar; reiniciou e o crédito foi aplicado uma vez | OK | 200 pendentes=[1]; conta 1 1115.0 -> 1135.0 |
| 36 | participante-antes-de-aplicar: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0, pendentes [] |
| 37 | cenário 5: a líder 2 caiu antes de decidir e NÃO voltou (restart desligado para o cenário) | OK | 503 |
| 38 | cenário 5: as agências participantes (0 e 1) registram 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR; a conta 0 tem reservado > 0 e disponivel < saldo | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 60.0, 'disponivel': 805.0, 'vetorAtual': [152, 210, 325], 'dono': 'ana'} |
| 39 | cenário 5: um saque que precisaria do dinheiro reservado é recusado (422), com a mensagem dizendo que há valor reservado | OK | {"detail":"Saldo disponível insuficiente: R$ 805,00 disponíveis; R$ 60,00 reservados por uma transferência em andamento."} |
| 40 | 9.2-2: durante o bloqueio, transacoes.py mostra a agência 2 fora do ar e as participações PREPARADO nas agências 0 e 1 | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] 50cbecc2  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /   [participante] bcfcbfda  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [participante] 99763fe7  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [partici |
| 41 | cenário 5: depois de alguns segundos, continua preso (os participantes não decidem sozinhos) | OK |  |
| 42 | cenário 5: com a 2 de volta (aborto presumido), o bloqueio termina e a reserva é liberada | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [152, 210, 325], 'dono': 'ana'} |
| 43 | cenário 5: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0, pendentes [] |

## Observações e medições

- soma final 2000.0 (inicial 2000.0); contas {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [152, 210, 325], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1135.0, 'reservado': 0.0, 'disponivel': 1135.0, 'vetorAtual': [150, 212, 324], 'dono': 'ana'}

## transacoes.py depois de uma transferência bem-sucedida (9.2-1)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 50cbecc2  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [participante] 50cbecc2  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  50cbecc2  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
```

## Log do cenário 1 (repetição 1)

```
agencia-2-1 | [Vetor [9, 10, 20]] 2PC_INICIO {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'idOrigem': 0, 'idDestino': 1, 'valor': 50.0}
agencia-2-1 | [Vetor [9, 10, 21]] 2PC_PREPARAR_ENVIADO {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0}}
agencia-2-1 | [Vetor [9, 10, 22]] 2PC_PREPARAR_ENVIADO {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 50.0}}
agencia-2-1 | [Vetor [9, 10, 23]] 2PC_VOTO_TIMEOUT {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'agencia': 1}
agencia-0-1 | [Vetor [11, 10, 21]] 2PC_VOTO_SIM {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0, 'coordenador': 2}
agencia-2-1 | [Vetor [11, 10, 25]] 2PC_DECISAO_ABORT {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'idOrigem': 0, 'idDestino': 1, 'valor': 50.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [11, 10, 26]] 2PC_DECISAO_ENVIADA {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [11, 10, 27]] 2PC_DECISAO_ENVIADA {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-0-1 | [Vetor [13, 10, 26]] 2PC_ABORT_APLICADO {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-1-1 | INFO:     Application startup complete.
agencia-1-1 | [Vetor [13, 15, 33]] 2PC_LAPIDE_ABORT {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'coordenador': 2}
agencia-2-1 | [Vetor [13, 15, 35]] 2PC_CONCLUIDA {'txId': 'bcfcbfda-d38f-4323-80f2-552ab4eb3a30', 'decisao': 'ABORT'}
```

## Log do cenário 2 (repetição 1)

```
agencia-2-1 | [Vetor [26, 28, 78]] 2PC_INICIO {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0}
agencia-2-1 | [Vetor [26, 28, 79]] 2PC_PREPARAR_ENVIADO {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0}}
agencia-2-1 | [Vetor [26, 28, 80]] 2PC_PREPARAR_ENVIADO {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0}}
agencia-1-1 | [Vetor [26, 32, 80]] 2PC_VOTO_SIM {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [Vetor [30, 28, 79]] 2PC_VOTO_SIM {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
agencia-2-1 | [Vetor [26, 32, 82]] 2PC_VOTO_TIMEOUT {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'agencia': 0}
agencia-2-1 | [Vetor [26, 32, 83]] 2PC_DECISAO_ABORT {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [26, 32, 84]] 2PC_DECISAO_ENVIADA {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [26, 32, 85]] 2PC_DECISAO_ENVIADA {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [26, 34, 85]] 2PC_ABORT_APLICADO {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 1010.0, 'reservado': 0.0}
agencia-0-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.2:49548 - "GET /2pc/status/90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [32, 32, 83]] 2PC_ABORT_APLICADO {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [33, 32, 83]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'decisao': 'ABORT', 'coordenador': 2}
agencia-2-1 | [Vetor [35, 37, 98]] 2PC_CONCLUIDA {'txId': '90e60dba-3aef-47b3-a1ed-6b5e93ec7b6b', 'decisao': 'ABORT'}
```

## Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [73, 80, 182]] 2PC_INICIO {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [73, 80, 183]] 2PC_PREPARAR_ENVIADO {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [73, 80, 184]] 2PC_PREPARAR_ENVIADO {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-1-1 | [Vetor [73, 90, 184]] 2PC_VOTO_SIM {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-0-1 | [Vetor [79, 87, 183]] 2PC_VOTO_SIM {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [73, 80, 185]] 2PC_ABORTO_PRESUMIDO {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | [Vetor [73, 80, 186]] 2PC_DECISAO_ENVIADA {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [73, 80, 187]] 2PC_DECISAO_ENVIADA {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [73, 97, 187]] 2PC_ABORT_APLICADO {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1010.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [82, 95, 186]] 2PC_ABORT_APLICADO {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [82, 97, 190]] 2PC_CONCLUIDA {'txId': '8b537e7a-b698-4fa9-be5c-29cb1d1a53a4', 'decisao': 'ABORT'}
agencia-2-1 | INFO:     172.18.0.2:38080 - "GET /2pc/status/8b537e7a-b698-4fa9-be5c-29cb1d1a53a4 HTTP/1.1" 200 OK
```

## Log do cenário 4 (repetição 1)

```
agencia-2-1 | [Vetor [108, 129, 237]] 2PC_INICIO {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'idOrigem': 0, 'idDestino': 1, 'valor': 30.0}
agencia-2-1 | [Vetor [108, 129, 238]] 2PC_PREPARAR_ENVIADO {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0}}
agencia-2-1 | [Vetor [108, 129, 239]] 2PC_PREPARAR_ENVIADO {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0}}
agencia-1-1 | [Vetor [108, 144, 239]] 2PC_VOTO_SIM {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0, 'coordenador': 2}
agencia-0-1 | [Vetor [115, 141, 238]] 2PC_VOTO_SIM {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2}
agencia-2-1 | [Vetor [115, 144, 242]] 2PC_DECISAO_COMMIT {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'idOrigem': 0, 'idDestino': 1, 'valor': 30.0, 'decisao': 'COMMIT'}
agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | [Vetor [115, 144, 243]] 2PC_DECISAO_ENVIADA {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [115, 144, 244]] 2PC_DECISAO_ENVIADA {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-0-1 | [Vetor [117, 144, 243]] 2PC_COMMIT_APLICADO {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 960.0, 'reservado': 0.0}
agencia-1-1 | [Vetor [115, 146, 244]] 2PC_COMMIT_APLICADO {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 1040.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [117, 146, 247]] 2PC_CONCLUIDA {'txId': '07530dbc-8307-5806-9dc2-3ce20949023d', 'decisao': 'COMMIT'}
agencia-2-1 | INFO:     172.18.0.2:56258 - "GET /2pc/status/07530dbc-8307-5806-9dc2-3ce20949023d HTTP/1.1" 200 OK
```

## Log do cenário 4b

```
agencia-2-1 | [Vetor [135, 180, 297]] 2PC_INICIO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0}
agencia-2-1 | [Vetor [135, 180, 298]] 2PC_PREPARAR_ENVIADO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0}}
agencia-2-1 | [Vetor [135, 180, 299]] 2PC_PREPARAR_ENVIADO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0}}
agencia-0-1 | [Vetor [140, 180, 298]] 2PC_VOTO_SIM {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 2}
agencia-1-1 | [Vetor [135, 185, 299]] 2PC_VOTO_SIM {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 2}
agencia-2-1 | [Vetor [140, 185, 302]] 2PC_DECISAO_COMMIT {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0, 'decisao': 'COMMIT'}
agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-1-1 | [Vetor [135, 191, 299]] 2PC_INICIO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0}
agencia-1-1 | [Vetor [135, 192, 299]] 2PC_PREPARAR_ENVIADO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0}}
agencia-1-1 | [Vetor [135, 193, 299]] 2PC_PREPARAR_ENVIADO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0}}
agencia-0-1 | [Vetor [143, 192, 299]] 2PC_VOTO_NAO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 1, 'motivo': 'Transação ligada à coordenadora 2; recusada para a 1.', 'codigo': 'VINCULADA_A_OUTRO_COORDENADOR', 'semGravar': True}
agencia-1-1 | [Vetor [135, 195, 299]] 2PC_VOTO_NAO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 1, 'motivo': 'Transação ligada à coordenadora 2; recusada para a 1.', 'codigo': 'VINCULADA_A_OUTRO_COORDENADOR', 'semGravar': True}
agencia-1-1 | [Vetor [143, 198, 299]] 2PC_DELEGADA_A_OUTRA_COORDENADORA {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'coordenadora': 2}
agencia-1-1 | [Vetor [143, 199, 299]] 2PC_CONCLUIDA {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | [Vetor [140, 185, 303]] 2PC_DECISAO_ENVIADA {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [140, 185, 304]] 2PC_DECISAO_ENVIADA {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-1-1 | [Vetor [143, 201, 304]] 2PC_COMMIT_APLICADO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 2, 'novoSaldo': 1115.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [145, 192, 303]] 2PC_COMMIT_APLICADO {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 2, 'novoSaldo': 885.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [145, 201, 307]] 2PC_CONCLUIDA {'txId': '0d1680e3-6882-55cb-bd76-e6590bec7140', 'decisao': 'COMMIT'}
```

## Log do ponto participante-antes-de-aplicar

```
agencia-2-1 | [Vetor [145, 207, 319]] 2PC_INICIO {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0}
agencia-2-1 | [Vetor [145, 207, 320]] 2PC_PREPARAR_ENVIADO {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0}}
agencia-2-1 | [Vetor [145, 207, 321]] 2PC_PREPARAR_ENVIADO {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0}}
agencia-0-1 | [Vetor [150, 207, 320]] 2PC_VOTO_SIM {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0, 'coordenador': 2}
agencia-1-1 | [Vetor [145, 210, 321]] 2PC_VOTO_SIM {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0, 'coordenador': 2}
agencia-2-1 | [Vetor [150, 210, 324]] 2PC_DECISAO_COMMIT {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0, 'decisao': 'COMMIT'}
agencia-2-1 | [Vetor [150, 210, 325]] 2PC_DECISAO_ENVIADA {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [150, 210, 326]] 2PC_DECISAO_ENVIADA {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-0-1 | [Vetor [152, 210, 325]] 2PC_COMMIT_APLICADO {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0, 'coordenador': 2, 'novoSaldo': 865.0, 'reservado': 0.0}
agencia-1-1 | [FALHA INJETADA] participante-antes-de-aplicar: derrubando a agência 1 agora
agencia-1-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.3:35122 - "GET /2pc/status/46d4d93b-ab8d-4e65-9408-9245d967f321 HTTP/1.1" 200 OK
agencia-1-1 | [Vetor [150, 212, 324]] 2PC_COMMIT_APLICADO {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0, 'coordenador': 2, 'novoSaldo': 1135.0, 'reservado': 0.0}
agencia-1-1 | [Vetor [150, 213, 324]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'decisao': 'COMMIT', 'coordenador': 2}
agencia-2-1 | [Vetor [152, 215, 334]] 2PC_CONCLUIDA {'txId': '46d4d93b-ab8d-4e65-9408-9245d967f321', 'decisao': 'COMMIT'}
```

## transacoes.py durante o bloqueio (9.2-2)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 50cbecc2  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] bcfcbfda  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 99763fe7  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] e9b26d8e  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 90e60dba  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8dd0e6ef  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 1efdc961  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8b537e7a  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 525a1572  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 5e435457  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 07530dbc  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] f04a452c  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 2a9356c1  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 0d1680e3  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 46d4d93b  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 594bc279  DEBITO conta 0 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [repassada]    0d1680e3  0 -> 1 valor 15.00  coordenada pela agência 2 (só ela decide o resultado)
  [participante] 50cbecc2  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] bcfcbfda  (lápide: ABORT recebido sem ter votado)
  [participante] 99763fe7  (lápide: ABORT recebido sem ter votado)
  [participante] e9b26d8e  (lápide: ABORT recebido sem ter votado)
  [participante] 90e60dba  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8dd0e6ef  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 1efdc961  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8b537e7a  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 525a1572  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 5e435457  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 07530dbc  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] f04a452c  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 2a9356c1  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 0d1680e3  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 46d4d93b  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 594bc279  CREDITO conta 1 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  fora do ar
```

## Log do cenário 5 (bloqueio)

```
agencia-2-1 | [Vetor [152, 218, 342]] 2PC_INICIO {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'idOrigem': 0, 'idDestino': 1, 'valor': 60.0}
agencia-2-1 | [Vetor [152, 218, 343]] 2PC_PREPARAR_ENVIADO {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0}}
agencia-2-1 | [Vetor [152, 218, 344]] 2PC_PREPARAR_ENVIADO {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0}}
agencia-0-1 | [Vetor [161, 224, 343]] 2PC_VOTO_SIM {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0, 'coordenador': 2}
agencia-1-1 | [Vetor [157, 227, 344]] 2PC_VOTO_SIM {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-0-1 | [Vetor [166, 232, 344]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'coordenador': 2, 'resposta': 'sem resposta'}
agencia-1-1 | [Vetor [164, 233, 344]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'coordenador': 2, 'resposta': 'sem resposta'}
agencia-2-1 | [Vetor [152, 218, 345]] 2PC_ABORTO_PRESUMIDO {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'idOrigem': 0, 'idDestino': 1, 'valor': 60.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | [Vetor [152, 218, 346]] 2PC_DECISAO_ENVIADA {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [152, 218, 347]] 2PC_DECISAO_ENVIADA {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [164, 235, 347]] 2PC_ABORT_APLICADO {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0, 'coordenador': 2, 'novoSaldo': 1135.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [168, 232, 346]] 2PC_ABORT_APLICADO {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0, 'coordenador': 2, 'novoSaldo': 865.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [168, 235, 350]] 2PC_CONCLUIDA {'txId': '594bc279-8269-49a1-92b6-4dbd1f1b5373', 'decisao': 'ABORT'}
```

## transacoes.py no fim

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 50cbecc2  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] bcfcbfda  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 99763fe7  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] e9b26d8e  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 90e60dba  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8dd0e6ef  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 1efdc961  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8b537e7a  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 525a1572  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 5e435457  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 07530dbc  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] f04a452c  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 2a9356c1  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 0d1680e3  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 46d4d93b  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 594bc279  DEBITO conta 0 valor 60.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 1 (http://127.0.0.1:4001) ===
  [repassada]    0d1680e3  0 -> 1 valor 15.00  coordenada pela agência 2 (só ela decide o resultado)
  [participante] 50cbecc2  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] bcfcbfda  (lápide: ABORT recebido sem ter votado)
  [participante] 99763fe7  (lápide: ABORT recebido sem ter votado)
  [participante] e9b26d8e  (lápide: ABORT recebido sem ter votado)
  [participante] 90e60dba  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8dd0e6ef  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 1efdc961  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8b537e7a  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 525a1572  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 5e435457  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 07530dbc  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] f04a452c  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 2a9356c1  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 0d1680e3  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 46d4d93b  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 594bc279  CREDITO conta 1 valor 60.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  50cbecc2  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  bcfcbfda  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  99763fe7  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  e9b26d8e  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  90e60dba  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  8dd0e6ef  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  1efdc961  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  8b537e7a  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  525a1572  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  5e435457  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  07530dbc  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  f04a452c  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  2a9356c1  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  0d1680e3  0 -> 1 valor 15.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  46d4d93b  0 -> 1 valor 20.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  594bc279  0 -> 1 valor 60.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
```
