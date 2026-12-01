# Requisitos do Sprint 4 (checklist)

Cada item tem:

- um ID;
- a fonte (seção do `ROTEIRO.md` ou a decisão em `DECISOES.md`);
- a fase do plano em que é feito;
- o status.

Quando o status é `[x]`, ele aponta para a prova: o teste (`agencia/tests/`) ou o relatório E2E em `docs/sprint4/e2e/`, gerado pelos roteiros em `e2e/`.

Legenda: `[ ]` pendente · `[x]` feito e verificado · `[~]` feito com ressalva (explicada no item).

## G - Regras gerais

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| G1 | Backend continua em Python (mesma linguagem do Sprint 1); código Node do roteiro só como referência | 2.2 | todas | [x] `agencia/` em Python/FastAPI; o código Node do roteiro só como referência (desvios em DECISOES) |
| G2 | App Flutter não quebra: trata 2PC mais lento, 422 (ABORT, com motivos) e 503 | 2.2, S4-D9 | 3 | [x] app trata o 2PC (prazo 20 s, 422 com motivos, 503, chave até resultado certo): `test/api_e_estado_test.dart`, `fase3-regressao-app.md` |
| G3 | Backend dos Sprints 1-3 reorganizado, não descartado (login, JWT, posse, sync, Bully, renúncia continuam) | 4 | todas | [x] regressões da Fase 3: S1/S2 34/34, Bully 22/22, sync 19/19, renúncia 33/33, frontend 17/17, app 32/32, offline 36/36 (`docs/sprint4/e2e/fase3-regressao-*.md`) |
| G4 | JWT continua nas rotas públicas | 4.1 | 1 | [x] JWT continua nas rotas de conta (`docs/sprint4/e2e/fase1-parte-a.md` #3; `tests/test_auth.py`) |
| G5 | `.env`, `agencia/data/`, `serverless/build/` no `.gitignore`; segredos nunca versionados | 4.1, S4-D1 | 1 | [x] `.gitignore` (`.env`, `agencia/data/`, `serverless/build/`); varredura de segredos antes de cada commit; relatórios trocam segredos por `<segredo do .env>` |
| G6 | Prints reais com `Get-Date` visível em `evidencias/sprint4/` | 4.2, S4-D11 | 1-7 | [x] 13 prints do roteiro + `funcionalidade-adicional.png`, reais (Linux, `Get-Date` no começo e no fim), em `evidencias/sprint4/` |
| G7 | Commits pequenos e incrementais (datas reais; o roteiro fala em "ao longo das 3 semanas") | 4.4 | todas | [~] 30+ commits pequenos, um por passo, com as mensagens do roteiro (`git log origin/main..`). As datas são as reais, de 30/11 a 01/12/2026; não foram fabricadas datas espalhadas por 3 semanas (`RESPOSTAS.md`, Dívidas) |
| G8 | Declaração de uso de IA no `RESPOSTAS.md`; aluno consegue explicar (DEFESA.md) | nota de transparência | 7 | [x] `RESPOSTAS.md`, "Declaração de uso de IA" (Sprint 4); `docs/sprint4/DEFESA.md` |
| G9 | Portas 4000, 4001, 4002 nos containers | 4.3 | 1 | [x] `docs/sprint4/e2e/fase1-parte-a.md` #1 |
| G10 | Eventos do log com os nomes do roteiro: `2PC_INICIO`, `2PC_PREPARAR_ENVIADO`, `2PC_VOTO_SIM`, `2PC_VOTO_NAO`, `2PC_VOTO_TIMEOUT`, `2PC_DECISAO_COMMIT`/`_ABORT`, `2PC_DECISAO_ENVIADA`, `2PC_COMMIT_APLICADO`/`2PC_ABORT_APLICADO`, `2PC_CONCLUIDA`, `2PC_ABORTO_PRESUMIDO`, `2PC_RESOLVIDA_POR_CONSULTA`, `2PC_BLOQUEADA_AGUARDANDO_COORDENADOR`, `NUVEM_EVENTO_PUBLICADO`, `NUVEM_PUBLICACAO_FALHOU`; visíveis no `docker compose logs` | 6.2, 7.1, 10.3 | 2-5 | [x] os nomes do 2PC no `docker compose logs` (`fase4-falhas.md`) e `NUVEM_EVENTO_PUBLICADO`/`NUVEM_PUBLICACAO_FALHOU` (`docs/sprint4/e2e/fase5-nuvem.md`, `nuvem-fora-do-ar.png`) |
| G11 | Tabela "comando do roteiro → comando deste projeto" (JWT, corpo da conta, `$env:TOKEN_INTERNO`) para o professor repetir as tarefas | DECISOES | 7 | [x] `RESPOSTAS.md`, Sprint 4, "Comandos do roteiro neste projeto" |

## NG - O que o sprint deliberadamente não resolve (documentar, não implementar)

| ID | Item | Fonte | Status |
|---|---|---|---|
| NG1 | Bloqueio do 2PC (provocar e observar, não resolver) | 2 | [x] bloqueio provocado e observado, não resolvido: cenário 5 (`bloqueio.png`, `fase4-falhas.md` 37-43); explicado na Q-D2 |
| NG2 | Líder como ponto único de falha (transações em andamento resolvidas na recuperação, não por quem assume) | 2 | [x] a nova líder não adota a transação da antiga (409 `EM_ANDAMENTO`, cenário 4b); quem resolve é a antiga ao voltar; explicado na Q-D4 |
| NG3 | Persistência de nível de produção (arquivo inteiro a cada mudança) | 2 | [x] o arquivo de estado é regravado inteiro a cada mudança (`armazenamento.py`); limite e política de limpeza discutidos na Q-E1 |
| NG4 | Relógio vetorial: o roteiro supõe reinício em zero; aqui ele é restaurado (log + estado). Documentar na A3 | 2, DECISOES | [x] relógio restaurado do log e do estado ao subir; explicado no `RESPOSTAS.md`, Parte A, pergunta 3 |

## A - Persistência, containers e rotas internas (seção 5)

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| A1 | Config por variáveis de ambiente: `AGENCIA_ID`, `DATA_DIR`, `TOKEN_INTERNO`, hosts das agências pelo nome do serviço | 5.1 | 1 | [x] `config.py` (`PORTA_BASE`, `AGENCIAS_HOSTS`, `AGENCIA_URL_<id>`, `token_interno()`), `armazenamento.diretorio_dados()`; `docs/sprint4/e2e/fase1-parte-a.md` #2 |
| A2 | Estado durável num único arquivo por agência (`contas`, `coordenacoes`, `participacoes`) | 5.2 | 1 | [x] `services/armazenamento.py`; `tests/test_armazenamento.py`; `docs/sprint4/e2e/fase1-parte-a.md` #6 |
| A3 | Gravação atômica: temporário → `fsync` → `rename` | 5.2 | 1 | [x] `EstadoDuravel.salvar`; `test_temporario_pela_metade_nao_estraga_o_estado`; `docs/sprint4/e2e/fase1-parte-a.md` #20 |
| A4 | `saldoDisponivel = saldo − reservado`; a resposta da conta mostra `reservado` e `disponivel` | 5.3, 5.4 | 1 | [x] `conta_para_resposta`; `test_conta_mostra_reservado_e_disponivel`; `docs/sprint4/e2e/fase1-parte-a.md` #3 |
| A5 | Todo endpoint que muda saldo grava o estado: criar conta, depositar, sacar, sincronizar, transferência (caminho antigo nas Fases 1-2; 2PC depois) | 5.4 | 1 | [x] um `salvar()` por handler, depois do saldo e da chave (revisão técnica B2 corrigida); `docs/sprint4/e2e/fase1-parte-a.md` #8-9 |
| A6 | Saque respeita o disponível: 422 (S4-D8) | 5.4 | 1 | [x] `_aplicar` (422); `test_saque_respeita_o_disponivel_e_responde_422`; `docs/sprint4/e2e/fase1-parte-a.md` #18 |
| A7 | Rotas internas exigem `x-token-interno`; 401 "Token interno ausente ou inválido." sem ele ou com valor errado; 200 só com ele (sem JWT); JWT de usuário não serve | 5.5 | 1 | [x] `security.exigir_token_interno`; `test_rota_interna_2pc_transacoes_exige_token`, `test_rotas_do_bully_exigem_token_interno`; `docs/sprint4/e2e/fase1-parte-a.md` #11-16 |
| A8 | Chamadas internas (Bully e 2PC) levam o token automaticamente | 5.5, 6.4 | 1 | [x] o Bully envia o `x-token-interno` (`fase1-parte-a.md` #26) e o cliente do 2PC também (preparar/decidir/status/coordenar nas Fases 3 e 4, `fase3-parte-c.md`, `fase4-falhas.md`) |
| A9 | `GET /bully/lider` continua público | 5.5 | 1 | [x] `docs/sprint4/e2e/fase1-parte-a.md` #17 |
| A10 | `Dockerfile` (`DATA_DIR=/dados`, `VOLUME /dados`) e `.dockerignore` | 5.6 | 1 | [x] `agencia/Dockerfile`, `agencia/.dockerignore`; `docs/sprint4/e2e/fase1-parte-a.md` #1 |
| A11 | `docker-compose.yml`: 3 agências, volumes nomeados `dados-0/1/2`, `restart: on-failure`, `TOKEN_INTERNO` obrigatório, `FALHA_2PC_N`, variáveis AWS, profile `nuvem` | 5.7 | 1 | [x] `docker-compose.yml` completo; o `restart: on-failure` foi exercitado pelas quedas injetadas (RestartCount 0 → 1 nos cenários 8.2 e 8.3, `fase4-falhas.md`). `docker compose stop/kill` e SIGTERM não contam como falha |
| A12 | `.env` (não versionado) e `.env.example` (versionado, sem segredo) | 5.7, 10.6 | 1 | [x] `.env.example` (com o aviso do UTF-16 no PowerShell 5.1); `.env` ignorado |
| A13 | A agência não sobe sem `AGENCIA_ID` válido ou sem `TOKEN_INTERNO` | 5.8 | 1 | [x] `criar_app` recusa sem `AGENCIA_ID` válido e sem `TOKEN_INTERNO` (ASCII, não vazio); `test_agencia_id_invalido_impede_a_subida`, `test_token_interno_vazio_ou_nao_ascii_impede_a_subida`; `docs/sprint4/e2e/fase1-parte-a.md` #28-29 |
| A14 | Recuperação (`recuperar()`) antes de aceitar requisições | 5.8 | 3 | [x] `main.lifespan` chama `coordenador.recuperar()` antes de servir; `tests/test_coordenador.py` (`test_coordenador_cai_antes_de_decidir_aborto_presumido`) |
| A15 | Tarefa 5.9: `compose up --build`; conta em cada agência; restart mantém saldo; 401 sem token e 200 com | 5.9 | 1 | [x] `docs/sprint4/e2e/fase1-parte-a.md`: passos 3 (adaptado: JWT e corpo do projeto), 4 e 5 no PowerShell real; prints EV1-EV3 |
| A16 | Logs de eventos também no volume (`DATA_DIR`) | 5.7 | 1 | [x] `docs/sprint4/e2e/fase1-parte-a.md` #6, #24 |

## B - Participante (seção 6)

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| B1 | `falhas`: 4 pontos (`FALHA_2PC`), cada um uma única vez (marcador no volume) | 6.1, 8 | 2 | [x] `services/falhas.py` (marcador `falha-2pc-agencia-N-<ponto>.consumida`); `tests/test_participante.py`; `docs/sprint4/e2e/fase2-parte-b.md` (quedas reais com reinício) |
| B2 | `preparar` com chave `txId:tipo` (mesma agência participa duas vezes) | 6.2 | 2 | [x] `chave_participacao`; `test_mesma_agencia_participa_duas_vezes_da_mesma_transacao`; `docs/sprint4/e2e/fase2-parte-b.md` |
| B3 | Voto SIM no débito reserva o valor e grava **antes** de responder | 6.2 | 2 | [x] `Participante.preparar`; `test_promessa_gravada_antes_de_responder_sim`; `docs/sprint4/e2e/fase2-parte-b.md` (queda depois de votar) |
| B4 | Voto NAO grava ABORTADO com motivo, sem reservar (conta inexistente, saldo disponível insuficiente) | 6.2 | 2 | [x] `_motivo_para_nao`; `test_voto_nao_grava_aborto_sem_reservar`; `docs/sprint4/e2e/fase2-parte-b.md` |
| B5 | `preparar` idempotente | 6.2 | 2 | [x] `test_preparar_repetido_nao_reserva_duas_vezes`; `docs/sprint4/e2e/fase2-parte-b.md` |
| B6 | `decidir`: COMMIT move o dinheiro (débito: saldo e reserva; crédito: saldo), ABORT libera a reserva; idempotente; grava tudo junto | 6.2 | 2 | [x] `Participante.decidir`; `test_tarefa_6_5_commit_duas_vezes_e_abort`; `docs/sprint4/e2e/fase2-parte-b.md` |
| B7 | `decidir` de transação desconhecida: ABORT ok (com lápide, T6); COMMIT → 409 | 6.2, 6.3 | 2 | [x] `test_abort_de_transacao_desconhecida_grava_lapide`, `test_commit_de_transacao_desconhecida_responde_409`; `docs/sprint4/e2e/fase2-parte-b.md` |
| B8 | Em dúvida: pergunta ao coordenador (`/2pc/status`) periodicamente; registra `2PC_RESOLVIDA_POR_CONSULTA`; `2PC_BLOQUEADA_AGUARDANDO_COORDENADOR` uma vez | 6.2 | 2 | [x] `resolver_em_duvida`; `tests/test_coordenador.py`; `docs/sprint4/e2e/fase3-parte-c.md` (tarefa 6.5 com a 2 no ar: `2PC_RESOLVIDA_POR_CONSULTA`) |
| B9 | Rotas internas `/2pc/preparar`, `/2pc/decidir`, `/2pc/status/{txId}`, `/2pc/transacoes` (com `vetor`) | 6.3 | 2 | [x] `/2pc/preparar`, `/2pc/decidir`, `/2pc/status/{txId}`, `/2pc/transacoes`, `/2pc/coordenar`; `docs/sprint4/e2e/fase3-parte-c.md` |
| B10 | Bully: COORDENADOR de ID menor recusado (já existe desde o Sprint 3; conferido por teste) | 6.4 | 2 | [x] `docs/sprint4/e2e/fase2-parte-b.md` (a 2 recusa COORDENADOR da 0) |
| B11 | Bully envia o token interno | 6.4 | 1 | [x] `bully._post`; `docs/sprint4/e2e/fase1-parte-a.md` #26 |
| B12 | Tarefa 6.5: preparar `teste-1` (reserva visível), COMMIT 2× (idempotente), `teste-2` ABORT (reserva liberada, saldo igual). Feita com a agência 2 parada e também com ela no ar (aborto presumido; ver "Observações sobre o próprio roteiro" em DECISOES) | 6.5 | 2 | [x] `fase2-parte-b.md` (agência 2 parada) e `docs/sprint4/e2e/fase3-parte-c.md` (agência 2 no ar: aborto presumido; o COMMIT manual depois é recusado com 409 `DECISAO_CONFLITANTE`) |
| B13 | Vínculo com o coordenador (T1) | DECISOES | 2 | [x] `test_vinculo_com_o_coordenador`; `docs/sprint4/e2e/fase2-parte-b.md` |

## C - Coordenador e nova transferência (seção 7)

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| C1 | Grava PREPARANDO antes de pedir votos; votos em paralelo; timeout de 2 s = NAO | 7.1 | 3 | [x] `Coordenador.coordenar`; `tests/test_coordenador.py` |
| C2 | Decisão gravada antes de comunicar (ponto sem volta); COMMIT só se todos SIM | 7.1 | 3 | [x] `Coordenador._decidir` (decisão + outbox no mesmo `salvar()`); `tests/test_coordenador.py` |
| C3 | Entrega a decisão; reentrega periódica (3 s) até todos confirmarem; CONCLUIDA | 7.1 | 3 | [x] `_entregar`, `reentregar_pendentes`; `test_participante_fora_na_votacao_aborta_por_timeout`; `docs/sprint4/e2e/fase3-parte-c.md` #15-16 |
| C4 | `recuperar()`: PREPARANDO → ABORT presumido (`2PC_ABORTO_PRESUMIDO`) | 7.1 | 3 | [x] `recuperar`; `tests/test_coordenador.py` |
| C5 | `statusDe`: desconhecida → ABORT; sem decisão → EM_ANDAMENTO | 7.1 | 3 | [x] `status_de`; `test_status_desconhecida_aborta_e_em_votacao_esta_em_andamento` |
| C6 | Pontos de falha `coordenador-antes-de-decidir` e `coordenador-apos-decidir` | 7.1 | 3 | [x] `falhar(...)` nos dois pontos; `tests/test_coordenador.py` (quedas injetadas); Docker na Fase 4 |
| C7 | Qualquer agência recebe o pedido; quem coordena é a líder do Bully; não líder encaminha (`/2pc/coordenar`) | 7.2 | 3 | [x] `transferencias_controller.executar`; `docs/sprint4/e2e/fase3-parte-c.md` #2, #8-9 |
| C8 | Respostas: 200 COMMIT, 422 ABORT com motivos, 503 sem líder / coordenador inacessível | 7.2 | 3 | [x] `docs/sprint4/e2e/fase3-parte-c.md` (200/422 na tarefa 7.3) e `tests/test_coordenador.py` (`test_sem_lider_da_503_sem_lider_e_nada_e_aplicado`, `test_lider_inacessivel_da_503_e_nada_e_aplicado`); códigos extras em DECISOES |
| C9 | `/2pc/coordenar` recusa se a agência não é a líder | 7.2 | 3 | [x] `coordenar_a_requisicao` (409 `NAO_SOU_LIDER`); `tests/test_coordenador.py` |
| C10 | Tarefa 7.3: transferência por agência não líder; saldos conferidos; ABORT por saldo sem efeito; destino 99 sem débito (comparado com o Sprint 2) | 7.3 | 3 | [x] `docs/sprint4/e2e/fase3-parte-c.md` #2-6 (tarefa 7.3 no PowerShell, 7.3-5 na porta 4000; comparação com o Sprint 2) e prints EV4/EV5 |
| C11 | Toda transferência (inclusive mesma agência) via 2PC (S4-D6); RabbitMQ fora do runtime (S4-D5) | DECISOES | 3 | [x] RabbitMQ removido (consumer, mensageria, aio-pika, testes do Sprint 2); `docs/sprint4/e2e/fase3-parte-c.md` #7 |
| C12 | Sync offline `tipo=TRANSFERENCIA` via 2PC; S4-D12 (409 `SALDO_RESERVADO`) | DECISOES | 3 | [x] `contas_controller.sincronizar` (TRANSFERENCIA via 2PC, `vetorEsperado`); `docs/sprint4/e2e/fase3-parte-c.md` #19-20 |
| C13 | Renúncia 409 com coordenação PREPARANDO (S4-D13) | DECISOES | 3 | [x] `bully.renunciar` + `coordenador.votacao_aberta`; `tests/test_coordenador.py` |
| C14 | Idempotência da transferência por txId derivado da chave; impressão; `RESULTADO_INCERTO` (T2, T5) | DECISOES | 3 | [x] `derivar_tx_id`, impressão (também via status da coordenadora antiga), `RESULTADO_INCERTO`; `tests/test_coordenador.py` (`test_resposta_que_nao_chega_vira_resultado_incerto_e_o_reenvio_da_o_resultado`, `test_chave_reutilizada_com_outro_valor_depois_de_troca_de_lider_da_422`); `docs/sprint4/e2e/fase3-parte-c.md` |

## D - Testes de falha (seção 8)

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| D1 | Cenário 1: participante fora na fase 1 → ABORT por timeout, reserva liberada | 8.1 | 4 | [x] `docs/sprint4/e2e/fase4-falhas.md` verificações 3-8 (3×) e log anexo (`VOTO_TIMEOUT`, lápide na 1 ao voltar) |
| D2 | Cenário 2: `participante-apos-votar` → ABORT; participante resolve por consulta | 8.2 | 4 | [x] `docs/sprint4/e2e/fase4-falhas.md` 9-17 (3×), log anexo; `falha-participante.png`. Desvio documentado: resolvido pela reentrega (a consulta aparece no 4b e no 5), DECISOES "Cenários 8.2 e 8.3" |
| D3 | Cenário 3: `coordenador-antes-de-decidir` → aborto presumido; reservas liberadas | 8.3 | 4 | [x] `docs/sprint4/e2e/fase4-falhas.md` 18-23 (3×), log anexo; `falha-coordenador.png`; cliente recebe 422 `ABORTO_PRESUMIDO` |
| D4 | Cenário 4: `coordenador-apos-decidir` → COMMIT entregue após reinício; cliente viu erro | 8.4 | 4 | [x] `docs/sprint4/e2e/fase4-falhas.md` 24-29 (3×, cliente recebeu 200 porque a 2 voltou em ~1 s) e 30-34 (4b: 503 `RESULTADO_INCERTO`, repetição 409 sem mover nada, depois 200 uma vez) |
| D5 | Cenário 5: bloqueio com coordenador parado (`docker update --restart=no` antes da falha); reserva presa; saque do reservado → 422; termina ao religar | 8.5 | 4 | [x] `docs/sprint4/e2e/fase4-falhas.md` 37-43, log anexo; `bloqueio.png` |
| D6 | Invariante em todo cenário: soma dos saldos constante e nenhuma reserva presa até 30 s depois que todas as agências voltam | 8 | 4 | [x] `docs/sprint4/e2e/fase4-falhas.md`: depois de cada repetição (até 40 s), soma 2000, nenhuma reserva, nenhuma participação PREPARADO e nenhuma coordenação sem confirmar |
| D7 | Registro no `RESPOSTAS.md` por cenário: feito, esperado, observado (log), invariante | 8.6 | 4 | [x] `RESPOSTAS.md`, Sprint 4, Parte D, "Registro por cenário (8.6)" |
| D8 | Divergências do roteiro investigadas e documentadas | 8.6 | 4 | [x] DECISOES, "Observações sobre o próprio roteiro" (8.2/8.3 caminho da decisão, 8.3/8.4 o que o cliente vê, 8.5 `--restart=no`); `RESPOSTAS.md`, Parte D (registro por cenário) |
| D9 | `participante-antes-de-aplicar` também exercitado (ponto da tabela da seção 8) | 8 | 4 | [x] `docs/sprint4/e2e/fase4-falhas.md` 35-36 e log anexo |

## E - Observabilidade (seção 9)

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| E1 | Script `agencia/transacoes.py` (equivalente ao `transacoes.js`): coordenações e participações por agência; "fora do ar"; resposta não-200 | 9.1 | 4 | [x] `agencia/transacoes.py` (votos legíveis, registros repassados, lápides; não-200 e não-JSON tratados; token nunca impresso) |
| E2 | Rodado após transferência OK e durante o bloqueio (9.2) | 9.2 | 4 | [x] `transacoes-js.png` (os dois momentos); `docs/sprint4/e2e/fase4-falhas.md` 2 e 40 |

## F - Nuvem local (seção 10)

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| F1 | Publicação da decisão no SNS, melhor esforço, timeout curto, só com `SNS_TOPIC_ARN`; `NUVEM_EVENTO_PUBLICADO` / `NUVEM_PUBLICACAO_FALHOU` | 10.3 | 5 | [x] `agencia/src/services/eventos_nuvem.py` (thread, timeouts de 2 s, sem nova tentativa, só com `SNS_TOPIC_ARN`); `tests/test_eventos_nuvem.py`; `docs/sprint4/e2e/fase5-nuvem.md` (publicado, LocalStack parado e pausado) |
| F2 | Lambda `gerar-comprovante` em Node (`index.mjs` do roteiro, runtime nodejs20.x): S3 + DynamoDB condicional + `batchItemFailures`; `valor` em reais | 10.4 | 5 | [x] `serverless/gerar-comprovante/index.mjs` (o do roteiro, com o DynamoDB gravado antes do S3 e a validação da mensagem: auditoria final, bug 7; DECISOES); `batchItemFailures` provado invocando a Lambda com um lote de 2 registros (`docs/sprint4/e2e/fase5-nuvem.md`) |
| F3 | `localstack/init.sh` idempotente (pode rodar de novo) e com fim de linha LF: tópico, fila, inscrição raw, bucket, tabela, papel, as **duas** funções, event source mapping e o API Gateway da 2ª função | 10.5 | 5 | [x] `localstack/init.sh` (LF por `.gitattributes`; roda de novo sem erro, recria o API incompleto, confere os `.zip`); `docs/sprint4/e2e/fase5-nuvem.md`: duas execuções seguidas, sem duplicar a inscrição |
| F4 | Serviço `localstack` no compose (profile `nuvem`, socket Docker, scripts, build) | 5.7, 10.5 | 5 | [x] `docker-compose.yml` (profile `nuvem`, socket, `/scripts`, `/serverless`); `localstack-saude.png` |
| F5 | Empacotamento dos dois `.zip` (Windows e Linux) | 10.6 | 5 | [~] `serverless/empacotar.ps1`, executado no PowerShell 7 em Linux (`docs/sprint4/e2e/fase5-nuvem.md`); no Windows PowerShell 5.1 não foi executado aqui (usa só `Compress-Archive`, que existe nele) |
| F6 | Comprovante de COMMIT e de ABORT no S3 e no DynamoDB | 10.6 | 5 | [x] `docs/sprint4/e2e/fase5-nuvem.md` itens 5 e 6; `comprovante-s3-dynamo.png` |
| F7 | 2ª Lambda `consultar-comprovante` (Python), lê DynamoDB e/ou S3, 404 se não existe, atrás de API Gateway do LocalStack (sem erro com `Decimal`); testada com txId real | 10.6 | 5 | [x] `serverless/consultar-comprovante/lambda_function.py`; `tests/test_consultar_comprovante.py` (Decimal, 404, 400, 503, 500); `docs/sprint4/e2e/fase5-nuvem.md` item 7; `api-comprovante.png` |
| F8 | LocalStack parado: transferência conclui; `NUVEM_PUBLICACAO_FALHOU`; responder se o comprovante existe ao voltar. No modo do roteiro (melhor esforço, `OUTBOX=0`) não existe; com o outbox (extra) existe. As duas respostas são mostradas | 10.6 | 5-6 | [x] modo do roteiro (`OUTBOX=0`): concluída, `NUVEM_PUBLICACAO_FALHOU`, comprovante inexistente (`fase5-nuvem.md` item 8, `nuvem-fora-do-ar.png`, `docs/sprint4/e2e/fase6-outbox.md` 20); com o outbox: o comprovante aparece (`docs/sprint4/e2e/fase6-outbox.md` 5-13, `funcionalidade-adicional.png`) |
| F9 | Cenários 2 e 3 da Parte D repetidos com SNS ativo, sem regressão | 10.6 | 5 | [x] `docs/sprint4/e2e/fase5-nuvem.md` item 10: cenários 2 e 3, 3 vezes cada, com o SNS ativo e o invariante; comprovantes ABORT no 2, nenhum no 3 |

## X - Funcionalidade adicional (seção 2.1)

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| X1 | Outbox: decisão + evento gravados juntos; publicador reenvia até confirmar; só marca como publicado se o tópico tem inscrição (senão o evento iria para um tópico sem fila e se perderia); sem perda se a coordenadora cair entre decidir e publicar (provado com `coordenador-apos-decidir` e SNS ligado) | 2.1, S4-D3 | 6 | [x] `eventos_nuvem.py` (publicador, inscrição conferida, sem publicação dupla), `coordenador._decidir` (evento no mesmo `salvar()`); `tests/test_outbox.py` (13); `docs/sprint4/e2e/fase6-outbox.md` (21/21) |
| X2 | Documentada no `RESPOSTAS.md`, print em `evidencias/sprint4/`, commit próprio | 2.1 | 6-7 | [x] `RESPOSTAS.md` (seção Sprint 4, funcionalidade adicional), `funcionalidade-adicional.png`, commits próprios `feat(extra)`/`test(extra)`/`docs(extra)`; DECISOES, seção "Funcionalidade adicional" |

## APP - Compatibilidade do app e do frontend (S4-D9)

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| APP1 | App: 422 mostra os motivos; 503 mostra a mensagem; timeout da transferência 20 s; chave mantida até um resultado certo (2xx/400/403/404/422); textos sem RabbitMQ; txId visível | S4-D9, T2 | 3 | [x] `api.dart` (prazo 20 s, `resultadoIncerto`), `contas.dart`, `conta_page.dart`; `test/api_e_estado_test.dart` |
| APP2 | App: saque 422 (antes 400) e sync 409 `SALDO_RESERVADO` tratados | S4-D8, S4-D12 | 1/3 | [x] saque 422 e sync 409 `SALDO_RESERVADO` (tratado como "tentar de novo", `contas.dart`) |
| APP3 | Frontend web: mesma compatibilidade (motivos, 503, txId) | S4-D9 | 3 | [x] `frontend/js/api.js` (chave mantida até resultado certo), `controller.js` (txId); `fase3-regressao-frontend-web.md` (17/17, inclui o 422 ABORT com motivo) |
| APP4 | `flutter analyze` e `flutter test` verdes; E2E do app web e do frontend atualizados | plano | 3 | [x] `flutter analyze` sem problemas, `flutter test` 47 (rodado de novo na auditoria final, `e2e/fase8-auditoria.md`); `fase3-regressao-app.md` 32/32, `fase3-regressao-offline.md` 36/36, `fase3-regressao-frontend-web.md` 17/17 |

## EV - Evidências (seção 4.2), todas reais com `Get-Date`

| ID | Arquivo | Seção | Fase | Status |
|---|---|---|---|---|
| EV1 | `compose-up.png` | 5.9 | 1 | [x] `evidencias/sprint4/compose-up.png` |
| EV2 | `persistencia-volume.png` | 5.9 | 1 | [x] `evidencias/sprint4/persistencia-volume.png` |
| EV3 | `token-interno-401.png` | 5.9 | 1 | [x] `evidencias/sprint4/token-interno-401.png` |
| EV4 | `2pc-commit.png` (com logs das duas fases) | 7.3 | 3 | [x] `evidencias/sprint4/2pc-commit.png` |
| EV5 | `2pc-abort.png` (saldos antes e depois iguais: "sem nenhum efeito residual") | 7.3 | 3 | [x] `evidencias/sprint4/2pc-abort.png` (saldos antes e depois iguais) |
| EV6 | `falha-participante.png` | 8.2 | 4 | [x] `evidencias/sprint4/falha-participante.png` |
| EV7 | `falha-coordenador.png` | 8.3 | 4 | [x] `evidencias/sprint4/falha-coordenador.png` |
| EV8 | `bloqueio.png` | 8.5 | 4 | [x] `evidencias/sprint4/bloqueio.png` |
| EV9 | `transacoes-js.png` (saída do `transacoes.py`) | 9.2 | 4 | [x] `evidencias/sprint4/transacoes-js.png` (durante o bloqueio e depois de um COMMIT) |
| EV10 | `localstack-saude.png` | 10.6 | 5 | [x] `evidencias/sprint4/localstack-saude.png` |
| EV11 | `comprovante-s3-dynamo.png` | 10.6 | 5 | [x] `evidencias/sprint4/comprovante-s3-dynamo.png` |
| EV12 | `api-comprovante.png` | 10.6 | 5 | [x] `evidencias/sprint4/api-comprovante.png` |
| EV13 | `nuvem-fora-do-ar.png` | 10.6 | 5 | [x] `evidencias/sprint4/nuvem-fora-do-ar.png` |
| EV14 | `funcionalidade-adicional.png` (outbox) | 2.1 | 6 | [x] `evidencias/sprint4/funcionalidade-adicional.png` |
| EV15 | Vídeo real com legendas + roteiro de falas (S4-D11) | DECISOES | 7 | [x] `evidencias/sprint4/video-sprint4.mp4` (2 min 55 s, gravação contínua com legendas; tempos em `VIDEO.md`) e `roteiro-video-sprint4.md` |

## Q - Perguntas (respostas no `RESPOSTAS.md`)

| ID | Pergunta | Seção | Rascunho na fase | Status |
|---|---|---|---|---|
| Q-A1..A4 | Temporário+rename; volume removido; relógio não persistido; limites do token | 5.10 | 1 | [x] `RESPOSTAS.md`, Sprint 4, Parte A |
| Q-B1..B4 | Gravar antes do SIM; idempotência; não abortar sozinho; reserva | 6.6 | 2 | [x] `RESPOSTAS.md`, Sprint 4, Parte B |
| Q-C1..C4 | Decisão antes de comunicar; aborto presumido; coordenador = participante; 2PC × Sprint 2 | 7.4 | 3 | [x] `RESPOSTAS.md`, Sprint 4, Parte C |
| Q-D1..D4 | Cenário 2 sem inconsistência; safety × liveness; cliente com erro e transferência feita; troca de líder | 8.7 | 4 | [x] `RESPOSTAS.md`, Sprint 4, Parte D |
| Q-E0 | Tarefa 9.2: o que cada agência mostra, quem é o coordenador, que estados aparecem (depois de uma transferência e no bloqueio) | 9.2 | 4 | [x] `RESPOSTAS.md`, Sprint 4, Parte E, "Tarefa 9.2" |
| Q-E1..E2 | Limpeza do estado; vetor × horário de parede | 9.3 | 4 | [x] `RESPOSTAS.md`, Sprint 4, Parte E |
| Q-F1..F5 | Idempotência da Lambda; `batchItemFailures`; outbox; containers × serverless; emulador × AWS real | 10.7 | 5 | [x] `RESPOSTAS.md`, Sprint 4, Parte F |

## CM - Commits pedidos pelo roteiro

| ID | Mensagem | Conteúdo | Seção | Status |
|---|---|---|---|---|
| CM1 | `feat(sprint4): persistencia atomica, containers e rotas internas protegidas` | Parte A | 5.9 | [x] |
| CM2 | `feat(2pc): participante com reserva de fundos, idempotencia e resolucao de duvida` | Parte B | 6.5 | [x] |
| CM3 | `feat(2pc): coordenador com decisao duravel, reentrega e aborto presumido` | Parte C | 7.3 | [x] |
| CM4 | `test(2pc): cenarios de falha de participante e coordenador, e bloqueio` | Parte D | 8.6 | [x] |
| CM5 | `feat(observabilidade): script de estado das transacoes 2pc` | Parte E | 9.2 | [x] 1828850 |
| CM6 | `feat(nuvem): localstack com sns, sqs, lambda, s3 e dynamodb` | Parte F | 10.6 | [x] commit que fecha a Fase 5 (a parte foi feita em commits menores antes; ver DECISOES, "Commits da Parte F") |
| CM7 | commit próprio da funcionalidade adicional (outbox) | 2.1 | 2.1 | [x] 6457738 `feat(extra): publicador do outbox...`, ae1dd2a `test(extra): ...` e o commit `feat(extra): padrao outbox para os eventos de comprovante` que fecha a Fase 6 |

## DOC - Documentação

| ID | Item | Status |
|---|---|---|
| DOC1 | `docs/sprint4/` (ROTEIRO, REQUISITOS, DECISOES, AMBIENTE, DEFESA, e2e) | [x] `docs/sprint4/`: ROTEIRO, REQUISITOS, DECISOES, AMBIENTE, DEFESA e `e2e/` |
| DOC2 | `RESPOSTAS.md` com a seção Sprint 4 no topo (funcionalidade, respostas, cenários, desvios, regressão, dívidas, declaração de IA) | [x] `RESPOSTAS.md`, seção Sprint 4 no topo |
| DOC3 | README atualizado (como subir com Docker e LocalStack) | [x] `README.md`, quadro do topo: Sprint 4 entregue, como subir, os 6 passos da nuvem local e o demo |
| DOC4 | `evidencias/sprint4/README.md` (como cada print foi gerado, plataforma) | [x] `evidencias/sprint4/README.md`: Linux, `prints_s4.py`, a função `Entrar`, o override só de validação do LocalStack e o que cada print mostra |
| DOC5 | `agencia/demo-sprint4.ps1` (Windows e Linux) | [~] Executado de ponta a ponta no PowerShell 7 em Linux (saída 0, invariante fechando; é o que o vídeo mostra). Usa só cmdlets que existem no PowerShell 5.1, mas não foi executado no Windows aqui |
| DOC6 | Roteiro do vídeo | [x] `roteiro-video-sprint4.md` (9 cenas com a fala pronta, para gravar no Windows) |
