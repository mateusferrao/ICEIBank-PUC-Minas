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
- **Divergência do roteiro:** a 0 recebeu o ABORT pela **reentrega da coordenadora** logo depois de voltar, e não por `2PC_RESOLVIDA_POR_CONSULTA`. Foi assim nas 3 repetições. O motivo: o participante só consulta depois de 6 s em dúvida, e a reentrega (a cada 3 s) chega antes. O caminho da consulta aparece nos cenários 4b e 5 (ver DECISOES, "Cenários 8.2 e 8.3").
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

## Parte E - seções 9.2 e 9.3

### Tarefa 9.2 (`transacoes-js.png` e `fase4-falhas.md`)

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

## Parte F - seções 10.6 e 10.7

Execução real: `e2e/s4_fase5.py`, com as 3 agências e o LocalStack 2026.11.1 (licença ativada com o token da conta) em `docker compose --profile nuvem`. Relatório: `docs/sprint4/e2e/fase5-nuvem.md`. Prints: `localstack-saude.png`, `comprovante-s3-dynamo.png`, `api-comprovante.png`, `nuvem-fora-do-ar.png`.

### Tarefa 10.6, item 8: o comprovante da transferência feita com o LocalStack parado existe?

**Depende do modo.** No modo do roteiro (`OUTBOX=0`, a Parte F como pedida), **não**. Com a funcionalidade adicional (`OUTBOX=1`, o padrão deste projeto), **sim**: ele aparece sozinho depois do `init.sh` (`fase6-outbox.md`, verificações 5 a 13).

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

Cenário concreto: a Lambda grava o S3 e o DynamoDB e cai (ou estoura o tempo) antes de devolver o resultado ao SQS. A mensagem volta a ficar visível depois do *visibility timeout* e é entregue de novo. O mesmo acontece se o SNS entregar duas vezes à fila, ou se a coordenadora publicar duas vezes.

No E2E, o mesmo evento foi publicado mais duas vezes no SNS:
- o índice do DynamoDB ficou igual, com o `emitidoEm` da 1ª vez, e a tabela continuou com 2 itens;
- o JSON do S3 foi regravado (o `emitidoEm` dele mudou), porque o `PutObject` não é condicional.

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
