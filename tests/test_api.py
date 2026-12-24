"""Testes da API: cada endpoint, os erros e a igualdade com o motor chamado direto."""

import pytest
from fastapi.testclient import TestClient

import api.main as main
from api import servico
from api.config import Config, carregar_config
from damas.board import carregar, posicao_inicial, salvar
from damas.evaluation import FUNCOES
from damas.explain import explicar
from damas.rules import lances_legais
from damas.search import buscar

cliente = TestClient(main.app)

VITORIA_EM_3 = "W:Wa3,e3,b4,d4:Bg5,e7,g7"
MAIORIA = "W:Wc3,h4:Bd4,d6,g5,h8"  # c3 captura 2; h4 captura 1 e fica proibida
INICIAL = salvar(posicao_inicial())
SEM_LANCES = "B:Wb6,c5:Ba7"


def _post(rota, **corpo):
    r = cliente.post(rota, json=corpo)
    assert r.status_code == 200, r.text
    return r.json()


def test_health():
    assert cliente.get("/health").json() == {"status": "ok", "profundidade_maxima": 10, "tempo_maximo": 10.0}


def test_legal_moves_da_posicao_inicial():
    r = _post("/legal-moves", posicao=INICIAL)
    assert r["lado"] == "brancas" and r["motivos"] == []
    assert [l["notacao"] for l in r["lances"]] == [l.notacao() for l in lances_legais(posicao_inicial())]


def test_legal_moves_com_lei_da_maioria():
    r = _post("/legal-moves", posicao=MAIORIA)
    assert r["lances"] == [{"notacao": "c3:e5:c7", "caminho": ["c3", "e5", "c7"],
                            "capturadas": ["d4", "d6"], "promove": False}]
    assert set(r["motivos"]) == {"unico_lance", "lei_da_maioria", "captura_obrigatoria"}


@pytest.mark.parametrize("posicao", [INICIAL, VITORIA_EM_3, MAIORIA, "B:WKa1,c3:BKh8,f6"])
@pytest.mark.parametrize("avaliacao", FUNCOES)
def test_analyze_igual_ao_motor_chamado_direto(posicao, avaliacao):
    r = _post("/analyze", posicao=posicao, profundidade=5, avaliacao=avaliacao)
    d = buscar(carregar(posicao), 5, funcao=avaliacao)
    assert r["melhor_lance"] == d.melhor_lance.notacao()
    assert r["valor"] == d.valor
    assert r["principal_variation"] == [l.notacao() for l in d.pv]
    assert [(v["lance"], v["valor"], v["bound"]) for v in r["valores_raiz"]] == [
        (v.lance.notacao(), v.valor, v.bound) for v in d.valores_raiz]
    assert (r["metricas"]["nos_expandidos"], r["metricas"]["cortes"]) == (d.nos_expandidos, d.cortes)
    assert r["profundidade_concluida"] == 5 and not r["tempo_esgotado"]


def test_analyze_mostra_vitoria_em_texto():
    r = _post("/analyze", posicao=VITORIA_EM_3)
    assert r["melhor_lance"] == "e3-f4" and r["valor_texto"] == "vitória em 3 jogadas"
    assert r["profundidade_pedida"] == 6 and r["avaliacao"] == "posicional"  # padrões


def test_explain_igual_ao_explain_py():
    r = _post("/explain", posicao=INICIAL, profundidade=4)
    pos = carregar(INICIAL)
    e = explicar(pos, buscar(pos, 4))
    assert (r["lance"], r["frase"], r["segundo_lance"]) == (e.lance, e.frase, e.segundo_lance)
    assert r["principal_variation"] == list(e.pv) and r["eventos"] == list(e.eventos)
    assert [c["componente"] for c in r["componentes"]] == [l.componente for l in e.tabela]


def test_posicao_sem_lances_nao_e_erro():
    assert _post("/legal-moves", posicao=SEM_LANCES)["lances"] == []
    r = _post("/analyze", posicao=SEM_LANCES)
    assert r["melhor_lance"] is None and r["valor"] is None and not r["tempo_esgotado"]
    assert "perdeu" in _post("/explain", posicao=SEM_LANCES)["frase"]


@pytest.mark.parametrize("rota", ["/legal-moves", "/analyze", "/explain"])
@pytest.mark.parametrize("posicao, trecho", [
    ("", "3 blocos"), ("X:Wa1:Bh8", "lado a jogar"), ("W:Wa2:Bh8", "a2"), ("W:Wa1,a1:Bh8", "duas vezes"),
    ("W:Wz9:Bh8", "z9"), ("W:" + "a" * 300, "longo demais"),
])
def test_posicao_invalida_da_422_com_mensagem_clara(rota, posicao, trecho):
    r = cliente.post(rota, json={"posicao": posicao})
    assert r.status_code == 422
    (erro,) = r.json()["detail"]
    assert erro["campo"] == "posicao" and trecho in erro["mensagem"]


@pytest.mark.parametrize("profundidade, trecho", [
    (11, "máximo"), (0, "mínimo"), ("abc", "não é um número"), (2.5, "não é um número"), (None, "não é um número"),
    (True, "não é um número"),
])
def test_profundidade_invalida_da_422(profundidade, trecho):
    r = cliente.post("/analyze", json={"posicao": INICIAL, "profundidade": profundidade})
    assert r.status_code == 422
    (erro,) = r.json()["detail"]
    assert erro["campo"] == "profundidade" and trecho in erro["mensagem"] and "1 a 10" in erro["mensagem"]


def test_outros_pedidos_invalidos():
    r = cliente.post("/analyze", json={"avaliacao": "magica"}).json()["detail"]
    assert {e["campo"] for e in r} == {"posicao", "avaliacao"}
    assert any("'material', 'posicional' ou 'mobilidade'" in e["mensagem"] for e in r)
    r = cliente.post("/analyze", content="{quebrado", headers={"Content-Type": "application/json"})
    assert r.status_code == 422 and "JSON" in r.json()["detail"][0]["mensagem"]


def test_tempo_esgotado_devolve_a_ultima_profundidade_concluida(monkeypatch):
    monkeypatch.setattr(servico, "config", Config(tempo_maximo=0.05))
    r = _post("/analyze", posicao="W:WKa1,Kc1,Ke1:BKh8,Kf8,Kd8", profundidade=10)
    assert r["tempo_esgotado"] and 1 <= r["profundidade_concluida"] < 10 == r["profundidade_pedida"]
    assert r["melhor_lance"] is not None and r["metricas"]["tempo"] < 5


def test_limites_vem_do_ambiente(monkeypatch):
    monkeypatch.setenv("API_PROFUNDIDADE_MAXIMA", "8")
    monkeypatch.setenv("API_TEMPO_MAXIMO", "2.5")
    assert carregar_config() == Config(8, 2.5)
    monkeypatch.setenv("API_PROFUNDIDADE_MAXIMA", "3")
    with pytest.raises(ValueError, match="pelo menos 6"):
        carregar_config()


def test_documentacao_automatica():
    assert cliente.get("/docs").status_code == 200
    esquema = cliente.get("/openapi.json").json()
    assert set(esquema["paths"]) == {"/health", "/legal-moves", "/analyze", "/explain"}
    prof = esquema["components"]["schemas"]["PedidoAnalise"]["properties"]["profundidade"]
    assert (prof["minimum"], prof["maximum"], prof["default"]) == (1, 10, 6)
