"""Monta um GIF do visualizador.

Exemplos:
    # a partir de um trace, sem abrir janela (é assim que o docs/demo.gif é gerado)
    python scripts/make_gif.py --trace traces/exemplo.json --saida docs/demo.gif

    # a partir dos frames salvos no visualizador com a tecla S
    python scripts/make_gif.py --frames docs/frames --saida docs/demo.gif
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import _comum  # noqa: F401  (coloca a raiz do repositório no caminho de importação)
from PIL import Image

QUADROS_POR_SALTO = 4
MS_PROFUNDIDADE = 500  # setas de uma profundidade concluída
MS_MELHOR_LANCE = 2200  # melhor lance e explicação: tempo para ler
MS_ANIMACAO = 90
MS_LANCE_JOGADO = 400
LARGURA_GIF = 900


def montar_gif(pasta: Path, saida: Path, duracao_ms: int = 700) -> int:
    frames = sorted(pasta.glob("*.png"))
    if not frames:
        raise SystemExit(f"nenhum frame .png em {pasta}")
    imagens = [Image.open(f).convert("RGB") for f in frames]
    saida.parent.mkdir(parents=True, exist_ok=True)
    imagens[0].save(saida, save_all=True, append_images=imagens[1:], duration=duracao_ms, loop=0)
    return len(imagens)


def gif_do_trace(trace: Path, saida: Path, max_lances: int | None = None, largura: int = LARGURA_GIF) -> int:
    """Desenha o replay do trace fora da tela, com o mesmo código do visualizador."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame

    from damas.trace import carregar
    from viewer import render_board, render_panel
    from viewer.__main__ import ALTURA, LARGURA, _fontes, desenhar_quadro
    from viewer.render_board import LADO_TABULEIRO, MARGEM
    from viewer.render_panel import Painel
    from viewer.state import LinhaDoTempo

    linha = LinhaDoTempo(carregar(trace))
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    fontes = _fontes()
    painel = Painel(LADO_TABULEIRO + 2 * MARGEM, ALTURA, fontes)
    quadros, duracoes = [], []

    def quadro(estado, ms, t=None):
        desenhar_quadro(tela, fontes, painel, estado, "replay", t=t)
        imagem = Image.frombytes("RGB", tela.get_size(), pygame.image.tobytes(tela, "RGB"))
        altura = round(imagem.height * largura / imagem.width)
        quadros.append(imagem.resize((largura, altura), Image.LANCZOS))
        duracoes.append(ms)

    lances = 0
    for i, evento in enumerate(linha.eventos, start=1):
        estado = linha.estado(i)
        if evento["tipo"] == "depth_done":
            quadro(estado, MS_PROFUNDIDADE)
        elif evento["tipo"] in ("best_move", "fim_de_partida"):
            quadro(estado, MS_MELHOR_LANCE)
        elif evento["tipo"] == "lance_jogado":
            passos = QUADROS_POR_SALTO * (len(estado.ultimo_lance.caminho) - 1)
            for k in range(1, passos):
                quadro(estado, MS_ANIMACAO, t=k / passos)
            quadro(estado, MS_LANCE_JOGADO)
            lances += 1
            if max_lances is not None and lances >= max_lances:
                break
    pygame.quit()
    if not quadros:
        raise SystemExit(f"nenhum evento para desenhar em {trace}")

    # Uma paleta única para todos os quadros evita cores piscando e diminui o arquivo.
    amostra = quadros[:: max(1, len(quadros) // 8)]
    mosaico = Image.new("RGB", (largura, sum(q.height for q in amostra)))
    y = 0
    for q in amostra:
        mosaico.paste(q, (0, y))
        y += q.height
    # As cores do visualizador entram à força: setas e realces ocupam poucos pixels e sumiriam da paleta.
    cores = [c for modulo in (render_board, render_panel) for nome, c in vars(modulo).items()
             if nome.startswith("COR_")]
    adaptada = mosaico.quantize(192).getpalette()
    paleta = Image.new("P", (1, 1))
    paleta.putpalette([canal for cor in cores for canal in cor[:3]] + adaptada[: 3 * (256 - len(cores))])
    quadros = [q.quantize(palette=paleta, dither=Image.Dither.NONE) for q in quadros]
    saida.parent.mkdir(parents=True, exist_ok=True)
    quadros[0].save(saida, save_all=True, append_images=quadros[1:], duration=duracoes, loop=0, optimize=True)
    return len(quadros)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Monta um GIF a partir dos frames do visualizador.")
    origem = parser.add_mutually_exclusive_group()
    origem.add_argument("--trace", help="desenha o replay deste trace JSON, sem abrir janela")
    origem.add_argument("--frames", default="docs/frames", help="pasta com os frames salvos com a tecla S")
    parser.add_argument("--saida", default="docs/demo.gif")
    parser.add_argument("--duracao", type=int, default=700, help="milissegundos por frame, só com --frames (padrão: 700)")
    parser.add_argument("--max-lances", type=int, help="só com --trace: para depois de N lances")
    args = parser.parse_args(argv)
    if args.trace:
        n = gif_do_trace(Path(args.trace), Path(args.saida), args.max_lances)
    else:
        n = montar_gif(Path(args.frames), Path(args.saida), args.duracao)
    print(f"{args.saida}: {n} frames")
    return 0


if __name__ == "__main__":
    sys.exit(main())
