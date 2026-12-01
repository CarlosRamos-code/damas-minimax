"""Busca adversarial.

Etapa 6: depth-limited minimax sem pruning.
Etapa 7: alpha-beta pruning (fail-soft), contagem de cutoffs, move ordering e tipo de bound
de cada lance da raiz; opção exato_na_raiz para obter o valor exato de todos os lances.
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
from typing import NamedTuple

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
INF = float("inf")
# Margem usada na raiz do alpha-beta para que lances empatados com o melhor saiam com valor exato.
TOLERANCIA = 1e-9

# Tipos de bound dos lances da raiz.
EXATO = "exact"  # valor exato
LIMITE_SUPERIOR = "upper bound"  # o valor verdadeiro é <= valor
PODADO = "cut"  # não foi avaliado (poda na raiz); valor = None


class ValorRaiz(NamedTuple):
    lance: Lance
    valor: float | None
    bound: str


@dataclass
class ResultadoBusca:
    melhor_lance: Lance | None
    valor: float
    profundidade: int
    funcao: str
    algoritmo: str = "minimax"
    # Valor e tipo de bound de cada lance da raiz, na ordem em que foram buscados.
    valores_raiz: list[ValorRaiz] = field(default_factory=list)
    # Nós visitados: toda posição alcançada pela busca, inclusive a raiz e as folhas.
    nos_visitados: int = 0
    # Nós expandidos: posições cujos filhos foram gerados e explorados.
    nos_expandidos: int = 0
    # Cutoffs (podas) realizados pelo alpha-beta.
    cortes: int = 0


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
        resultado.valores_raiz.append(ValorRaiz(lance, valor, EXATO))
        if resultado.melhor_lance is None or valor > resultado.valor:
            resultado.melhor_lance, resultado.valor = lance, valor
    return resultado


def ordenar_lances(lances: list[Lance]) -> list[Lance]:
    """Move ordering: capturas primeiro, depois promoções, depois o restante (ordem estável)."""
    return sorted(lances, key=lambda l: (not l.capturadas, not l.promove))


def alphabeta(
    raiz: Partida | Posicao,
    profundidade: int,
    funcao: str = "posicional",
    exato_na_raiz: bool = False,
    ordenar: bool = True,
) -> ResultadoBusca:
    """Minimax com alpha-beta pruning (fail-soft). Devolve o mesmo valor que minimax().

    Na raiz, cada lance recebe um tipo de bound:
    - EXATO: o valor é exato (o melhor lance e os empatados com ele);
    - LIMITE_SUPERIOR: o lance é pior que o melhor; o valor verdadeiro é <= o valor guardado;
    - PODADO: não chegou a ser buscado, porque já havia uma vitória imediata (valor máximo possível).
      Por isso, quando há mais de uma vitória imediata, só a primeira aparece em melhores_lances().
    Com exato_na_raiz=True, cada lance da raiz é buscado com janela completa (sem pruning no
    primeiro nível): todos saem EXATO, com os mesmos valores do minimax (modo análise, mais lento).
    """
    if profundidade < 1:
        raise ValueError("a profundidade deve ser pelo menos 1")
    estado = _Estado(raiz)
    jogador = estado.pos.lado
    resultado = ResultadoBusca(None, 0.0, profundidade, funcao, "alphabeta")
    ordem = ordenar_lances if ordenar else (lambda lances: lances)

    def valor_no(ply: int, restante: int, alpha: float, beta: float) -> float:
        resultado.nos_visitados += 1
        lances = lances_legais(estado.pos)
        if not lances:
            return DERROTA + ply if estado.pos.lado == jogador else VITORIA - ply
        if estado.empate():
            return VALOR_EMPATE
        if restante == 0:
            return avaliar(estado.pos, jogador, funcao)
        resultado.nos_expandidos += 1
        maximizando = estado.pos.lado == jogador
        melhor = -INF if maximizando else INF
        for lance in ordem(lances):
            desfazer = estado.fazer(lance)
            valor = valor_no(ply + 1, restante - 1, alpha, beta)
            estado.desfazer(lance, desfazer)
            if maximizando:
                melhor = max(melhor, valor)
                alpha = max(alpha, valor)
            else:
                melhor = min(melhor, valor)
                beta = min(beta, valor)
            if alpha >= beta:
                resultado.cortes += 1
                break
        return melhor

    resultado.nos_visitados += 1
    lances = lances_legais(estado.pos)
    if not lances:
        resultado.valor = DERROTA
        return resultado
    resultado.nos_expandidos += 1
    valor_maximo = VITORIA - 1  # vitória no próximo lance: nenhum lance vale mais que isso
    melhor = -INF
    for lance in ordem(lances):
        if melhor >= valor_maximo and not exato_na_raiz:
            resultado.valores_raiz.append(ValorRaiz(lance, None, PODADO))
            resultado.cortes += 1
            continue
        alpha = -INF if exato_na_raiz else melhor - TOLERANCIA
        desfazer = estado.fazer(lance)
        valor = valor_no(1, profundidade - 1, alpha, INF)
        estado.desfazer(lance, desfazer)
        bound = EXATO if valor > alpha else LIMITE_SUPERIOR
        resultado.valores_raiz.append(ValorRaiz(lance, valor, bound))
        if valor > melhor:
            melhor = valor
            resultado.melhor_lance, resultado.valor = lance, valor
    # Um lance que era o melhor quando foi buscado pode ter sido superado depois: continua EXATO.
    return resultado


def melhores_lances(resultado: ResultadoBusca, tolerancia: float = TOLERANCIA) -> list[Lance]:
    """Lances da raiz com valor exato empatado com o melhor valor."""
    return [
        v.lance
        for v in resultado.valores_raiz
        if v.bound == EXATO and v.valor >= resultado.valor - tolerancia
    ]
