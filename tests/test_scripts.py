"""Testes dos scripts de uso (scripts/play.py e scripts/analyze.py)."""

import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import analyze  # noqa: E402
import play  # noqa: E402

from damas.board import BRANCAS, PRETAS  # noqa: E402
from damas.trace import carregar  # noqa: E402

VITORIA_EM_2 = "W:Wa3,e3,b4,d4:Bg5,e7,g7"


# ---------------------------------------------------------------- analyze.py

def test_analyze_imprime_melhor_lance_valor_pv_nos_e_tempo():
    linhas = []
    resultado = analyze.main(
        ["--posicao", VITORIA_EM_2, "--profundidade", "4", "--avaliacao", "material"], saida=linhas.append
    )
    texto = "\n".join(linhas)
    assert resultado.melhor_lance.notacao() == "e3-f4"
    assert "Melhor lance:          e3-f4" in texto
    assert "vitória em 3 jogadas" in texto
    assert "Principal variation:   e3-f4 " in texto
    assert "Nodes expanded:" in texto and "Tempo:" in texto


def test_analyze_salva_trace(tmp_path):
    destino = tmp_path / "traces" / "posicao.json"
    analyze.main(["--posicao", VITORIA_EM_2, "--profundidade", "3", "--trace", str(destino)], saida=lambda _: None)
    eventos = carregar(destino)
    assert eventos[0]["tipo"] == "search_start"
    assert eventos[-1]["tipo"] == "best_move"
    assert eventos[-1]["lance"]["notacao"] == "e3-f4"


def test_analyze_posicao_invalida():
    with pytest.raises(SystemExit):
        analyze.main(["--posicao", "X:invalida"], saida=lambda _: None)


def test_analyze_sem_lances_legais():
    linhas = []
    analyze.main(["--posicao", "B:Wb6,c5:Ba7", "--profundidade", "2"], saida=linhas.append)
    assert any("Sem lances legais" in l for l in linhas)


def test_analyze_roda_como_script_pela_linha_de_comando():
    saida = subprocess.run(
        [sys.executable, "scripts/analyze.py", "--posicao", VITORIA_EM_2, "--profundidade", "3"],
        cwd=RAIZ, capture_output=True, text=True, check=True,
    ).stdout
    assert "Melhor lance:          e3-f4" in saida


# ---------------------------------------------------------------- play.py

def test_play_humano_vence():
    respostas = iter(["c3-d4", "c3:e5"])  # primeiro um lance ilegal (captura é obrigatória)
    linhas = []
    partida = play.main(
        ["--posicao", "W:Wc3:Bd4", "--profundidade", "2"], entrada=lambda _: next(respostas), saida=linhas.append
    )
    assert partida.vencedor == BRANCAS
    assert any("Você venceu" in l for l in linhas)


def test_play_agente_joga_com_as_brancas_quando_humano_e_pretas():
    # Depois de e3-f4, a única resposta legal das pretas é a captura g5:e3:c5.
    linhas = []
    partida = play.main(
        ["--posicao", VITORIA_EM_2, "--cor", "pretas", "--profundidade", "4", "--avaliacao", "material"],
        entrada=lambda _: "g5:e3:c5",
        saida=linhas.append,
    )
    assert partida.vencedor == BRANCAS
    assert any(l.startswith("Agente jogou e3-f4") for l in linhas)
    assert any("O agente venceu" in l for l in linhas)


def test_play_rejeita_avaliacao_desconhecida():
    with pytest.raises(SystemExit):
        play.main(["--avaliacao", "inexistente"], entrada=lambda _: "", saida=lambda _: None)


def test_analyze_com_explicacao():
    linhas = []
    analyze.main(["--posicao", "W:Wg3,h4,g5,f6:Be3,e7,d8,f8", "--profundidade", "4", "--explicar"],
                 saida=linhas.append)
    texto = "\n".join(linhas)
    assert "Por que g5-h6: Ganha material" in texto
