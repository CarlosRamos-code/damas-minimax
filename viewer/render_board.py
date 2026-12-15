"""Tabuleiro, peças e setas (pygame)."""

from __future__ import annotations

import math

import pygame

from damas.board import CASAS, VAZIO, casa_para_linha_coluna, linha_coluna_para_casa
from damas.rules import Lance
from damas.search import EXATO, LIMITE_SUPERIOR, PODADO

TAMANHO_CASA = 76
MARGEM = 28
LADO_TABULEIRO = 8 * TAMANHO_CASA

COR_CLARA = (238, 225, 196)
COR_ESCURA = (120, 86, 60)
COR_BRANCA = (246, 244, 238)
COR_PRETA = (34, 34, 38)
COR_BORDA_PECA = (90, 90, 90)
COR_DAMA = (214, 170, 40)
COR_MELHOR = (46, 160, 67)
COR_OUTRO = (150, 150, 150)
COR_EXTERNO = (52, 120, 220)  # lance externo (ex.: LLM, Etapa 21)
COR_CAPTURADA = (210, 50, 50)
COR_PV = (230, 140, 30)
COR_COORD = (90, 90, 90)


def centro_da_casa(casa: int, invertido: bool = False) -> tuple[int, int]:
    """Coordenada de pixel do centro da casa (brancas embaixo, coluna a à esquerda).
    `invertido` gira o tabuleiro: pretas embaixo."""
    linha, coluna = casa_para_linha_coluna(casa)
    if invertido:
        linha, coluna = 7 - linha, 7 - coluna
    x = MARGEM + coluna * TAMANHO_CASA + TAMANHO_CASA // 2
    y = MARGEM + (7 - linha) * TAMANHO_CASA + TAMANHO_CASA // 2
    return x, y


def casa_no_pixel(x: float, y: float, invertido: bool = False) -> int | None:
    """Casa escura sob o ponto da tela; None fora do tabuleiro ou numa casa clara."""
    coluna, linha = int((x - MARGEM) // TAMANHO_CASA), 7 - int((y - MARGEM) // TAMANHO_CASA)
    if not (0 <= linha < 8 and 0 <= coluna < 8):
        return None
    if invertido:
        linha, coluna = 7 - linha, 7 - coluna
    return linha_coluna_para_casa(linha, coluna)


def interpolar(caminho: tuple[int, ...], t: float, invertido: bool = False) -> tuple[float, float]:
    """Ponto ao longo do caminho de um lance; t de 0 (origem) a 1 (destino)."""
    pontos = [centro_da_casa(c, invertido) for c in caminho]
    if len(pontos) == 1 or t <= 0:
        return pontos[0]
    if t >= 1:
        return pontos[-1]
    trecho = t * (len(pontos) - 1)
    i = int(trecho)
    f = trecho - i
    (x0, y0), (x1, y1) = pontos[i], pontos[i + 1]
    return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f


def desenhar_tabuleiro(tela, fonte_pequena, invertido: bool = False) -> None:
    for linha in range(8):
        for coluna in range(8):
            cor = COR_ESCURA if (linha + coluna) % 2 == 0 else COR_CLARA
            ret = pygame.Rect(MARGEM + coluna * TAMANHO_CASA, MARGEM + (7 - linha) * TAMANHO_CASA,
                              TAMANHO_CASA, TAMANHO_CASA)
            pygame.draw.rect(tela, cor, ret)
    for i, letra in enumerate("hgfedcba" if invertido else "abcdefgh"):
        img = fonte_pequena.render(letra, True, COR_COORD)
        tela.blit(img, (MARGEM + i * TAMANHO_CASA + TAMANHO_CASA // 2 - img.get_width() // 2,
                        MARGEM + LADO_TABULEIRO + 4))
    for i in range(8):
        img = fonte_pequena.render(str(8 - i if invertido else i + 1), True, COR_COORD)
        tela.blit(img, (MARGEM - 16, MARGEM + (7 - i) * TAMANHO_CASA + TAMANHO_CASA // 2 - img.get_height() // 2))


def desenhar_peca(tela, peca: int, centro) -> None:
    raio = TAMANHO_CASA // 2 - 8
    cor = COR_BRANCA if peca > 0 else COR_PRETA
    x, y = int(centro[0]), int(centro[1])
    pygame.draw.circle(tela, COR_BORDA_PECA, (x, y + 3), raio)
    pygame.draw.circle(tela, cor, (x, y), raio)
    pygame.draw.circle(tela, COR_BORDA_PECA, (x, y), raio, 2)
    if abs(peca) == 2:  # dama: anel dourado e centro marcado
        pygame.draw.circle(tela, COR_DAMA, (x, y), raio - 8, 4)
        pygame.draw.circle(tela, COR_DAMA, (x, y), 6)


def desenhar_pecas(tela, pos, esconder: set[int] = frozenset(), invertido: bool = False) -> None:
    for casa in CASAS:
        peca = pos.casas[casa]
        if peca != VAZIO and casa not in esconder:
            desenhar_peca(tela, peca, centro_da_casa(casa, invertido))


def destacar_capturadas(tela, casas, invertido: bool = False) -> None:
    for casa in casas:
        pygame.draw.circle(tela, COR_CAPTURADA, centro_da_casa(casa, invertido), TAMANHO_CASA // 2 - 3, 4)


def _segmento_tracejado(tela, cor, a, b, largura, traco=10, vao=8) -> None:
    distancia = math.dist(a, b)
    if distancia == 0:
        return
    passos = int(distancia // (traco + vao)) + 1
    for i in range(passos):
        ini = i * (traco + vao) / distancia
        fim = min(1.0, (i * (traco + vao) + traco) / distancia)
        p0 = (a[0] + (b[0] - a[0]) * ini, a[1] + (b[1] - a[1]) * ini)
        p1 = (a[0] + (b[0] - a[0]) * fim, a[1] + (b[1] - a[1]) * fim)
        pygame.draw.line(tela, cor, p0, p1, largura)


def desenhar_seta(tela, lance: Lance, cor, largura: int, tracejada: bool = False, invertido: bool = False) -> None:
    """Seta que sai da peça e passa por todas as casas de pouso (capturas múltiplas têm quebras)."""
    pontos = [centro_da_casa(c, invertido) for c in lance.caminho]
    for a, b in zip(pontos, pontos[1:]):
        if tracejada:
            _segmento_tracejado(tela, cor, a, b, largura)
        else:
            pygame.draw.line(tela, cor, a, b, largura)
    (x0, y0), (x1, y1) = pontos[-2], pontos[-1]
    angulo = math.atan2(y1 - y0, x1 - x0)
    tamanho = 10 + largura * 2
    ponta = [
        (x1, y1),
        (x1 - tamanho * math.cos(angulo - 0.45), y1 - tamanho * math.sin(angulo - 0.45)),
        (x1 - tamanho * math.cos(angulo + 0.45), y1 - tamanho * math.sin(angulo + 0.45)),
    ]
    pygame.draw.polygon(tela, cor, ponta)


def etiqueta(valor: float | None, bound: str) -> str:
    if bound == PODADO:
        return "cut"
    if valor is None:
        return ""
    if abs(valor) > 500:
        texto = "vence" if valor > 0 else "perde"
    else:
        texto = f"{valor:+.2f}"
    return f"≤ {texto}" if bound == LIMITE_SUPERIOR else texto


def desenhar_etiqueta(tela, fonte, lance: Lance, texto: str, cor, invertido: bool = False) -> None:
    if not texto:
        return
    (x0, y0), (x1, y1) = (centro_da_casa(c, invertido) for c in lance.caminho[-2:])
    x, y = (x0 + 2 * x1) / 3, (y0 + 2 * y1) / 3
    img = fonte.render(texto, True, (255, 255, 255))
    caixa = img.get_rect(center=(int(x), int(y)))
    pygame.draw.rect(tela, cor, caixa.inflate(8, 4), border_radius=4)
    tela.blit(img, caixa)


def desenhar_candidatos(tela, fonte, candidatos, melhor: Lance | None, lance_externo: Lance | None = None,
                        invertido: bool = False) -> None:
    """Setas de todos os lances candidatos: melhor em verde e mais grossa; outros em cinza;
    podados em cinza tracejado; lance externo (se houver) em azul."""
    for c in candidatos:
        if c.lance == melhor:
            continue
        desenhar_seta(tela, c.lance, COR_OUTRO, 4, c.bound == PODADO, invertido)
        desenhar_etiqueta(tela, fonte, c.lance, etiqueta(c.valor, c.bound), COR_OUTRO, invertido)
    if lance_externo is not None:
        desenhar_seta(tela, lance_externo, COR_EXTERNO, 6, invertido=invertido)
    for c in candidatos:
        if c.lance == melhor:
            destacar_capturadas(tela, c.lance.capturadas, invertido)
            desenhar_seta(tela, c.lance, COR_MELHOR, 8, invertido=invertido)
            desenhar_etiqueta(tela, fonte, c.lance, etiqueta(c.valor, c.bound), COR_MELHOR, invertido)


def desenhar_pv(tela, fonte, pv) -> None:
    """Principal variation como setas numeradas (1, 2, 3...)."""
    for i, lance in enumerate(pv, 1):
        desenhar_seta(tela, lance, COR_PV, 4)
        x, y = centro_da_casa(lance.origem)
        img = fonte.render(str(i), True, (255, 255, 255))
        pygame.draw.circle(tela, COR_PV, (x, y - TAMANHO_CASA // 3), 11)
        tela.blit(img, img.get_rect(center=(x, y - TAMANHO_CASA // 3)))
