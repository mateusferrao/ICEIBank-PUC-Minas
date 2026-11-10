# E2E do frontend web (navegador real)

Execução real em 10/11/2026 11:45:20 até 11:45:28 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 15/15 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | preflight CORS da API aceita a origem do frontend | OK | HTTP 200 |
| 2 | login com senha errada mostra o erro na tela | OK | Usuário ou senha inválidos. |
| 3 | login válido abre o app e mostra o usuário | OK |  |
| 4 | criar conta 6 (agência 0) pelo frontend | OK | Conta 6 criada (saldo R$ 100,00). |
| 5 | consultar saldo da conta 6 = R$ 100,00 | OK | Conta 6 (dono: ana), saldo: R$ 100,00 |
| 6 | depósito de 25,50 -> saldo 125,50 | OK | Depósito ok. Novo saldo da conta 6: R$ 125,50. |
| 7 | saque de 10 -> saldo 115,50 | OK | Saque ok. Novo saldo da conta 6: R$ 115,50. |
| 8 | saque acima do saldo mostra "Saldo insuficiente." na tela | OK | Saldo insuficiente. |
| 9 | conta de outra agência pela porta de entrada 0 -> "não encontrada" visível | OK | Conta não encontrada nesta agência. |
| 10 | transferência local 6->9 mostra "mesma agência" | OK | Transferência concluída (mesma agência). |
| 11 | transferência entre agências 6->1 mostra "entrega assíncrona" | OK | Transferência publicada para a agência de destino (entrega assíncrona). |
| 12 | extrato da conta 6 lista os eventos com vetor | OK | 7 linhas |
| 13 | painel das agências mostra as 3 agências com vetor | OK | Agência 0Vetor: [14, 4, 3]Contas: 2Agência 1Vetor: [14, 7, 3]Contas: 1Agência 2Vetor: [0, 0, 3]Contas: 0 |
| 14 | token inválido -> volta ao login com "Sessão expirada ou inválida" | OK | Sessão expirada ou inválida. Faça login novamente. |
| 15 | nenhum erro de JavaScript na página | OK |  |
