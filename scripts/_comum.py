"""Utilidades compartilhadas pelos scripts.

Os scripts são executados como `python scripts/<nome>.py` a partir da raiz do repositório.
Nesse caso o Python coloca só a pasta scripts/ no caminho de importação; por isso a raiz
do repositório é acrescentada aqui, para que `import damas` funcione.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from damas.evaluation import FUNCOES  # noqa: E402
from damas.limites import PROFUNDIDADE_MAXIMA, PROFUNDIDADE_MINIMA, PROFUNDIDADE_PADRAO  # noqa: E402
from damas.search import formatar_valor  # noqa: E402,F401

AJUDA_PROFUNDIDADE = (
    f"profundidade da busca, de {PROFUNDIDADE_MINIMA} a {PROFUNDIDADE_MAXIMA} (padrão: {PROFUNDIDADE_PADRAO})"
)


def adicionar_argumentos_busca(parser) -> None:
    parser.add_argument("--profundidade", default=PROFUNDIDADE_PADRAO, help=AJUDA_PROFUNDIDADE)
    parser.add_argument(
        "--avaliacao",
        choices=FUNCOES,
        default="posicional",
        help="evaluation function (padrão: posicional)",
    )
