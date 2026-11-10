# Rascunho das respostas do Sprint 3

As respostas são escritas fase a fase, com base no comportamento **medido** nos
testes de ponta a ponta (`docs/sprint3/e2e/`). Os números da Parte A à C vêm da
última execução de `e2e/fase1_bully.py` (`docs/sprint3/e2e/fase1-bully.md`). Na Fase 6 elas vão para o
RESPOSTAS.md, revisadas pelo aluno. Todos os números abaixo vêm do container Linux
de validação. No Windows os tempos podem ser diferentes. Ver AMBIENTE.md.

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
  recebe 403 e sem token é 401 (E2E da Fase 5);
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
- **Líder morta (SIGKILL).** As outras duas ficaram estáveis na nova líder entre 0,2 s e 3,2 s, com média de 1,4 s em 5 quedas. A porta recusa a conexão na hora, então a detecção depende só de quando cai o próximo heartbeat (entre 0 e 3 s), mais a eleição.
- **Líder congelada (SIGSTOP).** O processo existe, mas não responde. A troca levou 3,7 s, porque entra também o timeout de 1 s.
- **Heartbeat de 0,5 s** (`BULLY_HEARTBEAT_S=0.5`). O failover caiu para 0,3–0,4 s, com 6 vezes mais requisições.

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
a mais nova (no E2E, a retomada pela 2 levou cerca de 1,5 s depois de ela subir).

**3. Rede lenta acima de 1 s com o mesmo TIMEOUT.**

A agência confunde "lenta" com "morta":
- o heartbeat acha que a líder caiu e começa uma eleição;
- a eleição acha que ninguém maior respondeu e a agência se declara líder, mesmo com a líder verdadeira viva.

O resultado é uma troca de líder desnecessária, e por um tempo podem existir duas
"líderes". Duas reproduções:
- **Teste unitário** `test_rede_lenta_acima_do_timeout_parece_queda`: atraso de 0,5 s com timeout de 0,2 s gera LIDER_NAO_RESPONDEU sem queda nenhuma.
- **E2E**: a líder 2 ficou viva mas parada por 6 s (SIGSTOP e SIGCONT). As outras confundiram lenta com morta, a 1 se elegeu, e quando a 2 voltou ela retomou a liderança. Foram 2 TORNOU_LIDER sem nenhuma agência ter caído.
- **Quanto tempo de lentidão basta?** Medido nos logs: de 2 s a 5 s, conforme o momento. A pausa precisa durar mais que a espera pelo próximo heartbeat (0 a 3 s), mais o timeout dele (1 s), mais o timeout da ELEICAO que a 1 manda à própria 2 (1 s). Numa execução com pausa de 4,5 s, o heartbeat caiu no fim da janela: a 2 voltou a tempo de responder OK à ELEICAO e só se reanunciou, sem troca de líder. Com 3,5 s isso acontece com mais frequência ainda.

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

## Parte D - App Flutter (seção 8.3)

Os números vêm de `docs/sprint3/e2e/fase3-app.md` (app compilado para web,
dirigido no Chromium contra as agências reais) e precisam ser conferidos no
emulador Android (`docs/sprint3/ANDROID-SMOKE.md`).

**1. Com que frequência consultar `/bully/lider`, e que trade-off isso envolve?**

O app consulta a cada **3 s**, com **timeout de 1,5 s** por agência (decisão D18).
O raciocínio:
- **Não adianta ser bem mais rápido que o próprio sistema.** As agências levam de
  0,2 s a 3,2 s para eleger a nova líder depois de uma queda (heartbeat de 3 s,
  medido na Parte B). Consultando a cada 0,5 s, o app veria a mudança no máximo uns
  segundos antes e faria 6 vezes mais requisições, gastando bateria e dados móveis.
- **Mais lento deixaria o painel desatualizado.** Com 30 s, ele mostraria uma líder
  que caiu há meio minuto.

No E2E, o painel trocou sozinho da Agência 2 para a 1, sem ninguém tocar na tela.
Em quatro execuções, a troca levou **de 2,3 s a 6,2 s** depois de derrubar a líder.
Esse tempo é a eleição no backend (0,2 s a 3,2 s, medido na Parte B) mais a espera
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
  (por exemplo [8, 5, 3] × [9, 5, 3]) e a hora da recusa;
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
  sincronizado às 14:11:40 · saldo confirmado R$ 125,00".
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

## Funcionalidade adicional - renúncia da líder (seção 2.1)

Números de `docs/sprint3/e2e/fase5-renuncia.md` (agências reais, PowerShell e app no
Flutter web).

**O que faz.** Um operador pede à líder que deixe a liderança (`POST /bully/renunciar`).
Ela passa 15 s recusando ser eleita, sem derrubar o processo. As outras percebem pelo
heartbeat e elegem a maior entre elas. No fim do prazo, ela volta a ser candidata e,
como tem o maior ID, retoma. Cada liderança nova recebe uma época nova, igual nas 3
agências. Em 4 execuções do E2E, a 1 assumiu de **0,8 s a 1,9 s** depois do pedido pelo
PowerShell (o tempo até o próximo heartbeat dela) e a 2 retomou em **15,1 s** (o prazo +
a eleição). Pelo app, o painel mostrou a Agência 1 de **3,1 s a 3,3 s** depois do toque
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

