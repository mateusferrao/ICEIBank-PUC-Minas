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
    """`Cmd '...'` vira `. (Cmd '...') | Out-Host` (e o mesmo para os here-strings
    @'...'@). O Out-Host mostra a saída na hora: sem ele, o PowerShell segura a
    formatação da última saída enquanto o script segue (o Start-Sleep do fim), e
    o Get-Date final não aparecia no print."""
    saida = []
    dentro = False
    for linha in script.split("\n"):
        if linha.startswith("Cmd @'"):
            linha, dentro = ". (" + linha, True
        elif dentro and linha.startswith("'@"):
            linha, dentro = "'@) | Out-Host" + linha[2:], False
        elif linha.startswith("Cmd '"):
            linha = ". (" + linha.rstrip() + ") | Out-Host"
        saida.append(linha)
    return "\n".join(saida)


def xterm(titulo: str, geometria: str, comando: str, fs: int = 11) -> subprocess.Popen:
    return subprocess.Popen(["xterm", "-u8", "-T", titulo, "-geometry", geometria, "-fa", "DejaVu Sans Mono",
                             "-fs", str(fs), "-bg", "#0c0c0c", "-fg", "#e8e8e8", "-e", "bash", "-c", comando],
                            env=ENV_X, cwd=RAIZ)


def capturar(nome: str, script: str, espera: float, logs: str | None = None, largura_ps: str = "150x64+0+0",
             fs: int = 11) -> Path:
    """Roda `script` num PowerShell em xterm e, se pedido, um `docker compose logs -f`
    à direita; espera `espera` segundos e tira o print da tela inteira."""
    EVID.mkdir(parents=True, exist_ok=True)
    arq = Path(tempfile.mkstemp(suffix=".ps1")[1])
    arq.write_text(PRELUDIO + _no_escopo_do_script(script) + "\nStart-Sleep -Seconds 3600\n", encoding="utf-8")
    janelas = []
    if logs:
        janelas.append(xterm("docker compose logs -f", "100x64+1095+0",  # 100 colunas: cabe até a borda da tela (fonte 9)
                             f"docker compose logs -f --no-color --tail 0 {logs}", fs=9))
        time.sleep(1.5)
    janelas.append(xterm("Windows PowerShell", largura_ps,
                         f"env -u LC_ALL LANG=pt_BR.UTF-8 pwsh -NoProfile -File {arq}", fs=fs))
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


LOGS_FALHA = "agencia-0 agencia-1 agencia-2 2>&1 | grep --line-buffered -E '2PC_|FALHA|BULLY_NOVO_LIDER|Application startup'"


LOGIN_DUPLO = r"""
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
""" + SALDOS.split("\n")[1] + "\n"
TABELA = SALDOS.split("\n")[2] + "\n"


def _contas_fase4() -> None:
    import httpx

    from compose import login, subir_do_zero, url
    subir_do_zero()
    esperar_lider(2)
    for c, saldo in ((0, 1000), (1, 500)):
        httpx.post(f"{url(c % 3)}/contas", json={"id": c, "nomeAluno": "Ana", "saldoInicial": saldo},
                   headers=login(c % 3))


def _recriar_sem_falhas() -> None:
    compose("up", "-d", "agencia-0", "agencia-1", "agencia-2")
    esperar_no_ar()
    esperar_lider(2, timeout=40)


def fase4() -> None:
    _contas_fase4()
    # 8.2: a agência 0 (participante do débito) cai depois de gravar o voto SIM.
    capturar("falha-participante", largura_ps="132x72+0+0", fs=10, logs=LOGS_FALHA, espera=54, script=r"""
Cmd 'Get-Date'
Cmd '$env:FALHA_2PC_0 = "participante-apos-votar"'
Cmd 'docker compose up -d agencia-0 2>&1 | Select-Object -Last 1'
Cmd @'
{ESPERA0}
'@
Cmd 'docker compose exec agencia-0 sh -c "rm -f /dados/falha-*"'
""".replace("{ESPERA0}", ESPERAR_AGENCIA.replace("{porta}", "4000")) + LOGIN_DUPLO + TABELA + r"""
Cmd 'try { Invoke-RestMethod -Uri "http://localhost:4001/transferencias" -Method Post -ContentType "application/json" -Headers $a1 -Body ''{"idOrigem":0,"idDestino":1,"valor":70}'' } catch { "StatusCode: " + [int]$_.Exception.Response.StatusCode; $_.ErrorDetails.Message | ConvertFrom-Json | Format-List resultado, motivos, coordenador }'
Cmd 'Start-Sleep -Seconds 12; docker compose ps agencia-0 --format "table {{.Service}}\t{{.Status}}"'
""" + TABELA + r"""
Cmd 'Remove-Item Env:FALHA_2PC_0'
Cmd 'Get-Date'
""")
    _recriar_sem_falhas()
    # 8.3: a líder 2 cai depois dos votos SIM, antes de gravar a decisão.
    capturar("falha-coordenador", largura_ps="132x72+0+0", fs=10, logs=LOGS_FALHA, espera=58, script=r"""
Cmd 'Get-Date'
Cmd '$env:FALHA_2PC_2 = "coordenador-antes-de-decidir"'
Cmd 'docker compose up -d agencia-2 2>&1 | Select-Object -Last 1'
Cmd @'
{ESPERA2}
'@
Cmd 'docker compose exec agencia-2 sh -c "rm -f /dados/falha-*"'
Cmd 'Start-Sleep -Seconds 4; (Invoke-RestMethod -Uri "http://localhost:4000/bully/lider").liderAtual'
""".replace("{ESPERA2}", ESPERAR_AGENCIA.replace("{porta}", "4002")) + LOGIN_DUPLO + TABELA + r"""
Cmd 'try { Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":40}'' } catch { "StatusCode: " + [int]$_.Exception.Response.StatusCode; ($_.ErrorDetails.Message | ConvertFrom-Json).detail }'
Cmd 'Start-Sleep -Seconds 8; docker compose ps agencia-2 --format "table {{.Service}}\t{{.Status}}"'
""" + TABELA + r"""
Cmd 'Remove-Item Env:FALHA_2PC_2'
Cmd 'Get-Date'
""")
    _recriar_sem_falhas()
    # 8.5: a mesma queda, mas a líder não volta (restart desligado só para o cenário).
    compose("up", "-d", "agencia-2", env={"FALHA_2PC_2": "coordenador-antes-de-decidir"})
    esperar_no_ar()
    compose("exec", "-T", "agencia-2", "sh", "-c", "rm -f /dados/falha-*")
    esperar_lider(2, timeout=40)
    capturar("bloqueio", largura_ps="132x72+0+0", fs=10, logs=LOGS_FALHA, espera=68, script=r"""
Cmd 'Get-Date'
Cmd 'docker update --restart=no $(docker compose ps -aq agencia-2) | Out-Null'
""" + LOGIN_DUPLO + r"""Cmd 'try { Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":60}'' -TimeoutSec 30 } catch { "StatusCode: " + [int]$_.Exception.Response.StatusCode; ($_.ErrorDetails.Message | ConvertFrom-Json).detail }'
Cmd 'docker compose ps -a agencia-2 --format "table {{.Service}}\t{{.Status}}"'
Cmd 'Start-Sleep -Seconds 6'
""" + TABELA + r"""
Cmd 'try { Invoke-RestMethod -Uri "http://localhost:4000/contas/0/sacar" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"valor":1000}'' } catch { "StatusCode: " + [int]$_.Exception.Response.StatusCode; ($_.ErrorDetails.Message | ConvertFrom-Json).detail }'
Cmd 'docker update --restart=on-failure $(docker compose ps -aq agencia-2) | Out-Null; docker compose start agencia-2'
Cmd @'
{ESPERA2}
'@
Cmd 'Start-Sleep -Seconds 4'
""".replace("{ESPERA2}", ESPERAR_AGENCIA.replace("{porta}", "4002")) + TABELA + "\nCmd 'Get-Date'\n")
    subprocess.run(["docker", "update", "--restart=on-failure", compose("ps", "-aq", "agencia-2").strip()],
                   capture_output=True)
    _recriar_sem_falhas()
    # 9.2: transacoes.py durante um bloqueio (8.5) e depois de uma transferência bem-sucedida.
    _contas_fase4()
    capturar("transacoes-js", largura_ps="190x84+0+0", fs=9, espera=75, script=r"""
Cmd 'Get-Date'
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
Cmd '$env:FALHA_2PC_2 = "coordenador-antes-de-decidir"; docker compose up -d agencia-2 2>&1 | Select-Object -Last 1'
Cmd @'
{ESPERA2}
'@
Cmd 'docker compose exec agencia-2 sh -c "rm -f /dados/falha-*"; docker update --restart=no $(docker compose ps -aq agencia-2) | Out-Null; Start-Sleep -Seconds 4'
Cmd 'try { Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":60}'' -TimeoutSec 30 } catch { "StatusCode: " + [int]$_.Exception.Response.StatusCode }'
Cmd 'Start-Sleep -Seconds 3; Push-Location agencia; .venv/bin/python transacoes.py; Pop-Location'
Cmd 'docker update --restart=on-failure $(docker compose ps -aq agencia-2) | Out-Null; docker compose start agencia-2 2>&1 | Select-Object -Last 1'
Cmd @'
{ESPERA2}
'@
Cmd 'Start-Sleep -Seconds 6; Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":25}'' | Format-List txId, resultado, coordenador'
Cmd 'Push-Location agencia; .venv/bin/python transacoes.py; Pop-Location'
Cmd 'Remove-Item Env:FALHA_2PC_2; Get-Date'
""".replace("{ESPERA2}", ESPERAR_AGENCIA.replace("{porta}", "4002")))
    subprocess.run(["docker", "update", "--restart=on-failure", compose("ps", "-aq", "agencia-2").strip()],
                   capture_output=True)
    _recriar_sem_falhas()

# ---------------------------------------------------------------- Fase 5 (Parte F)
NUVEM = ["-f", "docker-compose.yml", "-f", "e2e/validacao/compose.nuvem.yml", "--profile", "nuvem"]
API_COMPROVANTES = "http://localhost:4566/_aws/execute-api/iceibank/prod/comprovantes"


def _nuvem_do_zero(outbox: str = "0") -> None:
    """Sobe agências + LocalStack (o override de validação só existe aqui, fora da
    tela), cria os recursos com o init.sh e as contas 0 e 1."""
    import httpx

    from compose import login, url
    os.environ["SNS_TOPIC_ARN"] = "arn:aws:sns:us-east-1:000000000000:iceibank-transferencias-concluidas"
    # Prints da Parte F no modo do roteiro (OUTBOX=0); o da funcionalidade adicional, com o outbox.
    os.environ["OUTBOX"] = outbox
    compose("down", "-v", "--remove-orphans", checar=False)
    compose(*NUVEM, "down", "-v", "--remove-orphans", checar=False)
    subprocess.run(["pwsh", "-NoProfile", "-File", "serverless/empacotar.ps1"], cwd=RAIZ, capture_output=True)
    compose(*NUVEM, "up", "--build", "-d")
    esperar_no_ar()
    esperar_lider(2, timeout=60)
    for _ in range(90):
        try:
            if httpx.get("http://localhost:4566/_localstack/health", timeout=3).json()["services"].get("lambda"):
                break
        except (httpx.HTTPError, ValueError, KeyError):
            pass
        time.sleep(2)
    subprocess.run(["docker", "compose", "exec", "-T", "localstack", "sh", "/scripts/init.sh"], cwd=RAIZ,
                   capture_output=True, timeout=600)
    for c, saldo in ((0, 1000), (1, 500)):
        httpx.post(f"{url(c % 3)}/contas", json={"id": c, "nomeAluno": "Ana", "saldoInicial": saldo},
                   headers=login(c % 3))


def fase5() -> None:
    _nuvem_do_zero()
    capturar("localstack-saude", largura_ps="150x64+0+0", espera=22, script=r"""
Cmd 'Get-Date'
Cmd 'docker compose --profile nuvem ps --format "table {{.Service}}\t{{.Image}}\t{{.Status}}"'
Cmd '(Invoke-RestMethod -Uri "http://localhost:4566/_localstack/health").services | Select-Object sns, sqs, lambda, s3, dynamodb, apigateway, iam, logs | Format-List'
Cmd 'Invoke-RestMethod -Uri "http://localhost:4566/_localstack/info" | Format-List version, edition, is_license_activated'
Cmd 'Get-Date'
""")
    # A 1ª execução da Lambda é lenta (partida a frio): o print espera o comprovante aparecer.
    capturar("comprovante-s3-dynamo", largura_ps="190x80+0+0", fs=10, espera=70, script=r"""
Cmd 'Get-Date'
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
Cmd '$tr = Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":100}''; $tr | Format-List txId, resultado, coordenador'
Cmd 'try { Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":5000}'' } catch { $ab = $_.ErrorDetails.Message | ConvertFrom-Json; "StatusCode: " + [int]$_.Exception.Response.StatusCode + "  txId: " + $ab.txId + "  resultado: " + $ab.resultado }'
Cmd 'do { Start-Sleep -Seconds 2 } until ([int](docker compose exec localstack awslocal dynamodb scan --table-name comprovantes --select COUNT --query Count --output text) -ge 2)'
Cmd 'docker compose exec localstack awslocal s3 ls s3://iceibank-comprovantes/comprovantes/'
Cmd 'docker compose exec localstack awslocal s3 cp "s3://iceibank-comprovantes/comprovantes/$($tr.txId).json" -'
Cmd 'docker compose exec localstack awslocal dynamodb scan --table-name comprovantes --query "Items[].{txId:txId.S,resultado:resultado.S,valor:valor.N,origem:idOrigem.N,destino:idDestino.N,emitidoEm:emitidoEm.S}" --output table'
Cmd 'Get-Date'
""")
    capturar("api-comprovante", largura_ps="150x64+0+0", espera=20, script=r"""
Cmd 'Get-Date'
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
Cmd '$tr = Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":25}''; $tr.txId'
Cmd 'do { Start-Sleep -Seconds 2 } until ([int](docker compose exec localstack awslocal dynamodb scan --table-name comprovantes --select COUNT --query Count --output text) -ge 3)'
Cmd '$c = Invoke-RestMethod -Uri "{API}/$($tr.txId)"; $c.indice | Format-List; $c.comprovante | Format-List'
Cmd 'try { Invoke-RestMethod -Uri "{API}/00000000-0000-0000-0000-000000000000" } catch { "StatusCode: " + [int]$_.Exception.Response.StatusCode; $_.ErrorDetails.Message | ConvertFrom-Json | Format-List }'
Cmd 'Get-Date'
""".replace("{API}", API_COMPROVANTES))
    capturar("nuvem-fora-do-ar", largura_ps="132x72+0+0", fs=10, espera=75,
             logs="agencia-2 2>&1 | grep --line-buffered -E 'NUVEM_|2PC_DECISAO_'", script=r"""
Cmd 'Get-Date'
Cmd 'docker compose stop localstack'
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
Cmd 'Measure-Command { $script:tr = Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":10}'' } | Select-Object TotalSeconds'
Cmd '$tr | Format-List txId, resultado, mensagem'
Cmd 'Start-Sleep -Seconds 3; docker compose logs agencia-2 | Select-String "NUVEM_PUBLICACAO_FALHOU"'
Cmd 'docker compose start localstack'
Cmd 'do { Start-Sleep -Seconds 2 } until ($(try { (Invoke-RestMethod -Uri "http://localhost:4566/_localstack/health" -TimeoutSec 2).services.lambda } catch { $null }))'
Cmd 'docker compose exec localstack sh /scripts/init.sh'
Cmd 'try { Invoke-RestMethod -Uri "{API}/$($tr.txId)" } catch { "StatusCode: " + [int]$_.Exception.Response.StatusCode; $_.ErrorDetails.Message | ConvertFrom-Json | Format-List }'
Cmd 'Get-Date'
""".replace("{API}", API_COMPROVANTES))


def fase6() -> None:
    """Funcionalidade adicional (outbox): LocalStack parado -> a transferência
    conclui e o evento fica pendente no outbox -> LocalStack de volta + init.sh ->
    o comprovante aparece sozinho."""
    _nuvem_do_zero(outbox="1")
    capturar("funcionalidade-adicional", largura_ps="132x72+0+0", fs=10, espera=80,
             logs="agencia-2 2>&1 | grep --line-buffered -E 'NUVEM_|nuvem:'", script=r"""
Cmd 'Get-Date'
Cmd 'docker compose logs agencia-2 | Select-String "nuvem:"'
Cmd '$auth = @{ Authorization = "Bearer $(Entrar)" }'
Cmd 'docker compose stop localstack'
Cmd '$tr = Invoke-RestMethod -Uri "http://localhost:4000/transferencias" -Method Post -ContentType "application/json" -Headers $auth -Body ''{"idOrigem":0,"idDestino":1,"valor":40}''; $tr | Format-List txId, resultado'
Cmd 'Push-Location agencia; .venv/bin/python transacoes.py | Select-String "===|outbox|tentativas"; Pop-Location'
Cmd 'docker compose start localstack'
Cmd 'do { Start-Sleep -Seconds 2 } until ($(try { (Invoke-RestMethod -Uri "http://localhost:4566/_localstack/health" -TimeoutSec 2).services.lambda } catch { $null }))'
Cmd 'docker compose exec localstack sh /scripts/init.sh | Select-Object -Last 1'
Cmd 'do { Start-Sleep -Seconds 2 } until ($(try { Invoke-RestMethod -Uri "{API}/$($tr.txId)" } catch { $null }))'
Cmd '((Invoke-WebRequest -Uri "{API}/$($tr.txId)").Content | ConvertFrom-Json -AsHashtable).comprovante | ConvertTo-Json -Compress'
Cmd 'Push-Location agencia; $o = .venv/bin/python transacoes.py | Select-String "outbox"; Pop-Location; if ($o) { $o } else { "transacoes.py: nenhum evento pendente no outbox" }'
Cmd 'Get-Date'
""".replace("{API}", API_COMPROVANTES))


if __name__ == "__main__":
    {"fase1": fase1, "fase3": fase3, "fase4": fase4, "fase5": fase5, "fase6": fase6}[sys.argv[1]]()
