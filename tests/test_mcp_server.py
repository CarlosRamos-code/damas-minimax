"""Testes do MCP server: lista as ferramentas e chama cada uma com posições conhecidas, comparando com a API."""

import asyncio
import sys

import pytest
from fastapi.testclient import TestClient
from mcp import Client, StdioServerParameters

import api.main as main
from api import servico
from api.config import Config
from mcp_server.server import servidor

api = TestClient(main.app)

VITORIA_EM_3 = "W:Wa3,e3,b4,d4:Bg5,e7,g7"
MAIORIA = "W:Wc3,h4:Bd4,d6,g5,h8"  # c3 captura 2; h4 captura 1 e fica proibida
SEM_LANCES = "B:Wb6,c5:Ba7"
FERRAMENTAS = {"legal_moves": "/legal-moves", "analyze_position": "/analyze", "explain_move": "/explain"}


def _chamar(nome, **argumentos):
    async def chamar():
        async with Client(servidor) as cliente:
            return await cliente.call_tool(nome, argumentos)
    return asyncio.run(chamar())


def _ferramentas(cliente_de=lambda: Client(servidor)):
    async def listar():
        async with cliente_de() as cliente:
            return {f.name: f for f in (await cliente.list_tools()).tools}
    return asyncio.run(listar())


def _sem_tempo(resposta: dict) -> dict:
    """O tempo de busca muda a cada chamada; o resto tem de ser igual."""
    resposta = dict(resposta)
    if "metricas" in resposta:
        resposta["metricas"] = {k: v for k, v in resposta["metricas"].items() if k != "tempo"}
    return resposta


def test_lista_as_tres_ferramentas_com_descricoes_para_llms():
    ferramentas = _ferramentas()
    assert set(ferramentas) == set(FERRAMENTAS)
    for f in ferramentas.values():
        assert "c3:e5:c7" in f.description  # a notação está explicada em cada uma
        assert f.annotations.read_only_hint and not f.annotations.destructive_hint
        assert f.input_schema["required"] == ["posicao"]
        assert f.output_schema is not None
    for nome in ("analyze_position", "explain_move"):
        profundidade = ferramentas[nome].input_schema["properties"]["profundidade"]
        assert (profundidade["type"], profundidade["minimum"], profundidade["maximum"]) == ("integer", 1, 10)
        assert "10 segundos" in ferramentas[nome].description


def test_esquemas_de_saida_sao_os_da_api():
    ferramentas = _ferramentas()
    esquema_api = main.app.openapi()["components"]["schemas"]
    for nome, modelo in (("legal_moves", "LancesLegais"), ("analyze_position", "Analise"),
                         ("explain_move", "ExplicacaoSaida")):
        assert set(ferramentas[nome].output_schema["properties"]) == set(esquema_api[modelo]["properties"])


def test_legal_moves_com_lei_da_maioria():
    r = _chamar("legal_moves", posicao=MAIORIA)
    assert not r.is_error
    assert r.structured_content["lances"][0]["notacao"] == "c3:e5:c7"
    assert "lei_da_maioria" in r.structured_content["motivos"]


@pytest.mark.parametrize("nome", FERRAMENTAS)
@pytest.mark.parametrize("posicao", [VITORIA_EM_3, MAIORIA, SEM_LANCES])
def test_mesma_resposta_que_a_api(nome, posicao):
    corpo = {"posicao": posicao} if nome == "legal_moves" else {"posicao": posicao, "profundidade": 4}
    r = _chamar(nome, **corpo)
    assert not r.is_error
    pela_api = api.post(FERRAMENTAS[nome], json=corpo).json()
    assert _sem_tempo(r.structured_content) == _sem_tempo(pela_api)


def test_explain_move_da_vitoria_em_3():
    r = _chamar("explain_move", posicao=VITORIA_EM_3, profundidade=6).structured_content
    assert r["lance"] == "e3-f4" and r["frase"] == "Leva a uma vitória forçada em 3 jogadas."


@pytest.mark.parametrize("argumentos, trecho", [
    ({"posicao": "W:Wa3"}, "posicao: posição inválida"),
    ({"posicao": 5}, "posicao: deve ser um texto"),
    ({"posicao": VITORIA_EM_3, "profundidade": 11}, "profundidade: 11 passa do máximo, que é 10"),
    ({"posicao": VITORIA_EM_3, "profundidade": 0}, "profundidade: 0"),
    ({"posicao": VITORIA_EM_3, "profundidade": "abc"}, "não é um número inteiro"),
    ({"posicao": VITORIA_EM_3, "avaliacao": "forte"}, "avaliacao: valor inválido: use 'material'"),
])
def test_pedido_invalido_volta_como_erro_em_portugues(argumentos, trecho):
    r = _chamar("analyze_position", **argumentos)
    assert r.is_error
    assert trecho in r.content[0].text


def test_tempo_esgotado_devolve_a_ultima_profundidade_concluida(monkeypatch):
    monkeypatch.setattr(servico, "config", Config(tempo_maximo=0.05))
    r = _chamar("analyze_position", posicao="W:Wa1,c1,e1,g1,b2,d2,f2,h2,a3,c3,e3,g3:"
                                             "Bb6,d6,f6,h6,a7,c7,e7,g7,b8,d8,f8,h8", profundidade=10)
    assert r.structured_content["tempo_esgotado"]
    assert r.structured_content["profundidade_concluida"] < 10


def test_servidor_por_stdio():
    """O transporte de verdade: o cliente inicia `python -m mcp_server` e conversa pela entrada e saída."""
    parametros = StdioServerParameters(command=sys.executable, args=["-m", "mcp_server"])
    assert set(_ferramentas(lambda: Client(parametros))) == set(FERRAMENTAS)
