# Ambiente do Sprint 4

## 1. Ambiente do aluno (Windows)

- **Docker Desktop** em execução (`docker --version` e `docker compose version`).
- **`.env`** na raiz do repositório. Não é versionado; o modelo está em `.env.example`.
  - `TOKEN_INTERNO=<um segredo qualquer>`
  - `LOCALSTACK_AUTH_TOKEN=<token da conta LocalStack>`: só para a Parte F.
  - `SNS_TOPIC_ARN=arn:aws:sns:us-east-1:000000000000:iceibank-transferencias-concluidas`: só para a Parte F.
- **PowerShell** para os comandos do roteiro e para o `agencia/demo-sprint4.ps1`.
- **Python 3.11** em `agencia/.venv`, para os testes (`pytest`) e para os scripts `transacoes.py`, `mesclar_logs.py` e `historico_lideranca.py`.
- **Flutter** e o emulador Android para o app, como no Sprint 3.
- O **RabbitMQ não é mais necessário** (S4-D5).

## 2. Ambiente de validação da IA (container Linux)

Aqui são executados os testes, os E2E e a geração de prints e vídeo. É montado por `docs/sprint4/ambiente-container.sh`, que é idempotente.

| Item | Versão / origem |
|---|---|
| Docker Engine | 29.9.2 (cgroup v1, overlayfs), compose v5.6.1 |
| LocalStack | `localstack/localstack:latest`; versão 2026.11.1 (build de 27/11/2026) |
| Runtimes de Lambda | `public.ecr.aws/lambda/nodejs:20` (Node v20.20.2, SDK JS v3 embutido) e `public.ecr.aws/lambda/python:3.12` (Python 3.12.16, boto3 1.43.127) |
| Python | 3.11 (`agencia/.venv`), imagem `python:3.11-slim` |
| PowerShell | 7.6.9 |
| Flutter | 3.47.9 (build web), Chromium + Playwright (`/opt/node-tools`) |
| Xvfb, xterm, ImageMagick, ffmpeg | prints e vídeo |

### Ajustes que só existem neste ambiente

O container sai para a internet por um proxy que intercepta o TLS e usa uma CA própria. Além disso, o DNS externo só resolve pelo proxy. Por isso há três ajustes, e **nenhum muda os arquivos de entrega**:

1. **Imagem base com a CA.** O script constrói `e2e/validacao/Dockerfile.python-ca`, que copia o bundle de CAs da sessão e define `PIP_CERT` e `SSL_CERT_FILE`.
   - O resultado recebe a tag `python:3.11-slim`, então o `agencia/Dockerfile` do aluno é construído **sem nenhuma alteração**.
   - No Windows, a tag continua sendo a imagem oficial.
2. **Encaminhador do proxy.** Um `socat` em `172.17.0.1:3128` encaminha para o proxy da sessão.
   - Só o container do LocalStack usa, para ativar a licença em `api.localstack.cloud`.
   - Os valores entram por um override de compose em `e2e/validacao/`, também só deste ambiente.
3. **Rede liberada.** Um ambiente próprio da sessão, "iceibank-puc-minas", libera:
   - `api.localstack.cloud`, `docs.localstack.cloud`, `www.localstack.cloud`, `localstack.cloud` e `assets.localstack.cloud`;
   - `d2glxqk2uabbnd.cloudfront.net`, o CDN das camadas do `public.ecr.aws`, de onde vêm as imagens de runtime da Lambda.

### O que foi verificado na Fase 0 (30/11/2026)

- **Docker.**
  - O `dockerd` subiu e o `docker run hello-world` funcionou.
  - O `agencia/Dockerfile` atual, sem alterações, foi construído com a imagem base acima.
- **LocalStack.**
  - Com o token do aluno, `/_localstack/info` respondeu `"edition": "pro", "is_license_activated": true`.
  - Sem o encaminhador, a imagem sai com o código 55: "Could not reach the LocalStack licensing server at https://api.localstack.cloud/v1". Isso confirma que a licença precisa de rede.
- **Lambda no LocalStack.** Uma função `nodejs20.x` (listando buckets com o SDK v3) e uma `python3.12` (com boto3) foram **criadas e executadas** dentro do LocalStack, usando o socket do Docker. A primeira tentativa falhou porque o CDN do ECR público estava bloqueado; depois da liberação, passou.
- **Linha de base dos testes.**
  - `pytest`: 142 aprovados, 2 pulados.
  - `flutter test`: 45 aprovados.

### Fatos da documentação oficial do LocalStack

Fontes: `docs.localstack.cloud/llms-full.txt` e `www.localstack.cloud/pricing`, lidas em 30/11/2026.

- **Token.** A variável é `LOCALSTACK_AUTH_TOKEN`, obrigatória para iniciar a imagem. Se o servidor de licença está inacessível, a imagem tenta uma ativação offline (válida por 24 h). Um token exposto deve ser rotacionado.
- **Imagem.** A página "Docker Images" manda baixar `localstack/localstack:latest`. Vários exemplos usam `localstack/localstack-pro`. Usamos `localstack/localstack`, como o roteiro, e a licença ativou.
- **Tags.** Desde março de 2026 seguem `AAAA.MM.patch`, e `latest` espelha `stable`.
- **Init hooks.** Continua existindo `/etc/localstack/init/ready.d`. O `awslocal` existe dentro do container, mas está marcado como legado (avisa para migrar para `lstk aws`).
- **API Gateway REST.** Há dois formatos de URL:
  - `http://<apiId>.execute-api.localhost.localstack.cloud:4566/<stage>/<path>`, que depende de DNS público;
  - `http://localhost:4566/_aws/execute-api/<apiId>/<stage>/<path>`.

  Usamos o segundo, porque não depende de DNS.
- **Plano Hobby.** É gratuito, para uso não comercial, com "nível de emulação semelhante à antiga Community". A página de preços lista SNS, SQS, Lambda, DynamoDB, S3 e API Gateway REST na comparação dos planos. A disponibilidade deles com a licença do aluno foi conferida **na prática**, nas Fases 0 e 5.
