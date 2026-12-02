"""Agentes: cada um escolhe um lance legal para a partida em andamento.

Etapa 4: agente aleatório e agente humano. Etapa 6: agente minimax.
"""

from __future__ import annotations

import random
from typing import Callable, Protocol

from damas.board import BRANCAS, Posicao, texto_tabuleiro
from damas.game import Partida
from damas.rules import Lance, encontrar_lance
from damas.search import alphabeta, buscar, melhores_lances, minimax


class Agente(Protocol):
    def escolher_lance(self, partida: Partida) -> Lance: ...


class AgenteAleatorio:
    """Escolhe um lance legal ao acaso. Com a mesma semente, joga sempre igual."""

    def __init__(self, semente: int | float | None = None) -> None:
        self.rng = random.Random(semente)

    def escolher_lance(self, partida: Partida) -> Lance:
        return self.rng.choice(partida.legais)


class AgenteHumano:
    """Lê o lance do teclado em notação algébrica (ex.: c3-d4, c3:e5:c7).

    entrada e saida podem ser trocadas (ex.: nos testes).
    """

    def __init__(
        self,
        entrada: Callable[[str], str] = input,
        saida: Callable[[str], None] = print,
    ) -> None:
        self.entrada = entrada
        self.saida = saida

    def escolher_lance(self, partida: Partida) -> Lance:
        self.saida(texto_tabuleiro(partida.pos))
        self.saida("Lances legais: " + ", ".join(l.notacao() for l in partida.legais))
        while True:
            texto = self.entrada("Seu lance: ")
            try:
                return encontrar_lance(partida.pos, texto)
            except ValueError as erro:
                self.saida(str(erro))


class AgenteMinimax:
    """Joga o melhor lance segundo o minimax com depth limit.

    algoritmo:
    - "id" (padrão): iterative deepening com transposition table até a profundidade fixa;
    - "alphabeta": alpha-beta numa única profundidade, sem transposition table;
    - "minimax": sem pruning.
    Os três dão o mesmo valor. Desempate entre lances de mesmo valor: sem semente, o primeiro em
    ordem de caminho (determinístico); com semente, sorteio reprodutível entre os empatados. Os
    algoritmos encontram o mesmo conjunto de empatados, então escolhem o mesmo lance (exceto quando
    há mais de uma vitória imediata: aí o alpha-beta poda as demais).
    """

    def __init__(
        self,
        profundidade: int,
        funcao: str = "posicional",
        semente: int | float | None = None,
        algoritmo: str = "id",
    ) -> None:
        if algoritmo not in ("id", "alphabeta", "minimax"):
            raise ValueError(f"algoritmo desconhecido: {algoritmo!r}")
        self.profundidade = profundidade
        self.funcao = funcao
        self.algoritmo = algoritmo
        self.rng = random.Random(semente) if semente is not None else None
        self.ultimo_resultado = None

    def escolher_lance(self, partida: Partida) -> Lance:
        if self.algoritmo == "id":
            self.ultimo_resultado = buscar(partida, self.profundidade, funcao=self.funcao)
        elif self.algoritmo == "alphabeta":
            self.ultimo_resultado = alphabeta(partida, self.profundidade, self.funcao)
        else:
            self.ultimo_resultado = minimax(partida, self.profundidade, self.funcao)
        empatados = sorted(melhores_lances(self.ultimo_resultado), key=lambda l: l.caminho)
        if self.rng is None:
            return empatados[0]
        return self.rng.choice(empatados)


def jogar_partida(brancas: Agente, pretas: Agente, pos: Posicao | None = None) -> Partida:
    """Joga até o fim e devolve a partida. As regras de empate garantem que ela termina."""
    partida = Partida(pos)
    while not partida.terminada:
        agente = brancas if partida.pos.lado == BRANCAS else pretas
        partida.jogar(agente.escolher_lance(partida))
    return partida
