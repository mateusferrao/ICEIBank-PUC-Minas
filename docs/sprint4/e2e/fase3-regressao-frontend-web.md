# E2E do frontend web (navegador real)

Execução real em 30/11/2026 21:47:16 até 21:47:23 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 17/17 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | preflight CORS da API aceita a origem do frontend | OK | HTTP 200 |
| 2 | login com senha errada mostra o erro na tela | OK | Usuário ou senha inválidos. |
| 3 | login válido abre o app e mostra o usuário | OK |  |
| 4 | criar conta 6 (agência 0) pelo frontend | OK | Conta 6 criada (saldo R$ 100,00). |
| 5 | consultar saldo da conta 6 = R$ 100,00 | OK | Conta 6 (dono: ana), saldo: R$ 100,00 |
| 6 | depósito de 25,50 -> saldo 125,50 | OK | Depósito ok. Novo saldo da conta 6: R$ 125,50. |
| 7 | saque de 10 -> saldo 115,50 | OK | Saque ok. Novo saldo da conta 6: R$ 115,50. |
| 8 | saque de valor inválido (422) mostra mensagem legível, não "[object Object]" | OK | Dados inválidos (valor: Input should be less than or equal to 1000000000). |
| 9 | saque acima do saldo mostra "Saldo insuficiente." na tela | OK | Saldo insuficiente. |
| 10 | conta de outra agência pela porta de entrada 0 -> "não encontrada" visível | OK | Conta não encontrada nesta agência. |
| 11 | transferência local 6->9 conclui pelo 2PC e mostra o txId | OK | Transferência concluída (2PC: débito e crédito confirmados). (txId db31c38e) |
| 12 | transferência entre agências 6->1 conclui pelo 2PC (Sprint 4) | OK | Transferência concluída (2PC: débito e crédito confirmados). (txId db31c38e) |
| 13 | transferência acima do saldo: 422 ABORT mostra o motivo | OK | Transferência não realizada: Saldo insuficiente. |
| 14 | extrato da conta 6 lista os eventos com vetor | OK | 8 linhas |
| 15 | painel das agências mostra as 3 agências com vetor | OK | Agência 0Vetor: [23, 13, 32]Contas: 2Agência 1Vetor: [22, 15, 33]Contas: 1Agência 2Vetor: [22, 15, 36]Contas: 0 |
| 16 | token inválido -> volta ao login com "Sessão expirada ou inválida" | OK | Sessão expirada ou inválida. Faça login novamente. |
| 17 | nenhum erro de JavaScript na página | OK |  |
