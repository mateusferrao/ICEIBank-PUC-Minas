# Checklist do Android (portão da Fase 3)

O container de validação da IA não tem emulador Android nem Android SDK (ver
AMBIENTE.md). Lá o app foi testado como **web**, no Chromium, contra as agências
reais. Este checklist é para o aluno rodar **no emulador Android**, no Windows, e
confirmar que o app se comporta igual. Enquanto ele não for feito, os itens
Android ficam marcados `PENDENTE-ANDROID` no REQUISITOS.md.

## Preparação

1. Suba o RabbitMQ (CloudAMQP) e as 3 agências, como no Sprint 2.
2. Abra o emulador e rode, dentro de `app_mobile/`:
   ```powershell
   flutter pub get
   flutter run
   ```
3. Se o build falhar, anote a mensagem. Os pontos mais prováveis são o caminho do
   projeto com espaço ou acento, e o JDK (use o 17 ou mais novo).

## Checklist

| # | O que fazer | Esperado | OK? |
|---|---|---|---|
| 1 | Abrir o app | Tela de login, sem erro | |
| 2 | Login `ana` / `errada` | "Usuário ou senha inválidos." em vermelho | |
| 3 | Login `ana` / `senha-ana` | Tela "Minhas contas"; no topo, "Líder: Ag 2" | |
| 4 | Nova conta 0, saldo 100 | "Conta 0 criada na agência 0" | |
| 5 | Abrir a conta 0, depositar 25 | Saldo R$ 125,00 | |
| 6 | Sacar 1000 | "Saldo insuficiente." | |
| 7 | Transferir 5 para a conta 1 (de outro usuário, agência 1) | Mensagem com "RabbitMQ" | |
| 8 | Aba Liderança | "Agência 2" e as 3 agências dizendo "a líder é a 2" | |
| 9 | Fechar o terminal da agência 2, sem tocar no app | Em alguns segundos o painel mostra "Agência 1" e a 2 "sem resposta" | |
| 10 | Subir a agência 2 de novo | O painel volta sozinho para "Agência 2" | |
| 11 | Engrenagem → host `10.0.2.2` | Salva sem erro | |

Se algum item falhar, anote o número e a mensagem. Se tudo passar, marque
`D10` como `[x]` no `docs/sprint3/REQUISITOS.md`.
