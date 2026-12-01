import pytest

from damas.board import (
    BRANCAS,
    CASAS,
    DAMA_BRANCA,
    DAMA_PRETA,
    NE,
    NO,
    PEDRA_BRANCA,
    PEDRA_PRETA,
    PRETAS,
    SE,
    SO,
    VAZIO,
    VIZINHOS,
    Posicao,
    carregar,
    casa_para_linha_coluna,
    casa_por_nome,
    linha_coluna_para_casa,
    nome_casa,
    posicao_inicial,
    salvar,
)

# Posição inicial oficial (regras FMJD/IDF de damas-64, seção 8.4).
BRANCAS_INICIAIS = {"a1", "a3", "b2", "c1", "c3", "d2", "e1", "e3", "f2", "g1", "g3", "h2"}
PRETAS_INICIAIS = {"a7", "b6", "b8", "c7", "d6", "d8", "e7", "f6", "f8", "g7", "h6", "h8"}


def test_posicao_inicial_12_pecas_de_cada_lado_nas_casas_corretas():
    pos = posicao_inicial()
    brancas = {nome_casa(c) for c in CASAS if pos.casas[c] == PEDRA_BRANCA}
    pretas = {nome_casa(c) for c in CASAS if pos.casas[c] == PEDRA_PRETA}
    assert brancas == BRANCAS_INICIAIS
    assert pretas == PRETAS_INICIAIS
    vazias = [c for c in CASAS if pos.casas[c] == VAZIO]
    assert len(vazias) == 8
    assert pos.lado == BRANCAS  # FMJD 3.3: brancas jogam primeiro


def test_ida_e_volta_casa_linha_coluna_nas_32_casas():
    vistos = set()
    for casa in CASAS:
        linha, coluna = casa_para_linha_coluna(casa)
        assert (linha + coluna) % 2 == 0  # todas as casas jogáveis são escuras, como a1
        assert linha_coluna_para_casa(linha, coluna) == casa
        vistos.add((linha, coluna))
    assert len(vistos) == 32


def test_ida_e_volta_nome_algebrico_nas_32_casas():
    for casa in CASAS:
        assert casa_por_nome(nome_casa(casa)) == casa
    assert nome_casa(1) == "a1"
    assert nome_casa(32) == "h8"


def test_casas_claras_e_fora_do_tabuleiro():
    assert linha_coluna_para_casa(0, 1) is None  # b1 é clara
    assert linha_coluna_para_casa(-1, 0) is None
    assert linha_coluna_para_casa(8, 0) is None
    with pytest.raises(ValueError):
        casa_por_nome("b1")
    with pytest.raises(ValueError):
        casa_por_nome("i9")


def test_vizinhos_diagonais():
    a1 = casa_por_nome("a1")
    assert VIZINHOS[a1] == {NE: casa_por_nome("b2")}
    d4 = casa_por_nome("d4")
    assert VIZINHOS[d4] == {
        NE: casa_por_nome("e5"),
        NO: casa_por_nome("c5"),
        SE: casa_por_nome("e3"),
        SO: casa_por_nome("c3"),
    }
    h8 = casa_por_nome("h8")
    assert VIZINHOS[h8] == {SO: casa_por_nome("g7")}


def test_ida_e_volta_da_notacao_posicao_inicial():
    pos = posicao_inicial()
    assert carregar(salvar(pos)) == pos


def test_ida_e_volta_da_notacao_com_damas_e_vez_das_pretas():
    pos = Posicao(lado=PRETAS)
    pos.casas[casa_por_nome("c3")] = DAMA_BRANCA
    pos.casas[casa_por_nome("e3")] = PEDRA_BRANCA
    pos.casas[casa_por_nome("h8")] = DAMA_PRETA
    pos.casas[casa_por_nome("b6")] = PEDRA_PRETA
    texto = salvar(pos)
    assert texto == "B:WKc3,e3:Bb6,Kh8"
    assert carregar(texto) == pos


def test_notacao_lado_sem_pecas():
    pos = Posicao()
    pos.casas[casa_por_nome("d4")] = PEDRA_BRANCA
    assert salvar(pos) == "W:Wd4:B"
    assert carregar("W:Wd4:B") == pos


@pytest.mark.parametrize(
    "texto",
    [
        "X:Wa1:Bh8",  # lado inválido
        "W:Wa1",  # falta bloco
        "W:Wb1:Bh8",  # casa clara
        "W:Wa1:Ba1",  # casa ocupada duas vezes
        "W:Wa1:Wh8",  # cor repetida
    ],
)
def test_notacao_invalida(texto):
    with pytest.raises(ValueError):
        carregar(texto)
