"""Testes do visualizador. A janela roda com SDL_VIDEODRIVER=dummy (sem tela, funciona no CI)."""

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import make_gif  # noqa: E402

from damas.board import CASAS, carregar, casa_por_nome  # noqa: E402
from damas.explain import explicar  # noqa: E402
from damas.search import buscar  # noqa: E402
from damas.trace import Gravador, gravar  # noqa: E402
from damas.trace import carregar as carregar_trace  # noqa: E402
from viewer.__main__ import main  # noqa: E402
from viewer.render_board import (  # noqa: E402
    COR_MELHOR,
    LADO_TABULEIRO,
    MARGEM,
    TAMANHO_CASA,
    centro_da_casa,
    etiqueta,
    interpolar,
)
from viewer.state import LinhaDoTempo  # noqa: E402

EXEMPLO = RAIZ / "traces" / "exemplo.json"


# ---------------------------------------------------------------- casa → pixel (sem abrir janela)

def test_casa_para_pixel():
    meio = TAMANHO_CASA // 2
    assert centro_da_casa(casa_por_nome("a1")) == (MARGEM + meio, MARGEM + 7 * TAMANHO_CASA + meio)
    assert centro_da_casa(casa_por_nome("h8")) == (MARGEM + 7 * TAMANHO_CASA + meio, MARGEM + meio)
    pontos = {centro_da_casa(c) for c in CASAS}
    assert len(pontos) == 32
    assert all(MARGEM < x < MARGEM + LADO_TABULEIRO and MARGEM < y < MARGEM + LADO_TABULEIRO for x, y in pontos)


def test_interpolar_ao_longo_do_caminho():
    caminho = (casa_por_nome("c3"), casa_por_nome("e5"), casa_por_nome("c7"))
    assert interpolar(caminho, 0) == centro_da_casa(caminho[0])
    assert interpolar(caminho, 0.5) == centro_da_casa(caminho[1])
    assert interpolar(caminho, 1) == centro_da_casa(caminho[2])


def test_etiquetas_das_setas():
    assert etiqueta(1.4, "exact") == "+1.40"
    assert etiqueta(0.3, "upper bound") == "≤ +0.30"
    assert etiqueta(None, "cut") == "cut"


# ---------------------------------------------------------------- estado a partir dos eventos

def _eventos_de_busca(fen, profundidade=4, **kwargs):
    gravador = Gravador()
    pos = carregar(fen)
    resultado = buscar(pos, profundidade, on_event=gravador, **kwargs)
    return pos, resultado, gravador.eventos


def test_setas_atualizam_a_cada_depth_done():
    pos, resultado, eventos = _eventos_de_busca("W:Wg3,h4,g5,f6:Be3,e7,d8,f8")
    linha = LinhaDoTempo(eventos)
    for i, evento in enumerate(eventos, 1):
        if evento["tipo"] == "depth_done":
            estado = linha.estado(i)
            assert len(estado.candidatos) == len(resultado.valores_raiz)
            assert estado.melhor.notacao() == evento["melhor_lance"]["notacao"]
    assert linha.estado(len(linha)).busca_concluida


def test_explicacao_do_trace_igual_a_da_busca():
    pos, resultado, eventos = _eventos_de_busca("W:Wg3,h4,g5,f6:Be3,e7,d8,f8", funcao="material")
    estado = LinhaDoTempo(eventos).estado(len(eventos))
    assert estado.explicacao == explicar(pos, resultado)


def test_voltar_um_evento_recupera_o_estado_anterior():
    _, _, eventos = _eventos_de_busca("W:Wg3,h4,g5,f6:Be3,e7,d8,f8")
    linha = LinhaDoTempo(eventos)
    assert linha.estado(0).pos is None
    assert linha.estado(1).pos is not None and linha.estado(1).melhor is None
    assert linha.estado(len(linha)).melhor is not None
    assert linha.estado(len(linha) - 1) != linha.estado(len(linha))


def test_exemplo_versionado_tem_partida_com_lances_e_explicacoes():
    linha = LinhaDoTempo(carregar_trace(EXEMPLO))
    tipos = [e["tipo"] for e in linha.eventos]
    assert tipos.count("lance_jogado") == 12
    assert tipos.count("best_move") == 12
    # Depois de cada lance jogado, a posição muda e a explicação do lance fica congelada.
    for i, tipo in enumerate(tipos, 1):
        if tipo == "lance_jogado":
            estado = linha.estado(i)
            assert estado.ultimo_lance is not None and estado.explicacao is not None
            assert estado.pos != estado.pos_antes_do_lance


# ---------------------------------------------------------------- janela (SDL dummy)

def test_visualizador_abre_e_fecha_em_modo_replay():
    linha = main(["replay", str(EXEMPLO), "--quadros", "20"])
    assert len(linha) > 0
    assert not pygame.get_init()


def test_modo_analise_mostra_valores_exatos(tmp_path):
    destino = tmp_path / "analise.json"
    linha = main(["analise", "--posicao", "W:Wg3,h4,g5,f6:Be3,e7,d8,f8", "--profundidade", "4",
                  "--quadros", "200", "--gravar", str(destino)])
    estado = linha.estado(len(linha))
    assert estado.melhor.notacao() == "g5-h6"
    assert all(c.bound == "exact" for c in estado.candidatos)
    assert carregar_trace(destino) == linha.eventos


def test_modo_partida_ao_vivo(tmp_path):
    destino = tmp_path / "partida.json"
    linha = main(["partida", "--profundidade", "2", "--max-lances", "2", "--semente", "1",
                  "--quadros", "300", "--gravar", str(destino)])
    assert any(e["tipo"] == "lance_jogado" for e in linha.eventos)


# ---------------------------------------------------------------- GIF

def test_make_gif(tmp_path):
    pygame.init()
    tela = pygame.Surface((40, 30))
    for i, cor in enumerate([(255, 0, 0), (0, 255, 0)]):
        tela.fill(cor)
        pygame.image.save(tela, str(tmp_path / f"frame_{i:04d}.png"))
    pygame.quit()
    saida = tmp_path / "demo.gif"
    assert make_gif.montar_gif(tmp_path, saida) == 2
    from PIL import Image
    with Image.open(saida) as gif:
        assert gif.n_frames == 2


def test_make_gif_sem_frames(tmp_path):
    with pytest.raises(SystemExit):
        make_gif.montar_gif(tmp_path, tmp_path / "x.gif")


def test_make_gif_do_trace(tmp_path):
    from PIL import Image
    saida = tmp_path / "demo.gif"
    # 1 lance simples na profundidade 4: 4 depth_done + best_move + 3 quadros de animação + lance jogado.
    assert make_gif.main(["--trace", str(EXEMPLO), "--saida", str(saida), "--max-lances", "1"]) == 0
    with Image.open(saida) as gif:
        assert gif.size[0] == make_gif.LARGURA_GIF
        total = 0
        cores = set()
        for i in range(gif.n_frames):
            gif.seek(i)
            total += gif.info["duration"]
            cores |= {cor for _, cor in gif.convert("RGB").getcolors(maxcolors=1 << 24)}
    assert COR_MELHOR in cores  # o verde da seta não pode sumir na redução de cores
    # O Pillow junta quadros idênticos; a duração total não muda.
    assert total == 4 * 500 + 2200 + 3 * 90 + 400
