import random

import pytest

from damas.agents import AgenteAleatorio, AgenteHumano, jogar_partida
from damas.board import (
    BRANCAS,
    CASAS,
    DAMA_BRANCA,
    DAMA_PRETA,
    PEDRA_BRANCA,
    PEDRA_PRETA,
    PRETAS,
    VAZIO,
    carregar,
    casa_por_nome,
    posicao_inicial,
)
from damas.game import (
    EMPATE,
    JOGADAS_SO_DE_DAMAS_PARA_EMPATE,
    LANCES_SO_DE_DAMAS,
    SEM_LANCES,
    SEM_PECAS,
    TRIPLA_REPETICAO,
    Partida,
    aplicar_lance,
    desfazer_lance,
    fazer_lance,
)
from damas.rules import encontrar_lance, lances_legais


def casa(nome):
    return casa_por_nome(nome)


# ---------------------------------------------------------------- aplicar e desfazer

def test_aplicar_lance_simples_troca_o_lado_e_nao_altera_a_original():
    pos = posicao_inicial()
    nova = aplicar_lance(pos, encontrar_lance(pos, "c3-d4"))
    assert nova.casas[casa("c3")] == VAZIO
    assert nova.casas[casa("d4")] == PEDRA_BRANCA
    assert nova.lado == PRETAS
    assert pos == posicao_inicial()


def test_aplicar_captura_remove_as_pecas_capturadas_no_fim():
    pos = carregar("W:Wc3:Bd4,d6")
    nova = aplicar_lance(pos, encontrar_lance(pos, "c3:e5:c7"))
    assert nova.casas[casa("d4")] == VAZIO
    assert nova.casas[casa("d6")] == VAZIO
    assert nova.casas[casa("c7")] == PEDRA_BRANCA


def test_aplicar_promocao_branca_e_preta():
    pos = carregar("W:Wc7:B")
    assert aplicar_lance(pos, encontrar_lance(pos, "c7-d8")).casas[casa("d8")] == DAMA_BRANCA
    pos = carregar("B:W:Bd2")
    assert aplicar_lance(pos, encontrar_lance(pos, "d2-c1")).casas[casa("c1")] == DAMA_PRETA


def test_pedra_que_passa_pela_ultima_linha_continua_pedra_depois_de_aplicar():
    pos = carregar("W:Wd6:Be7,g7,e3")
    nova = aplicar_lance(pos, encontrar_lance(pos, "d6:f8:h6"))
    assert nova.casas[casa("h6")] == PEDRA_BRANCA


def test_fazer_e_desfazer_restauram_a_posicao_exata():
    for fen in ("W:Wc3:Bd4,d6", "W:WKb8:Bf2,b4,b6,c7", "W:Wd6:Be7", "B:W:Bd2"):
        pos = carregar(fen)
        for lance in lances_legais(pos):
            antes = pos.copia()
            info = fazer_lance(pos, lance)
            desfazer_lance(pos, lance, info)
            assert pos == antes


# ---------------------------------------------------------------- fim de jogo

def test_lado_sem_pecas_perde():
    partida = Partida(carregar("W:Wc3:Bd4"))
    partida.jogar(encontrar_lance(partida.pos, "c3:e5"))
    assert partida.terminada
    assert (partida.vencedor, partida.motivo) == (BRANCAS, SEM_PECAS)


def test_lado_sem_lances_legais_perde():
    # Pretas em a7, bloqueadas por brancas em b6 e c5 (b6 não pode ser capturada: c5 ocupada).
    partida = Partida(carregar("B:Wb6,c5:Ba7"))
    assert partida.legais == []
    assert (partida.vencedor, partida.motivo) == (BRANCAS, SEM_LANCES)


def test_lance_ilegal_e_rejeitado():
    partida = Partida()
    pos = carregar("W:Wc3:Bd4")
    with pytest.raises(ValueError):
        partida.jogar(lances_legais(pos)[0])


# ---------------------------------------------------------------- empates

def test_tripla_repeticao():
    partida = Partida(carregar("W:WKa1:BKh2"))
    vai_volta = ["a1-b2", "h2-g1", "b2-a1", "g1-h2"]
    for i in range(8):  # a posição inicial aparece pela 3ª vez depois de 8 jogadas
        assert not partida.terminada
        partida.jogar(encontrar_lance(partida.pos, vai_volta[i % 4]))
    assert (partida.vencedor, partida.motivo) == (EMPATE, TRIPLA_REPETICAO)


def _jogar_damas_sem_repetir(partida, jogadas):
    """Joga lances de dama que nunca repetem posição e não deixam captura ao adversário."""
    vistas = {(tuple(partida.pos.casas), partida.pos.lado)}
    for _ in range(jogadas):
        for lance in partida.legais:
            assert not lance.capturadas
            if abs(partida.pos.casas[lance.origem]) != 2:
                continue  # só lances de dama
            info = fazer_lance(partida.pos, lance)
            chave = (tuple(partida.pos.casas), partida.pos.lado)
            seguro = chave not in vistas and not any(l.capturadas for l in lances_legais(partida.pos))
            desfazer_lance(partida.pos, lance, info)
            if seguro:
                vistas.add(chave)
                partida.jogar(lance)
                break
        else:
            raise AssertionError("não achou lance seguro")


def test_empate_por_15_lances_de_cada_lado_so_com_damas():
    partida = Partida(carregar("W:WKa1:BKh2"))
    _jogar_damas_sem_repetir(partida, JOGADAS_SO_DE_DAMAS_PARA_EMPATE - 1)
    assert not partida.terminada
    _jogar_damas_sem_repetir(partida, 1)
    assert (partida.vencedor, partida.motivo) == (EMPATE, LANCES_SO_DE_DAMAS)


def test_lance_de_pedra_zera_a_contagem_de_damas():
    partida = Partida(carregar("W:WKa1,c3:BKh8,f6"))
    partida.jogar(encontrar_lance(partida.pos, "a1-b2"))
    partida.jogar(encontrar_lance(partida.pos, "h8-g7"))
    assert partida.jogadas_so_de_damas == 2
    partida.jogar(encontrar_lance(partida.pos, "c3-d4"))
    assert partida.jogadas_so_de_damas == 0


def test_partida_desfazer_restaura_estado_e_contadores():
    partida = Partida(carregar("W:WKa1,c3:BKh8,f6"))
    partida.jogar(encontrar_lance(partida.pos, "a1-b2"))
    antes = (partida.pos.copia(), partida.jogadas_so_de_damas, dict(partida.repeticoes))
    partida.jogar(encontrar_lance(partida.pos, "h8-g7"))
    partida.desfazer()
    assert (partida.pos, partida.jogadas_so_de_damas, {k: v for k, v in partida.repeticoes.items() if v}) == (
        antes[0], antes[1], {k: v for k, v in antes[2].items() if v}
    )


# ---------------------------------------------------------------- agentes

def test_agente_aleatorio_e_reprodutivel_com_semente():
    a = jogar_partida(AgenteAleatorio(1), AgenteAleatorio(2))
    b = jogar_partida(AgenteAleatorio(1), AgenteAleatorio(2))
    assert a.lances == b.lances


def test_agente_humano_reprompta_ate_lance_legal():
    respostas = iter(["z9-z8", "c3-c4", "c3-d4"])
    mensagens = []
    agente = AgenteHumano(entrada=lambda _: next(respostas), saida=mensagens.append)
    lance = agente.escolher_lance(Partida())
    assert lance.notacao() == "c3-d4"
    assert sum("ilegal" in m for m in mensagens) == 2


# ---------------------------------------------------------------- robustez

def _contar(pos, lado):
    return sum(1 for c in CASAS if pos.casas[c] != VAZIO and (pos.casas[c] > 0) == (lado == BRANCAS))


def test_500_partidas_aleatorias_terminam_com_resultado_valido():
    rng = random.Random(42)
    for _ in range(500):
        partida = jogar_partida(AgenteAleatorio(rng.random()), AgenteAleatorio(rng.random()))
        assert partida.vencedor in (BRANCAS, PRETAS, EMPATE)
        lado = partida.pos.lado
        if partida.motivo == SEM_PECAS:
            assert partida.vencedor == -lado and _contar(partida.pos, lado) == 0
        elif partida.motivo == SEM_LANCES:
            assert partida.vencedor == -lado and lances_legais(partida.pos) == []
        else:
            assert partida.vencedor == EMPATE
            assert partida.motivo in (TRIPLA_REPETICAO, LANCES_SO_DE_DAMAS)
        assert _contar(partida.pos, BRANCAS) <= 12 and _contar(partida.pos, PRETAS) <= 12
        # Desfazer todos os lances volta exatamente à posição inicial.
        while partida.historico:
            partida.desfazer()
        assert partida.pos == posicao_inicial()
