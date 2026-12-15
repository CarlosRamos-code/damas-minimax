"""Analisa uma posição e imprime o melhor lance.

Exemplo:
    python scripts/analyze.py --posicao "W:Wa3,e3,b4,d4:Bg5,e7,g7" --profundidade 8
    python scripts/analyze.py --posicao "<FEN>" --profundidade 8 --trace traces/minha_posicao.json --explicar
"""

from __future__ import annotations

import argparse
import sys
from typing import Callable

import _comum  # noqa: F401  (ajusta o caminho de importação)
from _comum import adicionar_argumentos_busca, formatar_valor

from damas.board import BRANCAS, carregar, texto_tabuleiro
from damas.explain import explicar
from damas.limites import pedir_profundidade
from damas.search import ResultadoBusca, buscar
from damas.trace import Gravador, gravar


def main(
    argv: list[str] | None = None,
    saida: Callable[[str], None] = print,
    entrada: Callable[[str], str] | None = None,
) -> ResultadoBusca:
    parser = argparse.ArgumentParser(description="Melhor lance de uma posição (iterative deepening + transposition table).")
    parser.add_argument("--posicao", required=True, help='posição em FEN, ex.: "W:Wa3,e3:Bg5,e7"')
    adicionar_argumentos_busca(parser)
    parser.add_argument("--trace", help="arquivo JSON onde salvar os eventos da busca")
    parser.add_argument("--explicar", action="store_true", help="imprime também a explicação do lance")
    args = parser.parse_args(argv)

    try:
        pos = carregar(args.posicao)
    except ValueError as erro:
        parser.error(f"posição inválida: {erro}")

    profundidade = pedir_profundidade(args.profundidade, parser, entrada, saida)
    gravador = Gravador() if args.trace else None
    resultado = buscar(pos, profundidade, funcao=args.avaliacao, on_event=gravador)

    saida(texto_tabuleiro(pos))
    if resultado.melhor_lance is None:
        saida("Sem lances legais: o lado a jogar perdeu.")
    else:
        lado = "brancas" if pos.lado == BRANCAS else "pretas"
        saida(f"Melhor lance:          {resultado.melhor_lance.notacao()}")
        saida(f"Valor:                 {formatar_valor(resultado.valor)}  (do ponto de vista das {lado})")
        saida(f"Principal variation:   {' '.join(l.notacao() for l in resultado.pv)}")
    saida(f"Profundidade:          {resultado.profundidade}  (avaliação {args.avaliacao})")
    saida(f"Nodes expanded:        {resultado.nos_expandidos}")
    saida(f"Tempo:                 {resultado.tempo:.2f} s")
    if args.explicar:
        saida("")
        saida(explicar(pos, resultado).texto())
    if gravador is not None:
        gravar(gravador.eventos, args.trace)
        saida(f"Trace salvo em {args.trace} ({len(gravador.eventos)} eventos)")
    return resultado


if __name__ == "__main__":
    main(sys.argv[1:])
