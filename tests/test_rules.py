import pytest

from damas.board import (
    BRANCAS,
    DAMA_BRANCA,
    DAMA_PRETA,
    PEDRA_BRANCA,
    PEDRA_PRETA,
    PRETAS,
    Posicao,
    carregar,
    casa_por_nome,
    nome_casa,
    posicao_inicial,
)
from damas.rules import (
    CAPTURA_OBRIGATORIA,
    LEI_DA_MAIORIA,
    UNICO_LANCE,
    analisar_legalidade,
    encontrar_lance,
    lances_legais,
    lances_simples,
)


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


# ================================================================ Etapa 3: capturas

def legais(pos):
    return {lance.notacao() for lance in lances_legais(pos)}


def test_captura_simples_obrigatoria():
    # g3 teria lances simples, mas a captura c3:e5 é obrigatória.
    pos = montar(c3=PEDRA_BRANCA, g3=PEDRA_BRANCA, d4=PEDRA_PRETA)
    resultado = analisar_legalidade(pos)
    assert {l.notacao() for l in resultado.lances} == {"c3:e5"}
    assert CAPTURA_OBRIGATORIA in resultado.motivos
    assert UNICO_LANCE in resultado.motivos


def test_captura_multipla_em_zigue_zague():
    pos = montar(c3=PEDRA_BRANCA, d4=PEDRA_PRETA, d6=PEDRA_PRETA)
    (lance,) = lances_legais(pos)
    assert lance.notacao() == "c3:e5:c7"
    assert [nome_casa(c) for c in lance.capturadas] == ["d4", "d6"]


def test_pedra_captura_para_tras():
    assert legais(montar(e5=PEDRA_BRANCA, d4=PEDRA_PRETA)) == {"e5:c3"}


def test_pedra_preta_captura():
    assert legais(montar(PRETAS, e5=PEDRA_PRETA, d4=PEDRA_BRANCA)) == {"e5:c3"}


def test_dama_captura_a_distancia_com_varias_casas_de_parada():
    pos = montar(a1=DAMA_BRANCA, d4=PEDRA_PRETA)
    resultado = analisar_legalidade(pos)
    assert {l.notacao() for l in resultado.lances} == {"a1:e5", "a1:f6", "a1:g7", "a1:h8"}
    assert resultado.motivos == (CAPTURA_OBRIGATORIA,)


def test_dama_captura_mudando_de_direcao():
    pos = montar(a1=DAMA_BRANCA, c3=PEDRA_PRETA, c5=PEDRA_PRETA)
    assert legais(pos) == {"a1:d4:b6", "a1:d4:a7"}


def test_lei_da_maioria_escolhe_a_sequencia_mais_longa():
    # c3:a5 captura 1 peça; c3:e5:g7 captura 2.
    pos = montar(c3=PEDRA_BRANCA, b4=PEDRA_PRETA, d4=PEDRA_PRETA, f6=PEDRA_PRETA)
    resultado = analisar_legalidade(pos)
    assert {l.notacao() for l in resultado.lances} == {"c3:e5:g7"}
    assert resultado.motivos == (UNICO_LANCE, LEI_DA_MAIORIA, CAPTURA_OBRIGATORIA)


def test_lei_da_maioria_conta_quantidade_e_nao_qualidade():
    # Capturar 1 dama ou 1 pedra: mesmo número de peças, as duas capturas são legais (FMJD 4.16.1).
    pos = montar(c3=PEDRA_BRANCA, b4=DAMA_PRETA, d4=PEDRA_PRETA)
    resultado = analisar_legalidade(pos)
    assert {l.notacao() for l in resultado.lances} == {"c3:a5", "c3:e5"}
    assert LEI_DA_MAIORIA not in resultado.motivos


def test_pedra_nao_salta_a_mesma_peca_duas_vezes():
    # Depois de c3:e5, a origem c3 está livre, mas d4 já foi capturada: não pode voltar.
    pos = montar(c3=PEDRA_BRANCA, d4=PEDRA_PRETA)
    assert legais(pos) == {"c3:e5"}


def test_dama_nao_salta_a_mesma_peca_duas_vezes():
    pos = montar(a1=DAMA_BRANCA, c3=PEDRA_PRETA)
    lances = lances_legais(pos)
    assert {l.notacao() for l in lances} == {"a1:d4", "a1:e5", "a1:f6", "a1:g7", "a1:h8"}
    assert all(len(l.capturadas) == 1 for l in lances)


def test_pecas_capturadas_so_saem_no_fim_golpe_turco():
    # Se c7 (primeira peça capturada) saísse na hora, a dama faria uma 4ª captura: a5:c7 saltando b6.
    # Como c7 continua no tabuleiro até o fim da sequência, a captura para em 3 peças.
    pos = carregar("W:WKb8:Bf2,b4,b6,c7")
    (lance,) = lances_legais(pos)
    assert lance.notacao() == "b8:g3:e1:a5"
    assert [nome_casa(c) for c in lance.capturadas] == ["c7", "f2", "b4"]


def test_pedra_passa_pela_ultima_linha_sem_ser_promovida():
    # d6:f8 chega na linha 8 e continua f8:h6 como pedra (FMJD 4.16.2).
    # Se tivesse virado dama, de h6 ainda capturaria e3 à distância.
    pos = montar(d6=PEDRA_BRANCA, e7=PEDRA_PRETA, g7=PEDRA_PRETA, e3=PEDRA_PRETA)
    (lance,) = lances_legais(pos)
    assert lance.notacao() == "d6:f8:h6"
    assert len(lance.capturadas) == 2
    assert lance.promove is False


def test_captura_que_termina_na_ultima_linha_promove():
    (lance,) = lances_legais(montar(d6=PEDRA_BRANCA, e7=PEDRA_PRETA))
    assert lance.notacao() == "d6:f8"
    assert lance.promove is True


def test_sem_captura_os_lances_legais_sao_os_simples():
    pos = posicao_inicial()
    resultado = analisar_legalidade(pos)
    assert list(resultado.lances) == lances_simples(pos)
    assert resultado.motivos == ()


def test_unico_lance_sem_captura():
    resultado = analisar_legalidade(montar(a3=PEDRA_BRANCA))
    assert resultado.motivos == (UNICO_LANCE,)


def test_geracao_nao_altera_a_posicao():
    pos = carregar("W:WKb8:Bf2,b4,b6,c7")
    antes = pos.copia()
    lances_legais(pos)
    assert pos == antes


# ---------------------------------------------------------------- leitura da notação

def test_encontrar_lance_aceita_dois_pontos_x_e_hifen():
    pos = montar(c3=PEDRA_BRANCA, d4=PEDRA_PRETA, d6=PEDRA_PRETA)
    esperado = lances_legais(pos)[0]
    for texto in ("c3:e5:c7", "c3xe5xc7", "C3:E5:C7"):
        assert encontrar_lance(pos, texto) == esperado
    assert encontrar_lance(posicao_inicial(), "c3-d4").notacao() == "c3-d4"


def test_encontrar_lance_rejeita_lance_ilegal():
    pos = montar(c3=PEDRA_BRANCA, g3=PEDRA_BRANCA, d4=PEDRA_PRETA)
    with pytest.raises(ValueError):
        encontrar_lance(pos, "g3-h4")  # ilegal: a captura é obrigatória
    with pytest.raises(ValueError):
        encontrar_lance(pos, "c3:e5:c7")  # caminho que não existe
