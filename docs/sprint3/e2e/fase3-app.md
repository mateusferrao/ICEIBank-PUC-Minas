# E2E da Fase 3: app Flutter (web) com as agências reais

Execução real em 10/11/2026 12:42:48 até 12:44:27 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 26/26 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | login com senha errada mostra o erro na tela | OK | Usuário ou senha inválidos. |
| 2 | login válido abre a tela principal (JWT guardado) | OK |  |
| 3 | topo mostra a líder atual sem a pessoa tocar em nada | OK | Líder: Ag 2 |
| 4 | painel: líder atual = Agência 2 e as 3 agências dizem 2 | OK | Agência 0 diz que a líder é a 2 (época 2) \| Agência 1 diz que a líder é a 2 (época 2) \| Agência 2 diz que a líder é a 2 (época 2) |
| 5 | painel mostra a fonte e o horário da informação | OK | Fonte: Agência 0 às 15:42:57 |
| 6 | criar conta 0 (agência 0, saldo 100) | OK | Conta 0 criada na agência 0 (saldo R$ 100,00). |
| 7 | criar conta 3 (também agência 0) | OK | Conta 3 criada na agência 0 (saldo R$ 0,00). |
| 8 | criar conta que já existe mostra "Conta já existe." | OK | Conta já existe. |
| 9 | lista mostra as contas 0 e 3 | OK |  |
| 10 | consulta de saldo: conta 0 = R$ 100,00 | OK | R$ 100,00 |
| 11 | a tela da conta mostra o vetor da conta | OK | Agência 0 · vetor da conta [6, 2, 4] |
| 12 | depósito de 25 -> saldo 125,00 | OK | Depósito de R$ 25,00 ok. Novo saldo da conta 0: R$ 125,00. |
| 13 | saque acima do saldo mostra "Saldo insuficiente." na tela | OK | Saldo insuficiente. |
| 14 | valor inválido é recusado na tela antes de chamar a agência | OK | Informe um valor maior que zero. |
| 15 | transferência local 0 -> 3 mostra "mesma agência" | OK | Transferência concluída (mesma agência). |
| 16 | saldo da origem atualiza sozinho: 105,00 | OK | R$ 105,00 |
| 17 | transferência entre agências 0 -> 1 mostra entrega assíncrona pelo RabbitMQ | OK | Transferência publicada para a agência de destino (entrega assíncrona). (o crédito na agência 1 chega pelo RabbitMQ) |
| 18 | transferência para conta inexistente mostra "Conta de destino não encontrada." | OK | Conta de destino não encontrada. |
| 19 | lista atualizada: conta 0 = 100,00 e conta 3 = 20,00 | OK | 0 Conta 0 Agência 0 · vetor [11, 2, 4] R$ 100,00 \| 0 Conta 3 Agência 0 · vetor [10, 2, 4] R$ 20,00 |
| 20 | derrubar a líder 2 com o app aberto: o painel troca sozinho para a Agência 1 | OK | em 3.5s, sem tocar na tela |
| 21 | painel mostra a agência 2 sem resposta | OK | Agência 2 sem resposta |
| 22 | religando a 2, o painel volta sozinho para a Agência 2 | OK |  |
| 23 | agência 1 fora do ar: a lista avisa que está parcial | OK | Lista parcial: agência(s) 1 não responderam. |
| 24 | token expirado: o app volta ao login com "Sessão expirada" | OK | Sessão expirada. Faça login novamente. |
| 25 | nenhum erro de JavaScript na página | OK |  |
| 26 | conciliação no backend: conta 0 = 100+25-20-5 = 100; conta 3 = 20; conta 1 (bruno) = 5 | OK | {0: 100.0, 3: 20.0, 1: 5.0} |

## Observações e medições

- Durante a troca o painel chegou a mostrar o aviso de transição (líder não responde / eleição).
- Failover visto pelo app: 3.5s entre derrubar a líder e o painel mostrar a Agência 1 (polling de 3 s).
- Esperando o token de 1 minuto expirar (TOKEN_USUARIO_MINUTOS=1 só neste teste)...
- Prints da execução em docs/sprint3/e2e/prints (Flutter web no Chromium; não são do Android).
