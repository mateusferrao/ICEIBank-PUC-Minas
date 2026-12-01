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
- **Nomes.** `transacoes.js` vira `agencia/transacoes.py`; o print mantém o nome `transacoes-js.png`, conforme as seções 4.2 e 9.2.
- **Nomes de eventos herdados.** Os eventos do 2PC e da nuvem têm os nomes do roteiro (`2PC_*`, `NUVEM_*`). Dois eventos que já existiam antes do Sprint 4 mantêm o nome dos sprints anteriores, para não quebrar o `mesclar_logs.py`, o `historico_lideranca.py` e os logs já gravados: `CRIAR_CONTA` (no roteiro, `CONTA_CRIADA`) e `COORDENADOR_REJEITADO` (no roteiro, `LIDER_MENOR_REJEITADO`). `DEPOSITO`, `SAQUE` e `LIDER_ANUNCIADO` são iguais aos do roteiro.
- **Relógio vetorial.** O roteiro diz que ele "reinicia em zero" (seção 2, Pergunta A3). Aqui ele já era restaurado do log de eventos desde o Sprint 2 e agora também é restaurado do estado durável (regra T3). A Pergunta A3 é respondida com base nisso.
- **Bully, seção 6.4** ("COORDENADOR de ID menor é recusado"). Já foi implementado no Sprint 3 (`bully.receber_coordenador`). Fica conferido por teste e não é reescrito.
- **"Reorganizar, não descartar" (seção 4).** A decisão S4-D5 tira o RabbitMQ (consumer e DLQ do Sprint 2) do runtime, porque o 2PC substitui o caminho de crédito. Essa é uma interpretação do roteiro: a seção 2 diz que o problema do Sprint 2 é justamente esse caminho, e o compose da seção 5.7 não tem RabbitMQ. O código do Sprint 2 continua no histórico do git (a195975).

  A comparação pedida em 7.3.5 usa a regressão do Sprint 2, rodada ainda com o RabbitMQ na Fase 1 (`docs/sprint4/e2e/fase1-regressao-s1-s2.md`, conciliação): a conta 0 terminou com 69,70, porque o débito de 5 para uma conta inexistente foi para a DLQ e não voltou. A mesma regressão, com o 2PC, está em `fase3-regressao-s1-s2.md` e dá 74,70, sem nenhum débito perdido.
- **Transição nas Fases 1 e 2.** O compose do Sprint 4 já não tem RabbitMQ. Sem `RABBITMQ_URL`, a agência sobe com um broker ausente e a transferência entre agências pelo caminho antigo responde 503 e estorna o débito. Isso vale até a Fase 3, quando a transferência passa a ser 2PC. A transferência na mesma agência funciona nessas fases.
- **Códigos de status além dos do roteiro (seção 7.2).** O roteiro prevê 200 (COMMIT), 422 (ABORT com motivos) e 503 (sem líder ou coordenador inacessível). Este projeto mantém os três e acrescenta:
  - **400**: origem igual ao destino, conferido antes do 2PC; era assim desde o Sprint 1.
  - **Valor inválido** (zero, negativo, mais de 2 casas): **422** de validação do FastAPI, com `mensagem` "Dados inválidos (...)" e sem campo `resultado`. O roteiro usa 400. O 422 vem do Sprint 1 (pydantic), e o cliente separa os dois casos pelo `resultado`/`codigo`.
  - **404/403**: só quando a conta de **origem** é desta agência e não existe ou não é do usuário. É o contrato dos Sprints 1 a 3, conferido antes de abrir a transação. O **destino** não é conferido antes: quem diz se ele existe é o voto do participante, e o cliente recebe **422 ABORT** `CONTA_INEXISTENTE`, como na tarefa 7.3-5, inclusive na porta 4000. Quando a origem é de outra agência, também é o participante que confere: 422 ABORT com o motivo.
  - **409 `EM_ANDAMENTO`**: a mesma Idempotency-Key ainda está em votação.
  - **422 com `codigo: CHAVE_REUTILIZADA`**: mesma chave com outro corpo (regra do Sprint 3, D22). O campo `codigo` separa esse caso de um ABORT.
  - **503 com `codigo`**:
    - `SEM_LIDER`: eleição em andamento;
    - `COORDENADOR_INACESSIVEL`: este pedido não chegou à líder;
    - `RESULTADO_INCERTO`: o pedido saiu e não houve resposta.

    Nos três, repetir com a mesma chave é seguro.
  - **409 `EM_ANDAMENTO`** também quando a transação é de **outra** coordenadora, uma líder anterior. A resposta traz `coordenadorDaTransacao`, e a agência de entrada pergunta o resultado a ela.
  - **Corpo dos erros**: o campo é `detail`, como em todo o projeto desde o Sprint 1 (FastAPI), em vez do `erro` do código Node.
- **Quando o cliente pode trocar de chave.** Só depois de um resultado certo: 2xx, 400, 403, 404 ou 422. Em qualquer 409, 5xx, 401 ou falta de resposta, o app e o frontend repetem com a **mesma** Idempotency-Key.

  Motivo (revisão técnica da Fase 3, bug 1): um 503 `COORDENADOR_INACESSIVEL` ou `SEM_LIDER` que chega logo depois de um resultado incerto não prova que nada aconteceu. A líder antiga pode ter gravado um COMMIT e cair, e uma chave nova viraria uma segunda transferência.
- **Tempos.** O encaminhamento para a líder usa o timeout de 15 s do roteiro (7.2), com um limite total por `asyncio.timeout`; se a resposta não vier, a agência ainda pergunta o status por até 2 s. O app espera 20 s na transferência. A regra T2 citava "~8 s" e "~10 s"; valem estes números.
- **Troca de líder no meio de uma transação (revisão técnica da Fase 3, bugs 2 e 3).**
  - A nova líder que recebe um txId ligado a outra coordenadora **não** decide por ela: não grava `2PC_DECISAO_*` nem comprovante. Ela registra `2PC_DELEGADA_A_OUTRA_COORDENADORA` e só desfaz o que tivesse ficado ligado a ela mesma.
  - O `/2pc/status` dessa líder devolve `coordenadaPor`, e quem pergunta vai até a dona.
  - Quando o resultado vem da coordenadora antiga, a agência de entrada também compara a impressão do pedido: a mesma chave com outro valor dá 422 `CHAVE_REUTILIZADA`.
- **Eventos novos do coordenador:**
  - `2PC_ENTREGA_RECUSADA`: o participante recusou a decisão de forma definitiva (409 com código);
  - `2PC_DELEGADA_A_OUTRA_COORDENADORA`.

  `2PC_DECISAO_ENVIADA` é registrado na 1ª tentativa e depois a cada 20, porque a reentrega tenta a cada 3 s.
- **Transferência sincronizada bloqueada por reserva.** Fica 422, ao contrário do saque (S4-D12): a chave já virou um ABORT gravado, e repeti-la não muda o resultado. Para tentar de novo, a operação precisa de uma chave nova. O app não manda transferência pela fila offline (D8).
- **Sem Idempotency-Key.** O txId é um `uuid4`: sem chave não há como reconhecer um reenvio, como em toda a API desde o Sprint 1.
- **`BULLY=0` (sem eleição).** A própria agência coordena o 2PC. Isso serve aos testes de uma agência só e ao `demo-sprint2.ps1`; com o Bully ligado e sem líder, a resposta é 503 `SEM_LIDER`, como no roteiro.
- **Unidade do valor.** O evento do comprovante e o comprovante levam `valor` em **reais**, a mesma unidade da API. Internamente o saldo continua em centavos.
- **Prints e vídeo.** O roteiro (seção 4) pressupõe Windows com PowerShell. Aqui, os prints e o vídeo são capturas reais feitas pela IA no container Linux (Docker, PowerShell 7, `Get-Date` real). Isso é declarado no `RESPOSTAS.md` e no `evidencias/sprint4/README.md`, como no Sprint 3.
- **Commits "ao longo das 3 semanas" (seção 4.4).** Os commits têm as datas reais em que o trabalho foi feito, sem datas fabricadas. Se o trabalho ficar concentrado em poucos dias, isso é dito no `RESPOSTAS.md`.

## Regras técnicas da revisão independente do desenho

1. **Vínculo com o coordenador.** O participante grava o id do coordenador.
   - Um `preparar` da mesma transação vindo de **outro** coordenador recebe NAO, com motivo `VINCULADA_A_OUTRO_COORDENADOR`. Uma decisão de outro coordenador é ignorada.
   - O participante em dúvida pergunta **ao coordenador gravado**, nunca à líder atual.
   - Isso impede que uma troca de líder no meio da transação produza duas decisões para o mesmo txId.
2. **Chave de idempotência em erro incerto.**
   - `503 RESULTADO_INCERTO`: o pedido saiu e não houve resposta. Antes de responder, a agência consulta `/2pc/status` por ~2 s.
   - O cliente só troca de chave depois de um resultado certo (ver "Quando o cliente pode trocar de chave" acima, que substitui a versão anterior desta regra).
   - Orçamento de tempo: voto (2 s) < encaminhamento (15 s) < timeout do app (20 s).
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
    - Origem remota: quem confere é o participante da origem, que vota NAO com o motivo (conta inexistente ou acesso negado). O cliente recebe **422 ABORT** com esse motivo, como no roteiro.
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

## Detalhes do participante (Fase 2) que vão além do código de referência

- **Ordem das partes.** A rota `/2pc/status/{txId}` e os pontos de falha `coordenador-antes-de-decidir` e `coordenador-apos-decidir` chegam com o coordenador, na Parte C (Fase 3). Antes disso, o participante em dúvida não recebe resposta, registra o bloqueio e fica esperando.
- **Bloqueio só quando a coordenadora não responde.** Se ela responde `EM_ANDAMENTO`, a votação ainda está correndo e isso **não** é registrado como bloqueio. É o mesmo critério do código de referência, onde o aviso fica no `catch`.
- **Eventos e estado novos:**
  - `2PC_LAPIDE_ABORT`: um ABORT de uma transação desconhecida grava uma participação com estado `LAPIDE` e `operacao: null`, que aparece no `/2pc/transacoes` (regra T6).
  - `2PC_DECISAO_IGNORADA`: chegou uma decisão de uma coordenadora que não é a da transação (regra T1).
- **`decidir` sem `coordenador`.** O corpo da tarefa 6.5 (`{"txId":"teste-1","decisao":"COMMIT"}`) não diz quem decidiu, e é aceito assim. O vínculo da regra T1 só é conferido quando a coordenadora se identifica, o que o coordenador desta implementação sempre faz. Isso é um limite: com o token interno, alguém pode decidir sem se identificar (ver Pergunta A4).
- **`aplicadas`.** A resposta do `decidir` traz quantas operações foram aplicadas agora: 1 ou 2 na primeira vez e 0 numa decisão repetida. Isso torna a idempotência visível.
- **Vínculo pela transação inteira.** O vínculo vale para o txId inteiro, não para cada `txId:tipo`. Assim, numa troca de líder no meio de uma transferência dentro da mesma agência, a nova líder não consegue ligar o crédito a ela enquanto o débito está com a antiga. Se conseguisse, o dinheiro ficaria preso para sempre (revisão técnica da Fase 2, bug 1, reproduzido e corrigido).
- **Transação já abortada aqui.** Se este participante já tem uma lápide ou outra operação ABORTADA do mesmo txId, um `preparar` atrasado vota NAO (`JA_ABORTADA`) e não reserva nada (revisão técnica, bug 2).
- **409 do `decidir` com `codigo`:**
  - `TRANSACAO_DESCONHECIDA`: COMMIT de algo que nunca chegou aqui;
  - `VINCULADA_A_OUTRO_COORDENADOR`;
  - `DECISAO_CONFLITANTE`: COMMIT de algo abortado, ou o contrário.

  As três respostas são definitivas, e a coordenadora não deve insistir nelas.
- **O mesmo `txId:tipo` com outra conta ou outro valor.** Recebe NAO (`OPERACAO_DIFERENTE`), sem mexer no que já foi votado.
- **Idade mínima antes de perguntar.** O participante só pergunta pela decisão depois de 6 s desde o voto (`PARTICIPANTE_IDADE_MINIMA_S`): mais que o prazo de voto (2 s) somado a uma entrega (2 s). Antes disso a transação está em andamento, não em dúvida. Isso evita perguntar enquanto a coordenadora ainda vota (e receber um "desconhecida, ABORT" cedo demais) e evita um falso "bloqueado" nos logs.
- **Regras que ficam para o coordenador (Parte C):**
  - gravar `PREPARANDO` antes do primeiro `preparar`;
  - responder `EM_ANDAMENTO` (e não ABORT) para uma transação em votação;
  - mandar sempre o próprio id no `decidir`.
- **Marcador de falha.** O nome é `falha-2pc-agencia-N-<ponto>.consumida`, no lugar de `falha-N-<ponto>.consumida`. O comando de limpeza do roteiro (`rm -f /dados/falha-*`) continua valendo.
- **Ponto `participante-antes-de-aplicar`.** Só dispara quando ainda há algo `PREPARADO` para aplicar; uma decisão repetida não derruba a agência.

## Observações sobre o próprio roteiro

Pontos para avisar o professor, como pede a nota de transparência. Não são defeitos deste projeto.

- **Tarefa 6.5 numa agência com o 2PC completo.** O participante em dúvida pergunta ao coordenador gravado a cada 3 s. Se a agência 2 está no ar e é da versão final, ela não conhece `teste-1` e responde ABORT ("transação desconhecida, aborto presumido", seção 7.1). Com isso, a reserva é liberada antes de a pessoa mandar o COMMIT à mão. O código de referência do roteiro faz o mesmo, porque a rota `/2pc/status` já está em `routes.js` (6.3).

  Aqui a tarefa 6.5 é feita de dois jeitos:
  - **com a agência 2 parada** (`docker compose stop agencia-2`): o participante fica em dúvida e a decisão manual é aplicada. É o resultado que o roteiro espera.
  - **com ela no ar**: o aborto presumido aparece, e isso também é registrado.
- **Cenário 8.5 com `restart: on-failure`.** O Docker reinicia o coordenador na hora, e ele aborta e entrega a decisão antes de dar tempo de rodar `docker compose stop`. Para um bloqueio reproduzível, a política do container da líder é trocada antes de injetar a falha (`docker update --restart=no <container>`) e restaurada depois.
- **Cenários 8.3 e 8.4: o que o cliente vê (observado na Fase 4).** Antes de responder 503 `RESULTADO_INCERTO`, a agência de entrada pergunta `/2pc/status` à coordenadora durante alguns segundos. Com `restart: on-failure`, a líder volta em cerca de 1 s, dentro dessa espera. Por isso, nas 3 repetições:
  - no 8.3, o cliente recebeu **422** com o código `ABORTO_PRESUMIDO`;
  - no 8.4, recebeu **200 COMMIT** (`consultadoNaCoordenadora`), e não o erro que o roteiro descreve.

  O 503 do roteiro aparece quando a líder fica fora mais tempo que a espera. Isso foi reproduzido no **cenário 4b** (`docker update --restart=no`):
  - o cliente recebeu 503;
  - repetir a chave com a líder fora deu 409 `EM_ANDAMENTO`, sem segunda transferência;
  - com a líder de volta, o COMMIT foi entregue e a repetição deu 200, uma única vez.

  Com o pedido feito direto na líder, a conexão cai sem resposta.
- **Cenários 8.2 e 8.3: como o participante fica sabendo.** O roteiro diz que o participante em dúvida pergunta ao coordenador (`2PC_RESOLVIDA_POR_CONSULTA`). Aqui ele só pergunta depois de 6 s em dúvida (idade mínima, regra da Fase 2), e a decisão costuma chegar antes por outro caminho. Os logs anexados a `docs/sprint4/e2e/fase4-falhas.md` mostram qual caminho foi usado em cada caso:
  - **8.2:** na execução da Fase 4, a agência que caiu recebeu o ABORT pela **reentrega da coordenadora** (a cada 3 s) assim que voltou (`2PC_ABORT_APLICADO` logo depois do "Application startup complete"). Foi assim nas 3 repetições. **Na auditoria final (R3)**, isso passou a seguir o roteiro: uma participação PREPARADO lida do disco ao subir já está em dúvida e é consultada na hora, sem a idade mínima. Na nova execução (`fase8-regressao-fase4.md`), as 3 repetições registraram `2PC_RESOLVIDA_POR_CONSULTA`.
  - **8.3:** a agência 0 é a **agência de entrada**. Ao perguntar `/2pc/status` para responder o cliente, ela recebe o ABORT presumido e o aplica à própria participação (regra T7). A agência 1 recebe pela reentrega.

  Em nenhuma das repetições a reserva ficou presa: no 8.3, ela já estava liberada quando o cliente recebeu a resposta. O caminho da **consulta** aparece de verdade quando a coordenadora fica fora mais tempo que a idade mínima: no cenário 5 (`bloqueio.png`, as duas agências) e no 4b (agência 1). Ele também é coberto pelos testes `test_participante.py`.
  A decisão aplicada é a mesma por qualquer caminho. Desde a correção do relógio da Fase 4, a aplicação também fica **causalmente depois** da decisão no vetor, inclusive pela agência de entrada.
- **Referência errada do print `bloqueio.png`.** Aponta para "seção 8.4", mas o bloqueio é o 8.5.
- **Seção 11 ausente.** Ela é citada em 2.2, mas não existe no texto.
- **`.env.example`.** É citado na 10.6, mas não aparece na estrutura da 4.1.
- **Comentário do `falhas.js`.** Fala em "testes da Parte C", mas os testes de falha são da Parte D.

## Parte F (Fase 5): o que é diferente do roteiro e por quê

- **`eventos_nuvem.py` em vez de `eventosNuvem.js`.** É um porte para Python (boto3), com o mesmo comportamento:
  - só fica ativo com `SNS_TOPIC_ARN`;
  - publica logo depois de `falhar('coordenador-apos-decidir')`, em segundo plano;
  - tem timeout de 2 s para conectar e 2 s para ler, e nenhuma nova tentativa;
  - registra `NUVEM_EVENTO_PUBLICADO` ou `NUVEM_PUBLICACAO_FALHOU`;
  - a recuperação não publica.

  Diferenças:
  - a região vem de `AWS_REGION`, que o compose define, porque o boto3 sozinho só lê `AWS_DEFAULT_REGION`. O teste com o boto3 de verdade pegou isso: sem a correção, toda publicação daria `NoRegionError`;
  - o `decididaEm` sai no mesmo formato do `toISOString()` (UTC com `Z`);
  - ao subir, cada agência diz no log se a nuvem está ligada.
- **`init.sh` além do script da seção 10.5.** O roteiro pede para rodá-lo de novo a cada vez que o LocalStack sobe, e foi feito para isso:
  - **pode rodar de novo sem erro:** cada recurso só é criado se não existe, e o código das funções é atualizado (`update-function-code`) a partir dos `.zip`;
  - confere se os `.zip` existem antes de começar;
  - recria o API Gateway se uma execução anterior parou no meio (a API só conta como completa quando o estágio `prod` existe).

  Ele também cria o que a tarefa 10.6.7 pede e o roteiro não traz pronto: a 2ª função e o API Gateway REST. A API ganha o id fixo `iceibank` pela tag `_custom_id_` do LocalStack (documentação "API Gateway", custom IDs), para a URL do comprovante não mudar a cada vez que o LocalStack sobe: `http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes/<txId>`.
- **`consultar-comprovante`** (S4-D7, Python), sem código de exemplo no roteiro. Responde:
  - **200** com `{txId, indice, comprovante}`: o índice do DynamoDB e o JSON completo do S3. Se o índice existe e o JSON não, devolve `comprovante: null` em vez de falhar;
  - **404** com `erro` e uma observação: o comprovante leva alguns segundos para ser gerado; na 1ª execução da Lambda foram 7 a 9 s nas execuções do E2E;
  - **400** para um txId fora do formato (letras, números e hífen, até 100 caracteres), sem consultar nada.

  O campo de erro é `erro`, e não o `detail` das agências, porque a resposta vem da nuvem e não da API das agências.
- **`serverless/empacotar.ps1`.** Faz o item 2 da tarefa (o mesmo `Compress-Archive`) para as **duas** funções e funciona de qualquer pasta. Foi executado aqui no PowerShell 7 em Linux; no Windows, `powershell -ExecutionPolicy Bypass -File serverless\empacotar.ps1`.
- **`DISABLE_DEPRECATION_NOTICE: "1"` no serviço `localstack` do compose.** O `awslocal` desta versão da imagem imprime, a cada comando, um aviso de que é legado (recomenda o `lstk aws`). A variável é lida pelo próprio `awslocal` da imagem (conferido no código dele) e só desliga o aviso. Os comandos do roteiro continuam iguais.
- **Rede das Lambdas.** A documentação do LocalStack diz que `LAMBDA_DOCKER_NETWORK` (padrão `bridge`) "precisa ser a rede do container do LocalStack". O compose do roteiro não define essa variável, e as duas funções rodaram e alcançaram o LocalStack sem ela neste ambiente. Ela não foi acrescentada: se no Windows a Lambda não alcançar o LocalStack, é o primeiro ponto a verificar.
- **Outbox.** Ver a seção "Funcionalidade adicional (Fase 6): padrão outbox" abaixo. A Fase 5 rodou antes de o outbox existir, já no comportamento do roteiro (melhor esforço). Desde a Fase 6, `e2e/s4_fase5.py` e os prints da Parte F fixam `OUTBOX=0`, para reproduzir esse comportamento; o padrão do compose é `OUTBOX=1`.
- **Duas observações da revisão técnica, mantidas:**
  - **Ordem das gravações da `gerar-comprovante`.** Ela grava o S3 antes do `PutCommand` condicional do DynamoDB, como no roteiro. Numa reentrega, o JSON do S3 ganha um `emitidoEm` novo e o índice fica com o da 1ª vez. O E2E mostra isso. Gravar o S3 só depois do DynamoDB manteria os dois iguais, mas afastaria a Lambda do código do roteiro.
  - **Timeouts e DNS.** O `connect_timeout` e o `read_timeout` de 2 s limitam a conexão e a leitura (o E2E pausa o LocalStack e mede), mas não a resolução de nome. Com o container parado, o DNS do Docker responde na hora, e a falha é imediata.
- **Commits da Parte F.** O roteiro (10.6, item 11) faz um único commit com a mensagem `feat(nuvem): localstack com sns, sqs, lambda, s3 e dynamodb`. Aqui a parte foi feita em vários commits pequenos (código, E2E, prints, correções das revisões). O commit que fecha a Fase 5 usa a mensagem literal do roteiro.

## Funcionalidade adicional (Fase 6): padrão outbox

**O problema (Pergunta F3).** No modo do roteiro, a publicação do comprovante é uma tentativa só, logo depois da decisão. A Fase 5 mostrou três jeitos de perder o comprovante de uma transferência que aconteceu:
- **LocalStack fora do ar** na hora: o evento se perde;
- **coordenadora cai** entre gravar a decisão e publicar: a recuperação não republica;
- **aborto presumido** decidido pela recuperação: nunca é publicado.

**O que foi feito** (`agencia/src/services/eventos_nuvem.py`, `coordenador._decidir`):
- **Gravação.** O evento é gravado no `outbox` do estado **no mesmo `salvar()` da decisão**: as duas coisas vão juntas para o disco, ou nenhuma vai.
- **1ª tentativa.** Acontece logo depois da decisão, como antes. Se o SNS aceita, a entrada sai do outbox (gravando).
- **Publicador em segundo plano.** A cada `OUTBOX_INTERVALO_S` (3 s), ele tenta de novo cada entrada pendente, até o SNS aceitar. Como a entrada está no disco, isso continua depois de uma queda da agência. O aborto presumido da recuperação também entra no outbox e é publicado.
- **Só publica se o tópico tem inscrição** (`list_subscriptions_by_topic`). Logo depois de o LocalStack reiniciar (ele não guarda estado), ou com o `init.sh` rodado pela metade, o tópico pode existir sem a fila. Publicar ali "dá certo" e o evento vai para ninguém. Nesse caso, a entrada fica pendente.
  - Uma conferência que deu certo vale por 10 s, mas qualquer falha a invalida. Assim, depois de a nuvem cair, a próxima tentativa confere a inscrição de novo.
  - A única janela que sobra: o LocalStack reinicia, e o tópico é recriado sem a fila, dentro de 10 s da última conferência, **sem nenhuma publicação falhar no meio**.
- **Concorrência.** A 1ª tentativa e o publicador não publicam o mesmo txId ao mesmo tempo. A passada também não republica uma entrada que já saiu do outbox enquanto ela trabalhava com a cópia da lista. A revisão técnica reproduziu essa publicação dupla (`[X, A, X]`), e o teste `test_passada_nao_republica_o_que_a_1a_tentativa_acabou_de_publicar` falha sem a correção.
- **Nuvem fora.** A passada para na 1ª falha de "nuvem indisponível" (conexão, timeout, tópico inexistente ou sem inscrição), em vez de esperar o timeout de cada entrada, uma atrás da outra. Um erro que é só de uma entrada não segura as outras. Não há limite de tentativas: uma entrada que o SNS nunca aceitar fica pendente (e visível no `transacoes.py`).
- **Duplicatas.** Ainda podem acontecer: a agência pode cair entre o SNS aceitar e a entrada sair do disco. São inofensivas, porque a `gerar-comprovante` é idempotente. A entrega é "pelo menos uma vez" de ponta a ponta.
- **Log.** Com a nuvem fora por muito tempo, o publicador tenta a cada 3 s.
  - O `NUVEM_PUBLICACAO_FALHOU` só sai na 1ª tentativa e a cada 20, e só nessas vezes o contador de tentativas é gravado. Ele fica na própria entrada, sobrevive a reinícios, e é o mesmo número que o log mostra.
  - O `NUVEM_EVENTO_PUBLICADO` traz `tentativa` e, quando foi o publicador, `pelo: outbox`.
  - Cada publicação que dá certo custa uma gravação a mais do estado (a entrada sai do outbox).
- **Observabilidade.** `GET /2pc/transacoes` inclui o outbox, e o `transacoes.py` mostra `[outbox] N evento(s) de comprovante pendente(s)`.
- **`OUTBOX=0`** (também `false`/`off`) volta ao modo do roteiro: uma tentativa, sem nada no outbox. Serve para comparar e para responder à F8 nos dois modos.
  - Entradas gravadas antes, com o outbox ligado, ficam no disco sem ninguém reenviar. A agência avisa disso ao subir.
  - As decisões tomadas com o `SNS_TOPIC_ARN` vazio nunca geram comprovante.
  - O `OUTBOX_INTERVALO_S` tem mínimo de 0,5 s.
- **Limite da prova de "uma vez só".** O E2E confere que cada evento tem **um** `NUVEM_EVENTO_PUBLICADO` no log da coordenadora, inclusive com transferências novas no meio da drenagem. Uma queda entre o SNS aceitar e a entrada sair do disco republicaria o evento sem deixar essa linha. Isso é o "pelo menos uma vez" do padrão, e a Lambda idempotente absorve.

**Por que esta.** É a resposta da própria Pergunta F3, faz sentido para um banco (o cliente não fica sem comprovante) e reaproveita o que o projeto já tem: a gravação atômica do estado e a Lambda idempotente. Ela foi escolhida pelo aluno (S4-D3).

## Dívidas conhecidas (apontadas nas revisões e não corrigidas)

São pontos que as revisões independentes acharam e que ficaram de fora de propósito, por serem raros ou só de texto. Nenhum deles cria nem perde dinheiro.

- **Nova líder que cai antes de repassar a transação** (revisão técnica da Fase 4). Uma nova líder recebe a repetição de um txId que é da líder antiga. Se ela cair depois de gravar PREPARANDO e antes de registrar o repasse (`_delegar`), ao voltar o `recuperar()` marca essa coordenação como aborto presumido, sem `coordenadaPor`. Um cliente que repetir a chave **nessa** agência pode ouvir "nenhum valor foi movido", enquanto a dona (a líder antiga) faz COMMIT. Os participantes não são afetados: estão vinculados à dona e recusam a decisão da outra. O que muda é só a resposta ao cliente nesse caminho, que exige uma queda exatamente nesse ponto. A correção seria o `recuperar()` repassar a transação quando os votos gravados tiverem `VINCULADA_A_OUTRO_COORDENADOR`.
- **Saque online recusado (422) sem `codigo`** (`contas_controller._aplicar`). O app distingue "saldo insuficiente" de "dinheiro reservado" pelo texto do `detail`. Na sincronização offline, o mesmo caso tem código próprio (409 `SALDO_RESERVADO`).
- **Motivo genérico no participante.** A participação abortada guarda "Decisão ABORT do coordenador.", seja o ABORT por voto, por timeout ou por aborto presumido. O motivo de verdade está na coordenação (`transacoes.py` mostra os votos) e na resposta ao cliente.
- **Corrida no teste do app offline** (`e2e/fase4_offline.js`). Na regressão da Fase 4, a 1ª execução deu 26/36: o 2º valor digitado (o saque de 5) não entrou na fila, e as verificações seguintes falharam em cascata. A reexecução, sem mudança de código, deu 36/36. A causa provável é a tela limpar o campo um quadro depois de o teste digitar o próximo valor, risco que o próprio teste comenta. É uma instabilidade do teste, não do app: o mesmo fluxo passou no Sprint 3 e na regressão da Fase 3 (`fase3-regressao-offline.md`, 36/36).

## Ambiente de validação (não faz parte da entrega)

O container onde a IA valida tem um proxy TLS. Para o Docker funcionar aqui, há três ajustes **só deste ambiente**; o `Dockerfile` e o `docker-compose.yml` do aluno não mudam. Detalhes em `AMBIENTE.md`.

- Uma imagem base `python:3.11-slim` local que confia na CA do proxy.
- Um encaminhador (`socat`) do bridge do Docker para o proxy.
- Overrides só de validação em `e2e/validacao/`:
  - `Dockerfile.python-ca`, a base com a CA;
  - `compose.nuvem.yml`, que dá ao LocalStack o proxy (`HTTPS_PROXY` para o encaminhador) e a CA, para ativar a licença.

## Auditoria final (Fase 8): mudanças de comportamento

Três auditorias independentes revisaram o repositório inteiro: requisitos, qualidade e bugs. O relatório está em `docs/sprint4/e2e/fase8-auditoria.md`. As mudanças que alteram o que o roteiro descreve:

- **`gerar-comprovante` (bug 7).** O DynamoDB (condicional) é gravado antes do S3, e o S3 recebe o `emitidoEm` do índice. Uma reentrega não troca mais o comprovante, e S3 e DynamoDB não divergem. Uma mensagem sem `txId` ou `resultado` válidos é descartada com log, em vez de voltar à fila para sempre. Na AWS real, o papel da função precisaria também de `dynamodb:GetItem`; no LocalStack, o IAM não é aplicado (`ENFORCE_IAM` desligado).
- **Consulta imediata na subida (R3).** Uma participação PREPARADO lida do disco é consultada à coordenadora logo na subida, sem esperar a idade mínima de 6 s (que continua valendo para um voto recente). Na tarefa 6.5 feita à mão com a coordenadora 2 de verdade no ar, ela responde ABORT (não conhece a transação), por isso o teste da Fase 2 para a agência 2 nesses cenários, como o roteiro faz.
- **Aborto presumido só vale depois de entregue (bug 1).** Se a líder caiu logo depois de gravar PREPARANDO, uma nova líder pode ter coordenado o mesmo txId (a mesma Idempotency-Key) e dado COMMIT. Ao voltar, a antiga só responde ao cliente depois de entregar o ABORT presumido. Se um participante o recusar por estar ligado a outra coordenadora, ela passa a apontar para a dona (`coordenadaPor`) e não publica o comprovante ABORT. Até a entrega, o `/2pc/status` marca `entregaPendente`, e a agência de entrada trata isso como incerto (503), não como 422.
- **Delegação mútua (bug 2).** Se duas coordenadoras delegaram uma para a outra, nenhuma deu COMMIT: o cliente recebe 422 ABORT (`DELEGACAO_MUTUA`), em vez de 409 para sempre.
- **Eventos do log junto com o estado (bug 5).** Os eventos que mudam saldo (`CRIAR_CONTA`, `DEPOSITO`, `SAQUE`, `SINCRONIZACAO_OFFLINE` e `2PC_*_APLICADO`) vão na mesma gravação do estado (`logPendente`). Se a agência cair entre gravar o estado e escrever o log, eles são escritos ao subir, e o extrato não perde o movimento.
- **`JWT_SECRET` obrigatório no compose.** O valor padrão do código está no Git; com ele, qualquer um poderia assinar um token de operador.

