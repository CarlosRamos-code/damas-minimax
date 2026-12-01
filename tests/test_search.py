"""Testes da busca (Etapa 6: depth-limited minimax).

As posições de "melhor lance conhecido" foram encontradas por um script de busca em
posições aleatórias e confirmadas com minimax mais profundo (profundidades 4, 6, 8 e 10
deram o mesmo melhor lance, único). Detalhes em plano.md.
"""

import random

import pytest

from damas.agents import AgenteAleatorio, AgenteMinimax, jogar_partida
from damas.board import BRANCAS, PRETAS, carregar, posicao_inicial
from damas.evaluation import DERROTA, VITORIA
from damas.game import EMPATE, Partida, aplicar_lance
from damas.rules import encontrar_lance, lances_legais
from damas.search import melhores_lances, minimax


def unico_melhor(resultado):
    melhores = melhores_lances(resultado)
    assert len(melhores) == 1, [l.notacao() for l in melhores]
    return melhores[0].notacao()


# ---------------------------------------------------------------- melhor lance conhecido

@pytest.mark.parametrize("funcao", ["material", "posicional", "mobilidade"])
def test_escolhe_a_captura_que_ganha_material(funcao):
    # e5:c7 ganha uma pedra; f4:h2 é respondida por recaptura.
    pos = carregar("W:Wf4,e5,h6:Bg3,b4,d6")
    assert {l.notacao() for l in lances_legais(pos)} == {"f4:h2", "e5:c7"}
    assert unico_melhor(minimax(pos, 4, funcao)) == "e5:c7"


@pytest.mark.parametrize("profundidade", [3, 4, 5])
def test_vitoria_em_2_lances(profundidade):
    # e3-f4, as pretas são obrigadas a capturar, e o segundo lance das brancas encerra a partida.
    pos = carregar("W:Wa3,e3,b4,d4:Bg5,e7,g7")
    resultado = minimax(pos, profundidade, "material")
    assert unico_melhor(resultado) == "e3-f4"
    assert resultado.valor == VITORIA - 3  # derrota das pretas detectada no ply 3


def test_entrega_de_peca_que_e_o_melhor_lance():
    """Entregar uma peça não pode ser descartado quando é de fato o melhor lance.

    g5-h6 deixa as pretas só com capturas (e7:g5), e as brancas recuperam com saldo de +1.
    """
    pos = carregar("W:Wg3,h4,g5,f6:Be3,e7,d8,f8")
    resultado = minimax(pos, 4, "material")
    assert unico_melhor(resultado) == "g5-h6"
    assert resultado.valor == 1.0
    depois = aplicar_lance(pos, encontrar_lance(pos, "g5-h6"))
    assert all(l.capturadas for l in lances_legais(depois))  # é de fato uma entrega


@pytest.mark.parametrize("funcao", ["posicional", "mobilidade"])
def test_entrega_correta_tambem_com_as_outras_funcoes(funcao):
    assert unico_melhor(minimax(carregar("W:Wg3,h4,g5,f6:Be3,e7,d8,f8"), 4, funcao)) == "g5-h6"


# ---------------------------------------------------------------- fim de jogo e empate na busca

def test_sem_lances_na_raiz_e_derrota():
    resultado = minimax(carregar("B:Wb6,c5:Ba7"), 3)
    assert resultado.melhor_lance is None
    assert resultado.valor == DERROTA


def test_fim_de_jogo_detectado_antes_do_depth_limit():
    # Com profundidade 5, a vitória no ply 3 continua valendo VITORIA − 3 (não é avaliada como folha).
    resultado = minimax(carregar("W:Wa3,e3,b4,d4:Bg5,e7,g7"), 5, "material")
    assert resultado.valor == VITORIA - 3


def _partida_com_repeticoes():
    """Brancas com uma pedra a mais; damas indo e voltando. Vez das pretas.
    Se as pretas jogarem g1-h2, a posição inicial aparece pela 3ª vez: empate."""
    partida = Partida(carregar("W:WKa1,a3:BKh2"))
    for texto in ["a1-b2", "h2-g1", "b2-a1", "g1-h2", "a1-b2", "h2-g1", "b2-a1"]:
        partida.jogar(encontrar_lance(partida.pos, texto))
    assert not partida.terminada
    return partida


@pytest.mark.parametrize("profundidade", [1, 2])
def test_lado_em_desvantagem_busca_a_tripla_repeticao(profundidade):
    partida = _partida_com_repeticoes()
    resultado = minimax(partida, profundidade, "material")
    valores = {l.notacao(): v for l, v in resultado.valores_raiz}
    assert valores["g1-h2"] == 0.0
    assert unico_melhor(resultado) == "g1-h2"


def test_sem_historico_a_repeticao_nao_conta():
    partida = _partida_com_repeticoes()
    resultado = minimax(partida.pos, 1, "material")  # só a posição, sem histórico
    valores = {l.notacao(): v for l, v in resultado.valores_raiz}
    assert valores["g1-h2"] == -1.0


# ---------------------------------------------------------------- valores da raiz e contagem de nós

def test_guarda_o_valor_de_cada_lance_da_raiz():
    pos = posicao_inicial()
    resultado = minimax(pos, 3)
    assert [l for l, _ in resultado.valores_raiz] == lances_legais(pos)
    assert resultado.valor == max(v for _, v in resultado.valores_raiz)
    assert resultado.melhor_lance in melhores_lances(resultado)


def test_contagem_de_nos():
    # Profundidade 1: raiz + 7 filhos; só a raiz é expandida.
    r1 = minimax(posicao_inicial(), 1)
    assert (r1.nos_visitados, r1.nos_expandidos) == (8, 1)
    # Profundidade 2: os 7 filhos também são expandidos (7 respostas cada = 49 netos).
    r2 = minimax(posicao_inicial(), 2)
    assert (r2.nos_visitados, r2.nos_expandidos) == (57, 8)


def test_minimax_nao_altera_a_partida():
    partida = _partida_com_repeticoes()
    antes = (partida.pos.copia(), dict(partida.repeticoes), partida.jogadas_so_de_damas)
    minimax(partida, 3)
    assert (partida.pos, dict(partida.repeticoes), partida.jogadas_so_de_damas) == antes


def test_profundidade_invalida():
    with pytest.raises(ValueError):
        minimax(posicao_inicial(), 0)


# ---------------------------------------------------------------- agente minimax

def test_agente_minimax_reprodutivel_com_semente():
    a = jogar_partida(AgenteMinimax(2, semente=1), AgenteAleatorio(5))
    b = jogar_partida(AgenteMinimax(2, semente=1), AgenteAleatorio(5))
    assert a.lances == b.lances


def test_agente_minimax_vence_o_aleatorio():
    rng = random.Random(42)
    for i in range(10):
        minimax_agente = AgenteMinimax(2, "posicional", semente=rng.random())
        aleatorio = AgenteAleatorio(rng.random())
        if i % 2 == 0:
            assert jogar_partida(minimax_agente, aleatorio).vencedor == BRANCAS
        else:
            assert jogar_partida(aleatorio, minimax_agente).vencedor == PRETAS
