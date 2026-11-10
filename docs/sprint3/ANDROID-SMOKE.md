# Checklist do Android (portão da Fase 3, e base da Fase 4)

O container de validação da IA não tem emulador Android nem Android SDK (ver
AMBIENTE.md). Lá, o app foi testado como **web** no Chromium, contra as agências
reais (`docs/sprint3/e2e/fase3-app.md`). Este checklist é para o aluno rodar no
**emulador Android**, no Windows. Enquanto ele não for feito, os itens Android
ficam marcados `PENDENTE-ANDROID` no REQUISITOS.md.

## Preparação

1. Rode `flutter --version` e `flutter doctor`. As dependências pedem **Flutter
   3.44 ou mais novo**; o app foi testado com o 3.47.9. Se estiver abaixo, rode
   `flutter upgrade`. Guarde a saída do `flutter doctor` (item G9).
2. Suba o RabbitMQ (CloudAMQP) e as 3 agências, como no Sprint 2. Para testar o
   token expirado (item 13), suba-as com `$env:TOKEN_USUARIO_MINUTOS=1`. Depois do item
   13, **reinicie as agências sem essa variável**: senão a sessão expira a cada minuto
   nos itens seguintes. Reiniciar apaga as contas (ficam em memória), então recrie a
   conta 0 antes do item 17.
3. Crie a conta do Bruno, que vai receber a transferência entre agências: pelo
   frontend web ou pelo PowerShell, entre como `bruno` na agência 1 e crie a
   conta 1.
4. Abra o emulador e, dentro de `app_mobile/`, rode:
   ```powershell
   flutter pub get
   flutter run
   ```
   Se o build falhar, anote a mensagem. Os pontos mais prováveis são o caminho do
   projeto com espaço ou acento, e o JDK (use o 17 ou mais novo).

## Checklist

| # | O que fazer | Esperado | OK? |
|---|---|---|---|
| 0 | Engrenagem: host `10.0.2.2` e o seu OFFSET | Salva; mostra as portas 4000+OFFSET… | |
| 1 | Abrir o app | Tela de login, sem erro | |
| 2 | Login `ana` / `errada` | "Usuário ou senha inválidos." em vermelho | |
| 3 | Login `ana` / `senha-ana` | "Minhas contas"; no topo, "Líder: Ag 2" | |
| 4 | Nova conta 0, saldo 100; nova conta 3, saldo 0 | "Conta 0 criada na agência 0" | |
| 5 | Abrir a conta 0, depositar 25 | Saldo R$ 125,00 | |
| 6 | Sacar 1000; sacar "abc" | "Saldo insuficiente."; "Valor inválido…" | |
| 7 | Transferir 20 para a conta 3 (confirmar) | "mesma agência", saldo R$ 105,00 | |
| 8 | Transferir 5 para a conta 1 (do Bruno) | Mensagem com "RabbitMQ"; no web, a conta 1 do Bruno recebe +5 | |
| 9 | Transferir 1 para a conta 99 | "Conta de destino não encontrada." | |
| 10 | Botão voltar do Android na tela da conta | Volta para a lista | |
| 11 | Aba Liderança | "Agência 2"; as 3 agências dizem "a líder é a 2"; o contador de consultas sobe sozinho | |
| 12 | Fechar o terminal da agência 2, sem tocar no app | Em poucos segundos, "Agência 1", "Troca: Agência 2 → Agência 1" e a 2 "sem resposta" | |
| 13 | Esperar 1 minuto (token de 1 min) e depositar 1 | Volta ao login com "Sessão expirada" | |
| 14 | Sair, entrar como `bruno` | Só a conta 1 dele; nada da Ana | |
| 15 | Botão Home do Android por 10 s, depois voltar ao app | Com `$env:BULLY_LOG_HEARTBEAT=1`, os GET /bully/lider param e voltam | |
| 16 | Fechar o app e abrir de novo | Continua logado (sessão guardada) | |
| 17 | **Modo avião ligado** (agências no ar). Abrir a conta 0 e depositar 10 | Sem erro: aviso laranja "guardado como pendente (sem conexão)", cartão "pendente de sincronização", "Saldo provisório" = confirmado + 10. **Print `app-offline.png`** (com um terminal mostrando `Get-Date`) | |
| 18 | Desligar o modo avião e **não tocar em nada** | Em poucos segundos o cartão some, o saldo confirmado sobe 10 e aparece "Depósito de R$ 10,00 sincronizado às HH:MM:SS". **Print `app-sincronizacao.png`** (ou antes/depois) | |
| 19 | Modo avião; depositar 5 pelo app. No PowerShell, mudar a conta por outro caminho (bloco abaixo). Desligar o modo avião | Cartão vermelho "em conflito: não aplicada", com "Saldo real agora" (já com o +1 do PowerShell) e os dois vetores. Print opcional `app-conflito.png` | |
| 20 | Tocar em Reaplicar | Confirmação "Saldo real… Depois…"; "Sim, depósito" aplica: saldo real + 5 | |
| 21 | Modo avião; sacar mais do que o saldo provisório | Bloqueado: "Saldo insuficiente considerando as operações pendentes" | |
| 22 | Ainda em modo avião, depositar 2; fechar o app (deslizar para fora) e abrir de novo | A pendência continua lá; ao desligar o modo avião, ela sai sozinha | |
| 23 | Sair e entrar como `operador`/`senha-operador`. Aba Liderança: "Pedir renúncia da Agência 2" e confirmar | A Agência 1 assume em poucos segundos; a visão da 2 diz "renunciou: recusa a liderança por mais N s"; depois de 15 s a 2 retoma. **Print `funcionalidade-adicional.png`** (com o terminal e o `Get-Date`). Pedir de novo logo em seguida mostra o 429 em laranja | |

Bloco do item 19 (troque 4000 por 4000+OFFSET):

```powershell
$t = (Invoke-RestMethod -Method Post -Uri http://localhost:4000/auth/login -ContentType 'application/json' `
      -Body '{"usuario":"ana","senha":"senha-ana"}').token
Invoke-RestMethod -Method Post -Uri http://localhost:4000/contas/0/depositar -ContentType 'application/json' `
      -Headers @{Authorization = "Bearer $t"} -Body '{"valor": 1}'
Get-Date
```

## Prints oficiais (evidências)

Deixe um PowerShell com `Get-Date` visível ao lado do emulador. Salve em
`evidencias/sprint3/`:
- `app-lider-atual.png`: item 11.
- `app-failover.png`: a transição do item 12. Tire um print antes de fechar o
  terminal da agência 2 e outro depois que o painel mostrar a Agência 1. Anote
  quantos segundos levou (pergunta 8.3-1).

Se algum item falhar, anote o número e a mensagem. Se tudo passar, marque no
`docs/sprint3/REQUISITOS.md`:
- os itens do app: `D1` a `D11`, `F7` e `G9` (a saída do `flutter doctor`);
- as evidências refeitas no emulador: `EV4`, `EV5`, `EV7`, `EV8`, `EV9` e `X4`.

Troque os arquivos de `evidencias/sprint3/` pelos seus prints e atualize a tabela do
`evidencias/sprint3/README.md` (plataforma: emulador Android).
