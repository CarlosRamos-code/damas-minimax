"""Testes da comparação entre algoritmos (scripts/compare_search.py) e das fases da partida."""

import csv
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import compare_search  # noqa: E402
import tournament  # noqa: E402

from damas.board import carregar, posicao_inicial  # noqa: E402
from damas.game import ABERTURA, FINAL_COM_DAMAS, MEIO_JOGO, fase  # noqa: E402


def test_fases_da_partida():
    assert fase(posicao_inicial(), 0) == ABERTURA
    assert fase(posicao_inicial(), 20) == ABERTURA
    assert fase(posicao_inicial(), 21) == MEIO_JOGO
    assert fase(carregar("W:WKa1,c3:Bh8"), 5) == FINAL_COM_DAMAS  # dama manda, mesmo cedo


@pytest.fixture(scope="module")
def torneio_pequeno(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("torneio")
    tournament.main(["--profundidades", "1", "2", "--avaliacoes", "material", "--partidas", "6",
                     "--processos", "2", "--saida", str(pasta)])
    return pasta


def test_posicoes_sao_distintas_e_separadas_por_fase(torneio_pequeno):
    posicoes = compare_search.posicoes_por_fase(torneio_pequeno)
    todas = [fen for lista in posicoes.values() for fen in lista]
    assert len(todas) == len(set(todas))
    assert posicoes[ABERTURA]


def test_amostra_reprodutivel_e_falta_de_posicoes(torneio_pequeno):
    posicoes = compare_search.posicoes_por_fase(torneio_pequeno)
    n = min(len(v) for v in posicoes.values())
    assert compare_search.amostrar(posicoes, n, 42) == compare_search.amostrar(posicoes, n, 42)
    with pytest.raises(ValueError):
        compare_search.amostrar(posicoes, 10**6, 42)


def test_medir_todos_os_algoritmos_dao_o_mesmo_valor():
    linhas = compare_search.medir("W:Wf4,e5,h6:Bg3,b4,d6", MEIO_JOGO, 4, "posicional", 60)
    assert {l["algoritmo"] for l in linhas} == set(compare_search.ALGORITMOS)
    assert all(l["status"] == "ok" for l in linhas)
    assert len({round(l["valor"], 9) for l in linhas}) == 1
    minimax = next(l for l in linhas if l["algoritmo"] == "minimax")
    assert all(l["nos_expandidos"] <= minimax["nos_expandidos"] for l in linhas if l["algoritmo"].startswith("alphabeta"))


def test_medir_registra_estouro_do_limite():
    linhas = compare_search.medir(posicao_inicial_fen(), ABERTURA, 9, "posicional", 1)
    assert next(l for l in linhas if l["algoritmo"] == "minimax")["status"] == "estourou"


def posicao_inicial_fen():
    from damas.board import salvar
    return salvar(posicao_inicial())


def test_main_grava_csv_e_retoma(torneio_pequeno, tmp_path, capsys):
    saida = tmp_path / "buscas.csv"
    args = ["--por-fase", "1", "--profundidades", "1", "2", "--processos", "2",
            "--entrada", str(torneio_pequeno), "--saida", str(saida)]
    posicoes = compare_search.posicoes_por_fase(torneio_pequeno)
    if min(len(v) for v in posicoes.values()) < 1:
        pytest.skip("o torneio pequeno não chegou a todas as fases")
    compare_search.main(args)
    with saida.open(newline="", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    assert len(linhas) == 3 * 2 * len(compare_search.ALGORITMOS)
    compare_search.main(args)
    assert "0 medições a fazer" in capsys.readouterr().out
