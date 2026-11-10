# Roteiro do vídeo - ICEIBank Sprint 3

O roteiro do Sprint 3 não pede vídeo. Este roteiro segue o padrão do Sprint 1, caso o
professor peça. Já existe uma gravação real feita automaticamente no Linux
(`evidencias/sprint3/video-sprint3.mp4`, sem áudio, veja o `VIDEO.md` de lá). Este
roteiro é para você gravar a **sua** versão, no Windows e no emulador, com a sua voz.

Cada cena tem o que fazer na tela e a fala pronta para ler. Tempo total: cerca de 7
minutos.

## Antes de começar (fora da gravação)

1. Abra o emulador Android e rode o app uma vez (`cd app_mobile; flutter run`). Na
   engrenagem, confira o host `10.0.2.2` e o seu OFFSET.
2. Abra um PowerShell em `agencia/` e deixe pronto o `.\demo-sprint3.ps1` (não rode
   ainda). Ele sobe as agências e para em cada momento importante.
3. Deixe o emulador e o PowerShell lado a lado na tela.

## Cena 1 - Abertura (30 s)

**Tela:** o PowerShell com `Get-Date`.

**Fala:** "Este é o Sprint 3 do ICEIBank. As três agências passam a eleger uma líder
com o algoritmo de Bully, com heartbeat e failover automático, e nasce um app Flutter
que mostra a líder em tempo real e funciona offline. Vou mostrar tudo rodando."

## Cena 2 - Eleição inicial (45 s)

**Tela:** rode `.\demo-sprint3.ps1`. Ele sobe as 3 agências e mostra o `/bully/lider`
das 3.

**Fala:** "As três subiram e todas dizem que a líder é a agência 2, a de maior ID. No
Bully, quem quer eleger manda ELEICAO só para os IDs maiores. Se ninguém maior
responde, ela vira líder e anuncia com COORDENADOR. Cada liderança tem uma época, que é
igual nas três e serve para descartar anúncios atrasados."

## Cena 3 - Sincronização com conflito no backend (45 s)

**Tela:** ENTER; o demo roda a tarefa 9.5.

**Fala:** "Aqui o app estaria offline com o vetor 7,4,3 da conta 30. Enquanto isso,
houve um depósito direto, e o vetor da conta virou 8,4,3. Quando o app sincroniza com o
vetor antigo, a agência compara, vê que a conta mudou e responde 409, sem aplicar,
devolvendo o estado real. Com o vetor atual, a sincronização passa. Eu comparo com o
vetor da conta, e não da agência inteira, para um depósito em outra conta não gerar
conflito."

## Cena 4 - App: líder atual (40 s)

**Tela:** no emulador, login `ana`/`senha-ana` e a aba Liderança.

**Fala:** "No app, o painel mostra a líder atual, a época e a visão de cada agência. Ele
consulta as três a cada 3 segundos, sozinho: o contador de consultas automáticas está
subindo."

## Cena 5 - App offline (60 s)

**Tela:** crie a conta 0 com 100. Abra a conta. **Ligue o modo avião.** Deposite 10.

**Fala:** "Agora estou em modo avião. O depósito não deu erro: ficou pendente, nesse
cartão laranja. O saldo confirmado continua 100, e embaixo aparece o saldo provisório,
110, para eu não confundir os dois. A operação está guardada no aparelho, com o vetor
que o app conhecia e uma chave de idempotência."

**Tela:** desligue o modo avião e **não toque em nada**.

**Fala:** "Desliguei o modo avião e não toquei em nada. O app percebeu que a rede voltou
e mandou a pendência sozinho: o saldo confirmado agora é 110, e ele mostra a hora em que
sincronizou."

## Cena 6 - Conflito no app (opcional, 50 s)

**Tela:** modo avião, deposite 5. No PowerShell, deposite 1 na conta 0 por fora (bloco
do item 19 do `docs/sprint3/ANDROID-SMOKE.md`). Desligue o modo avião.

**Fala:** "A conta mudou por fora enquanto o app estava offline. Na sincronização, a
agência respondeu 409. O app não aplica escondido: mostra a operação em conflito, o
saldo real e os dois vetores, e eu escolho Reaplicar ou Descartar. Vou reaplicar: ele
mostra o saldo antes e depois e pede confirmação."

## Cena 7 - Failover com o app aberto (60 s)

**Tela:** no app, aba Liderança. No PowerShell, ENTER: o demo derruba a agência 2.

**Fala:** "Derrubei a líder. As outras percebem pelo heartbeat, em até 3 segundos mais
o timeout, e elegem a agência 1. O app trocou sozinho, sem eu atualizar nada: mostra a
Agência 1, a troca da 2 para a 1 e a 2 sem resposta. Quando a 2 volta, ela retoma,
porque tem o maior ID."

## Cena 8 - Funcionalidade adicional: renúncia da líder (60 s)

**Tela:** no app, saia e entre como `operador`/`senha-operador`. Aba Liderança, "Pedir
renúncia da Agência 2", confirmar.

**Fala:** "A funcionalidade adicional é a renúncia da líder. Só o operador vê esse
botão. A líder deixa a liderança por 15 segundos sem derrubar o processo, como antes de
uma manutenção. As outras elegem a agência 1, e o painel mostra que a 2 renunciou e
quanto falta. No fim do prazo, a 2 volta a ser candidata e retoma, numa época nova. Se
eu pedir de novo logo em seguida, a agência recusa com 429, para ninguém ficar
trocando a líder sem parar."

## Cena 9 - Histórico e fechamento (40 s)

**Tela:** ENTER no demo até o `historico_lideranca.py`.

**Fala:** "Por fim, o script de histórico junta os logs das três agências e reconstrói
quem foi líder e quando: a eleição inicial, a queda e a renúncia, em ordem de época. Os
testes de ponta a ponta de cada parte estão em docs/sprint3/e2e. Obrigado."
