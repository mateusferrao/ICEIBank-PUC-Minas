"""Sprint 3, Parte C: histórico de lideranças, a partir dos logs das 3 agências.

Equivalente em Python do historico-lideranca.js do roteiro. Lê os arquivos
data/eventos-*.jsonl e mostra três blocos:

1. Histórico de eventos de eleição, ordenado pela hora de parede, como no roteiro.
   As 3 agências rodam no mesmo PC, com o mesmo relógio, então essa ordem é a que
   a pessoa vê nos terminais. Como o Sprint 2 mostrou que hora de parede não
   garante causalidade, o script também confere, com o relógio vetorial, se algum
   evento aparece antes de outro que o causou e informa quantas "inversões
   causais" encontrou (o esperado é 0).
2. Linha do tempo de líderes, a partir dos TORNOU_LIDER, com as quedas
   (LIDER_NAO_RESPONDEU) no meio. É ordenada pela época de liderança: dois
   TORNOU_LIDER de agências diferentes podem ser concorrentes, e a época cresce a
   cada nova liderança no sistema inteiro. Quando a mesma agência se reelege, a
   linha diz "reeleita".
3. Resumo, com a "tempestade" da subida separada do resto. É o número pedido na
   pergunta 7.3: quantas vezes a liderança mudou de mãos e quantas mensagens isso
   custou.

Por padrão, ELEICAO_ENVIADA e COORDENADOR_ENVIADO não aparecem no histórico,
porque repetem ELEICAO_INICIADA e TORNOU_LIDER. Para ver tudo, use --completo.

Uso:
    python historico_lideranca.py [--completo]
"""
import json
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from mesclar_logs import mesclar
from src.services.bully import TIPOS_BULLY
from src.services.vetorial import comparar

# Sprint 4: a pasta vem de DATA_DIR (a mesma das agências). Com as agências em
# containers, cada log fica no volume da agência; copie-os para uma pasta com
# `docker compose cp agencia-N:/dados/eventos-agencia-N.jsonl <pasta>` e rode com
# DATA_DIR=<pasta>.
_DIR_DADOS = os.environ.get("DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_FUSO = ZoneInfo(os.environ.get("TZ_HISTORICO", "America/Sao_Paulo"))
_DE_ENVIO = ("ELEICAO_ENVIADA", "COORDENADOR_ENVIADO")


def eventos_de_eleicao(pasta_dados: str = _DIR_DADOS) -> list[dict]:
    """Eventos do Bully das 3 agências, ordenados pela hora de parede."""
    eventos = [e for e in mesclar(pasta_dados) if e["tipo"] in TIPOS_BULLY]
    return sorted(eventos, key=lambda e: (e["horaParede"], e["agencia"]))


def inversoes_causais(eventos: list[dict]) -> int:
    """Pares em que um evento aparece ANTES de outro que, pelo vetor, o causou."""
    return sum(
        1
        for i in range(len(eventos))
        for j in range(i + 1, len(eventos))
        if comparar(eventos[j]["timestampVetorial"], eventos[i]["timestampVetorial"]) == "ANTES"
    )


def linha_do_tempo_de_lideres(eventos: list[dict]) -> list[dict]:
    """Um item por TORNOU_LIDER: {idAgencia, epoca, horaParede}, em ordem de época."""
    itens = [
        {"idAgencia": e["detalhes"]["idAgencia"], "epoca": e["detalhes"].get("epoca"), "horaParede": e["horaParede"]}
        for e in eventos
        if e["tipo"] == "TORNOU_LIDER"
    ]
    return sorted(itens, key=lambda x: (x["epoca"] if isinstance(x["epoca"], int) else -1, x["horaParede"]))


def trocas_de_lideranca(lideres: list[dict]) -> int:
    """Quantas vezes a líder mudou de agência. A mesma agência se reelegendo
    várias vezes seguidas não conta como troca."""
    return sum(1 for a, b in zip(lideres, lideres[1:]) if a["idAgencia"] != b["idAgencia"])


def tempestade_da_subida(eventos: list[dict]) -> list[dict]:
    """Eventos da subida, até a primeira queda detectada pelo heartbeat."""
    fim = next((k for k, e in enumerate(eventos) if e["tipo"] in ("LIDER_NAO_RESPONDEU", "LIDER_RENUNCIOU")),
               len(eventos))
    return eventos[:fim]


def _qtd(n: int, um: str, varios: str) -> str:
    return f"{n} {um if n == 1 else varios}"


def _hora(iso: str) -> str:
    return datetime.fromisoformat(iso).astimezone(_FUSO).strftime("%H:%M:%S.%f")[:-3]


def _linha_de_lideres(eventos: list[dict]) -> list[str]:
    """Líderes (em ordem de época) com as quedas e as renúncias encaixadas pela hora
    de parede."""
    lideres = linha_do_tempo_de_lideres(eventos)
    marcos = []
    for lider, hora in {(e["detalhes"]["liderAtual"], e["horaParede"][:19]) for e in eventos
                        if e["tipo"] == "LIDER_NAO_RESPONDEU"}:
        quem = sorted({e["agencia"] for e in eventos if e["tipo"] == "LIDER_NAO_RESPONDEU"
                       and e["horaParede"][:19] == hora})
        marcos.append((hora, f"  {_hora(hora + '+00:00')}  queda: {', '.join(quem)} não ouviu a líder {lider}"))
    for e in eventos:
        if e["tipo"] == "LIDER_RENUNCIOU":
            d = e["detalhes"]
            # Hora completa (a renúncia tem um instante exato, ao contrário das quedas,
            # que são agrupadas pelo segundo em que as agências perceberam).
            marcos.append((e["horaParede"],
                           f"  {_hora(e['horaParede'])}  renúncia: Agência {d['idAgencia']} deixou a liderança da "
                           f"época {d['epoca']} (pedido de {d.get('operador', '?')}, recusa por "
                           f"{d.get('recusaSegundos', '?')} s)"))
    marcos.sort()
    linhas, anterior, k = [], None, 0
    for item in lideres:
        while k < len(marcos) and marcos[k][0] <= item["horaParede"]:
            linhas.append(marcos[k][1])
            k += 1
        reeleita = " (reeleita)" if anterior == item["idAgencia"] else ""
        linhas.append(f"  {_hora(item['horaParede'])}  Agência {item['idAgencia']} é a líder, época {item['epoca']}{reeleita}")
        anterior = item["idAgencia"]
    return linhas


def main() -> None:
    completo = "--completo" in sys.argv
    eventos = eventos_de_eleicao()
    if not eventos:
        print("Nenhum evento de eleição em data/. Suba as agências primeiro.")
        sys.exit(0)

    print("=== Histórico de eventos de eleição (hora local) ===")
    for e in eventos:
        if not completo and e["tipo"] in _DE_ENVIO:
            continue
        detalhes = json.dumps(e["detalhes"], ensure_ascii=False)
        print(f"{_hora(e['horaParede'])}  {e['agencia']:<10} {e['tipo']:<24} {str(e['timestampVetorial']):<14} {detalhes}")
    print(f"(inversões causais nesta ordem: {inversoes_causais(eventos)})")

    print("\n=== Linha do tempo de líderes ===")
    for linha in _linha_de_lideres(eventos):
        print(linha)

    lideres = linha_do_tempo_de_lideres(eventos)
    subida = tempestade_da_subida(eventos)
    lideres_subida = linha_do_tempo_de_lideres(subida)
    msgs_subida = sum(len(e["detalhes"].get("para", [])) for e in subida if e["tipo"] in _DE_ENVIO)
    print("\n=== Resumo ===")
    if subida:
        duracao = (datetime.fromisoformat(subida[-1]["horaParede"])
                   - datetime.fromisoformat(subida[0]["horaParede"])).total_seconds()
        print(f"Tempestade da subida: {sum(1 for e in subida if e['tipo'] == 'ELEICAO_INICIADA')} eleições iniciadas, "
              f"{len(lideres_subida)} TORNOU_LIDER, {trocas_de_lideranca(lideres_subida)} troca(s) de líder, "
              f"{msgs_subida} mensagens HTTP (ELEICAO/COORDENADOR), {duracao:.2f} s do primeiro ao último evento")
    print(f"Total: {sum(1 for e in eventos if e['tipo'] == 'ELEICAO_INICIADA')} eleições iniciadas, "
          f"{len(lideres)} TORNOU_LIDER, {trocas_de_lideranca(lideres)} troca(s) de agência líder, "
          f"{_qtd(sum(1 for e in eventos if e['tipo'] == 'LIDER_NAO_RESPONDEU'), 'queda detectada', 'quedas detectadas')} "
          f"pelo heartbeat, {_qtd(sum(1 for e in eventos if e['tipo'] == 'LIDER_RENUNCIOU'), 'renúncia', 'renúncias')}")
    if lideres:
        print(f"Líder mais recente: Agência {lideres[-1]['idAgencia']} (época {lideres[-1]['epoca']})")


if __name__ == "__main__":
    main()
