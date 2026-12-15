"""Jogar contra o agente no terminal.

Exemplo:
    python scripts/play.py --profundidade 6 --avaliacao posicional
    python scripts/play.py --cor pretas --posicao "W:Wc3,e3:Bd6,f6"
"""

from __future__ import annotations

import argparse
from typing import Callable

import _comum  # noqa: F401  (ajusta o caminho de importação)
from _comum import adicionar_argumentos_busca, formatar_valor

from damas.agents import AgenteHumano, AgenteMinimax
from damas.board import BRANCAS, PRETAS, carregar, texto_tabuleiro
from damas.game import EMPATE, Partida
from damas.limites import pedir_profundidade

NOMES_LADO = {BRANCAS: "brancas", PRETAS: "pretas"}
NOMES_MOTIVO = {
    "sem_pecas": "sem peças",
    "sem_lances": "sem lances legais",
    "15_lances_so_de_damas": "15 lances de cada lado só com damas",
    "tripla_repeticao": "tripla repetição",
}


def main(argv: list[str] | None = None, entrada: Callable[[str], str] = input, saida: Callable[[str], None] = print) -> Partida:
    parser = argparse.ArgumentParser(description="Humano × agente minimax no terminal.")
    adicionar_argumentos_busca(parser)
    parser.add_argument("--cor", choices=("brancas", "pretas"), default="brancas", help="cor do humano (padrão: brancas)")
    parser.add_argument("--posicao", help="posição inicial em FEN (padrão: posição inicial do jogo)")
    parser.add_argument("--semente", type=int, help="semente para desempatar lances de mesmo valor")
    args = parser.parse_args(argv)
    profundidade = pedir_profundidade(args.profundidade, parser, None if entrada is input else entrada, saida)

    humano = AgenteHumano(entrada=entrada, saida=saida)
    agente = AgenteMinimax(profundidade, args.avaliacao, semente=args.semente)
    lado_humano = BRANCAS if args.cor == "brancas" else PRETAS
    partida = Partida(carregar(args.posicao) if args.posicao else None)

    saida(f"Você joga com as {args.cor}. Agente: profundidade {profundidade}, avaliação {args.avaliacao}.")
    while not partida.terminada:
        if partida.pos.lado == lado_humano:
            lance = humano.escolher_lance(partida)
            saida(f"Você jogou {lance.notacao()}")
        else:
            lance = agente.escolher_lance(partida)
            r = agente.ultimo_resultado
            saida(
                f"Agente jogou {lance.notacao()}  (valor {formatar_valor(r.valor)}, "
                f"{r.nos_expandidos} nós expandidos, {r.tempo:.2f} s)"
            )
        partida.jogar(lance)

    saida(texto_tabuleiro(partida.pos))
    motivo = NOMES_MOTIVO.get(partida.motivo, partida.motivo)
    if partida.vencedor == EMPATE:
        saida(f"Empate ({motivo}).")
    else:
        quem = "Você venceu" if partida.vencedor == lado_humano else "O agente venceu"
        saida(f"{quem}: as {NOMES_LADO[-partida.vencedor]} ficaram {motivo}.")
    return partida


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPartida interrompida.")
