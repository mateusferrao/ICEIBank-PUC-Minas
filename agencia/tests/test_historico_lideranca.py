"""Testes do historico_lideranca.py (Sprint 3, Parte C)."""
import json

import historico_lideranca as hl


def _escrever(pasta, agencia, eventos):
    with open(pasta / f"eventos-agencia-{agencia}.jsonl", "w", encoding="utf-8") as f:
        for tipo, vetor, hora, detalhes in eventos:
            f.write(json.dumps({"agencia": f"agencia-{agencia}", "tipo": tipo, "timestampVetorial": vetor,
                                "horaParede": hora, "detalhes": detalhes}) + "\n")


def test_reconstroi_lider_inicial_queda_e_nova_lider(tmp_path):
    _escrever(tmp_path, 2, [
        ("ELEICAO_INICIADA", [0, 0, 1], "2026-11-10T10:00:00+00:00", {"idAgencia": 2}),
        ("TORNOU_LIDER", [0, 0, 2], "2026-11-10T10:00:01+00:00", {"idAgencia": 2, "epoca": 1}),
    ])
    _escrever(tmp_path, 1, [
        ("LIDER_ANUNCIADO", [0, 1, 3], "2026-11-10T10:00:02+00:00", {"liderId": 2, "agencia": 1}),
        ("DEPOSITO", [0, 2, 3], "2026-11-10T10:00:03+00:00", {"id": 1}),
        ("LIDER_NAO_RESPONDEU", [0, 3, 3], "2026-11-10T10:01:00+00:00", {"liderAtual": 2, "agencia": 1}),
        ("ELEICAO_INICIADA", [0, 4, 3], "2026-11-10T10:01:00+00:00", {"idAgencia": 1}),
        ("TORNOU_LIDER", [0, 5, 3], "2026-11-10T10:01:01+00:00", {"idAgencia": 1, "epoca": 2}),
    ])
    eventos = hl.eventos_de_eleicao(str(tmp_path))
    assert "DEPOSITO" not in {e["tipo"] for e in eventos}  # só eventos de eleição
    lideres = hl.linha_do_tempo_de_lideres(eventos)
    assert [(l["idAgencia"], l["epoca"]) for l in lideres] == [(2, 1), (1, 2)]
    assert hl.trocas_de_lideranca(lideres) == 1


def test_ordem_segue_o_vetor_mesmo_com_relogio_de_parede_adiantado(tmp_path):
    # A agência 2 tem o relógio físico adiantado: a hora de parede dela é maior,
    # mas o vetor mostra que o TORNOU_LIDER dela veio antes do anúncio na 0.
    _escrever(tmp_path, 2, [("TORNOU_LIDER", [0, 0, 2], "2026-11-10T10:05:00+00:00", {"idAgencia": 2, "epoca": 1})])
    _escrever(tmp_path, 0, [("LIDER_ANUNCIADO", [1, 0, 3], "2026-11-10T10:00:00+00:00", {"liderId": 2, "agencia": 0})])
    tipos = [e["tipo"] for e in hl.eventos_de_eleicao(str(tmp_path))]
    assert tipos == ["TORNOU_LIDER", "LIDER_ANUNCIADO"]


def test_mesma_agencia_reeleita_nao_conta_como_troca():
    lideres = [{"idAgencia": 2}, {"idAgencia": 2}, {"idAgencia": 1}, {"idAgencia": 2}]
    assert hl.trocas_de_lideranca(lideres) == 2


def test_linha_do_tempo_ordena_pela_epoca_mesmo_com_tornou_lider_concorrentes(tmp_path):
    # A 1 virou líder (época 4) com um vetor de soma alta. A 2 voltou e se elegeu
    # (época 5) antes de receber mensagens: vetor concorrente e de soma menor.
    _escrever(tmp_path, 1, [("TORNOU_LIDER", [9, 20, 3], "2026-11-10T10:00:00+00:00", {"idAgencia": 1, "epoca": 4})])
    _escrever(tmp_path, 2, [("TORNOU_LIDER", [0, 0, 7], "2026-11-10T10:00:05+00:00", {"idAgencia": 2, "epoca": 5})])
    lideres = hl.linha_do_tempo_de_lideres(hl.eventos_de_eleicao(str(tmp_path)))
    assert [l["idAgencia"] for l in lideres] == [1, 2]
