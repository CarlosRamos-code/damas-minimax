"""Testes do modo jogar: regras de clique e arraste, agente em segundo plano e a tela (sem janela)."""

import os
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from damas.board import BRANCAS, CASAS, PRETAS, carregar, casa_por_nome, salvar  # noqa: E402
from viewer.__main__ import ALTURA, LARGURA, _fontes, main  # noqa: E402
from viewer.jogar import DICAS_NIVEL, NIVEIS, TelaDeJogo, do_ponto_de_vista_do_jogador  # noqa: E402
from viewer.jogo import Jogo  # noqa: E402
from viewer.render_board import casa_no_pixel, centro_da_casa  # noqa: E402

C = casa_por_nome
DUPLA = "W:Wc3:Bd4,d6,h8"  # c3 captura d4 e d6, passando por e5
DOIS_CAMINHOS = "W:WKa1:Bc3,c5,e3,e5,h8"


def _esperar_resposta(jogo, limite=20):
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        lance = jogo.resposta()
        if lance is not None:
            return lance
        time.sleep(0.01)
    raise AssertionError("o agente não respondeu")


@pytest.mark.parametrize("invertido", [False, True])
def test_pixel_para_casa_desfaz_casa_para_pixel(invertido):
    for casa in CASAS:
        assert casa_no_pixel(*centro_da_casa(casa, invertido), invertido) == casa
    assert casa_no_pixel(2, 2) is None
    assert casa_no_pixel(*centro_da_casa(C("a1")), True) == C("h8")


def test_lance_simples():
    jogo = Jogo(profundidade=2)
    assert jogo.selecionar(C("c3"))
    assert jogo.proximas_casas() == {C("b4"), C("d4")}
    assert jogo.mover_para(C("e5")) is None and "ilegal" in jogo.mensagem
    assert jogo.mover_para(C("d4")).notacao() == "c3-d4"


def test_nao_seleciona_peca_adversaria_casa_vazia_nem_peca_presa():
    jogo = Jogo(profundidade=2)
    assert not jogo.selecionar(C("b6")) and not jogo.selecionar(C("d4")) and not jogo.selecionar(None)
    assert not jogo.selecionar(C("a1")) and "não tem lance" in jogo.mensagem


def test_captura_obrigatoria_explica_por_que_a_peca_nao_anda():
    jogo = Jogo(pos=carregar("W:Wc3,h2:Bd4,h8"))
    assert jogo.origens() == {C("c3")}
    assert not jogo.selecionar(C("h2")) and "Captura obrigatória" in jogo.mensagem


def test_captura_multipla_casa_a_casa():
    jogo = Jogo(pos=carregar(DUPLA))
    antes = salvar(jogo.partida.pos)
    jogo.selecionar(C("c3"))
    assert jogo.mover_para(C("e5")) is None
    assert jogo.capturadas_no_trajeto() == (C("d4"),)
    assert salvar(jogo.partida.pos) == antes  # golpe turco: nada sai até o fim
    assert jogo.mover_para(C("c7")).notacao() == "c3:e5:c7"


def test_captura_multipla_direto_ao_destino():
    jogo = Jogo(pos=carregar(DUPLA))
    jogo.selecionar(C("c3"))
    assert jogo.mover_para(C("c7")).notacao() == "c3:e5:c7"


def test_todo_lance_legal_pode_ser_montado_casa_a_casa():
    for fen in (DUPLA, DOIS_CAMINHOS, "W:WKa1:Bd4,d6,f6,g3", "B:Bb6,d6,f6,Kh8:Wa5,c5,e5,g5,d2"):
        for lance in Jogo(pos=carregar(fen), cor=carregar(fen).lado).partida.legais:
            jogo = Jogo(pos=carregar(fen), cor=carregar(fen).lado)
            assert jogo.selecionar(lance.origem)
            feitos = [jogo.mover_para(c) for c in lance.caminho[1:]]
            assert feitos[:-1] == [None] * (len(feitos) - 1)
            assert feitos[-1] == lance


def test_agente_responde_e_desfazer_volta_a_vez_do_humano():
    jogo = Jogo(profundidade=2, semente=1)
    inicio = salvar(jogo.partida.pos)
    assert not jogo.desfazer()
    jogo.selecionar(C("c3"))
    jogo.jogar(jogo.mover_para(C("d4")))
    jogo.pedir_lance()
    lance = _esperar_resposta(jogo)
    assert jogo.explicacao.lance == lance.notacao()
    jogo.jogar(lance)
    assert jogo.vez_do_humano and jogo.desfazer()
    assert salvar(jogo.partida.pos) == inicio and jogo.vez_do_humano


def test_desfazer_enquanto_o_agente_pensa_descarta_a_resposta():
    jogo = Jogo(profundidade=4)
    jogo.selecionar(C("c3"))
    jogo.jogar(jogo.mover_para(C("d4")))
    jogo.pedir_lance()
    assert jogo.desfazer()
    time.sleep(1)
    assert jogo.resposta() is None and not jogo.partida.historico


def test_com_as_pretas_nao_desfaz_o_primeiro_lance_do_agente():
    jogo = Jogo(cor=PRETAS, profundidade=2)
    jogo.pedir_lance()
    jogo.jogar(_esperar_resposta(jogo))
    assert jogo.vez_do_humano and not jogo.desfazer()
    assert len(jogo.partida.historico) == 1


# ---------------------------------------------------------------- tela, com eventos de mouse

@pytest.fixture
def abrir():
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))

    def _abrir(**kwargs):
        return TelaDeJogo(Jogo(**kwargs), _fontes(), ALTURA), tela

    yield _abrir
    pygame.quit()


def _mouse(t, tipo, ponto, botao=1):
    extra = {} if tipo == pygame.MOUSEMOTION else {"button": botao}
    t.tratar(pygame.event.Event(tipo, pos=ponto, **extra))


def _clicar(t, casa):
    ponto = centro_da_casa(C(casa), t.invertido)
    _mouse(t, pygame.MOUSEBUTTONDOWN, ponto)
    _mouse(t, pygame.MOUSEBUTTONUP, ponto)


def _arrastar(t, tela, de, para):
    a, b = (centro_da_casa(C(c), t.invertido) for c in (de, para))
    _mouse(t, pygame.MOUSEBUTTONDOWN, a)
    _mouse(t, pygame.MOUSEMOTION, b)
    t.desenhar(tela)
    _mouse(t, pygame.MOUSEBUTTONUP, b)


def test_arrastar_e_clicar_fazem_o_mesmo_lance(abrir):
    a, tela = abrir(profundidade=2)
    _arrastar(a, tela, "c3", "d4")
    b, _ = abrir(profundidade=2)
    _clicar(b, "c3")
    _clicar(b, "d4")
    assert a.jogo.ultimo_lance.notacao() == b.jogo.ultimo_lance.notacao() == "c3-d4"


def test_arrastar_para_casa_ilegal_devolve_a_peca(abrir):
    t, tela = abrir(profundidade=2)
    _arrastar(t, tela, "c3", "e5")
    assert not t.jogo.partida.historico and t.jogo.trajeto == [C("c3")] and not t.arrastando
    _mouse(t, pygame.MOUSEBUTTONDOWN, (5, 5), botao=3)
    assert t.jogo.trajeto == []


def test_captura_multipla_arrastando_salto_a_salto(abrir):
    t, tela = abrir(pos=carregar(DUPLA))
    _arrastar(t, tela, "c3", "e5")
    assert not t.jogo.partida.historico
    _arrastar(t, tela, "e5", "c7")
    assert t.jogo.ultimo_lance.notacao() == "c3:e5:c7"


def test_com_as_pretas_o_tabuleiro_gira(abrir):
    t, tela = abrir(cor=PRETAS, pos=carregar("B:Bb6:Wh2"), profundidade=2)
    _arrastar(t, tela, "b6", "a5")
    assert t.jogo.ultimo_lance.notacao() == "b6-a5"


def test_botoes(abrir):
    t, tela = abrir(profundidade=2)
    botoes = {nome: ret.center for ret, nome, _ in t.botoes}
    _mouse(t, pygame.MOUSEBUTTONDOWN, botoes["Médio"])
    assert t.jogo.profundidade == 4
    _arrastar(t, tela, "c3", "d4")
    _mouse(t, pygame.MOUSEBUTTONDOWN, botoes["Desfazer"])
    assert not t.jogo.partida.historico
    _mouse(t, pygame.MOUSEBUTTONDOWN, botoes["Trocar de cor"])
    assert t.jogo.cor == PRETAS and t.invertido
    _mouse(t, pygame.MOUSEBUTTONDOWN, botoes["Nova partida"])
    assert t.jogo.cor == PRETAS


def test_partida_inteira_pela_tela(abrir):
    """O humano joga sempre o primeiro lance legal, com o mouse, até a partida acabar."""
    t, tela = abrir(profundidade=2, semente=3)
    t.mostrar_setas = t.mostrar_analise = False  # sem as pausas para acompanhar o pensamento
    fim = time.monotonic() + 90
    while not t.jogo.partida.terminada and time.monotonic() < fim:
        t.atualizar()
        t.desenhar(tela)
        if t.jogo.vez_do_humano and t.animacao is None:
            caminho = t.jogo.partida.legais[0].caminho
            _clicar_casas = [centro_da_casa(c, t.invertido) for c in caminho]
            for ponto in _clicar_casas:
                _mouse(t, pygame.MOUSEBUTTONDOWN, ponto)
                _mouse(t, pygame.MOUSEBUTTONUP, ponto)
    assert t.jogo.partida.terminada
    t.animacao = None
    t.desenhar(tela)


def test_modo_jogar_abre_e_fecha():
    t = main(["jogar", "--cor", "pretas", "--profundidade", "2", "--quadros", "60"])
    assert t.jogo.cor == PRETAS and t.jogo.cor != BRANCAS


# ---------------------------------------------------------------- pensamento do agente e dicas

def test_pensamento_tem_um_estado_por_profundidade_e_a_explicacao_no_fim():
    jogo = Jogo(cor=PRETAS, profundidade=4, semente=1)
    jogo.pedir_lance()
    lance = _esperar_resposta(jogo)
    assert [e.metricas["profundidade"] for e in jogo.pensamento] == [1, 2, 3, 4, 4]
    assert all(e.candidatos for e in jogo.pensamento)
    assert [e.busca_concluida for e in jogo.pensamento] == [False] * 4 + [True]
    assert jogo.pensamento[-1].melhor == lance and jogo.explicacao.lance == lance.notacao()


def test_com_as_setas_o_agente_mostra_cada_profundidade_antes_de_jogar(abrir):
    t, tela = abrir(cor=PRETAS, profundidade=2, semente=1)
    etapas = []
    fim = time.monotonic() + 10
    while not t.jogo.partida.historico and time.monotonic() < fim:
        t.atualizar()
        t.desenhar(tela)
        if t.pensamento_na_tela is not None and not t.jogo.partida.historico:
            etapas.append(t.etapa)
    assert sorted(set(etapas)) == etapas[:1] + [1, 2] == [0, 1, 2]


def test_setas_e_analise_podem_ser_desligadas(abrir):
    t, tela = abrir(cor=PRETAS, profundidade=2, semente=1)
    t.jogo.pedir_lance()
    _esperar_resposta(t.jogo)
    t.vez_do_agente_desde = t.etapa_desde = time.monotonic()
    tabuleiro = pygame.Rect(0, 0, t.x, ALTURA)
    analise = pygame.Rect(t.x, 80, LARGURA - t.x, 380)

    def foto(area):
        t.desenhar(tela)
        return pygame.image.tobytes(tela.subsurface(area), "RGB")

    com_setas, com_analise = foto(tabuleiro), foto(analise)
    t.tratar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s))
    assert foto(tabuleiro) != com_setas and foto(analise) == com_analise
    t.tratar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a))
    assert foto(analise) != com_analise
    assert not t.mostrar_setas and not t.mostrar_analise


def test_todo_nivel_tem_dica_ao_passar_o_mouse(abrir):
    t, tela = abrir(profundidade=2)
    t.desenhar(tela)
    sem_dica = pygame.image.tobytes(tela, "RGB")
    vistas = set()
    for prof, nome in NIVEIS:
        ret = next(r for r, n, _ in t.botoes if n == nome)
        _mouse(t, pygame.MOUSEMOTION, ret.center)
        t.desenhar(tela)
        vistas.add(pygame.image.tobytes(tela, "RGB"))
        assert DICAS_NIVEL[prof]
    assert len(vistas) == 4 and sem_dica not in vistas


def test_a_analise_fala_com_o_jogador():
    texto = "há troca de peças (você captura 1, o adversário captura 2)"
    assert do_ponto_de_vista_do_jogador(texto) == "há troca de peças (o agente captura 1, você captura 2)"


def test_painel_separa_a_vez_do_jogador_da_acao_do_agente(abrir, monkeypatch):
    t, tela = abrir(profundidade=2, semente=1)
    secoes = {}
    monkeypatch.setattr(t, "_titulo_da_secao",
                        lambda _tela, _y, titulo, situacao, ativo: secoes.update({titulo: (situacao, ativo)}))

    t.desenhar(tela)
    assert secoes == {"Sua vez": ("você joga com as brancas", True), "Ação do agente": ("", False)}

    t._jogar(t.jogo.partida.legais[0], False)
    t.desenhar(tela)
    assert secoes["Sua vez"][1] is False
    assert secoes["Ação do agente"] == ("pensando…", True)

    limite = time.monotonic() + 20
    while (not t.jogo.vez_do_humano or t.animacao) and time.monotonic() < limite:
        t.atualizar()
        time.sleep(0.01)
    t.desenhar(tela)
    assert secoes["Sua vez"][1] is True
    assert secoes["Ação do agente"] == (f"jogou {t.jogo.lance_do_agente.notacao()}", False)
