# Preparação para a defesa - Sprint 4

Muito deste sprint foi feito com apoio de IA (veja a declaração no `RESPOSTAS.md`). Este roteiro existe para você conseguir **explicar e mudar** cada parte sozinho. Para cada tema há:
- o arquivo onde ele está;
- o que dizer;
- exercícios práticos.

Faça os exercícios de verdade: é o tipo de coisa que pedem numa defesa ("mostra onde está", "o que acontece se...").

**Antes de tudo:**
1. `Copy-Item .env.example .env` e defina o `TOKEN_INTERNO`.
2. `docker compose up --build -d`.
3. Carregue o token e faça o login:
   ```powershell
   $env:TOKEN_INTERNO = ((Get-Content .env | Where-Object { $_ -like 'TOKEN_INTERNO=*' }) -split '=', 2)[1]
   $h = @{ "x-token-interno" = $env:TOKEN_INTERNO }
   $auth = @{ Authorization = "Bearer $((Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}').token)" }
   ```

O `agencia\demo-sprint4.ps1` faz o sprint inteiro passo a passo, se você quiser ver tudo de uma vez.

---

## 1. Estado em disco e gravação atômica (Parte A)

**Onde:** `agencia/src/services/armazenamento.py` (`EstadoDuravel.salvar`, `carregar`), usado por todos os controllers.

**O que dizer:**
- **Um arquivo por agência:** `DATA_DIR/estado-agencia-N.json`. No container, `DATA_DIR=/dados`, que é o volume.
- **O conteúdo:** contas (com `reservado_centavos`), coordenações, participações, chaves de idempotência e outbox.
- **A gravação:** escreve num `.tmp`, faz `fsync`, troca o nome com `os.replace` (atômico) e faz `fsync` da pasta. Quem lê vê o arquivo antigo inteiro ou o novo inteiro.
- **Um `salvar()` por operação,** depois de mudar o saldo **e** de registrar a chave de idempotência. Não há `await` no meio: nada intercala.
- **Se o `salvar()` falhar, a agência cai de propósito** (`_cair`, `os._exit(1)`). Uma agência que acha que gravou, mas não gravou, é pior do que uma que reinicia.

**Exercícios:**
1. Crie a conta 0, rode `docker compose restart agencia-0` e consulte a conta de novo. Depois `docker compose exec agencia-0 cat /dados/estado-agencia-0.json`.
2. Mostre em `salvar()` as três linhas que fazem a troca atômica (`fsync`, `os.replace`, `fsync` da pasta).
3. Pergunta provável: *"e se cair no meio da escrita?"* O `.tmp` fica pela metade e é ignorado; o arquivo de verdade continua o antigo. É o teste `test_temporario_pela_metade_nao_estraga_o_estado`.

## 2. Containers e o token interno (Parte A)

**Onde:**
- `docker-compose.yml`: volumes `dados-0/1/2`, `restart: on-failure`, `TOKEN_INTERNO`;
- `agencia/Dockerfile`;
- `agencia/src/security.py`: `exigir_token_interno`, que compara com `hmac.compare_digest`.

**O que dizer:** as rotas `/bully/*` (menos o `GET /bully/lider`) e `/2pc/*` exigem o cabeçalho `x-token-interno` com o segredo do `.env`. Sem ele, a resposta é 401. A agência nem sobe sem `TOKEN_INTERNO`. Os limites (segredo único, sem identidade, HTTP puro) estão na Pergunta A4.

**Exercícios:**
1. `Invoke-RestMethod http://localhost:4000/2pc/transacoes` dá 401; com `-Headers $h`, dá 200.
2. Explique a diferença entre `docker compose down` e `down -v`: o `-v` apaga os volumes, e as contas somem.

## 3. O participante (Parte B)

**Onde:** `agencia/src/services/participante.py` (`preparar`, `decidir`, `resolver_em_duvida`).

**O que dizer:**
- **`preparar`:**
  - débito: confere a posse e o **disponível**, **reserva** o valor, **grava** e só então responde SIM;
  - crédito: confere se a conta existe;
  - o registro guarda o coordenador, na chave `txId:tipo`.
- **`decidir`:**
  - COMMIT transforma a reserva em débito, ou aplica o crédito; ABORT só libera a reserva;
  - é idempotente: só mexe no que ainda está PREPARADO;
  - um ABORT para uma transação que ele não conhece grava uma **lápide**, para que um "preparar" atrasado vote NAO.
- **Em dúvida** (votou SIM e a decisão não chega), ele **não** decide sozinho: pergunta ao coordenador **gravado** a cada 3 s (`/2pc/status`).

**Exercícios:**
1. A tarefa 6.5, com a agência 2 parada:
   ```powershell
   docker compose stop agencia-2
   Invoke-RestMethod -Uri "http://localhost:4000/2pc/preparar" -Method Post -ContentType "application/json" -Headers $h -Body '{"txId":"teste-1","operacao":{"tipo":"DEBITO","idConta":0,"valor":100},"coordenador":2}'
   Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Headers $auth
   ```
   Mostre o `reservado` e o `disponivel`. Mande o mesmo COMMIT duas vezes e mostre que o saldo caiu uma vez só.
2. Pergunta provável: *"por que gravar antes de responder SIM?"* Se respondesse antes e caísse, o coordenador decidiria COMMIT contando com uma promessa que ninguém lembra (Pergunta B1).

## 4. O coordenador (Parte C)

**Onde:** `agencia/src/services/coordenador.py` (`coordenar`, `_decidir`, `_entregar`, `reentregar_pendentes`, `recuperar`, `status_de`).

**O que dizer:**
- **Quem coordena:** a **líder do Bully**. Qualquer agência aceita o pedido e encaminha à líder (`transferencias_controller.executar`).
- **Fase 1:** grava PREPARANDO e pede os votos em paralelo; quem não responde em 2 s conta como NAO.
- **Decisão:** COMMIT só se todos votaram SIM. Ela é **gravada antes de ser comunicada** (`_decidir`), no mesmo `salvar()` do evento do comprovante (outbox).
- **Fase 2:** uma tentativa de entrega, e depois a reentrega a cada 3 s, até todos confirmarem.
- **Recuperação** (`recuperar`, no começo do lifespan): o que estava PREPARANDO vira **ABORT presumido**, e o que já estava decidido volta a ser entregue.
- **txId:** com `Idempotency-Key`, ele é `uuid5` da chave (`derivar_tx_id`). Repetir o pedido com a mesma chave é a mesma transação.

**Exercícios:**
1. Transfira 0 → 1 pela agência 0 (que não é a líder) e mostre no `docker compose logs agencia-2` a sequência `2PC_INICIO` → `2PC_VOTO_*` → `2PC_DECISAO_COMMIT` → `2PC_DECISAO_ENVIADA` → `2PC_CONCLUIDA`.
2. Transfira para a conta 99 e mostre o 422 com `CONTA_INEXISTENTE`, sem débito. Compare com o Sprint 2, em que o dinheiro sumia na DLQ.
3. Pergunta provável: *"por que presumir ABORT e não COMMIT?"* Ninguém recebeu COMMIT de uma transação sem decisão gravada; presumir COMMIT poderia forçar quem votou NAO (Pergunta C2).

## 5. Os cenários de falha (Parte D)

**Onde:**
- `agencia/src/services/falhas.py` (`falhar`, `marcador`);
- as chamadas `falhar(...)` em `participante.py` e `coordenador.py`.

**O que dizer:**
- `FALHA_2PC_N` derruba a agência N num ponto exato, com `os._exit(1)`, e o Docker a reinicia (`restart: on-failure`).
- Cada ponto dispara uma vez: ele grava um marcador no volume.
- O invariante que os testes conferem: a soma dos saldos não muda, e nenhuma reserva fica presa.

**Exercícios:**
1. Cenário 8.3:
   ```powershell
   $env:FALHA_2PC_2 = "coordenador-antes-de-decidir"
   docker compose up -d agencia-2
   docker compose exec agencia-2 sh -c "rm -f /dados/falha-*"
   ```
   Depois transfira e procure `2PC_ABORTO_PRESUMIDO` no log da 2.
2. Cenário 8.5 (bloqueio): `docker update --restart=no $(docker compose ps -q agencia-2)` antes da falha. Mostre `reservado > 0`, o saque recusado (422) e o `transacoes.py` com PREPARADO.
3. Pergunta provável: *"o bloqueio é falha de safety ou de liveness?"* Liveness: nada de errado acontece, só não há progresso (Pergunta D2).

## 6. O `transacoes.py` (Parte E)

**Onde:** `agencia/transacoes.py`, que lê `GET /2pc/transacoes` (`protocolo_controller.transacoes`).

**Exercício:** rode depois de uma transferência e durante o bloqueio. Explique cada estado: PREPARANDO / DECIDIDA / CONCLUIDA na coordenação, e PREPARADO / COMMITADO / ABORTADO / lápide na participação.

## 7. A nuvem local (Parte F)

**Onde:**
- `agencia/src/services/eventos_nuvem.py` (publicação no SNS);
- `serverless/gerar-comprovante/index.mjs` (a Lambda do roteiro);
- `serverless/consultar-comprovante/lambda_function.py` (a 2ª Lambda);
- `localstack/init.sh`.

**O que dizer:**
- **O caminho do comprovante:** decisão → SNS → SQS → `gerar-comprovante` → S3 + DynamoDB. A consulta: API Gateway → `consultar-comprovante`.
- **Fora do caminho crítico:** a publicação roda em segundo plano, com timeout de 2 s. Se a nuvem cair, a transferência conclui do mesmo jeito.
- **Idempotência:** `attribute_not_exists(txId)` no DynamoDB.
- **Falha parcial:** só a mensagem que falhou volta para a fila (`batchItemFailures`).

**Exercícios:**
1. Siga os passos do `README.md`, transfira e consulte o comprovante pela API.
2. Mostre no `index.mjs` a linha da idempotência e o `return { batchItemFailures }`.
3. Pergunta provável: *"por que o 2PC seria uma má ideia numa Lambda?"* Instância efêmera, sem disco durável, sem endereço fixo para os participantes perguntarem, e concorrência (Pergunta F4).

## 8. Funcionalidade adicional: outbox

**Onde:** `eventos_nuvem.py` (`drenar`, `_laco_outbox`, a conferência de inscrição em `_enviar`) e `coordenador._decidir`.

**O que dizer:** o evento do comprovante é gravado com a decisão, no mesmo `salvar()`. Um publicador reenvia cada evento pendente até o SNS aceitar, e só então o apaga. Por isso:
- **sobrevive a quedas** (está no disco);
- o **aborto presumido** também ganha comprovante;
- **não publica "para ninguém"** (confere se o tópico tem a fila inscrita).

Um evento pode sair duas vezes (a agência cai entre o SNS aceitar e apagar a entrada), e isso é inofensivo porque a Lambda é idempotente.

**Exercícios:**
1. `docker compose stop localstack`, transfira, e rode o `transacoes.py`: aparece `[outbox] 1 evento(s)`.
2. `docker compose start localstack` e o `init.sh`: o comprovante aparece sozinho.
3. Repita com `OUTBOX=0` no `.env` (e `docker compose up -d`): o comprovante se perde, como no roteiro.

## 9. Perguntas gerais prováveis

- *"Por que tirar o RabbitMQ?"* O 2PC substitui o caminho de crédito do Sprint 2, que era justamente o problema (S4-D5). O compose do roteiro também não tem RabbitMQ.
- *"Quem resolve as transações de uma líder que caiu?"* Ela mesma, quando volta. A nova líder não as adota: os participantes recusam (`VINCULADA_A_OUTRO_COORDENADOR`), e a resposta é 409 apontando a dona (Pergunta D4, cenário 4b).
- *"O cliente recebeu erro, mas a transferência aconteceu: e agora?"* Ele repete com a **mesma** `Idempotency-Key` e recebe o resultado real, sem transferir de novo. Sem chave, o 503 diz para **não** repetir (Pergunta D3).
- *"O que o relógio vetorial ajuda a ver no 2PC?"* Se a decisão é causalmente depois de um voto ou não. No cenário 2, o voto e o ABORT são concorrentes: o voto nunca chegou à coordenadora (Pergunta E2).
- *"O que é diferente na AWS real?"* Permissões. O LocalStack não aplica o IAM por padrão, e o papel da Lambda não tem nenhuma política (Pergunta F5).
