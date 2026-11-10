# E2E da Fase 5: renúncia da líder (funcionalidade adicional)

Execução real em 10/11/2026 14:35:56 até 14:37:41 (America/Sao_Paulo), no container Linux de validação. Ambiente: docs/sprint3/AMBIENTE.md.

**Resultado: 27/27 verificações OK.**

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | POST /bully/renunciar (operador) na líder 2 → 200 e a 2 passa a recusar a liderança | OK |  em 15 s a agênci                          a 2 volta a ser candidata. recusaSegundos         : 15 candidatas             : {0, 1} idAgencia              : 2 liderAtual             :  epoca                  : 3 emEleicao              : False recusandoLideranca     : True recusaRestanteSegundos : 15   |
| 2 | a Agência 1 assume nas 3 agências em 1.0 s (pelo heartbeat de 3 s) | OK | [{"idAgencia": 0, "liderAtual": 1, "epoca": 4, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null}, {"idAgencia": 1, "liderAtual": 1, "epoca": 4, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null}, {"idAgencia": 2, "liderAtual": 1, "epoca": 4, "emEleicao": false, "recusandoLideranca": true, "recusaRestanteSegundos": 13.8}] |
| 3 | época sobe para 4, igual nas 3 | OK |  |
| 4 | a Agência 2 continua no ar, aceitou a 1 (ID menor) e mostra o tempo que falta | OK | {"idAgencia": 2, "liderAtual": 1, "epoca": 4, "emEleicao": false, "recusandoLideranca": true, "recusaRestanteSegundos": 13.7} |
| 5 | durante a renúncia, criar conta e depositar funcionam normalmente (a líder não coordena o banco) | OK | 201 200 {"id":0,"nomeAluno":"Ana","saldo":105.0,"vetorAtual":[12,10,3],"dono":"ana"} |
| 6 | no fim do prazo a Agência 2 retoma sozinha (15.1 s depois do pedido), época 5 nas 3 | OK | [{"idAgencia": 0, "liderAtual": 2, "epoca": 5, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null}, {"idAgencia": 1, "liderAtual": 2, "epoca": 5, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null}, {"idAgencia": 2, "liderAtual": 2, "epoca": 5, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null}] |
| 7 | sem token → 401 | OK | {"detail":"Token ausente."} |
| 8 | cliente (ana) → 403 "Só um operador pode pedir a renúncia da líder." | OK | HTTP 403 Só um operador pode pedir a renúncia da líder.  |
| 9 | operador na Agência 0 (não é a líder) → 409 dizendo quem é a líder | OK | {"detail":"A agência 0 não é a líder agora (líder: 2). Peça a renúncia à agência líder.","idAgencia":0,"liderAtual":2,"epoca":5,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null} |
| 10 | operador na 2 logo depois de ela retomar → 429 com Retry-After (cooldown) | OK | 429 {"detail":"A agência 2 renunciou há pouco. Tente de novo em 29 s.","idAgencia":2,"liderAtual":2,"epoca":5,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null} Retry-After=29 |
| 11 | o 429 não mexeu na liderança | OK |  |
| 12 | App: a ana (cliente) não vê o botão de renúncia | OK |  |
| 13 | App: operador: o painel mostra a Agência 2 e o botão "Pedir renúncia da Agência 2" | OK | Pedir renúncia da Agência 2 |
| 14 | App: a agência 2 aceita: mensagem de renúncia na tela | OK | A agência 2 renunciou à liderança da época 5. As outras elegem a nova líder pelo heartbeat; em 15 s a agência 2 volta a ser candidata. |
| 15 | App: o painel troca sozinho para a Agência 1 (em 3,2 s) | OK | Agência 1 |
| 16 | App: época de liderança sobe para 6 | OK | Época de liderança 6 |
| 17 | App: a visão da Agência 2 diz que ela renunciou e por quanto tempo recusa | OK | Agência 2 diz que a líder é a 1 (época 6) · renunciou: recusa a liderança por mais 12 s |
| 18 | App: o status explica: a Agência 2 renunciou e volta a ser candidata | OK | Liderança estável · a Agência 2 renunciou e volta a ser candidata em 12 s. |
| 19 | App: a troca aparece: "da Agência 2 para a Agência 1" | OK | Troca vista às 14:36:57: da Agência 2 para a Agência 1 |
| 20 | App: no fim do prazo a Agência 2 retoma sozinha (15,3 s depois do pedido) | OK | Agência 2 |
| 21 | App: época 7, igual nas 3 agências | OK | Agência 0 diz que a líder é a 2 (época 7) \| Agência 1 diz que a líder é a 2 (época 7) \| Agência 2 diz que a líder é a 2 (época 7) |
| 22 | App: pedir de novo logo depois: o app mostra a recusa do cooldown (429) | OK | A agência 2 renunciou há pouco. Tente de novo em 30 s. |
| 23 | App: o 429 não mexe na liderança | OK |  |
| 24 | App: nenhum erro de JavaScript/Flutter inesperado | OK |  |
| 25 | backend depois do app: Agência 2 líder na época 7 nas 3 | OK | [{"idAgencia": 0, "liderAtual": 2, "epoca": 7, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null}, {"idAgencia": 1, "liderAtual": 2, "epoca": 7, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null}, {"idAgencia": 2, "liderAtual": 2, "epoca": 7, "emEleicao": false, "recusandoLideranca": false, "recusaRestanteSegundos": null}] |
| 26 | só a 2 no ar → 409 (a renúncia deixaria o sistema sem líder) e nada muda | OK | {"detail":"Nenhuma outra agência no ar pode assumir: a renúncia deixaria o sistema sem líder. Pedido recusado.","idAgencia":2,"liderAtual":2,"epoca":7,"emEleicao":false,"recusandoLideranca":false,"recusaRestanteSegundos":null} |
| 27 | historico_lideranca.py mostra as duas renúncias da Agência 2 na linha do tempo | OK | 4.251  Agência 1 é a líder, época 4   14:36:18.445  Agência 2 é a líder, época 5   14:36:54.323  renúncia: Agência 2 deixou a liderança da época 5 (pedido de operador, recusa por 15.0 s)   14:36:55.311  Agência 1 é a líder, época 6   14:37:09.324  Agência 2 é a líder, época 7 Total: 9 eleições iniciadas, 7 TORNOU_LIDER, 6 troca(s) de agência líder, 0 quedas detectadas pelo heartbeat, 2 renúncia(s) |

## Observações e medições

- Subida: Agência 2 líder na época 3. Prazo da renúncia: 15 s; intervalo mínimo entre renúncias da mesma agência: 30 s depois do fim (valores padrão do config).
- Medição (pwsh): a 1 assumiu 1.0 s depois do pedido; a 2 retomou 15.1 s depois (prazo de 15 s + a eleição dela).
- Esperando 30 s (fim do cooldown) para o pedido pelo app...
- App: a Agência 1 apareceu 3,2 s depois de confirmar a renúncia; a 2 voltou 15,3 s depois.
- Cooldown ainda ativo na 2 (429); esperando 29 s para o caso do 409.
- Prints em docs/sprint3/e2e/prints: funcionalidade-adicional.png e -cooldown.png (Flutter web no Chromium; não são do Android).

## PowerShell: o operador pede a renúncia da Agência 2

```

Tuesday, 10 November 2026 14:36:03


mensagem               : A agência 2 renunciou à liderança da época 3. As outra
                         s elegem a nova líder pelo heartbeat; em 15 s a agênci
                         a 2 volta a ser candidata.
recusaSegundos         : 15
candidatas             : {0, 1}
idAgencia              : 2
liderAtual             : 
epoca                  : 3
emEleicao              : False
recusandoLideranca     : True
recusaRestanteSegundos : 15
```

## PowerShell: a ana (cliente) tenta pedir a renúncia

```
HTTP 403
Só um operador pode pedir a renúncia da líder.
```

## historico_lideranca.py (linha do tempo e resumo)

```
  14:36:01.237  Agência 0 é a líder, época 1
  14:36:02.077  Agência 1 é a líder, época 2
  14:36:02.788  Agência 2 é a líder, época 3
  14:36:03.444  renúncia: Agência 2 deixou a liderança da época 3 (pedido de operador, recusa por 15.0 s)
  14:36:04.251  Agência 1 é a líder, época 4
  14:36:18.445  Agência 2 é a líder, época 5
  14:36:54.323  renúncia: Agência 2 deixou a liderança da época 5 (pedido de operador, recusa por 15.0 s)
  14:36:55.311  Agência 1 é a líder, época 6
  14:37:09.324  Agência 2 é a líder, época 7
Total: 9 eleições iniciadas, 7 TORNOU_LIDER, 6 troca(s) de agência líder, 0 quedas detectadas pelo heartbeat, 2 renúncia(s)
```
