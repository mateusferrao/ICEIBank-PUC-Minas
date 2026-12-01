# Empacota as duas funções Lambda da Parte F (Sprint 4): um .zip por função, com
# o código na raiz, em serverless/build/ (pasta montada no LocalStack em /serverless).
# Usa só cmdlets que existem no Windows PowerShell 5.1 e no PowerShell 7, e roda de
# qualquer pasta. (Na validação deste projeto foi executado no PowerShell 7 em Linux.)
#   powershell -ExecutionPolicy Bypass -File serverless\empacotar.ps1   (Windows)
#   pwsh -File serverless/empacotar.ps1                                (PowerShell 7)
# O -ExecutionPolicy Bypass vale só para este comando: a política padrão do
# Windows (Restricted) não deixa rodar scripts .ps1.
# Rode ANTES do `docker compose --profile nuvem up`: a pasta serverless/build não
# vem no repositório (está no .gitignore), e sem ela o Docker monta uma vazia.
# Depois de empacotar com o LocalStack no ar, rode de novo o init.sh: ele atualiza
# o código das funções que já existem.
$ErrorActionPreference = 'Stop'
$build = Join-Path $PSScriptRoot 'build'
New-Item -ItemType Directory -Force -Path $build | Out-Null
Compress-Archive -Path (Join-Path $PSScriptRoot 'gerar-comprovante/index.mjs') `
  -DestinationPath (Join-Path $build 'gerar-comprovante.zip') -Force
Compress-Archive -Path (Join-Path $PSScriptRoot 'consultar-comprovante/lambda_function.py') `
  -DestinationPath (Join-Path $build 'consultar-comprovante.zip') -Force
Get-ChildItem $build -Filter *.zip | Format-Table Name, Length, LastWriteTime
