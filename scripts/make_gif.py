"""Monta um GIF a partir dos frames salvos pelo visualizador (tecla S).

Exemplo:
    python scripts/make_gif.py --frames docs/frames --saida docs/demo.gif
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image


def montar_gif(pasta: Path, saida: Path, duracao_ms: int = 700) -> int:
    frames = sorted(pasta.glob("*.png"))
    if not frames:
        raise SystemExit(f"nenhum frame .png em {pasta}")
    imagens = [Image.open(f).convert("RGB") for f in frames]
    saida.parent.mkdir(parents=True, exist_ok=True)
    imagens[0].save(saida, save_all=True, append_images=imagens[1:], duration=duracao_ms, loop=0)
    return len(imagens)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Monta um GIF a partir dos frames do visualizador.")
    parser.add_argument("--frames", default="docs/frames")
    parser.add_argument("--saida", default="docs/demo.gif")
    parser.add_argument("--duracao", type=int, default=700, help="milissegundos por frame (padrão: 700)")
    args = parser.parse_args(argv)
    n = montar_gif(Path(args.frames), Path(args.saida), args.duracao)
    print(f"{args.saida}: {n} frames")
    return 0


if __name__ == "__main__":
    sys.exit(main())
