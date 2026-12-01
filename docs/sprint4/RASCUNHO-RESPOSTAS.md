# Rascunho das respostas do Sprint 4

Este arquivo é escrito fase a fase. Na Fase 7 o texto vai para o `RESPOSTAS.md`, que é o arquivo de entrega. Cada resposta cita a prova: um teste, um relatório em `docs/sprint4/e2e/` ou um print.

## Parte A - seção 5.10

**1. Por que gravar num temporário e renomear, em vez de sobrescrever direto?**

Abrir o arquivo definitivo para escrever começa truncando o arquivo, ou seja, apagando o conteúdo. A partir daí, se a agência cai (processo morto, container parado, máquina desligada), o disco pode ficar com o arquivo vazio, só com o começo do JSON (o `json.load` falha e a agência nem sobe) ou com blocos velhos misturados com novos. Em todos os casos, contas, reservas e promessas do 2PC se perdem.

Com o temporário, a escrita acontece em `estado-agencia-N.json.tmp`. O `fsync` força os bytes para o disco, e só então o `os.replace` troca o nome. O rename dentro da mesma pasta é atômico: quem abre o arquivo vê o antigo inteiro ou o novo inteiro, nunca um meio-termo. O `fsync` da pasta, depois do rename, garante que a troca de nome também foi para o disco (`agencia/src/services/armazenamento.py`).

Isso foi testado de propósito:
- `test_temporario_pela_metade_nao_estraga_o_estado` deixa um `.tmp` pela metade, e o estado continua intacto;
- no Docker (`fase1-parte-a.md`, verificação #20), um `estado-agencia-1.json.tmp` cortado foi colocado no volume e a agência foi reiniciada: a conta 1 continuou com 500.

**2. Sem o volume, o que acontece com `down` + `up`? E um participante que perde o disco no meio do 2PC?**

Sem volume, o estado fica na camada de escrita do container, que é apagada quando o container é removido (`docker compose down`). No `up`, a agência começa vazia: as contas somem. Foi medido com `down -v`, que remove os volumes (`fase1-parte-a.md`, verificação #30): a conta 0 respondeu 404 depois de subir de novo. Com o volume, `down` + `up` manteve tudo (verificação #24, soma 1750).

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
- `fase1-parte-a.md`, verificação #10: depois de `docker compose restart`, o vetor da conta foi de `[3,0,3]` para `[8,5,12]`.

A correção simples que o roteiro pede é exatamente essa: ao subir, o relógio parte do máximo dos vetores já gravados em disco, em vez de zero.

O limite que resta: o log não tem `fsync` por linha. Se a **máquina** desligar (e não só o processo), um vetor que estava só no log pode ser perdido. Os vetores que mudam saldo estão no estado, que tem `fsync`.

**4. Limites do token interno e o que seria mais robusto.**

- É um **segredo único** para as três agências: quem o tem pode chamar qualquer rota interna de qualquer agência, inclusive `/2pc/decidir` com COMMIT. Uma agência comprometida (ou quem ler o `.env`, o `docker inspect` ou as variáveis do container) controla todas.
- O token **não diz quem chamou**. No Sprint 3, o JWT de serviço trazia `sub = agencia-N`, e a rota do Bully recusava uma mensagem cujo `origemId` não batesse com o token (403). Com o segredo compartilhado (S4-D4, como pede o roteiro), essa checagem deixou de existir: a agência 0 pode se passar pela 2.
- **Sem expiração e sem rotação**: trocar o token exige reiniciar as três agências juntas (`fase1-parte-a.md`, verificação #26, mostra o que acontece com uma agência de token diferente: as outras a recusam).
- Vai em **HTTP puro**: quem vê o tráfego entre as agências (mesma rede) copia o token. As portas também ficam publicadas em `0.0.0.0`, como no compose do roteiro, ou seja, alcançáveis pela rede local.
- **Não protege contra replay** de uma mensagem capturada.

Opções mais robustas:
- **TLS mútuo (mTLS):** cada agência tem um certificado próprio. A conexão é cifrada e a identidade de quem chama vem do certificado, o que permite autorizar "só a coordenadora gravada pode decidir este txId".
- **Rede privada:** as rotas internas só numa rede do compose ou numa VPC, sem publicar as portas internas para fora, e um gateway expondo só as rotas públicas.
- **Tokens por agência, assinados e de vida curta:** como o JWT de serviço do Sprint 3, com rotação automática. Mensagens assinadas (HMAC do corpo com timestamp) também evitam replay.

## Parte B - seção 6.6

**1. Por que gravar a promessa antes de responder SIM?**

Responder SIM é prometer: "quando você mandar COMMIT, eu aplico". O coordenador decide COMMIT contando com essa promessa. Se o participante respondesse antes de gravar e caísse logo depois, o coordenador decidiria COMMIT, mas o participante voltaria sem lembrar da transação: sem reserva e sem registro. Seria o mesmo problema da Pergunta A2: a decisão chega e não há o que aplicar, ou o dinheiro prometido já foi gasto. Gravando antes, se ele cai depois de gravar e antes de responder, o pior caso é o coordenador não receber o voto, contar como NAO e decidir ABORT. Ele volta em dúvida, pergunta e libera a reserva. É seguro.

Isso foi demonstrado no Docker (`fase2-parte-b.md`): com `FALHA_2PC_0=participante-apos-votar`, o `preparar` ficou sem resposta (RemoteProtocolError) e o Docker reiniciou a agência (RestartCount 0 para 1). Depois do reinício, a conta estava com os 70 reservados, porque a promessa estava em disco. O teste `test_promessa_gravada_antes_de_responder_sim` lê o arquivo de estado logo após o SIM.

**2. O que é idempotente aqui e por que a rede obriga?**

Idempotente quer dizer que repetir a mesma mensagem tem o mesmo efeito de mandá-la uma vez:
- o mesmo `preparar` (mesmo `txId:tipo`) devolve o mesmo voto e **não** reserva de novo;
- a mesma decisão aplica uma vez só, porque só mexe em participações ainda `PREPARADO`.

A rede obriga porque um timeout não diz se a mensagem chegou. Ela pode ter chegado e a resposta é que se perdeu. O coordenador, para cumprir o protocolo, **tem** de repetir: a reentrega periódica da decisão e a pergunta repetida do participante em dúvida existem justamente para isso. Sem idempotência, cada repetição debitaria de novo.

Na tarefa 6.5 (`fase2-parte-b.md`), o COMMIT do `teste-1` foi enviado duas vezes e o saldo caiu 100 uma vez só: o log teve 1 `2PC_COMMIT_APLICADO`. O `preparar` repetido manteve a reserva em 100, sem dobrar.

**3. Por que, depois de votar SIM, o participante não pode abortar sozinho por timeout?**

Porque ele não sabe o que o coordenador decidiu. O coordenador pode ter decidido COMMIT, e talvez já tenha entregado a decisão ao **outro** participante, que aplicou o crédito. Se este participante abortasse por conta própria, a transação ficaria metade aplicada: crédito de um lado, débito desfeito do outro, e dinheiro criado. Ao votar SIM, ele entregou o direito de decidir ao coordenador. Por isso fica em dúvida (`2PC_BLOQUEADA_AGUARDANDO_COORDENADOR`) e pergunta, repetidamente, ao coordenador **gravado na participação**. Esse é o bloqueio do 2PC, observado na Parte D.

**4. Por que reservar na fase 1 em vez de debitar?**

Porque na fase 1 a transação ainda pode ser abortada. Se o participante debitasse já no voto, um ABORT exigiria um estorno, que é uma escrita nova e que pode falhar. Até o estorno, o saldo mostrado estaria errado para quem consulta.

A reserva separa as duas coisas:
- o dinheiro continua no **saldo**, porque a transferência não aconteceu;
- mas sai do **disponível**, porque está prometido;
- no COMMIT, a reserva vira débito; no ABORT, a reserva é só liberada.

Sem a reserva, duas transferências simultâneas da mesma conta com saldo 100, cada uma de 80, poderiam receber SIM as duas: cada voto olharia o saldo de 100. As duas teriam COMMIT, e a conta ficaria com -60, ou uma delas falharia na fase 2, depois de já ter prometido. Com a reserva, o primeiro SIM tira 80 do disponível e o segundo `preparar` vê só 20 disponíveis e vota NAO (`SALDO_INSUFICIENTE`). O mesmo vale para um saque comum, que respeita o disponível (422).

## Parte C - seção 7.4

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

No Docker (`fase3-parte-c.md`) passaram três casos:
- a 0 -> 3, as duas contas da agência 0, com a líder 2 coordenando (verificação 7);
- a 0 -> 1 com entrada pela própria líder (verificação 8);
- o caso extremo: 2 -> 5, as duas contas na líder 2, que coordena e participa duas vezes (verificação 11).

**4. 2PC × Sprint 2: que garantia a mais, que custo?**

**Garantia.** **Atomicidade entre agências**: ou o débito e o crédito acontecem, ou nenhum dos dois.

No Sprint 2, a origem debitava e publicava; se o destino não existisse ou a agência caísse no meio, o dinheiro sumia. Na regressão do Sprint 2 (`fase1-regressao-s1-s2.md`), a conta 0 terminou com 69,70: o débito de 5 para uma conta inexistente foi para a DLQ e não voltou.

Com o 2PC, o mesmo caso dá 422 `CONTA_INEXISTENTE` sem débito (`fase3-parte-c.md`, verificação 4; `fase3-regressao-s1-s2.md`, conciliação 74,70). A resposta 200 agora quer dizer "débito **e** crédito aplicados", e não só "o broker aceitou a mensagem".

**Custos:**
- **Latência.** São duas rodadas de mensagens síncronas, votar e decidir, mais o encaminhamento até a líder e um `fsync` em cada passo. O cliente espera tudo isso, em vez de só o débito local. Por isso o app passou a esperar até 20 s.
- **Disponibilidade:**
  - sem líder, as transferências param (503 `SEM_LIDER`), inclusive entre contas da mesma agência, porque toda transferência passa pela líder (S4-D6);
  - com um participante fora, a resposta é ABORT depois do prazo do voto (2 s) e de uma tentativa de entregar a decisão a ele (até mais 2 s). No Sprint 2, a mensagem esperava na fila e a transferência "dava certo" depois;
  - com o coordenador fora no meio da transação, as reservas ficam presas (o bloqueio, cenário 5).
- **Complexidade.** Estado durável, idempotência, recuperação, reentrega e resolução de dúvida.

O RabbitMQ dava desacoplamento e tolerância a um destino fora do ar, com consistência eventual. O 2PC troca isso por consistência forte e disponibilidade menor.

## Parte D - seções 8.6 e 8.7

Execução real: `e2e/s4_fase4.py`, as 3 agências em `docker compose` no container Linux de validação (`docs/sprint4/e2e/fase4-falhas.md`, 43/43). Cada cenário rodou **3 vezes**, com o invariante conferido depois de cada repetição: a soma dos saldos continuou 2000,00 e nenhuma conta ficou com `reservado > 0` até 40 s depois de todas as agências voltarem. Os trechos de log vêm dos prints `falha-participante.png`, `falha-coordenador.png` e `bloqueio.png` (saída de `docker compose logs -f`).

### Registro por cenário (8.6)

**Cenário 1: participante fora do ar na fase 1**
- **Feito:** `docker compose stop agencia-1`, transferência 0 → 1 de 50, `docker compose start agencia-1`.
- **Esperado:** ABORT por timeout e reserva liberada.
- **Observado:** 422 `ABORT`, motivo "A agência 1 não respondeu a tempo." (`NAO_RESPONDEU`), `pendentesDeConfirmacao: [1]`. A coordenadora mantém o ABORT pendente para a 1 e o entrega quando ela volta. A conta 0 não teve reserva presa em nenhum momento: o débito vota SIM, reserva e é liberado pelo ABORT.
- **Invariante:** respeitado nas 3 repetições.

**Cenário 2: `participante-apos-votar` na agência 0**
- **Feito:** `FALHA_2PC_0=participante-apos-votar`, transferência 0 → 1 de 70 com entrada pela agência 1.
- **Esperado:** o coordenador conta o voto como NAO e decide ABORT; a 0 volta em dúvida e descobre o ABORT.
- **Observado:**
  ```
  agencia-0-1 | [Vetor [11, 9, 18]] 2PC_VOTO_SIM {... 'tipo': 'DEBITO', 'idConta': 0, 'valor': 70.0, 'coordenador': 2}
  agencia-0-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 0 agora
  agencia-2-1 | [Vetor [7, 13, 21]] 2PC_VOTO_TIMEOUT {...}
  agencia-2-1 | [Vetor [7, 13, 22]] 2PC_DECISAO_ABORT {...}
  agencia-0-1 | INFO: Application startup complete.
  agencia-0-1 | [Vetor [17, 18, 35]] 2PC_ABORT_APLICADO {... 'novoSaldo': 1000.0, 'reservado': 0.0}
  ```
  O cliente recebeu 422 "A agência 0 não respondeu a tempo.", e o Docker reiniciou a 0 (`restart: on-failure`, 1 reinício).
- **Divergência:** a 0 soube do ABORT pela **reentrega da coordenadora** (`2PC_ABORT_APLICADO`), e não por `2PC_RESOLVIDA_POR_CONSULTA` como o roteiro diz. Foi assim nas 3 repetições. O motivo é que a coordenadora reentrega a cada 3 s, enquanto o participante só consulta uma transação depois de 6 s de dúvida (idade mínima, para não brigar com a votação em curso). Quem chega primeiro é a reentrega. As duas vias levam à mesma decisão. A via da consulta aparece no cenário 5 (`2PC_RESOLVIDA_POR_CONSULTA` nas agências 0 e 1, `bloqueio.png`) e nos testes `test_participante.py`.
- **Invariante:** respeitado nas 3 repetições.

**Cenário 3: `coordenador-antes-de-decidir` na líder 2**
- **Feito:** `FALHA_2PC_2=coordenador-antes-de-decidir`, transferência 0 → 1 de 40.
- **Esperado:** os participantes votam SIM e ficam com o dinheiro reservado; a líder reinicia, `recuperar()` registra `2PC_ABORTO_PRESUMIDO`, e as reservas são liberadas.
- **Observado:**
  ```
  agencia-0-1 | [Vetor [28, 30, 50]] 2PC_VOTO_SIM {...}
  agencia-1-1 | [Vetor [24, 33, 51]] 2PC_VOTO_SIM {...}
  agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
  agencia-2-1 | [Vetor [19, 23, 52]] 2PC_ABORTO_PRESUMIDO {... 'decisao': 'ABORT'}
  agencia-2-1 | INFO: Application startup complete.
  agencia-0-1 | [Vetor [33, 38, 51]] 2PC_ABORT_APLICADO {... 'novoSaldo': 1000.0, 'reservado': 0.0}
  agencia-1-1 | [Vetor [31, 41, 57]] 2PC_ABORT_APLICADO {...}
  ```
- **Divergência no que o cliente vê:** com `restart: on-failure`, a 2 voltou em cerca de 1 s, dentro da espera da agência de entrada, que pergunta `/2pc/status` antes de desistir. Por isso o cliente recebeu um resultado certo e não um erro: 422 "A coordenadora caiu antes de decidir; ao voltar, abortou a transação (aborto presumido). Nenhum valor foi movido." (código `ABORTO_PRESUMIDO`).
- **Invariante:** respeitado nas 3 repetições.

**Cenário 4: `coordenador-apos-decidir` na líder 2**
- **Feito:** `FALHA_2PC_2=coordenador-apos-decidir`, transferência 0 → 1 de 30 com `Idempotency-Key`.
- **Esperado:** a decisão COMMIT já estava gravada; ao reiniciar, o coordenador a entrega e a transferência se completa, mesmo com o cliente tendo recebido erro.
- **Observado:** a transferência se completou nas 3 repetições (conta 1: 1010 → 1040 → 1070 → 1100). Repetir com a mesma chave devolveu 200 COMMIT sem transferir de novo.
- **Divergência no que o cliente vê:** pelo mesmo motivo do cenário 3, a 2 voltou dentro da espera da agência de entrada. A consulta de status já encontrou o COMMIT gravado, e o cliente recebeu **200** (`consultadoNaCoordenadora: true`), não 503.
- **Cenário 4b, para reproduzir o erro do roteiro:** a mesma queda, com a 2 mantida fora (`docker update --restart=no`).
  - O cliente recebeu **503** `RESULTADO_INCERTO`: "A coordenadora não respondeu a tempo e a transferência pode ter sido concluída. Tente a mesma transferência de novo para saber o resultado: o reenvio não transfere duas vezes."
  - Com a 2 fora e a 1 eleita líder, repetir a mesma chave deu **409** `EM_ANDAMENTO` ("Esta transferência está sendo coordenada por outra agência.", `coordenadorDaTransacao: 2`). Não houve segunda transferência: a conta 1 continuou em 1100 e a conta 0 com 15 reservados.
  - Com a 2 de volta, ela entregou o COMMIT gravado (conta 1: 1100 → 1115). Repetir a chave deu 200 COMMIT, uma única vez.
- **Invariante:** respeitado nas 3 repetições e no 4b.

**Ponto `participante-antes-de-aplicar` (agência 1)**
- **Observado:** o cliente recebeu 200 COMMIT com `pendentesDeConfirmacao: [1]`. A 1 caiu com o COMMIT em mãos, foi reiniciada pelo Docker, e a reentrega aplicou o crédito uma vez (1100 → 1120).
- **Invariante:** respeitado.

**Cenário 5: o bloqueio**
- **Feito:** a mesma queda do cenário 3, com `docker update --restart=no` aplicado antes no container da líder, para ela não voltar (ver DECISOES, "Observações sobre o próprio roteiro"). Depois, saque de 1000 da conta 0; por fim, `docker compose start agencia-2`.
- **Esperado:** bloqueio registrado nos participantes, `reservado > 0`, saque recusado com 422 e o bloqueio terminando quando a coordenadora volta.
- **Observado (`bloqueio.png`):**
  ```
  agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
  agencia-0-1 | [Vetor [41, 63, 71]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {... 'coordenador': 2, 'resposta': 'sem resposta'}
  agencia-1-1 | [Vetor [35, 64, 71]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {...}
  (docker compose start agencia-2)
  agencia-2-1 | [Vetor [35, 55, 72]] 2PC_ABORTO_PRESUMIDO {...}
  agencia-0-1 | [Vetor [43, 67, 76]] 2PC_ABORT_APLICADO {... 'reservado': 0.0}
  agencia-0-1 | [Vetor [44, 67, 76]] 2PC_RESOLVIDA_POR_CONSULTA {... 'decisao': 'ABORT', 'coordenador': 2}
  agencia-1-1 | [Vetor [35, 70, 76]] 2PC_RESOLVIDA_POR_CONSULTA {...}
  ```
  - O cliente recebeu 503 `RESULTADO_INCERTO`, e `docker compose ps -a` mostrou a 2 como `Exited (1)`.
  - A conta 0 ficou com `saldo 1000, reservado 60, disponivel 940`, e continuou assim depois de mais alguns segundos.
  - O saque de 1000 recebeu **422**: "Saldo insuficiente: R$ 60.00 estão reservados por uma transferência em andamento."
  - Com a 2 de volta, o bloqueio terminou (`reservado 0`).
- **Invariante:** respeitado.

### Perguntas (8.7)

**1. No cenário 2, o participante votou SIM em disco e o coordenador decidiu ABORT por timeout. Por que não há inconsistência? Quem vence e como o participante fica sabendo?**

Votar SIM não aplica nada. É uma **promessa**: "se você decidir COMMIT, eu consigo cumprir", e a garantia dela é a reserva. A promessa só obriga o participante a esperar a decisão; ela não decide nada.

Quem decide é **sempre o coordenador**, e a decisão gravada por ele vence. Aqui ele não recebeu o voto (a 0 caiu antes de responder), contou como NAO e gravou ABORT. Nenhum participante recebeu COMMIT, então ninguém aplicou nada. A 0 volta com a promessa gravada (estado PREPARADO, reserva de 70) e fica sabendo do ABORT por um de dois caminhos:
- a **reentrega** da coordenadora, que reenvia a decisão a cada 3 s para quem não confirmou. Foi o caminho observado nas 3 repetições: `2PC_ABORT_APLICADO`;
- a **consulta** do próprio participante em dúvida a `/2pc/status/:txId` no coordenador gravado (`2PC_RESOLVIDA_POR_CONSULTA`).

A inconsistência só existiria se o participante decidisse sozinho, aplicando o débito porque votou SIM. Ele não faz isso.

**2. O bloqueio do cenário 5 é falha de safety ou de liveness?**

De **liveness** (disponibilidade). Nada de errado acontece: nenhuma conta muda, a soma continua 2000 e nenhum participante aplica uma decisão diferente da do outro. O que falta é **progresso**. Os participantes não podem decidir sozinhos, porque não sabem se a coordenadora gravou COMMIT antes de cair (no cenário 4, gravou). O dinheiro fica reservado e o saque é recusado enquanto ela está fora.

O 2PC escolhe preservar safety e paga com liveness: é o defeito fundamental de que o roteiro fala. Quando a coordenadora voltou, o bloqueio terminou sozinho, sem perder nem criar dinheiro.

**3. No cenário 4 o cliente recebeu erro, mas a transferência se completou. Isso é aceitável para um banco? O que a API poderia oferecer?**

Um erro dizendo "falhou", seguido de uma transferência feita, não é aceitável: o cliente tentaria de novo e pagaria duas vezes. Uma resposta "**não sei**" é aceitável, se a API der um jeito de descobrir o resultado real. Neste projeto:
- O 503 da Parte C diz isso explicitamente (`RESULTADO_INCERTO`: "pode ter sido concluída... tente a mesma transferência de novo para saber o resultado").
- Com `Idempotency-Key`, o txId é derivado da chave (uuid5). **Repetir o pedido com a mesma chave** devolve o resultado da mesma transação, e nunca uma segunda transferência. Durante a queda, a repetição deu 409 `EM_ANDAMENTO`; depois, 200 COMMIT, uma vez só (cenário 4b). O app e o frontend guardam a chave enquanto o resultado é incerto.
- Antes de responder 503, a agência de entrada pergunta `/2pc/status` à coordenadora por alguns segundos. Por isso, nas 3 repetições do cenário 4 o cliente já recebeu **200**: a coordenadora voltou nesse intervalo.
- Na Parte F, o comprovante consultável por txId (`GET /comprovantes/{txId}`, segunda Lambda) dá ao cliente uma fonte de verdade independente da agência.

**4. Se a líder cai e o Bully elege outra agência, quem resolve as transações em andamento da líder antiga? O código cobre esse caso?**

Cobre só em parte: **as transações continuam sendo da líder antiga**.
- Cada participação grava o id do coordenador.
- O participante em dúvida pergunta **ao coordenador gravado**, e não à líder atual.
- Uma nova líder não consegue "adotar" a transação. Se o cliente repete o pedido, os participantes votam NAO `VINCULADA_A_OUTRO_COORDENADOR`, e a resposta é 409 `EM_ANDAMENTO` (observado no 4b).

Isso é de propósito: só a líder antiga sabe se gravou COMMIT. Uma nova líder que decidisse ABORT poderia contradizer um COMMIT já gravado (exatamente o cenário 4).

Quando a líder antiga volta:
- `recuperar()` aborta o que ficou PREPARANDO;
- a reentrega entrega o que já estava decidido;
- `/2pc/status` responde as consultas.

Nada disso depende de ela ser líder de novo. Enquanto ela não volta, as reservas ficam presas: é o bloqueio do cenário 5.

O que faltaria para a nova líder resolver:
- um log de decisões **replicado**, por exemplo gravando a decisão numa maioria antes de enviá-la (Paxos Commit);
- ou um protocolo de terminação cooperativa: os participantes perguntam uns aos outros, e se algum já recebeu a decisão ou votou NAO, todos podem decidir. Isso ainda bloqueia quando todos votaram SIM e ninguém recebeu nada;
- ou o 3PC, que evita o bloqueio com uma fase a mais, supondo rede síncrona.

## Parte E - seções 9.2 e 9.3

### Tarefa 9.2

**1. Depois de uma transferência bem-sucedida** (`fase4-falhas.md`, verificação 2, e `transacoes-js.png`):
- A agência 2, a líder, mostra a linha `[coordenador] ... 0 -> 1 valor 10.00 estado=CONCLUIDA decisao=COMMIT ag0:D=SIM ag1:C=SIM`. É a coordenadora, com o voto de cada participante (D = débito, C = crédito).
- A agência 0 mostra `[participante] ... DEBITO conta 0 ... estado=COMMITADO coordenador=2`.
- A agência 1 mostra `CREDITO conta 1 ... estado=COMMITADO coordenador=2`.

Os estados que aparecem são CONCLUIDA (todos confirmaram) na coordenação e COMMITADO nas participações. Nas transações abortadas, aparecem `decisao=ABORT` e `ABORTADO` com o motivo. Uma coordenação por aborto presumido mostra os votos como `-`, porque não foram gravados.

**2. Durante o bloqueio (8.5):**
- a agência 2 aparece como "fora do ar";
- as agências 0 e 1 mostram a participação da transação em **`estado=PREPARADO coordenador=2`**: em dúvida, com a reserva feita.

Não há linha de coordenador porque a coordenadora é justamente quem caiu. O estado dela, `PREPARANDO`, está no disco e vira aborto presumido quando ela volta.

### Perguntas (9.3)

**1. O estado das transações só cresce. É um problema? Que política de limpeza, e que cuidado com o aborto presumido?**

Num sistema real, é um problema: o arquivo é regravado inteiro a cada mudança, então cada transação deixa todas as seguintes mais lentas, e o disco cresce sem limite. A limpeza precisa respeitar o aborto presumido, porque **apagar o registro de um COMMIT faz quem perguntar depois receber "desconhecida → ABORT"**. A política proposta:
- **Coordenação:** apagar só quando estiver CONCLUIDA, ou seja, **todos os participantes confirmaram** (o campo `confirmou` já existe), e depois de um prazo de retenção. Uma coordenação DECIDIDA com alguém sem confirmar não pode sair. Uma ABORT pode sair mais cedo, porque esquecê-la dá a mesma resposta (aborto presumido).
- **Participação:** apagar COMMITADO e ABORTADO depois do prazo; PREPARADO nunca.
- **Lápides** (ABORT antes do voto): manter por mais tempo que a janela de reentrega do "preparar". Sem a lápide, um "preparar" atrasado reservaria de novo.
- **Idempotência:** manter a chave por mais tempo que o maior intervalo em que um cliente repete o pedido.
- Mover o que sai para um arquivo de histórico ou auditoria (o comprovante da Parte F já guarda isso fora da agência).

**2. Em que situação o vetor ajuda a entender uma falha do 2PC que o horário de parede não ajudaria?**

No cenário 2 (`falha-participante.png`), pelo horário, o `2PC_VOTO_SIM` da agência 0 aparece **antes** da `2PC_DECISAO_ABORT` da 2. Isso sugere "o coordenador viu o SIM e mesmo assim abortou". Os vetores mostram outra coisa:
- voto: `[11, 9, 18]`;
- decisão: `[7, 13, 22]`.

Nenhum vetor é menor ou igual ao outro (11 > 7, mas 9 < 13): os eventos são **concorrentes**. A decisão não depende causalmente do voto, ou seja, o voto nunca chegou à coordenadora, e o ABORT foi por timeout.

Já no cenário 5, `2PC_ABORT_APLICADO [43, 67, 76]` na 0 é maior que `2PC_ABORTO_PRESUMIDO [35, 55, 72]` na 2: a aplicação veio **daquela** decisão. É o que o `mesclar_logs.py` usa para parear decisão e aplicação pelo txId.

Os horários de parede de máquinas diferentes podem estar dessincronizados (aqui, todos os containers usam o relógio do mesmo host), e não dizem quem viu o quê. O vetor diz.
