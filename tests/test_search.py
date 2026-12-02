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
        agente_m = AgenteMinimax(3, semente=semente, algoritmo="minimax")
        m = agente_m.escolher_lance(partida)
        for algoritmo in ("alphabeta", "id"):
            agente = AgenteMinimax(3, semente=semente, algoritmo=algoritmo)
            lance = agente.escolher_lance(partida)
            houve_poda = any(v.bound == PODADO for v in agente.ultimo_resultado.valores_raiz)
            if houve_poda:
                assert lance in melhores_lances(agente_m.ultimo_resultado)
            else:
                assert lance == m


# ================================================================ Etapa 8: ID, TT, PV e eventos

from damas import zobrist  # noqa: E402
from damas.evaluation import avaliar  # noqa: E402
from damas.game import fazer_lance  # noqa: E402
from damas.search import buscar  # noqa: E402
from damas.trace import Gravador  # noqa: E402


def _partidas_com_historico(n_partidas=10, passo=7, semente=11):
    """Partidas reais em andamento (com histórico), para testar empates e a tabela juntos."""
    rng = random.Random(semente)
    partidas = []
    for _ in range(n_partidas):
        completa = jogar_partida(AgenteAleatorio(rng.random()), AgenteAleatorio(rng.random()))
        lances = completa.lances
        for corte in range(passo, len(lances), passo):
            partida = Partida()
            for lance in lances[:corte]:
                partida.jogar(lance)
            partidas.append(partida)
    return partidas


PARTIDAS = _partidas_com_historico()


def _mesmo_resultado(a, b):
    assert a.valor == pytest.approx(b.valor)
    exatos_a = {v.lance: v.valor for v in a.valores_raiz if v.bound == EXATO}
    exatos_b = {v.lance: v.valor for v in b.valores_raiz if v.bound == EXATO}
    comuns = exatos_a.keys() & exatos_b.keys()
    assert {l: exatos_a[l] for l in comuns} == pytest.approx({l: exatos_b[l] for l in comuns})
    sem_poda = not any(v.bound == PODADO for v in a.valores_raiz + b.valores_raiz)
    if sem_poda:
        assert set(melhores_lances(a)) == set(melhores_lances(b))


# ---------------------------------------------------------------- Zobrist

def test_hash_igual_para_a_mesma_posicao_por_ordens_diferentes():
    def jogar(textos):
        pos = posicao_inicial()
        for texto in textos:
            fazer_lance(pos, encontrar_lance(pos, texto))
        return pos

    a = jogar(["c3-d4", "b6-a5", "g3-h4"])
    b = jogar(["g3-h4", "b6-a5", "c3-d4"])
    assert a == b
    assert zobrist.hash_posicao(a) == zobrist.hash_posicao(b)


def test_hash_muda_com_o_lado_a_jogar():
    pos = posicao_inicial()
    outra = pos.copia()
    outra.lado = PRETAS
    assert zobrist.hash_posicao(pos) != zobrist.hash_posicao(outra)


def test_hash_incremental_igual_ao_calculado_do_zero():
    rng = random.Random(3)
    for _ in range(20):
        pos = posicao_inicial()
        h = zobrist.hash_posicao(pos)
        while lances_legais(pos):
            lance = rng.choice(lances_legais(pos))
            h = zobrist.atualizar(h, pos, lance)
            fazer_lance(pos, lance)
            assert h == zobrist.hash_posicao(pos)


# ---------------------------------------------------------------- transposition table

@pytest.mark.parametrize("profundidade", [3, 4, 5])
def test_mesmo_resultado_com_e_sem_transposition_table(profundidade):
    for pos in AMOSTRA[::3]:
        _mesmo_resultado(alphabeta(pos, profundidade, usar_tt=True), alphabeta(pos, profundidade))
        _mesmo_resultado(buscar(pos, profundidade, usar_tt=True), buscar(pos, profundidade, usar_tt=False))


def test_mesmo_resultado_com_e_sem_tt_em_partidas_com_historico():
    """Inclui finais com damas e histórico de repetições: a tabela não pode mudar o resultado."""
    for partida in PARTIDAS:
        if partida.terminada:
            continue
        com = buscar(partida, 5, usar_tt=True)
        sem = buscar(partida, 5, usar_tt=False)
        _mesmo_resultado(com, sem)


def test_tt_com_historico_bate_com_minimax():
    for partida in PARTIDAS[::2]:
        if not partida.terminada:
            assert buscar(partida, 4, usar_tt=True).valor == pytest.approx(minimax(partida, 4).valor)


def test_tt_reduz_os_nos_expandidos():
    com = buscar(posicao_inicial(), 7, usar_tt=True)
    sem = buscar(posicao_inicial(), 7, usar_tt=False)
    assert com.acertos_tt > 0
    assert com.nos_expandidos < sem.nos_expandidos


# ---------------------------------------------------------------- iterative deepening

@pytest.mark.parametrize("profundidade", [1, 3, 5])
def test_iterative_deepening_da_o_mesmo_valor_que_alphabeta(profundidade):
    for pos in AMOSTRA[::4] + [posicao_inicial()]:
        _mesmo_resultado(buscar(pos, profundidade), alphabeta(pos, profundidade))


def test_iteracao_seguinte_comeca_pelo_melhor_lance_da_anterior():
    gravador = Gravador()
    buscar(posicao_inicial(), 5, on_event=gravador)
    eventos = gravador.eventos
    melhores = {e["profundidade"]: e["melhor_lance"]["notacao"] for e in eventos if e["tipo"] == "depth_done"}
    for profundidade in range(2, 6):
        primeiro = next(e for e in eventos if e["tipo"] == "root_move" and e["profundidade"] == profundidade)
        assert primeiro["lance"]["notacao"] == melhores[profundidade - 1]


def test_limite_de_tempo_sempre_conclui_a_profundidade_1():
    resultado = buscar(posicao_inicial(), tempo_limite=0.0)
    assert resultado.profundidade == 1
    assert resultado.melhor_lance in lances_legais(posicao_inicial())


def test_limite_de_tempo_devolve_iteracao_completa():
    resultado = buscar(posicao_inicial(), tempo_limite=0.3)
    assert resultado.profundidade >= 1
    assert resultado.valor == pytest.approx(alphabeta(posicao_inicial(), resultado.profundidade).valor)


def test_buscar_exige_algum_limite():
    with pytest.raises(ValueError):
        buscar(posicao_inicial())


# ---------------------------------------------------------------- principal variation

def _jogar_pv(pos, pv):
    pos = pos.copia()
    for lance in pv:
        assert lance in lances_legais(pos)
        fazer_lance(pos, lance)
    return pos


@pytest.mark.parametrize("usar_tt", [False, True])
def test_pv_de_cada_lance_da_raiz_e_uma_sequencia_legal(usar_tt):
    for pos in AMOSTRA[::4] + [posicao_inicial()]:
        resultado = buscar(pos, 4, usar_tt=usar_tt)
        for v in resultado.valores_raiz:
            if v.bound == PODADO:
                continue
            assert v.pv[0] == v.lance
            assert len(v.pv) <= 4
            _jogar_pv(pos, v.pv)


def test_pv_sem_tt_leva_a_folha_com_o_valor_do_lance():
    """Sem transposition table, o valor de cada lance da raiz é a avaliação da folha da sua PV."""
    for pos in AMOSTRA[::4] + [posicao_inicial()]:
        resultado = alphabeta(pos, 4, usar_tt=False)
        jogador = pos.lado
        for v in resultado.valores_raiz:
            if v.bound == PODADO or abs(v.valor) > 900 or v.valor == 0.0:
                continue  # fins de jogo e empates não são folhas avaliadas
            folha = _jogar_pv(pos, v.pv)
            if len(v.pv) == 4:
                assert avaliar(folha, jogador, "posicional") == pytest.approx(v.valor)


def test_pv_do_minimax_tambem_e_legal():
    resultado = minimax(posicao_inicial(), 3)
    for v in resultado.valores_raiz:
        assert len(v.pv) == 3
        _jogar_pv(posicao_inicial(), v.pv)


def test_pv_do_melhor_lance():
    resultado = buscar(carregar("W:Wa3,e3,b4,d4:Bg5,e7,g7"), 4, funcao="material")
    assert resultado.pv[0].notacao() == "e3-f4"
    assert len(resultado.pv) == 3  # vitória no ply 3


# ---------------------------------------------------------------- eventos

def test_mesmo_resultado_com_e_sem_on_event():
    for pos in AMOSTRA[::6] + [posicao_inicial()]:
        com = buscar(pos, 4, on_event=Gravador())
        sem = buscar(pos, 4)
        _mesmo_resultado(com, sem)
        assert (com.nos_visitados, com.nos_expandidos, com.cortes) == (sem.nos_visitados, sem.nos_expandidos, sem.cortes)


def test_sequencia_de_eventos():
    gravador = Gravador()
    resultado = buscar(posicao_inicial(), 3, on_event=gravador)
    tipos = [e["tipo"] for e in gravador.eventos]
    assert tipos[0] == "search_start" and tipos[-1] == "best_move"
    assert tipos.count("depth_done") == 3
    for profundidade in (1, 2, 3):
        da_iteracao = [e for e in gravador.eventos if e.get("profundidade") == profundidade and e["tipo"] in ("root_move", "cutoff")]
        assert len(da_iteracao) == len(lances_legais(posicao_inicial()))
    final = gravador.eventos[-1]
    assert final["lance"]["notacao"] == resultado.melhor_lance.notacao()
    assert final["pv"] == [l.notacao() for l in resultado.pv]


def test_evento_de_cutoff_na_raiz():
    gravador = Gravador()
    buscar(carregar("B:Wa5,c5:BKc1,Kg1,c7,g7,d8,h8"), 2, on_event=gravador)
    assert any(e["tipo"] == "cutoff" for e in gravador.eventos)


def _finais_de_damas_com_repeticao(n=40, semente=5):
    """Finais com poucas damas, jogados ao acaso por alguns lances, para criar histórico com
    posições repetidas e contagem de jogadas só de damas maior que zero."""
    from damas.board import CASAS, DAMA_BRANCA, DAMA_PRETA, Posicao

    rng = random.Random(semente)
    partidas = []
    while len(partidas) < n:
        pos = Posicao(lado=rng.choice([BRANCAS, PRETAS]))
        casas = rng.sample(list(CASAS), 4)
        pos.casas[casas[0]] = pos.casas[casas[1]] = DAMA_BRANCA
        pos.casas[casas[2]] = pos.casas[casas[3]] = DAMA_PRETA
        partida = Partida(pos)
        for _ in range(rng.randint(6, 20)):
            if partida.terminada:
                break
            partida.jogar(rng.choice(partida.legais))
        if not partida.terminada and max(partida.repeticoes.values()) >= 2:
            partidas.append(partida)
    return partidas


def test_tt_nao_muda_o_resultado_com_repeticoes_no_historico():
    for partida in _finais_de_damas_com_repeticao():
        assert max(partida.repeticoes.values()) >= 2
        com = buscar(partida, 4, usar_tt=True)
        sem = buscar(partida, 4, usar_tt=False)
        _mesmo_resultado(com, sem)
        assert buscar(partida, 3, usar_tt=True).valor == pytest.approx(minimax(partida, 3).valor)


@pytest.mark.parametrize("fen", ["B:Wa3,c3,Kf6:BKa5,h6", "W:WKe1:BKc1,Kd4,g5,Kf6,Ke7"])
def test_tt_nao_traz_informacao_de_alem_da_profundidade(fen):
    """Regressão: posições da comparação de buscas (Etapa 11) em que a tabela reaproveitava uma
    entrada de busca mais profunda e devolvia um valor diferente do minimax na mesma profundidade
    (na segunda, −992, uma derrota em 8 jogadas, contra −10.47 numa busca de profundidade 6)."""
    pos = carregar(fen)
    assert buscar(pos, 6, usar_tt=True).valor == pytest.approx(minimax(pos, 6).valor)
