# HISTORICO (Sprint 3): este script NAO funciona com o codigo atual. No Sprint 4
# o RabbitMQ saiu do sistema (transferencias passam pelo 2PC) e as agencias sobem
# com Docker. A demonstracao atual e o demo-sprint4.ps1. Para rodar este script como
# foi entregue, use o codigo do Sprint 3: git checkout a195975
#
# Demonstracao guiada do Sprint 3 (Bully, heartbeat, historico, sincronizacao
# offline e renuncia da lider) e geracao das evidencias de terminal.
#
# Como usar (a partir da pasta agencia/):
#   Windows:  powershell -ExecutionPolicy Bypass -File .\demo-sprint3.ps1
#   Linux:    pwsh ./demo-sprint3.ps1            (precisa de xterm e de um X ligado)
#
# O script sobe as 3 agencias em janelas separadas e para nos momentos de print.
# Os prints vao para evidencias/sprint3/ com os nomes que o roteiro pede (secao 4.2).
# Os prints do app (app-*.png) voce tira no emulador, nas pausas indicadas.
#
# Ordem: primeiro o que usa contas (sincronizacao, app), depois o que derruba
# agencias (failover), porque as contas ficam so em memoria.
#
# Requisitos: .venv criado em agencia/ e RabbitMQ. No Windows, RABBITMQ_URL do
# CloudAMQP (variavel de ambiente ou arquivo .env na raiz). No Linux, sem
# RABBITMQ_URL, usa o RabbitMQ local (amqp://guest:guest@localhost:5672/).
#
# -SemPausas: roda tudo sem parar (para testar o script).
# -CapturarPrints: salva sozinho os prints de terminal em evidencias/sprint3/.
#   Windows: organiza as janelas (capturar-janelas.ps1). Linux: tela inteira do X
#   (import -window root), entao rode num X so com as janelas do demo.
# -SegurarSegundos N: com -CapturarPrints, espera N s depois de cada print (para a
#   gravacao do video dar tempo de ler a tela).
# O arquivo e ASCII de proposito: o Windows PowerShell 5.1 le .ps1 sem BOM como ANSI.
param([switch]$SemPausas, [switch]$CapturarPrints, [int]$SegurarSegundos = 0)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if ($PSStyle) { $PSStyle.OutputRendering = "PlainText" }   # so existe no PowerShell 7
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$NoLinux = ($PSVersionTable.PSVersion.Major -ge 6) -and $IsLinux
if ($NoLinux) { $PY = "./.venv/bin/python" } else { $PY = ".\.venv\Scripts\python.exe" }
$OFFSET = 0
if ($env:OFFSET) { $OFFSET = [int]$env:OFFSET }
function Porta($id) { return 4000 + $OFFSET + $id }
$Evidencias = Join-Path $PSScriptRoot (Join-Path ".." (Join-Path "evidencias" "sprint3"))
New-Item -ItemType Directory -Force -Path $Evidencias | Out-Null
$Evidencias = (Resolve-Path $Evidencias).Path

if (-not $NoLinux) {
  . "$PSScriptRoot\capturar-janelas.ps1"
  $script:TituloDemo = "Demo Sprint 3"
  $script:PastaEvidencias = $Evidencias
  if ($CapturarPrints) { $host.UI.RawUI.WindowTitle = "Demo Sprint 3" }
}

if (-not $env:RABBITMQ_URL) {
  $linha = Get-Content (Join-Path ".." ".env") -ErrorAction SilentlyContinue | Where-Object { $_ -match "^RABBITMQ_URL=" } | Select-Object -First 1
  if ($linha) { $env:RABBITMQ_URL = $linha.Substring("RABBITMQ_URL=".Length) }
}
if (-not $env:RABBITMQ_URL) {
  if ($NoLinux) { $env:RABBITMQ_URL = "amqp://guest:guest@localhost:5672/" }
  else { throw "Defina RABBITMQ_URL (variavel de ambiente ou arquivo .env na raiz)." }
}

function Print-Linux($arquivo) {
  Start-Sleep -Milliseconds 1200   # deixa o terminal terminar de desenhar
  & import -window root (Join-Path $Evidencias "$arquivo.png")
  Write-Host "[print salvo: $(Join-Path $Evidencias "$arquivo.png")]" -ForegroundColor DarkGray
}

function Pausa($texto, $arquivo = $null, $modo = "tela-cheia") {
  if ($CapturarPrints -and $arquivo) {
    if ($NoLinux) { Print-Linux $arquivo } else { Capturar-Print $arquivo $modo }
    if ($SegurarSegundos -gt 0) { Start-Sleep -Seconds $SegurarSegundos }
    return
  }
  if ($SemPausas -or $CapturarPrints) { return }
  Write-Host "`n>>> $texto" -ForegroundColor Yellow
  Read-Host "    Depois do print, aperte ENTER para continuar" | Out-Null
}

# Pausa so para o que e feito no app (emulador): nao tem print automatico.
function Pausa-App($texto) {
  if ($SemPausas -or $CapturarPrints) { Write-Host "[app] $texto (pulado neste modo)" -ForegroundColor DarkGray; return }
  Write-Host "`n>>> APP: $texto" -ForegroundColor Magenta
  Read-Host "    Quando terminar no app, aperte ENTER" | Out-Null
}

# Get-Date sozinho numa linha nem sempre aparece no pwsh nao interativo (a
# formatacao padrao fica adiada e se perde com o Write-Host). Por isso escrevo explicito.
function Hora { Write-Host "PS> Get-Date" -ForegroundColor Cyan; Get-Date | Out-String | Write-Host }

function Titulo($texto) {
  if ($CapturarPrints) { Clear-Host }
  Write-Host "`n== $texto ==" -ForegroundColor Cyan
}

# ------------------------------------------------------------------ agencias
$janelas = @{}
function Subir-Agencia($id) {
  $porta = Porta $id
  if ($NoLinux) {
    # Um script curto por agencia evita aspas dentro de aspas na linha do xterm.
    $y = 10 + $id * 250
    $arq = Join-Path ([System.IO.Path]::GetTempPath()) "iceibank-agencia-$id.ps1"
    Set-Content -Path $arq -Value @(
      "Set-Location '$PSScriptRoot'", "`$env:AGENCIA_ID = '$id'", "`$env:RABBITMQ_URL = '$($env:RABBITMQ_URL)'",
      "& '$PY' -m uvicorn src.main:app --port $porta")
    # O xterm precisa de um locale UTF-8 que exista na libc (C.UTF-8), senao mostra
    # os acentos quebrados. A cultura do pwsh (datas) ja foi lida ao iniciar.
    if (-not $env:LC_ALL) { $env:LC_ALL = "C.UTF-8" }
    $janelas[$id] = Start-Process xterm -PassThru -ArgumentList ("-T `"Agencia $id`" -geometry 100x14+980+$y " +
      "-u8 -fa Monospace -fs 9 -e pwsh -NoProfile -File `"$arq`"")
  } else {
    $estilo = "Normal"
    if ($SemPausas) { $estilo = "Minimized" }
    $cmd = "`$host.UI.RawUI.WindowTitle='Agencia $id'; `$env:AGENCIA_ID=$id; & '$PY' -m uvicorn src.main:app --port $porta"
    $janelas[$id] = Start-Process powershell -WorkingDirectory $PSScriptRoot -WindowStyle $estilo `
      -ArgumentList "-NoExit", "-Command", $cmd -PassThru
  }
  for ($i = 0; $i -lt 60; $i++) {
    try { Invoke-RestMethod "http://localhost:$porta/health" | Out-Null; return } catch { Start-Sleep -Milliseconds 500 }
  }
  throw "Agencia $id nao subiu."
}

function Derrubar-Agencia($id) {
  if ($NoLinux) {
    & fuser -k -s "$(Porta $id)/tcp"   # mata o uvicorn; o xterm fecha junto
  } else {
    taskkill /PID $janelas[$id].Id /T /F | Out-Null
    Start-Sleep -Milliseconds 800
    Fechar-Janela "Agencia $id"
  }
}

# O Windows PowerShell 5.1 le JSON sem charset como ISO-8859-1. A agencia manda
# "charset=utf-8" desde o Sprint 3, mas decodifico em UTF-8 aqui para ficar certo
# em qualquer versao.
function Req($metodo, $url, $headers = @{}, $corpo = $null) {
  $p = @{ Uri = $url; Method = $metodo; Headers = $headers; UseBasicParsing = $true }
  if ($corpo) { $p.Body = [System.Text.Encoding]::UTF8.GetBytes($corpo); $p.ContentType = "application/json" }
  $r = Invoke-WebRequest @p
  return [System.Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray()) | ConvertFrom-Json
}

function Lider($id) {
  try { return Invoke-RestMethod -Uri "http://localhost:$(Porta $id)/bully/lider" -Method Get -TimeoutSec 2 } catch { return $null }
}

function Mostrar-Lideres($ids) {
  foreach ($i in $ids) {
    Write-Host "PS> Invoke-RestMethod -Uri `"http://localhost:$(Porta $i)/bully/lider`" -Method Get" -ForegroundColor Cyan
    $l = Lider $i
    if ($l) { $l | Format-Table idAgencia, liderAtual, epoca, emEleicao, recusandoLideranca -AutoSize | Out-String -Width 160 | Write-Host }
    else { Write-Host "(sem resposta: agencia $i fora do ar)`n" -ForegroundColor DarkYellow }
  }
}

function Esperar-Lider($ids, $alvo, $limite = 20) {
  $inicio = Get-Date
  while (((Get-Date) - $inicio).TotalSeconds -lt $limite) {
    $ok = $true
    foreach ($i in $ids) {
      $l = Lider $i
      if (-not $l -or $l.liderAtual -ne $alvo -or $l.emEleicao) { $ok = $false }
    }
    if ($ok) { return ((Get-Date) - $inicio).TotalSeconds }
    Start-Sleep -Milliseconds 200
  }
  throw "As agencias $($ids -join ',') nao convergiram para a lider $alvo em $limite s."
}

try {
  Remove-Item data -Recurse -Force -ErrorAction SilentlyContinue

  # ------------------------------------------------------- 5.4 eleicao inicial
  Titulo "1) Subida das 3 agencias e eleicao inicial (tarefa 5.4)"
  0, 1, 2 | ForEach-Object { Subir-Agencia $_ }
  $t = Esperar-Lider @(0, 1, 2) 2
  Hora
  Write-Host ("As 3 agencias convergiram para a lider 2 em {0:N1} s depois da ultima subir." -f $t)
  Mostrar-Lideres @(0, 1, 2)
  Pausa "PRINT -> evidencias\sprint3\eleicao-inicial.png (este terminal + as 3 janelas de agencia)" "eleicao-inicial" "lado-a-lado"

  # ------------------------------------------------- 9.5 conflito (409) no backend
  Titulo "2) Sincronizacao offline com vetor desatualizado (tarefa 9.5)"
  & (Join-Path (Join-Path ".." "e2e") "tarefa_9_5.ps1") -Porta (Porta 0)
  Pausa "PRINT -> evidencias\sprint3\conflito-sincronizacao.png (o 409 com vetorConhecido e vetorAtual)" "conflito-sincronizacao" "tela-cheia"

  # -------------------------------------------------------------- app (emulador)
  Titulo "3) App Flutter no emulador (as agencias continuam no ar)"
  Hora
  Pausa-App "Login ana/senha-ana, aba Lideranca: print evidencias\sprint3\app-lider-atual.png (com este terminal e o Get-Date visiveis)"
  Pausa-App "Conta 0 aberta, MODO AVIAO ligado, deposite 10: print evidencias\sprint3\app-offline.png"
  Pausa-App "Desligue o modo aviao e NAO toque em nada: quando a pendencia sumir, print evidencias\sprint3\app-sincronizacao.png"
  Pausa-App "Deixe o app aberto na aba Lideranca (o proximo passo derruba a lider)"

  # ------------------------------------------------------------- 6.3 failover
  Titulo "4) Failover: a lider 2 cai (tarefa 6.3)"
  Hora
  Derrubar-Agencia 2
  Write-Host "Agencia 2 derrubada. Esperando o heartbeat (3 s) perceber e a nova eleicao..."
  $t = Esperar-Lider @(0, 1) 1
  Write-Host ("Nova lider: agencia 1, {0:N1} s depois da queda." -f $t)
  Hora
  Mostrar-Lideres @(0, 1, 2)
  Pausa "PRINT -> evidencias\sprint3\failover.png (este terminal + as janelas das agencias 0 e 1 com os logs da eleicao)" "failover" "lado-a-lado"
  Pausa-App "O painel do app trocou sozinho para a Agencia 1: print evidencias\sprint3\app-failover.png"

  Write-Host "`nReligando a agencia 2 (ela retoma a lideranca, porque tem o maior ID)..."
  Subir-Agencia 2
  $t = Esperar-Lider @(0, 1, 2) 2
  Write-Host ("Agencia 2 lider de novo em {0:N1} s." -f $t)

  # ----------------------------------------------------- funcionalidade adicional
  Titulo "5) Funcionalidade adicional: renuncia da lider (operador)"
  Hora
  Write-Host "PS> `$t = (Invoke-RestMethod -Method Post -Uri http://localhost:$(Porta 0)/auth/login ... operador).token" -ForegroundColor Cyan
  $op = Req Post "http://localhost:$(Porta 0)/auth/login" @{} '{"usuario":"operador","senha":"senha-operador"}'
  Write-Host "PS> Invoke-RestMethod -Method Post -Uri http://localhost:$(Porta 2)/bully/renunciar -Headers @{Authorization = `"Bearer `$t`"}" -ForegroundColor Cyan
  $r = Req Post "http://localhost:$(Porta 2)/bully/renunciar" @{ Authorization = "Bearer $($op.token)" }
  $r | Format-List mensagem, recusaSegundos, candidatas, liderAtual, recusandoLideranca | Out-String -Width 160 | Write-Host
  $t = Esperar-Lider @(0, 1, 2) 1
  Write-Host ("A agencia 1 assumiu {0:N1} s depois do pedido; a 2 continua no ar, recusando a lideranca." -f $t)
  Mostrar-Lideres @(0, 1, 2)
  Pausa "PRINT -> evidencias\sprint3\funcionalidade-adicional-terminal.png (pedido de renuncia + as 3 agencias)" "funcionalidade-adicional-terminal" "lado-a-lado"
  Write-Host "Esperando o fim do prazo da renuncia (a 2 volta a ser candidata e retoma)..."
  $t = Esperar-Lider @(0, 1, 2) 2 40
  Mostrar-Lideres @(0, 1, 2)
  if (-not $SemPausas -and -not $CapturarPrints) {
    # A mesma agencia so aceita outra renuncia 30 s depois do fim da anterior (429).
    Write-Host "Esperando o intervalo minimo entre renuncias (31 s) para o pedido pelo app..."
    Start-Sleep -Seconds 31
  }
  Pausa-App "Login operador/senha-operador, aba Lideranca: toque em 'Pedir renuncia da Agencia 2' e confirme. Quando a 1 assumir, print evidencias\sprint3\funcionalidade-adicional.png (este terminal com o Get-Date visivel)"
  if (-not $SemPausas -and -not $CapturarPrints) {
    Hora
    Mostrar-Lideres @(0, 1, 2)
    Write-Host "Esperando a 2 retomar depois da renuncia pedida pelo app..."
    $t = Esperar-Lider @(0, 1, 2) 2 40
  }

  # ------------------------------------------------------- 7.2 historico
  Titulo "6) Historico de liderancas (tarefa 7.2)"
  Hora
  & $PY historico_lideranca.py
  Pausa "PRINT -> evidencias\sprint3\historico-lideranca.png (a linha do tempo de lideres e o resumo; pode rolar)" "historico-lideranca" "tela-cheia"
}
finally {
  if (-not $SemPausas -and -not $CapturarPrints) { Read-Host "`nAperte ENTER para encerrar as 3 agencias" | Out-Null }
  foreach ($id in @($janelas.Keys)) {
    if ($NoLinux) { try { & fuser -k -s "$(Porta $id)/tcp" } catch {} }
    else { try { taskkill /PID $janelas[$id].Id /T /F | Out-Null } catch {} }
  }
  Write-Host "Agencias encerradas."
}
