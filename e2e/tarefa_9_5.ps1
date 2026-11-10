# Tarefa 9.5 do roteiro do Sprint 3 (conflito na sincronizacao), passo a passo.
# Funciona no Windows PowerShell 5.1 e no PowerShell 7. Pre-requisito: as 3
# agencias rodando (a conta 30 pertence a agencia 0, porque 30 % 3 = 0).
#
#   powershell -ExecutionPolicy Bypass -File e2e\tarefa_9_5.ps1
#
# Diferenca em relacao aos comandos do roteiro: as rotas de conta exigem JWT desde
# o Sprint 1 (decisao D5), por isso primeiro vem o login e o cabecalho Authorization.
param([int]$Porta = 4000)   # 4000 + OFFSET (a agencia 0)
if ($PSStyle) { $PSStyle.OutputRendering = "PlainText" }   # so existe no PowerShell 7
$ErrorActionPreference = "Stop"
$base = "http://localhost:$Porta"
function Mostrar($cmd) { Write-Host ""; Write-Host "PS> $cmd" -ForegroundColor Cyan }

Write-Host "PS> Get-Date" -ForegroundColor Cyan
Get-Date | Out-String | Write-Host   # Get-Date sozinho pode nao aparecer no pwsh nao interativo

Mostrar "`$login = Invoke-RestMethod -Uri `"$base/auth/login`" -Method Post -ContentType `"application/json`" -Body '{`"usuario`":`"ana`",`"senha`":`"senha-ana`"}'"
$login = Invoke-RestMethod -Uri "$base/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}'
Mostrar "`$h = @{ Authorization = `"Bearer `$(`$login.token)`" }"
$h = @{ Authorization = "Bearer $($login.token)" }

Write-Host "`n# 1. Cria a conta 30 e consulta o saldo: a resposta agora traz vetorAtual"
Mostrar "Invoke-RestMethod -Uri `"$base/contas`" -Method Post -Headers `$h -ContentType `"application/json`" -Body '{`"id`":30,`"saldoInicial`":100}'"
try {
  Invoke-RestMethod -Uri "$base/contas" -Method Post -Headers $h -ContentType "application/json" -Body '{"id":30,"saldoInicial":100}' | Out-Null
} catch { Write-Host "(a conta 30 ja existia)" }
Mostrar "`$conta = Invoke-RestMethod -Uri `"$base/contas/30`" -Method Get -Headers `$h"
$conta = Invoke-RestMethod -Uri "$base/contas/30" -Method Get -Headers $h
$conta | Format-List | Out-String -Width 200 | Write-Host
$vetorAntigo = $conta.vetorAtual

Write-Host "# 2. Deposito direto (a conta muda enquanto o app esta offline)"
Mostrar "Invoke-RestMethod -Uri `"$base/contas/30/depositar`" -Method Post -Headers `$h -ContentType `"application/json`" -Body '{`"valor`":10}'"
Invoke-RestMethod -Uri "$base/contas/30/depositar" -Method Post -Headers $h -ContentType "application/json" -Body '{"valor":10}' | Format-List | Out-String -Width 200 | Write-Host

Write-Host "# 3. Sincroniza com o vetor ANTIGO ($($vetorAntigo -join ',')): esperado 409"
$corpo = @{ tipo = "DEPOSITO"; valor = 25; vetorConhecido = $vetorAntigo } | ConvertTo-Json -Compress
Mostrar "Invoke-RestMethod -Uri `"$base/contas/30/sincronizar`" -Method Post -Headers `$h -ContentType `"application/json`" -Body '$corpo'"
$conflito = $null
try {
  Invoke-RestMethod -Uri "$base/contas/30/sincronizar" -Method Post -Headers $h -ContentType "application/json" -Body $corpo
} catch {
  Write-Host ("HTTP " + [int]$_.Exception.Response.StatusCode + " " + $_.Exception.Response.StatusCode)
  $conflito = $_.ErrorDetails.Message | ConvertFrom-Json
  $conflito | Format-List erro, relacao, vetorConhecido, vetorAtual | Out-String -Width 200 | Write-Host
  Write-Host ("contaAtual: " + ($conflito.contaAtual | ConvertTo-Json -Compress))
}

Write-Host "`n# 5. Sincroniza de novo com o vetorAtual devolvido no 409: esperado sucesso"
$corpo = @{ tipo = "DEPOSITO"; valor = 25; vetorConhecido = $conflito.vetorAtual } | ConvertTo-Json -Compress
Mostrar "Invoke-RestMethod -Uri `"$base/contas/30/sincronizar`" -Method Post -Headers `$h -ContentType `"application/json`" -Body '$corpo'"
Invoke-RestMethod -Uri "$base/contas/30/sincronizar" -Method Post -Headers $h -ContentType "application/json" -Body $corpo | Format-List | Out-String -Width 200 | Write-Host
