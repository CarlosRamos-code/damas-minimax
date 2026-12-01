"""Geração de lances (regras FMJD/IDF de damas-64, versão brasileira).

Etapa 2: lances simples (sem captura).
- Pedra: uma casa na diagonal, só para a frente (FMJD 3.5).
- Dama voadora: qualquer distância na diagonal, enquanto as casas estiverem livres (FMJD 3.8).
- Promoção: pedra que para na última linha vira dama (FMJD 3.6, 3.7).
"""

from __future__ import annotations

from dataclasses import dataclass

from damas.board import (
    BRANCAS,
    CASAS,
    NE,
    NO,
    PRETAS,
    RAIOS,
    SE,
    SO,
    VAZIO,
    VIZINHOS,
    Posicao,
    casa_para_linha_coluna,
    linha_promocao,
    nome_casa,
)

# Direções "para a frente" de cada lado (brancas sobem, pretas descem).
DIRECOES_FRENTE = {BRANCAS: (NE, NO), PRETAS: (SE, SO)}
DIRECOES_DAMA = (NE, NO, SE, SO)


@dataclass(frozen=True)
class Lance:
    """Lance como caminho percorrido + peças capturadas.

    caminho: (origem, casas de pouso..., destino). Num lance simples: (origem, destino).
    capturadas: casas das peças capturadas, na ordem em que foram saltadas (vazio num lance simples).
    promove: True se a peça movida é pedra e termina o lance na última linha.
    """

    caminho: tuple[int, ...]
    capturadas: tuple[int, ...] = ()
    promove: bool = False

    @property
    def origem(self) -> int:
        return self.caminho[0]

    @property
    def destino(self) -> int:
        return self.caminho[-1]

    def notacao(self) -> str:
        """Notação algébrica oficial: '-' no lance simples (FMJD 8.5.2)."""
        return "-".join(nome_casa(c) for c in self.caminho)


def _promove(destino: int, lado: int) -> bool:
    linha, _ = casa_para_linha_coluna(destino)
    return linha == linha_promocao(lado)


def lances_simples(pos: Posicao) -> list[Lance]:
    """Todos os lances sem captura do lado a jogar, em ordem determinística (origem, destino)."""
    lado = pos.lado
    lances: list[Lance] = []
    for origem in CASAS:
        peca = pos.casas[origem]
        if peca == VAZIO or (peca > 0) != (lado == BRANCAS):
            continue
        if abs(peca) == 1:  # pedra
            for direcao in DIRECOES_FRENTE[lado]:
                destino = VIZINHOS[origem].get(direcao)
                if destino is not None and pos.casas[destino] == VAZIO:
                    lances.append(Lance((origem, destino), promove=_promove(destino, lado)))
        else:  # dama voadora
            for direcao in DIRECOES_DAMA:
                for destino in RAIOS[origem][direcao]:
                    if pos.casas[destino] != VAZIO:
                        break
                    lances.append(Lance((origem, destino)))
    lances.sort(key=lambda lance: lance.caminho)
    return lances
