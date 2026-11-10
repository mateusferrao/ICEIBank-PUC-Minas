# Requisitos do Sprint 3 — checklist rastreável

Este arquivo é a lista de controle da entrega. Cada item tem um ID, a fonte no
roteiro (`ROTEIRO.md`, seção), a fase do plano em que é feito e onde fica a prova.

As decisões de projeto que mudam ou detalham o roteiro estão em `DECISOES.md`
(D1 a D33; D17 e D20 não existem: a D17, "eleição sob demanda", foi trocada pela
D23, e o número D20 não foi usado). Todo desvio em relação ao roteiro aparece aqui
com a decisão que o justifica.

Legenda: `[ ]` pendente · `[x]` feito e verificado · `[~]` feito com ressalva
(explicada na linha) · `PENDENTE-ANDROID` = só o aluno consegue fechar, no
emulador.

> **Sobre a avaliação.** O roteiro diz "20 pontos (Sprint 3 de 4)", mas o texto
> recebido não tem checklist nem critérios de pontuação (confirmado pelo aluno).
> Nada aqui presume pontuação. Como referência indireta, os critérios do Sprint 1
> (README.md, seção 14) eram:
>
> | Peso | Critério |
> |---|---|
> | 3 cada | API, Lamport, frontend |
> | 2 cada | Partição, transferências, JWT, vídeo |
> | 1 cada | Extra, commits, respostas |
>
> A estrutura do Sprint 3 é parecida: partes técnicas, extra, commits, respostas
> e evidências.

## G — Regras gerais

| ID | Requisito | Fonte | Fase | Status |
|---|---|---|---|---|
| G1 | Backend continua em Python (FastAPI); código do roteiro em Node é só referência | 2.2 | todas | [x] `agencia/` em Python 3.11/FastAPI |
| G2 | App **obrigatoriamente em Flutter**, sem código de exemplo | 2.2, 8, 10 | 3–4 | [x] `app_mobile/` em Flutter (Dart 3.8+), sem código de exemplo |
| G3 | O app é um cliente a mais: backend (3 agências + RabbitMQ) e frontend web continuam funcionando | 4 | todas | [x] regressão `e2e/fase5-regressao-s1-s2.md` 38/38 e `fase5-regressao-frontend-web.md` 16/16 |
| G4 | Estrutura: pasta `app_mobile/` (Flutter) e `evidencias/sprint3/` | 4.1 | 0, 3 | [x] `app_mobile/` e `evidencias/sprint3/` |
| G5 | Equivalentes Python dos arquivos do roteiro: `bullyService.js` → `agencia/src/services/bully.py`; `historico-lideranca.js` → `agencia/historico_lideranca.py`; `compararVetores.js` → `comparar()` em `agencia/src/services/vetorial.py` (já existia no Sprint 2); `obterVetorAtual` → `RelogioVetorial.atual()` (mesmo arquivo); `/sincronizar` → `sincronizar()` em `agencia/src/controllers/contas_controller.py` | 4.1, 9.1, 9.2 | 1–2 | [x] |
| G6 | Mesmo OFFSET de portas (já no `config.py`); o app também respeita OFFSET | 4.3 | 3 | [x] `OFFSET` no `config.py`; o app tem host e OFFSET na engrenagem; o `demo-sprint3.ps1` lê `$env:OFFSET` |
| G7 | Commits pequenos e incrementais **ao longo das 3 semanas**, com as mensagens sugeridas em cada parte. Risco: commits feitos pela IA concentrados em poucos dias; o histórico do Sprint 2 já caiu todo em 05/10/2026, e o Sprint 1 avaliava "histórico incremental ao longo do sprint". Mitigação: commits pequenos por parte e push ao fim de cada fase; os ajustes do aluno no Android e os prints oficiais ficam como commits dele | 4.4 | todas | [~] commits pequenos, por fase, com as mensagens do roteiro; mas todos num só dia (10/11/2026), não ao longo de 3 semanas: risco a declarar |
| G8 | Uso de IA **declarado** na entrega, e o aluno capaz de explicar e defender cada trecho (`docs/sprint3/DEFESA.md`) | cabeçalho | 6 | [~] declarado no RESPOSTAS.md; a parte "o aluno sabe explicar" depende do aluno (DEFESA.md) |
| G9 | Ambiente de referência do aluno: Windows + PowerShell, `flutter doctor` sem erros críticos, emulador Android ou dispositivo físico | 4 | 6 | PENDENTE-ANDROID |
| G10 | Regressão: tudo dos Sprints 1 e 2 segue funcionando (JWT, posse, partição, mensageria, DLQ, idempotência, `mesclar_logs.py`, frontend). Verificado a cada fase; o `demo-sprint2.ps1` sobe as agências com `BULLY=0` | — | todas | [x] regressão com o código final: `e2e/fase5-regressao-s1-s2.md` 38/38, `fase5-regressao-frontend-web.md` 16/16, `fase5-regressao-sync.md` 19/19 |

## NG — O que o sprint deliberadamente NÃO resolve (não implementar)

| ID | Item | Fonte |
|---|---|---|
| NG1 | A líder é só informativa: nenhuma operação bancária passa a ser coordenada por ela (isso é 2PC, Sprint 4) | 2 |
| NG2 | O conflito offline é **detectado**, não resolvido automaticamente; quem decide é o app ou a pessoa usuária | 2 |

## A — Bully: eleição e coordenador (seção 5)

Provas: `agencia/tests/test_bully.py` (23 testes) e `docs/sprint3/e2e/fase1-bully.md` (#1 a #16).

| ID | Requisito | Fase | Status |
|---|---|---|---|
| A1 | Ao eleger, envia ELEICAO a todas as agências de ID maior | 1 | [x] |
| A2 | Nenhuma resposta → vira líder e envia COORDENADOR a todas | 1 | [x] |
| A3 | Alguma maior respondeu → espera (a maior conduz). Reforço da revisão (DECISOES, regra 3): se o COORDENADOR não chegar em `T_COORD`, faz nova eleição | 1 | [x] |
| A4 | Ao receber ELEICAO de ID menor → responde 200 (OK implícito) e inicia a própria eleição | 1 | [x] |
| A5 | Resultado: a de maior ID entre as ativas vira líder (ressalva: durante a renúncia da funcionalidade adicional, X2, a agência que renunciou não se candidata até o prazo acabar) | 1 | [x] |
| A6 | Rotas `POST /bully/eleicao {origemId, vetorEnvio}`, `POST /bully/coordenador {liderId, vetorEnvio}`, `GET /bully/lider` → `{idAgencia, liderAtual}`. Decisão D7: as duas POST exigem token de serviço, e GET é público. Decisão D27: o GET devolve também `epoca` e `emEleicao` | 1 | [x] |
| A7 | `TIMEOUT` de 1 s; flag de eleição em andamento | 1 | [x] |
| A8 | Eleição disparada ao subir, com o servidor já ouvindo | 1 | [x] |
| A9 | Eventos no log com relógio vetorial: `ELEICAO_INICIADA {idAgencia}`, `ELEICAO_RECEBIDA {de, minhaId}`, `TORNOU_LIDER {idAgencia}`, `LIDER_ANUNCIADO {liderId, agencia}` (os `detalhes` do roteiro, mais `epoca`). ELEICAO e COORDENADOR levam `vetorEnvio` (regra de envio), e quem recebe aplica a regra de recebimento. Eventos extras deste projeto: `ELEICAO_ENVIADA`, `COORDENADOR_ENVIADO` (o `ao_enviar` fica no log, para a reconstrução do relógio), `ELEICAO_SEM_COORDENADOR`, `COORDENADOR_REJEITADO`, `COORDENADOR_IGNORADO`, `LIDER_REANUNCIADO` (D27), `LIDER_DIVERGENTE`, `BULLY_TOKEN_RECUSADO` | 1 | [x] |
| A11 | Reforço da revisão (DECISOES, regra 4): COORDENADOR de ID menor que o meu é recusado (e eu me elejo) | 1 | [x] |
| A10 | Tarefa 5.4: subir as 3, consultar `/bully/lider` nas 3 (comandos `Invoke-RestMethod` do roteiro), concordância na 2, observar a "tempestade" | 1 | [x] (e2e/fase1-bully.md) |

## B — Heartbeat e failover (seção 6)

Provas: `agencia/tests/test_bully.py` (heartbeat, failover, AC-HB) e `docs/sprint3/e2e/fase1-bully.md`.

| ID | Requisito | Fase | Status |
|---|---|---|---|
| B1 | `verificar_lider`: sem líder → elege; sou a líder → nada; senão `GET {lider}/bully/lider` com timeout; falha → `LIDER_NAO_RESPONDEU {liderAtual, agencia}` (mais `erro`, o tipo da falha), esquece a líder e elege | 1 | [x] |
| B6 | Reforço da revisão (regra 4): o heartbeat confere se a líder ainda se diz líder; se não, reelege (`LIDER_DIVERGENTE`) | 1 | [x] |
| B7 | Reforço da revisão (regra 4b, desvio da 6.1): a líder também confere a própria liderança (agência maior viva, ou época mais nova em outra agência). Evita liderança dividida depois de congelamento ou empate de época | 1 | [x] |
| B2 | Heartbeat a cada 3 s (padrão), iniciado após a eleição inicial | 1 | [x] |
| B3 | Tarefa 6.3: derrubar a líder → as 2 restantes concordam na de maior ID entre as vivas | 1 | [x] |
| B4 | Tarefa 6.3 passo 6: religar a derrubada → retoma a liderança se tiver ID maior | 1 | [x] |
| B5 | (Critério de aceite da revisão) heartbeat bem-sucedido não registra evento nem avança o vetor | 1 | [x] |

## C — Histórico de lideranças (seção 7)

Provas: `agencia/tests/test_historico_lideranca.py` e `evidencias/sprint3/historico-lideranca.png`.

| ID | Requisito | Fase | Status |
|---|---|---|---|
| C1 | Script `agencia/historico_lideranca.py` lê os logs das 3 agências e filtra `ELEICAO_INICIADA`, `ELEICAO_RECEBIDA`, `TORNOU_LIDER`, `LIDER_ANUNCIADO`, `LIDER_NAO_RESPONDEU` | 1 | [x] |
| C2 | Imprime "Histórico de eventos de eleição" e "Linha do tempo de líderes" (a partir dos `TORNOU_LIDER`, usando `detalhes.idAgencia`). O histórico segue a ordem do roteiro (`horaParede`), em hora local, e confere com o vetor quantas "inversões causais" essa ordem tem (esperado: 0). A linha do tempo é ordenada pela época (D27), com as quedas encaixadas e as reeleições marcadas. Há um resumo com a tempestade da subida (pergunta 7.3). `--completo` mostra também os eventos de envio | 1 | [x] |
| C3 | Tarefa 7.2: a linha do tempo mostra líder inicial → queda → nova líder | 1 | [x] |

## D — App Flutter: fluxo bancário + painel (seção 8)

| ID | Requisito | Fase | Status |
|---|---|---|---|
| D1 | Login via JWT, guardando o token para as próximas requisições | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |
| D2 | Consulta de saldo | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |
| D3 | Depósito e saque por formulário | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |
| D4 | Transferência local e entre agências | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |
| D5 | Erros da API visíveis (saldo insuficiente, conta não encontrada, 401 por token expirado etc.) | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |
| D6 | Painel mostrando a líder atual via `GET /bully/lider` em alguma agência conhecida | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |
| D7 | Consulta periódica (poucos segundos), sem a pessoa atualizar manualmente | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |
| D8 | Se a agência consultada não responder, tenta outra das 3 antes de desistir | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |
| D9 | Tarefa 8.2 passo 4: derrubar a líder com o app aberto → painel atualiza sozinho em alguns segundos | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |
| D10 | Funciona no emulador Android (portão Android) | 3 | PENDENTE-ANDROID |
| D11 | Extras do app (decisões): lista de contas do usuário juntando `GET /contas` das 3 agências (D15); criar conta pelo app, só online (D16); roteamento automático por `id % 3` (D10) | 3 | [x] web (e2e/fase3-app.md) · Android = PENDENTE-ANDROID |

## E — Sincronização no backend (seção 9)

| ID | Requisito | Fase | Status |
|---|---|---|---|
| E1 | `GET /contas/{id}` devolve `vetorAtual` | 2 | [x] (e2e/fase2-sync.md) |
| E2 | `POST /contas/{id}/sincronizar {tipo: DEPOSITO\|SAQUE, valor, vetorConhecido}` | 2 | [x] (e2e/fase2-sync.md) |
| E3 | Vetor conhecido ≠ vetor atual → **409** `{erro, vetorConhecido, vetorAtual, contaAtual}` (decisão D21: o vetor comparado é o **da conta**) | 2 | [x] (e2e/fase2-sync.md) |
| E4 | Iguais → aplica e registra `SINCRONIZACAO_OFFLINE`. Conflito → registra `SINCRONIZACAO_CONFLITO` (avança o relógio da agência, não o vetor da conta) e o 409 traz também `codigo`, `relacao` e `detail` (D29) | 2 | [x] (e2e/fase2-sync.md) |
| E5 | Saque sem saldo → 400; conta inexistente → 404; tipo inválido → **422** (desvio: o roteiro usa 400; aqui a validação do corpo é a do FastAPI/Pydantic, que responde 422 como em todo o resto da API) | 2 | [x] (e2e/fase2-sync.md) |
| E6 | Transferência no `/sincronizar` (9.3: "estender para transferências fica por sua conta"): **implementada no backend** (D25), comparando o vetor da conta de origem; no app, transferência sem conexão mostra "requer conexão" (D8) | 2 | [x] (e2e/fase2-sync.md) |
| E8 | `/sincronizar` com JWT + posse (D5): 401 sem token ou com token inválido; 403 para conta de outro dono (desvio: o exemplo do roteiro não tem autenticação) | 2 | [x] (e2e/fase2-sync.md) |
| E9 | `Idempotency-Key` em `/depositar`, `/sacar` e `/sincronizar`, num registro compartilhado (D6, D22); reenvio devolve a resposta original; mesma chave com outra operação → 422 | 2 | [x] (e2e/fase2-sync.md) |
| E10 | `vetorAtual` = **vetor da conta** (D21) em toda resposta de conta (criar, consultar, depositar, sacar, sincronizar, `GET /contas`) e no 409; o vetor da agência inteira continua no `/health` | 2 | [x] (e2e/fase2-sync.md) |
| E11 | `GET /contas`: contas do dono do token nesta agência, com `vetorAtual` (D15) | 2 | [x] (e2e/fase2-sync.md) |
| E7 | Tarefa 9.5 completa: saldo com vetor → depósito direto → sync com vetor antigo = 409 → sync com o `vetorAtual` do 409 = sucesso (os comandos PowerShell precisam do cabeçalho `Authorization: Bearer`, por causa de E8) | 2 | [x] (e2e/fase2-sync.md) |

## F — App offline-first (seção 10)

| ID | Requisito | Fase | Status |
|---|---|---|---|
| F1 | Armazenamento local (decisão D9: `hive_ce`) do saldo e do `vetorAtual` de cada conta consultada; a tela de saldo funciona offline com o último dado | 4 | [x] `lib/data/armazenamento.dart` (caixas `cache_<usuario>`/`fila_<usuario>`); E2E nº 1, 4, 5 e reload (IndexedDB na web) em [`e2e/fase4-offline.md`](e2e/fase4-offline.md) |
| F2 | Depósito/saque **sem conexão com a agência responsável** não falha: vai para a fila com o `vetorAtual` do momento | 4 | [x] sem rede e também com a agência parada e a rede ligada (D13); E2E em [`e2e/fase4-offline.md`](e2e/fase4-offline.md); testes `test/offline_test.dart` |
| F3 | UI otimista: saldo provisório imediato + indicação visual clara de "pendente" | 4 | [x] o saldo confirmado fica separado do provisório (laranja), nas duas telas; saque acima do provisório é bloqueado; E2E em [`e2e/fase4-offline.md`](e2e/fase4-offline.md) |
| F4 | Sincronização automática ao reconectar (`connectivity_plus`), sem a pessoa apertar nada | 4 | [x] `connectivity_plus` + retry a cada 5 s; sincronizou em 0,2 s após reconectar (Flutter web); E2E em [`e2e/fase4-offline.md`](e2e/fase4-offline.md) |
| F5 | 409 tratado de forma visível: avisa e mostra o estado real da conta (decisão D12: Reaplicar / Descartar) | 4 | [x] cartão "em conflito: não aplicada" com saldo real, vetor conhecido × atual e hora; Reaplicar pede confirmação mostrando o saldo depois; E2E em [`e2e/fase4-offline.md`](e2e/fase4-offline.md) |
| F6 | Tarefa 10.2 passo 5: operação offline + mudança por outro caminho (web ou PowerShell) → 409 visível | 4 | [~] no E2E o "outro caminho" é a API REST chamada pelo servidor de controle (o mesmo que um `Invoke-RestMethod`); o `demo-sprint3.ps1` (Fase 6) usa `Invoke-RestMethod` de verdade; E2E em [`e2e/fase4-offline.md`](e2e/fase4-offline.md) |
| F7 | Modo avião real no emulador | 4 | PENDENTE-ANDROID |

## X — Funcionalidade adicional (seção 2.1; regra completa no Sprint 1, README.md seção 2.1)

| ID | Requisito | Fase | Status |
|---|---|---|---|
| X1 | Comportamento **novo e observável** (refatoração, testes, ajustes cosméticos, autenticação ou frontend **não contam**) | 5 | [x] endpoint novo + regra nova (a líder recusa a liderança, 409/429) + 5 eventos novos no log; E2E [`e2e/fase5-renuncia.md`](e2e/fase5-renuncia.md) 33/33 |
| X2 | Escolha (D23): **renúncia da líder** com época de liderança, via `POST /bully/renunciar`, permitido só ao usuário com papel **operador** (D26) | 5 | [x] `src/services/bully.py` (`renunciar`), `bully_controller.renunciar`, `security.get_operador`; testes `tests/test_renuncia.py` (12) |
| X3 | Documentada em RESPOSTAS.md: o que faz e por que foi escolhida | 6 | [x] RESPOSTAS.md, "Funcionalidade adicional (Sprint 3)" |
| X4 | Print em `evidencias/sprint3/` (o nome `funcionalidade-adicional.png` segue a convenção do Sprint 1; o roteiro do Sprint 3 não fixa o nome) | 5 | [~] `evidencias/sprint3/funcionalidade-adicional.png` (+ `-terminal.png`); Android = PENDENTE-ANDROID |
| X5 | **Commit próprio**, separado das partes obrigatórias | 5 | [x] `fb757a9` (backend) e `3bd7d3d` (app), os dois `feat(extra): ...`; a correção das revisões vai em commit `fix(extra)` próprio |

## EV — Evidências (seção 4.2): prints reais com `Get-Date` visível

O roteiro (seção 4) pede o app em emulador Android ou dispositivo físico. Flutter
web no Chromium não é nenhum dos dois, por isso todo print de app tem uma versão
Android pendente com o aluno. Os prints gerados aqui são **validação provisória
feita com IA** (assim declarados no RESPOSTAS.md), e a evidência final planejada é a
execução do aluno com `demo-sprint3.ps1 -CapturarPrints`.

Plataforma das evidências (decisão D24): os prints gerados por IA saem de execuções
reais neste container (Linux, `pwsh` com `Get-Date` real, fuso de São Paulo, app
Flutter rodando como web no Chromium). Cada um é rotulado no
`evidencias/sprint3/README.md`. O `demo-sprint3.ps1 -CapturarPrints` permite ao
aluno refazer tudo no Windows e no emulador.

| ID | Arquivo | Seção | Fase | Passo do demo | Plataforma do print gerado aqui | Status |
|---|---|---|---|---|---|---|
| EV1 | `eleicao-inicial.png` | 5.4 | 1 | subir as 3 + `/bully/lider` nas 3 | Linux / pwsh | [~] `evidencias/sprint3/eleicao-inicial.png` (Linux, pwsh 7, Get-Date pt-BR); no Windows: `demo-sprint3.ps1`; o roteiro usa Windows: refazer com `demo-sprint3.ps1` |
| EV2 | `failover.png` | 6.3 | 1 | derrubar a líder + consultar as 2 | Linux / pwsh | [~] `evidencias/sprint3/failover.png` (Linux, pwsh 7); o roteiro usa Windows: refazer com `demo-sprint3.ps1` |
| EV3 | `historico-lideranca.png` | 7.2 | 1 | `historico_lideranca.py` | Linux / pwsh | [~] `evidencias/sprint3/historico-lideranca.png` (Linux, pwsh 7); o roteiro usa Windows: refazer com `demo-sprint3.ps1` |
| EV4 | `app-lider-atual.png` | 8.2 | 3 | app aberto, painel na líder 2 | Flutter web (Chromium) + terminal | [~] `evidencias/sprint3/app-lider-atual.png` (Flutter web + terminal com Get-Date) · versão Android = PENDENTE-ANDROID |
| EV5 | `app-failover.png` | 8.2 | 3 | derrubar a líder com o app aberto | Flutter web + terminal | [~] `evidencias/sprint3/app-failover.png` (Flutter web + terminal) · versão Android = PENDENTE-ANDROID |
| EV6 | `conflito-sincronizacao.png` | 9.5 | 2 | sync com vetor antigo → 409 | Linux / pwsh | [~] `evidencias/sprint3/conflito-sincronizacao.png` (Linux, pwsh 7); o roteiro usa Windows: refazer com `demo-sprint3.ps1` |
| EV7 | `app-offline.png` | 10.2 | 4 | "modo avião" + depósito pendente | Flutter web offline (Chromium) | [~] `evidencias/sprint3/app-offline.png` (rede do navegador desligada + terminal) · modo avião real = PENDENTE-ANDROID |
| EV8 | `app-sincronizacao.png` | 10.2 | 4 | reconectar → sincroniza sozinho | Flutter web + terminal | [~] `evidencias/sprint3/app-sincronizacao.png` (Flutter web + terminal) · versão Android = PENDENTE-ANDROID |
| EV9 | `funcionalidade-adicional.png` | 2.1 | 5 | renúncia da líder | Flutter web + pwsh | [~] `evidencias/sprint3/funcionalidade-adicional.png` (app) e `-terminal.png` (pwsh) · versão Android = PENDENTE-ANDROID |

## Q — Perguntas para o RESPOSTAS.md (com base no comportamento observado)

| ID | Pergunta (resumo) | Seção | Rascunho na fase | Status |
|---|---|---|---|---|
| Q-A1 | Por que o maior ID? Inverter a regra seria correto? | 5.5 | 1 | [x] RESPOSTAS.md, Sprint 3 |
| Q-A2 | Vários `TORNOU_LIDER` na subida: bug ou comportamento esperado? (com logs) | 5.5 | 1 | [x] RESPOSTAS.md, Sprint 3 |
| Q-A3 | `/bully/eleicao` sem autenticação é um problema real? (nossa decisão D7: protegemos) | 5.5 | 1 | [x] RESPOSTAS.md, Sprint 3 |
| Q-B1 | Heartbeat de 100 ms vs 60 s: trade-off | 6.4 | 1 | [x] RESPOSTAS.md, Sprint 3 |
| Q-B2 | Retomada da liderança por quem voltou: desejável? Problema no meio de uma operação | 6.4 | 1 | [x] RESPOSTAS.md, Sprint 3 |
| Q-B3 | Rede lenta > 1 s com o mesmo TIMEOUT | 6.4 | 1 | [x] RESPOSTAS.md, Sprint 3 |
| Q-C1 | Quantas trocas na tempestade e qual o custo (medido) | 7.3 | 1 | [x] RESPOSTAS.md, Sprint 3 |
| Q-D1 | Frequência do polling e trade-off (bateria/rede) | 8.3 | 3 | [x] RESPOSTAS.md, Sprint 3 |
| Q-D2 | Duas agências respondendo líderes diferentes na transição | 8.3 | 3 | [x] RESPOSTAS.md, Sprint 3 |
| Q-D3 | App Flutter vs frontend web: o que foi reaproveitado e o que mudou | 8.3 | 3 | [x] RESPOSTAS.md, Sprint 3 |
| Q-E1 | Por que comparar o vetor e não o saldo? | 9.6 | 2 | [x] RESPOSTAS.md, Sprint 3 |
| Q-E2 | Vetor por agência é simplificação: por quê, e como fazer por conta (nós fizemos, D21, com medição) | 9.6 | 2 | [x] RESPOSTAS.md, Sprint 3 |
| Q-E3 | O que o app faz com o 409 (descartar / tentar de novo / perguntar) | 9.6 | 2 | [x] RESPOSTAS.md, Sprint 3 |
| Q-F1 | Biblioteca de armazenamento, por quê, alternativas | 10.3 | 4 | [x] RESPOSTAS.md, Sprint 3 |
| Q-F2 | O que apareceu na tela no conflito e por que essa abordagem | 10.3 | 4 | [x] RESPOSTAS.md, Sprint 3 |
| Q-F3 | Riscos da UI otimista em um banco e como o design reduz | 10.3 | 4 | [x] RESPOSTAS.md, Sprint 3 |

## CM — Commits sugeridos pelo roteiro

| ID | Mensagem | Conteúdo do commit (o `git add` do roteiro) | Seção | Status |
|---|---|---|---|---|
| CM1 | `feat(bully): implementa mensagens de eleicao e coordenador` | serviço Bully, rotas, integração + EV1 (evidência na Fase 6) | 5.4 | [~] (junto com CM2) |
| CM2 | `feat(bully): adiciona heartbeat e failover automatico` | heartbeat + EV2. Ressalva: o heartbeat ficou na mesma classe da eleição, então CM1 e CM2 viraram um único commit com as duas mensagens no corpo; separá-los exigiria reescrever o código só para o histórico | 6.3 | [~] |
| CM3 | `feat(observabilidade): adiciona historico de liderancas` | `historico_lideranca.py` + EV3 (evidência na Fase 6) | 7.2 | [x] (adaa788) |
| CM4 | `feat(mobile): implementa app Flutter com painel de lideranca` | `app_mobile` + EV4, EV5. Ressalva: o commit becbe47 tem só o app; os prints oficiais saem do `demo-sprint3.ps1` na Fase 6 | 8.2 | [~] |
| CM5 | `feat(offline-first): adiciona endpoint de sincronizacao com deteccao de conflito via vetor` | `agencia/src` + EV6. Ressalva: o commit a09b98f tem só o código; os prints oficiais saem todos do `demo-sprint3.ps1` na Fase 6 e entram num commit de evidências | 9.5 | [~] |
| CM6 | `feat(mobile): implementa modo offline-first com fila de sincronizacao` | `app_mobile` + EV7, EV8 | 10.2 | [~] commit `9053ebb` (código do app); as evidências entram em `evidencias/sprint3/` na Fase 6 (desvio: o `git add` do roteiro inclui as duas coisas no mesmo commit) |
| CM7 | `feat(extra): ...` (commit próprio da funcionalidade adicional) | código + X4 + RESPOSTAS | 2.1 | [x] `fb757a9`, `3bd7d3d` e `d9cc936` (`feat(extra)`/`fix(extra)`); o print e o RESPOSTAS entram nos commits da Fase 6 |

## DOC — Documentação da entrega

| ID | Item | Fase | Status |
|---|---|---|---|
| DOC1 | RESPOSTAS.md com a seção `# Sprint 3` no topo (padrão dos sprints anteriores), todas as perguntas Q-*, a funcionalidade adicional, as decisões, as dívidas conhecidas e a declaração de uso de IA | 6 | [x] `RESPOSTAS.md` (a declaração de IA tem um aviso para o aluno conferir antes de entregar) |
| DOC2 | README: "Estado atual: Sprint 3" e como executar (Flutter, emulador `10.0.2.2`) | 0, 6 | [x] `README.md` (estado atual e links) + `RESPOSTAS.md`, "Como executar" + `app_mobile/README.md` |
| DOC3 | `evidencias/sprint3/README.md` (o que cada print mostra, plataforma, como refazer no emulador) | 6 | [x] `evidencias/sprint3/README.md` + `VIDEO.md` |
| DOC4 | `agencia/demo-sprint3.ps1` (Windows e Linux) + `roteiro-video-sprint3.md` + vídeo. O vídeo é **presumido a partir do Sprint 1** (lá valia 2 pontos); o roteiro do Sprint 3 não o pede | 6 | [x] `agencia/demo-sprint3.ps1` (testado no Linux/pwsh 7; o caminho Windows/5.1 não foi executado aqui) + `roteiro-video-sprint3.md` + `evidencias/sprint3/video-sprint3.mp4` (Linux, sem áudio) |
| DOC5 | `docs/sprint3/DEFESA.md` (guia para o aluno explicar cada parte) | 6 | [x] `docs/sprint3/DEFESA.md` |
| DOC6 | `docs/sprint3/e2e/faseN.md` com os testes de ponta a ponta e as medições | 0–6 | [x] `docs/sprint3/e2e/` (fases 0 a 5 e regressões) |
