# E2E Sprint 4 - Fase 4 (Partes D e E): cenários de falha do 2PC e transacoes.py

Execução real em 01/12/2026 09:42:55 até 09:45:53 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 43/43 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências no ar e Bully na líder 2 | OK |  |
| 2 | 9.2-1: transacoes.py mostra a coordenação na líder 2 (CONCLUIDA/COMMIT) e as participações COMMITADO nas agências 0 (DEBITO) e 1 (CREDITO) | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] 0a0bc239  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 1 (http://127.0.0.1:4001) === /   [participante] 0a0bc239  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 2 (http://127.0.0.1:4002) === /   [coordenador]  0a0bc239  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  |
| 3 | cenário 1 (1/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 4 | cenário 1 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 5 | cenário 1 (2/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': 'c66b8e3c-8167-433f-8153-d29f40c358b6', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 6 | cenário 1 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 7 | cenário 1 (3/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '50188f69-09b6-409e-9687-97e31f6831aa', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 8 | cenário 1 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 9 | cenário 2 (1/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 10 | cenário 2 (1/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 11 | cenário 2 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 12 | cenário 2 (2/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': 'f9f50a5e-eb61-4272-ba78-1fef7e90d358', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 13 | cenário 2 (2/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 14 | cenário 2 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 15 | cenário 2 (3/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '2389b492-acd1-434c-82eb-1b053cc88d84', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 16 | cenário 2 (3/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 17 | cenário 2 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 18 | cenário 3 (1/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 19 | cenário 3 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 20 | cenário 3 (2/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '642dc188-d2cd-46f4-9fac-ad2296cec217', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 21 | cenário 3 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 22 | cenário 3 (3/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': 'af93e6ee-810b-4266-91ee-772aa011986f', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 23 | cenário 3 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 24 | cenário 4 (1/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1010.0 -> 1040.0 |
| 25 | cenário 4 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 960.0/1040.0, pendentes [] |
| 26 | cenário 4 (2/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '976a9aee-e206-56a4-9dba-7665dfc51387', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1040.0 -> 1070.0 |
| 27 | cenário 4 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 930.0/1070.0, pendentes [] |
| 28 | cenário 4 (3/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '7d6e7030-814f-5a85-a6d6-f3c706acfb16', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1070.0 -> 1100.0 |
| 29 | cenário 4 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 900.0/1100.0, pendentes [] |
| 30 | cenário 4b: a líder caiu depois de gravar o COMMIT e ficou fora; o cliente recebeu 503 RESULTADO_INCERTO (o erro do roteiro 8.4) | OK | 503 {'detail': 'A coordenadora (agência 2) não respondeu a tempo e a transferência pode ter sido concluída. Repita a transferência com a mesma Idempotency-Key para saber o resultado: o reenvio com a mesma |
| 31 | cenário 4b: com a 2 fora, a 1 virou líder; repetir com a mesma chave NÃO cria outra transferência: 409 EM_ANDAMENTO apontando a coordenadora 2, e nenhum saldo ou reserva muda | OK | líder 1: True; 409 {'detail': 'Esta transferência é coordenada pela agência 2, que a iniciou; só ela sabe o resultado. Ele fica disponível quando ela responder: tente de novo mais tarde com a mesma Idempotency-Key (não será transferido duas vezes).', 'codigo': 'EM_ANDAMENTO', 't; conta 1 = 1100.0 |
| 32 | cenário 4b: enquanto a 2 está fora, o crédito não foi aplicado e o débito está reservado (a decisão COMMIT só existe no disco da 2) | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 900.0, 'reservado': 15.0, 'disponivel': 885.0, 'vetorAtual': [115, 123, 278], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1100.0, 'reservado': 0.0, 'disponivel': 1100.0, 'vetorAtual': [113, 126, 283], 'dono': 'ana'} |
| 33 | cenário 4b: com a 2 de volta, ela entrega o COMMIT gravado (a transferência se completa) e o cliente, repetindo a chave, descobre o resultado real: 200 COMMIT, uma única vez | OK | 200 {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfirmacao': [], 'coordenador': 2, 'vetorDeci; conta 1 1100.0 -> 1115.0 |
| 34 | cenário 4b: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 885.0/1115.0, pendentes [] |
| 35 | participante-antes-de-aplicar: a 1 caiu com o COMMIT em mãos, sem aplicar; reiniciou e o crédito foi aplicado uma vez | OK | 200 pendentes=[1]; conta 1 1115.0 -> 1135.0 |
| 36 | participante-antes-de-aplicar: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0, pendentes [] |
| 37 | cenário 5: a líder 2 caiu antes de decidir e NÃO voltou (restart desligado para o cenário) | OK | 503 |
| 38 | cenário 5: as agências participantes (0 e 1) registram 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR; a conta 0 tem reservado > 0 e disponivel < saldo | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 60.0, 'disponivel': 805.0, 'vetorAtual': [137, 167, 321], 'dono': 'ana'} |
| 39 | cenário 5: um saque que precisaria do dinheiro reservado é recusado (422), com a mensagem dizendo que há valor reservado | OK | {"detail":"Saldo disponível insuficiente: R$ 805,00 disponíveis; R$ 60,00 reservados por uma transferência em andamento."} |
| 40 | 9.2-2: durante o bloqueio, transacoes.py mostra a agência 2 fora do ar e as participações PREPARADO nas agências 0 e 1 | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] 0a0bc239  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /   [participante] 31b83744  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [participante] c66b8e3c  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [partici |
| 41 | cenário 5: depois de alguns segundos, continua preso (os participantes não decidem sozinhos) | OK |  |
| 42 | cenário 5: com a 2 de volta (aborto presumido), o bloqueio termina e a reserva é liberada | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [137, 167, 321], 'dono': 'ana'} |
| 43 | cenário 5: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0, pendentes [] |

## Observações e medições

- soma final 2000.0 (inicial 2000.0); contas {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [137, 167, 321], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1135.0, 'reservado': 0.0, 'disponivel': 1135.0, 'vetorAtual': [137, 172, 328], 'dono': 'ana'}

## transacoes.py depois de uma transferência bem-sucedida (9.2-1)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 0a0bc239  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [participante] 0a0bc239  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  0a0bc239  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
```

## Log do cenário 1 (repetição 1)

```
agencia-2-1 | [Vetor [6, 8, 16]] 2PC_INICIO {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'idOrigem': 0, 'idDestino': 1, 'valor': 50.0}
agencia-2-1 | [Vetor [6, 8, 17]] 2PC_PREPARAR_ENVIADO {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0}}
agencia-2-1 | [Vetor [6, 8, 18]] 2PC_PREPARAR_ENVIADO {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 50.0}}
agencia-2-1 | [Vetor [6, 8, 19]] 2PC_VOTO_TIMEOUT {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'agencia': 1}
agencia-0-1 | [Vetor [8, 8, 17]] 2PC_VOTO_SIM {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0, 'coordenador': 2}
agencia-2-1 | [Vetor [8, 8, 21]] 2PC_DECISAO_ABORT {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'idOrigem': 0, 'idDestino': 1, 'valor': 50.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [8, 8, 22]] 2PC_DECISAO_ENVIADA {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [8, 8, 23]] 2PC_DECISAO_ENVIADA {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-0-1 | [Vetor [10, 8, 22]] 2PC_ABORT_APLICADO {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-1-1 | INFO:     Application startup complete.
agencia-1-1 | [Vetor [10, 13, 30]] 2PC_LAPIDE_ABORT {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'coordenador': 2}
agencia-2-1 | [Vetor [10, 13, 32]] 2PC_CONCLUIDA {'txId': '31b83744-e2d1-49e6-b162-45cfab4883f0', 'decisao': 'ABORT'}
```

## Log do cenário 2 (repetição 1)

```
agencia-2-1 | [Vetor [23, 26, 75]] 2PC_INICIO {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0}
agencia-2-1 | [Vetor [23, 26, 76]] 2PC_PREPARAR_ENVIADO {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0}}
agencia-2-1 | [Vetor [23, 26, 77]] 2PC_PREPARAR_ENVIADO {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0}}
agencia-1-1 | [Vetor [23, 30, 77]] 2PC_VOTO_SIM {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [Vetor [27, 26, 76]] 2PC_VOTO_SIM {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
agencia-2-1 | [Vetor [23, 30, 79]] 2PC_VOTO_TIMEOUT {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'agencia': 0}
agencia-2-1 | [Vetor [23, 30, 80]] 2PC_DECISAO_ABORT {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [23, 30, 81]] 2PC_DECISAO_ENVIADA {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [23, 30, 82]] 2PC_DECISAO_ENVIADA {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [23, 32, 82]] 2PC_ABORT_APLICADO {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 1010.0, 'reservado': 0.0}
agencia-0-1 | INFO:     Application startup complete.
agencia-0-1 | [Vetor [33, 35, 93]] 2PC_ABORT_APLICADO {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [33, 35, 95]] 2PC_CONCLUIDA {'txId': '0b452c26-1153-470a-8cc9-9baf0532e8e4', 'decisao': 'ABORT'}
```

## Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [67, 78, 179]] 2PC_INICIO {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [67, 78, 180]] 2PC_PREPARAR_ENVIADO {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [67, 78, 181]] 2PC_PREPARAR_ENVIADO {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-1-1 | [Vetor [67, 83, 181]] 2PC_VOTO_SIM {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-0-1 | [Vetor [72, 78, 180]] 2PC_VOTO_SIM {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [67, 78, 182]] 2PC_ABORTO_PRESUMIDO {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.4:36972 - "GET /2pc/status/e8ff2aa9-fd19-4260-9e98-692c3e1a5013 HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [74, 78, 182]] 2PC_ABORT_APLICADO {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [67, 78, 186]] 2PC_DECISAO_ENVIADA {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [67, 78, 187]] 2PC_DECISAO_ENVIADA {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [67, 86, 187]] 2PC_ABORT_APLICADO {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1010.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [74, 86, 190]] 2PC_CONCLUIDA {'txId': 'e8ff2aa9-fd19-4260-9e98-692c3e1a5013', 'decisao': 'ABORT'}
```

## Log do cenário 4 (repetição 1)

```
agencia-2-1 | [Vetor [90, 100, 233]] 2PC_INICIO {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'idOrigem': 0, 'idDestino': 1, 'valor': 30.0}
agencia-2-1 | [Vetor [90, 100, 234]] 2PC_PREPARAR_ENVIADO {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0}}
agencia-2-1 | [Vetor [90, 100, 235]] 2PC_PREPARAR_ENVIADO {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0}}
agencia-0-1 | [Vetor [96, 100, 234]] 2PC_VOTO_SIM {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2}
agencia-1-1 | [Vetor [90, 104, 235]] 2PC_VOTO_SIM {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0, 'coordenador': 2}
agencia-2-1 | [Vetor [96, 104, 238]] 2PC_DECISAO_COMMIT {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'idOrigem': 0, 'idDestino': 1, 'valor': 30.0, 'decisao': 'COMMIT'}
agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.4:55354 - "GET /2pc/status/4dd02ece-3551-5123-b3a3-ea39705a4cca HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [99, 109, 238]] 2PC_COMMIT_APLICADO {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 960.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [96, 104, 242]] 2PC_DECISAO_ENVIADA {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [96, 104, 243]] 2PC_DECISAO_ENVIADA {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-1-1 | [Vetor [96, 112, 243]] 2PC_COMMIT_APLICADO {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 1040.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [99, 112, 246]] 2PC_CONCLUIDA {'txId': '4dd02ece-3551-5123-b3a3-ea39705a4cca', 'decisao': 'COMMIT'}
```

## Log do cenário 4b

```
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | [Vetor [115, 126, 293]] 2PC_INICIO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0}
agencia-2-1 | [Vetor [115, 126, 294]] 2PC_PREPARAR_ENVIADO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0}}
agencia-2-1 | [Vetor [115, 126, 295]] 2PC_PREPARAR_ENVIADO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0}}
agencia-1-1 | [Vetor [115, 135, 295]] 2PC_VOTO_SIM {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 2}
agencia-0-1 | [Vetor [122, 131, 294]] 2PC_VOTO_SIM {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 2}
agencia-2-1 | [Vetor [122, 135, 298]] 2PC_DECISAO_COMMIT {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0, 'decisao': 'COMMIT'}
agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-1-1 | [Vetor [115, 141, 295]] 2PC_INICIO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0}
agencia-1-1 | [Vetor [115, 142, 295]] 2PC_PREPARAR_ENVIADO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0}}
agencia-1-1 | [Vetor [115, 143, 295]] 2PC_PREPARAR_ENVIADO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0}}
agencia-1-1 | [Vetor [115, 145, 295]] 2PC_VOTO_NAO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 1, 'motivo': 'Transação ligada à coordenadora 2; recusada para a 1.', 'codigo': 'VINCULADA_A_OUTRO_COORDENADOR', 'semGravar': True}
agencia-0-1 | [Vetor [125, 142, 295]] 2PC_VOTO_NAO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 1, 'motivo': 'Transação ligada à coordenadora 2; recusada para a 1.', 'codigo': 'VINCULADA_A_OUTRO_COORDENADOR', 'semGravar': True}
agencia-1-1 | [Vetor [125, 148, 295]] 2PC_DELEGADA_A_OUTRA_COORDENADORA {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'coordenadora': 2}
agencia-1-1 | [Vetor [125, 149, 295]] 2PC_CONCLUIDA {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.2:40770 - "GET /2pc/status/510ad4f8-4d61-5877-ad40-b7144aa754b9 HTTP/1.1" 200 OK
agencia-1-1 | [Vetor [125, 155, 302]] 2PC_COMMIT_APLICADO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 2, 'novoSaldo': 1115.0, 'reservado': 0.0}
agencia-1-1 | [Vetor [125, 156, 302]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'decisao': 'COMMIT', 'coordenador': 2}
agencia-2-1 | INFO:     172.18.0.4:51816 - "GET /2pc/status/510ad4f8-4d61-5877-ad40-b7144aa754b9 HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [128, 152, 302]] 2PC_COMMIT_APLICADO {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 2, 'novoSaldo': 885.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [129, 152, 302]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'decisao': 'COMMIT', 'coordenador': 2}
agencia-2-1 | [Vetor [125, 152, 303]] 2PC_DECISAO_ENVIADA {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [125, 152, 304]] 2PC_DECISAO_ENVIADA {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [128, 155, 307]] 2PC_CONCLUIDA {'txId': '510ad4f8-4d61-5877-ad40-b7144aa754b9', 'decisao': 'COMMIT'}
```

## Log do ponto participante-antes-de-aplicar

```
agencia-2-1 | [Vetor [128, 164, 315]] 2PC_INICIO {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0}
agencia-2-1 | [Vetor [128, 164, 316]] 2PC_PREPARAR_ENVIADO {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0}}
agencia-2-1 | [Vetor [128, 164, 317]] 2PC_PREPARAR_ENVIADO {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0}}
agencia-0-1 | [Vetor [135, 164, 316]] 2PC_VOTO_SIM {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0, 'coordenador': 2}
agencia-1-1 | [Vetor [128, 167, 317]] 2PC_VOTO_SIM {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0, 'coordenador': 2}
agencia-2-1 | [Vetor [135, 167, 320]] 2PC_DECISAO_COMMIT {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0, 'decisao': 'COMMIT'}
agencia-2-1 | [Vetor [135, 167, 321]] 2PC_DECISAO_ENVIADA {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [135, 167, 322]] 2PC_DECISAO_ENVIADA {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-1-1 | [FALHA INJETADA] participante-antes-de-aplicar: derrubando a agência 1 agora
agencia-0-1 | [Vetor [137, 167, 321]] 2PC_COMMIT_APLICADO {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0, 'coordenador': 2, 'novoSaldo': 865.0, 'reservado': 0.0}
agencia-1-1 | INFO:     Application startup complete.
agencia-1-1 | [Vetor [137, 172, 328]] 2PC_COMMIT_APLICADO {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0, 'coordenador': 2, 'novoSaldo': 1135.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [137, 172, 330]] 2PC_CONCLUIDA {'txId': '4c15d937-dcf2-47bb-8dbc-7813fca0e2d5', 'decisao': 'COMMIT'}
```

## transacoes.py durante o bloqueio (9.2-2)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 0a0bc239  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 31b83744  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] c66b8e3c  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 50188f69  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 0b452c26  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] f9f50a5e  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 2389b492  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] e8ff2aa9  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 642dc188  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] af93e6ee  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 4dd02ece  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 976a9aee  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7d6e7030  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 510ad4f8  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 4c15d937  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] be5cc72f  DEBITO conta 0 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [repassada]    510ad4f8  0 -> 1 valor 15.00  coordenada pela agência 2 (só ela decide o resultado)
  [participante] 0a0bc239  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 31b83744  (lápide: ABORT recebido sem ter votado)
  [participante] c66b8e3c  (lápide: ABORT recebido sem ter votado)
  [participante] 50188f69  (lápide: ABORT recebido sem ter votado)
  [participante] 0b452c26  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] f9f50a5e  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 2389b492  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] e8ff2aa9  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 642dc188  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] af93e6ee  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 4dd02ece  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 976a9aee  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7d6e7030  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 510ad4f8  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 4c15d937  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] be5cc72f  CREDITO conta 1 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  fora do ar
```

## Log do cenário 5 (bloqueio)

```
agencia-2-1 | [Vetor [137, 174, 338]] 2PC_INICIO {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'idOrigem': 0, 'idDestino': 1, 'valor': 60.0}
agencia-2-1 | [Vetor [137, 174, 339]] 2PC_PREPARAR_ENVIADO {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0}}
agencia-2-1 | [Vetor [137, 174, 340]] 2PC_PREPARAR_ENVIADO {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0}}
agencia-0-1 | [Vetor [142, 174, 339]] 2PC_VOTO_SIM {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0, 'coordenador': 2}
agencia-1-1 | [Vetor [137, 178, 340]] 2PC_VOTO_SIM {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-1-1 | [Vetor [137, 184, 340]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'coordenador': 2, 'resposta': 'sem resposta'}
agencia-0-1 | [Vetor [144, 183, 340]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'coordenador': 2, 'resposta': 'sem resposta'}
agencia-2-1 | [Vetor [137, 174, 341]] 2PC_ABORTO_PRESUMIDO {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'idOrigem': 0, 'idDestino': 1, 'valor': 60.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.2:43392 - "GET /2pc/status/be5cc72f-8fa8-4191-9165-bbe011658011 HTTP/1.1" 200 OK
agencia-1-1 | [Vetor [137, 187, 344]] 2PC_ABORT_APLICADO {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0, 'coordenador': 2, 'novoSaldo': 1135.0, 'reservado': 0.0}
agencia-1-1 | [Vetor [137, 188, 344]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'decisao': 'ABORT', 'coordenador': 2}
agencia-2-1 | INFO:     172.18.0.4:51194 - "GET /2pc/status/be5cc72f-8fa8-4191-9165-bbe011658011 HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [147, 183, 344]] 2PC_ABORT_APLICADO {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0, 'coordenador': 2, 'novoSaldo': 865.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [148, 183, 344]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'decisao': 'ABORT', 'coordenador': 2}
agencia-2-1 | [Vetor [137, 174, 345]] 2PC_DECISAO_ENVIADA {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [137, 174, 346]] 2PC_DECISAO_ENVIADA {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [147, 187, 349]] 2PC_CONCLUIDA {'txId': 'be5cc72f-8fa8-4191-9165-bbe011658011', 'decisao': 'ABORT'}
```

## transacoes.py no fim

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 0a0bc239  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 31b83744  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] c66b8e3c  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 50188f69  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 0b452c26  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] f9f50a5e  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 2389b492  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] e8ff2aa9  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 642dc188  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] af93e6ee  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 4dd02ece  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 976a9aee  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7d6e7030  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 510ad4f8  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 4c15d937  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] be5cc72f  DEBITO conta 0 valor 60.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 1 (http://127.0.0.1:4001) ===
  [repassada]    510ad4f8  0 -> 1 valor 15.00  coordenada pela agência 2 (só ela decide o resultado)
  [participante] 0a0bc239  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 31b83744  (lápide: ABORT recebido sem ter votado)
  [participante] c66b8e3c  (lápide: ABORT recebido sem ter votado)
  [participante] 50188f69  (lápide: ABORT recebido sem ter votado)
  [participante] 0b452c26  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] f9f50a5e  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 2389b492  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] e8ff2aa9  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 642dc188  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] af93e6ee  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 4dd02ece  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 976a9aee  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 7d6e7030  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 510ad4f8  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 4c15d937  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] be5cc72f  CREDITO conta 1 valor 60.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  0a0bc239  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  31b83744  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  c66b8e3c  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  50188f69  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  0b452c26  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  f9f50a5e  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  2389b492  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  e8ff2aa9  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  642dc188  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  af93e6ee  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  4dd02ece  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  976a9aee  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  7d6e7030  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  510ad4f8  0 -> 1 valor 15.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  4c15d937  0 -> 1 valor 20.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  be5cc72f  0 -> 1 valor 60.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
```
