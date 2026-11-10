# Ambientes do Sprint 3

O projeto roda em dois lugares diferentes.

## 1. Ambiente do aluno (oficial)

É a convenção da disciplina, definida no roteiro, seção 4.

- Windows com PowerShell.
- Python 3.11 ou mais novo, com o `agencia/.venv` dos sprints anteriores.
- RabbitMQ no **CloudAMQP**: a variável `RABBITMQ_URL` fica no `.env` da raiz, igual ao Sprint 2.
- **Flutter SDK** instalado pelo site oficial, com `flutter doctor` sem erros críticos.
- **Emulador Android**, que é a decisão D19. Dentro do emulador, o `localhost` do PC é o endereço `10.0.2.2`, e o app já vem configurado com ele. As agências continuam rodando em `localhost`, como sempre.
- Com celular físico em vez de emulador, são necessários três ajustes:
  - subir as agências com `--host 0.0.0.0`;
  - liberar o Python no Firewall do Windows, apenas para a rede **Privada**;
  - configurar no app o IP do PC na rede local.

## 2. Ambiente de validação da IA (container Linux da sessão)

É usado só para os testes de ponta a ponta e para gerar os prints e o vídeo,
sempre a partir de execuções reais. Ele não muda nada no projeto. O script
idempotente `docs/sprint3/ambiente-container.sh` reinstala e reinicia o RabbitMQ, o
PowerShell, o venv do Python, o Flutter e o Xvfb quando o container é reiniciado.
Ele não instala Xvfb, xterm, ImageMagick, ffmpeg, Chromium nem Playwright: essas
ferramentas já vêm no container da sessão.

| Peça | Versão verificada | Observação |
|---|---|---|
| RabbitMQ | 3.12.1 (Erlang/OTP 25), Ubuntu noble | O CloudAMQP é bloqueado pelo proxy do container, então a validação usa `amqp://guest:guest@localhost:5672/` |
| Python | 3.11.18 | O mesmo do `Dockerfile` |
| PowerShell | 7.6.9 | Roda os comandos `Invoke-RestMethod` do roteiro e o `demo-sprint3.ps1` |
| Flutter | 3.47.9 stable (Dart 3.13.7) | Sem Android SDK, porque `dl.google.com` é bloqueado. O app é validado como **web** |
| Chromium + Playwright | os do container | Dirigem o app web. O "modo avião" é simulado com `setOffline` |
| Xvfb, xterm, ImageMagick, ffmpeg | os do container | Prints de tela inteira e gravação do vídeo |

### Cuidados verificados na Fase 0

1. **Build web sem CDN.** O build usa sempre `flutter build web --release --no-web-resources-cdn`. Por padrão o Flutter web baixa o CanvasKit de `www.gstatic.com`, que é bloqueado aqui. No smoke test, o build sem CDN renderizou e não fez nenhuma requisição externa.
2. **Flags do Chromium.** Ele é lançado com `--use-angle=swiftshader --enable-unsafe-swiftshader`, porque o container não tem GPU.
3. **Acesso aos widgets.** O Flutter web desenha em canvas. O Playwright só encontra os widgets pela árvore de semântica: no smoke test, achou 8 nós e clicou no botão `Increment`.
4. **`pytest` com as agências paradas e sem `RABBITMQ_URL`.** O teste de integração consome a `fila-agencia-2` e brigaria com uma agência 2 rodando ao mesmo tempo.
5. **Teste de integração contra o RabbitMQ local.** Com o broker local, `tests/test_integracao_rabbitmq.py` passou (2/2).

### Baseline da Fase 0

```
cd agencia && .venv/bin/pytest -q
71 passed, 2 skipped        # os 2 pulados são o teste de integração (sem RABBITMQ_URL)
```
