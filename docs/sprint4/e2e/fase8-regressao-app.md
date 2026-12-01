# E2E da Fase 3: app Flutter (web) com as agências reais

Execução real em 01/12/2026 10:40:29 até 10:42:36 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 32/32 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | login com senha errada mostra o erro na tela | OK | Usuário ou senha inválidos. |
| 2 | login válido abre a tela principal (JWT guardado) | OK |  |
| 3 | topo mostra a líder atual sem a pessoa tocar em nada | OK | Líder atual: Agência 2 Líder: Ag 2 |
| 4 | painel: líder atual = Agência 2 e as 3 agências dizem 2 | OK | Agência 0 diz que a líder é a 2 (época 3) \| Agência 1 diz que a líder é a 2 (época 3) \| Agência 2 diz que a líder é a 2 (época 3) |
| 5 | painel mostra a fonte e o horário da informação | OK | Fonte: Agência 0 às 10:40:40 · consulta automática nº 1 |
| 6 | o painel consulta sozinho: o contador de consultas automáticas sobe sem tocar na tela | OK | consulta nº 1 -> nº 3 em 6,5 s |
| 7 | criar conta 0 (agência 0, saldo 100) | OK | Conta 0 criada na agência 0 (saldo R$ 100,00). |
| 8 | criar conta 3 (também agência 0) | OK | Conta 3 criada na agência 0 (saldo R$ 0,00). |
| 9 | criar conta que já existe mostra "Conta já existe." | OK | Conta já existe. |
| 10 | lista mostra as contas 0 e 3 | OK |  |
| 11 | consulta de saldo: conta 0 = R$ 100,00 | OK | R$ 100,00 |
| 12 | a tela da conta mostra o vetor da conta | OK | Agência 0 · vetor da conta [7, 4, 3] · atualizado às 10:40:48 |
| 13 | depósito de 25 -> saldo 125,00 | OK | Depósito de R$ 25,00 ok. Novo saldo da conta 0: R$ 125,00. |
| 14 | saque acima do saldo mostra "Saldo insuficiente." na tela | OK | Saldo insuficiente. |
| 15 | valor zero é recusado na tela antes de chamar a agência | OK | Informe um valor maior que zero. |
| 16 | "NaN" é recusado com mensagem e a tela não trava | OK | Valor inválido: use números e no máximo 2 casas decimais (ex.: 25,50). |
| 17 | transferência local 0 -> 3 (com confirmação) conclui pelo 2PC e mostra o txId | OK | Transferência concluída (2PC: débito e crédito confirmados). (txId e29f027b) |
| 18 | saldo da origem atualiza sozinho: 105,00 | OK | R$ 105,00 |
| 19 | transferência entre agências 0 -> 1 conclui pelo 2PC (Sprint 4: sem RabbitMQ) | OK | Transferência concluída (2PC: débito e crédito confirmados). (txId 9553e6ea) |
| 20 | transferência para conta inexistente: o 2PC aborta e mostra "Conta de destino 99 não encontrada." | OK | Transferência não realizada: Conta de destino 99 não encontrada. |
| 21 | agência 0 parada: o depósito sem resposta vai para a fila (a mesma chave), sem pedir para repetir | OK | Depósito de R$ 10,00 guardado como pendente (a agência 0 não respondeu). Saldo provisório: R$ 110,00. Será enviado sozinho, sem você precisar fazer nada. |
| 22 | a agência volta e a fila reenvia com a mesma chave: aplica uma vez só, saldo 100 + 10 = 110,00 | OK | R$ 110,00 |
| 23 | lista atualizada: conta 0 = 110,00 e conta 3 = 20,00 | OK | 0 Conta 0 Agência 0 · vetor [29, 10, 33] R$ 110,00 \| 0 Conta 3 Agência 0 · vetor [16, 4, 10] R$ 20,00 |
| 24 | derrubar a líder 2 com o app aberto: o painel troca sozinho para a Agência 1 | OK | em 4.2s, sem tocar na tela |
| 25 | painel mostra a agência 2 sem resposta | OK | Agência 2 sem resposta |
| 26 | o painel mostra a troca "da Agência 2 para a Agência 1" | OK | Troca vista às 10:41:10: da Agência 2 para a Agência 1 |
| 27 | religando a 2, o painel volta sozinho para a Agência 2 | OK |  |
| 28 | agência 1 fora do ar: a lista avisa que está parcial | OK | A agência 1 não respondeu: as contas de lá mostram o último dado guardado, e depósitos e saques nelas ficam pendentes. |
| 29 | bruno entra depois da ana (com a agência 0 fora): não aparece nenhuma conta da ana, só a dele | OK | ok |
| 30 | token expirado: o app volta ao login com "Sessão expirada" | OK | Sessão expirada. Faça login novamente. A última operação não foi feita. |
| 31 | nenhum erro de JavaScript/Flutter inesperado na página | OK |  |
| 32 | conciliação no backend: conta 0 = 100+25-20-5+10 (uma vez só) = 110; conta 3 = 20; conta 1 (bruno) = 5 | OK | {0: 110.0, 3: 20.0, 1: 5.0} |

## Observações e medições

- Durante a troca o painel chegou a mostrar o aviso de transição (líder não responde / eleição).
- Failover visto pelo app: 4.2s entre derrubar a líder e o painel mostrar a Agência 1 (polling de 3 s).
- Esperando o token de 1 minuto expirar (TOKEN_USUARIO_MINUTOS=1 só neste teste)...
- Prints da execução em docs/sprint3/e2e/prints (Flutter web no Chromium; não são do Android).
