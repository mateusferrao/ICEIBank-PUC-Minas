"""Prints reais do Sprint 4 (evidencias/sprint4/), tirados no container Linux.

Cada print é a tela inteira do Xvfb (1920x1080). Do lado esquerdo fica um
PowerShell 7 rodando os comandos do roteiro, com `Get-Date` no topo. Do lado
direito, quando o print pede, ficam os logs dos containers (`docker compose logs
-f`). A captura usa o `import -window root` do ImageMagick, e nada é montado ou
editado depois.

Os segredos do .env nunca aparecem na tela. Os comandos usam a variável
`$env:TOKEN_INTERNO`, e o valor dela não é impresso.

Uso (da raiz do repositório, com o Docker no ar):
    agencia/.venv/bin/python e2e/prints_s4.py fase1
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from compose import CARREGAR_TOKEN, ESPERAR_AGENCIA, RAIZ, compose, esperar_lider, esperar_no_ar

EVID = RAIZ / "evidencias" / "sprint4"
DISPLAY = ":99"
ENV_X = {**{k: v for k, v in os.environ.items() if k != "TOKEN_INTERNO"}, "DISPLAY": DISPLAY,
         "TZ": "America/Sao_Paulo", "LC_ALL": "C.UTF-8", "POWERSHELL_TELEMETRY_OPTOUT": "1"}

# Mostra cada comando antes de executá-lo, como se tivesse sido digitado. Cmd só
# mostra e devolve o comando; quem executa é o próprio script (". (Cmd '...')",
# ver _no_escopo_do_script), para as variáveis criadas ($auth, $h) continuarem
# valendo nos comandos seguintes.
PRELUDIO = r'''
$PSStyle.OutputRendering = 'Ansi'
function Cmd([string]$texto) {
  Write-Host ""
  Write-Host ("PS " + (Get-Location).Path.Replace('/home/user/','~/') + "> ") -NoNewline -ForegroundColor Green
  Write-Host $texto -ForegroundColor Yellow
  return [scriptblock]::Create($texto)
}
function Entrar { (Invoke-RestMethod -Uri "http://localhost:4000/auth/login" -Method Post -ContentType "application/json" -Body '{"usuario":"ana","senha":"senha-ana"}').token }
Set-Location /home/user/ICEIBank-PUC-Minas
'''


def _no_escopo_do_script(script: str) -> str:
    """`Cmd '...'` vira `. (Cmd '...')` (e o mesmo para os here-strings @'...'@)."""
    saida = []
    dentro = False
    for linha in script.split("\n"):
        if linha.startswith("Cmd @'"):
            linha, dentro = ". (" + linha, True
        elif dentro and linha.startswith("'@"):
            linha, dentro = "'@)" + linha[2:], False
        elif linha.startswith("Cmd '"):
            linha = ". (" + linha.rstrip() + ")"
        saida.append(linha)
    return "\n".join(saida)


def xterm(titulo: str, geometria: str, comando: str, fs: int = 11) -> subprocess.Popen:
    return subprocess.Popen(["xterm", "-u8", "-T", titulo, "-geometry", geometria, "-fa", "DejaVu Sans Mono",
                             "-fs", str(fs), "-bg", "#0c0c0c", "-fg", "#e8e8e8", "-e", "bash", "-c", comando],
                            env=ENV_X, cwd=RAIZ)


def capturar(nome: str, script: str, espera: float, logs: str | None = None, largura_ps: str = "150x64+0+0") -> Path:
    """Roda `script` num PowerShell em xterm e, se pedido, um `docker compose logs -f`
    à direita; espera `espera` segundos e tira o print da tela inteira."""
    EVID.mkdir(parents=True, exist_ok=True)
    arq = Path(tempfile.mkstemp(suffix=".ps1")[1])
    arq.write_text(PRELUDIO + _no_escopo_do_script(script) + "\nStart-Sleep -Seconds 3600\n", encoding="utf-8")
    janelas = []
    if logs:
        janelas.append(xterm("docker compose logs -f", "112x64+1095+0",
                             f"docker compose logs -f --no-color --tail 0 {logs}", fs=9))
        time.sleep(1.5)
    janelas.append(xterm("Windows PowerShell", largura_ps,
                         f"env -u LC_ALL LANG=pt_BR.UTF-8 pwsh -NoProfile -File {arq}"))
    time.sleep(espera)
    destino = EVID / f"{nome}.png"
    subprocess.run(["import", "-window", "root", str(destino)], env=ENV_X, check=True)
    for j in janelas:
        j.terminate()
    subprocess.run(["pkill", "-f", str(arq)], capture_output=True)
    subprocess.run(["pkill", "-f", "docker compose logs -f"], capture_output=True)
    arq.unlink(missing_ok=True)
    print(f"print: {destino}")
    return destino


def fase1() -> None:
    compose("down", "-v", "--remove-orphans")
    compose("build")  # build pronto antes: a saída longa dele empurraria o Get-Date para fora da tela
    capturar("compose-up", r'''
Cmd 'Get-Date'
Cmd 'docker compose up --build -d 2>&1 | Select-Object -Last 7'
Start-Sleep -Seconds 4
Cmd 'docker compose ps'
Cmd 'Invoke-RestMethod -Uri "http://localhost:4002/bully/lider" | Format-List'
Cmd 'Get-Date'
''', espera=25)
    esperar_no_ar()
    esperar_lider(2)
    capturar("persistencia-volume", r'''
Cmd 'Get-Date'
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
Cmd 'Invoke-RestMethod -Uri "http://localhost:4000/contas" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"id":0,"nomeAluno":"Ana","saldoInicial":1000}'' | Format-List'
Cmd 'Invoke-RestMethod -Uri "http://localhost:4000/contas/0/depositar" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"valor":250}'' | Format-List'
Cmd 'docker compose restart agencia-0'
Cmd @'
{ESPERA}
'@
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
Cmd 'Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Method Get -Headers $auth | Format-List'
Cmd 'docker compose exec agencia-0 ls -la /dados'
Cmd 'Get-Date'
'''.replace("{ESPERA}", ESPERAR_AGENCIA.replace("{porta}", "4000")), espera=30)
    capturar("token-interno-401", r'''
Cmd 'Get-Date'
Cmd 'Invoke-RestMethod -Uri "http://localhost:4000/2pc/transacoes" -Method Get'
Write-Host ("StatusCode: " + [int]$Error[0].Exception.Response.StatusCode) -ForegroundColor Red
Cmd @'
{TOKEN}
'@
Cmd '$h = @{ "x-token-interno" = $env:TOKEN_INTERNO }'
Cmd 'Invoke-RestMethod -Uri "http://localhost:4000/2pc/transacoes" -Method Get -Headers $h | ConvertTo-Json'
Cmd 'Invoke-RestMethod -Uri "http://localhost:4001/bully/eleicao" -Method Post -ContentType "application/json" -Body ''{"origemId":0,"vetorEnvio":[0,0,0]}'' '
Write-Host ("StatusCode: " + [int]$Error[0].Exception.Response.StatusCode) -ForegroundColor Red
Cmd 'Invoke-RestMethod -Uri "http://localhost:4001/bully/lider" | Format-List'
'''.replace("{TOKEN}", CARREGAR_TOKEN), espera=14)


SALDOS = r'''
Cmd '$a1 = @{ Authorization = "Bearer $((Invoke-RestMethod -Uri "http://localhost:4001/auth/login" -Method Post -ContentType "application/json" -Body ''{"usuario":"ana","senha":"senha-ana"}'').token)" }'
Cmd '@((Invoke-RestMethod -Uri "http://localhost:4000/contas/0" -Headers $auth), (Invoke-RestMethod -Uri "http://localhost:4001/contas/1" -Headers $a1)) | Format-Table id, saldo, reservado, disponivel'
'''

LOGS_2PC = "agencia-0 agencia-1 agencia-2 2>&1 | grep --line-buffered -E '2PC_|FALHA'"


def _contas_fase3() -> None:
    import httpx

    from compose import login, subir_do_zero, url
    subir_do_zero()
    esperar_lider(2)
    for c, saldo in ((0, 1000), (1, 500)):
        httpx.post(f"{url(c % 3)}/contas", json={"id": c, "nomeAluno": "Ana", "saldoInicial": saldo},
                   headers=login(c % 3))


def fase3() -> None:
    _contas_fase3()
    capturar("2pc-commit", largura_ps="120x64+0+0", script=r'''
Cmd 'Get-Date'
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
''' + SALDOS + r'''
Cmd 'Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":100}'' | Format-List txId, resultado, coordenador, mensagem'
''' + SALDOS + "\nCmd 'Get-Date'\n", espera=18, logs=LOGS_2PC)
    capturar("2pc-abort", largura_ps="120x64+0+0", script=r'''
Cmd 'Get-Date'
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
''' + SALDOS + r'''
Cmd 'try { Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":5000}'' } catch { "StatusCode: " + [int]$_.Exception.Response.StatusCode; $_.ErrorDetails.Message | ConvertFrom-Json | Format-List txId, resultado, motivos, coordenador, detail }'
''' + SALDOS + "\nCmd 'Get-Date'\n", espera=18, logs=LOGS_2PC)


if __name__ == "__main__":
    {"fase1": fase1, "fase3": fase3}[sys.argv[1]]()
