"""Sprint 3, Parte C: histórico de lideranças, a partir dos logs das 3 agências.

É o equivalente em Python do historico-lideranca.js do roteiro. Lê os arquivos
data/eventos-*.jsonl, separa os eventos da eleição de líder (Bully) e imprime duas
partes:

1. O histórico de eventos de eleição, um por linha.
2. A linha do tempo de líderes, montada a partir dos TORNOU_LIDER: quem virou
   líder, a partir de quando e em qual época. Ela é ordenada pela época, não pelo
   vetor. Dois TORNOU_LIDER de agências diferentes costumam ser concorrentes (por
   exemplo, a agência que volta e se elege antes de receber qualquer mensagem das
   outras), e aí o vetor não diz qual veio primeiro. A época cresce a cada nova
   líder no sistema inteiro, então ela dá a ordem das lideranças.

Duas diferenças em relação ao script do roteiro:

- Ordem. O roteiro ordena pela hora de parede. Aqui o histórico usa a ordem do
  mesclar_logs.py (soma do vetor primeiro e hora de parede só para desempatar), e
  a linha do tempo de líderes usa a época (explicado abaixo). O
  Sprint 2 mostrou que a hora de parede de máquinas diferentes não garante a ordem
  causal, e o vetor garante: se um evento causou outro, ele vem antes.
- Mais informação. Os eventos extras deste projeto aparecem no histórico (por
  exemplo ELEICAO_ENVIADA, COORDENADOR_REJEITADO e LIDER_DIVERGENTE). No fim vem
  um resumo com a quantidade de eleições iniciadas e de trocas de liderança, que é
  o número pedido na pergunta 7.3.

Uso:
    python historico_lideranca.py
"""
import os
import sys

from mesclar_logs import mesclar
from src.services.bully import TIPOS_BULLY

_DIR_DADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def eventos_de_eleicao(pasta_dados: str = _DIR_DADOS) -> list[dict]:
    """Eventos do Bully das 3 agências, em ordem causal (a mesma do mesclar_logs)."""
    return [e for e in mesclar(pasta_dados) if e["tipo"] in TIPOS_BULLY]


def linha_do_tempo_de_lideres(eventos: list[dict]) -> list[dict]:
    """Um item por TORNOU_LIDER: {idAgencia, epoca, horaParede}, em ordem de época."""
    itens = [
        {
            "idAgencia": e["detalhes"]["idAgencia"],
            "epoca": e["detalhes"].get("epoca"),
            "horaParede": e["horaParede"],
        }
        for e in eventos
        if e["tipo"] == "TORNOU_LIDER"
    ]
    return sorted(itens, key=lambda x: (x["epoca"] if isinstance(x["epoca"], int) else -1, x["horaParede"]))


def trocas_de_lideranca(lideres: list[dict]) -> int:
    """Quantas vezes a líder mudou de agência. A mesma agência se reelegendo
    várias vezes seguidas não conta como troca."""
    return sum(1 for a, b in zip(lideres, lideres[1:]) if a["idAgencia"] != b["idAgencia"])


def main() -> None:
    eventos = eventos_de_eleicao()
    if not eventos:
        print("Nenhum evento de eleição em data/. Suba as agências primeiro.")
        sys.exit(0)

    print("=== Histórico de eventos de eleição ===")
    for e in eventos:
        print(f"({e['horaParede']}) [{e['agencia']}] {e['tipo']} {e['timestampVetorial']}", e["detalhes"])

    lideres = linha_do_tempo_de_lideres(eventos)
    print("\n=== Linha do tempo de líderes ===")
    for item in lideres:
        print(f"A partir de {item['horaParede']}: Agência {item['idAgencia']} é a líder (época {item['epoca']})")

    iniciadas = sum(1 for e in eventos if e["tipo"] == "ELEICAO_INICIADA")
    quedas = sum(1 for e in eventos if e["tipo"] == "LIDER_NAO_RESPONDEU")
    print("\n=== Resumo ===")
    print(f"Eleições iniciadas: {iniciadas}")
    print(f"TORNOU_LIDER: {len(lideres)} (trocas de agência líder: {trocas_de_lideranca(lideres)})")
    print(f"Quedas de líder detectadas pelo heartbeat (LIDER_NAO_RESPONDEU): {quedas}")
    if lideres:
        print(f"Líder mais recente: Agência {lideres[-1]['idAgencia']} (época {lideres[-1]['epoca']})")


if __name__ == "__main__":
    main()
