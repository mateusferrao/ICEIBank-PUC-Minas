# Demonstracao guiada do Sprint 4: persistencia e containers (Parte A), o
# participante (B) e o coordenador (C) do 2PC, os cenarios de falha (D), o
# transacoes.py (E) e a nuvem local com LocalStack (F), mais a funcionalidade
# adicional (outbox).
#
# Como usar (a partir da pasta agencia/, com o Docker Desktop no ar e o .env da
# raiz com TOKEN_INTERNO; para a Parte F, tambem LOCALSTACK_AUTH_TOKEN):
#   Windows:  powershell -ExecutionPolicy Bypass -File .\demo-sprint4.ps1
#   Linux:    pwsh ./demo-sprint4.ps1
# Parametros:
#   -SemPausa   nao espera ENTER entre os passos (para gravar o video)
#   -SemNuvem   pula a Parte F e o outbox (sem conta no LocalStack)
#   -SemFalhas  pula a Parte D (a mais demorada)
#
# O script APAGA os volumes das agencias no comeco (docker compose down -v): ele
# comeca do zero, para os saldos mostrados serem previsiveis.
# Funciona no Windows PowerShell 5.1 e no PowerShell 7.
param([switch]$SemPausa, [switch]$SemNuvem, [switch]$SemFalhas)

# "Continue", e nao "Stop": no Windows PowerShell 5.1, o "2>&1" num comando nativo
# transforma cada linha do stderr (o docker compose escreve o progresso nele) em
# erro, e com "Stop" o script pararia no primeiro "Container ... Started". Os erros
# que importam sao conferidos (o $LASTEXITCODE do "up" e os status da API).
$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"  # sem a barra "Reading web response stream" na tela
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
$python = if ($IsLinux -or $IsMacOS) { Join-Path $PSScriptRoot ".venv/bin/python" } else { Join-Path $PSScriptRoot ".venv\Scripts\python.exe" }

# Para a gravacao do video: com DEMO_LEGENDA definido, cada titulo e passo
# tambem vai para esse arquivo, que um terminal de legenda mostra.
function Legenda([string]$texto) {
  if ($env:DEMO_LEGENDA) { Add-Content -Path $env:DEMO_LEGENDA -Value $texto -Encoding utf8 }
}
function Titulo([string]$texto) {
  Legenda ("== " + $texto)
  Write-Host ""
  Write-Host ("=" * 78) -ForegroundColor Cyan
  Write-Host "  $texto" -ForegroundColor Cyan
  Write-Host ("=" * 78) -ForegroundColor Cyan
}
function Passo([string]$texto) { Legenda ("   " + $texto); Write-Host ""; Write-Host ">> $texto" -ForegroundColor Yellow }
function Pausa([string]$texto = "ENTER para continuar") {
  if ($SemPausa) { Start-Sleep -Seconds 2 } else { [void](Read-Host "   ($texto)") }
}
# Chama a API e mostra o status, inclusive dos erros (4xx/5xx), nos dois PowerShells.
function Api([string]$metodo, [string]$url, $corpo = $null, $cabecalhos = @{}) {
  try {
    $params = @{ Uri = $url; Method = $metodo; Headers = $cabecalhos; TimeoutSec = 30 }
    if ($null -ne $corpo) { $params.Body = $corpo; $params.ContentType = "application/json" }
    $r = Invoke-RestMethod @params
    Write-Host "   status 2xx" -ForegroundColor Green
    return $r
  } catch {
    $codigo = 0
    if ($_.Exception.Response) { $codigo = [int]$_.Exception.Response.StatusCode }
    Write-Host "   status $codigo" -ForegroundColor Red
    if ($_.ErrorDetails -and $_.ErrorDetails.Message) {
      try { return ($_.ErrorDetails.Message | ConvertFrom-Json) } catch { Write-Host "   $($_.ErrorDetails.Message)" }
    }
    return $null
  }
}
function EsperarAgencia([int]$porta, [int]$segundos = 90) {
  $fim = (Get-Date).AddSeconds($segundos)
  while ((Get-Date) -lt $fim) {
    try { Invoke-RestMethod -Uri "http://localhost:$porta/health" -TimeoutSec 2 | Out-Null; return } catch { Start-Sleep -Milliseconds 500 }
  }
  throw "A agencia na porta $porta nao subiu em $segundos s."
}
# As 3 agencias concordam que a 2 e a lider, sem eleicao em andamento e na mesma
# epoca (logo depois de uma agencia reiniciar, ha uma eleicao: transferir antes
# daria 503 SEM_LIDER).
function EsperarLider([int]$segundos = 60) {
  $fim = (Get-Date).AddSeconds($segundos)
  while ((Get-Date) -lt $fim) {
    try {
      $l = 0..2 | ForEach-Object { Invoke-RestMethod -Uri "http://localhost:$(4000 + $_)/bully/lider" -TimeoutSec 2 }
      $ok = @($l | Where-Object { $_.liderAtual -eq 2 -and -not $_.emEleicao }).Count -eq 3
      if ($ok -and @($l | Select-Object -ExpandProperty epoca -Unique).Count -eq 1) { Start-Sleep -Seconds 1; return }
    } catch { }
    Start-Sleep -Milliseconds 500
  }
  Write-Host "   (a lider ainda nao se firmou depois de $segundos s)" -ForegroundColor Red
}
function Login([int]$porta) {
  $t = (Invoke-RestMethod -Uri "http://localhost:$porta/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}').token
  return @{ Authorization = "Bearer $t" }
}
function Saldos {
  $c0 = Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Headers $script:a0
  $c1 = Invoke-RestMethod -Uri "http://localhost:4001/contas/1" -Headers $script:a1
  @($c0, $c1) | Format-Table id, saldo, reservado, disponivel | Out-Host
}
function Transferir([int]$valor, [int]$destino = 1, [string]$chave = $null) {
  $h = $script:a0.Clone()
  if ($chave) { $h["Idempotency-Key"] = $chave }
  return Api Post "http://localhost:4000/transferencias" ("{""idOrigem"":0,""idDestino"":$destino,""valor"":$valor}") $h
}
function Transacoes { Push-Location $PSScriptRoot; & $python transacoes.py | Out-Host; Pop-Location }

# --- preparacao ---------------------------------------------------------------
if (-not (Test-Path (Join-Path $raiz ".env"))) { throw "Crie o .env na raiz (Copy-Item .env.example .env) e defina TOKEN_INTERNO." }
$linha = Get-Content (Join-Path $raiz ".env") | Where-Object { $_ -like "TOKEN_INTERNO=*" } | Select-Object -First 1
if (-not $linha) { throw "Defina TOKEN_INTERNO no .env da raiz." }
$env:TOKEN_INTERNO = ($linha -split "=", 2)[1].Trim('"', "'")
$interno = @{ "x-token-interno" = $env:TOKEN_INTERNO }
$nuvem = -not $SemNuvem
if ($nuvem) { $env:SNS_TOPIC_ARN = "arn:aws:sns:us-east-1:000000000000:iceibank-transferencias-concluidas" }
foreach ($v in "FALHA_2PC_0", "FALHA_2PC_1", "FALHA_2PC_2", "OUTBOX") { Remove-Item "Env:$v" -ErrorAction SilentlyContinue }
$api = "http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes"

# --- Parte A ------------------------------------------------------------------
Titulo "Parte A (5.9): containers, volumes e rotas internas protegidas"
Get-Date | Out-Host
Passo "Sobe as 3 agencias do zero (volumes novos)"
docker compose --profile nuvem down -v --remove-orphans 2>&1 | Out-Null
if ($nuvem) {
  Passo "Empacota as duas Lambdas (serverless/build) antes de subir o LocalStack"
  & (Join-Path $raiz "serverless/empacotar.ps1") | Out-Host
  docker compose --profile nuvem up --build -d 2>&1 | Select-Object -Last 5 | Out-Host
} else {
  docker compose up --build -d 2>&1 | Select-Object -Last 4 | Out-Host
}
if ($LASTEXITCODE -ne 0) { throw "docker compose up falhou (veja a mensagem acima; o .env tem TOKEN_INTERNO e JWT_SECRET?)" }
0..2 | ForEach-Object { EsperarAgencia (4000 + $_) }
EsperarLider
docker compose ps --format "table {{.Service}}\t{{.Status}}" | Out-Host
$a0 = Login 4000; $a1 = Login 4001
Passo "Cria a conta 0 (agencia 0) e a conta 1 (agencia 1) - o id % 3 define a agencia"
Api Post "http://localhost:4000/contas" '{"id":0,"nomeAluno":"Ana","saldoInicial":1000}' $a0 | Format-List id, saldo | Out-Host
Api Post "http://localhost:4001/contas" '{"id":1,"nomeAluno":"Ana","saldoInicial":500}' $a1 | Format-List id, saldo | Out-Host
Pausa
Passo "Reinicia a agencia 0: o saldo continua (estado no volume)"
docker compose restart agencia-0 2>&1 | Out-Null
EsperarAgencia 4000
Api Get "http://localhost:4000/contas/0" $null $a0 | Format-List id, saldo, reservado, disponivel | Out-Host
Passo "Rota interna sem o token: 401. Com o x-token-interno: 200"
Api Get "http://localhost:4000/2pc/transacoes" | Out-Null
Api Get "http://localhost:4000/2pc/transacoes" $null $interno | Out-Null
Pausa

# --- Parte B ------------------------------------------------------------------
Titulo "Parte B (6.5): o participante, chamado a mao"
Passo "Para a agencia 2 (a lider), senao ela responderia 'transacao desconhecida' ao participante em duvida"
docker compose stop agencia-2 2>&1 | Out-Null
Passo "preparar teste-1 (DEBITO 100 na conta 0): voto SIM e 100 reservados"
Api Post "http://localhost:4000/2pc/preparar" '{"txId":"teste-1","operacao":{"tipo":"DEBITO","idConta":0,"valor":100},"coordenador":2}' $interno | Format-List voto | Out-Host
Api Get "http://localhost:4000/contas/0" $null $a0 | Format-List saldo, reservado, disponivel | Out-Host
Passo "decidir COMMIT duas vezes: aplica uma vez so (idempotencia)"
Api Post "http://localhost:4000/2pc/decidir" '{"txId":"teste-1","decisao":"COMMIT"}' $interno | Format-List ok, aplicadas | Out-Host
Api Post "http://localhost:4000/2pc/decidir" '{"txId":"teste-1","decisao":"COMMIT"}' $interno | Format-List ok, aplicadas | Out-Host
Api Get "http://localhost:4000/contas/0" $null $a0 | Format-List saldo, reservado, disponivel | Out-Host
Passo "teste-2 com ABORT: a reserva e liberada e o saldo nao muda"
Api Post "http://localhost:4000/2pc/preparar" '{"txId":"teste-2","operacao":{"tipo":"DEBITO","idConta":0,"valor":50},"coordenador":2}' $interno | Out-Null
Api Post "http://localhost:4000/2pc/decidir" '{"txId":"teste-2","decisao":"ABORT"}' $interno | Out-Null
Api Get "http://localhost:4000/contas/0" $null $a0 | Format-List saldo, reservado, disponivel | Out-Host
docker compose start agencia-2 2>&1 | Out-Null
EsperarAgencia 4002; EsperarLider
Pausa

# --- Parte C ------------------------------------------------------------------
Titulo "Parte C (7.3): transferencias pelo 2PC (entrada pela agencia 0, que nao e a lider)"
Saldos
Passo "0 -> 1, 100: COMMIT"
Transferir 100 | Format-List txId, resultado, coordenador, mensagem | Out-Host
Saldos
Passo "Saldo insuficiente (5000): ABORT com o motivo, nenhum saldo muda"
Transferir 5000 | Format-List resultado, motivos, codigo, detail | Out-Host
Passo "Destino inexistente (99): ABORT, o debito NAO fica aplicado (no Sprint 2 o dinheiro sumia)"
Transferir 5 99 | Format-List resultado, motivos, codigo, detail | Out-Host
Saldos
Pausa

# --- Parte D ------------------------------------------------------------------
if (-not $SemFalhas) {
  Titulo "Parte D (8): cenarios de falha"
  Passo "8.1 - participante fora do ar: para a agencia 1 e transfere para ela -> ABORT por timeout"
  docker compose stop agencia-1 2>&1 | Out-Null
  Transferir 50 | Format-List resultado, motivos, codigo, detail | Out-Host
  docker compose start agencia-1 2>&1 | Out-Null
  EsperarAgencia 4001; EsperarLider
  Saldos
  Pausa

  Passo "8.2 - a agencia 0 cai depois de votar SIM (participante-apos-votar)"
  $env:FALHA_2PC_0 = "participante-apos-votar"
  docker compose up -d agencia-0 2>&1 | Out-Null
  EsperarAgencia 4000; EsperarLider
  docker compose exec agencia-0 sh -c "rm -f /dados/falha-*"
  $r = Api Post "http://localhost:4001/transferencias" '{"idOrigem":0,"idDestino":1,"valor":70}' $a1
  $r | Format-List resultado, motivos, codigo, detail | Out-Host
  Start-Sleep -Seconds 10
  docker compose ps agencia-0 --format "table {{.Service}}\t{{.Status}}" | Out-Host
  Saldos
  Remove-Item Env:FALHA_2PC_0
  docker compose up -d agencia-0 2>&1 | Out-Null
  EsperarAgencia 4000; EsperarLider
  Pausa

  Passo "8.3 - a lider cai antes de decidir (coordenador-antes-de-decidir): aborto presumido"
  $env:FALHA_2PC_2 = "coordenador-antes-de-decidir"
  docker compose up -d agencia-2 2>&1 | Out-Null
  EsperarAgencia 4002
  docker compose exec agencia-2 sh -c "rm -f /dados/falha-*"
  EsperarLider
  Transferir 40 | Format-List resultado, motivos, codigo, detail | Out-Host
  Start-Sleep -Seconds 6
  docker compose logs agencia-2 | Select-String "ABORTO_PRESUMIDO" | Select-Object -Last 1 | Out-Host
  Saldos
  Pausa

  Passo "8.4 - a lider cai depois de gravar o COMMIT (coordenador-apos-decidir)"
  $env:FALHA_2PC_2 = "coordenador-apos-decidir"
  docker compose up -d agencia-2 2>&1 | Out-Null
  EsperarAgencia 4002
  docker compose exec agencia-2 sh -c "rm -f /dados/falha-*"
  EsperarLider
  $chave = "demo-84-" + (Get-Date -Format "HHmmss")
  Transferir 30 1 $chave | Format-List resultado, codigo, detail | Out-Host
  Start-Sleep -Seconds 6; EsperarLider
  Passo "Repetir com a MESMA Idempotency-Key devolve o resultado real, sem transferir de novo"
  Transferir 30 1 $chave | Format-List resultado, txId | Out-Host
  Saldos
  Pausa

  Passo "8.5 - o bloqueio: a lider cai antes de decidir e NAO volta"
  $env:FALHA_2PC_2 = "coordenador-antes-de-decidir"
  docker compose up -d agencia-2 2>&1 | Out-Null
  EsperarAgencia 4002
  docker compose exec agencia-2 sh -c "rm -f /dados/falha-*"
  EsperarLider
  docker update --restart=no $(docker compose ps -aq agencia-2) | Out-Null
  Transferir 60 | Format-List resultado, codigo, detail | Out-Host
  Start-Sleep -Seconds 8
  docker compose logs agencia-0 | Select-String "BLOQUEADA" | Select-Object -Last 1 | Out-Host
  Saldos
  Passo "Um saque do saldo inteiro precisaria do dinheiro reservado: recusado (422)"
  $saldo0 = (Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Headers $a0).saldo
  Api Post "http://localhost:4000/contas/0/sacar" ("{""valor"":" + ([string]$saldo0).Replace(",", ".") + "}") $a0 | Format-List detail | Out-Host
  Titulo "Parte E (9.2): transacoes.py durante o bloqueio"
  Transacoes
  Pausa
  Passo "A lider volta: aborto presumido e o bloqueio termina"
  docker update --restart=on-failure $(docker compose ps -aq agencia-2) | Out-Null
  docker compose start agencia-2 2>&1 | Out-Null
  EsperarAgencia 4002; Start-Sleep -Seconds 5
  Saldos
  Remove-Item Env:FALHA_2PC_2
  docker compose up -d agencia-0 agencia-1 agencia-2 2>&1 | Out-Null
  0..2 | ForEach-Object { EsperarAgencia (4000 + $_) }
  EsperarLider
  Pausa
}

Titulo "Parte E (9.2): transacoes.py"
Transacoes
Pausa

# --- Parte F e outbox -----------------------------------------------------------
if ($nuvem) {
  Titulo "Parte F (10.6): nuvem local com LocalStack"
  Passo "Saude do LocalStack e criacao dos recursos (init.sh)"
  $fim = (Get-Date).AddSeconds(120)
  while ((Get-Date) -lt $fim) { try { if ((Invoke-RestMethod -Uri "http://localhost:4566/_localstack/health" -TimeoutSec 2).services.lambda) { break } } catch { Start-Sleep -Seconds 2 } }
  (Invoke-RestMethod -Uri "http://localhost:4566/_localstack/health").services | Select-Object sns, sqs, lambda, s3, dynamodb, apigateway | Format-List | Out-Host
  docker compose exec localstack sh /scripts/init.sh | Out-Host
  Passo "Uma transferencia gera o comprovante (a 1a execucao da Lambda leva alguns segundos)"
  $tr = Transferir 25
  $tr | Format-List txId, resultado | Out-Host
  $fim = (Get-Date).AddSeconds(90)
  while ((Get-Date) -lt $fim) { try { Invoke-RestMethod -Uri "$api/$($tr.txId)" | Out-Null; break } catch { Start-Sleep -Seconds 2 } }
  docker compose exec localstack awslocal s3 ls s3://iceibank-comprovantes/comprovantes/ | Out-Host
  docker compose exec localstack awslocal dynamodb scan --table-name comprovantes --query "Items[].{txId:txId.S,resultado:resultado.S,valor:valor.N}" --output table | Out-Host
  Passo "A 2a Lambda pelo API Gateway: o comprovante (200) e um txId que nao existe (404)"
  (Api Get "$api/$($tr.txId)").comprovante | Format-List txId, resultado, valor, mensagem | Out-Host
  Api Get "$api/00000000-0000-0000-0000-000000000000" | Format-List erro | Out-Host
  Pausa

  Titulo "Funcionalidade adicional: outbox (o comprovante nao se perde com a nuvem fora)"
  Passo "Para o LocalStack e transfere: a transferencia conclui e o evento fica pendente no outbox"
  docker compose stop localstack 2>&1 | Out-Null
  $tr = Transferir 10
  $tr | Format-List txId, resultado | Out-Host
  Transacoes
  Passo "O LocalStack volta vazio: init.sh, e o comprovante aparece sozinho"
  docker compose start localstack 2>&1 | Out-Null
  $fim = (Get-Date).AddSeconds(120)
  while ((Get-Date) -lt $fim) { try { if ((Invoke-RestMethod -Uri "http://localhost:4566/_localstack/health" -TimeoutSec 2).services.lambda) { break } } catch { Start-Sleep -Seconds 2 } }
  docker compose exec localstack sh /scripts/init.sh | Select-Object -Last 1 | Out-Host
  $fim = (Get-Date).AddSeconds(90)
  while ((Get-Date) -lt $fim) { try { Invoke-RestMethod -Uri "$api/$($tr.txId)" | Out-Null; break } catch { Start-Sleep -Seconds 2 } }
  (Api Get "$api/$($tr.txId)").comprovante | Format-List txId, resultado, valor | Out-Host
  docker compose logs agencia-2 | Select-String "NUVEM_EVENTO_PUBLICADO" | Select-Object -Last 1 | Out-Host
}

Titulo "Fim"
Saldos
Get-Date | Out-Host
