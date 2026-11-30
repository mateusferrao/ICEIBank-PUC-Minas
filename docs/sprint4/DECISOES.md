# Decisões do Sprint 4

Este arquivo registra as decisões tomadas, quem as tomou e por quê.

- **S4-D**: decisões do aluno, respondidas por perguntas em 30/11/2026.
- **T**: regras técnicas que vieram da revisão crítica independente do desenho (um subagente leu o código e o plano).

O roteiro integral está em `ROTEIRO.md`; o checklist está em `REQUISITOS.md`.

## Decisões do aluno

| # | Tema | Decisão |
|---|---|---|
| S4-D1 | LocalStack | O aluno criou a conta e entregou o token. Ele fica **só** no `.env`, que é ignorado pelo git; nunca vai para commit, docs, relatório, print ou vídeo. Os hosts do LocalStack foram liberados num ambiente próprio da sessão ("iceibank-puc-minas"). A Parte F roda de verdade aqui. |
| S4-D2 | Docker | Rodar o Docker de verdade neste container; se não funcionasse, parar e perguntar. Funcionou: veja `AMBIENTE.md`. |
| S4-D3 | Funcionalidade adicional | **Padrão outbox** para o evento do comprovante. A decisão do 2PC e o evento são gravados no mesmo `salvar()`, e um publicador em segundo plano reenvia até o SNS aceitar. Tem commit próprio. |
| S4-D4 | Rotas internas | O `x-token-interno` (segredo compartilhado, `TOKEN_INTERNO`) **substitui** o JWT de serviço (`tipo=svc`) do Sprint 3 em todas as rotas internas, tanto do Bully quanto do 2PC. Continuam como estavam: `GET /bully/lider` público e `POST /bully/renunciar` com JWT de operador. |
| S4-D5 | RabbitMQ | Sai do runtime: a transferência entre agências passa a ser só por 2PC. O consumer de crédito, a DLQ e o `aio-pika` são removidos. O código do Sprint 2 fica no histórico do git (commit a195975). `ver_filas.py` e `demo-sprint2.ps1` ficam marcados como do Sprint 2. |
| S4-D6 | Mesma agência | **Toda** transferência passa pelo 2PC, inclusive entre contas da mesma agência. A agência participa duas vezes, com chave `txId:tipo`. |
| S4-D7 | 2ª Lambda | `consultar-comprovante` em **Python** (python3.12, boto3 do próprio runtime). |
| S4-D8 | Saque | Um saque acima do **disponível** (saldo menos reservado) responde **422**; antes respondia 400. É uma mudança de contrato: app, frontend e testes foram ajustados. |
| S4-D9 | App e frontend | **Só compatibilidade**: mostrar os motivos do ABORT e a mensagem do 503, usar um timeout maior na transferência, mostrar o txId e tirar os textos sobre RabbitMQ. |
| S4-D10 | Renúncia com 2PC aberto | Recusar com 409. A abrangência foi refinada na S4-D13. |
| S4-D11 | Evidências | 13 prints reais (Linux, Docker, `Get-Date` visível), rotulados como no Sprint 3. Também um vídeo real com legendas e um roteiro de falas. |
| S4-D12 | Saque sincronizado bloqueado por reserva | Na rota `/sincronizar`, um SAQUE com saldo suficiente mas acima do disponível responde **409 `SALDO_RESERVADO`**: o app mantém a pendência e tenta de novo. O saque online continua com 422. |
| S4-D13 | Renúncia (refinada) | A renúncia só é bloqueada (409) enquanto houver uma coordenação **PREPARANDO**. Uma decisão já gravada continua sendo reentregue pela agência que coordenou, seja ela líder ou não. |

## Desvios inevitáveis em relação ao código de referência

O roteiro dá código em Node. Aqui o backend é Python/FastAPI, seção 2.2.

- **Modelo de conta.** Continua o dos Sprints 1 a 3:
  - o cliente escolhe o `id` (`id % 3` define a agência);
  - os campos são `nomeAluno` e `dono`;
  - o valor é em centavos internamente e em reais na API;
  - JWT e regra de posse.

  O roteiro usa `titular` e `proximoId()`, mas avisa na seção 4.1 que o JWT continua onde está. Por isso os comandos da tarefa 5.9 (sem `Authorization`) são executados no E2E **com** o Bearer e o corpo deste projeto (`id`, `nomeAluno`, `saldoInicial`). Cada adaptação fica registrada no relatório da fase.
- **Nomes.** `transacoes.js` vira `agencia/transacoes.py`; o print mantém o nome `transacoes-js.png`, conforme a seção 9.3.
- **Relógio vetorial.** O roteiro diz que ele "reinicia em zero" (seção 2, Pergunta A3). Aqui ele já era restaurado do log de eventos desde o Sprint 2 e agora também é restaurado do estado durável (regra T3). A Pergunta A3 é respondida com base nisso.
- **Bully, seção 6.4** ("COORDENADOR de ID menor é recusado"). Já foi implementado no Sprint 3 (`bully.receber_coordenador`). Fica conferido por teste e não é reescrito.

## Regras técnicas da revisão independente do desenho

1. **Vínculo com o coordenador.** O participante grava o id do coordenador.
   - Um `preparar` da mesma transação vindo de **outro** coordenador recebe NAO, com motivo `VINCULADA_A_OUTRO_COORDENADOR`. Uma decisão de outro coordenador é ignorada.
   - O participante em dúvida pergunta **ao coordenador gravado**, nunca à líder atual.
   - Isso impede que uma troca de líder no meio da transação produza duas decisões para o mesmo txId.
2. **Chave de idempotência em erro incerto.**
   - `503 SEM_LIDER`: nada começou, então a chave pode ser descartada.
   - `503 RESULTADO_INCERTO`: o pedido saiu e não houve resposta. Antes de responder, a agência consulta `/2pc/status` por ~2 s.
   - O app guarda a chave em `RESULTADO_INCERTO` e em `409 EM_ANDAMENTO`.
   - Orçamento de tempo: voto (2 s) < encaminhamento (~8 s) < timeout do app (~10 s).
3. **Relógio restaurado também do estado.** Isso vale para os vetores das contas e dos registros 2PC, e não só do log. Assim o relógio não regride se o processo cair entre `salvar()` e `registrar()`.
4. **JSON.** Ao carregar, as chaves inteiras voltam a ser `int`. As impressões de idempotência são gravadas e comparadas como listas.
5. **Impressão do txId.** O `txId` é derivado da `Idempotency-Key`. O registro guarda a impressão `(usuario, idOrigem, idDestino, centavos)`; a mesma chave com outro corpo dá 422.
6. **Lápide.** Um ABORT de uma transação desconhecida grava uma participação ABORTADA. Assim, um `preparar` que chegue atrasado vota NAO e não reserva.
7. **`contaOrigem` atualizada.** Antes de responder, a agência de entrada aplica à sua participação local a decisão já conhecida, para não devolver saldo ou vetor velhos.
8. **Falha de `salvar()` é fatal** (`os._exit(1)`). Cada handler faz **um** `salvar()` depois da mudança de saldo **e** do registro de idempotência, sem `await` entre os dois.
9. **Testes de várias agências num único event loop** (`RoteadorAsgi`). O cliente HTTP do 2PC é injetável. Sem o Bully, a própria agência coordena.
10. **Diretório de dados.** `diretorio_dados()` é lido na hora da chamada e compartilhado por log, estado, falhas e scripts. As fixtures mudam no mesmo commit.
11. **Falhas.**
    - A queda é injetável: nos testes ela lança uma exceção de sentinela; em produção chama `os._exit(1)`.
    - O marcador e o arquivo temporário levam a agência no nome.
    - `PYTHONUNBUFFERED=1`.
12. **Troca do JWT svc.** As rotas e os testes do Bully passam a esperar 401 quando o token está ausente ou errado. A checagem 403 "token de outra agência" deixa de existir; a perda é explicada na Pergunta A4.
13. **Remoção do RabbitMQ.** Os dependentes ocultos (fakes, imports nos testes do Bully, Dockerfile, compose, E2E e textos do app) são atualizados na mesma fase.
14. **400 vira 422.** As asserções antigas (testes, E2E, app) são atualizadas na mesma fase da mudança. "Origem igual ao destino" continua 400, validado antes do 2PC.
15. **Entrada por qualquer agência**, como no roteiro.
    - Origem local: a entrada confere posse e existência (404/403 como hoje).
    - Origem remota: quem confere é o participante da origem; os motivos `ACESSO_NEGADO` e `CONTA_INEXISTENTE` viram 403 e 404.
16. **Reserva e vetor.**
    - Reservar ou liberar **não** muda o vetor da conta; só o COMMIT muda.
    - Na transferência via `/sincronizar`, a conferência do vetor também é feita de forma atômica no `preparar` da origem (`vetorEsperado`), e um NAO por vetor diferente vira 409.
17. **Renúncia** (S4-D13).
    - Ela confere de novo, depois do `await`, se ainda há coordenação PREPARANDO.
    - `/2pc/coordenar` recusa quando a agência não é a líder ou está em renúncia.
18. **Nuvem.**
    - boto3 roda em `asyncio.to_thread`, com timeouts de 2 s e sem retry do SDK.
    - Sem `SNS_TOPIC_ARN`, a publicação fica desligada.
    - O lugar do outbox no registro da decisão já nasce na Fase 3.
19. **Logs dos volumes.** Para `mesclar_logs` e `historico_lideranca`, os logs são coletados com `docker compose cp`. `ler_eventos` tolera uma última linha truncada.
20. **Latência.** O coordenador responde depois de gravar a decisão e fazer **uma** tentativa curta de entrega; a reentrega periódica faz o resto.
21. **Eventos do 2PC** levam `idOrigem`, `idDestino` e `idConta`, para aparecerem no extrato. As mensagens levam `vetorEnvio`.
22. **O caminho antigo de transferência**, que existe enquanto as Fases 1 e 2 estão em andamento, também chama `salvar()`.
23. **`recuperar()`** é síncrono no lifespan. As entregas e o resolvedor rodam em segundo plano, com retry.

## Ambiente de validação (não faz parte da entrega)

O container onde a IA valida tem um proxy TLS. Para o Docker funcionar aqui, há três ajustes **só deste ambiente**; o `Dockerfile` e o `docker-compose.yml` do aluno não mudam. Detalhes em `AMBIENTE.md`.

- Uma imagem base `python:3.11-slim` local que confia na CA do proxy.
- Um encaminhador (`socat`) do bridge do Docker para o proxy.
- Um arquivo override de compose em `e2e/`.
