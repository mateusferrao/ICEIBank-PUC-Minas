# Fase 0 - verificação do ambiente (Docker e LocalStack)

Este é o registro das saídas reais dos comandos executados em 30/11/2026, entre 20:15 e 20:25 (America/Sao_Paulo), no container Linux de validação. Os trechos foram copiados da sessão sem alteração. O token do LocalStack não aparece: ele só passou por variável de ambiente, lida do `.env`.

## Docker

```
$ docker info | grep -E 'Server Version|Storage Driver|Cgroup'
 Server Version: 29.9.2
 Storage Driver: overlayfs
 Cgroup Driver: cgroupfs
 Cgroup Version: 1
$ docker run --rm hello-world | tail -2
For more examples and ideas, visit:
 https://docs.docker.com/get-started/
$ docker compose version
Docker Compose version v5.6.1
```

- `pip` dentro de um container `python:3.11-slim` original falhou com `CERTIFICATE_VERIFY_FAILED ... self-signed certificate in certificate chain`. O proxy TLS da sessão tem CA própria, e por isso foi feita a imagem base de validação, descrita em `AMBIENTE.md`.
- Com o bundle de CAs, a mesma requisição a `https://pypi.org/simple/` respondeu `200`.
- O `agencia/Dockerfile` foi construído sem mudanças (`docker build -t iceibank-agencia-teste .`), terminando em `#11 DONE 3.1s`.

## DNS externo

```
$ python3 -c "import socket;print(socket.gethostbyname('api.localstack.cloud'))"
socket.gaierror: [Errno -2] Name or service not known
```

Os nomes externos só resolvem pelo proxy HTTPS da sessão. Por isso o container do LocalStack precisa do encaminhador `socat`.

## LocalStack: licença

Primeira tentativa, sem caminho até o proxy (o container saiu com o código 55):

```
LocalStack version: 2026.11.1
LocalStack build date: 2026-11-27
Localstack returning with exit code 55. Reason:
License activation failed! 🔑❌
Reason: Could not reach the LocalStack licensing server at https://api.localstack.cloud/v1. Please make sure outbound HTTPS traffic is allowed
```

A documentação ("Auth Token", seção "License server unreachable") diz que a imagem tenta uma ativação offline quando o servidor de licença está inacessível, com renovação a cada 24 h. Neste ambiente, sem nenhuma ativação anterior, a imagem saiu com o código 55. Registramos o que foi observado.

Com o encaminhador para o proxy e o token do aluno:

```
$ curl -s localhost:4566/_localstack/info
{"version": "2026.11.1:49cd90b5", "edition": "pro", "is_license_activated": true, ... "is_docker": true, ...}
```

O campo `edition: "pro"` é a mesma saída que a página "Auth Token" da documentação dá como esperada depois da ativação: `"edition": "pro", "is_license_activated": true`. O plano da conta é o que o aluno escolheu ao criá-la, e o roteiro recomenda o Hobby ou o de estudante. Este registro não afirma qual dos dois é.

## LocalStack: Lambda

A primeira tentativa falhou porque as camadas do `public.ecr.aws` vêm de um CDN que estava bloqueado:

```
Failed	Error while creating lambda: public.ecr.aws/lambda/nodejs:20	InternalError
... d2glxqk2uabbnd.cloudfront.net ... Forbidden (agent proxy: no rule or network setting allows this host)
```

Depois de liberar esse host, as duas funções de teste foram criadas e executadas dentro do LocalStack:

```
{"ok":true,"node":"v20.20.2","buckets":0}
{"ok": true, "py": "3.12.16", "boto3": "1.43.127"}
```

A função Node usou o SDK v3 embutido (`@aws-sdk/client-s3`, `ListBuckets`). A função Python usou o boto3 do runtime. SNS, SQS, DynamoDB e API Gateway são exercitados na Fase 5, e os resultados vão para `fase5-*.md`.

## Linha de base dos testes (antes de qualquer mudança do Sprint 4)

```
$ cd agencia && .venv/bin/python -m pytest -q -x | tail -1
142 passed, 2 skipped, 1 warning in 24.86s
$ cd app_mobile && flutter test | tail -1
00:01 +45: All tests passed!
```
