"""Estado do visualizador a partir dos eventos (sem pygame, testável).

O visualizador só consome eventos: os da busca (search_start, root_move, cutoff, depth_done,
best_move) e dois eventos próprios do modo partida:
- lance_jogado: {"tipo": "lance_jogado", "lance": {...}}  (a peça anda; a explicação fica congelada)
- fim_de_partida: {"tipo": "fim_de_partida", "vencedor": "brancas"|"pretas"|"empate", "motivo": ...}

A LinhaDoTempo guarda os eventos e o estado depois de cada um, para avançar e voltar.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from damas.board import Posicao, carregar
from damas.explain import Explicacao, explicar
from damas.game import fazer_lance
from damas.rules import Lance, encontrar_lance
from damas.search import EXATO, ResultadoBusca, ValorRaiz


@dataclass(frozen=True)
class Candidato:
    """Um lance da raiz como o visualizador o mostra."""

    lance: Lance
    valor: float | None
    bound: str
    pv: tuple[Lance, ...] = ()


@dataclass(frozen=True)
class Estado:
    pos: Posicao | None = None
    funcao: str = "posicional"
    # Lances da última profundidade concluída (os que viram setas) e os da profundidade em andamento.
    candidatos: tuple[Candidato, ...] = ()
    em_andamento: tuple[Candidato, ...] = ()
    melhor: Lance | None = None
    valor: float | None = None
    metricas: dict = field(default_factory=dict)
    busca_concluida: bool = False
    explicacao: Explicacao | None = None
    # Lance jogado por último (para a animação) e a posição antes dele.
    ultimo_lance: Lance | None = None
    pos_antes_do_lance: Posicao | None = None
    fim: dict | None = None
    # Lance externo (ex.: o lance de um LLM na Etapa 21), desenhado em outra cor.
    lance_externo: Lance | None = None


def _lance(pos: Posicao, dados: dict) -> Lance:
    return encontrar_lance(pos, dados["notacao"])


def _pv(pos: Posicao, notacoes: list[str]) -> tuple[Lance, ...]:
    atual = pos.copia()
    lances = []
    for texto in notacoes:
        lance = encontrar_lance(atual, texto)
        lances.append(lance)
        fazer_lance(atual, lance)
    return tuple(lances)


def explicacao_dos_eventos(pos: Posicao, funcao: str, candidatos, melhor: Lance, valor: float) -> Explicacao:
    """Refaz a explicação só com o que está no trace (posição, lances da raiz e PVs)."""
    resultado = ResultadoBusca(melhor, valor, 0, funcao, "alphabeta")
    resultado.valores_raiz = [ValorRaiz(c.lance, c.valor, c.bound, c.pv) for c in candidatos]
    return explicar(pos, resultado)


def aplicar_evento(estado: Estado, evento: dict) -> Estado:
    tipo = evento["tipo"]
    if tipo == "search_start":
        pos = carregar(evento["posicao"])
        return replace(
            estado, pos=pos, funcao=evento["funcao"], candidatos=(), em_andamento=(), melhor=None,
            valor=None, metricas={}, busca_concluida=False, ultimo_lance=None, pos_antes_do_lance=None,
            # a explicação do lance anterior continua congelada até a nova busca terminar
        )
    if tipo in ("root_move", "cutoff"):
        lance = _lance(estado.pos, evento["lance"])
        if tipo == "root_move":
            candidato = Candidato(lance, evento["valor"], evento["bound"], _pv(estado.pos, evento["pv"]))
        else:
            candidato = Candidato(lance, None, "cut")
        return replace(estado, em_andamento=estado.em_andamento + (candidato,))
    if tipo == "depth_done":
        melhor = _lance(estado.pos, evento["melhor_lance"]) if evento["melhor_lance"] else None
        return replace(
            estado, candidatos=estado.em_andamento, em_andamento=(), melhor=melhor,
            valor=evento["valor"], metricas=dict(evento),
        )
    if tipo == "best_move":
        if evento["lance"] is None:
            return replace(estado, busca_concluida=True, metricas=dict(evento))
        melhor = _lance(estado.pos, evento["lance"])
        candidatos = estado.candidatos
        explicacao = explicacao_dos_eventos(estado.pos, estado.funcao, candidatos, melhor, evento["valor"])
        return replace(estado, melhor=melhor, valor=evento["valor"], metricas=dict(evento),
                       busca_concluida=True, explicacao=explicacao)
    if tipo == "lance_jogado":
        lance = _lance(estado.pos, evento["lance"])
        nova = estado.pos.copia()
        fazer_lance(nova, lance)
        return replace(estado, pos=nova, pos_antes_do_lance=estado.pos, ultimo_lance=lance,
                       candidatos=(), em_andamento=())
    if tipo == "fim_de_partida":
        return replace(estado, fim=dict(evento))
    return estado  # eventos desconhecidos são ignorados


class LinhaDoTempo:
    """Eventos + estado depois de cada evento. Só cresce (eventos novos chegam no modo ao vivo)."""

    def __init__(self, eventos: list[dict] | None = None) -> None:
        self.eventos: list[dict] = []
        self.estados: list[Estado] = [Estado()]
        for evento in eventos or []:
            self.adicionar(evento)

    def adicionar(self, evento: dict) -> None:
        self.eventos.append(evento)
        self.estados.append(aplicar_evento(self.estados[-1], evento))

    def __len__(self) -> int:
        return len(self.eventos)

    def estado(self, indice: int) -> Estado:
        """Estado depois de `indice` eventos (0 = nenhum evento)."""
        return self.estados[max(0, min(indice, len(self.eventos)))]


def candidato_exato(candidato: Candidato) -> bool:
    return candidato.bound == EXATO
