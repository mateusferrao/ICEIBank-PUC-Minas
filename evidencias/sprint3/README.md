# Evidências - Sprint 3

Os prints desta pasta são **capturas reais** do sistema rodando: as 3 agências, o
RabbitMQ e o app. Nenhuma tela foi montada nem editada. Cada print é a tela inteira
de uma vez, com o `Get-Date` visível num terminal.

**Onde foram gerados.** No container Linux de validação (Ubuntu, X virtual Xvfb de
1920x1080, PowerShell 7, RabbitMQ local), em 10/11/2026, no fuso America/Sao_Paulo.
Logo, **não são do Windows nem do emulador Android**:
- nos prints de terminal, o terminal é um xterm com o PowerShell 7 no Linux, não o
  Windows Terminal;
- nos prints do app, o app é o mesmo código Flutter compilado para **web** e aberto no
  Chromium (o `localhost:5600` aparece na barra de endereço);
- o "modo avião" é a rede do navegador desligada (`setOffline` do Playwright). O
  terminal da direita continua mostrando as agências no ar, porque só o app ficou sem
  rede.

O roteiro (seção 4) pede o app num emulador Android ou num celular. Por isso, os prints
`app-*.png` e `funcionalidade-adicional.png` precisam ser refeitos no emulador, com o
checklist de `docs/sprint3/ANDROID-SMOKE.md` (itens 11, 12, 17, 18 e 23). Os de terminal
podem ser refeitos no Windows com `agencia\demo-sprint3.ps1`, que para em cada print.

## Como foram gerados

Um comando só, dentro de `agencia/`:

```
.venv/bin/python ../e2e/gravar_evidencias.py
```

Ele grava o vídeo (`video-sprint3.mp4`, veja `VIDEO.md`) e, na mesma sessão:
1. roda `agencia/demo-sprint3.ps1 -CapturarPrints` num terminal à esquerda, com as 3
   agências em janelas à direita (os 5 prints de terminal);
2. abre o app no Chromium à esquerda e um terminal com `Get-Date` e o `GET
   /bully/lider` das 3 agências à direita, atualizado a cada segundo (os 5 prints do
   app).

## Os prints

| Arquivo | Roteiro | O que mostra |
|---|---|---|
| `eleicao-inicial.png` | 4.2, 5.4 | As 3 agências sobem e convergem para a líder 2 (o `Invoke-RestMethod .../bully/lider` nas 3, época igual) e os logs de eleição nas janelas da direita |
| `failover.png` | 4.2, 6.3 | A agência 2 é derrubada. Em menos de 1 s (o tempo aparece no print), a 0 e a 1 dizem que a líder é a 1, e a 2 está "sem resposta". Os logs mostram `LIDER_NAO_RESPONDEU`, a eleição e `TORNOU_LIDER` |
| `historico-lideranca.png` | 4.2, 7.2 | A saída do `historico_lideranca.py`: os eventos em ordem, a linha do tempo de líderes (com a queda e a renúncia) e o resumo |
| `conflito-sincronizacao.png` | 4.2, 9.5 | Os comandos da tarefa 9.5 no PowerShell: conta 30, depósito direto, `/sincronizar` com o vetor antigo → **HTTP 409** com `relacao ANTES`, `vetorConhecido` × `vetorAtual` e o `contaAtual`; depois, a nova sincronização com o vetor atual dá certo |
| `app-lider-atual.png` | 4.2, 8.2 | O painel de liderança do app: Agência 2, época, fonte e a visão de cada agência. O terminal confirma o mesmo pelo `/bully/lider` |
| `app-failover.png` | 4.2, 8.2 | Depois de derrubar a agência 2 com o app aberto, o painel troca sozinho para a Agência 1 ("Troca vista às ...: da Agência 2 para a Agência 1"). O terminal mostra a 2 fora do ar |
| `app-offline.png` | 4.2, 10.2 | Sem rede, o depósito de R$ 25,00 vira **pendente** (cartão laranja). O saldo confirmado fica em R$ 100,00 e o saldo provisório vai a R$ 125,00, com "Sem conexão: último saldo conhecido" |
| `app-sincronizacao.png` | 4.2, 10.2 | A rede volta e, sem nenhum toque, a pendência é enviada: o saldo confirmado passa a R$ 125,00 e aparece "Depósito de R$ 25,00 sincronizado às ..." |
| `funcionalidade-adicional.png` | 2.1 | Renúncia da líder pelo app (usuário operador): a 2 renunciou, a 1 assumiu (época nova), e a 2 aparece "renunciou: recusa a liderança por mais 12 s". O terminal mostra o mesmo nas 3 agências |
| `funcionalidade-adicional-terminal.png` | 2.1 | A mesma renúncia pelo PowerShell: `POST /bully/renunciar` com o token do operador, a resposta e o `/bully/lider` das 3 agências |

Outras telas do app, como antes/depois lado a lado, conflito (409) visível no app e o
cooldown da renúncia, estão em `docs/sprint3/e2e/prints/`. Elas foram geradas pelos
testes de ponta a ponta, sem terminal.
