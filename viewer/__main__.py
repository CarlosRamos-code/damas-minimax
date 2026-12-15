"""Visualizador: tabuleiro à esquerda, painel à direita.

Modos:
    python -m viewer jogar --cor brancas --profundidade 6
    python -m viewer partida --profundidade 6 --avaliacao posicional
    python -m viewer analise --posicao "<FEN>" --profundidade 8
    python -m viewer replay traces/exemplo.json

Controles: Espaço pausa/continua · →/← avança/volta um evento · +/− velocidade ·
P principal variation · S salva o frame em docs/frames/ · Esc sai.
"""

from __future__ import annotations

import argparse
import queue
import random
import sys
import threading
import time
from pathlib import Path

import pygame

from damas.board import BRANCAS, PRETAS, carregar
from damas.evaluation import FUNCOES
from damas.game import Partida
from damas.limites import PROFUNDIDADE_MAXIMA, PROFUNDIDADE_MINIMA, PROFUNDIDADE_PADRAO, pedir_profundidade
from damas.search import buscar, melhores_lances
from damas.trace import carregar as carregar_trace
from damas.trace import gravar
from viewer.controls import Controles
from viewer.render_board import (
    LADO_TABULEIRO,
    MARGEM,
    desenhar_candidatos,
    desenhar_peca,
    desenhar_pecas,
    desenhar_pv,
    desenhar_tabuleiro,
    interpolar,
)
from viewer.render_panel import LARGURA_PAINEL, Painel
from viewer.state import LinhaDoTempo

RAIZ = Path(__file__).resolve().parent.parent
LARGURA = LADO_TABULEIRO + 2 * MARGEM + LARGURA_PAINEL
ALTURA = LADO_TABULEIRO + 2 * MARGEM + 16
SEGUNDOS_POR_SALTO = 0.35
AJUDA_PROFUNDIDADE = (
    f"profundidade da busca, de {PROFUNDIDADE_MINIMA} a {PROFUNDIDADE_MAXIMA} (padrão: {PROFUNDIDADE_PADRAO})"
)


# ---------------------------------------------------------------------------
# Produtores de eventos (rodam numa thread; o visualizador só consome a fila)
# ---------------------------------------------------------------------------

def _lance_json(lance):
    from damas.search import _lance_json as converter
    return converter(lance)


def produzir_partida(fila, profundidade, funcao, pos, semente, max_lances, parar):
    partida = Partida(pos)
    rng = random.Random(semente)
    lances = 0
    while not partida.terminada and (max_lances is None or lances < max_lances) and not parar.is_set():
        resultado = buscar(partida, profundidade, funcao=funcao, on_event=fila.put)
        empatados = sorted(melhores_lances(resultado), key=lambda l: l.caminho)
        lance = rng.choice(empatados) if semente is not None else empatados[0]
        fila.put({"tipo": "lance_jogado", "lance": _lance_json(lance)})
        partida.jogar(lance)
        lances += 1
    if partida.terminada:
        nomes = {BRANCAS: "brancas", -BRANCAS: "pretas", 0: "empate"}
        fila.put({"tipo": "fim_de_partida", "vencedor": nomes[partida.vencedor], "motivo": partida.motivo})
    fila.put(None)  # fim dos eventos


def produzir_analise(fila, pos, profundidade, funcao):
    buscar(pos, profundidade, funcao=funcao, exato_na_raiz=True, on_event=fila.put)
    fila.put(None)


# ---------------------------------------------------------------------------
# Laço principal
# ---------------------------------------------------------------------------

def _fontes():
    familia = "dejavusans,freesans,liberationsans,arial"
    return {
        "pequena": pygame.font.SysFont(familia, 14),
        "normal": pygame.font.SysFont(familia, 16),
        "negrito": pygame.font.SysFont(familia, 16, bold=True),
        "grande": pygame.font.SysFont(familia, 22, bold=True),
        "seta": pygame.font.SysFont(familia, 13, bold=True),
    }


def desenhar_quadro(tela, fontes, painel, estado, modo, pausado=False, velocidade=8, mostrar_pv=False, t=None):
    """Desenha um quadro completo. `t` (de 0 a 1) é o ponto da animação do último lance; None = sem animação."""
    tela.fill((255, 255, 255))
    desenhar_tabuleiro(tela, fontes["pequena"])
    if t is not None:
        lance, antes = estado.ultimo_lance, estado.pos_antes_do_lance
        # Golpe turco: as capturadas só saem no fim do lance.
        desenhar_pecas(tela, antes, esconder={lance.origem})
        desenhar_peca(tela, antes.casas[lance.origem], interpolar(lance.caminho, t))
    elif estado.pos is not None:
        desenhar_pecas(tela, estado.pos)
        desenhar_candidatos(tela, fontes["seta"], estado.candidatos, estado.melhor, estado.lance_externo)
        if mostrar_pv and estado.explicacao and estado.melhor is not None:
            pv = next((c.pv for c in estado.candidatos if c.lance == estado.melhor), ())
            desenhar_pv(tela, fontes["seta"], pv)
    painel.desenhar(tela, estado, pausado, velocidade, modo, mostrar_pv)


def executar(modo, linha, fila=None, pausado=False, ir_ao_fim=False, quadros=None, gravar_em=None):
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption(f"Damas: {modo}")
    fontes = _fontes()
    painel = Painel(LADO_TABULEIRO + 2 * MARGEM, ALTURA, fontes)
    controles = Controles(pausado=pausado)
    relogio = pygame.time.Clock()
    indice = len(linha) if ir_ao_fim else 0
    acumulado = 0.0
    animacao = None  # (indice do evento lance_jogado, instante de início)
    produtor_terminou = fila is None
    numero_frame = 0
    n_quadros = 0

    while not controles.sair:
        dt = relogio.tick(60) / 1000
        for evento in pygame.event.get():
            controles.tratar(evento)

        # Eventos novos (modo ao vivo).
        while fila is not None and not produtor_terminou:
            try:
                novo = fila.get_nowait()
            except queue.Empty:
                break
            if novo is None:
                produtor_terminou = True
            else:
                linha.adicionar(novo)
        if ir_ao_fim and produtor_terminou and indice < len(linha):
            indice = len(linha)

        # Avançar/voltar.
        if controles.passo:
            indice = max(0, min(len(linha), indice + controles.passo))
            controles.passo = 0
            animacao = None
        elif not controles.pausado and animacao is None and indice < len(linha):
            acumulado += dt * controles.velocidade
            while acumulado >= 1 and indice < len(linha):
                acumulado -= 1
                indice += 1
                if linha.eventos[indice - 1]["tipo"] == "lance_jogado":
                    animacao = (indice, time.monotonic())
                    acumulado = 0
                    break

        estado = linha.estado(indice)
        t_animacao = None
        if animacao is not None and animacao[0] == indice and estado.ultimo_lance is not None:
            lance = estado.ultimo_lance
            duracao = SEGUNDOS_POR_SALTO * (len(lance.caminho) - 1) * max(1.0, 8 / max(controles.velocidade, 1))
            t = (time.monotonic() - animacao[1]) / duracao
            if t < 1:
                t_animacao = t
            else:
                animacao = None
        desenhar_quadro(tela, fontes, painel, estado, modo, controles.pausado, controles.velocidade,
                        controles.mostrar_pv, t_animacao)
        pygame.display.flip()

        if controles.salvar_frame:
            controles.salvar_frame = False
            pasta = RAIZ / "docs" / "frames"
            pasta.mkdir(parents=True, exist_ok=True)
            numero_frame += 1
            while (pasta / f"frame_{numero_frame:04d}.png").exists():
                numero_frame += 1
            pygame.image.save(tela, str(pasta / f"frame_{numero_frame:04d}.png"))

        n_quadros += 1
        if quadros is not None and n_quadros >= quadros:
            break

    if gravar_em:
        gravar(linha.eventos, gravar_em)
    pygame.quit()
    return linha


def jogar(args):
    """Modo jogar: humano × agente, com o mouse."""
    from viewer.jogar import executar_jogo
    from viewer.jogo import Jogo

    cor = BRANCAS if args.cor == "brancas" else PRETAS
    pos = carregar(args.posicao) if args.posicao else None
    jogo = Jogo(cor, args.profundidade, args.avaliacao, pos, args.semente)
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption("Damas: jogar")
    try:
        return executar_jogo(jogo, _fontes(), tela, ALTURA, args.quadros)
    finally:
        jogo.nova()  # cancela a busca que ainda estiver rodando
        pygame.quit()


def main(argv: list[str] | None = None, entrada=None):
    parser = argparse.ArgumentParser(prog="python -m viewer", description="Visualizador da busca.")
    sub = parser.add_subparsers(dest="modo", required=True)

    p_jogar = sub.add_parser("jogar", help="você × agente, clicando ou arrastando as peças")
    p_jogar.add_argument("--cor", choices=("brancas", "pretas"), default="brancas", help="a sua cor")
    p_jogar.add_argument("--profundidade", default=PROFUNDIDADE_PADRAO, help=AJUDA_PROFUNDIDADE)
    p_jogar.add_argument("--avaliacao", choices=FUNCOES, default="posicional")
    p_jogar.add_argument("--posicao", help="posição inicial em FEN")
    p_jogar.add_argument("--semente", type=int, help="semente para o sorteio entre lances de mesmo valor")
    p_jogar.add_argument("--quadros", type=int, help=argparse.SUPPRESS)

    p_partida = sub.add_parser("partida", help="agente × agente ao vivo")
    p_partida.add_argument("--profundidade", default=PROFUNDIDADE_PADRAO, help=AJUDA_PROFUNDIDADE)
    p_partida.add_argument("--avaliacao", choices=FUNCOES, default="posicional")
    p_partida.add_argument("--posicao", help="posição inicial em FEN")
    p_partida.add_argument("--semente", type=int, help="semente para desempatar lances de mesmo valor")
    p_partida.add_argument("--max-lances", type=int, help="para depois de N lances")

    p_analise = sub.add_parser("analise", help="análise parada de uma posição (valores exatos na raiz)")
    p_analise.add_argument("--posicao", required=True)
    p_analise.add_argument("--profundidade", default=PROFUNDIDADE_PADRAO, help=AJUDA_PROFUNDIDADE)
    p_analise.add_argument("--avaliacao", choices=FUNCOES, default="posicional")

    p_replay = sub.add_parser("replay", help="reproduz um trace JSON salvo, sem rodar a busca")
    p_replay.add_argument("arquivo")

    for p in (p_partida, p_analise, p_replay):
        p.add_argument("--gravar", help="salva os eventos exibidos num trace JSON ao sair")
        p.add_argument("--quadros", type=int, help=argparse.SUPPRESS)  # testes: sai depois de N quadros
    args = parser.parse_args(argv)

    if args.modo != "replay":
        args.profundidade = pedir_profundidade(args.profundidade, parser, entrada)
    if args.modo == "jogar":
        return jogar(args)
    if args.modo == "replay":
        linha = LinhaDoTempo(carregar_trace(args.arquivo))
        return executar("replay", linha, quadros=args.quadros, gravar_em=args.gravar)

    fila: queue.Queue = queue.Queue()
    if args.modo == "partida":
        pos = carregar(args.posicao) if args.posicao else None
        parar = threading.Event()
        produtor = threading.Thread(
            target=produzir_partida,
            args=(fila, args.profundidade, args.avaliacao, pos, args.semente, args.max_lances, parar),
            daemon=True,
        )
        produtor.start()
        try:
            return executar("partida", LinhaDoTempo(), fila, quadros=args.quadros, gravar_em=args.gravar)
        finally:
            parar.set()
    produtor = threading.Thread(
        target=produzir_analise, args=(fila, carregar(args.posicao), args.profundidade, args.avaliacao), daemon=True
    )
    produtor.start()
    return executar("analise", LinhaDoTempo(), fila, pausado=True, ir_ao_fim=True,
                    quadros=args.quadros, gravar_em=args.gravar)


if __name__ == "__main__":
    main(sys.argv[1:])
