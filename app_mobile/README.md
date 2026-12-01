# ICEIBank: app mobile (Flutter)

App do Sprint 3. Faz o fluxo bancário completo (login, contas, saldo, depósito,
saque e transferência), mostra a líder atual (eleição de Bully), que se atualiza
sozinha a cada 3 s, e funciona offline (Parte F).

## Pré-requisitos

- Flutter **3.44 ou mais novo** (as dependências pedem; testado com o 3.47.9), com `flutter doctor` sem erros críticos.
- Emulador Android, ou celular com depuração USB.
- As 3 agências rodando. A partir do Sprint 4, elas sobem com Docker: `docker compose up --build -d`
  (veja `RESPOSTAS.md`, "Como executar (Sprint 4)").

## Rodar no emulador Android

```powershell
cd app_mobile
flutter pub get
flutter run
```

No emulador, o `localhost` do PC é `10.0.2.2`, que já é o padrão do app. Com o
OFFSET de portas ou um celular físico, toque na engrenagem (Configurações) e
ajuste o host e o OFFSET. No celular físico, as agências precisam subir com
`--host 0.0.0.0`, e o IP é o do PC na rede local.

Usuários de teste: `ana`/`senha-ana`, `bruno`/`senha-bruno`, `carla`/`senha-carla`.
O `operador`/`senha-operador` não tem contas: é o único que vê, na aba Liderança, o
botão de renúncia da líder (a funcionalidade adicional).

## Modo offline

Sem rede (modo avião), ou com a agência da conta fora do ar, depósitos e saques
ficam pendentes no aparelho (Hive) e são enviados sozinhos quando a conexão volta. A
tela mostra o saldo confirmado e, embaixo, o provisório. Transferência e criação de
conta precisam da agência no ar. O roteiro de teste no emulador, com o modo avião,
está em `docs/sprint3/ANDROID-SMOKE.md` (itens 17 a 22).

## Testes

```powershell
flutter analyze
flutter test
```

O teste de ponta a ponta usa o app compilado para web, dirigido pelo Playwright
(`e2e/fase3_app_run.py`). O build web é:

```
flutter build web --release --no-web-resources-cdn --dart-define=E2E=true
```

`--dart-define=E2E=true` liga a árvore de semântica, que o Playwright usa para
achar os widgets. `--no-web-resources-cdn` empacota o CanvasKit em vez de baixá-lo
da internet.

## Organização (MVC)

- `lib/config/ambiente.dart`: endereço das agências e partição (conta % 3).
- `lib/data/api.dart`: HTTP para as 3 agências (Model).
- `lib/state/`: sessão, contas e liderança (Controllers, com `provider`).
- `lib/ui/`: telas (View).
