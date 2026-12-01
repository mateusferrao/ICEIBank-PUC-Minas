# Vídeo - Sprint 4

`video-sprint4.mp4` é uma **gravação contínua e real** da tela do X virtual, feita com o
`x11grab` do ffmpeg, sem cortes nem edição. Ela dura 2 min 55 s, em 1920x1080 a 8 quadros por
segundo, e não tem áudio. Foi gravada em 01/12/2026 no container Linux de validação, o mesmo
ambiente descrito no `README.md` desta pasta, pelo `e2e/gravar_video_s4.py`.

A tela tem três partes:
- **à esquerda**, o PowerShell 7 rodando `agencia/demo-sprint4.ps1 -SemPausa`. Sem as pausas,
  cada parte espera só 2 s; pause o vídeo para ler;
- **à direita, em cima**, o `docker compose logs -f` das 3 agências, filtrado para `2PC_*`,
  `*_APLICADO`, `NUVEM_*`, `FALHA INJETADA` e a linha `nuvem:` de cada subida;
- **à direita, embaixo**, a **legenda**: o título da parte e o passo atual, escritos pelo
  próprio demo.

Os tempos abaixo são os instantes em que cada legenda apareceu. O gravador os anotou durante
a gravação.

| Tempo | O que aparece |
|---|---|
| 0:00 | **Parte A (5.9).** Empacota as Lambdas e sobe as 3 agências e o LocalStack do zero (`docker compose ps`) |
| 0:10 | Cria as contas 0 (agência 0, R$ 1.000) e 1 (agência 1, R$ 500); reinicia a agência 0 e o saldo continua |
| 0:14 | `GET /2pc/transacoes` sem o `x-token-interno` → 401; com ele → 200 |
| 0:16 | **Parte B (6.5).** Com a líder parada, `preparar teste-1` → SIM e R$ 100 reservados; `decidir COMMIT` duas vezes, aplicado uma vez; `teste-2` com ABORT libera a reserva |
| 0:22 | **Parte C (7.3).** Pela agência 0, que não é a líder: 0 → 1 de R$ 100 → COMMIT; R$ 5.000 → ABORT por saldo; destino 99 → ABORT, sem débito |
| 0:24 | **Parte D (8).** 8.1: a agência 1 parada → ABORT ("não respondeu a tempo") |
| 0:30 | 8.2: a agência 0 vota SIM e cai (`FALHA INJETADA`) → ABORT; ela volta sozinha (`restart: on-failure`) |
| 0:49 | 8.3: a líder cai antes de decidir → ao voltar, `2PC_ABORTO_PRESUMIDO`; o cliente recebe 422 com esse motivo |
| 1:02 | 8.4: a líder cai depois de gravar o COMMIT → ao voltar, reentrega o COMMIT; repetir com a mesma `Idempotency-Key` devolve o resultado sem transferir de novo |
| 1:16 | 8.5: a líder cai antes de decidir e **não volta** (`--restart=no`) → 503 `RESULTADO_INCERTO`, `2PC_BLOQUEADA_AGUARDANDO_COORDENADOR`, R$ 60 reservados |
| 1:29 | O saque do saldo inteiro → 422 ("R$ 710,00 disponíveis; R$ 60,00 reservados"); **Parte E (9.2)**: o `transacoes.py` mostra a participação PREPARADO |
| 1:32 | A líder volta: aborto presumido, a dúvida se resolve e a reserva sai |
| 1:45 | **Parte E.** O `transacoes.py` completo: votos de cada participante, decisões e lápide |
| 1:47 | **Parte F (10.6).** Saúde do LocalStack e `init.sh`. Os logs mostram o outbox publicando os comprovantes das transferências feitas antes da nuvem existir |
| 2:08 | Uma transferência gera o comprovante (S3 e DynamoDB) |
| 2:10 | A Lambda `consultar-comprovante` pelo API Gateway: 200 com o comprovante e 404 para um txId inexistente |
| 2:12 | **Funcionalidade adicional (outbox).** LocalStack parado → a transferência conclui e o `transacoes.py` mostra o evento pendente (`[outbox] ... tentativas=1`) |
| 2:17 | O LocalStack volta vazio, o `init.sh` recria os recursos e o comprovante aparece sozinho (`NUVEM_EVENTO_PUBLICADO ... 'pelo': 'outbox'`) |
| 2:45 | Fim: os saldos finais (a soma fecha) e o `Get-Date` |

**Neste ambiente**, o LocalStack sobe com o arquivo extra de validação
(`e2e/validacao/compose.nuvem.yml`), que dá a ele o proxy e a CA do container. O arquivo
entra pela variável `COMPOSE_FILE`, então os comandos na tela continuam os do roteiro. Veja o
`README.md` desta pasta.

O roteiro com as falas, para você gravar a sua versão narrada no Windows, está em
`roteiro-video-sprint4.md`, na raiz do repositório.
