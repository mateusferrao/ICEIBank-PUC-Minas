# Terminal que fica ao lado do app nos prints oficiais: Get-Date e o GET /bully/lider
# das 3 agencias, atualizados a cada segundo (sem limpar a tela, para nao piscar).
$ErrorActionPreference = "SilentlyContinue"
if ($PSStyle) { $PSStyle.OutputRendering = "PlainText" }
Clear-Host
while ($true) {
  $linhas = @("PS> Get-Date", (Get-Date | Out-String).Trim(), "",
              "PS> Invoke-RestMethod http://localhost:400N/bully/lider   (N = 0, 1, 2; a cada 1 s)", "")
  foreach ($i in 0, 1, 2) {
    try {
      $l = Invoke-RestMethod -Uri "http://localhost:$(4000 + $i)/bully/lider" -TimeoutSec 1
      $r = ""
      if ($l.recusandoLideranca) { $r = "  renunciou: recusa por mais $($l.recusaRestanteSegundos) s" }
      $linhas += ("Agencia {0}: liderAtual={1}  epoca={2}  emEleicao={3}{4}" -f $l.idAgencia, $l.liderAtual, $l.epoca, $l.emEleicao, $r)
    } catch { $linhas += "Agencia ${i}: sem resposta (fora do ar)" }
  }
  [Console]::SetCursorPosition(0, 0)
  foreach ($t in $linhas) { Write-Host $t.PadRight(96) }
  Start-Sleep -Milliseconds 700
}
