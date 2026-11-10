# Rascunho das respostas do Sprint 3

As respostas são escritas fase a fase, com base no comportamento **medido** nos
testes de ponta a ponta (`docs/sprint3/e2e/`). Na Fase 6 elas vão para o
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

Nas 5 subidas simultâneas medidas (`e2e/fase1-bully.md`):
- houve de 1 a 4 eleições iniciadas;
- houve 1 ou 2 TORNOU_LIDER;
- a convergência saiu sempre na 2, entre 1,5 s e 2,0 s depois de os processos serem lançados.

O algoritmo garante a convergência, não que não haja líderes intermediários.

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
- matando a líder (SIGKILL), as outras duas concordaram na nova líder entre 1,1 s e 2,0 s (média 1,5 s, em 5 quedas). A porta recusa a conexão na hora, então a detecção depende só de quando cai o próximo heartbeat (entre 0 e 3 s);
- com a líder **congelada** (SIGSTOP: o processo existe, mas não responde), a troca levou cerca de 3,5 s, porque entra também o timeout de 1 s.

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
"líderes". O teste `test_rede_lenta_acima_do_timeout_parece_queda` reproduz isso:
atraso de 0,5 s com timeout de 0,2 s gera LIDER_NAO_RESPONDEU sem queda nenhuma.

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

Nas 5 subidas simultâneas medidas, a liderança mudou de mãos **no máximo 1 vez**
antes de estabilizar:
- duas rodadas tiveram 2 TORNOU_LIDER: uma agência menor se declarou e a 2 assumiu logo depois;
- três rodadas tiveram só 1 TORNOU_LIDER, a da 2.

Houve de 1 a 4 eleições iniciadas por rodada. A tempestade é pequena aqui porque os
3 processos do uvicorn levam tempos parecidos para subir e a eleição inicial espera
um pequeno atraso com jitter. Com agências subindo em momentos mais espalhados, ela
cresce. Na execução completa do E2E (várias quedas e retornos), o histórico
registrou 23 eleições, 21 TORNOU_LIDER e 15 trocas de agência líder.

O resultado final não muda, mas há custo real:
- mensagens extras (ELEICAO, COORDENADOR e as respostas);
- eventos extras no log;
- avanço do relógio vetorial;
- um período em que agências diferentes podem apontar líderes diferentes.

Esse período foi de 1,5 a 2 s na subida, contado desde o lançamento dos processos.
Um cliente que consulte a líder nesse intervalo pode receber respostas diferentes
de agências diferentes, e é esse caso que o painel do app precisa tratar (pergunta
8.3-2).
