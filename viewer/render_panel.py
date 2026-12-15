"""Painel lateral: lance, valor, métricas, explicação, componentes e principal variation."""

from __future__ import annotations

import pygame

from damas.board import BRANCAS
from damas.explain import NOMES_COMPONENTES
from damas.rules import CAPTURA_OBRIGATORIA, LEI_DA_MAIORIA, UNICO_LANCE
from damas.search import formatar_valor

LARGURA_PAINEL = 460
COR_FUNDO = (250, 248, 244)
COR_TEXTO = (30, 30, 30)
COR_SUAVE = (110, 110, 110)
COR_TITULO = (60, 60, 60)
COR_REGRA = (196, 120, 20)
COR_FIM = (40, 120, 60)

NOMES_REGRA = {
    LEI_DA_MAIORIA: "LEI DA MAIORIA",
    CAPTURA_OBRIGATORIA: "CAPTURA OBRIGATÓRIA",
    UNICO_LANCE: "ÚNICO LANCE LEGAL",
}


def quebrar_linhas(fonte, texto: str, largura: int) -> list[str]:
    linhas, atual = [], ""
    for palavra in texto.split():
        tentativa = f"{atual} {palavra}".strip()
        if fonte.size(tentativa)[0] <= largura:
            atual = tentativa
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


class Painel:
    def __init__(self, x: int, altura: int, fontes: dict) -> None:
        self.x = x
        self.altura = altura
        self.f = fontes
        self.y = 0

    def _texto(self, texto, fonte="normal", cor=COR_TEXTO, recuo=0):
        img = self.f[fonte].render(texto, True, cor)
        self.tela.blit(img, (self.x + 16 + recuo, self.y))
        self.y += img.get_height() + 3

    def _paragrafo(self, texto, fonte="normal", cor=COR_TEXTO):
        for linha in quebrar_linhas(self.f[fonte], texto, LARGURA_PAINEL - 32):
            self._texto(linha, fonte, cor)

    def _titulo(self, texto):
        self.y += 8
        self._texto(texto, "negrito", COR_TITULO)

    def metricas(self, m: dict, titulo: bool = True) -> None:
        if m:
            expandidos = m.get("nos_expandidos", 0)
            cortes = m.get("cortes", 0)
            pct = 100 * cortes / expandidos if expandidos else 0
            if titulo:
                self._titulo("Métricas")
            self._texto(f"depth {m.get('profundidade', '')} · nodes expanded {expandidos}", "pequena")
            self._texto(f"cutoffs {cortes} ({pct:.0f}% dos nós expandidos) · tempo {m.get('tempo', 0):.2f} s", "pequena")

    def desenhar(self, tela, estado, pausado: bool, velocidade: float, modo: str, mostrar_pv: bool) -> None:
        self.tela = tela
        self.y = 14
        pygame.draw.rect(tela, COR_FUNDO, (self.x, 0, LARGURA_PAINEL, self.altura))
        if estado.pos is None:
            self._texto("Aguardando eventos…", cor=COR_SUAVE)
            return
        lado = "brancas" if estado.pos.lado == BRANCAS else "pretas"
        self._texto(f"Modo {modo} · vez das {lado}", "pequena", COR_SUAVE)

        if estado.fim:
            self._texto(f"Fim de partida: {estado.fim['vencedor']} ({estado.fim['motivo']})", "negrito", COR_FIM)

        if estado.melhor is not None:
            self._texto(f"Melhor lance: {estado.melhor.notacao()}", "grande")
            self._texto(f"Valor: {formatar_valor(estado.valor)}  (para quem joga)")
        elif not estado.busca_concluida:
            self._texto("Buscando…", "grande", COR_SUAVE)

        self.metricas(estado.metricas)

        e = estado.explicacao
        if e is not None and e.lance:
            if e.motivo_regra:
                self.y += 6
                regra = self.f["negrito"].render(NOMES_REGRA[e.motivo_regra], True, (255, 255, 255))
                caixa = regra.get_rect(topleft=(self.x + 16, self.y)).inflate(12, 6)
                pygame.draw.rect(tela, COR_REGRA, caixa, border_radius=4)
                tela.blit(regra, (self.x + 22, self.y))
                self.y += caixa.height + 2
            self._titulo(f"Por que {e.lance}")
            self._paragrafo(e.frase)
            if e.eventos:
                self._paragrafo("Na variante: " + "; ".join(e.eventos) + ".", "pequena", COR_SUAVE)
            if e.segundo_lance and e.tabela:
                self._titulo("Componentes")
                self._tabela(e)
            if e.pv:
                self._titulo("Principal variation")
                self._paragrafo(" ".join(e.pv), "pequena")

        self.y = self.altura - 62
        estado_txt = "PAUSADO" if pausado else f"velocidade {velocidade:g} eventos/s"
        self._texto(estado_txt, "pequena", COR_SUAVE)
        self._texto("Espaço pausa · ←/→ evento · +/− velocidade", "pequena", COR_SUAVE)
        self._texto("P principal variation · S salva o frame · Esc sai", "pequena", COR_SUAVE)

    def _tabela(self, e) -> None:
        colunas = [16, 150, 250, 350]
        cabecalho = ["", e.lance, e.segundo_lance, "diferença"]
        for c, texto in zip(colunas, cabecalho):
            self.tela.blit(self.f["pequena"].render(texto, True, COR_SUAVE), (self.x + c, self.y))
        self.y += 20
        for l in e.tabela:
            valores = [
                NOMES_COMPONENTES[l.componente],
                f"{l.melhor:+.2f}",
                "" if l.segundo is None else f"{l.segundo:+.2f}",
                "" if l.diferenca_ponderada is None else f"{l.diferenca_ponderada:+.2f}",
            ]
            for c, texto in zip(colunas, valores):
                self.tela.blit(self.f["pequena"].render(texto, True, COR_TEXTO), (self.x + c, self.y))
            self.y += 19
