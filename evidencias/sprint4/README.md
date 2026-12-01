# Evidências - Sprint 4

Os prints desta pasta são **capturas reais** do sistema rodando. Nenhuma tela foi montada
nem editada. O sistema era composto pelas 3 agências em containers (`docker compose`) e,
na Parte F, pelo LocalStack. Cada print é a tela inteira de uma vez, com o `Get-Date`
visível no começo do terminal e, na maioria deles, também no fim.

**Onde foram gerados.** No container Linux de validação, em 30/11 e 01/12/2026, com:
- Ubuntu e o X virtual Xvfb de 1920x1080;
- PowerShell 7;
- Docker 29 e Docker Compose v5;
- LocalStack `2026.11.1`, com uma licença Hobby ativa.

O `Get-Date` mostra o fuso America/Sao_Paulo. As datas dos commits estão em UTC, por isso
um print pode aparecer com 3 horas a menos que o commit que o adicionou.

Por terem sido gerados nesse ambiente:
- o terminal da esquerda é um xterm com o PowerShell 7 no Linux, não o Windows Terminal.
  O título da janela diz "Windows PowerShell" só para identificar o papel dela;
- os comandos digitados aparecem em amarelo, depois de um prompt `PS ~/ICEIBank-PUC-Minas>`.
  São os comandos do roteiro, com os ajustes do projeto: o JWT do Sprint 1 em `-Headers $auth`,
  corpo `{"id", "nomeAluno", "saldoInicial"}` e `transacoes.py` no lugar de `transacoes.js`.
  Veja a tabela "Comandos do roteiro neste projeto" no `RESPOSTAS.md`;
- quando o print pede, a janela da direita mostra o `docker compose logs -f` das agências,
  filtrado por `grep` para os eventos do assunto: `2PC_*`, `FALHA INJETADA` e
  `NUVEM_*`.

**Segredos fora da tela.** O `TOKEN_INTERNO` e o token do LocalStack ficam só no `.env`,
que está no `.gitignore`. Os comandos usam `$env:TOKEN_INTERNO`, que é carregado do `.env`
sem imprimir o valor. Nenhum print mostra `docker compose config` nem `env`.

## Como foram gerados

Pelo script `e2e/prints_s4.py`, rodado da raiz do repositório, uma fase de cada vez:

```
agencia/.venv/bin/python e2e/prints_s4.py fase1    # compose-up, persistencia-volume, token-interno-401
agencia/.venv/bin/python e2e/prints_s4.py fase3    # 2pc-commit, 2pc-abort
agencia/.venv/bin/python e2e/prints_s4.py fase4    # falha-participante, falha-coordenador, bloqueio, transacoes-js
agencia/.venv/bin/python e2e/prints_s4.py fase5    # localstack-saude, comprovante-s3-dynamo, api-comprovante, nuvem-fora-do-ar
agencia/.venv/bin/python e2e/prints_s4.py fase6    # funcionalidade-adicional
```

Para cada print, o script:
1. prepara o estado sem aparecer na tela: sobe tudo do zero com `docker compose down -v`,
   espera a líder 2 e cria as contas 0 (R$ 1.000,00) e 1 (R$ 500,00);
2. abre o PowerShell à esquerda, e os logs à direita quando o print pede;
3. roda os comandos, espera o tempo do cenário e captura a tela com o `import -window root`
   do ImageMagick.

Os comandos usam uma função curta para o login, definida no começo de cada terminal:

```powershell
function Entrar { (Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}').token }
$auth = @{ Authorization = "Bearer $(Entrar)" }
```

**LocalStack neste ambiente.** Neste container, a rede só sai por um proxy, e a licença do
LocalStack só ativa através dele. Por isso, nos prints da Parte F (`fase5` e `fase6`), o
script sobe o compose com um arquivo a mais, só de validação:
`e2e/validacao/compose.nuvem.yml`, que dá ao LocalStack o proxy e a CA do container. Esse
arquivo entra na preparação, fora da tela. Os comandos que aparecem no print são os do
roteiro. Num computador comum, com acesso direto à internet, basta o `docker-compose.yml`.

Nos prints da Parte F, as agências rodam com `OUTBOX=0`, o modo de melhor esforço do
roteiro, para mostrar o comportamento pedido na tarefa 10.6. Só o print
`funcionalidade-adicional.png` usa `OUTBOX=1`, o padrão do projeto.

## Os prints

| Arquivo | Roteiro | O que mostra |
|---|---|---|
| `compose-up.png` | 4.2, 5.9 | `docker compose up --build -d`, depois `docker compose ps` com as 3 agências no ar e o `GET /bully/lider` respondendo líder 2 |
| `persistencia-volume.png` | 4.2, 5.9 | Cria a conta 0 com R$ 1.000,00 e deposita R$ 250,00. Depois do `docker compose restart agencia-0`, o `GET /contas/0` devolve R$ 1.250,00, e o `ls -la /dados` mostra o `estado-agencia-0.json` no volume |
| `token-interno-401.png` | 4.2, 5.9 | `GET /2pc/transacoes` sem o cabeçalho → **401**; com `x-token-interno` → 200 com a lista. O mesmo vale para o Bully: `POST /bully/eleicao` sem token → 401. O `GET /bully/lider` continua público |
| `2pc-commit.png` | 4.2, 7.3 | Saldos antes; transferência de R$ 100,00 da conta 0 (agência 0) para a 1 (agência 1), pedida à agência 0, que não é a líder → COMMIT com `txId`; saldos depois. À direita, as duas fases nos logs: `2PC_INICIO`, `2PC_PREPARAR_ENVIADO` (débito e crédito), `2PC_VOTO_SIM`, `2PC_DECISAO_COMMIT`, `2PC_DECISAO_ENVIADA`, `2PC_COMMIT_APLICADO` e `2PC_CONCLUIDA` |
| `2pc-abort.png` | 4.2, 7.3 | Transferência de R$ 5.000,00 (acima do saldo) → **422** com `resultado ABORT` e o motivo "Saldo insuficiente.". Os saldos antes e depois são iguais, sem nenhum efeito residual. Nos logs aparecem `2PC_VOTO_NAO` (código `SALDO_INSUFICIENTE`), `2PC_DECISAO_ABORT` e `2PC_ABORT_APLICADO` no crédito |
| `falha-participante.png` | 4.2, 8.2 | `FALHA_2PC_0=participante-apos-votar`: a agência 0 grava o voto SIM e cai (`FALHA INJETADA`). A coordenadora não recebe o voto (`2PC_VOTO_TIMEOUT`) e decide ABORT; o cliente recebe 422 com o motivo "A agência 0 não respondeu a tempo.". O `restart: on-failure` traz a agência 0 de volta, ela recebe o ABORT pela reentrega (`2PC_ABORT_APLICADO`), a reserva sai e os saldos continuam os de antes |
| `falha-coordenador.png` | 4.2, 8.3 | `FALHA_2PC_2=coordenador-antes-de-decidir`: a líder 2 recebe os votos SIM e cai antes de gravar a decisão. O `restart: on-failure` a traz de volta em cerca de 1 s; o `recuperar()` grava o aborto presumido (`2PC_ABORTO_PRESUMIDO`) e entrega o ABORT. O cliente recebe 422 ("A coordenadora caiu antes de decidir; ao voltar, abortou a transação"), as reservas saem e os saldos continuam os de antes |
| `bloqueio.png` | 4.2, 8.5 | A mesma queda do 8.3, mas com `docker update --restart=no`, então a líder não volta. O cliente recebe **503** (resultado incerto, com o txId), a agência 2 aparece `Exited (1)`, e os participantes registram `2PC_BLOQUEADA_AGUARDANDO_COORDENADOR`. A conta 0 fica com R$ 60,00 reservados, e um saque de R$ 1.000,00 é recusado (**422**, "R$ 940,00 disponíveis; R$ 60,00 reservados por uma transferência em andamento"). Quando a 2 volta (`docker compose start`), ela presume o ABORT, os participantes resolvem a dúvida (`2PC_RESOLVIDA_POR_CONSULTA`) e a reserva sai |
| `transacoes-js.png` | 4.2, 9.2 | A saída do `agencia/transacoes.py` (o `transacoes.js` do roteiro, em Python) duas vezes: durante um bloqueio, com a participação PREPARADO "em dúvida" nas agências 0 e 1 e a agência 2, a coordenadora, fora do ar (por isso não aparece a coordenação); e depois de um COMMIT, com os votos de cada participante, a decisão e as confirmações |
| `localstack-saude.png` | 4.2, 10.6 | `docker compose --profile nuvem ps` com o LocalStack; `_localstack/health` com sns, sqs, lambda, s3, dynamodb, apigateway, iam e logs disponíveis ou rodando; `_localstack/info` com a versão e `is_license_activated: True` |
| `comprovante-s3-dynamo.png` | 4.2, 10.6 | Uma transferência COMMIT e uma ABORT. Depois, os dois comprovantes no S3 (`s3 ls` e o JSON de um deles com `s3 cp`) e os dois itens no DynamoDB (`dynamodb scan`), gerados pela Lambda `gerar-comprovante` |
| `api-comprovante.png` | 4.2, 10.6 | `GET .../comprovantes/{txId}` pelo API Gateway → 200 com o índice (DynamoDB) e o comprovante (S3), servido pela Lambda `consultar-comprovante`; um txId inexistente → **404** com a mensagem explicando que o comprovante leva alguns segundos para aparecer |
| `nuvem-fora-do-ar.png` | 4.2, 10.6 | `docker compose stop localstack`: a transferência conclui normalmente (`Measure-Command` mostra o tempo), e o log da líder mostra `NUVEM_PUBLICACAO_FALHOU`. Com o LocalStack de volta e o `init.sh`, a API responde **404** para esse txId: no modo do roteiro (melhor esforço, `OUTBOX=0`), o evento se perdeu |
| `funcionalidade-adicional.png` | 2.1 | O mesmo começo do print anterior, mas com o **outbox** ligado (`OUTBOX=1`): o log de partida diz "com outbox"; com o LocalStack parado, a transferência conclui e o `transacoes.py` mostra o evento pendente no outbox, com as tentativas. Com o LocalStack de volta e o `init.sh`, o comprovante aparece sozinho na API e o outbox fica vazio. Nos logs: `NUVEM_PUBLICACAO_FALHOU` (`pendenteNoOutbox`) e depois `NUVEM_EVENTO_PUBLICADO` com `pelo: outbox` |

Os relatórios de ponta a ponta de cada fase estão em `docs/sprint4/e2e/`. Eles trazem as
verificações (N/N), os trechos de log e o invariante conferido em todos os cenários: a soma
dos saldos se mantém e nenhuma reserva fica presa.

## Vídeo

`video-sprint4.mp4` é uma gravação contínua da tela, sem cortes, do
`agencia/demo-sprint4.ps1` rodando de verdade. Veja `VIDEO.md`.
