# E2E Sprint 4 - Fase 4 (Partes D e E): cenários de falha do 2PC e transacoes.py

Execução real em 30/11/2026 22:58:38 até 23:01:30 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 43/43 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | 3 agências no ar e Bully na líder 2 | OK |  |
| 2 | 9.2-1: transacoes.py mostra a coordenação na líder 2 (CONCLUIDA/COMMIT) e as participações COMMITADO nas agências 0 (DEBITO) e 1 (CREDITO) | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] 9debd96f  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 1 (http://127.0.0.1:4001) === /   [participante] 9debd96f  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2 /  / === Agência 2 (http://127.0.0.1:4002) === /   [coordenador]  9debd96f  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  |
| 3 | cenário 1 (1/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 4 | cenário 1 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 5 | cenário 1 (2/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '3f066e43-a335-408d-a479-8e74e7c3cc71', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 6 | cenário 1 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 7 | cenário 1 (3/3): agência 1 parada; transferência para ela: 422 ABORT por timeout | OK | {'txId': '91f5b368-3292-44cf-81bb-03252e84ecd0', 'resultado': 'ABORT', 'motivos': ['A agência 1 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendentesDeConfirmacao': [1], 'coordenador': 2, |
| 8 | cenário 1 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 9 | cenário 2 (1/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 10 | cenário 2 (1/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 11 | cenário 2 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 12 | cenário 2 (2/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '93d511d5-f692-4e8b-b2a4-d42f0ebce8b9', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 13 | cenário 2 (2/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 14 | cenário 2 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 15 | cenário 2 (3/3): a 0 caiu depois de gravar o voto SIM; o coordenador não recebeu o voto (conta como NAO) e decidiu ABORT; o Docker reiniciou a 0 (restart: on-failure) | OK | 422 {'txId': '27560316-7cc1-4058-9526-627fd017ad2c', 'resultado': 'ABORT', 'motivos': ['A agência 0 não respondeu a tempo.'], 'codigos': ['NAO_RESPONDEU'], 'pendent; reinícios 0->1 |
| 16 | cenário 2 (3/3): ao voltar, a 0 estava com a promessa (voto SIM) gravada e soube do ABORT (reentrega do ABORT pela coordenadora); reserva liberada | OK | eventos novos na 0: ['2PC_VOTO_SIM', '2PC_ABORT_APLICADO'] |
| 17 | cenário 2 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 18 | cenário 3 (1/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 19 | cenário 3 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 20 | cenário 3 (2/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '8d496adc-dcea-43a9-8cbe-44503e041570', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 21 | cenário 3 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 22 | cenário 3 (3/3): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '6e20318b-49a9-41fa-bf33-f4b43dbf27bf', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 23 | cenário 3 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 990.0/1010.0, pendentes [] |
| 24 | cenário 4 (1/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1010.0 -> 1040.0 |
| 25 | cenário 4 (1/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 960.0/1040.0, pendentes [] |
| 26 | cenário 4 (2/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': '77674c24-a305-5cf0-bbff-a108e3703df0', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1040.0 -> 1070.0 |
| 27 | cenário 4 (2/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 930.0/1070.0, pendentes [] |
| 28 | cenário 4 (3/3): a líder caiu depois de GRAVAR o COMMIT; a 1ª resposta ao cliente foi 200 (503 RESULTADO_INCERTO se a 2 não voltou a tempo, ou 200 se ela voltou e respondeu o status); ao voltar, o COMMIT gravado foi aplicado; repetir com a mesma chave devolve 200 COMMIT, sem transferir de novo | OK | 1ª: 200 {'txId': 'b015680c-2d23-56a8-9be5-a9fddb85a127', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'coordenador': 2, 'consultadoNaCoorden; repetição: 200; conta 1 1070.0 -> 1100.0 |
| 29 | cenário 4 (3/3): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 900.0/1100.0, pendentes [] |
| 30 | cenário 4b: a líder caiu depois de gravar o COMMIT e ficou fora; o cliente recebeu 503 RESULTADO_INCERTO (o erro do roteiro 8.4) | OK | 503 {'detail': 'A coordenadora (agência 2) não respondeu a tempo e a transferência pode ter sido concluída. Repita a transferência com a mesma Idempotency-Key para saber o resultado: o reenvio com a mesma |
| 31 | cenário 4b: com a 2 fora, a 1 virou líder; repetir com a mesma chave NÃO cria outra transferência: 409 EM_ANDAMENTO apontando a coordenadora 2, e nenhum saldo ou reserva muda | OK | líder 1: True; 409 {'detail': 'Esta transferência é coordenada pela agência 2, que a iniciou; só ela sabe o resultado. Ele fica disponível quando ela responder: tente de novo mais tarde com a mesma Idempotency-Key (não será transferido duas vezes).', 'codigo': 'EM_ANDAMENTO', 't; conta 1 = 1100.0 |
| 32 | cenário 4b: enquanto a 2 está fora, o crédito não foi aplicado e o débito está reservado (a decisão COMMIT só existe no disco da 2) | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 900.0, 'reservado': 15.0, 'disponivel': 885.0, 'vetorAtual': [114, 128, 268], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1100.0, 'reservado': 0.0, 'disponivel': 1100.0, 'vetorAtual': [112, 131, 273], 'dono': 'ana'} |
| 33 | cenário 4b: com a 2 de volta, ela entrega o COMMIT gravado (a transferência se completa) e o cliente, repetindo a chave, descobre o resultado real: 200 COMMIT, uma única vez | OK | 200 {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'resultado': 'COMMIT', 'motivos': [], 'codigos': [], 'pendentesDeConfirmacao': [], 'coordenador': 2, 'vetorDeci; conta 1 1100.0 -> 1115.0 |
| 34 | cenário 4b: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 885.0/1115.0, pendentes [] |
| 35 | participante-antes-de-aplicar: a 1 caiu com o COMMIT em mãos, sem aplicar; reiniciou e o crédito foi aplicado uma vez | OK | 200 pendentes=[1]; conta 1 1115.0 -> 1135.0 |
| 36 | participante-antes-de-aplicar: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0, pendentes [] |
| 37 | cenário 5: a líder 2 caiu antes de decidir e NÃO voltou (restart desligado para o cenário) | OK | 503 |
| 38 | cenário 5: as agências participantes (0 e 1) registram 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR; a conta 0 tem reservado > 0 e disponivel < saldo | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 60.0, 'disponivel': 805.0, 'vetorAtual': [139, 170, 310], 'dono': 'ana'} |
| 39 | cenário 5: um saque que precisaria do dinheiro reservado é recusado (422), com a mensagem dizendo que há valor reservado | OK | {"detail":"Saldo disponível insuficiente: R$ 805,00 disponíveis; R$ 60,00 reservados por uma transferência em andamento."} |
| 40 | 9.2-2: durante o bloqueio, transacoes.py mostra a agência 2 fora do ar e as participações PREPARADO nas agências 0 e 1 | OK |  / === Agência 0 (http://127.0.0.1:4000) === /   [participante] 9debd96f  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2 /   [participante] b231e0ba  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [participante] 3f066e43  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador. /   [partici |
| 41 | cenário 5: depois de alguns segundos, continua preso (os participantes não decidem sozinhos) | OK |  |
| 42 | cenário 5: com a 2 de volta (aborto presumido), o bloqueio termina e a reserva é liberada | OK | {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [139, 170, 310], 'dono': 'ana'} |
| 43 | cenário 5: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 865.0/1135.0, pendentes [] |

## Observações e medições

- soma final 2000.0 (inicial 2000.0); contas {'id': 0, 'nomeAluno': 'Ana', 'saldo': 865.0, 'reservado': 0.0, 'disponivel': 865.0, 'vetorAtual': [139, 170, 310], 'dono': 'ana'} {'id': 1, 'nomeAluno': 'Ana', 'saldo': 1135.0, 'reservado': 0.0, 'disponivel': 1135.0, 'vetorAtual': [139, 175, 317], 'dono': 'ana'}

## transacoes.py depois de uma transferência bem-sucedida (9.2-1)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 9debd96f  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [participante] 9debd96f  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  9debd96f  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
```

## Log do cenário 1 (repetição 1)

```
agencia-2-1 | [Vetor [6, 8, 16]] 2PC_INICIO {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'idOrigem': 0, 'idDestino': 1, 'valor': 50.0}
agencia-2-1 | [Vetor [6, 8, 17]] 2PC_PREPARAR_ENVIADO {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0}}
agencia-2-1 | [Vetor [6, 8, 18]] 2PC_PREPARAR_ENVIADO {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 50.0}}
agencia-2-1 | [Vetor [6, 8, 19]] 2PC_VOTO_TIMEOUT {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'agencia': 1}
agencia-0-1 | [Vetor [8, 8, 17]] 2PC_VOTO_SIM {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0, 'coordenador': 2}
agencia-2-1 | [Vetor [8, 8, 21]] 2PC_DECISAO_ABORT {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'idOrigem': 0, 'idDestino': 1, 'valor': 50.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [8, 8, 22]] 2PC_DECISAO_ENVIADA {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [8, 8, 23]] 2PC_DECISAO_ENVIADA {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-0-1 | [Vetor [10, 8, 22]] 2PC_ABORT_APLICADO {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 50.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-1-1 | INFO:     Application startup complete.
agencia-1-1 | [Vetor [10, 13, 30]] 2PC_LAPIDE_ABORT {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'coordenador': 2}
agencia-2-1 | [Vetor [10, 13, 32]] 2PC_CONCLUIDA {'txId': 'b231e0ba-6cb5-4788-a492-2715a7c4609b', 'decisao': 'ABORT'}
```

## Log do cenário 2 (repetição 1)

```
agencia-2-1 | [Vetor [23, 26, 74]] 2PC_INICIO {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0}
agencia-2-1 | [Vetor [23, 26, 75]] 2PC_PREPARAR_ENVIADO {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0}}
agencia-2-1 | [Vetor [23, 26, 76]] 2PC_PREPARAR_ENVIADO {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0}}
agencia-1-1 | [Vetor [23, 30, 76]] 2PC_VOTO_SIM {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [Vetor [27, 26, 75]] 2PC_VOTO_SIM {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
agencia-2-1 | [Vetor [23, 30, 78]] 2PC_VOTO_TIMEOUT {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'agencia': 0}
agencia-2-1 | [Vetor [23, 30, 79]] 2PC_DECISAO_ABORT {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'idOrigem': 0, 'idDestino': 1, 'valor': 70.0, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [23, 30, 80]] 2PC_DECISAO_ENVIADA {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [23, 30, 81]] 2PC_DECISAO_ENVIADA {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [23, 32, 81]] 2PC_ABORT_APLICADO {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 1010.0, 'reservado': 0.0}
agencia-0-1 | INFO:     Application startup complete.
agencia-0-1 | [Vetor [29, 32, 83]] 2PC_ABORT_APLICADO {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [29, 32, 85]] 2PC_CONCLUIDA {'txId': '416faecb-368f-4677-863a-f1a270fec275', 'decisao': 'ABORT'}
```

## Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [61, 73, 169]] 2PC_INICIO {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [61, 73, 170]] 2PC_PREPARAR_ENVIADO {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [61, 73, 171]] 2PC_PREPARAR_ENVIADO {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-0-1 | [Vetor [66, 73, 170]] 2PC_VOTO_SIM {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-1-1 | [Vetor [61, 78, 171]] 2PC_VOTO_SIM {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [61, 73, 172]] 2PC_ABORTO_PRESUMIDO {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.4:52416 - "GET /2pc/status/3d276892-e680-4a43-b213-06eaf1255b47 HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [68, 73, 172]] 2PC_ABORT_APLICADO {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 990.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [61, 73, 176]] 2PC_DECISAO_ENVIADA {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [61, 73, 177]] 2PC_DECISAO_ENVIADA {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [61, 81, 177]] 2PC_ABORT_APLICADO {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1010.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [68, 81, 180]] 2PC_CONCLUIDA {'txId': '3d276892-e680-4a43-b213-06eaf1255b47', 'decisao': 'ABORT'}
```

## Log do cenário 4 (repetição 1)

```
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | [Vetor [85, 100, 223]] 2PC_INICIO {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'idOrigem': 0, 'idDestino': 1, 'valor': 30.0}
agencia-2-1 | [Vetor [85, 100, 224]] 2PC_PREPARAR_ENVIADO {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0}}
agencia-2-1 | [Vetor [85, 100, 225]] 2PC_PREPARAR_ENVIADO {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0}}
agencia-0-1 | [Vetor [91, 100, 224]] 2PC_VOTO_SIM {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2}
agencia-1-1 | [Vetor [85, 104, 225]] 2PC_VOTO_SIM {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0, 'coordenador': 2}
agencia-2-1 | [Vetor [91, 104, 228]] 2PC_DECISAO_COMMIT {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'idOrigem': 0, 'idDestino': 1, 'valor': 30.0, 'decisao': 'COMMIT'}
agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.4:34794 - "GET /2pc/status/7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [97, 109, 228]] 2PC_COMMIT_APLICADO {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 960.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [91, 104, 232]] 2PC_DECISAO_ENVIADA {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [91, 104, 233]] 2PC_DECISAO_ENVIADA {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-1-1 | [Vetor [94, 112, 233]] 2PC_COMMIT_APLICADO {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 30.0, 'coordenador': 2, 'novoSaldo': 1040.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [97, 112, 236]] 2PC_CONCLUIDA {'txId': '7aa52ac3-19ac-5b38-ba7f-4a1bb0804a7c', 'decisao': 'COMMIT'}
```

## Log do cenário 4b

```
agencia-2-1 | [Vetor [114, 131, 283]] 2PC_INICIO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0}
agencia-2-1 | [Vetor [114, 131, 284]] 2PC_PREPARAR_ENVIADO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0}}
agencia-2-1 | [Vetor [114, 131, 285]] 2PC_PREPARAR_ENVIADO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0}}
agencia-0-1 | [Vetor [121, 136, 284]] 2PC_VOTO_SIM {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 2}
agencia-1-1 | [Vetor [114, 140, 285]] 2PC_VOTO_SIM {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 2}
agencia-2-1 | [Vetor [121, 140, 288]] 2PC_DECISAO_COMMIT {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0, 'decisao': 'COMMIT'}
agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-1-1 | [Vetor [114, 146, 285]] 2PC_INICIO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0}
agencia-1-1 | [Vetor [114, 147, 285]] 2PC_PREPARAR_ENVIADO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0}}
agencia-1-1 | [Vetor [114, 148, 285]] 2PC_PREPARAR_ENVIADO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0}}
agencia-1-1 | [Vetor [114, 150, 285]] 2PC_VOTO_NAO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 1, 'motivo': 'Transação ligada à coordenadora 2; recusada para a 1.', 'codigo': 'VINCULADA_A_OUTRO_COORDENADOR', 'semGravar': True}
agencia-0-1 | [Vetor [124, 147, 285]] 2PC_VOTO_NAO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 1, 'motivo': 'Transação ligada à coordenadora 2; recusada para a 1.', 'codigo': 'VINCULADA_A_OUTRO_COORDENADOR', 'semGravar': True}
agencia-1-1 | [Vetor [124, 153, 285]] 2PC_DELEGADA_A_OUTRA_COORDENADORA {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'coordenadora': 2}
agencia-1-1 | [Vetor [124, 154, 285]] 2PC_CONCLUIDA {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.2:60604 - "GET /2pc/status/6832a813-2fb4-5386-be42-d303f043041e HTTP/1.1" 200 OK
agencia-1-1 | [Vetor [124, 157, 291]] 2PC_COMMIT_APLICADO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 15.0, 'coordenador': 2, 'novoSaldo': 1115.0, 'reservado': 0.0}
agencia-1-1 | [Vetor [124, 158, 291]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'decisao': 'COMMIT', 'coordenador': 2}
agencia-2-1 | INFO:     172.18.0.4:54262 - "GET /2pc/status/6832a813-2fb4-5386-be42-d303f043041e HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [127, 147, 291]] 2PC_COMMIT_APLICADO {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 15.0, 'coordenador': 2, 'novoSaldo': 885.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [128, 147, 291]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'decisao': 'COMMIT', 'coordenador': 2}
agencia-2-1 | [Vetor [121, 140, 292]] 2PC_DECISAO_ENVIADA {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [121, 140, 293]] 2PC_DECISAO_ENVIADA {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [127, 157, 296]] 2PC_CONCLUIDA {'txId': '6832a813-2fb4-5386-be42-d303f043041e', 'decisao': 'COMMIT'}
```

## Log do ponto participante-antes-de-aplicar

```
agencia-2-1 | [Vetor [132, 167, 304]] 2PC_INICIO {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0}
agencia-2-1 | [Vetor [132, 167, 305]] 2PC_PREPARAR_ENVIADO {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0}}
agencia-2-1 | [Vetor [132, 167, 306]] 2PC_PREPARAR_ENVIADO {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0}}
agencia-0-1 | [Vetor [137, 167, 305]] 2PC_VOTO_SIM {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0, 'coordenador': 2}
agencia-1-1 | [Vetor [132, 170, 306]] 2PC_VOTO_SIM {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0, 'coordenador': 2}
agencia-2-1 | [Vetor [137, 170, 309]] 2PC_DECISAO_COMMIT {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0, 'decisao': 'COMMIT'}
agencia-2-1 | [Vetor [137, 170, 310]] 2PC_DECISAO_ENVIADA {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1 | [Vetor [137, 170, 311]] 2PC_DECISAO_ENVIADA {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-0-1 | [Vetor [139, 170, 310]] 2PC_COMMIT_APLICADO {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 20.0, 'coordenador': 2, 'novoSaldo': 865.0, 'reservado': 0.0}
agencia-1-1 | [FALHA INJETADA] participante-antes-de-aplicar: derrubando a agência 1 agora
agencia-1-1 | INFO:     Application startup complete.
agencia-1-1 | [Vetor [139, 175, 317]] 2PC_COMMIT_APLICADO {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 20.0, 'coordenador': 2, 'novoSaldo': 1135.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [139, 175, 319]] 2PC_CONCLUIDA {'txId': '1f424ce5-f94f-4877-a7bc-632734e1dd28', 'decisao': 'COMMIT'}
```

## transacoes.py durante o bloqueio (9.2-2)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 9debd96f  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] b231e0ba  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 3f066e43  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 91f5b368  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 416faecb  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 93d511d5  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 27560316  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 3d276892  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8d496adc  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 6e20318b  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 7aa52ac3  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 77674c24  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] b015680c  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 6832a813  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 1f424ce5  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 24ec8adf  DEBITO conta 0 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 1 (http://127.0.0.1:4001) ===
  [repassada]    6832a813  0 -> 1 valor 15.00  coordenada pela agência 2 (só ela decide o resultado)
  [participante] 9debd96f  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] b231e0ba  (lápide: ABORT recebido sem ter votado)
  [participante] 3f066e43  (lápide: ABORT recebido sem ter votado)
  [participante] 91f5b368  (lápide: ABORT recebido sem ter votado)
  [participante] 416faecb  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 93d511d5  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 27560316  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 3d276892  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8d496adc  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 6e20318b  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 7aa52ac3  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 77674c24  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] b015680c  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 6832a813  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 1f424ce5  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 24ec8adf  CREDITO conta 1 valor 60.00  estado=PREPARADO  coordenador=2

=== Agência 2 (http://127.0.0.1:4002) ===
  fora do ar
```

## Log do cenário 5 (bloqueio)

```
agencia-2-1 | [Vetor [139, 177, 327]] 2PC_INICIO {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'idOrigem': 0, 'idDestino': 1, 'valor': 60.0}
agencia-2-1 | [Vetor [139, 177, 328]] 2PC_PREPARAR_ENVIADO {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0}}
agencia-2-1 | [Vetor [139, 177, 329]] 2PC_PREPARAR_ENVIADO {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0}}
agencia-0-1 | [Vetor [144, 177, 328]] 2PC_VOTO_SIM {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0, 'coordenador': 2}
agencia-1-1 | [Vetor [139, 181, 329]] 2PC_VOTO_SIM {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-1-1 | [Vetor [147, 187, 329]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'coordenador': 2, 'resposta': 'sem resposta'}
agencia-0-1 | [Vetor [149, 186, 329]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'coordenador': 2, 'resposta': 'sem resposta'}
agencia-2-1 | [Vetor [139, 177, 330]] 2PC_ABORTO_PRESUMIDO {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'idOrigem': 0, 'idDestino': 1, 'valor': 60.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.2:51198 - "GET /2pc/status/24ec8adf-070f-4b4a-b58e-f967b46aa031 HTTP/1.1" 200 OK
agencia-1-1 | [Vetor [147, 190, 333]] 2PC_ABORT_APLICADO {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 60.0, 'coordenador': 2, 'novoSaldo': 1135.0, 'reservado': 0.0}
agencia-1-1 | [Vetor [147, 191, 333]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'decisao': 'ABORT', 'coordenador': 2}
agencia-2-1 | INFO:     172.18.0.4:37620 - "GET /2pc/status/24ec8adf-070f-4b4a-b58e-f967b46aa031 HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [152, 186, 333]] 2PC_ABORT_APLICADO {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 60.0, 'coordenador': 2, 'novoSaldo': 865.0, 'reservado': 0.0}
agencia-0-1 | [Vetor [153, 186, 333]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'decisao': 'ABORT', 'coordenador': 2}
agencia-2-1 | [Vetor [139, 177, 334]] 2PC_DECISAO_ENVIADA {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [139, 177, 335]] 2PC_DECISAO_ENVIADA {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [152, 190, 338]] 2PC_CONCLUIDA {'txId': '24ec8adf-070f-4b4a-b58e-f967b46aa031', 'decisao': 'ABORT'}
```

## transacoes.py no fim

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 9debd96f  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] b231e0ba  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 3f066e43  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 91f5b368  DEBITO conta 0 valor 50.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 416faecb  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 93d511d5  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 27560316  DEBITO conta 0 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 3d276892  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8d496adc  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 6e20318b  DEBITO conta 0 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 7aa52ac3  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 77674c24  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] b015680c  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 6832a813  DEBITO conta 0 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 1f424ce5  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 24ec8adf  DEBITO conta 0 valor 60.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 1 (http://127.0.0.1:4001) ===
  [repassada]    6832a813  0 -> 1 valor 15.00  coordenada pela agência 2 (só ela decide o resultado)
  [participante] 9debd96f  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] b231e0ba  (lápide: ABORT recebido sem ter votado)
  [participante] 3f066e43  (lápide: ABORT recebido sem ter votado)
  [participante] 91f5b368  (lápide: ABORT recebido sem ter votado)
  [participante] 416faecb  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 93d511d5  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 27560316  CREDITO conta 1 valor 70.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 3d276892  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 8d496adc  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 6e20318b  CREDITO conta 1 valor 40.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.
  [participante] 7aa52ac3  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 77674c24  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] b015680c  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] 6832a813  CREDITO conta 1 valor 15.00  estado=COMMITADO  coordenador=2
  [participante] 1f424ce5  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 24ec8adf  CREDITO conta 1 valor 60.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  9debd96f  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  b231e0ba  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  3f066e43  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  91f5b368  0 -> 1 valor 50.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=SIM  crédito@ag1=sem resposta
  [coordenador]  416faecb  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  93d511d5  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  27560316  0 -> 1 valor 70.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=sem resposta  crédito@ag1=SIM
  [coordenador]  3d276892  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  8d496adc  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  6e20318b  0 -> 1 valor 40.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
  [coordenador]  7aa52ac3  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  77674c24  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  b015680c  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  6832a813  0 -> 1 valor 15.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  1f424ce5  0 -> 1 valor 20.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  24ec8adf  0 -> 1 valor 60.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=não registrado  crédito@ag1=não registrado
```
