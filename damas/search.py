"""Busca adversarial.

Etapa 6: depth-limited minimax sem pruning.
- Valores sempre do ponto de vista do lado que joga na raiz (MAX); o adversário é MIN.
- Fim de jogo é tratado antes do depth limit, em qualquer nó (inclusive nas folhas):
  sem lances legais = derrota de quem joga; tripla repetição e 30 jogadas só de damas = empate,
  com as mesmas regras de damas/game.py, considerando o histórico da partida até a raiz.
- Vitória e derrota são ajustadas pela distância: VITORIA − ply (vencer mais cedo vale mais)
  e DERROTA + ply (perder mais tarde vale mais).
- Guarda o valor de cada lance da raiz, não só o do melhor.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from damas.board import Posicao
from damas.evaluation import DERROTA, VITORIA, avaliar
from damas.game import (
    JOGADAS_SO_DE_DAMAS_PARA_EMPATE,
    REPETICOES_PARA_EMPATE,
    Partida,
    desfazer_lance,
    fazer_lance,
)
from damas.rules import Lance, lances_legais

VALOR_EMPATE = 0.0


@dataclass
class ResultadoBusca:
    melhor_lance: Lance | None
    valor: float
    profundidade: int
    funcao: str
    # (lance, valor) de cada lance da raiz, na ordem em que foram gerados.
    valores_raiz: list[tuple[Lance, float]] = field(default_factory=list)
    # Nós visitados: toda posição alcançada pela busca, inclusive a raiz e as folhas.
    nos_visitados: int = 0
    # Nós expandidos: posições cujos filhos foram gerados e explorados.
    nos_expandidos: int = 0


class _Estado:
    """Posição + o necessário para detectar empates durante a busca."""

    def __init__(self, raiz: Partida | Posicao) -> None:
        if isinstance(raiz, Partida):
            self.pos = raiz.pos.copia()
            self.repeticoes = Counter({k: v for k, v in raiz.repeticoes.items() if v})
            self.jogadas_so_de_damas = raiz.jogadas_so_de_damas
        else:
            self.pos = raiz.copia()
            self.repeticoes = Counter({(tuple(self.pos.casas), self.pos.lado): 1})
            self.jogadas_so_de_damas = 0

    def fazer(self, lance: Lance):
        anterior = self.jogadas_so_de_damas
        dama_sem_captura = abs(self.pos.casas[lance.origem]) == 2 and not lance.capturadas
        self.jogadas_so_de_damas = anterior + 1 if dama_sem_captura else 0
        info = fazer_lance(self.pos, lance)
        self.repeticoes[(tuple(self.pos.casas), self.pos.lado)] += 1
        return info, anterior

    def desfazer(self, lance: Lance, desfazer) -> None:
        info, anterior = desfazer
        self.repeticoes[(tuple(self.pos.casas), self.pos.lado)] -= 1
        desfazer_lance(self.pos, lance, info)
        self.jogadas_so_de_damas = anterior

    def empate(self) -> bool:
        chave = (tuple(self.pos.casas), self.pos.lado)
        return (
            self.repeticoes[chave] >= REPETICOES_PARA_EMPATE
            or self.jogadas_so_de_damas >= JOGADAS_SO_DE_DAMAS_PARA_EMPATE
        )


def minimax(raiz: Partida | Posicao, profundidade: int, funcao: str = "posicional") -> ResultadoBusca:
    """Minimax com depth limit, sem pruning. `raiz` pode ser uma Partida (considera o histórico
    para os empates) ou uma Posicao (sem histórico)."""
    if profundidade < 1:
        raise ValueError("a profundidade deve ser pelo menos 1")
    estado = _Estado(raiz)
    jogador = estado.pos.lado
    resultado = ResultadoBusca(None, 0.0, profundidade, funcao)

    def valor_no(ply: int, restante: int) -> float:
        resultado.nos_visitados += 1
        lances = lances_legais(estado.pos)
        if not lances:  # quem joga perdeu
            return DERROTA + ply if estado.pos.lado == jogador else VITORIA - ply
        if estado.empate():
            return VALOR_EMPATE
        if restante == 0:
            return avaliar(estado.pos, jogador, funcao)
        resultado.nos_expandidos += 1
        maximizando = estado.pos.lado == jogador
        melhor = float("-inf") if maximizando else float("inf")
        for lance in lances:
            desfazer = estado.fazer(lance)
            valor = valor_no(ply + 1, restante - 1)
            estado.desfazer(lance, desfazer)
            melhor = max(melhor, valor) if maximizando else min(melhor, valor)
        return melhor

    # Raiz: expandida aqui para guardar o valor de cada lance.
    resultado.nos_visitados += 1
    lances = lances_legais(estado.pos)
    if not lances:
        resultado.valor = DERROTA
        return resultado
    resultado.nos_expandidos += 1
    for lance in lances:
        desfazer = estado.fazer(lance)
        valor = valor_no(1, profundidade - 1)
        estado.desfazer(lance, desfazer)
        resultado.valores_raiz.append((lance, valor))
        if resultado.melhor_lance is None or valor > resultado.valor:
            resultado.melhor_lance, resultado.valor = lance, valor
    return resultado


def melhores_lances(resultado: ResultadoBusca, tolerancia: float = 1e-9) -> list[Lance]:
    """Todos os lances da raiz empatados com o melhor valor."""
    return [l for l, v in resultado.valores_raiz if v >= resultado.valor - tolerancia]
