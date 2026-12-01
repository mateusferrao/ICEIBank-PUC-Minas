# E2E Sprint 4 - Fase 6: funcionalidade adicional (padrão outbox)

Execução real em 01/12/2026 10:34:56 até 10:37:47 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint4/AMBIENTE.md.

**Resultado: 21/21 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | agências e LocalStack no ar; Bully na líder 2 | OK |  |
| 2 | init.sh criou os recursos | OK |  |
| 3 | a agência diz ao subir que publica com outbox (OUTBOX=1 é o padrão) | OK | agencia-2-1  \| [Agência 2] nuvem: publicando as decisões em arn:aws:sns:us-east-1:000000000000:iceibank-transferencias-concluidas (com outbox: reenvia até o SNS aceitar) |
| 4 | caminho normal: a transferência gera o comprovante e o outbox fica vazio | OK | outbox: [] |
| 5 | com o LocalStack parado, as 3 transferências concluem normalmente (200, 200, 422 ABORT) e rápido | OK | [(200, 0.17), (200, 0.18), (422, 0.18)] |
| 6 | a 1ª tentativa de cada um falhou e o log da coordenadora diz que o evento ficou no outbox (NUVEM_PUBLICACAO_FALHOU com pendenteNoOutbox) | OK | [{'txId': '92a1e80f-fca9-4aff-9000-24c1fd742e38', 'erro': 'EndpointConnectionError', 'tentativa': 1, 'pendenteNoOutbox': True}, {'txId': '2e64f3fc-cd71-4283-a516-8b1e0039f242', 'erro': 'EndpointConnectionError', 'tentativa': 1, 'pendenteNoOutbox': True}, {'txId': 'ab00f81b-36cf-4931-8e58-9ff6e4d48e5 |
| 7 | os 3 eventos estão PENDENTE no outbox da coordenadora (2), gravados com a decisão | OK | [{'txId': '92a1e80f-fca9-4aff-9000-24c1fd742e38', 'estado': 'PENDENTE', 'tentativas': 1, 'evento': {'txId': '92a1e80f-fca9-4aff-9000-24c1fd742e38', 'resultado': 'COMMIT', 'idOrigem': 0, 'idDestino': 1, 'valor': 20.0, 'coordenador': 2, 'decididaEm': '2026-12-01T13:35:46.908Z'}}, {'txId': '2e64f3fc-cd |
| 8 | o transacoes.py mostra '[outbox] 3 evento(s) de comprovante pendente(s)' na agência 2 | OK | [outbox] 3 evento(s) de comprovante pendente(s): |
| 9 | LocalStack de volta, mas vazio (sem o init.sh, nem o tópico existe): os 3 continuam pendentes | OK | pendentes: 3 |
| 10 | com o tópico criado mas SEM a fila inscrita, o publicador não publica 'para ninguém': os 3 continuam pendentes (ele confere a inscrição antes de publicar) | OK | pendentes: 3; tentativas de cada um até agora: [8, 1, 1] |
| 11 | depois do init.sh, o publicador entrega os 3 eventos sozinho e o outbox zera (com 2 transferências novas feitas no meio da drenagem) | OK | pendentes: [] |
| 12 | o log da coordenadora registra NUVEM_EVENTO_PUBLICADO pelo outbox para os 3, com o número da tentativa | OK | [('92a1e80f', 10), ('2e64f3fc', 2), ('ab00f81b', 2)] |
| 13 | os 3 comprovantes existem (API 200): COMMIT, COMMIT e ABORT, sem ninguém repetir nada | OK | ['COMMIT', 'COMMIT', 'ABORT'] |
| 14 | a coordenadora caiu depois de GRAVAR a decisão e antes de publicar; ao voltar, o publicador do outbox publica e o comprovante COMMIT aparece (no modo do roteiro ele nunca seria gerado) | OK | 1ª resposta 200 (a 2 voltou dentro da espera da agência de entrada, como no cenário 4 da Parte D); reinícios 0->1; NUVEM_EVENTO_PUBLICADO pelo outbox depois do reinício: True; API 200 |
| 15 | com outbox: cenário 3 (1/1): a líder caiu depois dos votos SIM; o cliente recebeu 422 (422 com o código ABORTO_PRESUMIDO se a 2 voltou dentro da espera da agência de entrada, 503 se não); as agências 0 e 1 registraram 2PC_VOTO_SIM (ficaram em dúvida, com a reserva feita); a 2 reiniciou, recuperar() registrou 2PC_ABORTO_PRESUMIDO e as reservas foram liberadas | OK | resposta 422 {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'resultado': 'ABORT', 'motivos': ['A coordenadora caiu antes de decidir; reservado logo depois: 0.0; caminho na 0: 2PC_ABORT_APLICADO sem consulta própria: a decisão veio da resposta à agência de entrada (a 0, regra T7) ou da reentrega; o log anexo mostra qual |
| 16 | com outbox: cenário 3 (1/1): invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 922.0/1078.0, pendentes [] |
| 17 | o aborto presumido da recuperação (cenário 3) ganha comprovante ABORT: na Fase 5, sem o outbox, a API respondia 404 | OK | [200] |
| 18 | um comprovante por transferência feita desde que o LocalStack voltou (o reinício apagou o de antes), e cada evento foi publicado UMA vez (NUVEM_EVENTO_PUBLICADO no log da coordenadora) | OK | itens na tabela: 7; txIds: 7; publicações: 7; repetidos: [] |
| 19 | com OUTBOX=0, a agência diz que está no modo melhor esforço | OK |  |
| 20 | OUTBOX=0: com o LocalStack parado a transferência conclui, nada fica no outbox, e depois do init.sh o comprovante NÃO existe (404): o evento se perdeu, como na Fase 5 | OK | API 404 |
| 21 | fim da Fase 6: invariante (soma = 2000.0, nenhuma reserva presa e nenhuma transação em dúvida ou sem confirmar até 40 s depois de tudo voltar) | OK | soma 2000.0, reservas 0.0, contas 915.0/1085.0, pendentes [] |

## Observações e medições

- logo depois de o outbox zerar, a API respondia [200, 200, 200] para os 3 (a Lambda grava o comprovante alguns segundos depois de o SNS aceitar o evento).
- soma final 2000.0 (inicial 2000.0); pendentes 2PC []; outbox []

## transacoes.py com o LocalStack parado (o outbox da agência 2)

```

=== Agência 0 (http://127.0.0.1:4000) ===
  [participante] 65389b36  DEBITO conta 0 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 92a1e80f  DEBITO conta 0 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 2e64f3fc  DEBITO conta 0 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] ab00f81b  DEBITO conta 0 valor 5000.00  estado=ABORTADO  coordenador=2  motivo: Saldo insuficiente.

=== Agência 1 (http://127.0.0.1:4001) ===
  [participante] 65389b36  CREDITO conta 1 valor 10.00  estado=COMMITADO  coordenador=2
  [participante] 92a1e80f  CREDITO conta 1 valor 20.00  estado=COMMITADO  coordenador=2
  [participante] 2e64f3fc  CREDITO conta 1 valor 30.00  estado=COMMITADO  coordenador=2
  [participante] ab00f81b  CREDITO conta 1 valor 5000.00  estado=ABORTADO  coordenador=2  motivo: Decisão ABORT do coordenador.

=== Agência 2 (http://127.0.0.1:4002) ===
  [coordenador]  65389b36  0 -> 1 valor 10.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  92a1e80f  0 -> 1 valor 20.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  2e64f3fc  0 -> 1 valor 30.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM
  [coordenador]  ab00f81b  0 -> 1 valor 5000.00  estado=CONCLUIDA  decisao=ABORT  votos: débito@ag0=NAO (SALDO_INSUFICIENTE)  crédito@ag1=SIM
  [outbox] 3 evento(s) de comprovante pendente(s):
    92a1e80f  COMMIT  tentativas=1
    2e64f3fc  COMMIT  tentativas=1
    ab00f81b  ABORT  tentativas=1
```

## Log da coordenadora (agência 2): a decisão gravada, a queda e a publicação pelo outbox depois do reinício

```
agencia-2-1  | [Agência 2] nuvem: publicando as decisões em arn:aws:sns:us-east-1:000000000000:iceibank-transferencias-concluidas (com outbox: reenvia até o SNS aceitar)
agencia-2-1  | [Vetor [31, 33, 92]] 2PC_DECISAO_COMMIT {'txId': 'a4c44c15-7216-51ea-bd0c-c3436a98c129', 'idOrigem': 0, 'idDestino': 1, 'valor': 15.0, 'decisao': 'COMMIT'}
agencia-2-1  | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-2-1  | [Agência 2] nuvem: publicando as decisões em arn:aws:sns:us-east-1:000000000000:iceibank-transferencias-concluidas (com outbox: reenvia até o SNS aceitar)
agencia-2-1  | [Vetor [31, 33, 93]] 2PC_DECISAO_ENVIADA {'txId': 'a4c44c15-7216-51ea-bd0c-c3436a98c129', 'para': 0, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1  | [Vetor [31, 33, 94]] 2PC_DECISAO_ENVIADA {'txId': 'a4c44c15-7216-51ea-bd0c-c3436a98c129', 'para': 1, 'decisao': 'COMMIT', 'tentativa': 1}
agencia-2-1  | [Vetor [37, 40, 101]] NUVEM_EVENTO_PUBLICADO {'txId': 'a4c44c15-7216-51ea-bd0c-c3436a98c129', 'resultado': 'COMMIT', 'tentativa': 1, 'pelo': 'outbox'}
```

## com outbox: Log do cenário 3 (repetição 1)

```
agencia-2-1 | [Vetor [37, 40, 108]] 2PC_INICIO {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0}
agencia-2-1 | [Vetor [37, 40, 109]] 2PC_PREPARAR_ENVIADO {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'para': 0, 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0}}
agencia-2-1 | [Vetor [37, 40, 110]] 2PC_PREPARAR_ENVIADO {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'para': 1, 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0}}
agencia-1-1 | [Vetor [37, 45, 110]] 2PC_VOTO_SIM {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2}
agencia-0-1 | [Vetor [42, 40, 109]] 2PC_VOTO_SIM {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [37, 40, 111]] 2PC_ABORTO_PRESUMIDO {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'idOrigem': 0, 'idDestino': 1, 'valor': 40.0, 'decisao': 'ABORT'}
agencia-2-1 | INFO:     Application startup complete.
agencia-2-1 | [Vetor [37, 40, 112]] 2PC_DECISAO_ENVIADA {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'para': 0, 'decisao': 'ABORT', 'tentativa': 1}
agencia-2-1 | [Vetor [37, 40, 113]] 2PC_DECISAO_ENVIADA {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'para': 1, 'decisao': 'ABORT', 'tentativa': 1}
agencia-0-1 | [Vetor [44, 40, 112]] 2PC_ABORT_APLICADO {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'tipo': 'DEBITO', 'idConta': 0, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 922.0, 'reservado': 0.0}
agencia-1-1 | [Vetor [37, 47, 113]] 2PC_ABORT_APLICADO {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'tipo': 'CREDITO', 'idConta': 1, 'valor': 40.0, 'coordenador': 2, 'novoSaldo': 1078.0, 'reservado': 0.0}
agencia-2-1 | [Vetor [44, 47, 116]] 2PC_CONCLUIDA {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'decisao': 'ABORT'}
agencia-2-1 | INFO:     172.18.0.3:57350 - "GET /2pc/status/3833311f-643f-4d88-b44f-b88270aaaf43 HTTP/1.1" 200 OK
agencia-2-1 | [Vetor [44, 47, 120]] NUVEM_EVENTO_PUBLICADO {'txId': '3833311f-643f-4d88-b44f-b88270aaaf43', 'resultado': 'ABORT', 'tentativa': 1, 'pelo': 'outbox'}
```
