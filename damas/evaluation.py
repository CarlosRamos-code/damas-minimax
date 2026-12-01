"""Evaluation functions com decomposição por componente.

Cada componente é a diferença (jogador − adversário) de uma medida bruta; o valor final é a
soma ponderada pelos pesos em PESOS. A busca usa avaliar(); a explicação usa componentes().

Os pesos são valores iniciais (decisão registrada em plano.md), a serem comparados no torneio.
"""

from __future__ import annotations

from damas.board import (
    BRANCAS,
    CASAS,
    VAZIO,
    Posicao,
    casa_para_linha_coluna,
    casa_por_nome,
)
from damas.rules import lances_simples

VALOR_PEDRA = 1.0
VALOR_DAMA = 3.0

# Valores especiais de fim de jogo (muito maiores que qualquer avaliação).
# O ajuste pela distância até o fim é feito na busca.
VITORIA = 1000.0
DERROTA = -VITORIA

CASAS_CENTRAIS = frozenset(casa_por_nome(n) for n in ("c5", "d4", "e5", "f4"))

# Dicionário único com os pesos de cada evaluation function.
PESOS: dict[str, dict[str, float]] = {
    "material": {
        "material": 1.0,
    },
    "posicional": {
        "material": 1.0,
        "avanco": 0.1,
        "centro": 0.1,
        "ultima_linha": 0.05,
    },
    "mobilidade": {
        "material": 1.0,
        "avanco": 0.1,
        "centro": 0.1,
        "ultima_linha": 0.05,
        "mobilidade": 0.02,
    },
}

FUNCOES = tuple(PESOS)


def _medidas(pos: Posicao, lado: int) -> dict[str, float]:
    """Medidas brutas de um lado (sem mobilidade)."""
    material = avanco = centro = ultima_linha = 0.0
    linha_origem = 0 if lado == BRANCAS else 7
    for casa in CASAS:
        peca = pos.casas[casa]
        if peca == VAZIO or (peca > 0) != (lado == BRANCAS):
            continue
        linha, _ = casa_para_linha_coluna(casa)
        if abs(peca) == 2:
            material += VALOR_DAMA
        else:
            material += VALOR_PEDRA
            # linhas já andadas (0 a 6) / 6
            avanco += (linha if lado == BRANCAS else 7 - linha) / 6
            if linha == linha_origem:
                ultima_linha += 1
        if casa in CASAS_CENTRAIS:
            centro += 1
    return {"material": material, "avanco": avanco, "centro": centro, "ultima_linha": ultima_linha}


def _num_lances(pos: Posicao, lado: int) -> int:
    """Número de lances simples do lado, ignorando a obrigação de captura.

    Contar lances legais premiaria entregar peças: quem tem captura obrigatória fica com
    poucos lances legais (ver plano.md, Etapa 5).
    """
    copia = pos.copia()
    copia.lado = lado
    return len(lances_simples(copia))


def componentes(pos: Posicao, jogador: int, funcao: str = "posicional") -> dict[str, float]:
    """Componentes (jogador − adversário) usados pela evaluation function `funcao`."""
    if funcao not in PESOS:
        raise ValueError(f"evaluation function desconhecida: {funcao!r} (use {', '.join(FUNCOES)})")
    usados = PESOS[funcao]
    meu = _medidas(pos, jogador)
    dele = _medidas(pos, -jogador)
    resultado = {nome: meu[nome] - dele[nome] for nome in usados if nome in meu}
    if "mobilidade" in usados:
        resultado["mobilidade"] = float(_num_lances(pos, jogador) - _num_lances(pos, -jogador))
    return resultado


def avaliar(pos: Posicao, jogador: int, funcao: str = "posicional") -> float:
    """Soma ponderada dos componentes, do ponto de vista de `jogador`."""
    pesos = PESOS[funcao]
    return sum(pesos[nome] * valor for nome, valor in componentes(pos, jogador, funcao).items())
