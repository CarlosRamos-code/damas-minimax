"""O motor de damas como serviço HTTP.

    uvicorn api.main:app          # documentação interativa em http://localhost:8000/docs
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api import servico
from api.config import config
from api.schemas import (
    Analise,
    ErroDeValidacao,
    ExplicacaoSaida,
    LancesLegais,
    PedidoAnalise,
    PedidoPosicao,
    Saude,
)

app = FastAPI(
    title="Motor de damas brasileiras",
    description="Lances legais, análise e explicação de posições de damas brasileiras (regras da FMJD).",
    version="1.0.0",
)
ERRO_422 = {422: {"model": ErroDeValidacao, "description": "Pedido inválido, com o motivo de cada campo."}}


@app.exception_handler(RequestValidationError)
async def pedido_invalido(_request: Request, erro: RequestValidationError) -> JSONResponse:
    """Erros em português e sem o formato interno do Pydantic."""
    detalhes = [d.model_dump() for d in servico.traduzir_erros(erro.errors())]
    return JSONResponse(status_code=422, content={"detail": detalhes})


# Funções comuns (sem async): o FastAPI as roda em threads, e uma busca longa não trava o /health.

@app.get("/health", summary="O serviço está no ar?")
def health() -> Saude:
    return Saude(status="ok", profundidade_maxima=config.profundidade_maxima, tempo_maximo=config.tempo_maximo)


@app.post("/legal-moves", responses=ERRO_422, summary="Lances legais e as regras que os restringem")
def legal_moves(pedido: PedidoPosicao) -> LancesLegais:
    return servico.lances_legais(pedido)


@app.post("/analyze", responses=ERRO_422, summary="Melhor lance, valor e principal variation")
def analyze(pedido: PedidoAnalise) -> Analise:
    return servico.analisar(pedido)


@app.post("/explain", responses=ERRO_422, summary="Por que o melhor lance é o melhor")
def explain(pedido: PedidoAnalise) -> ExplicacaoSaida:
    return servico.explicar_lance(pedido)
