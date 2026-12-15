"""Busca adversarial.

Etapa 6: depth-limited minimax sem pruning.
- Valores sempre do ponto de vista do lado que joga na raiz (MAX); o adversário é MIN.
- Fim de jogo é tratado antes do depth limit, em qualquer nó (inclusive nas folhas):
  sem lances legais = derrota de quem joga; tripla repetição e 30 jogadas só de damas = empate,
  com as mesmas regras de damas/game.py, considerando o histórico da partida até a raiz.
- Vitória e derrota são ajustadas pela distância: VITORIA − ply (vencer mais cedo vale mais)
  e DERROTA + ply (perder mais tarde vale mais).
- Guarda o valor de cada lance da raiz, não só o do melhor.

Etapa 7: alpha-beta pruning (fail-soft), contagem de cutoffs, move ordering e tipo de bound
de cada lance da raiz; opção exato_na_raiz para obter o valor exato de todos os lances.

Etapa 8: iterative deepening com limite de tempo, transposition table (Zobrist hashing),
principal variation de cada lance da raiz e eventos por callback (on_event).
- A transposition table só é usada em posições alcançadas por um lance irreversível (pedra ou
  captura), isto é, com contagem de jogadas só de damas igual a zero. Nessas posições nenhuma
  posição anterior pode se repetir, então o valor não depende do caminho (ver plano.md).
"""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, NamedTuple

from damas import zobrist
from damas.board import Posicao, nome_casa, salvar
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
# Valores acima disso (em módulo) são vitória/derrota ajustadas pela distância.
LIMIAR_FIM = VITORIA - 500
PROFUNDIDADE_MAXIMA = 100

# Tipos de bound (lances da raiz e transposition table).
EXATO = "exact"  # valor exato
LIMITE_SUPERIOR = "upper bound"  # o valor verdadeiro é <= valor
LIMITE_INFERIOR = "lower bound"  # o valor verdadeiro é >= valor (só na transposition table)
PODADO = "cut"  # não foi avaliado (poda na raiz); valor = None

Evento = dict
OnEvent = Callable[[Evento], None]


class ValorRaiz(NamedTuple):
    lance: Lance
    valor: float | None
    bound: str
    # Principal variation: sequência esperada de lances, começando pelo próprio lance da raiz.
    pv: tuple[Lance, ...] = ()


@dataclass
class ResultadoBusca:
    melhor_lance: Lance | None
    valor: float
    profundidade: int
    funcao: str
    algoritmo: str = "minimax"
    # Valor, tipo de bound e principal variation de cada lance da raiz, na ordem em que foram buscados.
    valores_raiz: list[ValorRaiz] = field(default_factory=list)
    # Nós visitados: toda posição alcançada pela busca, inclusive a raiz e as folhas.
    nos_visitados: int = 0
    # Nós expandidos: posições cujos filhos foram gerados e explorados.
    nos_expandidos: int = 0
    # Cutoffs (podas) realizados pelo alpha-beta.
    cortes: int = 0
    # Consultas à transposition table que dispensaram a busca do nó.
    acertos_tt: int = 0
    tempo: float = 0.0

    @property
    def pv(self) -> tuple[Lance, ...]:
        """Principal variation do melhor lance."""
        for v in self.valores_raiz:
            if v.lance == self.melhor_lance:
                return v.pv
        return ()


class _Estado:
    """Posição + o necessário para detectar empates e o hash durante a busca."""

    def __init__(self, raiz: Partida | Posicao) -> None:
        if isinstance(raiz, Partida):
            self.pos = raiz.pos.copia()
            self.repeticoes = Counter({k: v for k, v in raiz.repeticoes.items() if v})
            self.jogadas_so_de_damas = raiz.jogadas_so_de_damas
        else:
            self.pos = raiz.copia()
            self.repeticoes = Counter({(tuple(self.pos.casas), self.pos.lado): 1})
            self.jogadas_so_de_damas = 0
        self.hash = zobrist.hash_posicao(self.pos)

    def fazer(self, lance: Lance):
        anterior = (self.jogadas_so_de_damas, self.hash)
        dama_sem_captura = abs(self.pos.casas[lance.origem]) == 2 and not lance.capturadas
        self.jogadas_so_de_damas = self.jogadas_so_de_damas + 1 if dama_sem_captura else 0
        self.hash = zobrist.atualizar(self.hash, self.pos, lance)
        info = fazer_lance(self.pos, lance)
        self.repeticoes[(tuple(self.pos.casas), self.pos.lado)] += 1
        return info, anterior

    def desfazer(self, lance: Lance, desfazer) -> None:
        info, (jogadas, h) = desfazer
        self.repeticoes[(tuple(self.pos.casas), self.pos.lado)] -= 1
        desfazer_lance(self.pos, lance, info)
        self.jogadas_so_de_damas, self.hash = jogadas, h

    def empate(self) -> bool:
        chave = (tuple(self.pos.casas), self.pos.lado)
        return (
            self.repeticoes[chave] >= REPETICOES_PARA_EMPATE
            or self.jogadas_so_de_damas >= JOGADAS_SO_DE_DAMAS_PARA_EMPATE
        )


def _valor_fim(estado: _Estado, jogador: int, ply: int) -> float:
    return DERROTA + ply if estado.pos.lado == jogador else VITORIA - ply


# ---------------------------------------------------------------------------
# Minimax (Etapa 6)
# ---------------------------------------------------------------------------

def minimax(raiz: Partida | Posicao, profundidade: int, funcao: str = "posicional") -> ResultadoBusca:
    """Minimax com depth limit, sem pruning. `raiz` pode ser uma Partida (considera o histórico
    para os empates) ou uma Posicao (sem histórico)."""
    if profundidade < 1:
        raise ValueError("a profundidade deve ser pelo menos 1")
    inicio = time.perf_counter()
    estado = _Estado(raiz)
    jogador = estado.pos.lado
    resultado = ResultadoBusca(None, 0.0, profundidade, funcao)

    def valor_no(ply: int, restante: int) -> tuple[float, tuple[Lance, ...]]:
        resultado.nos_visitados += 1
        lances = lances_legais(estado.pos)
        if not lances:  # quem joga perdeu
            return _valor_fim(estado, jogador, ply), ()
        if estado.empate():
            return VALOR_EMPATE, ()
        if restante == 0:
            return avaliar(estado.pos, jogador, funcao), ()
        resultado.nos_expandidos += 1
        maximizando = estado.pos.lado == jogador
        melhor, melhor_pv = (-INF if maximizando else INF), ()
        for lance in lances:
            desfazer = estado.fazer(lance)
            valor, pv = valor_no(ply + 1, restante - 1)
            estado.desfazer(lance, desfazer)
            if (valor > melhor) if maximizando else (valor < melhor):
                melhor, melhor_pv = valor, (lance,) + pv
        return melhor, melhor_pv

    # Raiz: expandida aqui para guardar o valor de cada lance.
    resultado.nos_visitados += 1
    lances = lances_legais(estado.pos)
    if not lances:
        resultado.valor = DERROTA
        return resultado
    resultado.nos_expandidos += 1
    for lance in lances:
        desfazer = estado.fazer(lance)
        valor, pv = valor_no(1, profundidade - 1)
        estado.desfazer(lance, desfazer)
        resultado.valores_raiz.append(ValorRaiz(lance, valor, EXATO, (lance,) + pv))
        if resultado.melhor_lance is None or valor > resultado.valor:
            resultado.melhor_lance, resultado.valor = lance, valor
    resultado.tempo = time.perf_counter() - inicio
    return resultado


# ---------------------------------------------------------------------------
# Alpha-beta com transposition table (Etapas 7 e 8)
# ---------------------------------------------------------------------------

def ordenar_lances(lances: list[Lance]) -> list[Lance]:
    """Move ordering: capturas primeiro, depois promoções, depois o restante (ordem estável)."""
    return sorted(lances, key=lambda l: (not l.capturadas, not l.promove))


def _valor_para_tt(valor: float, ply: int) -> float:
    """Vitória/derrota passam a ser medidas a partir do nó (e não da raiz) ao entrar na tabela."""
    if valor > LIMIAR_FIM:
        return valor + ply
    if valor < -LIMIAR_FIM:
        return valor - ply
    return valor


def _valor_da_tt(valor: float, ply: int) -> float:
    if valor > LIMIAR_FIM:
        return valor - ply
    if valor < -LIMIAR_FIM:
        return valor + ply
    return valor


class _TempoEsgotado(Exception):
    pass


class _AlphaBeta:
    def __init__(self, estado, jogador, funcao, ordenar, tt, prazo, estatisticas):
        self.estado = estado
        self.jogador = jogador
        self.funcao = funcao
        self.ordenar = ordenar
        self.tt = tt  # dict: hash -> (profundidade restante, valor, bound, melhor lance) ou None
        self.prazo = prazo
        self.est = estatisticas

    def ordem(self, lances: list[Lance], primeiro: Lance | None) -> list[Lance]:
        lances = ordenar_lances(lances) if self.ordenar else list(lances)
        if primeiro is not None and primeiro in lances:
            lances.remove(primeiro)
            lances.insert(0, primeiro)
        return lances

    def valor_no(self, ply: int, restante: int, alpha: float, beta: float) -> tuple[float, tuple[Lance, ...]]:
        est = self.est
        est.nos_visitados += 1
        if self.prazo is not None and est.nos_visitados % 512 == 0 and time.perf_counter() > self.prazo:
            raise _TempoEsgotado
        estado = self.estado
        usar_tt = self.tt is not None and restante > 0 and estado.jogadas_so_de_damas == 0
        lance_tt = None
        if usar_tt:
            entrada = self.tt.get(estado.hash)
            if entrada is not None:
                prof, valor, bound, lance_tt = entrada
                # Só reaproveita o valor de uma busca com exatamente a mesma profundidade restante.
                # Aceitar profundidade maior traria informação de além do depth limit (o valor
                # deixaria de ser o do minimax na profundidade pedida); ver plano.md, Etapa 11.
                if prof == restante:
                    valor = _valor_da_tt(valor, ply)
                    if (
                        bound == EXATO
                        or (bound == LIMITE_INFERIOR and valor >= beta)
                        or (bound == LIMITE_SUPERIOR and valor <= alpha)
                    ):
                        est.acertos_tt += 1
                        return valor, ()
        lances = lances_legais(estado.pos)
        if not lances:
            return _valor_fim(estado, self.jogador, ply), ()
        if estado.empate():
            return VALOR_EMPATE, ()
        if restante == 0:
            return avaliar(estado.pos, self.jogador, self.funcao), ()
        est.nos_expandidos += 1
        maximizando = estado.pos.lado == self.jogador
        alpha_original, beta_original = alpha, beta
        melhor, melhor_pv, melhor_lance = (-INF if maximizando else INF), (), None
        for lance in self.ordem(lances, lance_tt):
            desfazer = estado.fazer(lance)
            valor, pv = self.valor_no(ply + 1, restante - 1, alpha, beta)
            estado.desfazer(lance, desfazer)
            if (valor > melhor) if maximizando else (valor < melhor):
                melhor, melhor_pv, melhor_lance = valor, (lance,) + pv, lance
            if maximizando:
                alpha = max(alpha, valor)
            else:
                beta = min(beta, valor)
            if alpha >= beta:
                est.cortes += 1
                break
        if usar_tt:
            if melhor <= alpha_original:
                bound = LIMITE_SUPERIOR
            elif melhor >= beta_original:
                bound = LIMITE_INFERIOR
            else:
                bound = EXATO
            self.tt[estado.hash] = (restante, _valor_para_tt(melhor, ply), bound, melhor_lance)
        return melhor, melhor_pv

    def completar_pv(self, pv: tuple[Lance, ...], tamanho: int) -> tuple[Lance, ...]:
        """Uma busca cortada pela tabela devolve PV incompleta; completa seguindo o melhor lance
        guardado na tabela, enquanto ele for legal."""
        if self.tt is None or len(pv) >= tamanho:
            return pv
        feitos = []
        for lance in pv:
            feitos.append((lance, self.estado.fazer(lance)))
        completa = list(pv)
        vistos = {self.estado.hash}
        while len(completa) < tamanho:
            entrada = self.tt.get(self.estado.hash)
            if entrada is None or entrada[3] is None or entrada[3] not in lances_legais(self.estado.pos):
                break
            lance = entrada[3]
            completa.append(lance)
            feitos.append((lance, self.estado.fazer(lance)))
            if self.estado.hash in vistos:
                break
            vistos.add(self.estado.hash)
        for lance, desfazer in reversed(feitos):
            self.estado.desfazer(lance, desfazer)
        return tuple(completa)


def _lance_json(lance: Lance | None) -> dict | None:
    if lance is None:
        return None
    return {
        "notacao": lance.notacao(),
        "caminho": [nome_casa(c) for c in lance.caminho],
        "capturadas": [nome_casa(c) for c in lance.capturadas],
        "promove": lance.promove,
    }


def _iteracao(
    busca: _AlphaBeta,
    profundidade: int,
    exato_na_raiz: bool,
    primeiro: Lance | None,
    on_event: OnEvent | None,
) -> tuple[Lance | None, float, list[ValorRaiz]]:
    """Uma iteração completa de alpha-beta na raiz, com a profundidade dada."""
    estado, est = busca.estado, busca.est
    est.nos_visitados += 1
    lances = lances_legais(estado.pos)
    if not lances:
        return None, DERROTA, []
    est.nos_expandidos += 1
    valor_maximo = VITORIA - 1  # vitória no próximo lance: nenhum lance vale mais que isso
    melhor, melhor_lance = -INF, None
    valores: list[ValorRaiz] = []
    for lance in busca.ordem(lances, primeiro):
        if melhor >= valor_maximo and not exato_na_raiz:
            valores.append(ValorRaiz(lance, None, PODADO, ()))
            est.cortes += 1
            if on_event:
                on_event({"tipo": "cutoff", "profundidade": profundidade, "lance": _lance_json(lance)})
            continue
        alpha = -INF if exato_na_raiz else melhor - TOLERANCIA
        desfazer = estado.fazer(lance)
        valor, pv = busca.valor_no(1, profundidade - 1, alpha, INF)
        estado.desfazer(lance, desfazer)
        bound = EXATO if valor > alpha else LIMITE_SUPERIOR
        pv = busca.completar_pv((lance,) + pv, profundidade)
        valores.append(ValorRaiz(lance, valor, bound, pv))
        if on_event:
            on_event({
                "tipo": "root_move",
                "profundidade": profundidade,
                "lance": _lance_json(lance),
                "valor": valor,
                "bound": bound,
                "pv": [l.notacao() for l in pv],
            })
        if valor > melhor:
            melhor, melhor_lance = valor, lance
    return melhor_lance, melhor, valores


def _evento_inicio(estado: _Estado, funcao: str, profundidade_max, tempo_limite, exato_na_raiz, usar_tt) -> Evento:
    return {
        "tipo": "search_start",
        "posicao": salvar(estado.pos),
        "funcao": funcao,
        "profundidade_max": profundidade_max,
        "tempo_limite": tempo_limite,
        "exato_na_raiz": exato_na_raiz,
        "transposition_table": usar_tt,
    }


def _evento_fim(tipo: str, r: ResultadoBusca) -> Evento:
    evento = {
        "tipo": tipo,
        "profundidade": r.profundidade,
        "valor": r.valor,
        "nos_visitados": r.nos_visitados,
        "nos_expandidos": r.nos_expandidos,
        "cortes": r.cortes,
        "acertos_tt": r.acertos_tt,
        "tempo": r.tempo,
    }
    if tipo == "depth_done":
        evento["melhor_lance"] = _lance_json(r.melhor_lance)
    else:
        evento["lance"] = _lance_json(r.melhor_lance)
        evento["pv"] = [l.notacao() for l in r.pv]
    return evento


def alphabeta(
    raiz: Partida | Posicao,
    profundidade: int,
    funcao: str = "posicional",
    exato_na_raiz: bool = False,
    ordenar: bool = True,
    usar_tt: bool = False,
    on_event: OnEvent | None = None,
) -> ResultadoBusca:
    """Minimax com alpha-beta pruning (fail-soft), numa única profundidade. Mesmo valor que minimax().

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
    return buscar(
        raiz,
        profundidade_max=profundidade,
        funcao=funcao,
        exato_na_raiz=exato_na_raiz,
        ordenar=ordenar,
        usar_tt=usar_tt,
        on_event=on_event,
        iterativo=False,
    )


def buscar(
    raiz: Partida | Posicao,
    profundidade_max: int | None = None,
    tempo_limite: float | None = None,
    funcao: str = "posicional",
    exato_na_raiz: bool = False,
    ordenar: bool = True,
    usar_tt: bool = True,
    on_event: OnEvent | None = None,
    iterativo: bool = True,
) -> ResultadoBusca:
    """Iterative deepening: alpha-beta nas profundidades 1, 2, ... até profundidade_max ou até
    acabar o tempo_limite (segundos). Cada iteração começa pelo melhor lance da anterior.

    Com tempo_limite, a iteração interrompida é descartada e vale a última concluída
    (a profundidade 1 sempre é concluída). Contagens de nós e cortes somam todas as iterações.
    Para experimentos reprodutíveis, use só profundidade_max (nunca tempo_limite).
    """
    if profundidade_max is None and tempo_limite is None:
        raise ValueError("informe profundidade_max, tempo_limite ou os dois")
    if profundidade_max is not None and profundidade_max < 1:
        raise ValueError("a profundidade deve ser pelo menos 1")
    inicio = time.perf_counter()
    estado = _Estado(raiz)
    jogador = estado.pos.lado
    limite = profundidade_max if profundidade_max is not None else PROFUNDIDADE_MAXIMA
    resultado = ResultadoBusca(None, 0.0, 0, funcao, "alphabeta")
    busca = _AlphaBeta(estado, jogador, funcao, ordenar, {} if usar_tt else None, None, resultado)
    if on_event:
        on_event(_evento_inicio(estado, funcao, profundidade_max, tempo_limite, exato_na_raiz, usar_tt))

    profundidades = range(1, limite + 1) if iterativo else [limite]
    for profundidade in profundidades:
        if tempo_limite is not None and profundidade > 1:
            busca.prazo = inicio + tempo_limite
            if time.perf_counter() > busca.prazo:
                break
        try:
            melhor_lance, valor, valores = _iteracao(
                busca, profundidade, exato_na_raiz, resultado.melhor_lance, on_event
            )
        except _TempoEsgotado:
            break
        resultado.melhor_lance, resultado.valor = melhor_lance, valor
        resultado.valores_raiz, resultado.profundidade = valores, profundidade
        resultado.tempo = time.perf_counter() - inicio
        if on_event:
            on_event(_evento_fim("depth_done", resultado))
        if melhor_lance is None:  # sem lances legais na raiz
            break

    resultado.tempo = time.perf_counter() - inicio
    if on_event:
        on_event(_evento_fim("best_move", resultado))
    return resultado


def no_de_jogadas(n: int) -> str:
    return "1 jogada" if n == 1 else f"{n} jogadas"


def formatar_valor(valor: float | None) -> str:
    """Valor do ponto de vista de quem joga: '+0.12', ou vitória/derrota em N jogadas."""
    if valor is None:
        return "não avaliado"
    if valor > LIMIAR_FIM:
        return f"vitória em {no_de_jogadas(round(VITORIA - valor))}"
    if valor < -LIMIAR_FIM:
        return f"derrota em {no_de_jogadas(round(VITORIA + valor))}"
    return f"{valor:+.2f}"


def melhores_lances(resultado: ResultadoBusca, tolerancia: float = TOLERANCIA) -> list[Lance]:
    """Lances da raiz com valor exato empatado com o melhor valor."""
    return [
        v.lance
        for v in resultado.valores_raiz
        if v.bound == EXATO and v.valor >= resultado.valor - tolerancia
    ]
