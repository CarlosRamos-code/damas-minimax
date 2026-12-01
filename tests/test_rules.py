from damas.board import (
    BRANCAS,
    DAMA_BRANCA,
    DAMA_PRETA,
    PEDRA_BRANCA,
    PEDRA_PRETA,
    PRETAS,
    Posicao,
    casa_por_nome,
    posicao_inicial,
)
from damas.rules import lances_simples


def montar(lado=BRANCAS, **pecas):
    """Monta uma posição: montar(d4=PEDRA_BRANCA, e5=PEDRA_PRETA)."""
    pos = Posicao(lado=lado)
    for nome, peca in pecas.items():
        pos.casas[casa_por_nome(nome)] = peca
    return pos


def notacoes(pos):
    return {lance.notacao() for lance in lances_simples(pos)}


# ---------------------------------------------------------------- posição inicial

def test_posicao_inicial_brancas_tem_7_lances():
    assert notacoes(posicao_inicial()) == {
        "a3-b4", "c3-b4", "c3-d4", "e3-d4", "e3-f4", "g3-f4", "g3-h4",
    }


def test_posicao_inicial_pretas_tem_7_lances():
    pos = posicao_inicial()
    pos.lado = PRETAS
    assert notacoes(pos) == {
        "b6-a5", "b6-c5", "d6-c5", "d6-e5", "f6-e5", "f6-g5", "h6-g5",
    }


# ---------------------------------------------------------------- pedras

def test_pedra_branca_isolada_anda_so_para_frente():
    assert notacoes(montar(d4=PEDRA_BRANCA)) == {"d4-c5", "d4-e5"}


def test_pedra_preta_isolada_anda_so_para_frente():
    assert notacoes(montar(PRETAS, d4=PEDRA_PRETA)) == {"d4-c3", "d4-e3"}


def test_pedra_na_borda_tem_um_lance():
    assert notacoes(montar(a3=PEDRA_BRANCA)) == {"a3-b4"}


def test_pedra_bloqueada_por_pecas_nao_anda():
    # c3 bloqueada por peça própria em b4 e adversária em d4; b4 continua livre para a5/c5.
    pos = montar(c3=PEDRA_BRANCA, b4=PEDRA_BRANCA, d4=PEDRA_PRETA)
    assert notacoes(pos) == {"b4-a5", "b4-c5"}


def test_so_move_pecas_do_lado_a_jogar():
    pos = montar(BRANCAS, d4=PEDRA_BRANCA, f6=PEDRA_PRETA)
    assert all(l.origem == casa_por_nome("d4") for l in lances_simples(pos))


# ---------------------------------------------------------------- damas

def test_dama_isolada_no_centro_tem_13_lances():
    assert len(lances_simples(montar(d4=DAMA_BRANCA))) == 13


def test_dama_isolada_no_canto_percorre_a_grande_diagonal():
    assert notacoes(montar(a1=DAMA_BRANCA)) == {
        "a1-b2", "a1-c3", "a1-d4", "a1-e5", "a1-f6", "a1-g7", "a1-h8",
    }


def test_dama_para_antes_de_peca_no_caminho():
    # Dama em a1, peça própria em d4: só b2 e c3 na grande diagonal.
    pos = montar(a1=DAMA_BRANCA, d4=PEDRA_BRANCA)
    lances_dama = {l.notacao() for l in lances_simples(pos) if l.origem == casa_por_nome("a1")}
    assert lances_dama == {"a1-b2", "a1-c3"}


def test_dama_anda_para_tras():
    pos = montar(PRETAS, d4=DAMA_PRETA)
    assert {"d4-e5", "d4-h8", "d4-a1", "d4-g1"} <= notacoes(pos)


def test_dama_cercada_nao_anda():
    pos = montar(
        d4=DAMA_BRANCA, c3=PEDRA_BRANCA, e3=PEDRA_BRANCA, c5=PEDRA_BRANCA, e5=PEDRA_BRANCA,
    )
    assert all(l.origem != casa_por_nome("d4") for l in lances_simples(pos))


# ---------------------------------------------------------------- promoção

def test_pedra_branca_promove_na_linha_8():
    lances = lances_simples(montar(c7=PEDRA_BRANCA))
    assert {l.notacao(): l.promove for l in lances} == {"c7-b8": True, "c7-d8": True}


def test_pedra_preta_promove_na_linha_1():
    lances = lances_simples(montar(PRETAS, d2=PEDRA_PRETA))
    assert {l.notacao(): l.promove for l in lances} == {"d2-c1": True, "d2-e1": True}


def test_lance_sem_promocao():
    assert not any(l.promove for l in lances_simples(posicao_inicial()))


def test_dama_nao_promove():
    assert not any(l.promove for l in lances_simples(montar(c7=DAMA_BRANCA)))


# ---------------------------------------------------------------- representação

def test_lance_simples_tem_caminho_origem_destino_e_sem_capturas():
    lance = lances_simples(montar(a3=PEDRA_BRANCA))[0]
    assert lance.caminho == (casa_por_nome("a3"), casa_por_nome("b4"))
    assert lance.capturadas == ()
