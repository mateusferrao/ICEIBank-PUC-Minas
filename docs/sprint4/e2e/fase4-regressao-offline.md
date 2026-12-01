# E2E da Fase 4: app Flutter offline-first (web) com as agências reais

Execução real em 30/11/2026 22:49:31 até 22:52:01 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 36/36 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | conta 0 aberta com conexão (fica no cache local): R$ 100,00 | OK |  |
| 2 | modo avião: o depósito de 25 não dá erro e aparece como pendente | OK | Cancelar Depósito de R$ 25,00 · pendente de sincronização |
| 3 | UI otimista: saldo provisório R$ 125,00 na hora, com o aviso de pendente | OK | Saldo provisório: R$ 125,00 (com 1 operação pendente de sincronização) |
| 4 | o saldo conhecido continua R$ 100,00 até sincronizar | OK |  |
| 5 | lista mostra o aviso "Sem conexão", o saldo confirmado (100,00) e o provisório (125,00) embaixo | OK | 0 Conta 0 Agência 0 · vetor [7, 4, 3] · 1 pendente R$ 100,00 provisório R$ 125,00 |
| 6 | transferência sem conexão não vai para a fila: mostra que precisa da agência no ar | OK | Sem conexão: transferência precisa da agência no ar (não vai para a fila). |
| 7 | rede de volta: sincroniza sozinho, sem tocar em nada (pendência some) | OK | 0,2s |
| 8 | saldo confirmado agora R$ 125,00 | OK | R$ 125,00 |
| 9 | a tela confirma o envio: "Depósito de R$ 25,00 sincronizado às HH:MM:SS · saldo confirmado R$ 125,00" | OK | Pendências já enviadas à agência Depósito de R$ 25,00 sincronizado às 22:49:47 · saldo confirmado R$ 125,00. |
| 10 | a mensagem velha "sem conexão" da transferência some quando a conexão volta | OK |  |
| 11 | duas pendências na fila, saldo provisório 125 + 10 - 5 = 130,00 | OK | Saldo provisório: R$ 130,00 (com 2 operações pendentes de sincronização) |
| 12 | saque offline acima do saldo provisório é bloqueado | OK | Saldo insuficiente considerando as operações pendentes (saldo provisório R$ 130,00). |
| 13 | as duas sincronizam em ordem, sem conflito (o vetor de uma vai para a outra): saldo 130,00 | OK | R$ 130,00 |
| 14 | conflito (409) visível: a pendência fica "em conflito: não aplicada" | OK | Saldo real agora: R$ 180,00 · sua operação: depósito de R$ 10,00. Vetor que o app conhecia: [10, 4, 3] · vetor atual da conta: [11, 4, 3] · recusada às 22:49:58.ReaplicarDescartar Depósito de R$ 10,00 · em conflito: não aplicada Conflito: a conta 0 mudou enquanto o app estava sem conexão. A operação não foi aplicada. |
| 15 | mostra o estado real da conta: "Saldo real agora: R$ 180,00 · sua operação: depósito de R$ 10,00" | OK | Saldo real agora: R$ 180,00 · sua operação: depósito de R$ 10,00. Vetor que o app conhecia: [10, 4, 3] · vetor atual da conta: [11, 4, 3] · recusada às 22:49:58. |
| 16 | o saldo da tela passou a ser o real (180,00) | OK |  |
| 17 | o cartão do conflito mostra o vetor conhecido e o atual da conta | OK | Saldo real agora: R$ 180,00 · sua operação: depósito de R$ 10,00. Vetor que o app conhecia: [10, 4, 3] · vetor atual da conta: [11, 4, 3] · recusada às 22:49:58. |
| 18 | nenhuma mensagem velha contradiz o conflito (o aviso "guardado como pendente" sumiu) | OK |  |
| 19 | Reaplicar pede confirmação mostrando o resultado (saldo real 180,00 -> depois 190,00) | OK | Saldo real: R$ 180,00. Depois: R$ 190,00. |
| 20 | Reaplicar: aplica sobre o saldo real -> 190,00 | OK | R$ 190,00 |
| 21 | Descartar: remove sem aplicar (saldo 190,01, o 7 não entrou) | OK | R$ 190,01 |
| 22 | agência 0 parada (rede ligada): o depósito vai para a fila em vez de falhar | OK | Cancelar Depósito de R$ 1,00 · pendente de sincronização |
| 23 | a tela diz o motivo certo: a agência não respondeu (não "sem conexão") | OK | A agência 0 não respondeu: último saldo conhecido. Depósitos e saques ficam pendentes e são enviados quando ela voltar. |
| 24 | agência de volta: o retry periódico sincroniza sozinho (191,01) | OK | R$ 191,01 |
| 25 | app reaberto (reload): continua logado e a pendência continua guardada (Hive/IndexedDB) | OK | Sincronizar agora 1 operação pendente Serão enviadas sozinhas quando a conexão com a agência voltar. |
| 26 | "Sincronizar agora" com a agência parada diz o que aconteceu | OK | 1 operação continua na fila: a agência não respondeu. |
| 27 | e sincroniza sozinha depois de reabrir (193,01) | OK |  |
| 28 | saldo 193,01 depois do reload + sync | OK | R$ 193,01 |
| 29 | nenhum erro de JavaScript/Flutter inesperado | OK |  |
| 30 | conciliação no backend (principal): conta 0 = 100+25 (offline) +10-5 (encadeadas) +10+50 (conflito reaplicado + 50 por fora) +0,01 (por fora) +1 (agência parada) +2 (reload); o depósito descartado (7) não entrou = 193.01 | OK | 193.01 |
| 31 | conta 0 aberta com conexão (fica no cache local): R$ 100,00 | OK |  |
| 32 | token expirado na sincronização: volta ao login dizendo que a pendência continua guardada (não refazer) | OK | Sessão expirada. Faça login novamente. Sua operação pendente continua guardada neste aparelho e será enviada sozinha depois que você entrar. Não precisa refazer. |
| 33 | depois do login a pendência guardada sincroniza sozinha | OK |  |
| 34 | saldo 103,00 (o depósito de 3 feito antes do token expirar entrou uma vez) | OK | R$ 103,00 |
| 35 | nenhum erro de JavaScript/Flutter inesperado | OK |  |
| 36 | conciliação no backend (token): conta 0 = 100 + 3 (feito antes do token expirar, enviado depois do login) = 103.0 | OK | 103.0 |

## Observações e medições

- Cluster 'principal' (token normal):
- Sincronização automática: 0,2 s entre reconectar e a pendência sumir (a medição vale para o Flutter web no Chromium). app-sincronizacao.png junta os prints reais app-sincronizacao-1-antes.png e -2-depois.png lado a lado.
- Cluster 'token' (token de usuário de 1 minuto):
- Prints da execução em docs/sprint3/e2e/prints (Flutter web no Chromium; não são do Android).
