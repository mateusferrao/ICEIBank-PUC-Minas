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
