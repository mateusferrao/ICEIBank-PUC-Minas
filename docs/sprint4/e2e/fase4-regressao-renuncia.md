# E2E da Fase 5: renúncia da líder (funcionalidade adicional)

Execução real em 30/11/2026 22:29:26 até 22:32:06 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 33/33 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | POST /bully/renunciar (operador) na líder 2 → 200 e a 2 passa a recusar a liderança | OK | 15 s a Agência 2 volta a ser candidata. recusaSegundos         : 15 candidatas             : {0, 1} idAgencia              : 2 liderAtual             :  epoca                  : 2 emEleicao              : False recusandoLideranca     : True recusaRestanteSegundos : 15 prazoRenunciaSegundos  : 15     |
| 2 | a Agência 1 assume nas 3 agências em 1.2 s (pelo heartbeat de 3 s) | OK | [{"idAgencia": 0, "liderAtual": 1, "epoca": 3, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null, "prazoRenunciaSegundos": 15.0}, {"idAgencia": 1, "liderAtual": 1, "epoca": 3, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null, "prazoRenunciaSegundos": 15.0}, {"idAgencia": 2, "liderAtual": 1, "epoca": 3, "emEleicao": false, "recusandoLideranca": true, "recusaRestanteSegundos": 13.7, "prazoRenunciaSegundos": 15.0}] |
| 3 | época sobe para 3, igual nas 3 | OK |  |
| 4 | a Agência 2 continua no ar, aceitou a 1 (ID menor) e mostra o tempo que falta | OK | {"idAgencia": 2, "liderAtual": 1, "epoca": 3, "emEleicao": false, "recusandoLideranca": true, "recusaRestanteSegundos": 13.5, "prazoRenunciaSegundos": 15.0} |
| 5 | durante a renúncia, criar conta e depositar funcionam normalmente (a líder não coordena o banco) | OK | 201 200 {"id":0,"nomeAluno":"Ana","saldo":105.0,"reservado":0.0,"disponivel":105.0,"vetorAtual":[10,11,3],"dono":"ana"} |
| 6 | no fim do prazo a Agência 2 retoma sozinha (15.3 s depois do pedido), época 4 nas 3 | OK | [{"idAgencia": 0, "liderAtual": 2, "epoca": 4, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null, "prazoRenunciaSegundos": 15.0}, {"idAgencia": 1, "liderAtual": 2, "epoca": 4, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null, "prazoRenunciaSegundos": 15.0}, {"idAgencia": 2, "liderAtual": 2, "epoca": 4, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null, "prazoRenunciaSegundos": 15.0}] |
| 7 | sem token → 401 | OK | {"detail":"Token ausente."} |
| 8 | cliente (ana) → 403 "Só um operador pode pedir a renúncia da líder." | OK | HTTP 403 Só um operador pode pedir a renúncia da líder.  |
| 9 | operador na Agência 0 (não é a líder) → 409 dizendo quem é a líder | OK | {"detail":"A agência 0 não é a líder agora (líder: 2). Peça a renúncia à agência líder.","idAgencia":0,"liderAtual":2,"epoca":4,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null,"prazoRenunciaSegundos":15.0} |
| 10 | operador na 2 logo depois de ela retomar → 429 com Retry-After (cooldown) | OK | 429 {"detail":"A agência 2 renunciou há pouco. Tente de novo em 29 s.","idAgencia":2,"liderAtual":2,"epoca":4,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null,"prazoRenunciaSegundos":15.0} Retry-After=29 |
| 11 | o 429 não mexeu na liderança | OK |  |
| 12 | App: a ana (cliente) não vê o botão de renúncia | OK |  |
| 13 | App: operador: o painel mostra a Agência 2 e o botão "Pedir renúncia da Agência 2" | OK | Pedir renúncia da Agência 2 |
| 14 | App: o diálogo diz o prazo real da renúncia (15 s) e que o banco não para | OK |  |
| 15 | App: a agência 2 aceita: mensagem de renúncia na tela | OK | Pedido aceito às 22:30:33. A Agência 2 renunciou à liderança da época 4. As outras elegem a nova líder pelo heartbeat; em 15 s a Agência 2 volta a ser candidata. |
| 16 | App: o painel troca sozinho para a Agência 1 (em 3,3 s) | OK | Agência 1 |
| 17 | App: época de liderança sobe para 5 | OK | Época de liderança 5 |
| 18 | App: a visão da Agência 2 diz que ela renunciou e por quanto tempo recusa | OK | Agência 2 diz que a líder é a 1 (época 5) · renunciou: recusa a liderança por mais 12 s |
| 19 | App: o status explica: a Agência 2 renunciou e volta a ser candidata | OK | Liderança estável (Agência 2 em renúncia por mais 12 s). |
| 20 | App: a troca aparece: "da Agência 2 para a Agência 1" | OK | Troca vista às 22:30:36: da Agência 2 para a Agência 1 |
| 21 | App: no fim do prazo a Agência 2 retoma sozinha (15,3 s depois do pedido) | OK | Agência 2 |
| 22 | App: época 6, igual nas 3 agências | OK | Agência 0 diz que a líder é a 2 (época 6) \| Agência 1 diz que a líder é a 2 (época 6) \| Agência 2 diz que a líder é a 2 (época 6) |
| 23 | App: o aviso de sucesso sai da tela quando a Agência 2 retoma (não fica dizendo "em 15 s") | OK |  |
| 24 | App: pedir de novo logo depois: o app mostra a recusa do cooldown (429) | OK | A agência 2 renunciou há pouco. Tente de novo em 29 s. |
| 25 | App: o 429 não mexe na liderança | OK |  |
| 26 | App: nenhum erro de JavaScript/Flutter inesperado | OK |  |
| 27 | backend depois do app: Agência 2 líder na época 6 nas 3 | OK | [{"idAgencia": 0, "liderAtual": 2, "epoca": 6, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null, "prazoRenunciaSegundos": 15.0}, {"idAgencia": 1, "liderAtual": 2, "epoca": 6, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null, "prazoRenunciaSegundos": 15.0}, {"idAgencia": 2, "liderAtual": 2, "epoca": 6, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null, "prazoRenunciaSegundos": 15.0}] |
| 28 | nova renúncia da 2 (depois do cooldown) → 200 | OK | {"mensagem":"A Agência 2 renunciou à liderança da época 6. As outras elegem a nova líder pelo heartbeat; em 15 s a Agência 2 volta a ser candidata.","recusaSegundos":15.0,"candidatas":[0,1],"idAgencia |
| 29 | a 2 reinicia no meio da renúncia e continua recusando (lido do log): a 1 segue líder | OK | {"idAgencia": 2, "liderAtual": null, "epoca": 0, "emEleicao": false, "recusandoLideranca": true, "recusaRestanteSegundos": 11.2, "prazoRenunciaSegundos": 15.0} |
| 30 | e retoma só no fim do prazo original de 15 s (15.2 s depois do pedido, com o reinício no meio) | OK | 15.2 s |
| 31 | o cooldown também sobreviveu ao reinício → 429 | OK | {"detail":"A agência 2 renunciou há pouco. Tente de novo em 30 s.","idAgencia":2,"liderAtual":2,"epoca":8,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null,"prazoRenunciaSegun |
| 32 | só a 2 no ar → 409 (a renúncia deixaria o sistema sem líder) e nada muda | OK | {"detail":"Nenhuma outra agência no ar pode assumir: a renúncia deixaria o sistema sem líder. Pedido recusado.","idAgencia":2,"liderAtual":2,"epoca":8,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null,"prazoRenunciaSegundos":15.0} |
| 33 | historico_lideranca.py mostra as três renúncias da Agência 2 (pwsh, app e a do reinício) na linha do tempo | OK | 34.686  Agência 1 é a líder, época 5   22:30:48.343  Agência 2 é a líder, época 6   22:31:19.744  renúncia: Agência 2 deixou a liderança da época 6 (pedido de operador, recusa por 15.0 s)   22:31:20.455  Agência 1 é a líder, época 7   22:31:34.828  Agência 2 é a líder, época 8 Total: 12 eleições iniciadas, 8 TORNOU_LIDER, 7 troca(s) de agência líder, 0 quedas detectadas pelo heartbeat, 3 renúncias |

## Observações e medições

- Subida: Agência 2 líder na época 2. Prazo da renúncia: 15 s; intervalo mínimo entre renúncias da mesma agência: 30 s depois do fim (valores padrão do config).
- Medição (pwsh): a 1 assumiu 1.2 s depois do pedido; a 2 retomou 15.3 s depois (prazo de 15 s + a eleição dela).
- Esperando 30 s (fim do cooldown) para o pedido pelo app...
- App: a Agência 1 apareceu 3,3 s depois de confirmar a renúncia; a 2 voltou 15,3 s depois. funcionalidade-adicional.png junta os 3 prints reais (-1-antes, -2-durante, -3-depois).
- Cooldown ainda ativo na 2 (429); esperando 30 s para o caso do 409.
- Prints em /tmp/claude-0/-home-user-ICEIBank-PUC-Minas/26b23998-4b1a-55d5-b0bd-3b9e0ea5a53e/scratchpad/prints-reg: funcionalidade-adicional.png e -cooldown.png (Flutter web no Chromium; não são do Android).

## PowerShell: o operador pede a renúncia da Agência 2

```

Monday, 30 November 2026 22:29:33

mensagem               : A Agência 2 renunciou à liderança da época 2. As outras elegem a nova líder pelo heartbeat; em 15 s a Agência 2 volta a ser candidata.
recusaSegundos         : 15
candidatas             : {0, 1}
idAgencia              : 2
liderAtual             : 
epoca                  : 2
emEleicao              : False
recusandoLideranca     : True
recusaRestanteSegundos : 15
prazoRenunciaSegundos  : 15
```

## PowerShell: a ana (cliente) tenta pedir a renúncia

```
HTTP 403
Só um operador pode pedir a renúncia da líder.
```

## historico_lideranca.py (linha do tempo e resumo)

```
  22:29:31.603  Agência 1 é a líder, época 1
  22:29:32.902  Agência 2 é a líder, época 2
  22:29:33.519  renúncia: Agência 2 deixou a liderança da época 2 (pedido de operador, recusa por 15.0 s)
  22:29:34.613  Agência 1 é a líder, época 3
  22:29:48.523  Agência 2 é a líder, época 4
  22:30:33.337  renúncia: Agência 2 deixou a liderança da época 4 (pedido de operador, recusa por 15.0 s)
  22:30:34.686  Agência 1 é a líder, época 5
  22:30:48.343  Agência 2 é a líder, época 6
  22:31:19.744  renúncia: Agência 2 deixou a liderança da época 6 (pedido de operador, recusa por 15.0 s)
  22:31:20.455  Agência 1 é a líder, época 7
  22:31:34.828  Agência 2 é a líder, época 8
Total: 12 eleições iniciadas, 8 TORNOU_LIDER, 7 troca(s) de agência líder, 0 quedas detectadas pelo heartbeat, 3 renúncias
```
