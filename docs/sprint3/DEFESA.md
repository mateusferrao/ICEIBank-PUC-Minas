# Preparação para a defesa - Sprint 3

Muito deste sprint foi feito com apoio de IA (veja a declaração no `RESPOSTAS.md`).
Este roteiro existe para você conseguir **explicar e mudar** cada parte sozinho. Para
cada tema há o arquivo onde ele está, uma explicação curta e exercícios práticos. Faça
os exercícios de verdade, porque é o tipo de coisa que pedem numa defesa ("mostra onde
está", "o que acontece se...").

Antes de tudo: suba as 3 agências (ou rode `agencia\demo-sprint3.ps1`) e deixe um
terminal livre para os comandos.

---

## 1. Bully: eleição e coordenador (Parte A)

**Onde:** `agencia/src/services/bully.py` (`iniciar_eleicao`, `_tornar_me_lider`,
`receber_eleicao`, `receber_coordenador`) e `agencia/src/controllers/bully_controller.py`.

**O que dizer:**
- quem elege manda ELEICAO só para os IDs **maiores**;
- se nenhum responde, ela vira líder e manda COORDENADOR para todas;
- se algum maior responde ("OK" = HTTP 200), quem conduz é ele, e ela espera o
  COORDENADOR por 2 s;
- vence sempre a maior ID ativa.

**Exercícios:**
1. Com as 3 no ar, rode `Invoke-RestMethod http://localhost:4000/bully/lider` nas 3.
   Explique por que todas dizem 2.
2. Feche a agência 2 e repita. Abra o `data/eventos-agencia-1.jsonl` e ache a
   sequência `LIDER_NAO_RESPONDEU` → `ELEICAO_INICIADA` → `TORNOU_LIDER`.
3. Mostre no código a linha que decide "ninguém maior respondeu, então eu sou a
   líder" (`alguem_respondeu` em `iniciar_eleicao`).
4. Pergunta provável: *"por que o COORDENADOR de um ID menor é recusado?"*. Mostre
   `receber_coordenador`: uma agência viva com ID maior não aceita, e faz a própria
   eleição.

## 2. Época de liderança

**Onde:** `self.epoca` e `self.epoca_lider` em `bully.py`.

**O que dizer:** cada liderança nova recebe um número maior (1, 2, 3...), igual nas 3
agências. Um anúncio de uma época mais velha chega atrasado e é ignorado. A agência
que reinicia lê a época do log, para não anunciar um número já usado.

**Exercício:** derrube e religue a agência 2 duas vezes. No `/bully/lider`, a época
sobe 2 de cada vez. Explique por quê: uma época para a 1 assumir, outra para a 2
retomar.

## 3. Heartbeat e failover (Parte B)

**Onde:** `verificar_lider` e `_conferir_minha_lideranca` em `bully.py`; os tempos em
`agencia/src/config.py` (`BULLY_HEARTBEAT_S`, `BULLY_TIMEOUT_S`).

**O que dizer:**
- a cada 3 s, cada agência pergunta à líder (`GET /bully/lider`, que não mexe no
  relógio vetorial);
- se a líder não responde em 1 s, a agência registra `LIDER_NAO_RESPONDEU` e elege.

**Exercícios:**
1. Com `$env:BULLY_HEARTBEAT_S="0.5"` nas 3, derrube a 2 e compare o tempo de failover
   com o padrão (pergunta 6.4-1).
2. Explique a medição: **líder morta** troca em 0,2 a 3,2 s; **líder congelada** troca em
   2 a 5 s (medido: 2,1 e 4,8 s), porque entra o timeout. Por que a diferença? A porta fechada recusa a
   conexão na hora; um processo parado só falha no timeout.
3. Pergunta provável: *"a líder também verifica?"*. No roteiro, não. Aqui ela pergunta
   às outras e se candidata de novo se achar uma maior viva ou uma época mais nova.
   Explique o caso do congelamento que isso resolve (DECISOES, regra 4b).

## 4. Histórico de lideranças (Parte C)

**Onde:** `agencia/historico_lideranca.py`.

**Exercício:** rode o script depois do failover e leia a "Linha do tempo de líderes".
Explique por que ela é ordenada pela **época**, e não pela hora: dois `TORNOU_LIDER`
podem ser concorrentes, e a época diz qual liderança é a mais nova.

## 5. Sincronização offline no backend (Parte E)

**Onde:** `sincronizar` em `agencia/src/controllers/contas_controller.py`; `comparar()`
em `agencia/src/services/vetorial.py`.

**O que dizer:**
- o app manda o `vetorConhecido`, que é o vetor da conta quando ele a viu;
- se ele é **igual** ao vetor atual da conta, a agência aplica;
- se é diferente (ANTES, DEPOIS ou CONCORRENTES), responde 409, sem aplicar, com o
  estado real da conta.

**Exercícios:**
1. Rode `e2e\tarefa_9_5.ps1` e explique cada um dos 3 passos.
2. Pergunta provável: *"por que vetor da conta e não da agência?"*. Com o vetor da
   agência, um depósito numa **outra** conta já dava 409. Mostre com
   `$env:SYNC_VETOR="agencia"` (o modo do roteiro), repetindo a tarefa com um depósito
   em outra conta no meio.
3. Explique a `Idempotency-Key`: por que a mesma chave, reenviada, não aplica duas
   vezes, e por que a chave é por usuário e por conta (o namespace `op:usuario:conta:`).

## 6. App Flutter (Parte D)

**Onde:** `app_mobile/lib/`. `data/api.dart` é o Model (HTTP), `state/` são os
Controllers (`ChangeNotifier`) e `ui/` é a View.

**Exercícios:**
1. Rode no emulador (`flutter run`) e faça o checklist de
   `docs/sprint3/ANDROID-SMOKE.md`. **É aqui que você refaz os prints oficiais do app.**
2. Mostre em `state/lideranca.dart` como o painel escolhe a líder quando as agências
   discordam (a maior época) e por que consulta as 3 (fallback).
3. Pergunta provável: *"por que 10.0.2.2?"*. No emulador, `localhost` é o próprio
   emulador; o PC é `10.0.2.2`.

## 7. App offline-first (Parte F)

**Onde:** `app_mobile/lib/state/contas.dart` (`_operar`, `_enfileirar`, `_umaRodada`,
`reaplicar`, `descartar`), `lib/data/armazenamento.dart` (Hive) e
`lib/state/conectividade.dart`.

**O que dizer:**
- sem conexão com a agência da conta, o depósito ou saque vai para a fila com o vetor
  que o app tinha e a mesma chave de idempotência;
- o saldo **confirmado** fica separado do **provisório**;
- quando a rede volta (ou no retry de 5 s), a fila é enviada em ordem, e o vetor de uma
  operação vira o da próxima;
- um 409 vira "em conflito", e a pessoa decide.

**Exercícios:**
1. No emulador, ligue o modo avião, deposite, e mostre o cartão laranja e o saldo
   provisório. Desligue o modo avião e não toque em nada.
2. Faça o conflito (item 19 do ANDROID-SMOKE) e explique por que o app **não** reaplica
   sozinho: num saque, reaplicar sem perguntar poderia ser errado.
3. Pergunta provável: *"e se a resposta do depósito se perder?"*. A operação vai para a
   fila com a mesma chave. Se a agência já tinha aplicado, ela devolve a resposta
   original. Mostre o teste `timeout no envio online` em `test/offline_test.dart`.
4. Saiba explicar um bug que os testes acharam: o retry de 5 s emendava rodadas sem fim
   com a agência fora (D32).

## 8. Funcionalidade adicional: renúncia da líder

**Onde:** `renunciar`, `_seguir_quem_assumiu` e `_fim_da_renuncia` em `bully.py`;
`get_operador` em `security.py`; o botão em `app_mobile/lib/ui/lideranca_page.dart`.

**O que dizer:** é uma extensão deliberada do Bully. Durante o prazo, a agência que
renunciou responde ELEICAO com `ok=false` e aceita a líder de ID menor.

**Exercícios:**
1. Peça a renúncia pelo PowerShell (bloco do `demo-sprint3.ps1`) e acompanhe as 3
   agências.
2. Peça de novo logo depois e explique o 429. Peça na agência 0 e explique o 409.
3. Pergunta provável: *"isso não quebra o Bully?"*. Fora do prazo, nada muda: vence a
   maior ID ativa. As exceções só valem durante a renúncia e estão testadas
   (`tests/test_renuncia.py`).
4. Saiba os casos de borda: a nova líder cai (a 0 assume); a que renunciou reinicia
   (continua recusando, lido do log); todas as outras caem (ela volta antes).

## 9. Perguntas gerais prováveis

- *"Qual é o papel da líder neste sprint?"* Nenhum nas operações: ela é só
  informativa. No Sprint 4, vai coordenar o 2PC.
- *"O que você faria diferente com mais tempo?"* Contas persistidas (hoje ficam em
  memória), token no armazenamento seguro do celular e TLS.
- *"Como você testou?"* Testes unitários (`pytest`, `flutter test`) e testes de ponta a
  ponta com as agências reais (`docs/sprint3/e2e/`). Saiba abrir um desses relatórios e
  explicar uma linha.
