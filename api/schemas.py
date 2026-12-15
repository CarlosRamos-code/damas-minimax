"""Formatos de entrada e saída da API (Pydantic). São a fonte única: o MCP server reaproveita estes modelos."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from api.config import config
from damas.board import PRETAS, Posicao, carregar, nome_casa
from damas.explain import Explicacao
from damas.limites import PROFUNDIDADE_MINIMA, PROFUNDIDADE_PADRAO, ler_profundidade
from damas.rules import Lance, Legalidade
from damas.search import ResultadoBusca, formatar_valor

EXEMPLO = "W:Wa3,e3,b4,d4:Bg5,e7,g7"
Lado = Literal["brancas", "pretas"]
Avaliacao = Literal["material", "posicional", "mobilidade"]


def nome_lado(pos: Posicao) -> Lado:
    return "pretas" if pos.lado == PRETAS else "brancas"


# ---------------------------------------------------------------- entrada

class PedidoPosicao(BaseModel):
    posicao: str = Field(
        max_length=200,
        description="Posição em FEN do PDN com casas algébricas: lado a jogar (W ou B), brancas e pretas; "
                    "K antes da casa indica dama.",
        examples=[EXEMPLO],
    )

    @field_validator("posicao")
    @classmethod
    def _posicao_valida(cls, texto: str) -> str:
        try:
            carregar(texto)
        except ValueError as erro:
            raise ValueError(f"posição inválida: {erro}") from None
        return texto

    def carregar(self) -> Posicao:
        return carregar(self.posicao)


class PedidoAnalise(PedidoPosicao):
    profundidade: int = Field(
        default=PROFUNDIDADE_PADRAO,
        description="Quantas jogadas à frente a busca enxerga.",
        json_schema_extra={"minimum": PROFUNDIDADE_MINIMA, "maximum": config.profundidade_maxima},
    )
    avaliacao: Avaliacao = Field(default="posicional", description="Evaluation function usada nas folhas.")

    @field_validator("profundidade", mode="before")
    @classmethod
    def _profundidade_valida(cls, valor: object) -> int:
        return ler_profundidade(valor, config.profundidade_maxima)


# ---------------------------------------------------------------- saída

class LanceSaida(BaseModel):
    notacao: str = Field(examples=["c3:e5:c7"])
    caminho: list[str] = Field(description="Casas por onde a peça passa, da origem ao destino.")
    capturadas: list[str] = Field(description="Casas das peças capturadas.")
    promove: bool

    @classmethod
    def de(cls, lance: Lance) -> LanceSaida:
        return cls(notacao=lance.notacao(), caminho=[nome_casa(c) for c in lance.caminho],
                   capturadas=[nome_casa(c) for c in lance.capturadas], promove=lance.promove)


class LancesLegais(BaseModel):
    lado: Lado
    lances: list[LanceSaida] = Field(description="Vazio quando o lado a jogar perdeu.")
    motivos: list[Literal["unico_lance", "captura_obrigatoria", "lei_da_maioria"]] = Field(
        description="Regras que restringiram a escolha.")

    @classmethod
    def de(cls, pos: Posicao, legalidade: Legalidade) -> LancesLegais:
        return cls(lado=nome_lado(pos), lances=[LanceSaida.de(l) for l in legalidade.lances],
                   motivos=list(legalidade.motivos))


class ValorDoLance(BaseModel):
    lance: str
    valor: float | None = Field(description="Nulo quando o lance foi podado sem ser avaliado.")
    bound: Literal["exact", "upper bound", "lower bound", "cut"] = Field(
        description="exact: valor exato; upper bound: o valor verdadeiro é no máximo este; cut: não avaliado.")
    principal_variation: list[str]


class Metricas(BaseModel):
    nos_visitados: int
    nos_expandidos: int
    cortes: int
    acertos_tt: int
    tempo: float = Field(description="Segundos de busca.")


class Busca(BaseModel):
    """O que toda resposta baseada em busca informa."""

    lado: Lado
    avaliacao: Avaliacao
    profundidade_pedida: int
    profundidade_concluida: int
    tempo_esgotado: bool = Field(
        description="Verdadeiro quando o tempo máximo acabou antes da profundidade pedida. "
                    "A resposta vale para a profundidade concluída.")


class Analise(Busca):
    melhor_lance: str | None = Field(description="Nulo quando não há lances legais: o lado a jogar perdeu.")
    valor: float | None = Field(description="Do ponto de vista de quem joga.")
    valor_texto: str | None = Field(examples=["+0.12", "vitória em 3 jogadas"])
    principal_variation: list[str]
    valores_raiz: list[ValorDoLance]
    metricas: Metricas


class Componente(BaseModel):
    componente: str
    melhor: float
    segundo: float | None
    diferenca_ponderada: float | None


class ExplicacaoSaida(Busca):
    lance: str | None
    valor: float | None
    frase: str
    motivo_regra: Literal["unico_lance", "captura_obrigatoria", "lei_da_maioria"] | None
    principal_variation: list[str]
    segundo_lance: str | None
    margem: float | None
    margem_minima: bool = Field(description="Verdadeiro quando a margem é um mínimo, e não o valor exato.")
    componentes: list[Componente]
    eventos: list[str]


def _busca(pos: Posicao, pedido: PedidoAnalise, r: ResultadoBusca) -> dict:
    return {
        "lado": nome_lado(pos), "avaliacao": pedido.avaliacao,
        "profundidade_pedida": pedido.profundidade, "profundidade_concluida": r.profundidade,
        # Sem lances legais a busca para na profundidade 1, mas não por falta de tempo.
        "tempo_esgotado": r.melhor_lance is not None and r.profundidade < pedido.profundidade,
    }


def montar_analise(pos: Posicao, pedido: PedidoAnalise, r: ResultadoBusca) -> Analise:
    tem_lance = r.melhor_lance is not None
    return Analise(
        **_busca(pos, pedido, r),
        melhor_lance=r.melhor_lance.notacao() if tem_lance else None,
        valor=r.valor if tem_lance else None,
        valor_texto=formatar_valor(r.valor) if tem_lance else None,
        principal_variation=[l.notacao() for l in r.pv],
        valores_raiz=[ValorDoLance(lance=v.lance.notacao(), valor=v.valor, bound=v.bound,
                                   principal_variation=[l.notacao() for l in v.pv]) for v in r.valores_raiz],
        metricas=Metricas(nos_visitados=r.nos_visitados, nos_expandidos=r.nos_expandidos, cortes=r.cortes,
                          acertos_tt=r.acertos_tt, tempo=r.tempo),
    )


def montar_explicacao(pos: Posicao, pedido: PedidoAnalise, r: ResultadoBusca, e: Explicacao) -> ExplicacaoSaida:
    return ExplicacaoSaida(
        **_busca(pos, pedido, r),
        lance=e.lance, valor=e.valor, frase=e.frase, motivo_regra=e.motivo_regra,
        principal_variation=list(e.pv), segundo_lance=e.segundo_lance, margem=e.margem, margem_minima=e.margem_minima,
        componentes=[Componente(componente=l.componente, melhor=l.melhor, segundo=l.segundo,
                                diferenca_ponderada=l.diferenca_ponderada) for l in e.tabela],
        eventos=list(e.eventos),
    )


class Saude(BaseModel):
    status: Literal["ok"]
    profundidade_maxima: int
    tempo_maximo: float


class ErroDeCampo(BaseModel):
    campo: str = Field(examples=["profundidade"])
    mensagem: str = Field(examples=["11 passa do máximo, que é 10: use um número inteiro de 1 a 10."])


class ErroDeValidacao(BaseModel):
    detail: list[ErroDeCampo]
