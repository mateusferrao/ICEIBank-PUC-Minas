# E2E Sprint 4 - Fase 6: funcionalidade adicional (padrão outbox)

Execução real em 01/12/2026 09:17:35 até 09:20:22 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 20/20 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | agências e LocalStack no ar; Bully na líder 2 | OK |  |
| 2 | init.sh criou os recursos | OK |  |
| 3 | a agência diz ao subir que publica com outbox (OUTBOX=1 é o padrão) | OK | agencia-2-1  \| [Agência 2] nuvem: publicando as decisões em arn:aws:sns:us-east-1:000000000000:iceibank-transferencias-concluidas (com outbox: reenvia até o SNS aceitar) |
| 4 | caminho normal: a transferência gera o comprovante e o outbox fica vazio | OK | outbox: [] |
| 5 | com o LocalStack parado, as 3 transferências concluem normalmente (200, 200, 422 ABORT) e rápido | OK | [(200, 0.22), (200, 0.17), (422, 0.17)] |
| 6 | os 3 eventos estão PENDENTE no outbox da coordenadora (2), gravados com a decisão | OK | [{'txId': '17479922-5cf0-46ca-bb7c-054add2c43c9', 'estado': 'PENDENTE', 'tentativas': 1, 'evento': {'txId': '17479922-5cf0-46ca-bb7c-054add2c43c9', 'resultado': 'COMMIT', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0, 'coordenador': 2, 'decididaEm': '2026-12-01T12:18:22.841Z'}}, {'txId': '14a33992-1c |
| 7 | o transacoes.py mostra '[outbox] 3 evento(s) de comprovante pendente(s)' na agência 2 | OK | [outbox] 3 evento(s) de comprovante pendente(s): |
| 8 | LocalStack de volta, mas vazio (sem o init.sh, nem o tópico existe): os 3 continuam pendentes | OK | pendentes: 3 |
| 9 | com o tópico criado mas SEM a fila inscrita, o publicador não publica 'para ninguém': os 3 continuam pendentes (ele confere a inscrição antes de publicar) | OK | pendentes: 3; tentativas (gravadas na 1ª e a cada 20): [9, 9, 9] |
| 10 | depois do init.sh, o publicador entrega os 3 eventos sozinho e o outbox zera | OK | pendentes: [] |
| 11 | o log da coordenadora registra NUVEM_EVENTO_PUBLICADO pelo outbox para os 3, com o número da tentativa | OK | [('17479922', 10), ('14a33992', 10), ('e784695c', 10)] |
| 12 | os 3 comprovantes existem (API 200): COMMIT, COMMIT e ABORT, sem ninguém repetir nada | OK | ['COMMIT', 'COMMIT', 'ABORT'] |
| 13 | a coordenadora caiu depois de GRAVAR a decisão e antes de publicar; ao voltar, o publicador do outbox publica e o comprovante COMMIT aparece (no modo do roteiro ele nunca seria gerado) | OK | 1ª resposta 200; reinícios 0->1; API 200 |
| 14 | com outbox: cenário 3 (1/1): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 15 | com outbox: cenário 3 (1/1): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 925.0/1075.0, pendentes [] |
| 16 | o aborto presumido da recuperação (cenário 3) ganha comprovante ABORT: na Fase 5, sem o outbox, a API respondia 404 | OK | [200] |
| 17 | um comprovante por transferência feita desde que o LocalStack voltou (o reinício apagou o de antes), e cada evento foi publicado UMA vez (NUVEM_EVENTO_PUBLICADO no log da coordenadora) | OK | itens na tabela: 5; txIds: 5; publicações: 5; repetidos: [] |
| 18 | com OUTBOX=0, a agência diz que está no modo melhor esforço | OK |  |
| 19 | OUTBOX=0: com o LocalStack parado a transferência conclui, nada fica no outbox, e depois do init.sh o comprovante NÃO existe (404): o evento se perdeu, como na Fase 5 | OK | API 404 |
| 20 | fim da Fase 6: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 918.0/1082.0, pendentes [] |

## Observações e medições

- logo depois do outbox zerar, a API respondia [200, 200, 200]: a Lambda leva alguns segundos para gravar o comprovante.
- soma final 2000.0 (inicial 2000.0); pendentes 2PC []; outbox []

## transacoes.py com o LocalStack parado (o outbox da agência 2)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] d7407f40  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 17479922  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 14a33992  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] e784695c  DEBITO conta 0 valor 5000.00  estado=ABORTADO  coordenador=2  motivo: Saldo insuficiente.

=== Agência 1 (http://127.0.0.1:4001) ===
  [participante] d7407f40  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 17479922  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 14a33992  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] e784695c  CREDITO conta 1 valor 5000.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  d7407f40  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  17479922  0 -> 1 valor 20.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  14a33992  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  e784695c  0 -> 1 valor 5000.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=NAO (SALDO_INSUFICIENTE)  crédito@ag1=SIM
  [outbox] 3 evento(s) de comprovante pendente(s):
    17479922  COMMIT  tentativas=1
    14a33992  COMMIT  tentativas=1
    e784695c  ABORT  tentativas=1
```

## com outbox: Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [35, 42, 85]] 2PC_INICIO {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [35, 42, 86]] 2PC_PREPARAR_ENVIADO {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [35, 42, 87]] 2PC_PREPARAR_ENVIADO {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-1-1 | [Vetor [35, 45, 87]] 2PC_VOTO_SIM {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-0-1 | [Vetor [39, 42, 86]] 2PC_VOTO_SIM {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [35, 42, 88]] 2PC_ABORTO_PRESUMIDO {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | INFO:     172.18.0.2:46088 - "GET /2pc/status/7c5a40a0-f57f-4558-9d4f-8de0435c0298 HTTP/1.1" 200 OK
agencia-0-1 | [Vetor [41, 42, 88]] 2PC_ABORT_APLICADO {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 925.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [35, 42, 92]] 2PC_DECISAO_ENVIADA {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [35, 42, 93]] 2PC_DECISAO_ENVIADA {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-1-1 | [Vetor [35, 48, 93]] 2PC_ABORT_APLICADO {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1075.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [41, 48, 96]] 2PC_CONCLUIDA {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [41, 48, 97]] NUVEM_EVENTO_PUBLICADO {'txId': '7c5a40a0-f57f-4558-9d4f-8de0435c0298', 'resultado': 'ABORT', 'tentativa': 1, 'pelo': 'outbox'}
```
