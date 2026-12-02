"""Testes do torneio (scripts/tournament.py), com configurações pequenas."""

import csv
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import tournament  # noqa: E402


def ler(caminho):
    with open(caminho, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_49_aberturas_distintas():
    aberturas = tournament.aberturas()
    assert len(aberturas) == 49
    assert len(set(aberturas)) == 49


def test_plano_completo_joga_cada_abertura_com_as_duas_cores():
    plano = tournament.planejar([1, 2], ["material"], None, 42)
    assert len(plano) == 98  # 1 confronto × 49 aberturas × 2 cores
    por_abertura = {}
    for item in plano:
        por_abertura.setdefault(item["abertura"], set()).add(item["brancas"])
    assert all(len(brancas) == 2 for brancas in por_abertura.values())
    assert len({item["partida_id"] for item in plano}) == 98


def test_plano_todos_contra_todos_sem_autoconfronto():
    plano = tournament.planejar([2, 4, 6], ["material", "posicional", "mobilidade"], None, 42)
    assert len(plano) == 36 * 98
    assert all(item["brancas"] != item["pretas"] for item in plano)


def test_plano_com_menos_partidas_e_reprodutivel():
    a = tournament.planejar([1, 2], ["material"], 4, 42)
    b = tournament.planejar([1, 2], ["material"], 4, 42)
    assert len(a) == 4 and a == b
    with pytest.raises(ValueError):
        tournament.planejar([1, 2], ["material"], 3, 42)


def test_jogar_uma_partida():
    item = tournament.planejar([1, 2], ["material"], 2, 42)[0]
    linha, lances = tournament.jogar(item)
    assert linha["vencedor"] in ("brancas", "pretas", "empate")
    assert linha["num_jogadas"] == len(lances) + 2  # 2 meio-lances de abertura
    assert lances[0]["jogada"] == 3
    assert {l["config"] for l in lances} == {"d1-material", "d2-material"}
    assert all(l["lances_legais"] >= 1 and l["nos_visitados"] >= 1 for l in lances)


def test_jogar_e_deterministico():
    item = tournament.planejar([1, 2], ["material"], 2, 42)[1]
    a, lances_a = tournament.jogar(item)
    b, lances_b = tournament.jogar(item)
    assert a == b
    sem_tempo = lambda ls: [{k: v for k, v in l.items() if k != "tempo"} for l in ls]
    assert sem_tempo(lances_a) == sem_tempo(lances_b)


def test_main_grava_csvs_e_retoma_sem_repetir(tmp_path, capsys):
    args = ["--profundidades", "1", "2", "--avaliacoes", "material", "--partidas", "4",
            "--processos", "2", "--saida", str(tmp_path)]
    tournament.main(args)
    partidas = ler(tmp_path / "partidas.csv")
    lances = ler(tmp_path / "lances.csv")
    assert len(partidas) == 4
    assert len(lances) == sum(int(p["num_jogadas"]) - 2 for p in partidas)

    tournament.main(args)  # retomar: nada a jogar
    assert "0 a jogar" in capsys.readouterr().out
    assert len(ler(tmp_path / "partidas.csv")) == 4


def test_retomada_remove_lances_de_partida_incompleta(tmp_path):
    args = ["--profundidades", "1", "2", "--avaliacoes", "material", "--partidas", "2",
            "--processos", "1", "--saida", str(tmp_path)]
    tournament.main(args)
    # Simula uma execução interrompida: lances gravados de uma partida que não foi registrada.
    with open(tmp_path / "lances.csv", "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=tournament.CAMPOS_LANCES).writerow(
            {campo: "x" for campo in tournament.CAMPOS_LANCES} | {"partida_id": "orfa"}
        )
    tournament.main(args)
    assert all(l["partida_id"] != "orfa" for l in ler(tmp_path / "lances.csv"))
