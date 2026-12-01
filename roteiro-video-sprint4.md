# Roteiro do vídeo - ICEIBank Sprint 4

Já existe uma gravação real feita automaticamente no Linux:
`evidencias/sprint4/video-sprint4.mp4`, sem áudio e com legendas na tela (veja o `VIDEO.md`
de lá). Este roteiro é para você gravar a **sua** versão no Windows, com a sua voz.

Cada cena traz o que fazer na tela e a fala pronta para ler. O `demo-sprint4.ps1` para
(ENTER) no fim de cada parte, então dá tempo de falar com calma. Tempo total: cerca de 10
minutos.

## Antes de começar (fora da gravação)

1. Abra o Docker Desktop e espere ele ficar verde.
2. Confira o `.env` da raiz. Ele precisa ter o `TOKEN_INTERNO`, o `JWT_SECRET` e o
   `LOCALSTACK_AUTH_TOKEN` (veja o `.env.example`).
   **Não abra o `.env` na gravação** e não rode `docker compose config` nem `env`: eles
   mostrariam os tokens.
3. Abra dois PowerShells, um ao lado do outro:
   - à esquerda, em `agencia/`, deixe pronto o `.\demo-sprint4.ps1`, sem rodar ainda. Ele
     apaga os volumes e sobe tudo do zero;
   - à direita, na raiz, deixe pronto o comando dos logs:
     `docker compose logs -f agencia-0 agencia-1 agencia-2 | Select-String "2PC_|FALHA|NUVEM_"`.
     Rode-o depois que o demo subir os containers.
4. Se o PowerShell bloquear o script, rode antes
   `Set-ExecutionPolicy -Scope Process Bypass`.

## Cena 1 - Abertura (30 s)

**Tela:** o PowerShell com `Get-Date`.

**Fala:** "Este é o Sprint 4 do ICEIBank. Até aqui, uma transferência entre agências
debitava a origem e mandava o crédito pela fila. Se o destino não existia, o dinheiro
sumia. Agora toda transferência passa por um commit em duas fases, coordenado pela líder
do Bully. O estado de cada agência fica em disco, num volume do Docker, e cada
transferência gera um comprovante numa nuvem local, o LocalStack. Vou mostrar tudo
rodando."

## Cena 2 - Parte A: containers, volume e token interno (60 s)

**Tela:** rode `.\demo-sprint4.ps1`. Ele empacota as Lambdas, sobe os containers, mostra o
`docker compose ps`, cria as contas 0 e 1 e reinicia a agência 0.

**Fala:** "Cada agência é um container, com um volume próprio. Criei a conta 0 com mil
reais e reiniciei o container da agência 0: o saldo continua lá, porque o estado é gravado
de forma atômica. A agência grava num arquivo temporário, força a escrita no disco e só
então troca pelo arquivo oficial. Se cair no meio, fica o arquivo antigo inteiro, nunca
um pela metade."

**Tela:** o passo do token (401 e 200).

**Fala:** "As rotas internas, do 2PC e do Bully, exigem o cabeçalho x-token-interno. Sem
ele, 401. Com ele, 200. O valor fica só no .env, que não vai para o git."

## Cena 3 - Parte B: o participante (60 s)

**Tela:** ENTER. O demo para a líder e chama o `/2pc/preparar` e o `/2pc/decidir` à mão.

**Fala:** "Aqui eu faço o papel da coordenadora. No preparar, a agência confere o saldo
disponível e reserva os 100 reais antes de votar SIM: o saldo ainda é mil, mas o
disponível cai para novecentos. Mando o COMMIT duas vezes, e ele é aplicado uma vez só,
porque o decidir é idempotente. No teste-2, com ABORT, a reserva é liberada e o saldo não
muda."

## Cena 4 - Parte C: transferências pelo 2PC (60 s)

**Tela:** ENTER. As três transferências, entrando pela agência 0, que não é a líder.

**Fala:** "Peço a transferência à agência 0, que não é a líder. Ela repassa para a líder,
a agência 2, que coordena. Os dois participantes votam SIM, a líder grava COMMIT e só
então manda aplicar. Com cinco mil reais, a origem vota NÃO por saldo e tudo é
abortado, sem nenhum efeito. Com o destino 99, que não existe, o crédito vota NÃO e o
débito não é aplicado. No Sprint 2, esse dinheiro sumia."

## Cena 5 - Parte D: participante e coordenadora caindo (2 min)

**Tela:** ENTER. 8.1 e 8.2.

**Fala:** "Agora as falhas. Primeiro, com a agência 1 parada, o voto dela não chega em 2
segundos e a líder aborta. No 8.2, a agência 0 vota SIM e cai, de propósito, pela
variável FALHA_2PC. A líder não recebe o voto e aborta. O Docker traz a agência de volta
pelo restart on-failure, ela recebe o ABORT e libera a reserva."

**Tela:** 8.3 e 8.4.

**Fala:** "No 8.3, quem cai é a líder, depois dos votos e antes de decidir. Ao voltar, ela
não sabe se ia dar COMMIT. Como nunca gravou uma decisão, ela presume ABORT: o aborto
presumido. No 8.4, ela cai depois de gravar o COMMIT. Ao voltar, a decisão está no disco
e ela reentrega o COMMIT. O cliente repete o pedido com a mesma chave de idempotência e
recebe o resultado real, sem transferir duas vezes."

## Cena 6 - O bloqueio e a observabilidade (90 s)

**Tela:** 8.5, o saque recusado e o `transacoes.py`.

**Fala:** "Este é o ponto fraco do 2PC. A líder cai antes de decidir e não volta. Os
participantes já votaram SIM e não podem decidir sozinhos: a reserva fica presa. O saque
do saldo inteiro é recusado com 422, porque parte dele está reservada. O transacoes.py
mostra isso: a participação está PREPARADO, em dúvida, esperando a coordenadora. Quando
a líder volta, presume ABORT e o bloqueio termina."

## Cena 7 - Parte F: a nuvem local (90 s)

**Tela:** ENTER. Saúde do LocalStack, `init.sh`, a transferência, o S3, o DynamoDB e a
API.

**Fala:** "A líder publica cada decisão num tópico SNS. O SNS entrega numa fila SQS, que
dispara a Lambda gerar-comprovante. Ela grava o comprovante no S3 e um índice no
DynamoDB, com escrita condicional, para uma entrega repetida não duplicar nada. A
segunda Lambda, consultar-comprovante, em Python, fica atrás do API Gateway: com o txId
ela devolve o comprovante, e com um txId que não existe, 404."

## Cena 8 - Funcionalidade adicional: outbox (60 s)

**Tela:** o LocalStack parado, a transferência, o `transacoes.py` com o evento pendente e
o comprovante aparecendo sozinho.

**Fala:** "Pela especificação, se a nuvem estiver fora, o evento se perde. A
funcionalidade adicional é o padrão outbox. A decisão e o evento do comprovante são
gravados juntos, no mesmo arquivo, e um publicador tenta de novo até o SNS aceitar.
Parei o LocalStack e transferi: a transferência concluiu normalmente, e o evento ficou
pendente no outbox. Liguei o LocalStack de novo e, sem eu fazer nada, o comprovante
apareceu."

## Cena 9 - Encerramento (20 s)

**Fala:** "Esse foi o Sprint 4: persistência atômica, containers, 2PC com reserva de
fundos, recuperação de falhas, observabilidade e nuvem local com outbox. As respostas e
as evidências estão no RESPOSTAS.md."
