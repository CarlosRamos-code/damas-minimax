"""Testes da explicação do lance (damas/explain.py)."""

import pytest

from damas.board import carregar, posicao_inicial
from damas.evaluation import PESOS
from damas.explain import explicar
from damas.rules import CAPTURA_OBRIGATORIA, LEI_DA_MAIORIA, UNICO_LANCE
from damas.search import alphabeta, buscar


def explicacao(fen, profundidade=4, funcao="posicional", **kwargs):
    pos = carregar(fen)
    return explicar(pos, buscar(pos, profundidade, funcao=funcao, **kwargs))


# ---------------------------------------------------------------- testes pedidos no plano

def test_unico_lance_legal():
    e = explicacao("W:Wa3:Bh8", 3)
    assert e.motivo_regra == UNICO_LANCE
    assert "Único lance legal" in e.frase


def test_captura_obrigatoria():
    e = explicacao("W:Wc3:Bb4,d4", 3)
    assert e.motivo_regra == CAPTURA_OBRIGATORIA
    assert "Captura obrigatória" in e.frase


def test_lei_da_maioria_tem_prioridade_e_cita_o_unico_lance():
    # Duas capturas de tamanhos diferentes: c3:a5 (1 peça) e c3:e5:g7 (2 peças).
    e = explicacao("W:Wc3:Bb4,d4,f6", 3)
    assert e.motivo_regra == LEI_DA_MAIORIA
    assert "Lei da maioria" in e.frase
    assert "único lance legal" in e.frase


@pytest.mark.parametrize("funcao", ["material", "posicional", "mobilidade"])
def test_lance_que_ganha_uma_peca_fala_de_material(funcao):
    # g5-h6 entrega uma pedra e recupera duas (saldo +1); ver tests/test_search.py.
    e = explicacao("W:Wg3,h4,g5,f6:Be3,e7,d8,f8", 4, funcao)
    assert e.lance == "g5-h6"
    assert e.motivo_regra is None
    assert e.frase.startswith("Ganha material")
    assert any("troca de peças" in ev for ev in e.eventos)


def test_mesma_entrada_gera_sempre_a_mesma_explicacao():
    pos = carregar("W:Wg3,h4,g5,f6:Be3,e7,d8,f8")
    resultado = buscar(pos, 4)
    assert explicar(pos, resultado) == explicar(pos, resultado)
    assert explicar(pos, resultado) == explicar(pos, buscar(pos, 4))


# ---------------------------------------------------------------- estrutura e casos especiais

def test_tabela_de_componentes_na_folha_da_pv():
    e = explicacao("W:Wg3,h4,g5,f6:Be3,e7,d8,f8", 4, "mobilidade")
    assert [l.componente for l in e.tabela] == list(PESOS["mobilidade"])
    material = next(l for l in e.tabela if l.componente == "material")
    assert (material.melhor, material.segundo) == (1.0, -1.0)
    assert material.diferenca_ponderada == pytest.approx(2.0)


def test_margem_e_pelo_menos_quando_o_segundo_e_so_um_bound():
    pos = carregar("W:Wg3,h4,g5,f6:Be3,e7,d8,f8")
    # No iterative deepening, g5-h6 (melhor da iteração anterior) é buscado primeiro, e g3-f4
    # fica só com um upper bound. No alpha-beta direto, g3-f4 vem antes e sairia exato.
    com_bound = explicar(pos, buscar(pos, 4, funcao="material"))
    exata = explicar(pos, alphabeta(pos, 4, "material", exato_na_raiz=True))
    assert com_bound.margem_minima and "pelo menos" in com_bound.frase
    assert not exata.margem_minima and "pelo menos" not in exata.frase
    assert exata.margem == pytest.approx(2.0)  # +1 contra −1 na profundidade 4


def test_vitoria_forcada():
    e = explicacao("W:Wa3,e3,b4,d4:Bg5,e7,g7", 4, "material")
    assert e.lance == "e3-f4"
    assert "vitória forçada em 3 jogadas" in e.frase
    assert any("vitória forçada" in ev for ev in e.eventos)


def test_empate_de_valor_e_dito_com_honestidade():
    e = explicacao("W:Wc3:Bb4,d4", 3)
    assert "mesmo valor" in e.frase


def test_promocao_na_pv():
    e = explicacao("W:Wc3:Bb4,d4,f6", 3)
    assert any("promove" in ev for ev in e.eventos)


def test_sem_lances_legais():
    pos = carregar("B:Wb6,c5:Ba7")
    e = explicar(pos, buscar(pos, 2))
    assert e.lance is None and "Sem lances legais" in e.frase


def test_texto_inclui_pv_e_tabela():
    texto = explicacao("W:Wg3,h4,g5,f6:Be3,e7,d8,f8", 4).texto()
    assert texto.startswith("Por que g5-h6:")
    assert "Variante principal: g5-h6" in texto
    assert "material" in texto


def test_posicao_inicial_tem_explicacao():
    pos = posicao_inicial()
    e = explicar(pos, buscar(pos, 4))
    assert e.lance and e.frase and e.pv[0] == e.lance
