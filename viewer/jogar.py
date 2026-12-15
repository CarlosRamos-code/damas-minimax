"""Tela do modo jogar: humano × agente, com clique ou arraste das peças."""

from __future__ import annotations

import re
import time

import pygame

from damas.board import BRANCAS, PRETAS
from damas.game import EMPATE
from damas.limites import PROFUNDIDADE_MAXIMA, PROFUNDIDADE_MINIMA, ler_profundidade
from damas.search import formatar_valor
from viewer.jogo import Jogo
from viewer.render_board import (
    COR_CAPTURADA,
    COR_MELHOR,
    LADO_TABULEIRO,
    MARGEM,
    TAMANHO_CASA,
    casa_no_pixel,
    centro_da_casa,
    desenhar_candidatos,
    desenhar_peca,
    desenhar_pecas,
    desenhar_tabuleiro,
    destacar_capturadas,
    interpolar,
)
from viewer.render_panel import (
    COR_FIM,
    COR_FUNDO,
    COR_REGRA,
    COR_SUAVE,
    COR_TEXTO,
    COR_TITULO,
    LARGURA_PAINEL,
    Painel,
    quebrar_linhas,
)

NIVEIS = ((2, "Fácil"), (4, "Médio"), (6, "Difícil"), (8, "Expert"))
# Percentuais do torneio (analysis/analise_resultados.ipynb). A profundidade 8 não jogou o torneio.
DICAS_NIVEL = {
    2: ("Pensa 2 jogadas à frente: o lance dele e a sua resposta.",
        "Cai em armadilhas de 3 ou mais jogadas. Responde na hora."),
    4: ("Pensa 4 jogadas à frente: dois lances de cada lado.",
        "Vê trocas e armadilhas curtas. No torneio, venceu 87% das partidas contra o Fácil."),
    6: ("Pensa 6 jogadas à frente: três lances de cada lado.",
        "Monta combinações e pune descuidos. No torneio, venceu 72% das partidas contra o Médio."),
    8: ("Pensa até 8 jogadas à frente: quatro lances de cada lado.",
        "É o que enxerga mais longe e o mais demorado, com até 5 segundos por lance. Não jogou o torneio."),
}
NOMES_COR = {BRANCAS: "brancas", PRETAS: "pretas"}
NOMES_MOTIVO = {
    "sem_pecas": "acabaram as peças",
    "sem_lances": "não há lances legais",
    "15_lances_so_de_damas": "15 lances de cada lado só com damas",
    "tripla_repeticao": "a mesma posição se repetiu três vezes",
}
COR_ULTIMO = (246, 200, 80)
COR_BOTAO = (232, 226, 214)
COR_BOTAO_SOBRE = (218, 209, 192)
SEGUNDOS_POR_SALTO = 0.28
PAUSA_DO_AGENTE = 0.35  # o agente não responde no mesmo instante, para dar tempo de ver o próprio lance
# Com as setas ou a análise ligadas, o pensamento é mostrado devagar o bastante para ser acompanhado.
SEGUNDOS_PENSANDO = 1.2  # dividido entre as profundidades
SEGUNDOS_NO_MELHOR = 0.9  # o lance escolhido, antes de a peça andar


def do_ponto_de_vista_do_jogador(texto: str) -> str:
    """A explicação trata quem move por "você". Aqui quem move é o agente, e "você" é o jogador."""
    return re.sub(r"você|o adversário", lambda m: "o agente" if m.group() == "você" else "você", texto)


class TelaDeJogo:
    """Liga os eventos do mouse e do teclado ao Jogo e desenha a tela."""

    def __init__(self, jogo: Jogo, fontes: dict, altura: int) -> None:
        self.jogo = jogo
        self.f = fontes
        self.altura = altura
        self.x = LADO_TABULEIRO + 2 * MARGEM
        self.sair = False
        self.arrastando = False
        self.mouse = (0, 0)
        self.animacao = None  # (lance, posição antes, instante de início)
        self.vez_do_agente_desde = None
        self.mostrar_setas = True
        self.mostrar_analise = True
        self.etapa = 0  # qual estado do pensamento do agente está na tela
        self.etapa_desde = 0.0
        self.painel = Painel(self.x, altura, fontes)
        self.digitando: str | None = None  # texto do campo de profundidade; None = campo fechado
        self.erro_profundidade = ""
        self._montar_botoes()

    @property
    def invertido(self) -> bool:
        return self.jogo.cor == PRETAS

    # ------------------------------------------------------------ botões

    def _montar_botoes(self) -> None:
        x, largura, vao = self.x + 16, LARGURA_PAINEL - 32, 8
        y = self.altura - 170
        l4 = (largura - 3 * vao) // 4
        self.botoes = [(pygame.Rect(x + i * (l4 + vao), y, l4, 34), nome, ("nivel", prof))
                       for i, (prof, nome) in enumerate(NIVEIS)]
        self.campo = pygame.Rect(x + largura - 64, y - 34, 64, 26)
        l2, l3 = (largura - vao) // 2, (largura - 2 * vao) // 3
        self.botoes += [
            (pygame.Rect(x, y + 44, l2, 34), "Setas do agente", ("setas", None)),
            (pygame.Rect(x + l2 + vao, y + 44, l2, 34), "Análise do agente", ("analise", None)),
            (pygame.Rect(x, y + 88, l3, 36), "Nova partida", ("nova", None)),
            (pygame.Rect(x + l3 + vao, y + 88, l3, 36), "Trocar de cor", ("trocar", None)),
            (pygame.Rect(x + 2 * (l3 + vao), y + 88, l3, 36), "Desfazer", ("desfazer", None)),
        ]

    def _abrir_campo(self) -> None:
        self.digitando, self.erro_profundidade = "", ""

    def _fechar_campo(self) -> None:
        self.digitando, self.erro_profundidade = None, ""

    def _digitar(self, evento) -> None:
        """Teclado enquanto o campo de profundidade está aberto (os atalhos ficam desligados)."""
        if evento.key == pygame.K_ESCAPE:
            self._fechar_campo()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            try:
                self.jogo.profundidade = ler_profundidade(self.digitando)
            except ValueError as erro:
                self.digitando, self.erro_profundidade = "", str(erro)  # campo limpo, para tentar de novo
            else:
                self._fechar_campo()
        elif evento.key == pygame.K_BACKSPACE:
            self.digitando = self.digitando[:-1]
        elif evento.unicode and evento.unicode.isprintable() and len(self.digitando) < 5:
            # Qualquer caractere entra: é a conferência que explica o que está errado.
            self.digitando += evento.unicode

    def _acionar(self, acao) -> None:
        nome, valor = acao
        self._fechar_campo()
        if nome == "nivel":
            self.jogo.profundidade = valor  # vale a partir do próximo lance do agente
            return
        if nome == "setas":
            self.mostrar_setas = not self.mostrar_setas
            return
        if nome == "analise":
            self.mostrar_analise = not self.mostrar_analise
            return
        if nome == "desfazer":
            if not self.jogo.desfazer():
                return
        else:
            self.jogo.nova(-self.jogo.cor if nome == "trocar" else None)
        self.arrastando = False
        self.animacao = None
        self.vez_do_agente_desde = None

    # ------------------------------------------------------------ eventos

    def tratar(self, evento) -> None:
        if evento.type == pygame.QUIT:
            self.sair = True
        elif evento.type == pygame.KEYDOWN and self.digitando is not None:
            self._digitar(evento)
        elif evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                self.sair = True
            elif evento.key == pygame.K_n:
                self._acionar(("nova", None))
            elif evento.key in (pygame.K_u, pygame.K_BACKSPACE):
                self._acionar(("desfazer", None))
            elif evento.key == pygame.K_s:
                self._acionar(("setas", None))
            elif evento.key == pygame.K_a:
                self._acionar(("analise", None))
        elif evento.type == pygame.MOUSEMOTION:
            self.mouse = evento.pos
        elif evento.type == pygame.MOUSEBUTTONDOWN:
            self.mouse = evento.pos
            if evento.button == 3:
                self.arrastando = False
                self.jogo.cancelar()
            elif evento.button == 1:
                self._apertar(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            self.mouse = evento.pos
            self._soltar(evento.pos)

    def _apertar(self, ponto) -> None:
        if self.campo.collidepoint(ponto):
            self._abrir_campo()
            return
        for ret, _, acao in self.botoes:
            if ret.collidepoint(ponto):
                self._acionar(acao)
                return
        self._fechar_campo()
        jogo = self.jogo
        if self.animacao is not None or not jogo.vez_do_humano:
            return
        casa = casa_no_pixel(*ponto, self.invertido)
        if jogo.trajeto and casa == jogo.trajeto[-1]:
            self.arrastando = True
        elif len(jogo.trajeto) > 1 or casa in jogo.proximas_casas() | jogo.destinos_finais():
            self._mover(casa, animar=True)
        elif jogo.selecionar(casa):
            self.arrastando = True
        elif not jogo.mensagem:
            if jogo.trajeto and casa is not None:
                jogo.mover_para(casa)  # só para explicar por que o lance não vale
            else:
                jogo.cancelar()

    def _soltar(self, ponto) -> None:
        if not self.arrastando:
            return
        self.arrastando = False
        casa = casa_no_pixel(*ponto, self.invertido)
        if self.jogo.trajeto and casa is not None and casa != self.jogo.trajeto[-1]:
            self._mover(casa, animar=False)  # a peça já está debaixo do mouse

    def _mover(self, casa, animar: bool) -> None:
        feito = len(self.jogo.trajeto)
        lance = self.jogo.mover_para(casa)
        if lance is not None:
            self._jogar(lance, animar, inicio=feito - 1)

    def _jogar(self, lance, animar: bool, inicio: int = 0) -> None:
        antes = self.jogo.partida.pos.copia()
        self.jogo.jogar(lance)
        # Só falta animar o trecho que a peça ainda não percorreu.
        self.animacao = (lance, antes, lance.caminho[inicio:], time.monotonic()) if animar else None
        self.vez_do_agente_desde = None

    # ------------------------------------------------------------ passo e desenho

    def atualizar(self) -> None:
        agora = time.monotonic()
        if self.animacao is not None:
            if agora - self.animacao[3] >= SEGUNDOS_POR_SALTO * (len(self.animacao[2]) - 1):
                self.animacao = None
            return
        jogo = self.jogo
        if jogo.partida.terminada or jogo.vez_do_humano:
            return
        if self.vez_do_agente_desde is None:
            self.vez_do_agente_desde = agora
            self.etapa, self.etapa_desde = 0, agora
            jogo.pedir_lance()
        lance = jogo.resposta()
        if not (self.mostrar_setas or self.mostrar_analise):
            self.etapa = max(0, len(jogo.pensamento) - 1)
            if lance is not None and agora - self.vez_do_agente_desde >= PAUSA_DO_AGENTE:
                self._jogar(lance, animar=True)
            return
        na_tela = agora - self.etapa_desde
        if self.etapa < len(jogo.pensamento) - 1:
            if na_tela >= SEGUNDOS_PENSANDO / jogo.profundidade:
                self.etapa, self.etapa_desde = self.etapa + 1, agora
        elif lance is not None and na_tela >= SEGUNDOS_NO_MELHOR:
            self._jogar(lance, animar=True)

    @property
    def pensamento_na_tela(self):
        """Estado da busca do agente a mostrar: avança uma profundidade por vez; depois fica o último."""
        pensamento = self.jogo.pensamento
        return pensamento[min(self.etapa, len(pensamento) - 1)] if pensamento else None

    def _realcar(self, tela, casa, cor, alfa) -> None:
        camada = pygame.Surface((TAMANHO_CASA, TAMANHO_CASA), pygame.SRCALPHA)
        camada.fill((*cor, alfa))
        x, y = centro_da_casa(casa, self.invertido)
        tela.blit(camada, (x - TAMANHO_CASA // 2, y - TAMANHO_CASA // 2))

    def desenhar(self, tela) -> None:
        tela.fill((255, 255, 255))
        inv, jogo = self.invertido, self.jogo
        desenhar_tabuleiro(tela, self.f["pequena"], inv)
        if jogo.ultimo_lance is not None:
            for casa in {jogo.ultimo_lance.origem, jogo.ultimo_lance.destino}:
                self._realcar(tela, casa, COR_ULTIMO, 90)
        if self.animacao is not None:
            lance, antes, trecho, inicio = self.animacao
            t = (time.monotonic() - inicio) / (SEGUNDOS_POR_SALTO * (len(trecho) - 1))
            desenhar_pecas(tela, antes, esconder={lance.origem}, invertido=inv)  # golpe turco: capturadas ainda lá
            desenhar_peca(tela, antes.casas[lance.origem], interpolar(trecho, t, inv))
        else:
            self._desenhar_pecas_e_marcas(tela)
            estado = self.pensamento_na_tela
            if self.mostrar_setas and estado is not None and not jogo.vez_do_humano and not jogo.partida.terminada:
                desenhar_candidatos(tela, self.f["seta"], estado.candidatos, estado.melhor, invertido=inv)
        if jogo.partida.terminada and self.animacao is None:
            self._faixa_de_fim(tela)
        self._painel(tela)

    def _desenhar_pecas_e_marcas(self, tela) -> None:
        jogo, inv = self.jogo, self.invertido
        pos, trajeto = jogo.partida.pos, jogo.trajeto
        if not trajeto:
            desenhar_pecas(tela, pos, invertido=inv)
            if jogo.vez_do_humano and jogo.partida.legais[0].capturadas:
                for casa in jogo.origens():  # captura obrigatória: mostra quem pode capturar
                    pygame.draw.circle(tela, COR_MELHOR, centro_da_casa(casa, inv), TAMANHO_CASA // 2 - 4, 4)
            return
        self._realcar(tela, trajeto[-1], COR_MELHOR, 110)
        desenhar_pecas(tela, pos, esconder={trajeto[0]}, invertido=inv)
        destacar_capturadas(tela, jogo.capturadas_no_trajeto(), inv)
        proximas = jogo.proximas_casas()
        for casa in proximas | jogo.destinos_finais():
            pygame.draw.circle(tela, COR_MELHOR, centro_da_casa(casa, inv), 13 if casa in proximas else 8)
        onde = self.mouse if self.arrastando else centro_da_casa(trajeto[-1], inv)
        desenhar_peca(tela, pos.casas[trajeto[0]], onde)

    def _texto_do_fim(self) -> tuple[str, str]:
        partida = self.jogo.partida
        if partida.vencedor == EMPATE:
            titulo = "Empate"
        else:
            titulo = "Você venceu!" if partida.vencedor == self.jogo.cor else "O agente venceu"
        return titulo, NOMES_MOTIVO.get(partida.motivo, partida.motivo)

    def _faixa_de_fim(self, tela) -> None:
        faixa = pygame.Surface((LADO_TABULEIRO, 96), pygame.SRCALPHA)
        faixa.fill((20, 20, 24, 215))
        titulo, motivo = self._texto_do_fim()
        for texto, fonte, y in ((titulo, "grande", 34), (motivo, "normal", 66)):
            img = self.f[fonte].render(texto, True, (255, 255, 255))
            faixa.blit(img, img.get_rect(center=(LADO_TABULEIRO // 2, y)))
        tela.blit(faixa, (MARGEM, MARGEM + LADO_TABULEIRO // 2 - 48))

    def _secao_do_jogador(self, tela, topo) -> int:
        """Seção "Sua vez": o que o jogador pode fazer e quantas peças restam. Devolve onde ela termina."""
        jogo, partida = self.jogo, self.jogo.partida
        ativo = jogo.vez_do_humano
        if partida.terminada:
            aviso, cor = NOMES_MOTIVO.get(partida.motivo, partida.motivo).capitalize() + ".", COR_FIM
        elif not ativo:
            aviso, cor = "Espere o agente jogar.", COR_SUAVE
        elif jogo.mensagem:
            # No meio de uma captura a mensagem orienta; fora dela, avisa de um lance recusado.
            aviso, cor = jogo.mensagem, COR_REGRA if len(jogo.trajeto) > 1 else COR_CAPTURADA
        elif partida.legais[0].capturadas:
            aviso, cor = "Captura obrigatória: use uma das peças marcadas.", COR_REGRA
        else:
            aviso, cor = "Arraste uma peça, ou clique nela e depois no destino.", COR_SUAVE

        contagem = []
        for lado in (jogo.cor, -jogo.cor):
            pecas = [p for p in partida.pos.casas if p * lado > 0]
            damas = sum(abs(p) == 2 for p in pecas)
            extra = f" ({damas} dama{'s' if damas > 1 else ''})" if damas else ""
            contagem.append(f"{'você' if lado == jogo.cor else 'agente'} {len(pecas)}{extra}")
        linhas = [(l, cor) for l in quebrar_linhas(self.f["pequena"], aviso, LARGURA_PAINEL - 32)]
        linhas.append(("Peças: " + " · ".join(contagem), COR_TEXTO))

        passo = self.f["pequena"].get_height() + 3
        fim = topo + 36 + passo * len(linhas) + 5
        self._bloco(tela, topo, fim, ativo)
        titulo = self._texto_do_fim()[0] if partida.terminada else "Sua vez"
        self._titulo_da_secao(tela, topo + 5, titulo, f"você joga com as {NOMES_COR[jogo.cor]}",
                              ativo or partida.terminada)
        for n, (linha, cor_linha) in enumerate(linhas):
            tela.blit(self.f["pequena"].render(linha, True, cor_linha), (self.x + 16, topo + 36 + n * passo))
        return fim

    def _secao_do_agente(self, tela, topo, fim) -> None:
        """Seção "Ação do agente": o que ele está pensando ou por que fez o último lance."""
        jogo = self.jogo
        pensando = not jogo.partida.terminada and not jogo.vez_do_humano
        # Enquanto a peça do jogador ainda anda, o pensamento guardado é o do lance anterior.
        estado = None if pensando and self.vez_do_agente_desde is None else self.pensamento_na_tela
        if pensando:
            situacao = "pensando…"
        elif jogo.lance_do_agente is not None:
            situacao = f"jogou {jogo.lance_do_agente.notacao()}"
        else:
            situacao = ""
        self._bloco(tela, topo, fim, pensando)
        self._titulo_da_secao(tela, topo + 5, "Ação do agente", situacao, pensando)
        if not situacao:
            vazio = "O agente ainda não jogou. A análise dele aparece aqui."
            tela.blit(self.f["pequena"].render(vazio, True, COR_SUAVE), (self.x + 16, topo + 36))
        elif self.mostrar_analise and estado is not None:
            self._analise(tela, estado, topo + 34, fim - 4)

    def _bloco(self, tela, y0, y1, ativo: bool) -> None:
        """Fundo de uma seção do painel, com uma faixa verde quando é a vez dela."""
        ret = pygame.Rect(self.x + 6, y0, LARGURA_PAINEL - 12, y1 - y0)
        pygame.draw.rect(tela, (255, 255, 255), ret, border_radius=8)
        pygame.draw.rect(tela, COR_BOTAO_SOBRE, ret, 1, border_radius=8)
        pygame.draw.rect(tela, COR_MELHOR if ativo else COR_BOTAO_SOBRE, (ret.x, ret.y, 4, ret.height),
                         border_top_left_radius=8, border_bottom_left_radius=8)

    def _titulo_da_secao(self, tela, y, titulo, situacao, ativo: bool) -> None:
        """Título à esquerda e, à direita, o que está acontecendo na seção."""
        img = self.f["grande"].render(titulo, True, COR_TEXTO if ativo else COR_SUAVE)
        tela.blit(img, (self.x + 16, y))
        info = self.f["normal"].render(situacao, True, COR_SUAVE)
        tela.blit(info, info.get_rect(midright=(self.x + LARGURA_PAINEL - 18, y + img.get_height() // 2 + 1)))

    def _painel(self, tela) -> None:
        jogo = self.jogo
        pygame.draw.rect(tela, COR_FUNDO, (self.x, 0, LARGURA_PAINEL, self.altura))
        fim_da_vez = self._secao_do_jogador(tela, 6)
        self._secao_do_agente(tela, fim_da_vez + 8, self.campo.y - 8)

        nivel_y = self.botoes[0][0].y
        tela.blit(self.f["negrito"].render("Nível do agente", True, COR_TITULO), (self.x + 16, nivel_y - 26))
        dica = None
        self._campo_de_profundidade(tela)
        for ret, nome, acao in self.botoes:
            alternador = {"setas": self.mostrar_setas, "analise": self.mostrar_analise}.get(acao[0])
            ativo = alternador if alternador is not None else acao == ("nivel", jogo.profundidade)
            desligado = acao[0] == "desfazer" and not jogo.pode_desfazer()
            sobre = ret.collidepoint(self.mouse) and not self.arrastando
            cor = COR_MELHOR if ativo else COR_BOTAO_SOBRE if sobre and not desligado else COR_BOTAO
            pygame.draw.rect(tela, cor, ret, border_radius=6)
            if alternador is not None:
                nome = f"{nome}: {'sim' if alternador else 'não'}"
            tinta = (255, 255, 255) if ativo else COR_SUAVE if desligado else COR_TEXTO
            img = self.f["normal"].render(nome, True, tinta)
            tela.blit(img, img.get_rect(center=ret.center))
            if sobre and acao[0] == "nivel":
                dica = (nome, DICAS_NIVEL.get(acao[1]))
        ajuda = self.f["pequena"].render("S setas · A análise · N nova · U desfazer · Esc sai", True, COR_SUAVE)
        tela.blit(ajuda, (self.x + 16, self.altura - 34))
        if self.erro_profundidade:
            self._dica(tela, "Profundidade inválida", (self.erro_profundidade, "Digite outro número e tecle Enter."),
                       base=self.campo.y - 6, cor=COR_CAPTURADA)
        elif dica is not None:
            self._dica(tela, *dica, base=self.campo.y - 6)

    def _campo_de_profundidade(self, tela) -> None:
        aberto = self.digitando is not None
        rotulo = self.f["pequena"].render(
            f"Profundidade ({PROFUNDIDADE_MINIMA} a {PROFUNDIDADE_MAXIMA})", True, COR_SUAVE)
        tela.blit(rotulo, rotulo.get_rect(midright=(self.campo.x - 8, self.campo.centery)))
        pygame.draw.rect(tela, (255, 255, 255), self.campo, border_radius=5)
        borda = COR_CAPTURADA if self.erro_profundidade else COR_MELHOR if aberto else COR_SUAVE
        pygame.draw.rect(tela, borda, self.campo, 2 if aberto else 1, border_radius=5)
        cursor = "|" if aberto and int(time.monotonic() * 2) % 2 == 0 else ""
        texto = self.digitando + cursor if aberto else str(self.jogo.profundidade)
        img = self.f["normal"].render(texto, True, COR_TEXTO)
        tela.blit(img, img.get_rect(center=self.campo.center))

    def _analise(self, tela, estado, y, limite) -> None:
        """Como o agente está pensando (ou pensou): o mesmo conteúdo do painel do replay."""
        painel, e = self.painel, estado.explicacao
        painel.tela, painel.y = tela, y
        painel.metricas(estado.metricas, titulo=False)  # o título da seção já basta
        if e is None or not e.lance:
            if estado.melhor is not None:
                painel._titulo(f"Melhor até agora: {estado.melhor.notacao()}")
                painel._texto(f"Valor para o agente: {formatar_valor(estado.valor)}")
            return
        painel._titulo(f"Por que {e.lance}  (valor {formatar_valor(e.valor)})")
        # O modo jogar sorteia entre os lances empatados; o texto padrão descreve a ordem da busca.
        painel._paragrafo(e.frase.replace("foi escolhido pela ordem de busca", "foi sorteado entre os empatados"))
        if e.eventos:
            painel._paragrafo("Na variante: " + do_ponto_de_vista_do_jogador("; ".join(e.eventos)) + ".",
                              "pequena", COR_SUAVE)
        # O que não couber acima dos botões fica de fora.
        if e.segundo_lance and e.tabela and painel.y + 50 + 19 * len(e.tabela) <= limite:
            painel._titulo("Componentes")
            painel._tabela(e)
        if e.pv and painel.y + 50 <= limite:
            painel._titulo("Principal variation")
            painel._paragrafo(" ".join(e.pv), "pequena")

    def _dica(self, tela, nome, textos, base, cor=(44, 42, 40)) -> None:
        """Caixa de texto acima dos botões: a dica de um nível ou o erro do campo de profundidade."""
        if textos is None:
            return
        largura = LARGURA_PAINEL - 32
        linhas = [(nome, "negrito")]
        for texto in textos:
            linhas += [(linha, "pequena") for linha in quebrar_linhas(self.f["pequena"], texto, largura - 24)]
        imagens = [self.f[fonte].render(texto, True, (255, 255, 255)) for texto, fonte in linhas]
        altura = sum(i.get_height() + 3 for i in imagens) + 18
        caixa = pygame.Rect(self.x + 16, base - altura, largura, altura)
        pygame.draw.rect(tela, cor, caixa, border_radius=8)
        y = caixa.y + 9
        for img in imagens:
            tela.blit(img, (caixa.x + 12, y))
            y += img.get_height() + 3


def executar_jogo(jogo: Jogo, fontes: dict, tela, altura: int, quadros: int | None = None) -> TelaDeJogo:
    tela_de_jogo = TelaDeJogo(jogo, fontes, altura)
    relogio = pygame.time.Clock()
    n = 0
    while not tela_de_jogo.sair and (quadros is None or n < quadros):
        relogio.tick(60)
        for evento in pygame.event.get():
            tela_de_jogo.tratar(evento)
        tela_de_jogo.atualizar()
        tela_de_jogo.desenhar(tela)
        pygame.display.flip()
        n += 1
    return tela_de_jogo
