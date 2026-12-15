"""Limite de profundidade: mesma regra nos comandos e na tela do jogo."""

import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from damas.limites import PROFUNDIDADE_MAXIMA, ler_profundidade  # noqa: E402
from viewer.__main__ import ALTURA, LARGURA, _fontes  # noqa: E402
from viewer.__main__ import main as viewer  # noqa: E402
from viewer.jogar import TelaDeJogo  # noqa: E402
from viewer.jogo import Jogo  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import analyze  # noqa: E402
import play  # noqa: E402

INVALIDOS = [("11", "máximo"), ("999", "máximo"), ("0", "mínimo"), ("-2", "mínimo"),
             ("abc", "não é um número"), ("6.5", "não é um número"), ("", "Faltou")]


@pytest.mark.parametrize("texto, trecho", INVALIDOS)
def test_recusa_com_mensagem_clara(texto, trecho):
    with pytest.raises(ValueError, match=trecho) as erro:
        ler_profundidade(texto)
    assert "de 1 a 10" in str(erro.value)


def test_aceita_de_um_ao_maximo():
    assert [ler_profundidade(str(n)) for n in range(1, 11)] == list(range(1, 11))
    assert ler_profundidade(" 7 ") == 7 and PROFUNDIDADE_MAXIMA == 10


def test_comando_mostra_o_erro_e_pergunta_de_novo():
    respostas = iter(["dez", "3"])
    linhas = []
    r = analyze.main(["--posicao", "W:Wc3:Bh8", "--profundidade", "50"], saida=linhas.append,
                     entrada=lambda _: next(respostas))
    assert r.profundidade == 3
    erros = [l for l in linhas if l.startswith("Erro")]
    assert len(erros) == 2 and "50 passa do máximo" in erros[0] and "dez" in erros[1]


def test_play_pergunta_de_novo_antes_de_comecar():
    respostas = iter(["x", "2", "c3:e5"])
    linhas = []
    partida = play.main(["--posicao", "W:Wc3:Bd4", "--profundidade", "11"],
                        entrada=lambda _: next(respostas), saida=linhas.append)
    assert partida.terminada and any("profundidade 2" in l for l in linhas)


def test_visualizador_pergunta_de_novo():
    respostas = iter(["nada", "4"])
    t = viewer(["jogar", "--profundidade", "20", "--quadros", "2"], entrada=lambda _: next(respostas))
    assert t.jogo.profundidade == 4


def test_sem_terminal_termina_com_o_erro_em_vez_de_esperar():
    r = subprocess.run([sys.executable, "scripts/analyze.py", "--posicao", "W:Wc3:Bh8", "--profundidade", "11"],
                       cwd=RAIZ, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30)
    assert r.returncode == 2 and "11 passa do máximo" in r.stderr


# ---------------------------------------------------------------- campo na tela do jogo

@pytest.fixture
def tela_de_jogo():
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    t = TelaDeJogo(Jogo(profundidade=6), _fontes(), ALTURA)
    t.tratar(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=t.campo.center, button=1))
    yield t, tela
    pygame.quit()


def _teclar(t, texto, enter=True):
    for c in texto:
        t.tratar(pygame.event.Event(pygame.KEYDOWN, key=ord(c.lower()), unicode=c))
    if enter:
        t.tratar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r"))


@pytest.mark.parametrize("texto, trecho", INVALIDOS)
def test_campo_mostra_o_erro_e_continua_aberto(tela_de_jogo, texto, trecho):
    t, tela = tela_de_jogo
    _teclar(t, texto)
    t.desenhar(tela)
    assert trecho in t.erro_profundidade
    assert t.digitando == "" and t.jogo.profundidade == 6  # nada mudou, pronto para tentar de novo
    _teclar(t, "10")
    assert t.jogo.profundidade == 10 and t.digitando is None and not t.erro_profundidade


def test_digitar_no_campo_nao_aciona_os_atalhos(tela_de_jogo):
    t, _ = tela_de_jogo
    _teclar(t, "san", enter=False)
    assert t.digitando == "san" and t.mostrar_setas and t.mostrar_analise
    t.tratar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode=""))
    assert t.digitando is None and not t.sair  # Esc fecha o campo, não o jogo


def test_clicar_num_nivel_fecha_o_campo(tela_de_jogo):
    t, _ = tela_de_jogo
    _teclar(t, "99")
    t.tratar(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=t.botoes[1][0].center, button=1))
    assert t.jogo.profundidade == 4 and t.digitando is None and not t.erro_profundidade
