"""Configuração da agência: particionamento de contas, portas e autenticação.

As 3 agências usam este mesmo arquivo (o mesmo código roda 3 vezes, identificado
pela variável de ambiente AGENCIA_ID). Por isso o segredo do JWT e a lista de
usuários precisam ser iguais nas três. Só assim um usuário consegue logar em
qualquer agência que ele use como porta de entrada.
"""
import os

from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

# OFFSET pessoal (dois últimos dígitos da matrícula/RA), pela variável de ambiente;
# só é preciso numa máquina compartilhada do laboratório.
OFFSET = int(os.environ.get("OFFSET", "0"))

NUMERO_AGENCIAS = 3
# Sprint 4 (seção 5.1): nos containers a porta base vem de PORTA_BASE.
PORTA_BASE = int(os.environ.get("PORTA_BASE") or 4000 + OFFSET)

# Sprint 4: AGENCIAS_HOSTS="agencia-0,agencia-1,agencia-2" (como no roteiro), para
# as agências se enxergarem pelo nome do serviço dentro do docker compose.
_HOSTS = [h.strip() for h in os.environ.get("AGENCIAS_HOSTS", "").split(",") if h.strip()]


def _host(id_agencia: int) -> str:
    # Deixa cada agência ser alcançada por um host diferente (por exemplo, dentro
    # de containers, pelo nome do serviço). Fora do Docker o padrão é localhost.
    # 127.0.0.1 e não "localhost": no Windows, "localhost" pode resolver primeiro
    # para o IPv6 (::1), mas o uvicorn só ouve no IPv4. Cada conexão perderia tempo
    # nessa tentativa, e o Bully tem timeout de 1 s.
    if os.environ.get(f"AGENCIA_{id_agencia}_HOST"):
        return os.environ[f"AGENCIA_{id_agencia}_HOST"]
    if len(_HOSTS) == NUMERO_AGENCIAS:
        return _HOSTS[id_agencia]
    return "127.0.0.1"


# AGENCIA_URL_<id> sobrescreve a URL inteira de uma agência (seção 5.1: útil na
# nuvem, onde cada agência tem uma URL pública própria).
AGENCIAS = [
    {"id": i, "url": os.environ.get(f"AGENCIA_URL_{i}") or f"http://{_host(i)}:{PORTA_BASE + i}"}
    for i in range(NUMERO_AGENCIAS)
]


def agencia_responsavel(id_conta: int) -> int:
    """Retorna o id da agência dona da conta (partição, não replicação).

    conta 0 -> Agência 0, conta 1 -> Agência 1, conta 2 -> Agência 2,
    conta 3 -> de volta à Agência 0, e assim por diante.
    """
    return id_conta % NUMERO_AGENCIAS


def url_agencia(id_agencia: int) -> str:
    return next(a["url"] for a in AGENCIAS if a["id"] == id_agencia)


# ---------------------------------------------------------------------------
# Autenticação (Parte F)
# ---------------------------------------------------------------------------

# Segredo compartilhado entre as 3 agências para assinar os tokens. Vem do .env
# (JWT_SECRET). O docker compose exige a variável (Sprint 4): sem ela, qualquer
# um que leia este arquivo no Git conseguiria assinar um token de operador. O
# valor padrão abaixo só vale para rodar as agências direto com o uvicorn e para
# os testes.
JWT_SECRET = os.environ.get("JWT_SECRET", "iceibank-sprint1-segredo-compartilhado")
JWT_ALGORITMO = "HS256"

# Expiração do token de usuário (em minutos).
TOKEN_USUARIO_MINUTOS = int(os.environ.get("TOKEN_USUARIO_MINUTOS", "30"))



def token_interno() -> str:
    """Segredo compartilhado entre as agências (Sprint 4, seção 5.5), enviado no
    cabeçalho x-token-interno em todas as rotas internas (Bully e 2PC).

    Substitui o token de serviço JWT do Sprint 3 (decisão S4-D4). É lido na hora
    da chamada porque o .env da raiz é carregado depois da importação deste
    módulo. Sem ele a agência não sobe (main.criar_app)."""
    return os.environ.get("TOKEN_INTERNO", "")


# ---------------------------------------------------------------------------
# Eleição de líder - Bully (Sprint 3)
# ---------------------------------------------------------------------------
# Os mesmos valores do roteiro: timeout de 1 s e heartbeat a cada 3 s. O atraso
# inicial espera o uvicorn abrir a porta antes da primeira eleição (o lifespan
# roda antes do socket estar ouvindo).
# Podem ser trocados por variável de ambiente para experimentar (pergunta 6.4-1:
# heartbeat de 100 ms ou de 60 s), mas o padrão é o do roteiro.
BULLY_TIMEOUT_S = float(os.environ.get("BULLY_TIMEOUT_S", "1.0"))
BULLY_HEARTBEAT_S = float(os.environ.get("BULLY_HEARTBEAT_S", "3.0"))
BULLY_ATRASO_INICIAL_S = 0.5

# Renúncia da líder (funcionalidade adicional, decisão D23): por quanto tempo a
# agência que renunciou recusa a liderança, e quanto tempo depois disso ela aceita
# um novo pedido (evita um operador fazendo a liderança "piscar").
BULLY_RENUNCIA_S = float(os.environ.get("BULLY_RENUNCIA_S", "15"))
BULLY_RENUNCIA_INTERVALO_S = float(os.environ.get("BULLY_RENUNCIA_INTERVALO_S", "30"))

# ---------------------------------------------------------------------------
# Sincronização offline (Sprint 3, Parte E)
# ---------------------------------------------------------------------------
# "conta" (padrão, decisão D21): o /sincronizar compara com o vetor da conta.
# "agencia": compara com o vetor da agência inteira, como no exemplo do roteiro.
# Serve só para mostrar a diferença na pergunta 9.6-2.
SYNC_VETOR = os.environ.get("SYNC_VETOR", "conta")

# Uso Argon2id como único algoritmo de hash de senha (é o que o FastAPI/pwdlib
# recomenda hoje, resistente a ataque com GPU). Coloco ele direto, sem bcrypt,
# porque o projeto nunca gera hash antigo.
_hasher = PasswordHash((Argon2Hasher(),))

# Lista de usuários fixa, igual nas 3 agências. As senhas ficam só como hash,
# nunca em texto puro. Esses usuários são os donos das contas, e é o vínculo
# conta/dono que permite a autorização por posse.
#
# Sprint 3 (decisão D26): o "operador" não tem contas, mas tem o papel que permite
# pedir a renúncia da líder. O papel vai no token (claim "papel").
USUARIOS = {
    "ana": {"nome": "Ana", "senha_hash": _hasher.hash("senha-ana"), "papel": "cliente"},
    "bruno": {"nome": "Bruno", "senha_hash": _hasher.hash("senha-bruno"), "papel": "cliente"},
    "carla": {"nome": "Carla", "senha_hash": _hasher.hash("senha-carla"), "papel": "cliente"},
    "operador": {"nome": "Operador", "senha_hash": _hasher.hash("senha-operador"), "papel": "operador"},
}


def verificar_senha(senha: str, senha_hash: str) -> bool:
    return _hasher.verify(senha, senha_hash)
