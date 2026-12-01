"""Testes das evaluation functions, incluindo checagens de que os pesos fazem sentido em conjunto."""

import random

import pytest

from damas.agents import AgenteAleatorio, jogar_partida
from damas.board import (
    BRANCAS,
    CASAS,
    NUM_CASAS,
    PRETAS,
    Posicao,
    carregar,
    casa_para_linha_coluna,
    linha_coluna_para_casa,
    posicao_inicial,
)
from damas.evaluation import (
    FUNCOES,
    PESOS,
    VALOR_DAMA,
    VALOR_PEDRA,
    VITORIA,
    avaliar,
    componentes,
)
from damas.game import EMPATE, desfazer_lance, fazer_lance
from damas.rules import encontrar_lance, lances_legais


def espelhar(pos):
    """Gira o tabuleiro 180° e troca as cores: a mesma posição vista pelo outro lado."""
    nova = Posicao(lado=-pos.lado)
    for casa in CASAS:
        linha, coluna = casa_para_linha_coluna(casa)
        nova.casas[linha_coluna_para_casa(7 - linha, 7 - coluna)] = -pos.casas[casa]
    return nova


def posicoes_de_partidas(n_partidas, semente=42):
    """Posições reais, tiradas de partidas aleatório × aleatório com semente fixa."""
    rng = random.Random(semente)
    posicoes = []
    for _ in range(n_partidas):
        partida = jogar_partida(AgenteAleatorio(rng.random()), AgenteAleatorio(rng.random()))
        lances = partida.lances
        while partida.historico:
            partida.desfazer()
        for lance in lances:
            posicoes.append(partida.pos.copia())
            partida.jogar(lance)
    return posicoes


@pytest.fixture(scope="module")
def amostra():
    return posicoes_de_partidas(30)


def parte_posicional(pos, jogador, funcao):
    """Tudo o que não é material, já ponderado."""
    comps = componentes(pos, jogador, funcao)
    return sum(PESOS[funcao][nome] * valor for nome, valor in comps.items() if nome != "material")


# ---------------------------------------------------------------- testes pedidos no plano

@pytest.mark.parametrize("funcao", FUNCOES)
def test_posicao_simetrica_avalia_zero(funcao, amostra):
    assert avaliar(posicao_inicial(), BRANCAS, funcao) == pytest.approx(0, abs=1e-9)
    for pos in amostra[::10]:
        simetrica = pos.copia()
        # Monta uma posição simétrica: metade de baixo da posição + seu espelho.
        for casa in range(17, NUM_CASAS + 1):
            simetrica.casas[casa] = 0
        espelho = espelhar(simetrica)
        for casa in range(17, NUM_CASAS + 1):
            simetrica.casas[casa] = espelho.casas[casa]
        assert avaliar(simetrica, BRANCAS, funcao) == pytest.approx(0, abs=1e-9)


@pytest.mark.parametrize("funcao", FUNCOES)
def test_lado_com_peca_a_mais_avalia_positivo(funcao):
    pos = posicao_inicial()
    pos.casas[21] = 0  # remove uma pedra preta
    assert avaliar(pos, BRANCAS, funcao) > 0
    assert avaliar(pos, PRETAS, funcao) < 0


@pytest.mark.parametrize("funcao", FUNCOES)
def test_avaliar_e_a_soma_ponderada_dos_componentes(funcao, amostra):
    for pos in amostra[::5]:
        comps = componentes(pos, BRANCAS, funcao)
        assert set(comps) == set(PESOS[funcao])
        soma = sum(PESOS[funcao][nome] * valor for nome, valor in comps.items())
        assert avaliar(pos, BRANCAS, funcao) == pytest.approx(soma)


# ---------------------------------------------------------------- coerência geral

@pytest.mark.parametrize("funcao", FUNCOES)
def test_avaliacao_e_antissimetrica_entre_os_lados(funcao, amostra):
    for pos in amostra[::5]:
        assert avaliar(pos, BRANCAS, funcao) == pytest.approx(-avaliar(pos, PRETAS, funcao))


@pytest.mark.parametrize("funcao", FUNCOES)
def test_espelhar_a_posicao_nao_muda_a_avaliacao(funcao, amostra):
    for pos in amostra[::5]:
        assert avaliar(espelhar(pos), PRETAS, funcao) == pytest.approx(avaliar(pos, BRANCAS, funcao))


def test_mobilidade_nao_premia_entregar_peca():
    """Entregar a pedra (d4-e5, as pretas capturam f6:d4) não pode avaliar melhor que d4-c5.

    Com a mobilidade por lances legais, a entrega ganhava +3 de mobilidade (ver plano.md).
    """
    pos = carregar("W:Wd4,a1,c1:Bf6,g7,b8")
    valores = {}
    for texto in ("d4-e5", "d4-c5"):
        lance = encontrar_lance(pos, texto)
        info = fazer_lance(pos, lance)
        valores[texto] = avaliar(pos, BRANCAS, "mobilidade")
        desfazer_lance(pos, lance, info)
    assert valores["d4-e5"] <= valores["d4-c5"]


def test_funcao_desconhecida():
    with pytest.raises(ValueError):
        componentes(posicao_inicial(), BRANCAS, "inexistente")


# ---------------------------------------------------------------- os pesos fazem sentido juntos?

def test_dama_vale_mais_que_pedra():
    assert VALOR_DAMA > VALOR_PEDRA


@pytest.mark.parametrize("funcao", FUNCOES)
def test_nenhum_lance_simples_ganha_mais_posicao_que_uma_pedra(funcao, amostra):
    """Material domina: nenhum lance sem captura muda a parte posicional em uma pedra ou mais.

    Assim o agente nunca trocaria uma pedra só por ganho posicional de um lance.
    """
    for pos in amostra:
        eu = pos.lado
        antes = parte_posicional(pos, eu, funcao)
        for lance in lances_legais(pos):
            if lance.capturadas:
                continue
            info = fazer_lance(pos, lance)
            variacao = parte_posicional(pos, eu, funcao) - antes
            desfazer_lance(pos, lance, info)
            assert abs(variacao) < VALOR_PEDRA, (funcao, lance.notacao())


@pytest.mark.parametrize("funcao", FUNCOES)
def test_promover_melhora_a_avaliacao_em_mais_de_uma_pedra(funcao):
    pos = carregar("W:Wc7,a1,c1:Bf8,h8")
    antes = avaliar(pos, BRANCAS, funcao)
    fazer_lance(pos, encontrar_lance(pos, "c7-b8"))
    assert avaliar(pos, BRANCAS, funcao) - antes > VALOR_PEDRA


@pytest.mark.parametrize("funcao", FUNCOES)
def test_vitoria_vale_mais_que_qualquer_avaliacao(funcao, amostra):
    # Limite teórico de material: 12 damas contra nada.
    assert VITORIA > 12 * VALOR_DAMA * 10
    maior = max(abs(avaliar(pos, BRANCAS, funcao)) for pos in amostra)
    assert VITORIA > 10 * maior


@pytest.mark.parametrize("funcao", FUNCOES)
def test_agente_que_olha_2_jogadas_vence_o_aleatorio(funcao):
    """Com a avaliação guiando a escolha (melhor lance contra a melhor resposta), o agente
    deve vencer o aleatório com folga. Medido antes de escrever o teste: 100 de 100 em cada função.
    """

    class Guloso2:
        def __init__(self, semente):
            self.rng = random.Random(semente)

        def escolher_lance(self, partida):
            eu = partida.pos.lado
            pos = partida.pos
            melhores, melhor = [], None
            for lance in partida.legais:
                info = fazer_lance(pos, lance)
                respostas = lances_legais(pos)
                if not respostas:
                    valor = VITORIA
                else:
                    valor = min(
                        _avaliar_depois(pos, r, eu, funcao) for r in respostas
                    )
                desfazer_lance(pos, lance, info)
                if melhor is None or valor > melhor + 1e-9:
                    melhor, melhores = valor, [lance]
                elif abs(valor - melhor) <= 1e-9:
                    melhores.append(lance)
            return self.rng.choice(melhores)

    rng = random.Random(42)
    vitorias = derrotas = 0
    n = 20
    for i in range(n):
        agente, aleatorio = Guloso2(rng.random()), AgenteAleatorio(rng.random())
        if i % 2 == 0:
            vencedor = jogar_partida(agente, aleatorio).vencedor
            meu_lado = BRANCAS
        else:
            vencedor = jogar_partida(aleatorio, agente).vencedor
            meu_lado = PRETAS
        if vencedor == meu_lado:
            vitorias += 1
        elif vencedor != EMPATE:
            derrotas += 1
    assert vitorias >= 0.9 * n
    assert derrotas == 0


def _avaliar_depois(pos, lance, jogador, funcao):
    info = fazer_lance(pos, lance)
    valor = avaliar(pos, jogador, funcao)
    desfazer_lance(pos, lance, info)
    return valor
