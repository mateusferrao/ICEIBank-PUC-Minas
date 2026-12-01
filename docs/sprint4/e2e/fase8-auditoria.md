# Fase 8: auditoria final do repositório inteiro

Em 01/12/2026, três subagentes independentes revisaram o repositório **inteiro**, cada um com um foco:
1. adesão integral aos requisitos;
2. qualidade do código;
3. investigação de bugs.

O escopo cobriu o backend, o app Flutter, o frontend, `serverless/`, `localstack/`, `e2e/`, o compose, os Dockerfiles e os `.ps1`. Cada subagente recebeu só as fontes (roteiro, requisitos, código, relatórios), e não as conclusões da implementação. Nenhum deles alterou o repositório nem usou o Docker do ambiente.

Este relatório lista cada achado e o que foi feito com ele. "Corrigido" quer dizer que há um commit e, para bugs, um teste de regressão. Esse teste falha no código anterior e passa no novo.

## 1. Investigação de bugs (8 bugs, todos provados com um teste que falhava)

| # | Gravidade | Bug | Situação | Teste de regressão |
|---|---|---|---|---|
| 1 | alta | O aborto presumido da líder antiga contradizia o COMMIT feito pela nova líder com a mesma Idempotency-Key: o cliente recebia 422 "nenhum valor foi movido" para uma transferência feita, e podia refazê-la | Corrigido: o aborto presumido só vira resultado depois de entregue. Se um participante o recusa por estar ligado a outra coordenadora (`VINCULADA_A_OUTRO_COORDENADOR`, agora com `coordenadorDaTransacao`), a antiga aponta para a dona e não publica o comprovante ABORT | `agencia/tests/test_aborto_presumido_contradiz_commit.py` |
| 2 | média | Duas coordenadoras delegando uma para a outra deixavam o cliente em 409 EM_ANDAMENTO para sempre | Corrigido: a consulta detecta o ciclo e devolve 422 ABORT (`DELEGACAO_MUTUA`). Quem delega nunca dá COMMIT | `agencia/tests/test_delegacao_mutua.py` |
| 3 | média | `/sincronizar` (TRANSFERENCIA) repetido depois de um 503 RESULTADO_INCERTO dava 409 CONFLITO_VETOR, porque o próprio COMMIT tinha mudado o vetor | Corrigido: se o txId já foi votado nesta agência (o débito é dela), a comparação de vetor fica com a coordenação, que devolve o resultado real | `agencia/tests/test_sync_transferencia_incerta.py` |
| 4 | média/baixa | O relógio vetorial da coordenadora voltava para trás depois de um reinício, porque as reentregas que não iam para o log já tinham sido vistas pelos participantes | Corrigido: o vetor dessas reentregas é gravado no estado antes de sair, e `EstadoDuravel.vetores()` o considera | `agencia/tests/test_relogio_reentrega.py` |
| 5 | baixa | Uma queda entre gravar o estado e escrever o log deixava o extrato sem o movimento | Corrigido: os eventos que mudam saldo vão na mesma gravação (`logPendente`) e são escritos ao subir se faltarem no log | `agencia/tests/test_extrato_queda_entre_salvar_e_log.py` |
| 6 | baixa | Uma renúncia já encerrada antes do prazo voltava num reinício | Corrigido: só restaura se não houver `RENUNCIA_ENCERRADA` depois do último `LIDER_RENUNCIOU` | `agencia/tests/test_renuncia_encerrada_restaurada.py` |
| 7 | baixa | `gerar-comprovante` (código do roteiro): numa reentrega, o S3 mudava (`emitidoEm` novo) e o DynamoDB não; uma mensagem sem `txId` gravava `undefined.json` e voltava à fila para sempre | Corrigido: o DynamoDB (condicional) é gravado antes do S3, que recebe o `emitidoEm` do índice; uma mensagem inválida é descartada com log. Desvio do roteiro registrado em DECISOES | `agencia/tests/test_gerar_comprovante.py` (roda o `index.mjs` no Node com S3 e DynamoDB falsos) |
| 8 | baixa | `transacoes.py` quebrava com traceback quando a resposta era um JSON inesperado | Corrigido | `agencia/tests/test_transacoes_payload.py` |

**Suspeitas não provadas**, registradas como dívidas em `RESPOSTAS.md`:
- duas sincronizações concorrentes com o mesmo vetor (o app envia uma por vez);
- 5xx depois de aplicar no app;
- `DecidirIn.coordenador` opcional;
- o cache de 10 s da inscrição no outbox;
- a reentrega sequencial.

## 2. Adesão aos requisitos

| Id | Achado | Situação |
|---|---|---|
| R1 | `2pc-commit.png` tinha o painel de logs vazio | Corrigido: o print foi gerado de novo e mostra as duas fases nos logs |
| R2 | O Sprint 4 está só na branch do PR, não na `main` | **Decisão do aluno:** fazer o merge do PR na `main` antes da entrega |
| R3 | No 8.2, a resolução por consulta nunca aparecia (idade mínima de 6 s desde o voto) | Corrigido: uma participação PREPARADO lida do disco ao subir é consultada na hora, como no código de referência do roteiro. Teste: `test_preparado_lido_do_disco_ao_subir_consulta_a_coordenadora_na_hora` |
| R4 | Dois números de A2 e A3 vinham de uma execução antiga | Corrigido no `RESPOSTAS.md` |
| R5 | A descrição do `transacoes-js.png` estava errada | Corrigida em `evidencias/sprint4/README.md` |
| R6 | "JWT no lugar de `x-usuario`" (o roteiro do Sprint 4 não usa `x-usuario`) | Corrigido |
| R7 | `CRIAR_CONTA` e `COORDENADOR_REJEITADO` com nomes diferentes dos do roteiro | Documentado em DECISOES ("Nomes de eventos herdados") |
| R8 | Os commits foram feitos em dois dias e o autor é "Claude" | Já estava declarado: as datas em G7 e o uso de IA na declaração. A autoria agora também está explícita em `RESPOSTAS.md` |
| R9 | Ponteiros para o rascunho, que virou stub | Corrigidos para as seções do `RESPOSTAS.md` |
| R10 | Scripts do Sprint 2 e 3 que dependem do RabbitMQ não avisavam | Cabeçalho "HISTÓRICO" com o commit de cada sprint; `app_mobile/README.md` aponta para o Docker |
| R11 | Não havia prova do `flutter test` com 47 testes | Rodado de novo nesta fase: `flutter analyze` sem problemas e `flutter test` com 47 testes passando |

## 3. Qualidade do código

**Corrigidos:**
- `JWT_SECRET` agora é obrigatório no compose. O valor padrão do código está no Git, e com ele qualquer um forjaria um token de operador. Foi adicionado ao `.env.example`.
- `demo-sprint4.ps1` agora funciona no Windows PowerShell 5.1. Com `$ErrorActionPreference = "Stop"`, o progresso que o `docker compose` escreve no stderr virava um erro fatal.
- Código morto e docstring do Sprint 1/2 removidos de `idempotencia.py`.
- O filtro de log usava um evento que não existe (`BULLY_NOVO_LIDER`). Agora usa `TORNOU_LIDER`.
- Comentários desatualizados corrigidos: RabbitMQ, "melhor esforço", rotas do Bully, OFFSET e `test_mensageria`.
- Os `except Exception` largos no 2PC agora distinguem erro de rede (voto NAO, como antes) de erro do próprio código (também NAO, mas com traceback). Os laços de fundo mostram o traceback.
- Um valor de `FALHA_2PC` desconhecido agora gera um aviso na subida.
- `init.sh`: uma falha ao consultar a inscrição não inscreve a fila de novo, o que duplicaria eventos.
- `consultar-comprovante` passa a aceitar `_` no txId, o mesmo formato das agências, com `fullmatch`.
- Imports sem uso removidos do e2e. A constante `PREPARADO` substitui o texto solto.

**Não corrigidos (dívidas, com motivo):**

| Achado | Motivo |
|---|---|
| Formato de erro inconsistente (`detail`, `erro`, `mensagem`) | Mudar o envelope quebraria o app e o frontend, que já leem as três chaves. Fica como dívida |
| Nomes de campo variados (`agencia`, `idAgencia`, `minhaId`; `coordenadaPor`, `dona`) | Os nomes estão nos logs gravados e nos scripts de leitura (`mesclar_logs.py`, `historico_lideranca.py`). Renomear agora tem risco alto para ganho pequeno |
| Duplicação: corpo do 409, cabeçalho interno, ciclo de vida dos laços, roteadores de teste | Refatoração sem mudança de comportamento, deixada para depois da entrega |
| Testes que dependem de tempo (`sleep`) e fixtures importadas entre arquivos de teste | Passam de forma estável (246/246). Mover as fixtures para o `conftest.py` fica como dívida |
| Configuração espalhada; hashes Argon2 calculados a cada import; enumeração de usuários pelo tempo de resposta; parâmetros mortos do token de serviço | Baixo impacto para o trabalho; registrado |
| `pytest` dentro da imagem de produção; a imagem roda como root; tags `python:3.11-slim` e `nginx:alpine` sem versão fixa | Higiene de imagem; registrado |
| Mensagens sem acento no `mesclar_logs.py` e no `index.mjs` | O texto do `index.mjs` é o do roteiro |
| Arquivos do ambiente de validação (`e2e/validacao/`, `ambiente-container.sh`) misturados à entrega | Documentados como só de validação; mantidos para quem quiser reproduzir |

## 4. Regressão depois das correções

- `cd agencia && .venv/bin/pytest -q`: **246 passed**. Eram 230 antes da auditoria; os 16 testes novos cobrem os 8 bugs, o R3 e a Lambda.
- `cd app_mobile && flutter analyze && flutter test`: nenhum problema e **47 testes passando**.
- E2E reais de todas as fases e regressão dos Sprints 1–3, com as 3 agências e o LocalStack em containers:

| Relatório | Resultado |
|---|---|
| [`fase8-regressao-fase1.md`](fase8-regressao-fase1.md) (Parte A) | 30/30 |
| [`fase8-regressao-fase2.md`](fase8-regressao-fase2.md) (Parte B) | 27/27 |
| [`fase8-regressao-fase3.md`](fase8-regressao-fase3.md) (Parte C) | 26/26 |
| [`fase8-regressao-fase4.md`](fase8-regressao-fase4.md) (Partes D e E: 5 cenários, 3 repetições cada) | 43/43 |
| [`fase8-regressao-fase5.md`](fase8-regressao-fase5.md) (Parte F, LocalStack) | 47/47 |
| [`fase8-regressao-fase6.md`](fase8-regressao-fase6.md) (outbox) | 21/21 |
| Sprints 1 e 2, Bully, sincronização, renúncia, frontend web, app e offline (`fase8-regressao-*.md`) | sem falhas |

**Primeira execução (registrada, sem esconder nada).** Na primeira rodada, três testes falharam:
- **Fase 2 (23/27):** com o R3, a agência que reinicia pergunta à coordenadora gravada na hora. O teste fazia o papel da coordenadora 2 com a agência 2 de verdade no ar, e ela respondeu ABORT, que é o certo pelo protocolo. O teste passou a parar a agência 2 nesses cenários, como a tarefa 6.5 do roteiro.
- **Fase 4 (42/43):** no cenário 4, a primeira resposta foi 200 e o COMMIT foi aplicado; só a repetição com a mesma chave recebeu 503. O relatório não guardou o código desse 503. A suspeita é a eleição que segue o reinício da agência 2, porque, com a entrega agora logo na subida, a repetição saía mais cedo. O teste passou a esperar a líder antes de repetir e a registrar o código da resposta.
- **App offline (1 falha):** a corrida já conhecida da automação da tela ("Informe o valor."). O app estava offline, então o backend não participou.

As três passaram ao serem executadas de novo.
