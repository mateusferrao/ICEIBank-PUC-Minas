# E2E da Fase 4: app Flutter offline-first (web) com as agências reais

Execução real em 10/11/2026 13:16:26 até 13:18:10 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 26/26 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | conta 0 aberta com conexão (fica no cache local): R$ 100,00 | OK |  |
| 2 | modo avião: o depósito de 25 não dá erro e aparece como pendente | OK | Cancelar Depósito de R$ 25,00 · pendente de sincronização |
| 3 | UI otimista: saldo provisório R$ 125,00 na hora, com o aviso de pendente | OK | Saldo provisório: R$ 125,00 (com 1 operação(ões) pendente(s) de sincronização) |
| 4 | o saldo conhecido continua R$ 100,00 até sincronizar | OK |  |
| 5 | lista mostra o aviso "Sem conexão" e o saldo provisório | OK | 0 Conta 0 Agência 0 · vetor [7, 4, 3] · 1 pendente(s) R$ 125,00 provisório |
| 6 | transferência sem conexão não vai para a fila: mostra que precisa da agência no ar | OK | Sem conexão: transferência precisa da agência no ar (não vai para a fila). |
| 7 | rede de volta: sincroniza sozinho, sem tocar em nada (pendência some) | OK | 0.2s |
| 8 | saldo real agora R$ 125,00 | OK | R$ 125,00 |
| 9 | duas pendências na fila, saldo provisório 125 + 10 - 5 = 130,00 | OK | Saldo provisório: R$ 130,00 (com 2 operação(ões) pendente(s) de sincronização) |
| 10 | saque offline acima do saldo provisório é bloqueado | OK | Saldo insuficiente considerando as operações pendentes (saldo provisório R$ 130,00). |
| 11 | as duas sincronizam em ordem, sem conflito (o vetor de uma vai para a outra): saldo 130,00 | OK | R$ 130,00 |
| 12 | conflito (409) visível: a pendência fica "em conflito: não aplicada" | OK | Saldo real agora: R$ 180,00 · sua operação: depósito de R$ 10,00. Reaplicar aplica sobre o saldo real.ReaplicarDescartar Depósito de R$ 10,00 · em conflito: não aplicada Conflito: a conta 0 mudou enquanto o app estava sem conexão. A operação não foi aplicada. |
| 13 | mostra o estado real da conta: "Saldo real agora: R$ 180,00 · sua operação: depósito de R$ 10,00" | OK | Saldo real agora: R$ 180,00 · sua operação: depósito de R$ 10,00. Reaplicar aplica sobre o saldo real. |
| 14 | o saldo da tela passou a ser o real (180,00) | OK |  |
| 15 | Reaplicar: aplica sobre o saldo real -> 190,00 | OK | R$ 190,00 |
| 16 | Descartar: remove sem aplicar (saldo 190,01, o 7 não entrou) | OK | R$ 190,01 |
| 17 | agência 0 parada (rede ligada): o depósito vai para a fila em vez de falhar | OK | Cancelar Depósito de R$ 1,00 · pendente de sincronização |
| 18 | agência de volta: o retry periódico sincroniza sozinho (191,01) | OK | R$ 191,01 |
| 19 | app reaberto (reload): continua logado e a pendência continua guardada (Hive/IndexedDB) | OK | Sincronizar agora 1 operação(ões) pendente(s) Serão enviadas sozinhas quando a conexão voltar. |
| 20 | e sincroniza sozinha depois de reabrir (193,01) | OK |  |
| 21 | saldo 193,01 depois do reload + sync | OK | R$ 193,01 |
| 22 | token expirado na sincronização: volta ao login com "Sessão expirada" | OK | Sessão expirada: a última operação não foi feita. Faça login novamente. |
| 23 | depois do login a pendência guardada sincroniza sozinha | OK |  |
| 24 | saldo 196,01 (o depósito de 3 feito antes do token expirar entrou uma vez) | OK | R$ 196,01 |
| 25 | nenhum erro de JavaScript/Flutter inesperado | OK |  |
| 26 | conciliação no backend: conta 0 = 100+25 (offline) +10-5 (encadeadas) +10+50 (conflito reaplicado + 50 por fora) +0,01 (por fora) +1 (agência parada) +2 (reload) +3 (token expirado) = 196.01; o depósito descartado (7) não entrou | OK | 196.01 |

## Observações e medições

- Sincronização automática: 0.3s entre reconectar e a pendência sumir.
- Esperando o token de 1 minuto expirar com uma pendência na fila...
- Prints da execução em docs/sprint3/e2e/prints (Flutter web no Chromium; não são do Android).
