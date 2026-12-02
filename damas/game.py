"""Estado da partida: aplicar/desfazer lances, fim de jogo e empate.

Fim de jogo (FMJD 6.1): perde o lado que, na sua vez, não tem peças ou não tem lances legais.

Empate (decisão registrada em plano.md, regras FMJD):
- 15 lances seguidos de cada lado (30 jogadas) só com damas, sem mover pedras e sem captura (FMJD 7.2.5);
- tripla repetição: a mesma posição, com o mesmo lado a jogar, pela terceira vez (FMJD 7.2.3).
"""

from __future__ import annotations

from collections import Counter

from damas.board import BRANCAS, VAZIO, Posicao, posicao_inicial
from damas.rules import Lance, lances_legais

EMPATE = 0

# Motivos de fim de jogo.
SEM_PECAS = "sem_pecas"
SEM_LANCES = "sem_lances"
LANCES_SO_DE_DAMAS = "15_lances_so_de_damas"
TRIPLA_REPETICAO = "tripla_repeticao"

# Fases da partida (ver plano.md, Etapa 10).
ABERTURA = "abertura"
MEIO_JOGO = "meio-jogo"
FINAL_COM_DAMAS = "final com damas"
JOGADAS_DA_ABERTURA = 20

# 15 lances de cada lado = 30 jogadas (meio-lances).
JOGADAS_SO_DE_DAMAS_PARA_EMPATE = 30
REPETICOES_PARA_EMPATE = 3

Desfazer = tuple[int, tuple[int, ...]]


def fazer_lance(pos: Posicao, lance: Lance) -> Desfazer:
    """Aplica o lance na própria posição (in place) e devolve o necessário para desfazê-lo."""
    peca = pos.casas[lance.origem]
    valores_capturados = tuple(pos.casas[c] for c in lance.capturadas)
    pos.casas[lance.origem] = VAZIO
    for casa in lance.capturadas:
        pos.casas[casa] = VAZIO
    pos.casas[lance.destino] = peca * 2 if lance.promove else peca
    pos.lado = -pos.lado
    return peca, valores_capturados


def desfazer_lance(pos: Posicao, lance: Lance, desfazer: Desfazer) -> None:
    """Desfaz, na própria posição, um lance aplicado por fazer_lance."""
    peca, valores_capturados = desfazer
    pos.lado = -pos.lado
    pos.casas[lance.destino] = VAZIO
    for casa, valor in zip(lance.capturadas, valores_capturados):
        pos.casas[casa] = valor
    pos.casas[lance.origem] = peca


def aplicar_lance(pos: Posicao, lance: Lance) -> Posicao:
    """Devolve uma nova posição com o lance aplicado (a original não muda)."""
    nova = pos.copia()
    fazer_lance(nova, lance)
    return nova


def _chave(pos: Posicao) -> tuple:
    return tuple(pos.casas), pos.lado


class Partida:
    """Partida em andamento, com histórico, contadores de empate e resultado.

    vencedor: None enquanto a partida não terminou; BRANCAS, PRETAS ou EMPATE ao terminar.
    """

    def __init__(self, pos: Posicao | None = None) -> None:
        self.pos = pos.copia() if pos is not None else posicao_inicial()
        self.historico: list[tuple[Lance, Desfazer, int]] = []
        self.jogadas_so_de_damas = 0
        self.repeticoes: Counter = Counter({_chave(self.pos): 1})
        self.vencedor: int | None = None
        self.motivo: str | None = None
        self.legais: list[Lance] = []
        self._atualizar_fim()

    @property
    def terminada(self) -> bool:
        return self.vencedor is not None

    @property
    def lances(self) -> list[Lance]:
        return [lance for lance, _, _ in self.historico]

    def jogar(self, lance: Lance) -> None:
        if self.terminada:
            raise ValueError("a partida já terminou")
        if lance not in self.legais:
            raise ValueError(f"lance ilegal: {lance.notacao()}")
        anterior = self.jogadas_so_de_damas
        dama_sem_captura = abs(self.pos.casas[lance.origem]) == 2 and not lance.capturadas
        self.jogadas_so_de_damas = anterior + 1 if dama_sem_captura else 0
        desfazer = fazer_lance(self.pos, lance)
        self.repeticoes[_chave(self.pos)] += 1
        self.historico.append((lance, desfazer, anterior))
        self._atualizar_fim()

    def desfazer(self) -> Lance:
        """Desfaz o último lance e devolve-o."""
        if not self.historico:
            raise ValueError("não há lance para desfazer")
        lance, desfazer, anterior = self.historico.pop()
        self.repeticoes[_chave(self.pos)] -= 1
        desfazer_lance(self.pos, lance, desfazer)
        self.jogadas_so_de_damas = anterior
        self._atualizar_fim()
        return lance

    def _atualizar_fim(self) -> None:
        self.vencedor = None
        self.motivo = None
        self.legais = lances_legais(self.pos)
        lado = self.pos.lado
        tem_pecas = any(p != VAZIO and (p > 0) == (lado == BRANCAS) for p in self.pos.casas)
        if not tem_pecas:
            self.vencedor, self.motivo = -lado, SEM_PECAS
        elif not self.legais:
            self.vencedor, self.motivo = -lado, SEM_LANCES
        elif self.repeticoes[_chave(self.pos)] >= REPETICOES_PARA_EMPATE:
            self.vencedor, self.motivo = EMPATE, TRIPLA_REPETICAO
        elif self.jogadas_so_de_damas >= JOGADAS_SO_DE_DAMAS_PARA_EMPATE:
            self.vencedor, self.motivo = EMPATE, LANCES_SO_DE_DAMAS


def fase(pos: Posicao, jogadas: int) -> str:
    """Fase da partida: final com damas se há alguma dama no tabuleiro; abertura até a jogada 20
    (10 lances de cada lado) sem damas; meio-jogo no resto. `jogadas` = meio-lances já feitos."""
    if any(abs(peca) == 2 for peca in pos.casas):
        return FINAL_COM_DAMAS
    if jogadas <= JOGADAS_DA_ABERTURA:
        return ABERTURA
    return MEIO_JOGO
