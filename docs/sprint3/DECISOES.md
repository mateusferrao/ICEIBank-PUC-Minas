# Decisões de projeto do Sprint 3

As decisões foram tomadas pelo aluno a partir de perguntas feitas durante o
planejamento (2026-11-10). As opções que ele considerou estão resumidas em cada
item. O plano passou por três revisões independentes (produto, técnica e infra),
e os achados delas viraram as regras listadas no fim deste arquivo.

Números ausentes: D17 ("eleição sob demanda") foi substituída pela D23, e D20 não
foi usado.

## Escopo e processo

- **D1 — Seções do roteiro que faltam.** O roteiro recebido não tem cronograma, checklist, critérios de pontuação nem referências. Nada disso é presumido.
- **D2 — Onde fica a documentação.** Em `docs/sprint3/`:
  - `ROTEIRO.md`: o roteiro integral.
  - `REQUISITOS.md`: o checklist.
  - este arquivo.
  - `AMBIENTE.md`.
  - `DEFESA.md`.
  - `e2e/`.
- **D3 — RabbitMQ para os testes de ponta a ponta.** Os testes feitos pela IA usam o `rabbitmq-server` local do container (3.12.1). O projeto do aluno continua no CloudAMQP, sem mudança de comportamento para `amqps://` (o `ver_filas.py` só ganhou suporte ao
RabbitMQ local). O CloudAMQP é inacessível a partir do container, porque o proxy bloqueia.
- **D4 — E2E do app.** O app é compilado para Flutter **web** e dirigido pelo Playwright (Chromium), com o "modo avião" simulado por `setOffline`. O container não tem emulador Android nem Android SDK. Android continua sendo o alvo de entrega.

- **D32 — Detalhes do modo offline que vieram das revisões da Fase 4.**
  - **Contas independentes na fila.** Uma agência fora do ar só segura as pendências das contas dela; as outras contas seguem na mesma rodada.
  - **Corrida de leitura.** A listagem de contas não sobrescreve uma conta que foi atualizada (por sincronização ou operação) depois que a listagem saiu. Ao reconectar, o app relê as contas e só depois envia a fila.
  - **Retry sem emendar rodadas.** O timer de 5 s não pede outra rodada enquanto uma está em andamento (achado do E2E: com a agência fora, as rodadas emendavam sem fim).
  - **"Talvez aplicada".** Uma pendência cujo envio ficou sem resposta, ou que estava sendo enviada quando o app fechou, é marcada. Se ela der 409, o app não diz "não foi aplicada": avisa que a agência pode já tê-la aplicado (por exemplo, se a agência reiniciou e perdeu o registro de chaves, que fica em memória) e pede para conferir o saldo real.
  - **Reaplicar** pede confirmação mostrando o saldo real e o saldo depois, e não aceita toque duplo. A pendência nova é gravada antes de a antiga ser apagada.
  - **Ordem da fila** por um contador do app (`seq`), não pela hora do aparelho.
  - **Telas.** O número grande é sempre o saldo confirmado pela agência; o provisório aparece embaixo, em laranja. Uma mensagem velha some quando deixa de valer (pendência enviada ou em conflito; "sem conexão" quando a conexão volta). A conta mostra as pendências já enviadas, com a hora. O texto da fila diz o motivo real (sem conexão, agência sem resposta ou aguardando a operação anterior). A tela de login, num 401 com fila, diz que as pendências continuam guardadas e que não precisa refazer.
  - **Depois de um conflito**, uma operação nova da mesma conta parte do vetor do cache, que já tem o estado real que a pessoa viu. As pendências antigas, feitas antes do conflito, continuam com o vetor antigo e podem dar 409 de novo: nada é aplicado sobre um estado que a pessoa não viu.
  - **Entradas ilegíveis** no armazenamento local são deixadas de lado e contadas, sem travar o app.
  - Uma conta que sumiu da agência, mas tem pendências, continua na lista (marcada) até a pessoa remover as pendências.
  - Fila e cache são por usuário, não por endereço: trocar o host na configuração (ex.: `10.0.2.2` → IP do PC) continua enviando a mesma fila, porque é o mesmo conjunto de agências.

- **D33 — Detalhes da renúncia que vieram das revisões da Fase 5.**
  - **Anúncio perdido.** Se o COORDENADOR de quem assumiu não chega à agência que renunciou, o heartbeat dela pergunta às outras (`GET /bully/lider`) e adota a líder de época mais nova que elas conhecem (evento `LIDER_ADOTADO`). No fim do prazo, ela pergunta a época atual antes de se candidatar. Sem isso, ela ficava sem líder o prazo todo e depois repetia uma época já usada (reproduzido pela revisão).
  - **Reinício no meio.** A renúncia e o cooldown são lidos do último `LIDER_RENUNCIOU` do log ao subir (evento `RENUNCIA_RESTAURADA`), como a época. Reiniciar a agência não cancela a "janela de manutenção" nem burla o cooldown.
  - **Ninguém mais no ar.** Se todas as outras caem durante o prazo, a agência que renunciou encerra a renúncia antes e volta a liderar: recusar só deixaria o sistema sem líder. No pedido, se ninguém mais pode assumir, a resposta é 409.
  - **Ordem das recusas:** não é a líder → 409; cooldown → 429 com `Retry-After`; ninguém pode assumir → 409.
  - **Operador** não cria contas (403). Ele só existe para a renúncia.
  - `GET /bully/lider` ganhou `recusandoLideranca`, `recusaRestanteSegundos` e `prazoRenunciaSegundos`. O app usa o último para o diálogo dizer o prazo real.
  - **Limitações aceitas:** o prazo é fixo (não dá para encerrar antes pelo operador); cada renúncia custa duas trocas de líder, o mesmo custo de eleição que a resposta 6.4-2 discute; no Sprint 4, com 2PC, a renúncia teria de esperar (ou recusar) enquanto houver uma transação aberta.

## Backend

- **D5 — Autenticação do `/sincronizar`.** JWT mais posse, como todas as rotas de conta desde o Sprint 1. O exemplo do roteiro não tem autenticação, mas segui-lo deixaria qualquer pessoa depositar ou sacar em qualquer conta.
- **D6 — Robustez da sincronização.**
  - Toda resposta de conta traz o `vetorAtual`.
  - O app encadeia as pendências usando o vetor devolvido no sucesso anterior.
  - Cada operação leva uma `Idempotency-Key`, e um reenvio devolve a resposta original.
  - O problema que isso resolve: com a regra do roteiro, uma segunda pendência levava 409 por causa da primeira, e uma resposta perdida virava um 409 para uma operação que já tinha sido aplicada.
- **D7 — Autenticação do Bully.**
  - `POST /bully/eleicao` e `POST /bully/coordenador` exigem um JWT de serviço `tipo=svc`. O token dura 60 s, tem `sub=agencia-N`, é assinado com o mesmo `JWT_SECRET` e é validado com 10 s de tolerância de relógio. É o desenho do token `svc` do Sprint 1, reintroduzido (ele tinha saído no Sprint 2, quando o crédito passou a ir pelo RabbitMQ).
  - Um token de usuário nessas rotas recebe 401.
  - `GET /bully/lider` continua público: o app e o heartbeat precisam dele, e os comandos do roteiro só usam essa rota.
- **D8 — Transferência offline.** Fica fora do escopo, porque o requisito 10.1 só cita depósito e saque. Sem conexão, o app mostra "transferência requer conexão".
- **D15 — Listar contas.** `GET /contas` em cada agência devolve as contas do dono do token naquela partição, cada uma com o seu vetor. O app consulta as 3 agências e junta os resultados. Se alguma estiver fora do ar, mostra a lista parcial com aviso e usa o cache.
- **D21 — Vetor comparado no sync: por conta.**
  - Cada conta guarda o vetor do último evento que a alterou, e o `/sincronizar` compara com esse vetor.
  - Motivo, que os 3 revisores apontaram: o vetor da agência inteira avança com qualquer evento, seja depósito de outra pessoa, crédito vindo do RabbitMQ ou mensagem de eleição. Com ele, a sincronização daria 409 falso quase sempre, inclusive entre duas contas da mesma pessoa.
  - A tarefa 9.5 do roteiro (depósito direto na mesma conta, depois 409) continua igual.
  - A pergunta 9.6-2 é respondida com a explicação da simplificação e uma medição de antes e depois.
- **D22 — Timeout em operação online.**
  - O app gera uma `Idempotency-Key` quando a pessoa toca em "confirmar".
  - `/depositar`, `/sacar` e `/sincronizar` aceitam a chave e compartilham o mesmo registro.
  - Se a operação cair na fila depois de um timeout, a mesma chave é reaproveitada, então ela é aplicada exatamente uma vez.
  - A impressão digital guardada com a chave é `(conta, tipo, valorCentavos[, idDestino])`. Ela **não** inclui o `vetorConhecido` nem o endpoint, porque o mesmo depósito pode chegar primeiro pelo `/depositar` e depois pelo `/sincronizar`. A mesma chave com outra operação dá 422.
  - Motivo: um depósito online que dá timeout pode já ter sido aplicado no servidor. Sem a chave, reenviá-lo pela fila daria dinheiro em dobro.

## App

- **D9 — Armazenamento local: `hive_ce`.**
  - Precisa funcionar em Android e na web, por causa do E2E.
  - Dados do pub.dev em 2026-11-10:
    - `hive_ce` 2.23.3: ativo, todas as plataformas.
    - `hive` original: sem publicação desde 2022-06-30.
    - `sqflite`: não suporta web.
    - `drift`: suporta, mas na web exige sqlite3.wasm e um worker.
    - `shared_preferences`: não é um banco de dados.
- **D10 — Roteamento.** O app escolhe a agência sozinho por `id % 3`. O login tenta as 3, porque o `JWT_SECRET` é o mesmo.
- **D11 — Gerenciamento de estado.** `provider` mais `ChangeNotifier`, no papel de Model (repositórios), View (widgets) e Controller (notifiers).
- **D12 — 409 no app.**
  - A pendência vai para "em conflito", com aviso visível.
  - O cache passa a mostrar o estado real.
  - A pessoa escolhe **Reaplicar** (com o vetor novo e uma chave nova) ou **Descartar**.
  - Nada é aplicado sem consentimento.
- **D13 — O que é "offline".**
  - Sem rede **ou** agência responsável inacessível (erro de rede ou timeout).
  - Sincroniza quando a rede volta (`connectivity_plus`) e com um retry periódico enquanto houver pendências.
  - Respostas HTTP de erro nunca vão para a fila.
- **D14 — Sessão.**
  - Token e usuário ficam guardados, então o app abre offline com o cache.
  - Um 401 na sincronização mantém a fila e pede login. Depois do login, a sincronização continua sozinha.
  - Cache e fila são separados por usuário.
- **D16 — Criar conta pelo app.** Sim, só online, nunca vai para a fila.
- **D31 — Detalhes do app que vieram das revisões da Fase 3.**
  - **Por sessão.** Os controllers de contas e de liderança são criados por sessão, numa árvore com chave pelo usuário. Ao sair, ou com um 401, tudo é descartado: as contas não vazam para a próxima pessoa e a navegação volta para o começo.
  - **Erros de rede.** Uma escrita (depósito, saque, transferência) sem resposta da agência é tratada como "pode ter sido aplicada", porque na web nem dá para distinguir "não conectou" de "caiu no meio". A chave de idempotência dessa operação fica guardada, e repeti-la pelo app usa a mesma chave, então não duplica. Leituras sem resposta são só "sem conexão".
  - **Nunca outra exceção.** A camada HTTP nunca lança outra coisa além de `ApiErro`: host inválido, resposta que não é JSON e falha de socket viram mensagem na tela. O painel não para por causa de uma resposta estranha.
  - **Validação de entrada.** Valores aceitam no máximo 2 casas decimais, sem NaN e sem infinito, até R\$ 1 bilhão. O host é aceito sem `http://` e sem porta.
  - **Transferência.** Pede confirmação antes de enviar. Entre agências, a mensagem avisa que a conta de destino só é conferida pela outra agência; se ela não existir, o valor fica retido (limitação do Sprint 2).
  - **Versões.** O SDK mínimo declarado é Dart 3.8. Na prática, as dependências pedem Flutter 3.44 ou mais novo (`hive_ce_flutter` 2.5.0). O app foi testado com o Flutter 3.47.9.
- **D18 — Polling do painel.**
  - A cada 3 s o app consulta as **3 agências ao mesmo tempo** (`GET /bully/lider`), com um prazo de 1,5 s que cancela a requisição.
  - Vale a resposta com a **maior época** de liderança. Em empate, vale a agência que foi a fonte da última vez e depois as outras: esse é o fallback. Se a agência de antes não responde, a informação vem de outra, sem esperar mais um ciclo.
  - O custo são 3 GET a cada 3 s, cerca de 1 por segundo, 3 vezes o de um fallback sequencial. Em troca, o painel mostra a visão de cada agência e a divergência na hora (pergunta 8.3-2).
  - A próxima consulta só é agendada quando a atual termina, e respostas fora de ordem são descartadas.
  - O polling para quando o app vai para segundo plano, e também ao sair da sessão, porque o controller é descartado.
- **D19 — Dispositivo oficial.** Emulador Android, com host padrão `10.0.2.2`, que é o localhost do PC visto de dentro do emulador. Uma tela de configuração permite trocar host e OFFSET.

- **D27 — Época de liderança (parte obrigatória, Fase 1).** A época nasceu na Fase 1, como reforço do Bully, e não na funcionalidade adicional. Cada liderança nova recebe uma época maior que todas as que a agência já viu, e isso dá três coisas:
  - o anúncio de uma época mais velha que a da líder atual é ignorado (anúncio atrasado de uma agência que já caiu);
  - o reanúncio da mesma líder mantém a época e fica no log como `LIDER_REANUNCIADO`, não como `TORNOU_LIDER`;
  - a época é restaurada do log e, ao subir, perguntada às outras agências.

  `GET /bully/lider` devolve `{idAgencia, liderAtual, epoca, emEleicao}`. Os dois primeiros campos são os do roteiro, e os outros dois são acréscimos. A renúncia (D23) reaproveita a época.
- **D28 — Detalhes do Bully que vieram das revisões da Fase 1.**
  - Os pares usam `127.0.0.1`, e não `localhost`, como host padrão: no Windows, `localhost` pode resolver primeiro para IPv6 (`::1`), e o uvicorn só escuta em IPv4.
  - O login (Argon2, cerca de 65 ms) roda numa thread do FastAPI. Dentro do event loop, uma rajada de logins travava a líder por mais de 1 s, e as outras achavam que ela tinha caído.
  - O log de acesso do uvicorn esconde os `GET /bully/lider` que respondem 200, porque eram várias linhas a cada 3 s. `BULLY_LOG_HEARTBEAT=1` mostra de novo.
  - `BULLY_HEARTBEAT_S` e `BULLY_TIMEOUT_S` podem ser trocados por variável de ambiente, para experimentar a pergunta 6.4-1. O padrão continua o do roteiro (3 s / 1 s). Isso **não** é a funcionalidade adicional.
  - Na rota `/bully/eleicao`, a agência do token tem de ser a mesma da mensagem (senão 403) e `origemId` tem de ser menor que o meu ID (senão 400). Época e vetor têm limite máximo (422).
  - Quem recebeu OK espera o COORDENADOR por `T_COORD = 2 × timeout = 2 s`, mas a espera acaba assim que o anúncio chega.
  - Se o token for recusado (`JWT_SECRET` diferente), a agência espera cada vez mais entre as eleições (backoff), em vez de entrar em laço.
  - Erros inesperados, como um JSON inválido de outra agência, não matam o heartbeat.

- **D29 — Detalhes do backend que vieram das revisões da Fase 2.**
  - **Chaves de idempotência.** A `Idempotency-Key` do cliente só aceita letras, números, `-` e `_` (até 100 caracteres, então um UUID serve). Fora disso, 422. Por dentro, cada caminho tem o próprio namespace:
    - `op:{usuário}:{conta}:` em depósito, saque e sync;
    - `tr:{usuário}:` em `/transferencias`;
    - `credito:` no consumidor.

    No `/transferencias` a posse é conferida **antes** da chave. Antes da correção, outra pessoa conseguia ler uma resposta guardada usando a chave interna. O `messageId` da transferência é derivado da chave e do usuário (UUIDv5), para que a mesma chave usada por duas pessoas não colida.
  - **`/transferencias` devolve `contaOrigem`.** É o estado da conta de origem logo depois do débito, com o vetor novo. Sem isso, o app ficava com o vetor velho e levava um 409 por causa da própria transferência.
  - **Destino local conferido antes de debitar.** No Sprint 2 havia débito seguido de estorno. O estorno (broker fora do ar) devolve à conta o vetor de antes, se nada mais a mudou, porque para o app a conta não mudou.
  - **O 409 traz `codigo`.** `CONFLITO_VETOR` quando a conta mudou, `EM_ANDAMENTO` quando a mesma chave ainda está sendo processada. Só o primeiro tem `contaAtual`.
  - **O conflito fica no log.** O evento `SINCRONIZACAO_CONFLITO` avança o relógio da agência, mas não o vetor da conta. Por isso, no modo do roteiro, o `vetorAtual` do 409 é lido depois de registrar o conflito.
  - **Limites de valor.** Valores em reais precisam ser finitos (sem inf/NaN), ter pelo menos 1 centavo e ficar no máximo em R$ 1 bilhão. Fora disso, 422.
  - **Formato do 422.** Não ecoa o valor recebido e traz `mensagem`, um resumo em texto que o frontend web agora mostra no lugar de "[object Object]".
  - **Charset.** Toda resposta JSON vai com `charset=utf-8`, para o Windows PowerShell 5.1 mostrar os acentos.
  - **Gravação no log.** A chave de idempotência é guardada antes de gravar no log, para que uma falha de disco não faça um reenvio aplicar a operação duas vezes.
  - **Transferência pelos dois caminhos.** A mesma transferência enviada pelo `/transferencias` e pelo `/sincronizar` com a mesma chave **não** é deduplicada, porque os namespaces são diferentes. O app não faz transferência offline (D8), então isso fica só documentado.
  - **Registro de chaves.** Fica em memória, sem limite de tamanho. É uma dívida que vai para o Sprint 4.
- **D30 — Modo do roteiro para comparação (`SYNC_VETOR=agencia`).** Com essa variável, o `/sincronizar` compara com o vetor da agência inteira, e o `GET /contas/{id}` devolve esse vetor, exatamente como o exemplo da seção 9.3. O padrão continua `conta` (D21). Esse modo serve só para medir a diferença na pergunta 9.6-2, com chamadas HTTP reais, e não é a funcionalidade adicional.

## Funcionalidade adicional e entrega

- **D23 — Funcionalidade adicional: renúncia da líder.** Substitui a "eleição sob demanda", que foi descartada porque com tudo no ar reelegia sempre a mesma líder.
  - `POST /bully/renunciar` (JWT de usuário com papel operador, D26) faz a líder recusar a liderança por `BULLY_RENUNCIA_S` segundos (15 no padrão). A agência 1 assume de forma visível, e a 2 retoma quando o prazo acaba.
  - É uma **extensão deliberada** do Bully, com duas exceções escritas e testadas:
    - durante o prazo, a agência que renunciou responde a ELEICAO com `ok=false` ("viva, mas não candidata"): quem perguntou trata isso como "ninguém maior respondeu" e assume. Ela também não faz a própria eleição;
    - quem renunciou aceita um COORDENADOR de ID menor, desde que a época seja maior que a da última líder que ela conheceu.

    Fora da renúncia, vale a regra do roteiro: vence a maior ID ativa.
  - Inclui:
    - **época** (term) de liderança, que já existe desde a Fase 1 (D27); a renúncia só a reaproveita, carregada no COORDENADOR, igual nas 3 agências e restaurada do log
    - cooldown com resposta 429
    - evento `LIDER_RENUNCIOU`
    - botão no app
    - entrada no histórico
- **D25 — Transferência no `/sincronizar`.** A seção 9.3 diz que "estender a mesma lógica para transferências fica por sua conta", o que pode ser lido como "é sua tarefa". Por isso o **backend** aceita `tipo=TRANSFERENCIA` (com `idDestino`), compara o vetor da **conta de origem** e reaproveita a lógica de débito e publicação do `/transferencias`. O **app** mantém a D8: transferência sem conexão mostra "requer conexão", porque o 10.1 só exige depósito e saque offline.
- **D26 — Quem pode pedir a renúncia.** Só o usuário de demonstração `operador` (senha `senha-operador`), com o claim `papel=operador` no token. Qualquer outro usuário recebe 403 e, sem token, 401. O app mostra o botão só para esse usuário. Assim a funcionalidade adicional não contradiz a proteção das rotas do Bully (D7, pergunta 5.5-3).
- **D24 — Evidências e vídeo.**
  - **Prints:** são reais, gerados no container a partir do sistema real, com `Get-Date` real no `pwsh`, fuso `America/Sao_Paulo` e captura da tela inteira do Xvfb. Cada print é rotulado com a plataforma.
  - **O que não é feito:** nenhuma montagem que imite Android ou Windows.
  - **Script de demonstração:** o `demo-sprint3.ps1 -CapturarPrints` roda no Windows, para o aluno substituir os prints pelos do emulador.
  - **Vídeo:** uma gravação real e contínua, com legendas, em mp4 de até 25 MB versionado. O roteiro de falas fica pronto para o aluno narrar.

## Regras técnicas que vieram da revisão independente do plano

1. **Heartbeat sem efeito no relógio.** Um heartbeat bem-sucedido não registra evento nem avança o vetor.
2. **Eleição inicial depois do socket.** O uvicorn roda o lifespan antes de abrir o socket. Por isso a eleição inicial é agendada com um pequeno atraso.
3. **Espera pelo coordenador.** Quem recebeu OK espera o COORDENADOR por `T_COORD`; se ele não chegar, elege de novo.
4. **Visão dividida.** Um COORDENADOR de ID menor que o meu é rejeitado. O heartbeat confere que a líder ainda se diz líder.
4b. **A líder também confere a própria liderança** (desvio da seção 6.1, onde a líder "não verifica nada"). A cada heartbeat, a líder faz GET `/bully/lider` nas outras, sem mexer no relógio. Ela se candidata de novo em dois casos:
   - existe uma agência de ID maior viva;
   - alguém conhece uma liderança numa época **maior** que a dela.

   Os testes mostraram dois casos de liderança dividida permanente que isso fecha:
   - a líder congela (pausa do processo, sem cair) e volta se achando líder;
   - duas líderes ficam na mesma época e o anúncio da maior se perde.

   Custo: o tráfego de heartbeat em regime dobra (cerca de 4 GET a cada 3 s nas 3 agências).
5. **Bully desligado nos testes antigos.** O Bully vem ligado por padrão (`criar_app(bully=True)`). As fixtures dos Sprints 1 e 2 passam `bully=False` e continuam sem HTTP real. Fora dos testes, `BULLY=0` também desliga o Bully: o `demo-sprint2.ps1` usa isso para repetir o Sprint 2 exatamente como foi entregue.
6. **Ordem das checagens no sync.** Primeiro a validação do corpo pelo FastAPI, que responde 422 antes de olhar a conta. Depois: 404 → 403 (posse) → chave → comparação → aplicação, sem `await` entre comparar e aplicar (só a transferência espera a publicação, protegida pela chave). Mesma chave com outra operação (impressão digital da D22) dá 422, e só respostas de sucesso ficam guardadas.
7. **Erro 500 com CORS.** Um erro 500 passa a sair com cabeçalho CORS. Sem isso, na web ele parece queda de rede.
8. **Simulação de agência inacessível.** Nos cenários offline, a agência inacessível é simulada sem reiniciar o processo (bloqueio de rede ou `kill -STOP`), porque as contas ficam só em memória e se perdem num reinício.
9. **Sincronização no app.** Roda uma de cada vez, pausa as pendências da conta depois de um conflito ou erro, e calcula o saldo provisório em centavos.
