"""Gera, no README.md, a tabela das funcionalidades do Sprint 4 com um link para
a linha exata de cada implementação (o GitHub abre o arquivo na linha: `#L123`).

As linhas não são digitadas à mão: cada item diz o arquivo e um trecho único do
código, e o script procura a linha. Depois de mexer no código, rode de novo para
os links continuarem certos. Se um trecho não for encontrado, o script para com
erro, em vez de gerar um link errado.

Uso (da raiz do repositório):
    agencia/.venv/bin/python e2e/tabela_funcionalidades.py
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
README = RAIZ / "README.md"
INICIO = "<!-- funcionalidades-s4:inicio -->"
FIM = "<!-- funcionalidades-s4:fim -->"

S = "agencia/src/services/"
C = "agencia/src/controllers/"

# (parte do roteiro, funcionalidade, [(rótulo, arquivo, trecho), ...])
ITENS: list[tuple[str, str, list[tuple[str, str, str]]]] = [
    ("A (5)", "Estado durável gravado de forma atômica (temporário, fsync, `os.replace`, fsync da pasta)",
     [("`EstadoDuravel.salvar`", S + "armazenamento.py", "    def salvar(self)")]),
    ("A (5)", "Carga do estado na subida (contas, coordenações, participações, idempotência, outbox)",
     [("`EstadoDuravel.carregar`", S + "armazenamento.py", "    def carregar(self)")]),
    ("A (5)", "Pasta de dados configurável (`DATA_DIR`, volume `/dados` no container)",
     [("`diretorio_dados`", S + "armazenamento.py", "def diretorio_dados("),
      ("Dockerfile", "agencia/Dockerfile", "VOLUME /dados")]),
    ("A (5)", "Relógio vetorial restaurado do log e do estado ao subir",
     [("`main.py`", "agencia/src/main.py", "app.state.relogio.restaurar(vetor)"),
      ("`RelogioVetorial.restaurar`", S + "vetorial.py", "    def restaurar(")]),
    ("A (5)", "Saldo `reservado` e `disponivel` em cada conta",
     [("`conta_para_resposta`", C + "contas_controller.py", "def conta_para_resposta(")]),
    ("A (5)", "Saque acima do disponível: 422, dizendo quanto está reservado",
     [("`_aplicar`", C + "contas_controller.py", "reservados por uma transferência em andamento")]),
    ("A (5)", "Idempotência persistida (sobrevive ao reinício)",
     [("`Idempotencia.concluir`", S + "idempotencia.py", "    def concluir(")]),
    ("A (5)", "Rotas internas exigem `x-token-interno` (comparação em tempo constante)",
     [("`exigir_token_interno`", "agencia/src/security.py", "async def exigir_token_interno(")]),
    ("A (5)", "A agência não sobe sem `TOKEN_INTERNO`",
     [("`main.py`", "agencia/src/main.py", 'raise RuntimeError("Defina TOKEN_INTERNO')]),
    ("A (5)", "3 agências em containers, volume nomeado por agência e `restart: on-failure`",
     [("`docker-compose.yml`", "docker-compose.yml", "  agencia-0:"),
      ("volumes", "docker-compose.yml", "volumes:\n  dados-0:")]),
    ("A (5)", "Eventos do log gravados junto com o estado e escritos na subida se faltarem (extrato)",
     [("`salvar_com_log`", S + "armazenamento.py", "    def salvar_com_log("),
      ("`recuperar_log`", S + "armazenamento.py", "    def recuperar_log(")]),
    ("B (6)", "Rotas do participante: `/2pc/preparar`, `/2pc/decidir`, `/2pc/status`, `/2pc/transacoes`",
     [("`protocolo_controller.py`", C + "protocolo_controller.py", "async def preparar(")]),
    ("B (6)", "Preparar: confere posse e disponível, reserva e só então vota SIM",
     [("`Participante.preparar`", S + "participante.py", "    def preparar(self")]),
    ("B (6)", "Motivos do voto NÃO (saldo, conta inexistente, vínculo a outra coordenadora, conflito de vetor)",
     [("`_motivo_para_nao`", S + "participante.py", "    def _motivo_para_nao(")]),
    ("B (6)", "Decidir idempotente; ABORT desconhecido vira lápide",
     [("`Participante.decidir`", S + "participante.py", "    def decidir(self"),
      ("lápide", S + "participante.py", '"2PC_LAPIDE_ABORT"')]),
    ("B (6)", "Resolução de dúvida: pergunta à coordenadora gravada a cada 3 s (na hora, para o que veio do disco)",
     [("`resolver_em_duvida`", S + "participante.py", "    async def resolver_em_duvida("),
      ("na subida", S + "participante.py", "self._da_subida: set[str]")]),
    ("B/D", "Injeção de falhas (`FALHA_2PC`, 4 pontos, marcador por ponto)",
     [("`falhar`", S + "falhas.py", "def falhar("),
      ("compose", "docker-compose.yml", 'FALHA_2PC: "${FALHA_2PC_0:-}"')]),
    ("C (7)", "Transferência pública: qualquer agência aceita e encaminha à líder",
     [("`transferir`", C + "transferencias_controller.py", "async def transferir("),
      ("`_encaminhar`", C + "transferencias_controller.py", "async def _encaminhar(")]),
    ("C (7)", "txId estável a partir da `Idempotency-Key` (uuid5)",
     [("`derivar_tx_id`", S + "coordenador.py", "def derivar_tx_id(")]),
    ("C (7)", "Coordenação: PREPARANDO, votos em paralelo (2 s), decisão, entrega",
     [("`Coordenador.coordenar`", S + "coordenador.py", "    async def coordenar(self"),
      ("`_pedir_voto`", S + "coordenador.py", "    async def _pedir_voto(")]),
    ("C (7)", "Decisão durável (e o evento do outbox no mesmo `salvar()`)",
     [("`_decidir`", S + "coordenador.py", "    def _decidir(self")]),
    ("C (7)", "Reentrega da decisão a cada 3 s até todos confirmarem",
     [("`reentregar_pendentes`", S + "coordenador.py", "    async def reentregar_pendentes(")]),
    ("C (7)", "Recuperação na subida: PREPARANDO vira ABORT presumido",
     [("`recuperar`", S + "coordenador.py", "    def recuperar(self)"),
      ("chamada no `main.py`", "agencia/src/main.py", "_app.state.coordenador.recuperar()")]),
    ("C (7)", "Aborto presumido só vira resultado depois de entregue (outra líder pode ser a dona)",
     [("`_aborto_presumido_sem_confirmar`", S + "coordenador.py", "    def _aborto_presumido_sem_confirmar("),
      ("recusa VINCULADA", S + "coordenador.py", "aborto presumido recusado pelo participante")]),
    ("C (7)", "Delegação mútua entre duas coordenadoras vira ABORT definitivo",
     [("`_perguntar_status`", C + "transferencias_controller.py", "# Delegação mútua (auditoria final, bug 2)")]),
    ("C (7)", "Resultado incerto (503) e consulta ao `/2pc/status`",
     [("`_esperar_decisao`", C + "transferencias_controller.py", "async def _esperar_decisao("),
      ("`status_de`", S + "coordenador.py", "    def status_de(")]),
    ("C (7)", "Delegação quando um participante já está vinculado a outra coordenadora",
     [("`_delegar`", S + "coordenador.py", "    def _delegar(")]),
    ("C (7)", "Sincronização offline (tipo TRANSFERENCIA) também pelo 2PC",
     [("`sincronizar`", C + "contas_controller.py", "await transferencias_controller.executar(")]),
    ("C (7)", "Renúncia da líder recusada (409) com votação 2PC aberta",
     [("`ServicoBully.renunciar`", S + "bully.py", "Há uma transferência em votação (2PC)")]),
    ("E (9)", "Observabilidade: estado das transações 2PC das 3 agências",
     [("`transacoes.py`", "agencia/transacoes.py", "def mostrar(")]),
    ("F (10)", "Publicação da decisão no SNS (boto3 em thread, timeouts de 2 s)",
     [("`_publicar`", S + "eventos_nuvem.py", "    async def _publicar("),
      ("`_cliente_sns`", S + "eventos_nuvem.py", "def _cliente_sns(")]),
    ("F (10)", "LocalStack no compose (profile `nuvem`)",
     [("`docker-compose.yml`", "docker-compose.yml", "  localstack:")]),
    ("F (10)", "Recursos: SNS, SQS, S3, DynamoDB, IAM, Lambdas e API Gateway (idempotente)",
     [("`init.sh`", "localstack/init.sh", "awslocal sns create-topic"),
      ("API Gateway", "localstack/init.sh", "awslocal apigateway create-rest-api")]),
    ("F (10)", "Lambda `gerar-comprovante` (Node): S3 + DynamoDB condicional",
     [("`handler`", "serverless/gerar-comprovante/index.mjs", "export async function handler("),
      ("escrita condicional", "serverless/gerar-comprovante/index.mjs", "attribute_not_exists(txId)")]),
    ("F (10)", "Lambda `consultar-comprovante` (Python): 200, 404, 400",
     [("`handler`", "serverless/consultar-comprovante/lambda_function.py", "def handler(")]),
    ("F (10)", "Empacotamento das duas Lambdas",
     [("`empacotar.ps1`", "serverless/empacotar.ps1", "Compress-Archive -Path (Join-Path $PSScriptRoot 'gerar-comprovante/index.mjs')")]),
    ("Extra", "Outbox: entrada gravada junto com a decisão",
     [("`_decidir`", S + "coordenador.py", "estado.duravel.outbox[coord[\"txId\"]]")]),
    ("Extra", "Outbox: publicador que reenvia até o SNS aceitar",
     [("`_laco_outbox`", S + "eventos_nuvem.py", "    async def _laco_outbox("),
      ("`drenar`", S + "eventos_nuvem.py", "    async def drenar(")]),
    ("Extra", "Outbox: só publica se o tópico tem inscrição",
     [("`_enviar`", S + "eventos_nuvem.py", "list_subscriptions_by_topic")]),
    ("Extra", "Outbox: liga e desliga pela variável `OUTBOX`",
     [("`outbox_ligado`", S + "eventos_nuvem.py", "def outbox_ligado(")]),
    ("Extra", "Outbox visível no `/2pc/transacoes` e no `transacoes.py`",
     [("rota", C + "protocolo_controller.py", '"outbox": list('),
      ("`transacoes.py`", "agencia/transacoes.py", "[outbox]")]),
]


def linha(arquivo: str, trecho: str) -> int:
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    achados = texto.count(trecho)
    if achados != 1:
        sys.exit(f"{arquivo}: o trecho {trecho!r} aparece {achados} vez(es); precisa ser único")
    return texto[: texto.index(trecho)].count("\n") + 1


def tabela() -> str:
    linhas = ["| Parte | Funcionalidade | Implementação |", "|---|---|---|"]
    for parte, nome, links in ITENS:
        celulas = ", ".join(f"[{rotulo}]({arq}#L{linha(arq, trecho)})" for rotulo, arq, trecho in links)
        linhas.append(f"| {parte} | {nome} | {celulas} |")
    return "\n".join(linhas)


def main() -> None:
    readme = README.read_text(encoding="utf-8")
    if INICIO not in readme or FIM not in readme:
        sys.exit(f"README.md sem os marcadores {INICIO} / {FIM}")
    antes, resto = readme.split(INICIO, 1)
    _, depois = resto.split(FIM, 1)
    README.write_text(f"{antes}{INICIO}\n{tabela()}\n{FIM}{depois}", encoding="utf-8")
    print(f"README.md: {len(ITENS)} funcionalidades com link")


if __name__ == "__main__":
    main()
