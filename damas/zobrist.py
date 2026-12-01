"""Zobrist hashing: um inteiro de 64 bits por posição, atualizado de forma incremental.

Cada (casa, tipo de peça) recebe um número aleatório fixo (semente 42); o hash da posição é o
XOR dos números das peças presentes, mais um número extra quando é a vez das pretas.
"""

from __future__ import annotations

import random

from damas.board import CASAS, NUM_CASAS, PRETAS, VAZIO, Posicao
from damas.rules import Lance

SEMENTE = 42
_PECAS = (1, 2, -1, -2)

_rng = random.Random(SEMENTE)
# TABELA[casa][peca] -> número aleatório de 64 bits.
TABELA: list[dict[int, int]] = [{} for _ in range(NUM_CASAS + 1)]
for _casa in CASAS:
    for _peca in _PECAS:
        TABELA[_casa][_peca] = _rng.getrandbits(64)
VEZ_DAS_PRETAS = _rng.getrandbits(64)


def hash_posicao(pos: Posicao) -> int:
    h = 0
    for casa in CASAS:
        peca = pos.casas[casa]
        if peca != VAZIO:
            h ^= TABELA[casa][peca]
    if pos.lado == PRETAS:
        h ^= VEZ_DAS_PRETAS
    return h


def atualizar(h: int, pos: Posicao, lance: Lance) -> int:
    """Hash depois do lance, calculado a partir da posição ANTES do lance."""
    peca = pos.casas[lance.origem]
    h ^= TABELA[lance.origem][peca]
    for casa in lance.capturadas:
        h ^= TABELA[casa][pos.casas[casa]]
    h ^= TABELA[lance.destino][peca * 2 if lance.promove else peca]
    return h ^ VEZ_DAS_PRETAS
