# RESPOSTAS - ICEIBank (Sprints 1, 2, 3 e 4)

O ICEIBank é um banco dividido em 3 agências. O mesmo código roda três vezes, cada
processo com um `AGENCIA_ID` diferente. Cada agência é dona de uma parte das contas e
registra tudo com um relógio vetorial. Desde o Sprint 3, as agências elegem uma líder
entre si (Bully) e há um app Flutter que funciona offline. No Sprint 4, as agências
guardam o estado em disco, rodam em containers Docker, e toda transferência é um 2PC
coordenado pela líder (o RabbitMQ dos Sprints 2 e 3 saiu). A coordenadora publica cada
decisão numa nuvem local (LocalStack), onde funções serverless geram e consultam
comprovantes. Também tem autenticação por JWT, um frontend web e, como
funcionalidades adicionais, idempotência de transferências (Sprint 1), uma
dead-letter queue (Sprint 2), a renúncia da líder (Sprint 3) e o padrão outbox para os
comprovantes (Sprint 4).

Escolhi Python com FastAPI, e vou manter essa linguagem da Sprint 1 até a 4. O
dinheiro é guardado em centavos (inteiro) por dentro e mostrado em reais na API,
para não ter erro de arredondamento.

Este arquivo tem quatro partes: a **Sprint 4** logo abaixo (2PC, containers e nuvem
local), depois a **Sprint 3** (Bully, app Flutter e offline-first), a **Sprint 2**
(mensageria e relógio vetorial) e a **Sprint 1** mais embaixo. As partes antigas
continuam como foram entregues e descrevem o sistema daquela época (por exemplo, o
RabbitMQ, que saiu no Sprint 4).

## Declaração de uso de IA

**Sprint 4.** Usei o Claude (Anthropic), pelo Claude Code, em todo o Sprint 4:
- no planejamento, por perguntas (as minhas decisões estão em `docs/sprint4/DECISOES.md`, S4-D1 a S4-D13);
- no código do backend (estado em disco, token interno, participante e coordenador do 2PC, falhas injetáveis, `transacoes.py`, publicação no SNS e outbox), nas duas Lambdas, no `init.sh`, no Docker e nos ajustes de compatibilidade do app e do frontend;
- nos testes unitários e nos testes de ponta a ponta, que rodaram com as 3 agências e o LocalStack em containers de verdade;
- nos textos deste arquivo e de `docs/sprint4/`;
- nos **prints e no vídeo** de `evidencias/sprint4/`. Eles foram gerados automaticamente, com o sistema rodando de verdade, num container Linux com Docker e PowerShell 7. `evidencias/sprint4/README.md` diz como cada um foi feito.

A cada fase, duas revisões independentes (outras instâncias do modelo, uma com foco em produto e outra técnica) e os testes de ponta a ponta acharam problemas. Eles foram corrigidos, e o que ficou de fora está registrado em `docs/sprint4/DECISOES.md`. Exemplos de problemas achados e corrigidos:
- um 503 que mandava repetir uma transferência sem chave;
- um relógio vetorial que perdia a causalidade;
- uma publicação dupla no outbox.

No fim, três auditorias independentes revisaram o repositório inteiro: requisitos, qualidade e bugs. Elas acharam 8 bugs, entre eles um aborto presumido que contradizia um COMMIT, e todos foram corrigidos com teste ([`fase8-auditoria.md`](docs/sprint4/e2e/fase8-auditoria.md)).

**Autoria dos commits.** Os commits do Sprint 4 foram feitos pelo Claude Code, por isso o autor no Git é "Claude". Cada commit traz a linha `Co-Authored-By` e o link da sessão. As decisões são minhas, e o código foi revisado por mim.

Eu li e revisei o que foi entregue e consigo explicar cada parte (`docs/sprint4/DEFESA.md`).

**Sprint 3.** Usei o Claude (Anthropic), pelo Claude Code, em todo o Sprint 3:
- no planejamento, por perguntas (as decisões estão em `docs/sprint3/DECISOES.md`);
- no código do backend (Bully, heartbeat, sincronização, renúncia) e do app Flutter;
- nos testes unitários e nos testes de ponta a ponta;
- nos textos deste arquivo e de `docs/sprint3/`;
- nos **prints e no vídeo** de `evidencias/sprint3/`. Eles foram gerados
  automaticamente, com o sistema rodando de verdade, num container Linux (o app
  aparece compilado para web, no Chromium). `evidencias/sprint3/README.md` diz como
  cada um foi feito.

A cada fase, revisões independentes (outras instâncias do modelo, uma com foco em
produto e outra técnica) e testes de ponta a ponta acharam problemas, que foram
corrigidos e estão registrados nas decisões D28 a D33. Eu li e revisei o que foi
entregue e consigo explicar cada parte.

**Sprint 2.** Usei o Claude (Anthropic), pelo Claude Code, como apoio no Sprint 2: para
planejar a ordem do trabalho, escrever e revisar código e testes, e redigir este
documento. Eu li e revisei o que foi entregue e consigo explicar cada parte. O
roteiro do Sprint 2 também foi organizado com apoio de IA, como ele mesmo declara.
Os trechos do roteiro foram adaptados (por exemplo, no lugar da `pika` usei a
`aio-pika`, que roda no mesmo event loop do FastAPI) e há partes que não estão no
roteiro: publisher confirms com estorno, deduplicação no consumidor, validação das
mensagens e a recuperação do relógio a partir do log.

## Como executar

**O sistema atual (Sprint 4) sobe com Docker:** veja "Como executar (Sprint 4)", logo no começo da seção do Sprint 4. O texto abaixo é dos Sprints 1 a 3: ele descreve a execução com RabbitMQ e uvicorn em três terminais, que vale para o código daquela época. Os usuários de teste continuam os mesmos.

Pré-requisitos: Python 3.11+, uma instância do CloudAMQP (plano gratuito Little
Lemur) e, para o app do Sprint 3, o Flutter 3.44 ou mais novo com um emulador Android. Copie a **AMQP URL** da instância para a variável `RABBITMQ_URL`, que pode
ficar num arquivo `.env` na raiz do repositório (o `.env` está no `.gitignore`; o
`.env.example` mostra o formato) ou ser definida em cada terminal:

```
$env:RABBITMQ_URL="amqps://usuario:senha@host.cloudamqp.com/vhost"
```

Backend (dentro de `agencia/`):

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Linux/Mac: . .venv/bin/activate
pip install -r requirements.txt

# Terminal 1:  $env:AGENCIA_ID=0; python -m uvicorn src.main:app --port 4000
# Terminal 2:  $env:AGENCIA_ID=1; python -m uvicorn src.main:app --port 4001
# Terminal 3:  $env:AGENCIA_ID=2; python -m uvicorn src.main:app --port 4002
```

Desde o Sprint 3, as agências elegem uma líder sozinhas (Bully, com heartbeat a cada
3 s). `$env:BULLY='0'` desliga a eleição, e é o que o `demo-sprint2.ps1` usa.

Ao subir, cada agência conecta no RabbitMQ, declara a topologia inteira (as três
filas e as três dead-letter queues) e passa a consumir a própria fila. Sem
`RABBITMQ_URL` a agência não sobe e mostra uma mensagem pedindo a variável.

- Testes: `pytest` (dentro de `agencia/`). O teste de integração
  (`tests/test_integracao_rabbitmq.py`) só roda se `RABBITMQ_URL` estiver definida;
  ele usa a fila da agência 2, então não deve rodar junto com a agência 2 de verdade.
- Demonstração do Sprint 3 com as evidências guiadas: `.\demo-sprint3.ps1` (no Linux,
  `pwsh ./demo-sprint3.ps1`). Ele sobe as 3 agências, roda as tarefas 5.4, 9.5, 6.3 e
  7.2 e a renúncia da líder, e para nos prints de `evidencias/sprint3/` (os do app são
  tirados no emulador, nas pausas indicadas). Histórico de lideranças:
  `python historico_lideranca.py`.
- App Flutter (dentro de `app_mobile/`): `flutter pub get` e `flutter run`, com o
  emulador aberto. O host padrão é `10.0.2.2`, que é o PC visto pelo emulador. Com
  OFFSET de portas ou celular físico, ajuste na engrenagem (no celular, as agências
  sobem com `--host 0.0.0.0` e o IP do PC). Detalhes em `app_mobile/README.md`.
- Demonstração do Sprint 2 com as evidências guiadas: `.\demo-sprint2.ps1`. Ele sobe as
  3 agências, roda o cenário todo (transferência assíncrona, agência fora do ar, DLQ,
  linha do tempo) e para nos momentos de tirar print.
- Linha do tempo causal: `python mesclar_logs.py`. Estado das filas no broker:
  `python ver_filas.py` (e `--limpar-dlq` para esvaziar as DLQs).
- Demonstração do Sprint 1 (login, contas, transferências): `demo.ps1` ou `demo.sh`.
- Frontend: sirva a pasta `frontend/` (`python -m http.server 5500`) e abra
  `http://localhost:5500`. Escolha no seletor qual agência é a porta de entrada. Além
  de login, saldo, depósito, saque e transferência, tem a aba Extrato (eventos de uma
  conta, com o vetor de cada um) e a aba Painel das Agências (vetor atual e quantidade
  de contas das 3 agências).
- Docker (Sprint 4): `docker compose up --build -d` sobe as 3 agências, cada uma com
  o seu volume (`dados-0/1/2`), e precisa do `TOKEN_INTERNO` no `.env` da raiz (modelo
  em `.env.example`). O frontend sobe com `docker compose --profile web up -d`. O
  compose do Sprint 4 não tem RabbitMQ.
- Desde o Sprint 4, rodar as agências fora do Docker também exige o `TOKEN_INTERNO` no
  `.env` da raiz (ou na variável de ambiente).

Usuários de teste (seed, iguais nas 3 agências): `ana`/`senha-ana`,
`bruno`/`senha-bruno`, `carla`/`senha-carla` e, desde o Sprint 3, o
`operador`/`senha-operador`, que não tem contas e é o único que pode pedir a renúncia
da líder.

---

---

# Sprint 4: 2PC, containers e nuvem local (LocalStack)

## O que mudou em relação ao Sprint 3

- **Estado em disco (Parte A).**
  - Cada agência guarda tudo num JSON próprio (`DATA_DIR/estado-agencia-N.json`): contas, reservas, transações do 2PC, chaves de idempotência e o outbox.
  - A gravação é atômica: temporário, `fsync`, `rename`.
  - Uma agência que reinicia volta com tudo.
  - Saque acima do **disponível** responde 422 (era 400).
- **Containers.** O `docker compose` sobe as 3 agências, cada uma com o seu volume (`dados-0/1/2`) e `restart: on-failure`.
- **Rotas internas com `x-token-interno`.** É um segredo compartilhado, no lugar do JWT de serviço do Sprint 3, em todas as rotas internas: Bully e 2PC. `GET /bully/lider` continua público.
- **Transferência por 2PC (Partes B e C).**
  - **Toda** transferência é coordenada pela líder do Bully, inclusive entre contas da mesma agência.
  - Os participantes votam e **reservam** o valor.
  - A coordenadora grava a decisão antes de comunicá-la, reentrega até todos confirmarem e, ao reiniciar, faz aborto presumido do que ficou em votação.
  - O RabbitMQ saiu do runtime: o caso do Sprint 2 em que o dinheiro sumia (destino inexistente) agora é um ABORT sem débito.
- **Falhas injetáveis (Parte D).** `FALHA_2PC_N` derruba a agência N num dos 4 pontos do roteiro.
- **`agencia/transacoes.py` (Parte E).** Mostra o estado das transações em cada agência.
- **Nuvem local (Parte F).**
  - A coordenadora publica cada decisão no SNS do LocalStack.
  - O caminho do comprovante: SQS → Lambda `gerar-comprovante` → S3 e DynamoDB.
  - Uma 2ª Lambda, `consultar-comprovante` (Python), responde por um API Gateway.
- **Funcionalidade adicional: padrão outbox.** O comprovante não se perde quando a nuvem está fora (ver abaixo).
- **App e frontend: só compatibilidade** (S4-D9):
  - os motivos do ABORT;
  - o 503 explicado;
  - um prazo maior na transferência;
  - a mesma Idempotency-Key até um resultado certo.

## Como ficou a arquitetura

```
 app Flutter / frontend ──HTTP + JWT──▶ qualquer agência ──encaminha──▶ líder (Bully) = coordenadora do 2PC
                                                                         │ 1. preparar (vota e reserva)
       agência 0 ◀──────── x-token-interno ──────────────────────────────┤ 2. grava a decisão (+ evento no outbox)
       agência 1 ◀────────────────────────────────────────────────────────┤ 3. decidir (COMMIT / ABORT)
       (cada uma com o seu estado-agencia-N.json num volume)             │
                                                                         ▼ fora do caminho crítico
                                             SNS ──▶ SQS ──▶ Lambda gerar-comprovante ──▶ S3 + DynamoDB
                         cliente ◀── API Gateway ◀── Lambda consultar-comprovante ◀───────────┘
```

As agências rodam em containers (Docker Compose); o comprovante roda em serverless (LocalStack, um emulador da AWS).

## Como executar (Sprint 4)

Pré-requisitos: Docker Desktop e PowerShell. Para a Parte F, também uma conta do LocalStack (plano gratuito Hobby), cujo token vai no `.env`.

1. Copie `.env.example` para `.env` na raiz (`Copy-Item .env.example .env`) e defina `TOKEN_INTERNO` e `JWT_SECRET` (valores longos e aleatórios; o compose não sobe sem eles).
2. `docker compose up --build -d` sobe as 3 agências (portas 4000, 4001 e 4002). O frontend web sobe com `docker compose --profile web up -d` (porta 5500).
3. As rotas de conta e de transferência exigem login (JWT), como desde o Sprint 1:
   ```powershell
   $auth = @{ Authorization = "Bearer $((Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}').token)" }
   ```
4. **Parte F (LocalStack):** siga os passos do `README.md`:
   - token e `SNS_TOPIC_ARN` no `.env`;
   - `serverless\empacotar.ps1`;
   - `docker compose --profile nuvem up --build -d`;
   - `docker compose exec localstack sh /scripts/init.sh`;
   - consulta em `http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId>`.

   O outbox vem ligado. Para o modo do roteiro, use `OUTBOX=0`.
5. **Estado das transações:** dentro de `agencia/`, com o venv, `.venv\Scripts\python transacoes.py` (no Linux, `.venv/bin/python`).
6. **Falhas (Parte D):** `$env:FALHA_2PC_0 = "participante-apos-votar"; docker compose up -d agencia-0`. Depois, apague o marcador (`docker compose exec agencia-0 sh -c "rm -f /dados/falha-*"`) para repetir, e `Remove-Item Env:FALHA_2PC_0` para desligar.
7. **Linha do tempo causal:** copie os logs dos volumes e rode o `mesclar_logs.py` dentro de `agencia/`:
   ```powershell
   0..2 | ForEach-Object { docker compose cp "agencia-${_}:/dados/eventos-agencia-$_.jsonl" agencia/data/ }
   ```
8. **Demonstração guiada do Sprint 4:** `agencia\demo-sprint4.ps1` (ver o cabeçalho dele).
9. **Testes:**
   - `pytest` dentro de `agencia/` (com o venv: `pip install -r requirements.txt`);
   - `flutter test` dentro de `app_mobile/`;
   - os testes de ponta a ponta de cada fase estão em `e2e/s4_fase*.py`, e os relatórios em `docs/sprint4/e2e/`.

Os scripts `demo-sprint2.ps1` e `demo-sprint3.ps1` são da época daqueles sprints (com RabbitMQ) e ficam como histórico.

## Comandos do roteiro neste projeto

Os comandos do roteiro funcionam aqui com estas adaptações (as mesmas usadas nos testes de ponta a ponta):

| Onde | No roteiro | Neste projeto | Por quê |
|---|---|---|---|
| 5.9, 7.3 e demais rotas de conta | sem `Authorization` | `-Headers $auth` (passo 3 acima) | JWT e regra de posse desde o Sprint 1; o roteiro (4.1) diz que o JWT continua |
| 5.9 | `-Body '{"titular":"Ana","saldoInicial":1000}'` | `-Body '{"id":0,"nomeAluno":"Ana","saldoInicial":1000}'` | O cliente escolhe o `id`, e `id % 3` define a agência (desde o Sprint 1) |
| 5.9, 6.5 | `@{ "x-token-interno" = "troque-este-segredo" }` | `$env:TOKEN_INTERNO = ((Get-Content .env \| Where-Object { $_ -like 'TOKEN_INTERNO=*' }) -split '=', 2)[1]` e `@{ "x-token-interno" = $env:TOKEN_INTERNO }` | O segredo vem do `.env`. Com o valor do `.env.example`, o comando literal funciona |
| 6.5 | `preparar`/`decidir` à mão | iguais; antes, `docker compose stop agencia-2` | Com a coordenadora 2 da versão final no ar, o participante em dúvida pergunta a ela, que não conhece `teste-1` e responde ABORT (aborto presumido) antes do COMMIT manual (DECISOES, "Observações sobre o próprio roteiro") |
| 8.5 | `docker compose stop agencia-2` "assim que ele cair" | `docker update --restart=no $(docker compose ps -q agencia-2)` **antes** de injetar a falha, e `--restart=on-failure` depois | Com `restart: on-failure` a líder volta em cerca de 1 s, antes de dar tempo do `stop` |
| 9.1 | `node transacoes.js` | `.venv\Scripts\python transacoes.py` (em `agencia/`) | Backend em Python (2.2) |
| 10.6, item 2 | `Compress-Archive` da `gerar-comprovante` | `powershell -ExecutionPolicy Bypass -File serverless\empacotar.ps1` | Empacota as **duas** funções |
| 10.6, item 7 | (a API é sua) | `Invoke-RestMethod http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId>` | Id fixo `iceibank` pela tag `_custom_id_` do LocalStack |
| 10.6, item 8 | LocalStack parado | com `OUTBOX=0` no `.env` | Com o outbox (padrão), o comprovante aparece depois; com `OUTBOX=0`, ele se perde, como o roteiro espera |

## Funcionalidade adicional (Sprint 4): padrão outbox para os comprovantes

**O que faz.** Quando a nuvem (LocalStack) está fora do ar, a agência coordenadora não perde o evento do comprovante. O evento é gravado em disco **junto com a decisão do 2PC**, no mesmo `salvar()`, e um publicador em segundo plano o reenvia ao SNS a cada 3 s, até ele aceitar. Ao voltar a nuvem, o comprovante aparece sozinho, sem ninguém repetir a transferência. Detalhes:
- **sobrevive a quedas:** o evento continua pendente mesmo se a própria agência cair, porque está no disco;
- **só publica se o tópico tem a fila inscrita:** logo depois de o LocalStack reiniciar, ele está vazio, e um evento publicado ali iria para ninguém;
- **aborto presumido também tem comprovante:** a decisão tomada na recuperação da coordenadora agora é publicada;
- **dá para ver o que está pendente:** o `transacoes.py` mostra `[outbox] N evento(s) de comprovante pendente(s)`;
- **modo do roteiro:** com `OUTBOX=0`, o comportamento volta a ser o da seção 10.3, com uma tentativa só.

**Por que escolhi.** É a resposta da Pergunta F3. No modo "melhor esforço" do roteiro, o comprovante se perde em três casos que eu observei na Fase 5:
- a nuvem estava fora na hora;
- a coordenadora caiu entre gravar a decisão e publicar;
- a transação teve aborto presumido.

Para um banco, um cliente sem comprovante de uma transferência que aconteceu é um problema real. A solução reaproveita o que o projeto já tinha: a gravação atômica do estado (Parte A) e a Lambda idempotente (Parte F). Com isso, um evento repetido é inofensivo e a entrega fica "pelo menos uma vez" de ponta a ponta.

**Onde está.** O código está em `agencia/src/services/eventos_nuvem.py` (publicador) e em `coordenador._decidir` (evento gravado com a decisão). Os testes estão em `agencia/tests/test_outbox.py`. As decisões e os limites estão em `docs/sprint4/DECISOES.md`, seção "Funcionalidade adicional".

**Evidência.**
- **Teste de ponta a ponta real**, com o LocalStack: `docs/sprint4/e2e/fase6-outbox.md`, 21/21.
  - LocalStack parado: 3 transferências ficaram pendentes, continuaram pendentes enquanto o tópico não tinha a fila, e os 3 comprovantes apareceram sozinhos depois do `init.sh`.
  - Coordenadora caiu antes de publicar: o comprovante saiu depois do reinício.
  - Aborto presumido: ganhou comprovante.
  - Cada evento foi publicado uma vez, inclusive com transferências novas no meio.
  - Com `OUTBOX=0`, o evento se perde, como no roteiro.
- **Print:** `evidencias/sprint4/funcionalidade-adicional.png`. Ele mostra:
  - o LocalStack parado e a transferência concluída;
  - o evento pendente no `transacoes.py`;
  - o LocalStack de volta e o `init.sh`;
  - o comprovante na API e o outbox vazio;
  - à direita, o log da coordenadora (`NUVEM_PUBLICACAO_FALHOU ... pendenteNoOutbox`, depois `NUVEM_EVENTO_PUBLICADO ... 'pelo': 'outbox'`).
- **Commits próprios:** `feat(extra): publicador do outbox...`, `test(extra): ...`, e o commit que fecha a funcionalidade, `feat(extra): padrao outbox para os eventos de comprovante`.

## Parte A - Persistência, containers e rotas internas (seção 5.10)

**1. Por que gravar num temporário e renomear, em vez de sobrescrever direto?**

Abrir o arquivo definitivo para escrever começa truncando o arquivo, ou seja, apagando o conteúdo. A partir daí, se a agência cai (processo morto, container parado, máquina desligada), o disco pode ficar com o arquivo vazio, só com o começo do JSON (o `json.load` falha e a agência nem sobe) ou com blocos velhos misturados com novos. Em todos os casos, contas, reservas e promessas do 2PC se perdem.

Com o temporário, a escrita acontece em `estado-agencia-N.json.tmp`. O `fsync` força os bytes para o disco, e só então o `os.replace` troca o nome. O rename dentro da mesma pasta é atômico: quem abre o arquivo vê o antigo inteiro ou o novo inteiro, nunca um meio-termo. O `fsync` da pasta, depois do rename, garante que a troca de nome também foi para o disco (`agencia/src/services/armazenamento.py`).

Isso foi testado de propósito:
- `test_temporario_pela_metade_nao_estraga_o_estado` deixa um `.tmp` pela metade, e o estado continua intacto;
- no Docker ([`fase1-parte-a.md`](docs/sprint4/e2e/fase1-parte-a.md), verificação #20), um `estado-agencia-1.json.tmp` cortado foi colocado no volume e a agência foi reiniciada: a conta 1 continuou com 500.

**2. Sem o volume, o que acontece com `down` + `up`? E um participante que perde o disco no meio do 2PC?**

Sem volume, o estado fica na camada de escrita do container, que é apagada quando o container é removido (`docker compose down`). No `up`, a agência começa vazia: as contas somem. Foi medido com `down -v`, que remove os volumes ([`fase1-parte-a.md`](docs/sprint4/e2e/fase1-parte-a.md), verificação #30): a conta 0 respondeu 404 depois de subir de novo. Com o volume, `down` + `up` manteve tudo (verificação #23, soma 1750).

Um participante que votou SIM e perdeu o disco esquece:
- a **promessa**: o registro `PREPARADO` daquele txId;
- a **reserva** do valor no débito;
- o próprio **saldo**.

Os problemas que isso causa:
- **COMMIT sem nada para aplicar.** O coordenador já pode ter decidido COMMIT, contando com o SIM dele. A decisão chega e o participante "não conhece" a transação: a rota responde 409 e o débito ou crédito nunca é aplicado, enquanto a outra metade já foi. O dinheiro é criado ou destruído, que é exatamente a atomicidade que o 2PC deveria garantir.
- **Reserva quebrada.** Como a reserva sumiu, o dinheiro prometido pode ser gasto por outro saque antes da decisão.
- **Pergunta sem quem pergunte.** Ele não sabe nem que estava em dúvida, então não pergunta ao coordenador.

O 2PC supõe que quem votou SIM se lembra disso. Perder o disco viola essa premissa.

**3. O relógio vetorial não persistido pode violar a causalidade nos logs? Cenário e correção.**

O cenário do roteiro, com a agência voltando a contar de `[0,0,0]`:
1. A agência 0 registra eventos até `[7,2,3]`.
2. Ela reinicia e o primeiro evento novo sai `[1,0,0]`.
3. No log, esse evento aparece como **anterior** a eventos que aconteceram antes dele. Pior: dois eventos da própria agência 0 aparecem fora de ordem.
4. O `mesclar_logs.py` ordenaria errado, e uma mensagem enviada depois do reinício pareceria concorrente, ou até anterior, ao evento que a causou.

**Neste projeto isso não acontece.** Desde o Sprint 2, ao subir, o relógio é reconstruído do próprio log (`relogio.restaurar` com o máximo de todos os vetores gravados). No Sprint 4, ele também é restaurado dos vetores guardados no estado durável (contas e registros do 2PC). Isso cobre a janela em que a agência cai depois de gravar o estado e antes de escrever o log (DECISOES, regra T3). Provas:
- `test_relogio_nao_volta_atras_se_o_log_se_perdeu`: o log apagado, e o vetor continua crescendo;
- [`fase1-parte-a.md`](docs/sprint4/e2e/fase1-parte-a.md), verificação #10: depois de `docker compose restart`, o vetor da conta foi de `[6,3,8]` para `[11,9,17]`.

A correção simples que o roteiro pede é exatamente essa: ao subir, o relógio parte do máximo dos vetores já gravados em disco, em vez de zero.

O limite que resta: o log não tem `fsync` por linha. Se a **máquina** desligar (e não só o processo), um vetor que estava só no log pode ser perdido. Os vetores que mudam saldo estão no estado, que tem `fsync`.

**4. Limites do token interno e o que seria mais robusto.**

- É um **segredo único** para as três agências: quem o tem pode chamar qualquer rota interna de qualquer agência, inclusive `/2pc/decidir` com COMMIT. Uma agência comprometida (ou quem ler o `.env`, o `docker inspect` ou as variáveis do container) controla todas.
- O token **não diz quem chamou**. No Sprint 3, o JWT de serviço trazia `sub = agencia-N`, e a rota do Bully recusava uma mensagem cujo `origemId` não batesse com o token (403). Com o segredo compartilhado (S4-D4, como pede o roteiro), essa checagem deixou de existir: a agência 0 pode se passar pela 2.
- **Sem expiração e sem rotação**: trocar o token exige reiniciar as três agências juntas ([`fase1-parte-a.md`](docs/sprint4/e2e/fase1-parte-a.md), verificação #26, mostra o que acontece com uma agência de token diferente: as outras a recusam).
- Vai em **HTTP puro**: quem vê o tráfego entre as agências (mesma rede) copia o token. As portas também ficam publicadas em `0.0.0.0`, como no compose do roteiro, ou seja, alcançáveis pela rede local.
- **Não protege contra replay** de uma mensagem capturada.

Opções mais robustas:
- **TLS mútuo (mTLS):** cada agência tem um certificado próprio. A conexão é cifrada e a identidade de quem chama vem do certificado, o que permite autorizar "só a coordenadora gravada pode decidir este txId".
- **Rede privada:** as rotas internas só numa rede do compose ou numa VPC, sem publicar as portas internas para fora, e um gateway expondo só as rotas públicas.
- **Tokens por agência, assinados e de vida curta:** como o JWT de serviço do Sprint 3, com rotação automática. Mensagens assinadas (HMAC do corpo com timestamp) também evitam replay.

## Parte B - O participante do 2PC (seção 6.6)

**1. Por que gravar a promessa antes de responder SIM?**

Responder SIM é prometer: "quando você mandar COMMIT, eu aplico". O coordenador decide COMMIT contando com essa promessa. Se o participante respondesse antes de gravar e caísse logo depois, o coordenador decidiria COMMIT, mas o participante voltaria sem lembrar da transação: sem reserva e sem registro. Seria o mesmo problema da Pergunta A2: a decisão chega e não há o que aplicar, ou o dinheiro prometido já foi gasto. Gravando antes, se ele cai depois de gravar e antes de responder, o pior caso é o coordenador não receber o voto, contar como NAO e decidir ABORT. Ele volta em dúvida, pergunta e libera a reserva. É seguro.

Isso foi demonstrado no Docker ([`fase2-parte-b.md`](docs/sprint4/e2e/fase2-parte-b.md)): com `FALHA_2PC_0=participante-apos-votar`, o `preparar` ficou sem resposta (RemoteProtocolError) e o Docker reiniciou a agência (RestartCount 0 para 1). Depois do reinício, a conta estava com os 70 reservados, porque a promessa estava em disco. O teste `test_promessa_gravada_antes_de_responder_sim` lê o arquivo de estado logo após o SIM.

**2. O que é idempotente aqui e por que a rede obriga?**

Idempotente quer dizer que repetir a mesma mensagem tem o mesmo efeito de mandá-la uma vez:
- o mesmo `preparar` (mesmo `txId:tipo`) devolve o mesmo voto e **não** reserva de novo;
- a mesma decisão aplica uma vez só, porque só mexe em participações ainda `PREPARADO`.

A rede obriga porque um timeout não diz se a mensagem chegou. Ela pode ter chegado e a resposta é que se perdeu. O coordenador, para cumprir o protocolo, **tem** de repetir: a reentrega periódica da decisão e a pergunta repetida do participante em dúvida existem justamente para isso. Sem idempotência, cada repetição debitaria de novo.

Na tarefa 6.5 ([`fase2-parte-b.md`](docs/sprint4/e2e/fase2-parte-b.md)), o COMMIT do `teste-1` foi enviado duas vezes e o saldo caiu 100 uma vez só: o log teve 1 `2PC_COMMIT_APLICADO`. O `preparar` repetido manteve a reserva em 100, sem dobrar.

**3. Por que, depois de votar SIM, o participante não pode abortar sozinho por timeout?**

Porque ele não sabe o que o coordenador decidiu. O coordenador pode ter decidido COMMIT, e talvez já tenha entregado a decisão ao **outro** participante, que aplicou o crédito. Se este participante abortasse por conta própria, a transação ficaria metade aplicada: crédito de um lado, débito desfeito do outro, e dinheiro criado. Ao votar SIM, ele entregou o direito de decidir ao coordenador. Por isso fica em dúvida (`2PC_BLOQUEADA_AGUARDANDO_COORDENADOR`) e pergunta, repetidamente, ao coordenador **gravado na participação**. Esse é o bloqueio do 2PC, observado na Parte D.

**4. Por que reservar na fase 1 em vez de debitar?**

Porque na fase 1 a transação ainda pode ser abortada. Se o participante debitasse já no voto, um ABORT exigiria um estorno, que é uma escrita nova e que pode falhar. Até o estorno, o saldo mostrado estaria errado para quem consulta.

A reserva separa as duas coisas:
- o dinheiro continua no **saldo**, porque a transferência não aconteceu;
- mas sai do **disponível**, porque está prometido;
- no COMMIT, a reserva vira débito; no ABORT, a reserva é só liberada.

Sem a reserva, duas transferências simultâneas da mesma conta com saldo 100, cada uma de 80, poderiam receber SIM as duas: cada voto olharia o saldo de 100. As duas teriam COMMIT, e a conta ficaria com -60, ou uma delas falharia na fase 2, depois de já ter prometido. Com a reserva, o primeiro SIM tira 80 do disponível e o segundo `preparar` vê só 20 disponíveis e vota NAO (`SALDO_INSUFICIENTE`). O mesmo vale para um saque comum, que respeita o disponível (422).

## Parte C - O coordenador e a nova transferência (seção 7.4)

**1. Por que o coordenador grava a decisão antes de comunicá-la?**

Porque comunicar é irreversível, e gravar é o que permite cumprir o que foi comunicado. Se a ordem fosse inversa (mandar COMMIT e só depois gravar) e o coordenador caísse entre as duas etapas, um participante poderia já ter aplicado o COMMIT e o outro não. Ao voltar, o coordenador não teria nenhum registro da decisão: a transação estaria em PREPARANDO, e a recuperação faria aborto presumido. Mandaria ABORT para quem ainda não tinha recebido nada, e a transação ficaria metade aplicada (dinheiro criado ou destruído).

Gravando antes, se ele cai logo depois, a decisão está no disco e a reentrega completa a entrega. É o que mostra o teste `test_coordenador_cai_depois_de_decidir_commit_e_entrega_ao_voltar`. No Docker, isso é feito no cenário 4 da Parte D (`coordenador-apos-decidir`, Fase 4).

Neste projeto, o evento do comprovante para a nuvem (outbox) também é gravado nesse mesmo `salvar()` da decisão (`coordenador._decidir`).

**2. Por que o aborto presumido é seguro na fase 1, e presumir COMMIT não seria?**

Uma transação que ficou em PREPARANDO nunca teve decisão gravada. Como a decisão só é enviada depois de gravada, nenhum participante pode ter recebido COMMIT, nem aplicado nada. Os que votaram SIM só têm uma **reserva**, e o ABORT apenas a libera. Presumir ABORT não desfaz nada que já aconteceu.

Presumir COMMIT não seria seguro, porque o coordenador caiu antes de saber se **todos** votaram SIM. Um participante pode ter votado NAO, por exemplo por saldo insuficiente ou conta inexistente (e já gravou ABORTADO), ou nem ter recebido o "preparar". Mandar COMMIT obrigaria a aplicar uma operação que o participante disse que não consegue cumprir: crédito numa conta que não existe, ou débito sem saldo.

Este participante, aliás, recusa esse COMMIT com 409 `DECISAO_CONFLITANTE`, porque ele já tinha abortado.

O mesmo raciocínio vale para a consulta de um participante sobre uma transação que o coordenador nem conhece: ABORT (`status_de`).

**3. A mesma agência como coordenadora e participante: há problema?**

Para o protocolo, não. São dois papéis independentes que só compartilham o arquivo de estado. A coordenação fica em `estado.coordenacoes[txId]`, e a participação em `estado.participacoes["txId:tipo"]`. O coordenador chama o participante pela **rota HTTP** `/2pc/preparar`, mesmo quando o participante é ele próprio, como no código de referência. Assim o caminho é um só.

Cada gravação é atômica e inclui as duas partes. Se a agência cai, ela volta e faz as duas coisas:
- como coordenadora, recupera (aborto presumido ou reentrega);
- como participante, resolve a dúvida perguntando a si mesma (`/2pc/status`).

O caso extremo é a agência ser coordenadora **e** participar duas vezes: a líder 2 numa transferência entre duas contas dela. A chave `txId:tipo` (DEBITO e CREDITO) separa as duas promessas.

No Docker ([`fase3-parte-c.md`](docs/sprint4/e2e/fase3-parte-c.md)) passaram três casos:
- a 0 -> 3, as duas contas da agência 0, com a líder 2 coordenando (verificação 7);
- a 0 -> 1 com entrada pela própria líder (verificação 8);
- o caso extremo: 2 -> 5, as duas contas na líder 2, que coordena e participa duas vezes (verificação 11).

**4. 2PC × Sprint 2: que garantia a mais, que custo?**

**Garantia.** **Atomicidade entre agências**: ou o débito e o crédito acontecem, ou nenhum dos dois.

No Sprint 2, a origem debitava e publicava; se o destino não existisse ou a agência caísse no meio, o dinheiro sumia. Na regressão do Sprint 2 ([`fase1-regressao-s1-s2.md`](docs/sprint4/e2e/fase1-regressao-s1-s2.md)), a conta 0 terminou com 69,70: o débito de 5 para uma conta inexistente foi para a DLQ e não voltou.

Com o 2PC, o mesmo caso dá 422 `CONTA_INEXISTENTE` sem débito ([`fase3-parte-c.md`](docs/sprint4/e2e/fase3-parte-c.md), verificação 4; [`fase3-regressao-s1-s2.md`](docs/sprint4/e2e/fase3-regressao-s1-s2.md), conciliação 74,70). A resposta 200 agora quer dizer "débito **e** crédito aplicados", e não só "o broker aceitou a mensagem".

**Custos:**
- **Latência.** São duas rodadas de mensagens síncronas, votar e decidir, mais o encaminhamento até a líder e um `fsync` em cada passo. O cliente espera tudo isso, em vez de só o débito local. Por isso o app passou a esperar até 20 s.
- **Disponibilidade:**
  - sem líder, as transferências param (503 `SEM_LIDER`), inclusive entre contas da mesma agência, porque toda transferência passa pela líder (S4-D6);
  - com um participante fora, a resposta é ABORT depois do prazo do voto (2 s) e de uma tentativa de entregar a decisão a ele (até mais 2 s). No Sprint 2, a mensagem esperava na fila e a transferência "dava certo" depois;
  - com o coordenador fora no meio da transação, as reservas ficam presas (o bloqueio, cenário 5).
- **Complexidade.** Estado durável, idempotência, recuperação, reentrega e resolução de dúvida.

O RabbitMQ dava desacoplamento e tolerância a um destino fora do ar, com consistência eventual. O 2PC troca isso por consistência forte e disponibilidade menor.

## Parte D - Testes de falha (seções 8.6 e 8.7)

Execução real: `e2e/s4_fase4.py`, com as 3 agências em `docker compose` no container Linux de validação. O relatório `docs/sprint4/e2e/fase4-falhas.md` (43/43, em 30/11/2026, de 22:58 a 23:01, horário de Brasília) traz, para a 1ª repetição de cada cenário, o **trecho real de `docker compose logs`**: as linhas do txId, as quedas injetadas e os reinícios, em ordem de tempo. Os trechos abaixo vêm de lá, sem as linhas `PREPARAR_ENVIADO`/`DECISAO_ENVIADA` e sem campos repetidos. Os prints `falha-participante.png`, `falha-coordenador.png` e `bloqueio.png` são outra execução, com outros txIds e vetores.

Cada cenário rodou **3 vezes**. O invariante foi conferido depois de cada repetição, com até 40 s de espera depois de todas as agências voltarem:
- a soma dos saldos continua 2000,00;
- nenhuma conta tem `reservado > 0`;
- nenhuma transação ficou em dúvida (participação PREPARADO) ou sem confirmar (coordenação que não chegou a CONCLUIDA).

### Registro por cenário (8.6)

**Cenário 1: participante fora do ar na fase 1**
- **O que fiz:** `docker compose stop agencia-1`, transferência 0 → 1 de 50 com entrada pela agência 0, e depois `docker compose start agencia-1`.
- **O que eu esperava:** ABORT por timeout, com a reserva liberada.
- **Observado:** 422 `ABORT`, motivo "A agência 1 não respondeu a tempo." (`NAO_RESPONDEU`), `pendentesDeConfirmacao: [1]`.
  ```
  agencia-2-1 | [Vetor [6, 8, 19]] 2PC_VOTO_TIMEOUT {'txId': 'b231e0ba…', 'agencia': 1}
  agencia-0-1 | [Vetor [8, 8, 17]] 2PC_VOTO_SIM {... 'valor': 50.0}
  agencia-2-1 | [Vetor [8, 8, 21]] 2PC_DECISAO_ABORT {...}
  agencia-0-1 | [Vetor [10, 8, 22]] 2PC_ABORT_APLICADO {... 'novoSaldo': 990.0, 'reservado': 0.0}
  agencia-1-1 | INFO:     Application startup complete.
  agencia-1-1 | [Vetor [10, 13, 30]] 2PC_LAPIDE_ABORT {'txId': 'b231e0ba…', 'coordenador': 2}
  agencia-2-1 | [Vetor [10, 13, 32]] 2PC_CONCLUIDA {... 'decisao': 'ABORT'}
  ```
  A agência 0 reservou os 50 ao votar SIM e os liberou com o ABORT. Quando a 1 voltou, recebeu o ABORT pendente sem nunca ter votado e gravou uma **lápide** (se um "preparar" atrasado chegasse, ela votaria NAO). Só então a coordenação ficou CONCLUIDA.
- **Invariante:** respeitado nas 3 repetições.

**Cenário 2: `participante-apos-votar` na agência 0**
- **O que fiz:** `FALHA_2PC_0=participante-apos-votar`, transferência 0 → 1 de 70 com entrada pela agência 1.
- **O que eu esperava:** o coordenador conta o voto como NAO e decide ABORT; a 0 volta com a promessa gravada e descobre o ABORT.
- **Observado:** o cliente recebeu 422 "A agência 0 não respondeu a tempo.", e o Docker reiniciou a 0 (`restart: on-failure`, `RestartCount` 0 → 1).
  ```
  agencia-0-1 | [Vetor [27, 26, 75]] 2PC_VOTO_SIM {'txId': '416faecb…', 'tipo': 'DEBITO', ... 'valor': 70.0}
  agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
  agencia-2-1 | [Vetor [23, 30, 78]] 2PC_VOTO_TIMEOUT {... 'agencia': 0}
  agencia-2-1 | [Vetor [23, 30, 79]] 2PC_DECISAO_ABORT {...}
  agencia-1-1 | [Vetor [23, 32, 81]] 2PC_ABORT_APLICADO {... 'novoSaldo': 1010.0}
  agencia-0-1 | INFO:     Application startup complete.
  agencia-0-1 | [Vetor [29, 32, 83]] 2PC_ABORT_APLICADO {... 'novoSaldo': 990.0, 'reservado': 0.0}
  agencia-2-1 | [Vetor [29, 32, 85]] 2PC_CONCLUIDA {... 'decisao': 'ABORT'}
  ```
- **Como a 0 soube do ABORT.** Na 1ª execução (log acima), ela recebeu o ABORT pela **reentrega da coordenadora** logo depois de voltar, e não por `2PC_RESOLVIDA_POR_CONSULTA` como o roteiro prevê. O motivo: o participante só consultava depois de 6 s em dúvida, e a reentrega (a cada 3 s) chegava antes.
- **Depois da auditoria final (R3)**, uma participação PREPARADO lida do disco ao subir é consultada na hora, como no código de referência do roteiro. Na nova execução ([`fase8-regressao-fase4.md`](docs/sprint4/e2e/fase8-regressao-fase4.md)), a 0 registrou `2PC_RESOLVIDA_POR_CONSULTA` nas 3 repetições.
- **Invariante:** respeitado nas 3 repetições.

**Cenário 3: `coordenador-antes-de-decidir` na líder 2**
- **O que fiz:** `FALHA_2PC_2=coordenador-antes-de-decidir`, transferência 0 → 1 de 40 com entrada pela agência 0.
- **O que eu esperava:** os participantes votam SIM e ficam com a reserva; a líder reinicia, `recuperar()` registra `2PC_ABORTO_PRESUMIDO`, e as reservas são liberadas.
- **Observado:**
  ```
  agencia-0-1 | [Vetor [66, 73, 170]] 2PC_VOTO_SIM {'txId': '3d276892…', 'tipo': 'DEBITO', ... 'valor': 40.0}
  agencia-1-1 | [Vetor [61, 78, 171]] 2PC_VOTO_SIM {... 'tipo': 'CREDITO' ...}
  agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
  agencia-2-1 | [Vetor [61, 73, 172]] 2PC_ABORTO_PRESUMIDO {... 'decisao': 'ABORT'}
  agencia-2-1 | INFO:     Application startup complete.
  agencia-0-1 | [Vetor [68, 73, 172]] 2PC_ABORT_APLICADO {... 'novoSaldo': 990.0, 'reservado': 0.0}
  agencia-1-1 | [Vetor [61, 81, 177]] 2PC_ABORT_APLICADO {...}
  agencia-2-1 | [Vetor [68, 81, 180]] 2PC_CONCLUIDA {... 'decisao': 'ABORT'}
  ```
  O `ABORTO_PRESUMIDO` aparece antes do "startup complete" porque `recuperar()` roda no lifespan, antes de a agência aceitar requisições.
- **Divergências do roteiro:**
  - **O que o cliente vê.** A 2 voltou em cerca de 1 s, dentro da espera da agência de entrada (que pergunta `/2pc/status` antes de desistir). Por isso o cliente recebeu um resultado certo, e não um erro: 422 "Transferência não realizada: A coordenadora caiu antes de decidir; ao voltar, abortou a transação (aborto presumido). Nenhum valor foi movido." (código `ABORTO_PRESUMIDO`).
  - **Quem liberou a reserva.** A 0, como agência de entrada, aplicou o ABORT que soube pelo status (regra T7). A 1 recebeu pela reentrega. A reserva já estava liberada quando o cliente recebeu a resposta.
- **Invariante:** respeitado nas 3 repetições.

**Cenário 4: `coordenador-apos-decidir` na líder 2**
- **O que fiz:** `FALHA_2PC_2=coordenador-apos-decidir`, transferência 0 → 1 de 30 com `Idempotency-Key`, e depois a mesma requisição de novo.
- **O que eu esperava:** a decisão COMMIT já estava gravada; ao reiniciar, o coordenador a entrega e a transferência se completa, mesmo com o cliente tendo recebido erro.
- **Observado:**
  ```
  agencia-2-1 | [Vetor [91, 104, 228]] 2PC_DECISAO_COMMIT {'txId': '7aa52ac3…', 'valor': 30.0}
  agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
  agencia-2-1 | INFO:     Application startup complete.
  agencia-0-1 | [Vetor [97, 109, 228]] 2PC_COMMIT_APLICADO {... 'novoSaldo': 960.0}
  agencia-1-1 | [Vetor [94, 112, 233]] 2PC_COMMIT_APLICADO {... 'novoSaldo': 1040.0}
  agencia-2-1 | [Vetor [97, 112, 236]] 2PC_CONCLUIDA {... 'decisao': 'COMMIT'}
  ```
  Não houve `2PC_ABORTO_PRESUMIDO`: a decisão estava no disco. A transferência se completou nas 3 repetições (conta 1: 1010 → 1040 → 1070 → 1100), e repetir com a mesma chave devolveu 200 COMMIT sem transferir de novo.
- **Divergência do roteiro:** pelo mesmo motivo do cenário 3, o cliente recebeu **200** (`consultadoNaCoordenadora: true`), não o erro 503.
- **Cenário 4b, que reproduz o erro do roteiro:** a mesma queda, mas com a 2 mantida fora (`docker update --restart=no`).
  - O cliente recebeu **503** `RESULTADO_INCERTO`: "A coordenadora (agência 2) não respondeu a tempo e a transferência pode ter sido concluída. Repita a transferência com a mesma Idempotency-Key para saber o resultado: o reenvio com a mesma chave não transfere duas vezes."
  - Com a 2 fora e a 1 eleita líder, repetir a chave deu **409** `EM_ANDAMENTO`: "Esta transferência é coordenada pela agência 2, que a iniciou; só ela sabe o resultado…". Os participantes recusaram a nova líder (`VOTO_NAO ... VINCULADA_A_OUTRO_COORDENADOR`), a 1 registrou `2PC_DELEGADA_A_OUTRA_COORDENADORA`, e nenhum saldo ou reserva mudou: conta 1 em 1100, conta 0 com 15 reservados.
  - Com a 2 de volta, as duas agências souberam do COMMIT **por consulta**: `2PC_COMMIT_APLICADO` e logo depois `2PC_RESOLVIDA_POR_CONSULTA`, primeiro na 1 e depois na 0. A conta 1 foi a 1115, e a repetição da chave deu 200 COMMIT, uma única vez.
- **Invariante:** respeitado nas 3 repetições e no 4b.

**Ponto `participante-antes-de-aplicar` na agência 1**
- **Observado:**
  - O cliente recebeu 200 COMMIT com `pendentesDeConfirmacao: [1]`.
  - A 1 caiu com o COMMIT em mãos (`[FALHA INJETADA] participante-antes-de-aplicar`) e foi reiniciada.
  - Ao voltar, aplicou o crédito uma vez (`2PC_COMMIT_APLICADO ... 'novoSaldo': 1135.0`, conta 1: 1115 → 1135).
- **Invariante:** respeitado.

**Cenário 5: o bloqueio**
- **O que fiz:** a mesma queda do cenário 3, com `docker update --restart=no` aplicado antes no container da líder, para ela não voltar sozinha (ver DECISOES). Durante a queda, um saque e o `transacoes.py`. Por fim, `docker compose start agencia-2`.
- **O que eu esperava:** `2PC_BLOQUEADA_AGUARDANDO_COORDENADOR` nos participantes, `reservado > 0`, o saque recusado com 422, e o bloqueio terminando quando a coordenadora volta.
- **Observado:**
  ```
  agencia-0-1 | [Vetor [144, 177, 328]] 2PC_VOTO_SIM {'txId': '24ec8adf…', ... 'valor': 60.0}
  agencia-1-1 | [Vetor [139, 181, 329]] 2PC_VOTO_SIM {...}
  agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
  agencia-1-1 | [Vetor [147, 187, 329]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {... 'resposta': 'sem resposta'}
  agencia-0-1 | [Vetor [149, 186, 329]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {... 'resposta': 'sem resposta'}
  (docker compose start agencia-2)
  agencia-2-1 | [Vetor [139, 177, 330]] 2PC_ABORTO_PRESUMIDO {...}
  agencia-1-1 | [Vetor [147, 190, 333]] 2PC_ABORT_APLICADO {... 'reservado': 0.0}
  agencia-1-1 | [Vetor [147, 191, 333]] 2PC_RESOLVIDA_POR_CONSULTA {... 'decisao': 'ABORT'}
  agencia-0-1 | [Vetor [152, 186, 333]] 2PC_ABORT_APLICADO {... 'novoSaldo': 865.0, 'reservado': 0.0}
  agencia-0-1 | [Vetor [153, 186, 333]] 2PC_RESOLVIDA_POR_CONSULTA {... 'decisao': 'ABORT'}
  ```
  - O cliente recebeu 503 `RESULTADO_INCERTO`. A requisição foi sem chave, então a mensagem diz para **não** repetir e conferir o extrato, com o txId. `docker compose ps -a` mostrou a 2 como `Exited (1)`.
  - A conta 0 ficou com `saldo 865, reservado 60, disponivel 805`, e continuou assim 5 s depois.
  - Um saque acima do disponível recebeu **422**: "Saldo disponível insuficiente: R$ 805,00 disponíveis; R$ 60,00 reservados por uma transferência em andamento."
  - Com a 2 de volta, o bloqueio terminou (`reservado 0`).
- **Invariante:** respeitado.

### Perguntas (8.7)

**1. No cenário 2, o participante votou SIM em disco e o coordenador decidiu ABORT por timeout. Por que não há inconsistência? Quem vence e como o participante fica sabendo?**

Votar SIM não aplica nada. É uma **promessa**: "se você decidir COMMIT, eu consigo cumprir", e a garantia dela é a reserva. A promessa só obriga o participante a esperar a decisão; ela não decide nada.

Quem decide é **sempre o coordenador**, e a decisão gravada por ele vence. No cenário 2, ele não recebeu o voto (a 0 caiu antes de responder), contou como NAO (`2PC_VOTO_TIMEOUT`) e gravou ABORT. Nenhum participante recebeu COMMIT, então ninguém aplicou nada.

A 0 volta com a promessa gravada (PREPARADO, 70 reservados) e fica sabendo do ABORT por um de dois caminhos:
- a **reentrega** da coordenadora, que reenvia a decisão a cada 3 s para quem não confirmou. Foi o caminho observado nas 3 repetições: `2PC_ABORT_APLICADO` logo depois de voltar;
- a **consulta** do próprio participante em dúvida a `/2pc/status/:txId`, no coordenador gravado (`2PC_RESOLVIDA_POR_CONSULTA`, visto nos cenários 4b e 5).

A inconsistência só existiria se o participante decidisse sozinho, aplicando o débito porque votou SIM. Ele não faz isso.

**2. O bloqueio do cenário 5 é falha de safety ou de liveness?**

De **liveness** (disponibilidade). Nada de errado acontece: nenhuma conta muda, a soma continua 2000 e nenhum participante aplica uma decisão diferente da do outro. O que falta é **progresso**. Os participantes não podem decidir sozinhos, porque não sabem se a coordenadora gravou COMMIT antes de cair (no cenário 4, gravou). O dinheiro fica reservado e o saque é recusado enquanto ela está fora.

O 2PC escolhe preservar safety e paga com liveness: é o defeito fundamental de que o roteiro fala. Quando a coordenadora voltou, o bloqueio terminou sozinho, sem perder nem criar dinheiro.

**3. No cenário 4 o cliente recebeu erro, mas a transferência se completou. Isso é aceitável para um banco? O que a API poderia oferecer?**

Um erro dizendo "falhou", seguido de uma transferência feita, não é aceitável: o cliente tentaria de novo e pagaria duas vezes. Uma resposta "**não sei**" é aceitável, se a API der um jeito de descobrir o resultado real. Neste projeto:
- O 503 diz isso explicitamente (`RESULTADO_INCERTO`: "pode ter sido concluída"), com o txId e a agência coordenadora.
- Com `Idempotency-Key`, o txId é derivado da chave (uuid5). **Repetir o pedido com a mesma chave** devolve o resultado da mesma transação, e nunca uma segunda transferência. No cenário 4b, durante a queda, a repetição deu 409 e não moveu nada; depois, deu 200 COMMIT, uma vez só. O app e o frontend guardam a chave enquanto o resultado é incerto.
- **Sem chave**, repetir criaria outra transferência. Por isso o 503 sem chave diz "NÃO repita a transferência; confira o saldo e o extrato da conta antes (txId …)". Essa mensagem veio da revisão desta fase: a anterior mandava repetir em qualquer caso.
- Antes de responder 503, a agência de entrada pergunta `/2pc/status` à coordenadora por alguns segundos. Uma transação que a coordenadora não conhece não conta como ABORT definitivo para o cliente, porque ela pode ter caído antes de gravar. Nas 3 repetições do cenário 4, o cliente já recebeu **200** dessa forma.
- Na Parte F, o comprovante consultável por txId (`GET /comprovantes/{txId}`, a segunda Lambda) dá ao cliente uma fonte de verdade independente da agência.

**4. Se a líder cai e o Bully elege outra agência, quem resolve as transações em andamento da líder antiga? O código cobre esse caso?**

Cobre em parte: **as transações continuam sendo da líder antiga**.
- Cada participação grava o id do coordenador.
- O participante em dúvida pergunta **ao coordenador gravado**, e não à líder atual.
- Uma nova líder não consegue "adotar" a transação. Se o cliente repete o pedido, os participantes votam NAO `VINCULADA_A_OUTRO_COORDENADOR`, a nova líder registra `2PC_DELEGADA_A_OUTRA_COORDENADORA` e a resposta é 409 `EM_ANDAMENTO` apontando a dona. Foi o observado no 4b.

Isso é de propósito: só a líder antiga sabe se gravou COMMIT. Uma nova líder que decidisse ABORT poderia contradizer um COMMIT já gravado, que é exatamente o cenário 4b.

Quando a líder antiga volta:
- `recuperar()` aborta o que ficou PREPARANDO;
- a reentrega entrega o que já estava decidido;
- `/2pc/status` responde as consultas.

Nada disso depende de ela ser líder de novo. Enquanto ela não volta, as reservas ficam presas: é o bloqueio do cenário 5.

O que faltaria para a nova líder resolver sozinha:
- um log de decisões **replicado**, por exemplo gravando a decisão numa maioria antes de enviá-la (Paxos Commit);
- ou um protocolo de terminação cooperativa: os participantes perguntam uns aos outros, e se algum já recebeu a decisão ou votou NAO, todos podem decidir. Isso ainda bloqueia quando todos votaram SIM e ninguém recebeu nada;
- ou o 3PC, que evita o bloqueio com uma fase a mais, supondo rede síncrona.

## Parte E - Observabilidade (seções 9.2 e 9.3)

### Tarefa 9.2 (`transacoes-js.png` e [`fase4-falhas.md`](docs/sprint4/e2e/fase4-falhas.md))

**1. Depois de uma transferência bem-sucedida:**
- A agência 2, a líder, é a **coordenadora**: `[coordenador]  b4e72ea6  0 -> 1 valor 25.00  estado=CONCLUIDA  decisao=COMMIT  votos: débito@ag0=SIM  crédito@ag1=SIM`.
- A agência 0 mostra `[participante] ... DEBITO conta 0 ... estado=COMMITADO  coordenador=2`.
- A agência 1 mostra `CREDITO conta 1 ... estado=COMMITADO  coordenador=2`.

Os estados que aparecem:
- na coordenação, CONCLUIDA (todos confirmaram) e a decisão;
- nas participações, COMMITADO, ou ABORTADO com o motivo;
- nas transações abortadas por queda da coordenadora, os votos aparecem como "não registrado": o aborto presumido não tem votos gravados.
- No relatório da Fase 4 aparecem também:
  - "sem resposta", para o voto que não chegou (cenários 1 e 2);
  - a **lápide** ("ABORT recebido sem ter votado"), na agência 1 do cenário 1;
  - uma linha `[repassada] ... coordenada pela agência 2`, na agência 1 do 4b. É a nova líder que recebeu a transação de outra e não decide nada dela.

**2. Durante o bloqueio (8.5):**
- a agência 2 aparece como "fora do ar";
- as agências 0 e 1 mostram a participação da transação em **`estado=PREPARADO  coordenador=2`**: em dúvida, com a reserva feita.

Não há linha de coordenador dessa transação porque a coordenadora é justamente quem caiu. O estado dela, PREPARANDO, está no disco dela e vira aborto presumido quando ela volta. Depois que ela voltou, a mesma transação aparece como `CONCLUIDA decisao=ABORT` na 2 e `ABORTADO` nas participações.

### Perguntas (9.3)

**1. O estado das transações só cresce. É um problema? Que política de limpeza, e que cuidado com o aborto presumido?**

Num sistema real, é um problema: o arquivo é regravado inteiro a cada mudança, então cada transação deixa todas as seguintes mais lentas, e o disco cresce sem limite. A limpeza precisa respeitar o aborto presumido, porque **apagar o registro de um COMMIT faz quem perguntar depois receber "desconhecida → ABORT"**. A política proposta:
- **Coordenação:** apagar só quando estiver CONCLUIDA, ou seja, **todos os participantes confirmaram** (o campo `confirmou` já existe), e depois de um prazo de retenção. Uma coordenação DECIDIDA com alguém sem confirmar não pode sair.
- **Participação:** apagar COMMITADO e ABORTADO depois do prazo; PREPARADO nunca.
- **Lápides** (ABORT antes do voto): manter por mais tempo que a janela de reentrega do "preparar". Sem a lápide, um "preparar" atrasado reservaria de novo.
- **Idempotência:** manter o registro da chave e da transação por mais tempo que o maior intervalo em que um cliente repete o pedido. Senão, a repetição com a mesma chave abriria uma coordenação nova.
- Mover o que sai para um arquivo de histórico ou auditoria. O comprovante da Parte F já guarda isso fora da agência.

**2. Em que situação o vetor ajuda a entender uma falha do 2PC que o horário de parede não ajudaria?**

No cenário 2 (`falha-participante.png`), pelo horário, o `2PC_VOTO_SIM` da agência 0 aparece **antes** da `2PC_DECISAO_ABORT` da 2. Isso sugere "o coordenador viu o SIM e mesmo assim abortou". Os vetores mostram outra coisa:
- voto: `[4, 0, 5]`;
- decisão: `[0, 4, 9]`.

Nenhum vetor é menor ou igual ao outro (4 > 0 na primeira posição, 0 < 4 na segunda): os eventos são **concorrentes**. A decisão não depende causalmente do voto, ou seja, o voto nunca chegou à coordenadora, e o ABORT foi por timeout (`2PC_VOTO_TIMEOUT [0, 4, 8]`). Já a aplicação do ABORT na 0, depois de voltar, `[10, 9, 22]`, é maior que a decisão: veio **dela**.

O vetor também denunciou um defeito real desta fase. Antes da correção do relógio, a agência de entrada aplicava a decisão que soube pelo `/2pc/status` sem fundir o vetor da coordenadora. O log mostrava `2PC_COMMIT_APLICADO [102, 129, 231]` concorrente com a `2PC_DECISAO_COMMIT [101, 132, 235]` que ele aplicava. Pelo horário, estava tudo em ordem; pelo vetor, a relação de causa tinha sumido. Depois da correção, no mesmo cenário: `[97, 109, 228]` ≥ `[91, 104, 228]`.

Os horários de parede de máquinas diferentes podem estar dessincronizados (aqui, todos os containers usam o relógio do mesmo host), e não dizem quem viu o quê. O vetor diz.

## Parte F - Nuvem local com LocalStack (seções 10.6 e 10.7)

Execução real: `e2e/s4_fase5.py`, com as 3 agências e o LocalStack 2026.11.1 (licença ativada com o token da conta) em `docker compose --profile nuvem`. Relatório: `docs/sprint4/e2e/fase5-nuvem.md`. Prints: `localstack-saude.png`, `comprovante-s3-dynamo.png`, `api-comprovante.png`, `nuvem-fora-do-ar.png`.

### Tarefa 10.6, item 8: o comprovante da transferência feita com o LocalStack parado existe?

**Depende do modo.** No modo do roteiro (`OUTBOX=0`, a Parte F como pedida), **não**. Com a funcionalidade adicional (`OUTBOX=1`, o padrão deste projeto), **sim**: ele aparece sozinho depois do `init.sh` ([`fase6-outbox.md`](docs/sprint4/e2e/fase6-outbox.md), verificações 5 a 13).

**No modo do roteiro: não.** A transferência concluiu normalmente: 200 COMMIT em 0,04 s (`nuvem-fora-do-ar.png`, `Measure-Command`), e a coordenadora registrou `NUVEM_PUBLICACAO_FALHOU {'erro': 'EndpointConnectionError'}`. Depois de subir o LocalStack e rodar o `init.sh` de novo, a API respondeu **404** para esse txId. Há dois motivos:
- **A publicação é melhor esforço.** O evento foi tentado uma vez, falhou, e ninguém tenta de novo: a recuperação não republica, e não existe fila do lado da agência.
- **O LocalStack não guarda estado entre reinícios.** Até os comprovantes de antes da parada sumiram (404). O E2E também confere isso.

Na AWS real, o segundo motivo não existe, mas o primeiro sim. É exatamente o que a funcionalidade adicional (outbox) resolve.

O E2E também mostra que a publicação não segura a transferência quando a nuvem **responde devagar**. Com o LocalStack congelado (`docker compose pause`), ele aceita a conexão e não responde. A transferência respondeu em 0,17 s, e a publicação desistiu sozinha com `ReadTimeoutError` 2,4 s depois: é o timeout de leitura de 2 s, sem nova tentativa.

### Perguntas (10.7)

**1. Onde a `gerar-comprovante` é idempotente? Um cenário concreto de mensagem repetida.**

No `PutCommand` do DynamoDB, com `ConditionExpression: 'attribute_not_exists(txId)'` (`serverless/gerar-comprovante/index.mjs`):
- se o índice daquele txId já existe, a gravação falha com `ConditionalCheckFailedException`, que é ignorada;
- o `PutObject` do S3 usa a chave `comprovantes/<txId>.json`, então repetir só regrava o mesmo arquivo.

O comprovante continua um só por txId.

**Mudança depois da auditoria final (bug 7).** No código do roteiro, o S3 é gravado **antes** do índice e com um `emitidoEm` novo a cada entrega. Então uma reentrega mudava o `emitidoEm` do JSON no S3, e o do DynamoDB não; e um segundo resultado para o mesmo txId trocava o comprovante no S3. Aqui a função passou a gravar o índice (condicional) **primeiro**:
- na 1ª entrega, grava o índice e depois o S3, com o mesmo `emitidoEm`;
- numa reentrega, a condição falha, a função lê o índice e regrava o S3 com o `emitidoEm` dele. Isso conserta um S3 que tenha falhado na 1ª vez;
- com um resultado diferente para o mesmo txId, vale o primeiro, e nada é trocado.

A função também descarta, com log, uma mensagem sem `txId` ou `resultado` válidos. Antes, ela gravava `comprovantes/undefined.json` e devolvia a mensagem à fila para sempre. Os testes estão em `agencia/tests/test_gerar_comprovante.py`, que roda o `index.mjs` no Node com S3 e DynamoDB falsos.

Cenário concreto: a Lambda grava o S3 e o DynamoDB e cai (ou estoura o tempo) antes de devolver o resultado ao SQS. A mensagem volta a ficar visível depois do *visibility timeout* e é entregue de novo. O mesmo acontece se o SNS entregar duas vezes à fila, ou se a coordenadora publicar duas vezes.

No E2E, o mesmo evento foi publicado mais duas vezes no SNS:
- o índice do DynamoDB ficou igual, com o `emitidoEm` da 1ª vez, e a tabela continuou com 2 itens;
- com o código do roteiro, o JSON do S3 foi regravado, e o `emitidoEm` dele mudou. Com a versão corrigida, o S3 também fica com o `emitidoEm` da 1ª vez ([`fase5-nuvem.md`](docs/sprint4/e2e/fase5-nuvem.md), executado de novo depois da auditoria).

**2. Por que `batchItemFailures` em vez de lançar uma exceção? O que aconteceria com as outras mensagens do lote?**

Se a função lança uma exceção, o SQS considera que **o lote inteiro** falhou: todas as mensagens voltam para a fila e são entregues de novo, inclusive as que já tinham sido gravadas. Isso tem dois efeitos:
- as mensagens boas são processadas de novo (inofensivo só porque a função é idempotente);
- uma única mensagem "envenenada" faz o lote inteiro falhar a cada tentativa, atrasando as boas que caem no mesmo lote.

Com `batchItemFailures` (e `--function-response-types ReportBatchItemFailures` no `init.sh`), só os `messageId` listados voltam para a fila.

No E2E foi mandado um lote com uma mensagem que não é JSON e uma válida:
- a válida foi gravada no DynamoDB;
- só a inválida ficou na fila;
- o log da Lambda mostrou "falha ao processar".

Sem uma fila de mensagens mortas (DLQ, com `maxReceiveCount`), a inválida voltaria para sempre. Num sistema real, a fila precisaria de uma DLQ.

**3. A coordenadora cai depois de gravar a decisão e antes de publicar: o comprovante nunca é gerado. É aceitável? Como o outbox resolveria?**

Para um banco, não é aceitável: o cliente fica sem comprovante de uma transferência que aconteceu. Na Fase 5 isso foi observado de duas formas:
- com o LocalStack parado (item 8), o evento se perdeu;
- nos cenários 3 da Parte D, repetidos com o SNS ativo, o aborto presumido decidido pela recuperação não é publicado. Os 3 txIds ficaram **sem comprovante** (404).

O **padrão outbox** faz o evento ser parte da mesma gravação atômica da decisão:
- `coordenador._decidir` grava, **no mesmo `salvar()`**, a decisão e uma entrada `outbox[txId]` com o evento (estado PENDENTE);
- um publicador em segundo plano reenvia cada entrada pendente até o SNS aceitar, e só então a apaga (gravando);
- ao reiniciar, as entradas pendentes continuam no disco e são publicadas;
- antes de publicar, confere se o tópico tem a fila inscrita, para não publicar "para ninguém" logo depois de o LocalStack reiniciar;
- se a agência cair entre o SNS aceitar e a entrada sair do disco, o evento sai de novo. Isso é inofensivo porque a Lambda é idempotente (pergunta 1): é "pelo menos uma vez" de ponta a ponta.

Essa é a funcionalidade adicional deste sprint, e o E2E real (`docs/sprint4/e2e/fase6-outbox.md`, 21/21) mostra os três casos da Fase 5 resolvidos:
- **LocalStack parado:** os eventos ficam pendentes. O `transacoes.py` mostra `[outbox] 3 evento(s) de comprovante pendente(s)`, e eles continuam pendentes enquanto o tópico não existe ou não tem a fila. Depois do `init.sh`, os 3 comprovantes aparecem sozinhos (verificações 5 a 13).
- **Coordenadora caiu** depois de gravar a decisão e antes de publicar: ao voltar, o publicador publica (`NUVEM_EVENTO_PUBLICADO ... 'pelo': 'outbox'`), e o comprovante COMMIT aparece (verificação 14).
- **Aborto presumido da recuperação:** ganha comprovante ABORT (verificação 17).

Cada evento foi publicado uma vez, inclusive com transferências novas no meio da drenagem (verificação 18). Com `OUTBOX=0`, o evento se perde de novo (verificação 20).

**4. Containers × serverless no ICEIBank. Por que o 2PC seria uma má ideia numa função serverless?**

| | Coordenação (containers) | Comprovante (serverless) |
|---|---|---|
| Estado | Precisa de estado durável local (arquivo de estado, relógio, votos) e de memória entre requisições (Bully, heartbeat) | Sem estado: o que importa fica no S3 e no DynamoDB |
| Execução | Processo sempre no ar, com endereço fixo, porque participantes perguntam `/2pc/status` à coordenadora gravada | Roda só quando chega mensagem; escala por mensagem; custo por uso |
| Latência | Baixa e previsível, no caminho crítico do cliente | A partida a frio não importa, porque está fora do caminho crítico. A 1ª execução levou 7,0 s da transferência até o comprovante no S3 (relatório; 9,4 s numa execução anterior) |
| Operação | Três réplicas, eleição, volumes, `restart: on-failure` | Nada para gerenciar; o provedor escala |

O 2PC seria uma má ideia numa função serverless:
- **Instância efêmera e sem disco durável.** A coordenadora precisa gravar a decisão e, ao voltar, recuperar e reentregar. Uma função que morre não "volta": a próxima invocação é outra instância, sem o arquivo.
- **Sem endereço estável nem processo contínuo.** Os participantes em dúvida perguntam ao coordenador gravado, e a reentrega roda a cada 3 s. Uma função só existe enquanto atende um evento.
- **Concorrência.** Várias instâncias da mesma função poderiam coordenar ao mesmo tempo. Não há "a" coordenadora (o Bully existe justamente para isso).
- **Tempo máximo de execução e partida a frio dentro do caminho crítico.** Isso aumentaria o tempo em que os participantes ficam com dinheiro reservado (o bloqueio).

**5. O LocalStack é um emulador. Um aspecto em que a AWS real se comportaria diferente.**

**Permissões.** Na configuração padrão do LocalStack, as políticas do IAM **não são avaliadas**. A documentação diz: `ENFORCE_IAM` tem padrão `0`, e "IAM policies will have no effect to your requests". Por isso o `init.sh` (como o do roteiro) cria o papel `lambda-role` só com a política de confiança, sem nenhuma permissão, e tudo funciona aqui. Na AWS real:
- a `gerar-comprovante` levaria `AccessDenied` ao gravar no S3 e no DynamoDB e ao escrever logs;
- o *event source mapping* não conseguiria ler a fila sem `sqs:ReceiveMessage`/`DeleteMessage`;
- o SNS **não entregaria** na fila SQS sem uma política na fila permitindo `sqs:SendMessage` ao tópico. Essa falha é silenciosa: a publicação dá certo e nada chega à fila.

Outros pontos que só aparecem na AWS real:
- a latência e a partida a frio de verdade;
- os limites e o *throttling* (concorrência da Lambda, tamanho de mensagem);
- o custo de cada publicação, mensagem, invocação e requisição de API;
- a URL do API Gateway (`https://<id>.execute-api.<região>.amazonaws.com/<stage>`, sem o `_custom_id_`, que só existe no LocalStack).

## Evidências do Sprint 4

Os prints e o vídeo estão em `evidencias/sprint4/`. O `README.md` de lá explica como cada um foi feito.
- São capturas reais, com o `Get-Date` visível, feitas num container Linux com Docker e PowerShell 7.
- Os 13 prints da seção 4.2, mais o `funcionalidade-adicional.png`.
- O vídeo é uma gravação contínua do `demo-sprint4.ps1`, sem cortes, com legendas.

Os testes de ponta a ponta de cada fase, com os números citados acima, estão em `docs/sprint4/e2e/`:
- `fase1-parte-a.md`, `fase2-parte-b.md`, `fase3-parte-c.md`, `fase4-falhas.md`, `fase5-nuvem.md`, `fase6-outbox.md`;
- as regressões de cada fase.

Cada requisito do roteiro, com a sua prova, está em `docs/sprint4/REQUISITOS.md`.

## Desvios em relação ao roteiro

Os detalhes e os motivos estão em `docs/sprint4/DECISOES.md`. Os principais:

| Roteiro | O que foi feito | Por quê |
|---|---|---|
| Código de exemplo em Node.js | Python/FastAPI (`armazenamento.py`, `participante.py`, `coordenador.py`, `eventos_nuvem.py`, `transacoes.py`) | A linguagem do Sprint 1 continua (2.2) |
| Conta com `titular`, sem JWT nos comandos | `id` escolhido pelo cliente, `nomeAluno`, JWT e posse | O modelo dos Sprints 1-3; o roteiro (4.1) diz que o JWT continua |
| RabbitMQ (Sprints 2-3) | Saiu do runtime; toda transferência é 2PC, inclusive na mesma agência | O 2PC substitui o caminho de crédito que perdia dinheiro (S4-D5, S4-D6) |
| Respostas 200/422/503 | Mais 409 `EM_ANDAMENTO`, 503 `RESULTADO_INCERTO` / `COORDENADOR_INACESSIVEL` / `SEM_LIDER` e 422 `CHAVE_REUTILIZADA` | O cliente precisa saber quando repetir com a mesma chave é seguro |
| Saque acima do saldo → 400 | Acima do **disponível** → 422 (S4-D8); no `/sincronizar`, 409 `SALDO_RESERVADO` (S4-D12) | A reserva do 2PC tira dinheiro do disponível |
| Renúncia sem restrição | 409 enquanto houver transação em votação (S4-D13) | Uma líder em renúncia não pode abandonar uma votação aberta |
| 8.2: o participante resolve por consulta | Nas 3 repetições, a reentrega da coordenadora chegou antes | O participante só consulta depois de 6 s em dúvida; a consulta aparece no 4b e no 5 |
| 8.3/8.4: o cliente recebe erro | Ele recebeu 422/200, porque a líder voltou em cerca de 1 s; o 503 foi reproduzido no cenário 4b | A agência de entrada pergunta o status antes de desistir |
| 8.5: `docker compose stop` assim que cair | `docker update --restart=no` antes da falha | Com `restart: on-failure`, a líder voltava antes do `stop` |
| `eventosNuvem.js`, melhor esforço | `eventos_nuvem.py` igual (com `OUTBOX=0`), e o outbox ligado por padrão | Funcionalidade adicional (S4-D3) |
| `init.sh` para rodar uma vez | Roda de novo sem erro; cria também a 2ª função e o API Gateway (id fixo `iceibank`) | O roteiro manda rodá-lo a cada vez que o LocalStack sobe |
| 2ª Lambda livre | `consultar-comprovante` em Python, `GET /comprovantes/{txId}` | S4-D7 |
| Prints no Windows | Prints e vídeo no Linux (PowerShell 7) | O ambiente usado para as evidências não tem Windows |

## Regressão: o que continua funcionando

Rodada no fim da auditoria final (Fase 8), com o código entregue (`docs/sprint4/e2e/fase8-regressao-*.md`; detalhes em [`fase8-auditoria.md`](docs/sprint4/e2e/fase8-auditoria.md)):
- **Sprint 4:** Partes A a F e o outbox com 30/30, 27/27, 26/26, 43/43, 47/47 e 21/21.
- **Sprints 1 e 2:** login, contas, transferências locais e entre agências (agora pelo 2PC) e `mesclar_logs.py`.
- **Sprint 3:** Bully, sincronização offline, renúncia da líder, frontend web, app Flutter e app offline, todos sem falhas.
- Na primeira rodada, três verificações falharam (Fases 2 e 4, por cenários de teste que o R3 mudou, e a corrida conhecida do teste offline). Elas foram ajustadas e passaram ao rodar de novo. Está registrado no relatório.
- **Testes do backend:** 246 passam (`pytest`). Eram 230 antes da auditoria; os novos cobrem os 8 bugs, o R3 e a Lambda.
- **Testes do app:** 47 passam (`flutter test`), e o `flutter analyze` não acha nada.

## Dívidas conhecidas (não tratadas neste sprint)

- **O estado só cresce.** Coordenações, participações, lápides e chaves de idempotência nunca são apagadas, e o arquivo é regravado inteiro a cada mudança. A política de limpeza proposta está na Pergunta E1.
- **O 2PC bloqueia** enquanto a coordenadora está fora, e a nova líder não resolve as transações da antiga (Perguntas D2 e D4). Isso é próprio do protocolo; resolver exigiria um log replicado ou o 3PC.
- **Segurança:** o token interno é um segredo único, sem identidade, sem rotação e em HTTP puro (Pergunta A4). As senhas são fixas no código.
- **Na AWS real**, o papel da Lambda precisaria de políticas, e a fila, de uma política para o SNS (Pergunta F5). A fila também não tem DLQ (Pergunta F2).
- **Pontos menores das revisões** (DECISOES, "Dívidas conhecidas"):
  - uma nova líder que cai antes de repassar a transação;
  - o saque recusado (422) sem `codigo`;
  - o motivo genérico "Decisão ABORT do coordenador." no participante;
  - a corrida no teste offline.
- **Da auditoria final** ([`fase8-auditoria.md`](docs/sprint4/e2e/fase8-auditoria.md), seção 3):
  - o formato de erro varia entre as rotas (`detail`, `erro`, `mensagem`), e por isso o app e o frontend leem as três chaves;
  - há duplicação de código entre os controllers e entre os laços de fundo;
  - alguns testes dependem de `sleep`;
  - a imagem Docker roda como root e leva o `pytest`;
  - suspeitas não provadas: duas sincronizações concorrentes com o mesmo vetor, o cache de 10 s da inscrição no outbox e a reentrega sequencial.
- **Commits.** O roteiro (4.4) fala em commits "ao longo das 3 semanas". Este sprint foi feito em poucos dias (30/11 e 01/12/2026), com as datas reais nos commits, sem datas fabricadas. Os commits são pequenos e por parte, e usam as mensagens do roteiro.

# Sprint 3: eleição de líder (Bully), app Flutter e offline-first

## O que mudou em relação ao Sprint 2

- **Eleição de líder (Bully).** As 3 agências elegem a de maior ID ativa, com as
  mensagens ELEICAO e COORDENADOR por HTTP, protegidas por um JWT de serviço.
  `GET /bully/lider` é público.
- **Heartbeat e failover.** A cada 3 s, cada agência pergunta à líder se ela está viva.
  Se não responde (timeout de 1 s), elege outra. Cada liderança tem uma **época**, igual
  nas 3 agências, que descarta anúncios atrasados.
- **Histórico de lideranças.** `historico_lideranca.py` junta os logs das 3 agências.
- **Sincronização offline no backend.** `POST /contas/{id}/sincronizar` compara o vetor
  que o app conhecia com o vetor **da conta** e responde 409 quando ela mudou. Toda
  resposta de conta traz `vetorAtual`. Depósito, saque e sincronização aceitam
  `Idempotency-Key`.
- **App Flutter.** Login, contas das 3 agências, saldo, depósito, saque, transferência
  e um painel da líder que se atualiza sozinho. Funciona offline: cache, fila de
  pendências, sincronização automática e tratamento visível do 409.
- **Funcionalidade adicional:** renúncia da líder, pedida por um operador.

## Como ficou a arquitetura

```
 app Flutter ──HTTP──▶ agência 0 ◀─┐    ◀── ELEICAO / COORDENADOR (HTTP + JWT svc)
 (cache + fila)       agência 1 ◀─┼──▶ heartbeat GET /bully/lider a cada 3 s
 frontend web ─HTTP─▶ agência 2 ◀─┘
                          │  créditos entre agências
                          ▼
                       RabbitMQ (fila por agência + DLQ)
```

Neste sprint, a líder é só informativa: nenhuma operação do banco depende dela
(roteiro, seção 2). O app escolhe a agência de cada conta por `id % 3`.

## Funcionalidade adicional (Sprint 3): renúncia da líder

Números de `docs/sprint3/e2e/fase5-renuncia.md` (agências reais, PowerShell e app no
Flutter web).

**O que faz.** Um operador pede à líder que deixe a liderança (`POST /bully/renunciar`).
Ela passa 15 s recusando ser eleita, sem derrubar o processo. As outras percebem pelo
heartbeat e elegem a maior entre elas. No fim do prazo, ela volta a ser candidata e,
como tem o maior ID, retoma. Cada liderança nova recebe uma época nova, igual nas 3
agências. No E2E (`docs/sprint3/e2e/fase5-renuncia.md`), a 1 assumiu **1,2 s** depois do
pedido pelo PowerShell (o tempo até o próximo heartbeat dela) e a 2 retomou em **15,3 s**
(o prazo + a eleição). Pelo app, o painel mostrou a Agência 1 **3,2 s** depois do toque
(heartbeat + o polling de 3 s do app). Depósitos e saques funcionaram durante a renúncia, porque neste sprint a líder
não coordena operações do banco.

**Por que esta.** A ideia do roteiro "eleição sob demanda" foi a primeira escolha, mas
com as 3 agências no ar o Bully reelege sempre a mesma (a maior). A demonstração não
mostraria nada. A renúncia muda a líder sem derrubar ninguém. Ela também serve a uma
necessidade real (tirar a líder antes de uma manutenção), parecida com a "transferência
de liderança" do Raft.

**Como se relaciona com o Bully.** É uma extensão deliberada, com duas exceções que só
valem durante o prazo:
1. a agência que renunciou responde ELEICAO com `ok=false` ("estou viva, mas não sou
   candidata"); quem perguntou trata isso como "nenhuma maior respondeu" e assume;
2. ela aceita o COORDENADOR de uma agência de ID menor, desde que venha de uma época
   mais nova.

Fora do prazo, vale a regra do roteiro: vence a maior ID ativa.

**Casos de borda tratados (com teste):**
- a nova líder cai durante o prazo: a 0 assume;
- a agência que renunciou reinicia no meio: continua recusando pelo tempo que falta
  (lido do log), e o cooldown também; no E2E ela retomou 15,2 s depois do pedido, com o
  reinício no meio;
- o anúncio de quem assumiu se perde: ela pergunta às outras e adota a líder; nenhuma
  época se repete;
- todas as outras caem: ela encerra a renúncia antes e volta a liderar;
- pedir na agência que não é a líder: 409; logo depois de outra renúncia: 429;
  ninguém pode assumir: 409; cliente: 403; sem token: 401.

**Limitações.** O prazo é fixo. Cada renúncia custa duas trocas de líder, o custo de
eleição que a 6.4-2 discute. A senha do operador é fixa no código.

## Parte A - Bully (seção 5.5)

**1. Por que o maior ID, e não o menor? Inverter a regra seria correto?**

A regra "maior ID vence" é só uma convenção. O que o algoritmo precisa é de uma
ordem total entre os processos, conhecida por todos, para que todo mundo chegue à
mesma resposta sem votação: "o primeiro da ordem entre os vivos". Se a regra fosse
"menor ID vence" (mandar ELEICAO para os menores, e quem não ouvir resposta de
nenhum menor vira líder), o resultado seria outro, a agência 0, mas continuaria
correto, porque todas usariam a mesma regra e convergiriam para o mesmo processo.
O nome "Bully" vem justamente da agência mais forte "atropelando" as mais fracas.
O que não pode é misturar as duas regras, ou usar um critério que nem todos
conhecem igual.

**2. Vários TORNOU_LIDER na subida: bug ou comportamento esperado?**

É esperado. Na subida, cada agência começa a própria eleição sem saber das outras.
Se a 0 ou a 1 manda ELEICAO para a 2 enquanto a 2 ainda não está ouvindo a porta,
o pedido falha, e ela se declara líder. Pouco depois a 2 sobe, faz a eleição dela,
não acha ninguém maior e também se declara líder. O TORNOU_LIDER da 2, com época
maior, substitui o anterior nas outras agências.

Na subida do jeito da tarefa (3 terminais abertos com uns segundos de diferença),
o log mostra exatamente isso:

| Época | TORNOU_LIDER | Por quê |
|---|---|---|
| 1 | 0 | ainda estava sozinha |
| 2 | 1 | a 2 ainda não existia |
| 3 | 2 | maior ID; as outras aceitaram |

Foram 3 líderes e 2 trocas antes de estabilizar, com 9 mensagens HTTP de eleição e
coordenador. Quando as 3 sobem ao mesmo tempo, quase não há líder intermediária.
Nas 5 rodadas medidas houve 1 TORNOU_LIDER, da 2, e de 1 a 4 eleições iniciadas,
estáveis em cerca de 2 s. Dois motivos:
- cada agência espera um pequeno atraso com jitter antes da primeira eleição;
- se o COORDENADOR da 2 chega durante esse atraso, a agência nem faz a eleição dela.

O algoritmo garante a convergência, não que não haja líderes intermediárias.

**3. `/bully/eleicao` sem autenticação é um problema real neste projeto?**

Decidi que sim, o suficiente para proteger a rota (decisão D7).
- Hoje a líder é só informativa, então o estrago imediato é pequeno: alguém poderia disparar eleições sem parar (tráfego e eventos inúteis no log) ou anunciar uma líder falsa.
- No Sprint 4 a líder vai coordenar o 2PC. Aí uma líder falsa, ou eleições forçadas no meio de uma transação, passam a ser falha de segurança de verdade.

Por isso, `/bully/eleicao` e `/bully/coordenador` exigem um **token de serviço**:
- é um JWT `tipo=svc` de 60 s, assinado com o mesmo segredo, com `sub=agencia-N`, e a agência do token precisa ser a mesma que aparece na mensagem;
- um token de usuário é recusado (401), e o mesmo vale para um token de outra agência (403).

`GET /bully/lider` continua público, porque o app consulta. No E2E:
- sem token → 401;
- token de usuário → 401;
- svc de outra agência → 403.

Um COORDENADOR forjado de ID menor (mesmo com token válido) também é recusado: a agência de ID maior que está viva se reelege.

A funcionalidade adicional (renúncia da líder) é o único jeito de uma **pessoa** mexer
na liderança, e por isso ela tem a mesma preocupação:
- só o usuário com papel `operador` pode pedir (`POST /bully/renunciar`); um cliente
  recebe 403 e sem token é 401 (E2E de `docs/sprint3/e2e/fase5-renuncia.md`);
- o abuso que esta resposta cita, "disparar eleições sem parar", é barrado pelo
  cooldown (429 com `Retry-After`: a mesma agência só renuncia de novo 30 s depois
  do fim da anterior) e pelo 409 quando ninguém mais pode assumir;
- a senha do operador (`senha-operador`) está fixa no código, como as dos clientes:
  serve para a demonstração, não para produção;
- no Sprint 4, a renúncia teria de esperar (ou recusar) enquanto houver um 2PC aberto.

Limitações que continuam valendo:
- o segredo é compartilhado e a comunicação é HTTP sem TLS;
- quem tem o segredo pode tudo.

## Parte B - Heartbeat e failover (seção 6.4)

**1. Heartbeat de 100 ms vs 60 s.**

Um intervalo curto detecta a queda rápido, mas custa caro:
- Com 100 ms, cada agência faria 10 requisições por segundo à líder. A líder (e a rede) passariam a gastar tempo só respondendo "estou viva".
- Qualquer lentidão momentânea seria confundida com queda mais vezes, gerando eleições desnecessárias.

Um intervalo longo é barato, mas o sistema fica até 60 s achando que tem uma líder
que já morreu. No Sprint 4, isso significaria transações paradas esperando um
coordenador que não existe.

Medimos com os 3 s do roteiro:
- **Líder morta (SIGKILL).** As outras duas ficaram estáveis na nova líder entre 0,2 s e 2,9 s, em 10 quedas (duas execuções de 5, médias de 1,9 s e 1,3 s: `fase1-bully.md` e `fase5-regressao-bully.md`). A porta recusa a conexão na hora, então a detecção depende só de quando cai o próximo heartbeat (entre 0 e 3 s), mais a eleição.
- **Líder congelada (SIGSTOP).** O processo existe, mas não responde. A troca levou 4,8 s e 2,1 s (duas execuções): entra também o timeout de 1 s, e a espera pelo próximo heartbeat varia de 0 a 3 s.
- **Heartbeat de 0,5 s** (`BULLY_HEARTBEAT_S=0.5`). O failover caiu para 0,4–0,5 s (duas execuções de 3), com 6 vezes mais requisições.

Na nossa implementação o custo do heartbeat em regime é de cerca de 4 GET a cada
3 s nas 3 agências. A líder também confere a própria liderança (regra 4b das
DECISOES).

Um heartbeat bem-sucedido não grava evento nem mexe no relógio (critério AC-HB, verificado em 10 s de heartbeats). O custo dele fica só na rede.

**2. A agência que volta "toma" a liderança: é desejável?**

No Bully puro é obrigatório: a maior viva sempre vence. Na prática, nem sempre é
desejável. A troca acontece mesmo quando a líder atual funcionava bem, e cada troca
tem custo:
- uma rodada de eleição;
- uma nova época;
- um período curto em que agências diferentes podem ter visões diferentes.

No Sprint 4 o risco é maior. Se a troca cair no meio de um 2PC coordenado pela
líder antiga, a transação pode ficar sem coordenador ou com dois coordenadores. Por
isso sistemas reais preferem estabilidade: só trocam de líder quando a atual falha
(como o Raft, com mandatos), ou usam prioridade com histerese. Aqui o
comportamento ficou como o roteiro pede, e a época permite saber qual liderança é
a mais nova.

**3. Rede lenta acima de 1 s com o mesmo TIMEOUT.**

A agência confunde "lenta" com "morta":
- o heartbeat acha que a líder caiu e começa uma eleição;
- a eleição acha que ninguém maior respondeu e a agência se declara líder, mesmo com a líder verdadeira viva.

O resultado é uma troca de líder desnecessária, e por um tempo podem existir duas
"líderes". Duas reproduções:
- **Teste unitário** `test_rede_lenta_acima_do_timeout_parece_queda`: atraso de 0,5 s com timeout de 0,2 s gera LIDER_NAO_RESPONDEU sem queda nenhuma.
- **E2E**: a líder 2 ficou viva mas parada por 6 s (SIGSTOP e SIGCONT). As outras confundiram lenta com morta, a 1 se elegeu, e quando a 2 voltou ela retomou a liderança. Foram 2 TORNOU_LIDER sem nenhuma agência ter caído.
- **Quanto tempo de lentidão basta?** Pela lógica do código, de 2 s a 5 s, conforme o momento. A pausa precisa durar mais que a espera pelo próximo heartbeat (0 a 3 s), mais o timeout dele (1 s), mais o timeout da ELEICAO que a 1 manda à própria 2 (1 s). Se a 2 volta antes disso, ela responde OK à ELEICAO e só se reanuncia, sem troca de líder. Foi o que aconteceu em execuções do teste com pausas de 3,5 s e 4,5 s (vi nos logs, mas esses relatórios não foram guardados); por isso o teste passou a usar 6 s, acima do pior caso.

O sistema se recupera porque, quando a lentidão passa:
- o COORDENADOR de ID menor é recusado pela agência maior que está viva;
- o heartbeat da líder pergunta às outras e percebe uma época mais nova;
- com isso volta a valer a maior viva.

Formas de diminuir o problema:
- timeout maior que a latência normal, com folga;
- exigir algumas falhas seguidas antes de declarar a queda;
- timeouts separados para "detectar queda" e para "esperar resposta da eleição".

Nenhuma delas elimina o problema: em rede assíncrona não dá para distinguir com
certeza lento de morto.

## Parte C - Histórico (seção 7.3)

**1. Quantas trocas na tempestade da subida, e qual o custo?**

Depende de como as agências sobem.

**Subindo em 3 terminais com uns segundos de diferença** (como na tarefa), o
`historico_lideranca.py` mostrou:
- 3 eleições iniciadas;
- 3 TORNOU_LIDER, na ordem 0 → 1 → 2;
- **2 trocas** de líder antes de estabilizar;
- 9 mensagens HTTP de eleição e coordenador.

**Subindo as 3 ao mesmo tempo**, em 5 rodadas, houve 0 trocas: só a 2 se declarou.
Mesmo assim houve de 1 a 4 eleições iniciadas.

O resultado final não muda, mas há custo real:
- mensagens extras (ELEICAO, COORDENADOR e as respostas);
- eventos extras no log;
- avanço do relógio vetorial;
- um período em que agências diferentes podem apontar líderes diferentes.

Esse período foi de 1,5 a 2 s na subida, contado desde o lançamento dos processos.
Um cliente que consulte a líder nesse intervalo pode receber respostas diferentes
de agências diferentes, e é esse caso que o painel do app precisa tratar (pergunta
8.3-2).

## Parte D - App Flutter (seção 8.3)

Os números vêm de `docs/sprint3/e2e/fase3-app.md` (app compilado para web,
dirigido no Chromium contra as agências reais).

**1. Com que frequência consultar `/bully/lider`, e que trade-off isso envolve?**

O app consulta a cada **3 s**, com **timeout de 1,5 s** por agência (decisão D18).
O raciocínio:
- **Não adianta ser bem mais rápido que o próprio sistema.** As agências levam de
  0,2 s a 2,9 s para eleger a nova líder depois de uma queda (heartbeat de 3 s,
  medido na Parte B). Consultando a cada 0,5 s, o app veria a mudança no máximo uns
  segundos antes e faria 6 vezes mais requisições, gastando bateria e dados móveis.
- **Mais lento deixaria o painel desatualizado.** Com 30 s, ele mostraria uma líder
  que caiu há meio minuto.

No E2E, o painel trocou sozinho da Agência 2 para a 1, sem ninguém tocar na tela.
No E2E do app (`docs/sprint3/e2e/fase3-app.md`), a troca levou **3,3 s** depois de
derrubar a líder. Esse tempo é a eleição no backend (0,2 s a 2,9 s, medido na Parte B) mais a espera
até o próximo ciclo do app (até 3 s). O painel também mostra que atualiza sozinho:
o contador "consulta automática nº N" sobe a cada 3 s.

O custo é de 3 GET a cada 3 s, porque o app consulta as 3 agências ao mesmo tempo
(D18). Num celular, o custo real de bateria é manter o rádio acordado, e qualquer
intervalo abaixo de uns 10 s faz isso. Por isso o polling para em segundo plano e
ao sair da sessão. Uma melhoria possível seria um intervalo adaptativo: perto de
1 s durante uma eleição ou divergência, e 10 s com a liderança estável.

Três cuidados reduzem o custo:
- a próxima consulta só é agendada quando a atual termina, então nunca há duas ao
  mesmo tempo;
- o polling **pausa com o app em segundo plano** (ciclo de vida do Flutter);
- o timeout curto evita ficar preso esperando uma agência que caiu.

**2. E se duas agências derem líderes diferentes na transição?**

O app consulta as 3 agências em cada ciclo e mostra a visão de cada uma, por
exemplo "Ag0: a líder é a 2 · Ag1: a líder é a 1". Quando elas discordam, aparece
o selo "divergência", com o aviso "Agências discordam por um instante (eleição em
curso)". A líder exibida é a da resposta com a **maior época** de liderança, ou seja, a
eleição mais recente. Em empate, vale a agência que foi a fonte da última vez. Uma
agência atrasada, que ainda não soube da eleição, não "ganha" de uma que já sabe.

Se a líder informada é justamente a agência que não respondeu, o app avisa "A líder
2 não responde: aguardando nova eleição".

Isso não chega a ser um problema real, porque se resolve sozinho. O heartbeat das
agências corrige a visão em poucos segundos, e uma liderança com época maior
substitui a anterior. Na próxima consulta, todas concordam. Nos testes de unidade
do app esse caso aparece explicitamente (agência 0 dizendo 2 e agência 1 dizendo
1). Seria um problema se a líder **coordenasse** operações, como no 2PC do Sprint
4: aí o cliente precisaria usar a época mais nova, não a primeira resposta.

**3. O que muda entre o app Flutter e o frontend web do Sprint 1?**

O que foi reaproveitado (os conceitos):
- a separação **MVC**:
  - `api.js` e `model.js` viraram `lib/data/api.dart` e `lib/config`;
  - `controller.js` virou os `ChangeNotifier` de `lib/state`;
  - `view.js` e o HTML viraram os widgets de `lib/ui`;
- o login com JWT e o cabeçalho `Authorization: Bearer`;
- o tratamento visível de erros, com a mensagem `detail` da agência;
- 401 levando de volta ao login;
- as mesmas rotas REST.

O que precisou ser pensado de outro jeito por ser mobile:
- **Endereço.** No emulador, `localhost` é o próprio emulador. O PC é `10.0.2.2`, e
  o app tem uma tela de configuração de host e OFFSET.
- **Escolha da agência.** O web tinha um seletor de "porta de entrada". No celular
  isso seria confuso, então o app descobre sozinho a agência de cada conta
  (`conta % 3`) e junta as contas das 3 (`GET /contas`).
- **Sessão persistida.** O token fica no armazenamento local (Hive) e o app reabre
  logado.
- **Ciclo de vida.** O app pausa o polling em segundo plano, por bateria e dados.
- **Rede instável.** Erro de rede é separado em "não chegou" e "talvez tenha
  chegado". Isso é a base do modo offline da Parte F, e é por isso que toda
  operação leva uma `Idempotency-Key`.
- **Navegação.** O web troca de aba numa página só. No app há telas empilhadas
  (lista → conta), e quando a sessão expira é preciso fechar as telas abertas para
  o login aparecer. Esse foi um bug que o E2E encontrou e que foi corrigido.

## Parte E - Sincronização no backend (seção 9.6)

Os números vêm de `docs/sprint3/e2e/fase2-sync.md`, uma execução real com as 3
agências e o RabbitMQ.

**1. Por que comparar o vetor e não só o saldo?**

Porque o saldo pode voltar ao mesmo valor depois de mudar. No E2E, a conta 0 tinha
R$ 110,00 quando o app a leu. Em seguida houve um depósito de 10 e um saque de 10,
e o saldo continuou R$ 110,00. Comparando só o saldo, o app acharia que nada mudou
e aplicaria a operação pendente em cima de um histórico que ele não conhece.

O vetor da conta foi de `[18, 11, 8]` para `[20, 11, 8]`: duas posições a mais,
uma por alteração. O sync com o vetor antigo recebeu 409 (relação `ANTES`).

O vetor detecta **que houve alteração** (quantas e de qual agência), não só o
resultado final. Além disso, `comparar` diz se o vetor do app é ANTES (a conta
andou), DEPOIS (o app tem um vetor "do futuro", algo errado) ou CONCORRENTES. A
resposta do 409 traz essa relação no campo `relacao`.

**2. A simplificação do vetor por agência: por que existe, e o que é preciso para fazer por conta?**

Ela existe porque o relógio vetorial pertence ao **processo da agência**, não à
conta. Qualquer evento da agência avança o vetor, e por isso o exemplo do roteiro
recusa a sincronização mesmo quando a conta do app nem foi tocada.

O projeto mantém o modo do roteiro ligável (`SYNC_VETOR=agencia`, decisão D30),
então medimos com chamadas HTTP reais. Para cada causa sem relação nenhuma com a
conta 0, o app sincronizou um depósito na conta 0 usando o vetor que tinha lido
antes:

| Causa (nada a ver com a conta 0) | Vetor da agência (roteiro) | Vetor da conta (nosso) |
|---|---|---|
| criar outra conta na agência 0 | 409 | 200 |
| depósito em outra conta, da mesma dona | 409 | 200 |
| crédito em outra conta vindo da agência 1 pelo RabbitMQ | 409 | 200 |
| eleição de líder (a 2 cai e volta) | 409 | 200 |

Num banco de verdade, com milhares de contas por agência, o modo do roteiro daria
409 em quase toda sincronização. Na tarefa 9.5, o próprio depósito direto já muda a
conta, então os dois modos dão o mesmo resultado: 409 e depois sucesso com o vetor
devolvido.

Para fazer por conta, que foi o que implementamos (D21):
- cada conta guarda o vetor do **último evento que a alterou**;
- **todo** caminho que muda saldo precisa carimbar a conta: criar, depositar, sacar,
  sincronizar, débito e crédito de transferência local, crédito remoto do RabbitMQ
  e estorno;
- o GET e todas as respostas de conta devolvem esse vetor;
- o `/sincronizar` compara com ele.

Esquecer um desses caminhos é o risco: a conta mudaria sem o vetor mudar, e um
sync antigo passaria. Por isso há um teste para cada caminho.

Na prática, comparar "igual ou diferente" por conta funciona como um número de
versão (controle de concorrência otimista, como um ETag). O vetor guarda mais
informação: qual agência causou a mudança e a relação causal. Um passo além seria
aplicar sem 409 as operações que comutam, por exemplo dois depósitos, e só recusar
saques que dependem do saldo.

**3. O que o app deve fazer com o 409?**

Decisão D12, implementada na Parte F: **perguntar à pessoa usuária**. O app:
- marca a pendência como "em conflito", com aviso visível;
- atualiza o cache com o saldo e o vetor reais, que vêm em `contaAtual` e `vetorAtual`;
- mostra "saldo real agora: X; sua operação: depósito de Y";
- oferece duas opções: **Reaplicar**, que reenvia com o vetor novo, e **Descartar**.

Descartar automaticamente perde a intenção da pessoa sem ela saber. Reaplicar
automaticamente aplica dinheiro sem ela rever a situação. Num banco, um saque
reaplicado às cegas sobre um saldo que mudou é exatamente o erro que a detecção de
conflito existe para evitar. Um 400 no sync (por exemplo, saldo insuficiente) não
é conflito: a pendência vai para "erro", com a mensagem da agência, e não é
retentada.

## Parte F - App offline-first (seção 10.3)

Os números vêm de `docs/sprint3/e2e/fase4-offline.md`: app compilado para web,
modo avião simulado com `setOffline` do Chromium, agências reais. O modo avião de
verdade no emulador ainda precisa ser conferido (`docs/sprint3/ANDROID-SMOKE.md`).

**1. Qual biblioteca de armazenamento local, e por quê?**

**`hive_ce`** (decisão D9), um banco chave-valor em Dart puro, com uma caixa
(`box`) para o cache de contas e outra para a fila, **separadas por usuário**
(`cache_<usuario>`, `fila_<usuario>`).

O motivo principal: o app precisava rodar em **Android e na web**, porque os
testes de ponta a ponta usam o Flutter web no Chromium. Alternativas consideradas
(dados do pub.dev em 10/11/2026):
- **`hive` original:** a mesma ideia, mas sem publicação desde 30/06/2022. O
  `hive_ce` é o fork mantido e compatível.
- **`sqflite`:** SQL de verdade, mas não roda na web.
- **`drift`:** SQL tipado e roda na web, mas lá exige `sqlite3.wasm` e um worker.
  Seria peso demais para guardar algumas contas e uma fila.
- **`shared_preferences`:** não é um banco, só pares soltos de texto.

O que é guardado é pequeno e simples: para cada conta, o saldo, o `vetorAtual` e a
hora da última atualização; para cada pendência, conta, tipo, valor, o vetor
conhecido, a `Idempotency-Key` e o estado. Não há consulta complexa, então um
banco chave-valor basta. Na web, o Hive grava no IndexedDB: o E2E recarregou a
página com uma pendência na fila e ela continuou lá e sincronizou depois.

**2. Na tarefa 5, o que aconteceu na tela quando a sincronização foi recusada?**

No E2E, o app ficou offline com um depósito de R$ 10,00 pendente sobre um saldo de
R$ 130,00. Nesse meio tempo, a conta recebeu R$ 50,00 por fora (o mesmo efeito do
frontend web ou do `Invoke-RestMethod`). Quando a rede voltou, a agência respondeu
409 e a tela mostrou:
- a pendência mudou de "pendente de sincronização" para **"em conflito: não
  aplicada"**, em vermelho, com a frase "Conflito: a conta 0 mudou enquanto o app
  estava sem conexão. A operação não foi aplicada.";
- logo abaixo, o **estado real**: "Saldo real agora: R$ 180,00 · sua operação:
  depósito de R$ 10,00", o vetor que o app conhecia contra o vetor atual da conta
  (no E2E, [9, 2, 4] × [10, 2, 4]) e a hora da recusa;
- o saldo da tela passou a ser o real (R$ 180,00), e o saldo provisório deixou de
  contar a operação recusada;
- dois botões: **Reaplicar** e **Descartar**.

Reaplicar abre uma confirmação com o resultado ("Saldo real: R$ 180,00. Depois:
R$ 190,00."). No teste, confirmar levou o saldo a R$ 190,00. Em outro conflito,
Descartar removeu a pendência sem aplicar nada.

Por que assim: **nada é aplicado sem a pessoa saber** (decisão D12). O 409 quer
dizer "a conta mudou desde que você olhou". Num depósito, reaplicar quase sempre é
o certo, mas num saque pode não ser: se o outro canal foi um saque grande, a
pessoa pode desistir. Um retry automático tomaria essa decisão por ela. Reaplicar
é uma decisão nova, então vai com uma **chave de idempotência nova** e o vetor que
veio no 409. As pendências seguintes da mesma conta ficam esperando a decisão,
porque a ordem importa e o vetor de cada uma vem da anterior.

**3. Que risco a UI otimista traz para um banco, e como o design reduz?**

O risco é a pessoa **acreditar num saldo que não existe**: ela vê R$ 125,00, conta
com esse dinheiro e só depois descobre que a operação foi recusada, ou que um saque
deixaria a conta negativa. Outro risco é a operação ser **aplicada duas vezes**
quando a resposta se perde e o app reenvia.

O que o app faz:
- **Saldo provisório separado do saldo confirmado.** Nas duas telas (lista e
  conta), o número grande é o "Saldo confirmado pela agência". O provisório aparece
  embaixo, em laranja: "Saldo provisório: R$ 125,00 (com 1 operação pendente de
  sincronização)". Cada pendência tem seu cartão com o estado, e o aviso de
  "guardado como pendente" sai em laranja com um relógio, não em verde.
- **Confirmação do envio.** Quando a fila sai, a conta mostra "Depósito de R$ 25,00
  sincronizado às 14:19:25 · saldo confirmado R$ 125,00" (E2E da Fase 4).
- **Saque offline limitado ao saldo provisório.** No teste, um saque de R$ 500,00
  com provisório de R$ 130,00 foi bloqueado na hora.
- **Transferência não vai para a fila** (decisão D8). Ela mexe em duas contas,
  talvez em duas agências, e o crédito vai pelo RabbitMQ. Offline, o app diz
  "Sem conexão: transferência precisa da agência no ar".
- **Exatamente uma vez.** Toda operação recebe uma `Idempotency-Key` quando a pessoa
  confirma, e a mesma chave vai na fila. Se a agência aplicou e a resposta se
  perdeu, o reenvio recebe a resposta original e não aplica de novo (teste "timeout
  no envio online" e checagem de saldo no fim do E2E).
- **Fila persistida antes do envio.** Cada pendência é gravada no Hive antes da
  primeira tentativa. Se o app fechar no meio, ela volta como pendente.
- **Recusa visível.** Conflito (409) e erros como saldo insuficiente (400) ficam na
  tela até a pessoa decidir. Um token expirado (401) não perde a fila: a tela de
  login diz "Sua operação pendente continua guardada neste aparelho e será enviada
  sozinha depois que você entrar. Não precisa refazer.", porque refazer, aí sim,
  duplicaria.
- **Quando nem a chave garante.** O registro de chaves da agência fica em memória.
  Se ela reiniciar depois de aplicar uma operação cuja resposta se perdeu, o reenvio
  dá 409. Nesse caso o app não diz "não foi aplicada": avisa que ela pode já ter
  entrado e pede para conferir o saldo real antes de reaplicar.

Medição: entre a rede voltar e a pendência sumir, **0,2 s** no E2E (Flutter web
no Chromium). O retry periódico (a cada 5 s) cobriu o caso "rede ligada, agência
fora do ar". As revisões da fase acharam e o E2E confirmou um bug real nesse retry:
com a agência fora, ele emendava rodadas sem fim. Foi corrigido (D32).

## Evidências do Sprint 3

Os prints e o vídeo estão em `evidencias/sprint3/`. O `README.md` de lá explica cada
um. São capturas reais, com o `Get-Date` visível, feitas num container Linux. Os do app
mostram o build web no Chromium. Os testes de ponta a ponta de cada fase, com os números
citados acima, estão em `docs/sprint3/e2e/`.

## Desvios em relação ao roteiro

| Roteiro | O que foi feito | Por quê |
|---|---|---|
| Código de exemplo em Node.js | Python/FastAPI: `bully.py`, `historico_lideranca.py`, `comparar()` | A linguagem do Sprint 1 continua (roteiro, 2.2) |
| `/bully/eleicao` e `/bully/coordenador` abertos | Exigem JWT de serviço (`tipo=svc`) | Resposta da 5.5-3; os comandos do roteiro só usam o `GET`, que continua público |
| A líder "não verifica nada" (6.1) | A líder também pergunta às outras a cada heartbeat | Sem isso, duas líderes ficavam para sempre depois de um congelamento (D28, regra 4b) |
| `GET /bully/lider` devolve `idAgencia` e `liderAtual` | Mais `epoca`, `emEleicao` e os campos da renúncia | A época evita anúncios atrasados; o app mostra eleição e renúncia |
| Vetor da agência no `/sincronizar` (9.3) | Vetor da **conta** (D21); `SYNC_VETOR=agencia` reproduz o roteiro | Com o vetor da agência, qualquer evento de outra conta dava 409 (medido na 9.6-2) |
| `/sincronizar` sem autenticação | JWT + posse (401/403) | O mesmo de todas as rotas de conta desde o Sprint 1 |
| Tipo inválido → 400 | 422 | Validação do FastAPI, igual ao resto da API |
| Transferência no sincronizar "fica por sua conta" (9.3) | O backend aceita (`tipo=TRANSFERENCIA`); o app não põe transferência na fila | Mexe em duas contas e o crédito vai pelo RabbitMQ (D8, D25) |
| Commits com o `git add` das evidências | Código commitado em cada fase; prints e vídeo num commit próprio no fim | Os prints oficiais precisam do sistema inteiro pronto |
| App no emulador Android, prints no Windows | Prints e vídeo no Linux, app no build web | O ambiente usado para gerar as evidências não tem Android nem Windows |

## Regressão: o que continua funcionando

- O cenário dos Sprints 1 e 2 (login, contas, transferências locais e entre agências
  pelo RabbitMQ, DLQ, `mesclar_logs.py`, `ver_filas.py`) passou 38/38 com o Bully
  ligado (`docs/sprint3/e2e/fase5-regressao-s1-s2.md`).
- O frontend web passou 16/16 (`fase5-regressao-frontend-web.md`).
- Testes do backend: 142 passam (`pytest`). Testes do app: 45 passam (`flutter test`).

## Dívidas conhecidas (não tratadas neste sprint)

- Contas e o registro de chaves de idempotência ficam **em memória**. Uma agência que
  reinicia perde as contas, e um reenvio depois disso pode dar 409. O app avisa ("pode já
  ter sido aplicada").
- O token fica no Hive **sem criptografia** (não usei `flutter_secure_storage`).
- Senhas fixas no código, segredo do JWT compartilhado e HTTP sem TLS.
- O cache e a fila do app são por usuário, mas na web duas abas do mesmo usuário
  podem enviar a mesma fila (a chave de idempotência evita duplicar).
- A renúncia tem prazo fixo, e cada uma custa duas trocas de líder.

# Sprint 2: mensageria e relógio vetorial

## O que mudou em relação ao Sprint 1

| Assunto | Sprint 1 | Sprint 2 |
|---|---|---|
| Crédito entre agências | `POST /contas/{id}/creditar-remoto` (REST, síncrono) | mensagem na exchange `iceibank.eventos`, consumida pela agência de destino |
| Resposta da transferência | 200 = crédito já aplicado no destino | 200 = o broker confirmou a mensagem (o crédito vem depois) |
| Destino fora do ar | 502 e débito pendurado | 200, a mensagem fica retida na fila durável |
| Relógio | Lamport (um inteiro) | vetorial (um contador por agência) |
| Log de eventos | `timestampLamport` | `timestampVetorial` (e `messageId` ligando débito e crédito) |
| `/health` | `lamport` | `vetor` |
| Token de serviço (`svc`) | usado na chamada entre agências | removido (não há mais chamada HTTP entre agências) |
| `mesclar_logs.py` | ordena por Lamport | ordem causal, pares concorrentes e pares causais |

O que continua igual: particionamento (`id % 3`), JWT com autorização por posse,
o frontend e a idempotência por `Idempotency-Key`.

## Como ficou a arquitetura

- **Topologia:** exchange `iceibank.eventos` (topic, durável). Uma fila durável por
  agência (`fila-agencia-N`), ligada pela routing key `agencia.N.creditar`. Mensagens
  `persistent`. Para a funcionalidade adicional, cada fila tem como dead-letter
  exchange a `iceibank.dlx`, e cada agência tem uma `fila-agencia-N.dlq`.
- **Todas as agências declaram todas as filas ao subir.** Assim, se uma agência ainda
  nunca subiu, a mensagem para ela também fica retida, em vez de ser descartada por
  falta de fila.
- **Publicação:** o canal usa publisher confirms e `mandatory`. O `publicar` só
  termina quando o broker confirma. Se não confirmar (broker fora do ar, sem rota ou
  timeout de 5 s), a origem estorna o débito, registra `TRANSFERENCIA_ESTORNADA` e
  responde 503. Por isso 200 quer dizer "o broker aceitou a mensagem".
- **Consumidor:** roda no mesmo event loop do FastAPI (começa no `lifespan`). Isso
  mantém a premissa que o projeto já tinha: o saldo muda sem `await` no meio, então
  não precisa de lock. Com `pika` numa thread eu teria que proteger saldo,
  idempotência e relógio.
- **Relógio vetorial:** `services/vetorial.py`, com as três regras do roteiro e a
  função `comparar` (ANTES, DEPOIS, IGUAIS ou CONCORRENTES). Cada agência também
  reconstrói o vetor a partir do próprio log ao subir (ver "Decisões extras").
- **Mensagem:** `messageId`, `idConta`, `valorCentavos` (inteiro), `vetorEnvio`,
  `origemAgencia`, `idOrigem` e `idDestino`.
- **Idempotência adaptada:** a `Idempotency-Key` do cliente vira o `messageId` (sem
  chave, gero um UUID). O consumidor ignora um `messageId` já creditado. O estado
  `FALHOU` e o 502 do Sprint 1 saíram, porque não existe mais falha síncrona. Se a
  transferência falha de verdade (estorno), a chave é liberada para o cliente tentar
  de novo.

## Decisões extras (além do roteiro)

- **Relógio reconstruído a partir do log.** Na primeira execução real percebi que, ao
  reiniciar, a agência voltava a contar do zero (o vetor fica só em memória), e um
  evento novo dela parecia concorrente com os que ela mesma registrou antes. O log
  sobrevive ao reinício, então ao subir a agência assume o máximo dos vetores
  gravados. Sem isso, a análise de concorrência ficava errada.
- **O consumidor valida a mensagem** (conta pertence à agência, valor inteiro e
  positivo, vetor com o tamanho certo). Um valor negativo debitaria a conta, e quem
  publica na exchange não passa por JWT (ver a pergunta 3 da Parte C).
- **Estorno com evento.** O débito desfeito (destino local inexistente ou falha ao
  publicar) agora deixa um evento `TRANSFERENCIA_ESTORNADA` no log. No Sprint 1 o
  extrato mostrava um débito que tinha sido desfeito sem rastro.
- **`origem == destino` é rejeitado** com 400.
- **XSS no extrato corrigido** no frontend (monta a tabela com `textContent` em vez
  de `innerHTML`). Testei no navegador com um `nomeAluno` malicioso.

## Funcionalidade adicional (Sprint 2): dead-letter queue com retry

O que faz: quando o consumidor não consegue aplicar o crédito (por exemplo, a conta
não existe), ele não descarta a mensagem. Ele repete a entrega até 3 vezes
(republicando a mensagem com o contador `x-tentativas` e esperando 1 s entre as
tentativas). Na terceira falha, a mensagem sai da fila principal com `nack` sem
requeue, o broker a encaminha pela `iceibank.dlx` e ela fica em
`fila-agencia-N.dlq`. Mensagem inválida (JSON quebrado, valor inválido, conta de
outra agência) vai direto para a DLQ, porque repetir não adianta. Cada tentativa vira
um evento `CREDITO_REMOTO_FALHOU` (com a tentativa e o motivo) e o fim vira
`CREDITO_REMOTO_DLQ`.

Por que escolhi: é a que resolve o problema que o próprio roteiro faz a gente
encontrar. No cenário da seção 7.4 o crédito para uma conta que sumiu no reinício
seria apenas registrado e perdido. Com a DLQ, a mensagem fica guardada para ser
reprocessada ou compensada depois.

O que ela **não** faz: não estorna o débito da origem. O dinheiro continua fora da
conta de origem enquanto a mensagem estiver na DLQ. Compensar isso automaticamente é
uma Saga, e fica para o Sprint 4.

A política (`processar_com_politica`) é uma função só, usada pelo broker real e pelo
broker de teste, então os testes cobrem a mesma lógica que roda no RabbitMQ. Evidência:
`evidencias/sprint2/dlq.png`. Testes: `tests/test_dlq.py`.

## Parte B - Relógio vetorial (seção 6.4)

1. Com 3 agências o vetor tem 3 posições. Se o sistema crescesse para 10 agências,
o que aconteceria com o tamanho do vetor anexado a cada mensagem? Isso é um problema?

O vetor teria 10 posições, e esse tamanho cresce linearmente com o número de
agências (e todo evento gravado no log também carrega o vetor inteiro). Com 10
inteiros por mensagem isso não é problema, são alguns bytes. O problema aparece
quando o número de processos é grande ou muda o tempo todo (centenas ou milhares de
nós, ou nós entrando e saindo): cada mensagem e cada evento passam a carregar um
vetor enorme, e todo mundo precisa concordar sobre qual posição é de quem. Nesses
casos usam-se variações, como enviar só as posições que mudaram, vetores de versão
com "pontos" (dotted version vectors) ou relógios que se adaptam à entrada e saída
de nós (interval tree clocks). Aqui o número de agências é fixo (`NUMERO_AGENCIAS`
em `config.py`), então o vetor simples serve.

2. Dado V1 = [3, 1, 0] e V2 = [3, 2, 0], qual aconteceu primeiro?

O evento de V1 aconteceu antes. Comparando posição a posição: 3 ≤ 3, 1 ≤ 2 e 0 ≤ 0.
Então V1 ≤ V2 em todas as posições, e os vetores são diferentes (a posição 1 é
menor em V1). Portanto V1 → V2 (V1 é causa possível de V2, ou seja, V2 "já sabia"
de tudo que V1 sabia). O `comparar` do código devolve `ANTES` para esse par, e
isso está no teste `test_comparar_exemplo_6_4_pergunta_2`.

3. Dado V1 = [3, 1, 0] e V2 = [1, 3, 0], qual aconteceu primeiro?

São concorrentes. Na posição 0, V1 tem 3 e V2 tem 1, então V1 não é ≤ V2. Na posição
1, V1 tem 1 e V2 tem 3, então V2 não é ≤ V1. Como nenhum domina o outro, nenhum
evento conhecia o outro: não existe relação de causa e efeito entre eles. O
`comparar` devolve `CONCORRENTES` (teste `test_comparar_exemplo_6_4_pergunta_3`).

## Parte C - Publish/Subscribe (seção 7.5)

Os resultados abaixo vêm de uma execução real com 3 agências (uvicorn) e o
CloudAMQP, no dia 05/10/2026, e estão reproduzidos pelo `demo-sprint2.ps1` e pelos
prints em `evidencias/sprint2/`. As mesmas situações estão nos testes
automatizados (`tests/test_mensageria.py`, `tests/test_dlq.py`).

**Caminho feliz** (`evidencias/sprint2/transferencia-assincrona.png`): a conta 0
(agência 0) transferiu R$ 30 para a conta 1 (agência 1). A origem respondeu 200 com
"Transferência publicada para a agência de destino (entrega assíncrona)", e o destino
creditou ao consumir a mensagem. Os vetores ficaram assim:

```
agencia-0  [2,0,0]  TRANSFERENCIA_DEBITO
agencia-0  [3,0,0]  TRANSFERENCIA_PUBLICADA        (ao_enviar)
agencia-1  [3,2,0]  TRANSFERENCIA_CREDITO_REMOTO   (ao_receber: max([0,1,0],[3,0,0]) = [3,1,0], +1 na posição 1)
```

1. No passo 4, o que aconteceu exatamente quando a Agência 1 voltou? Se a mensagem
"sumiu", foi por falha da mensageria ou por outro motivo?

Com a agência 1 fora do ar, a transferência de R$ 20 respondeu 200 e a mensagem
ficou retida: o `ver_filas.py` mostrava 1 mensagem pronta em `fila-agencia-1` e
nenhum consumidor. Quando a agência 1 voltou, ela conectou, consumiu a fila e a
mensagem **foi entregue**. O log dela mostrou o crédito falhando com o motivo
"conta nao encontrada": a agência reiniciou com o estado zerado, e a conta 1 existia
só na memória do processo antigo. Ou seja, a mensageria não falhou. Ela cumpriu o que
promete (não perder a mensagem enquanto a agência estava fora). O que falhou foi a
aplicação do crédito, porque as contas não são persistidas.

No log da primeira execução (antes de eu implementar a DLQ), isso virou um único
`CREDITO_REMOTO_FALHOU [5,1,0]` e a mensagem era confirmada (`ack`) e descartada:
aí ela de fato "sumia". Com a DLQ, a agência tenta 3 vezes (eventos com a tentativa
1, 2 e 3), registra `CREDITO_REMOTO_DLQ`, e a mensagem fica em
`fila-agencia-1.dlq` (o `ver_filas.py` mostra 1 mensagem lá). Enquanto isso o saldo
da conta de origem continua com o débito aplicado (R$ 50 depois das duas
transferências). Evidências: `resiliencia-fila.png` e `dlq.png`.

2. Compare com o Sprint 1: o que melhorou e o que continua sendo um problema em
aberto?

Melhorou: (a) o destino fora do ar deixou de derrubar a transferência: antes era um
502 na hora, agora a mensagem fica guardada em disco no broker (fila durável e
mensagem `persistent`) e é entregue quando a agência voltar; (b) o acoplamento
diminuiu, a origem não precisa conhecer a URL do destino nem esperar por ele, só
publica na exchange; (c) a falha de publicação é tratada (estorno e 503), então o
débito não fica pendurado por causa do broker.

Continua em aberto: "a mensagem não se perde" não é o mesmo que "o sistema está
correto". (a) O débito da origem e o crédito do destino ainda não são atômicos. Se o
crédito não puder ser aplicado, o dinheiro sai de uma conta e não entra na outra (a
DLQ guarda a mensagem, mas não compensa). (b) As contas e as chaves de idempotência
ficam em memória e somem no reinício. Isso gerou o cenário acima, e também
significa que uma mensagem reentregue depois de um reinício poderia creditar de novo
se a conta já existisse. (c) O RabbitMQ entrega pelo menos uma vez, então a
deduplicação por `messageId` é necessária, mas só vale enquanto o processo vive. (d)
200 agora só diz que a mensagem foi publicada: o cliente não sabe quando, nem se, o
crédito foi aplicado (uma confirmação de entrega resolveria). Persistência e
transações distribuídas (2PC ou Saga) ficam para o Sprint 4.

3. O consumidor processa créditos sem verificar JWT. Isso é um problema de segurança?

É uma preocupação real, mas a fronteira de confiança mudou de lugar: ela não está
mais na API HTTP, está no broker. Quem consegue publicar em `iceibank.eventos` pode
mandar um crédito para qualquer conta, sem token nenhum. No meu ambiente de
desenvolvimento, quem consegue publicar é quem tem a `RABBITMQ_URL`, que tem um único
usuário e senha usados pelas três agências (e a pessoa que tem a URL poderia até ler
as filas). Como só eu tenho essa URL, o risco é baixo aqui, mas num ambiente real
seria um problema sério: uma credencial vazada vira "imprimir dinheiro".

Para reduzir o risco: usuários e permissões diferentes por agência no broker (cada
uma só publica nas routing keys que precisa); TLS (a URL já é `amqps`); vhost
próprio; e assinatura da mensagem (por exemplo um HMAC ou um JWT de serviço dentro do
corpo, verificado no consumidor, como era o token `svc` do Sprint 1). Enquanto isso,
fiz o que dava dentro do código: o consumidor valida o conteúdo (valor inteiro e
positivo, vetor do tamanho certo, conta que pertence à agência), e o que é inválido
vai para a DLQ em vez de ser aplicado. Não implementei assinatura de mensagens.

## Parte D - Linha do tempo causal (seção 8.3)

O `mesclar_logs.py` ordena os eventos por soma do vetor (desempate por hora de parede
e agência), lista os pares concorrentes entre agências diferentes e lista os pares
causais débito → crédito ligados pelo `messageId`. A ordenação não usa só a hora de
parede de propósito: se um evento causou o outro, o vetor do primeiro é menor ou
igual em todas as posições, então a soma dele é menor e ele sempre vem antes, mesmo
que o relógio de uma máquina esteja adiantado (há teste para isso). Evidência:
`evidencias/sprint2/linha-do-tempo-causal.png`.

1. O que, no relógio vetorial, torna a comparação confiável?

O vetor guarda, para cada processo, quantos eventos dele o evento atual já conhece.
Então V1 ≤ V2 em todas as posições quer dizer que o evento 2 já conhecia tudo que o
evento 1 conhecia, ou seja, o 1 pode ter causado o 2. E se nenhum vetor domina o
outro, nenhum evento conhecia o outro. Isso vale nos dois sentidos (A aconteceu
antes de B se e somente se V(A) < V(B)). Já o Lamport comprime tudo em um número e
só garante um sentido (A antes de B implica ts(A) < ts(B)); o inverso não vale, por
isso timestamps diferentes não provavam causa. O vetor não perde essa informação
porque guarda uma contagem por processo, e as regras de `max` ao receber propagam o
conhecimento junto com a mensagem.

2. Encontre no seu teste um par classificado como concorrente. Faz sentido?

Na saída do `mesclar_logs.py` apareceram, por exemplo:

```
[agencia-0] CRIAR_CONTA [1,0,0]  x  [agencia-1] CRIAR_CONTA [0,1,0]
[agencia-0] TRANSFERENCIA_DEBITO [4,0,0]  x  [agencia-1] TRANSFERENCIA_CREDITO_REMOTO [3,2,0]
```

O primeiro par faz sentido de forma óbvia: cada agência criou uma conta por conta
própria, sem trocar mensagem, então nenhum evento pode ter influenciado o outro. O
segundo é mais interessante: o débito [4,0,0] é da segunda transferência e o crédito
[3,2,0] é da primeira. O crédito da primeira aconteceu sem que a agência 0 soubesse
do segundo débito (posição 0 do crédito é 3, menor que 4), e o segundo débito
aconteceu sem que a agência 0 soubesse do crédito da agência 1 (posição 1 do débito é
0, menor que 2). Cada um tem um pedaço de informação que o outro não tem, então são
concorrentes, mesmo sendo duas transferências da mesma conta.

O par causal certo aparece na seção de pares causais, e não na de concorrentes:
`TRANSFERENCIA_DEBITO [2,0,0]` ANTES de `TRANSFERENCIA_CREDITO_REMOTO [3,2,0]`, do
mesmo `messageId`, porque [2,0,0] ≤ [3,2,0] em todas as posições.

3. O algoritmo de comparação é O(n²). Seria um problema com milhões de eventos?

Seria. Com 1 milhão de eventos são cerca de 5 × 10¹¹ comparações de vetores, o que
é inviável de rodar numa só máquina e ainda leria tudo em memória. Para escalar:
(a) não procurar todos os pares, e sim perguntar sobre pares específicos (por
exemplo, só eventos que mexem na mesma conta, que são os que importam para
conflito); (b) dividir os eventos em janelas e por conta, comparando só dentro de
cada grupo; (c) processar em streaming, mantendo só a "fronteira" dos eventos ainda
abertos em vez do histórico inteiro; (d) usar a ordem parcial sem materializar
todos os pares, por exemplo reconstruindo o grafo de causa (envio → recebimento)
e consultando alcançabilidade; (e) paralelizar a análise por partições (MapReduce) e
(f) limitar a análise a uma amostra ou a um período. Também ajuda reduzir o custo de
cada comparação com vetores esparsos.

## Evidências do Sprint 2

Em `evidencias/sprint2/`: `transferencia-assincrona.png`, `resiliencia-fila.png`,
`linha-do-tempo-causal.png` e `dlq.png` (funcionalidade adicional).

## Regressão: o que continua funcionando

Verificado com os testes automatizados (JWT, posse, partição, contas, extrato,
idempotência local) e manualmente no frontend (login, criar contas, transferência
entre agências, extrato com vetor, painel das agências).

## Dívidas conhecidas (não tratadas neste sprint)

- Contas e chaves de idempotência só em memória (é o assunto do cenário da Parte C).
- O débito não é compensado quando o crédito vai para a DLQ (Sprint 4).
- O frontend tem a porta base 4000 fixa e ignora o `OFFSET`.
- O segredo do JWT tem um valor padrão de desenvolvimento no código.
- O `registrar` do log grava em arquivo de forma síncrona dentro de handlers async.
- Mensagens não são assinadas, e as três agências usam o mesmo usuário no RabbitMQ.
- Se o processo cai depois do débito e antes do `publicar`, o débito fica sem mensagem
  (um padrão de outbox resolveria).

---

# Sprint 1 (como foi entregue)

> Os textos abaixo descrevem o sistema do Sprint 1 (relógio de Lamport e chamada
> REST `creditar-remoto`). As partes que mudaram estão resumidas na tabela do
> Sprint 2 acima.

## Funcionalidade adicional: idempotência de transferências

O que faz: toda transferência aceita um cabeçalho `Idempotency-Key`, que é único
por operação. A agência de origem guarda o resultado dessa chave. Se a mesma
requisição chegar de novo (a pessoa clicou duas vezes, ou o navegador/rede fez um
retry), o débito não é aplicado outra vez, e ela recebe a resposta que já tinha
sido dada. Essa chave também vai junto na chamada para a agência de destino
(`creditar-remoto`), que faz a mesma checagem. Assim um retry de rede entre
agências não credita duas vezes. É idempotência dos dois lados.

Por que escolhi: débito em dobro por reenvio é um problema real e sério num banco,
e retry é algo que sempre acontece quando tem rede no meio, então combina bem com
o tema de sistemas distribuídos e ajuda a pensar na Sprint 4. Além disso é um
comportamento novo de verdade (um endpoint que passa a responder diferente quando
é reenviado), diferente de autenticação e frontend, que já são obrigatórios.

Sobre os estados: cada chave fica como `EM_ANDAMENTO` (uma cópia concorrente da
mesma operação recebe 409), `CONCLUIDA` (o reenvio devolve a resposta guardada) ou
`FALHOU`. No caso `FALHOU`, que é a falha conhecida, o reenvio não debita de novo,
ele só tenta o crédito remoto outra vez. Isso não resolve a atomicidade da falha
(o débito continua sem estorno automático, o que é assunto da Sprint 4), só
garante que a transferência aconteça no máximo uma vez para cada chave.

Evidência: `evidencias/sprint1/funcionalidade-adicional.png`.

## Parte B - Relógio de Lamport (seção 6.4)

1. Por que usar `max(contador_local, timestampRecebido) + 1` ao receber, em vez de
adotar o timestamp recebido direto?

Porque o relógio precisa respeitar a causalidade e nunca voltar para trás. Se a
agência que recebe já está num contador maior que o valor recebido, adotar o valor
recebido faria o contador diminuir, e aí eventos novos poderiam ganhar um timestamp
menor que eventos que já aconteceram antes, o que quebra a regra "se A aconteceu
antes de B, então ts(A) < ts(B)". O `max` garante que o contador não diminui, e o
`+1` garante que o evento de recebimento fica depois tanto do último evento local
quanto do envio na outra agência, porque a mensagem só chega depois de ter sido
enviada.

2. A Agência 0 está no contador 10 e recebe uma mensagem com timestamp 3. Qual o
novo valor?

`max(10, 3) + 1 = 11`. A mensagem atrasada (timestamp 3) não puxa o relógio para
baixo. O que isso mostra: agências que processam muitos eventos rápido ficam com
contadores altos, e quando falam com agências mais devagar acabam "puxando" o
relógio delas para cima (a mais lenta pula para o valor da rápida mais um). O
contrário nunca acontece, uma agência nunca é rebaixada por causa de outra mais
atrasada. Os contadores contam quantidade de eventos ordenados por causa, não tempo
de relógio de parede.

## Parte D - Transferências (seção 8.3)

1. Por que a transferência local não precisa de `ao_enviar()/ao_receber()` e a
transferência entre agências precisa?

Porque `ao_enviar`/`ao_receber` servem para ordenar eventos de processos diferentes
que trocam mensagem. Na transferência local, o débito e o crédito acontecem no
mesmo processo, já que a mesma agência é dona das duas contas. Não tem mensagem
saindo de um processo para outro, então os dois são só eventos locais
(`evento_local`), já ordenados pelo contador único daquela agência. Na
transferência entre agências existe uma mensagem REST que sai de uma agência e
chega na outra. É aí que entram a regra 2 (incrementa e manda o timestamp junto ao
enviar) e a regra 3 (`max+1` ao receber), para o crédito no destino ficar depois do
débito na origem, mesmo sendo processos separados com relógios independentes.

2. Reproduza a falha conhecida e veja o saldo da origem depois do erro. Foi
revertido? O que isso significa para a consistência?

Não foi revertido. Quando derrubo a agência de destino, a origem já aplicou o
débito local (`TRANSFERENCIA_DEBITO`) e a chamada `creditar-remoto` falha com 502
(fica registrado `TRANSFERENCIA_FALHOU` no log). O dinheiro sai da origem mas não
chega no destino, então o sistema fica inconsistente por um tempo, a soma dos
saldos das agências diminui. Não tem atomicidade, a operação não é tudo ou nada.
Num banco de verdade isso não pode acontecer, mas aqui é de propósito, para o
problema ficar visível.

3. Pensando na Sprint 4, cite duas formas de corrigir isso (em alto nível):

- 2PC (Two-Phase Commit): um coordenador pergunta para as duas agências se elas
  conseguem efetivar (fase de preparação). Só se as duas responderem que sim ele
  manda efetivar (fase de commit). Se alguma não conseguir, tudo é abortado e o
  débito nem chega a ser confirmado. Garante atomicidade, mas em troca trava
  recursos e depende do coordenador.
- Saga com compensação: a transferência vira uma sequência de passos locais, e se
  um passo falha roda-se uma ação de compensação para desfazer os passos anteriores
  (no caso, estornar o débito). É mais resistente e não trava, mas a consistência é
  eventual, tem uma janela em que o sistema fica inconsistente até a compensação
  rodar.

## Parte E - Linha do tempo unificada (seção 10.3)

O que observei na saída do `mesclar_logs.py`: dois eventos `CRIAR_CONTA`, um na
`agencia-0` e outro na `agencia-1`, ficaram com o mesmo `timestampLamport = 1`, com
horas de parede parecidas mas diferentes. Esses dois eventos são concorrentes,
nenhum influenciou o outro, cada agência criou uma conta por conta própria, sem
trocar mensagem. Nesses casos a ordem por hora de parede pode até não bater com a
ordem por Lamport, justamente porque não tem relação de causa entre eles.

1. O relógio garante que se A aconteceu antes de B então ts(A) < ts(B), mas não
garante a volta. O que isso significa na prática?

Significa que, ao ver `ts(A) < ts(B)`, não dá para afirmar que A influenciou B.
Pode ser causa de verdade, ou pode ser só coincidência de dois eventos concorrentes
que caíram nessa ordem. O relógio de Lamport dá uma ordem total que respeita a
causalidade, mas ele perde a informação de quais pares são concorrentes, porque
coloca eventos concorrentes numa ordem qualquer (só que sempre a mesma).

2. O relógio de Lamport sozinho dá para distinguir com certeza "concorrente" de
"aconteceu antes"? Por que isso motiva o relógio vetorial?

Não dá. Com Lamport, timestamps iguais sugerem concorrência, mas timestamps
diferentes não separam causa de concorrência (é o caso da questão 1). Para afirmar
com certeza que "A e B são concorrentes" precisa do relógio vetorial, que guarda um
contador por processo. Comparando os vetores, se nenhum é maior que o outro em tudo
os eventos são concorrentes de fato, e se um domina o outro tem causa. Essa certeza
sobre concorrência é justamente o que a Sprint 2 acrescenta.

## Parte F - Autenticação JWT (seção 11.3)

Decisões de design (pedidas na seção 11.1):

- Formato das credenciais: usuário e senha, comparados com uma lista de usuários
  fixa (`config.USUARIOS`), igual nas 3 agências, com as senhas guardadas só como
  hash Argon2id (usando pwdlib). Fiz assim porque a pessoa pode entrar por qualquer
  uma das 3 agências, então as três precisam conhecer os mesmos usuários. Uma lista
  fixa compartilhada mais um segredo de JWT compartilhado resolve isso sem eu ter
  que sincronizar cadastro entre agências, o que já seria um problema distribuído
  fora do escopo desta sprint. Cada conta tem um `dono` (um usuário da lista), e é
  isso que permite a autorização por posse.
- Chamada entre agências (`creditar-remoto`): decidi que ela leva um token de
  serviço, que é um JWT com o campo `tipo=svc`, gerado pela agência de origem e
  assinado com o mesmo segredo, e a de destino valida esse token. Não uso o token
  do usuário porque o crédito remoto é uma confiança entre sistemas, não uma ação
  de um usuário específico. Separar as duas identidades é mais correto e evita
  amarrar a chamada interna à sessão do usuário, que poderia até expirar no meio.
  Mesmo assim continua valendo a regra de que toda rota que mexe em conta exige um
  token válido.
- Expiração: o token de usuário dura 30 minutos, e o de serviço 60 segundos (curto
  porque ele é gerado a cada chamada).

1. Qual a diferença entre autenticação e autorização? Sua implementação faz uma ou
as duas? Um usuário logado consegue sacar de uma conta que não é dele?

Autenticação é provar quem você é (o login confere a senha e emite o JWT).
Autorização é decidir o que você pode fazer. A minha implementação faz as duas.
Além de exigir um token válido (autenticação), cada operação direta numa conta
confere se o `sub` do token é o `dono` da conta (função `garantir_posse`). Então um
usuário logado não consegue consultar, depositar, sacar ou transferir de uma conta
que não é dele, ele recebe 403. A conta de destino de uma transferência pode ser de
outro dono, o que é o esperado numa transferência.

2. Por que o servidor não precisa consultar um banco para validar a assinatura do
JWT a cada requisição? O que isso implica em escalabilidade, comparado a guardar
sessões em memória?

Porque o JWT é assinado e carrega tudo dentro dele. O servidor só recalcula a
assinatura com o segredo e confere, e a identidade e a validade estão no próprio
token, sem precisar buscar uma sessão em lugar nenhum. Isso escala melhor que
guardar sessão na memória do servidor, porque qualquer agência valida o token sem
depender de um estado compartilhado. É por isso que aqui dá para logar numa agência
e usar o token em outra. Se fosse sessão em memória, precisaria de um lugar comum
para guardar as sessões (ou fixar a pessoa sempre no mesmo servidor), o que vira um
ponto central de coordenação.

3. O que aconteceria com a segurança se a chave secreta vazasse?

Qualquer pessoa conseguiria forjar tokens válidos, inclusive tokens de serviço, se
passando por qualquer usuário e autorizando qualquer operação. O sistema todo
estaria comprometido, porque toda a confiança está nessa chave. O que dá para fazer:
trocar o segredo na hora (isso invalida todos os tokens que estão em uso), manter o
segredo fora do código e do repositório (em variável de ambiente ou num cofre) e
usar expiração curta para diminuir a janela de estrago.

## Parte G - Frontend (seção 12.3)

1. Como o frontend "lembra" de reenviar o token em cada requisição?

No login, o token é guardado no `localStorage` (no Model). O módulo `Api`
(`api.js`) concentra todo `fetch` e, antes de cada requisição, coloca sozinho o
cabeçalho `Authorization: Bearer <token>` lendo do Model. Assim nenhuma tela
precisa lembrar do token na mão, ele fica num único lugar.

2. Se o token expira no meio de uma operação, o que acontece? A interface avisa?

Avisa. Qualquer resposta 401 é tratada no Controller: a sessão é encerrada (o token
é apagado), a tela volta para o login e aparece a mensagem "Sessão expirada ou
inválida. Faça login novamente". Não é um erro genérico só no console, é uma
mensagem que a pessoa vê na tela.

3. No seu frontend, onde ficam o M, o V e o C?

A separação está em arquivos diferentes. O Model (`model.js`) guarda o estado e o
token no localStorage. A View (`view.js`) só mexe no DOM, mostrando telas,
mensagens e formatando valores. O Controller (`controller.js`) liga os eventos dos
formulários às chamadas da API e atualiza o Model e a View. O `api.js` é a camada
que fala com a API, usada pelo Controller. A View não fala direto com a API e o
Model não conhece o DOM, então o MVC está bem separado e não ficou tudo misturado.
