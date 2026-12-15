"""O motor de damas como serviço HTTP.

    uvicorn api.main:app          # documentação interativa em http://localhost:8000/docs
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api.config import config
from api.schemas import (
    Analise,
    ErroDeValidacao,
    ExplicacaoSaida,
    LancesLegais,
    PedidoAnalise,
    PedidoPosicao,
    Saude,
    montar_analise,
    montar_explicacao,
)
from damas.board import Posicao
from damas.explain import explicar
from damas.rules import analisar_legalidade
from damas.search import ResultadoBusca, buscar

app = FastAPI(
    title="Motor de damas brasileiras",
    description="Lances legais, análise e explicação de posições de damas brasileiras (regras da FMJD).",
    version="1.0.0",
)
ERRO_422 = {422: {"model": ErroDeValidacao, "description": "Pedido inválido, com o motivo de cada campo."}}

MENSAGENS = {
    "missing": "campo obrigatório",
    "json_invalid": "o corpo do pedido não é um JSON válido",
    "string_type": "deve ser um texto",
    "string_too_long": "texto longo demais para uma posição",
    "model_attributes_type": "o corpo do pedido deve ser um objeto JSON",
}


@app.exception_handler(RequestValidationError)
async def pedido_invalido(_request: Request, erro: RequestValidationError) -> JSONResponse:
    """Erros em português e sem o formato interno do Pydantic."""
    detalhes = []
    for e in erro.errors():
        if e["type"] == "value_error":
            mensagem = str(e["ctx"]["error"])
        elif e["type"] == "literal_error":
            mensagem = f"valor inválido: use {e['ctx']['expected'].replace(' or ', ' ou ')}"
        else:
            mensagem = MENSAGENS.get(e["type"], e["msg"])
        # O caminho vem como ("body", "campo"); num JSON quebrado, o segundo item é a posição do erro.
        campo = next((str(p) for p in e["loc"][1:] if isinstance(p, str)), "corpo")
        detalhes.append({"campo": campo, "mensagem": mensagem})
    return JSONResponse(status_code=422, content={"detail": detalhes})


def _buscar(pos: Posicao, pedido: PedidoAnalise) -> ResultadoBusca:
    return buscar(pos, pedido.profundidade, tempo_limite=config.tempo_maximo, funcao=pedido.avaliacao)


# Funções comuns (sem async): o FastAPI as roda em threads, e uma busca longa não trava o /health.

@app.get("/health", summary="O serviço está no ar?")
def health() -> Saude:
    return Saude(status="ok", profundidade_maxima=config.profundidade_maxima, tempo_maximo=config.tempo_maximo)


@app.post("/legal-moves", responses=ERRO_422, summary="Lances legais e as regras que os restringem")
def legal_moves(pedido: PedidoPosicao) -> LancesLegais:
    pos = pedido.carregar()
    return LancesLegais.de(pos, analisar_legalidade(pos))


@app.post("/analyze", responses=ERRO_422, summary="Melhor lance, valor e principal variation")
def analyze(pedido: PedidoAnalise) -> Analise:
    pos = pedido.carregar()
    return montar_analise(pos, pedido, _buscar(pos, pedido))


@app.post("/explain", responses=ERRO_422, summary="Por que o melhor lance é o melhor")
def explain(pedido: PedidoAnalise) -> ExplicacaoSaida:
    pos = pedido.carregar()
    resultado = _buscar(pos, pedido)
    return montar_explicacao(pos, pedido, resultado, explicar(pos, resultado))
