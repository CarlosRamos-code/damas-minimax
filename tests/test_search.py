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
from damas.rules import Lance
from damas.search import (
    EXATO,
    LIMITE_SUPERIOR,
    PODADO,
    alphabeta,
    melhores_lances,
    minimax,
    ordenar_lances,
)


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
    valores = {v.lance.notacao(): v.valor for v in resultado.valores_raiz}
    assert valores["g1-h2"] == 0.0
    assert unico_melhor(resultado) == "g1-h2"


def test_sem_historico_a_repeticao_nao_conta():
    partida = _partida_com_repeticoes()
    resultado = minimax(partida.pos, 1, "material")  # só a posição, sem histórico
    valores = {v.lance.notacao(): v.valor for v in resultado.valores_raiz}
    assert valores["g1-h2"] == -1.0


# ---------------------------------------------------------------- valores da raiz e contagem de nós

def test_guarda_o_valor_de_cada_lance_da_raiz():
    pos = posicao_inicial()
    resultado = minimax(pos, 3)
    assert [v.lance for v in resultado.valores_raiz] == lances_legais(pos)
    assert resultado.valor == max(v.valor for v in resultado.valores_raiz)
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


# ================================================================ Etapa 7: alpha-beta

def _amostra_de_posicoes(n_partidas=12, passo=4, semente=42):
    rng = random.Random(semente)
    posicoes = []
    for _ in range(n_partidas):
        partida = jogar_partida(AgenteAleatorio(rng.random()), AgenteAleatorio(rng.random()))
        lances = partida.lances
        while partida.historico:
            partida.desfazer()
        for i, lance in enumerate(lances):
            if i % passo == 0:
                posicoes.append(partida.pos.copia())
            partida.jogar(lance)
    return posicoes


AMOSTRA = _amostra_de_posicoes()


@pytest.mark.parametrize("profundidade", [1, 2, 3, 4])
@pytest.mark.parametrize("funcao", ["material", "posicional", "mobilidade"])
def test_alphabeta_e_minimax_devolvem_o_mesmo_valor(profundidade, funcao):
    for pos in AMOSTRA[:: 2 if profundidade < 4 else 4]:
        m = minimax(pos, profundidade, funcao)
        a = alphabeta(pos, profundidade, funcao)
        assert a.valor == pytest.approx(m.valor)
        # Mesmo conjunto de lances empatados no melhor valor (com vitória imediata, o alpha-beta
        # poda os demais lances da raiz e fica só com a primeira vitória).
        if any(v.bound == PODADO for v in a.valores_raiz):
            assert set(melhores_lances(a)) <= set(melhores_lances(m))
        else:
            assert set(melhores_lances(a)) == set(melhores_lances(m))


def test_alphabeta_e_minimax_iguais_com_historico_de_repeticao():
    partida = _partida_com_repeticoes()
    for profundidade in (1, 2, 3, 4):
        assert alphabeta(partida, profundidade).valor == minimax(partida, profundidade).valor


def test_alphabeta_expande_menos_nos_que_minimax():
    total_m = total_a = 0
    for pos in AMOSTRA[::4]:
        m = minimax(pos, 4)
        a = alphabeta(pos, 4)
        assert a.nos_expandidos <= m.nos_expandidos
        total_m += m.nos_expandidos
        total_a += a.nos_expandidos
    assert total_a < total_m
    assert alphabeta(posicao_inicial(), 5).nos_expandidos < minimax(posicao_inicial(), 5).nos_expandidos


def test_alphabeta_conta_cutoffs():
    assert alphabeta(posicao_inicial(), 4).cortes > 0
    assert minimax(posicao_inicial(), 4).cortes == 0


def test_bounds_da_raiz_sao_coerentes_com_o_minimax():
    for pos in AMOSTRA[::3]:
        exatos = {v.lance: v.valor for v in minimax(pos, 3).valores_raiz}
        for v in alphabeta(pos, 3).valores_raiz:
            if v.bound == EXATO:
                assert v.valor == pytest.approx(exatos[v.lance])
            elif v.bound == LIMITE_SUPERIOR:
                assert exatos[v.lance] <= v.valor + 1e-9
            else:
                assert v.bound == PODADO and v.valor is None


def test_exato_na_raiz_bate_com_o_minimax_sem_pruning():
    for pos in AMOSTRA[::3] + [posicao_inicial()]:
        m = {v.lance: v.valor for v in minimax(pos, 3).valores_raiz}
        a = alphabeta(pos, 3, exato_na_raiz=True)
        assert all(v.bound == EXATO for v in a.valores_raiz)
        assert {v.lance: v.valor for v in a.valores_raiz} == pytest.approx(m)


def test_poda_na_raiz_depois_de_vitoria_imediata():
    # Posição encontrada em partidas aleatórias: as pretas têm um lance que vence na hora.
    pos = carregar("B:Wa5,c5:BKc1,Kg1,c7,g7,d8,h8")
    a = alphabeta(pos, 3)
    assert a.valor == VITORIA - 1
    assert any(v.bound == PODADO for v in a.valores_raiz)
    assert a.valor == minimax(pos, 3).valor


def test_ordenacao_capturas_depois_promocoes_depois_o_resto():
    simples = Lance((1, 5))
    promocao = Lance((25, 29), promove=True)
    captura = Lance((1, 10), capturadas=(6,))
    assert ordenar_lances([simples, promocao, captura]) == [captura, promocao, simples]


def test_ordenacao_nao_muda_o_valor():
    for pos in AMOSTRA[::4]:
        assert alphabeta(pos, 4).valor == alphabeta(pos, 4, ordenar=False).valor


def test_agente_escolhe_o_mesmo_lance_com_minimax_e_alphabeta():
    """Mesmo lance, exceto quando há vitória imediata: aí o alpha-beta poda os demais lances da
    raiz e joga a primeira vitória encontrada (que também é um lance ótimo)."""
    rng = random.Random(7)
    for pos in AMOSTRA:
        semente = rng.random()
        partida = Partida(pos)
        agente_a = AgenteMinimax(3, semente=semente, algoritmo="alphabeta")
        agente_m = AgenteMinimax(3, semente=semente, algoritmo="minimax")
        a, m = agente_a.escolher_lance(partida), agente_m.escolher_lance(partida)
        houve_poda = any(v.bound == PODADO for v in agente_a.ultimo_resultado.valores_raiz)
        if houve_poda:
            assert a in melhores_lances(agente_m.ultimo_resultado)
        else:
            assert a == m
