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


def test_historico_em_ordem_de_hora_de_parede_e_conta_inversoes_causais(tmp_path):
    # A agência 2 tem o relógio físico adiantado: pela hora de parede, o anúncio na
    # 0 aparece antes do TORNOU_LIDER que o causou. A ordem segue o roteiro (hora
    # de parede), e a inversão é detectada pelo vetor.
    _escrever(tmp_path, 2, [("TORNOU_LIDER", [0, 0, 2], "2026-11-10T10:05:00+00:00", {"idAgencia": 2, "epoca": 1})])
    _escrever(tmp_path, 0, [("LIDER_ANUNCIADO", [1, 0, 3], "2026-11-10T10:00:00+00:00", {"liderId": 2, "agencia": 0})])
    eventos = hl.eventos_de_eleicao(str(tmp_path))
    assert [e["tipo"] for e in eventos] == ["LIDER_ANUNCIADO", "TORNOU_LIDER"]
    assert hl.inversoes_causais(eventos) == 1


def test_tempestade_vai_ate_a_primeira_queda(tmp_path):
    _escrever(tmp_path, 1, [
        ("TORNOU_LIDER", [0, 1, 0], "2026-11-10T10:00:00+00:00", {"idAgencia": 1, "epoca": 1}),
        ("LIDER_ANUNCIADO", [0, 2, 2], "2026-11-10T10:00:01+00:00", {"liderId": 2, "agencia": 1, "epoca": 2}),
        ("LIDER_NAO_RESPONDEU", [0, 3, 2], "2026-11-10T10:05:00+00:00", {"liderAtual": 2, "agencia": 1}),
        ("TORNOU_LIDER", [0, 4, 2], "2026-11-10T10:05:01+00:00", {"idAgencia": 1, "epoca": 3}),
    ])
    _escrever(tmp_path, 2, [("TORNOU_LIDER", [0, 0, 1], "2026-11-10T10:00:00.500000+00:00", {"idAgencia": 2, "epoca": 2})])
    subida = hl.tempestade_da_subida(hl.eventos_de_eleicao(str(tmp_path)))
    assert [l["idAgencia"] for l in hl.linha_do_tempo_de_lideres(subida)] == [1, 2]
    assert hl.trocas_de_lideranca(hl.linha_do_tempo_de_lideres(subida)) == 1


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


def test_renuncia_aparece_na_linha_do_tempo_e_encerra_a_tempestade(tmp_path):
    _escrever(tmp_path, 2, [
        ("TORNOU_LIDER", [0, 0, 1], "2026-11-10T10:00:01+00:00", {"idAgencia": 2, "epoca": 1}),
        ("LIDER_RENUNCIOU", [0, 0, 2], "2026-11-10T10:05:00+00:00",
         {"idAgencia": 2, "epoca": 1, "recusaSegundos": 15, "operador": "operador", "candidatas": [0, 1]}),
        ("TORNOU_LIDER", [0, 4, 5], "2026-11-10T10:05:16+00:00", {"idAgencia": 2, "epoca": 3}),
    ])
    _escrever(tmp_path, 1, [
        ("RENUNCIA_DETECTADA", [0, 1, 2], "2026-11-10T10:05:02+00:00", {"agencia": 1, "liderAtual": 2}),
        ("TORNOU_LIDER", [0, 2, 2], "2026-11-10T10:05:02+00:00", {"idAgencia": 1, "epoca": 2}),
    ])
    eventos = hl.eventos_de_eleicao(str(tmp_path))
    linhas = hl._linha_de_lideres(eventos)
    assert [l.split("  ", 2)[-1] for l in linhas] == [
        "Agência 2 é a líder, época 1",
        "renúncia: Agência 2 deixou a liderança da época 1 (pedido de operador, recusa por 15 s)",
        "Agência 1 é a líder, época 2",
        "Agência 2 é a líder, época 3",
    ]
    assert [e["tipo"] for e in hl.tempestade_da_subida(eventos)] == ["TORNOU_LIDER"]


def test_renuncia_no_mesmo_segundo_da_lideranca_fica_depois_dela(tmp_path):
    _escrever(tmp_path, 2, [
        ("TORNOU_LIDER", [0, 0, 1], "2026-11-10T10:00:04.414+00:00", {"idAgencia": 2, "epoca": 5}),
        ("LIDER_RENUNCIOU", [0, 0, 2], "2026-11-10T10:00:04.654+00:00",
         {"idAgencia": 2, "epoca": 5, "recusaSegundos": 15, "operador": "operador"}),
    ])
    _escrever(tmp_path, 1, [("TORNOU_LIDER", [0, 1, 2], "2026-11-10T10:00:05.467+00:00", {"idAgencia": 1, "epoca": 6})])
    linhas = [l.split("  ", 2)[-1] for l in hl._linha_de_lideres(hl.eventos_de_eleicao(str(tmp_path)))]
    assert linhas[0].startswith("Agência 2 é a líder") and linhas[1].startswith("renúncia") and linhas[2].startswith("Agência 1")

