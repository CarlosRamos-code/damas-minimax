"""Teclado: pausar, avançar/voltar evento, velocidade, principal variation, salvar frame e sair."""

from __future__ import annotations

from dataclasses import dataclass

import pygame

VELOCIDADES = (0.5, 1, 2, 4, 8, 16, 32, 64)


@dataclass
class Controles:
    pausado: bool = False
    velocidade: float = 8  # eventos por segundo
    mostrar_pv: bool = False
    sair: bool = False
    salvar_frame: bool = False
    passo: int = 0  # −1 volta um evento, +1 avança um evento

    def tratar(self, evento) -> None:
        if evento.type == pygame.QUIT:
            self.sair = True
        if evento.type != pygame.KEYDOWN:
            return
        tecla = evento.key
        if tecla == pygame.K_ESCAPE:
            self.sair = True
        elif tecla == pygame.K_SPACE:
            self.pausado = not self.pausado
        elif tecla == pygame.K_RIGHT:
            self.pausado = True
            self.passo = 1
        elif tecla == pygame.K_LEFT:
            self.pausado = True
            self.passo = -1
        elif tecla in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
            self.velocidade = _proxima(self.velocidade, +1)
        elif tecla in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.velocidade = _proxima(self.velocidade, -1)
        elif tecla == pygame.K_p:
            self.mostrar_pv = not self.mostrar_pv
        elif tecla == pygame.K_s:
            self.salvar_frame = True


def _proxima(atual: float, direcao: int) -> float:
    i = min(range(len(VELOCIDADES)), key=lambda k: abs(VELOCIDADES[k] - atual))
    return VELOCIDADES[max(0, min(len(VELOCIDADES) - 1, i + direcao))]
