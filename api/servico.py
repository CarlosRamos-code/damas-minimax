"""As operações do motor, comuns à API e ao MCP server: os dois chamam estas funções e devolvem o mesmo resultado."""

from __future__ import annotations

from api.config import config
from api.schemas import (
    Analise,
    ErroDeCampo,
    ExplicacaoSaida,
    LancesLegais,
    PedidoAnalise,
    PedidoPosicao,
    montar_analise,
    montar_explicacao,
)
from damas.board import Posicao
from damas.explain import explicar
from damas.rules import analisar_legalidade
from damas.search import ResultadoBusca, buscar

MENSAGENS = {
    "missing": "campo obrigatório",
    "json_invalid": "o corpo do pedido não é um JSON válido",
    "string_type": "deve ser um texto",
    "string_too_long": "texto longo demais para uma posição",
    "model_attributes_type": "o corpo do pedido deve ser um objeto JSON",
}


def traduzir_erros(erros: list[dict]) -> list[ErroDeCampo]:
    """Erros do Pydantic em português e sem o formato interno: só o campo e o motivo."""
    detalhes = []
    for e in erros:
        if e["type"] == "value_error":
            mensagem = str(e["ctx"]["error"])
        elif e["type"] == "literal_error":
            mensagem = f"valor inválido: use {e['ctx']['expected'].replace(' or ', ' ou ')}"
        else:
            mensagem = MENSAGENS.get(e["type"], e["msg"])
        # Na API o caminho começa por "body"; num JSON quebrado, o item seguinte é a posição do erro.
        loc = e["loc"][1:] if e["loc"][:1] == ("body",) else e["loc"]
        campo = next((str(p) for p in loc if isinstance(p, str)), "corpo")
        detalhes.append(ErroDeCampo(campo=campo, mensagem=mensagem))
    return detalhes


def _buscar(pos: Posicao, pedido: PedidoAnalise) -> ResultadoBusca:
    return buscar(pos, pedido.profundidade, tempo_limite=config.tempo_maximo, funcao=pedido.avaliacao)


def lances_legais(pedido: PedidoPosicao) -> LancesLegais:
    pos = pedido.carregar()
    return LancesLegais.de(pos, analisar_legalidade(pos))


def analisar(pedido: PedidoAnalise) -> Analise:
    pos = pedido.carregar()
    return montar_analise(pos, pedido, _buscar(pos, pedido))


def explicar_lance(pedido: PedidoAnalise) -> ExplicacaoSaida:
    pos = pedido.carregar()
    resultado = _buscar(pos, pedido)
    return montar_explicacao(pos, pedido, resultado, explicar(pos, resultado))
