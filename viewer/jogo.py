"""Partida humano × agente: regras de clique e arraste, sem pygame (testável).

O lance é montado casa a casa em `trajeto`. Numa captura múltipla, o jogador pode passar pelas casas
uma a uma ou ir direto à casa final, quando só há um caminho até ela.
"""

from __future__ import annotations

import copy
import queue
import random
import threading
from dataclasses import replace

from damas.board import BRANCAS, VAZIO, Posicao
from damas.explain import Explicacao, explicar
from damas.game import Partida
from damas.rules import CAPTURA_OBRIGATORIA, LEI_DA_MAIORIA, Lance, analisar_legalidade
from damas.search import buscar, melhores_lances
from viewer.state import Estado, aplicar_evento

# Limite por lance do agente. Em finais com damas a busca profunda pode demorar muito; aqui a fluidez
# vale mais que a reprodutibilidade (os experimentos usam só profundidade fixa).
SEGUNDOS_POR_LANCE = 5.0


class _Cancelada(Exception):
    """A partida mudou (nova, desfazer) enquanto o agente pensava."""


class Jogo:
    def __init__(self, cor: int = BRANCAS, profundidade: int = 6, funcao: str = "posicional",
                 pos: Posicao | None = None, semente: int | None = None,
                 tempo_limite: float = SEGUNDOS_POR_LANCE) -> None:
        self.profundidade = profundidade
        self.funcao = funcao
        self.tempo_limite = tempo_limite
        self.rng = random.Random(semente)
        self.pos_inicial = pos.copia() if pos is not None else None
        self._respostas: queue.Queue = queue.Queue()
        self._geracao = 0  # respostas de uma geração antiga são descartadas
        self.nova(cor)

    # ------------------------------------------------------------ partida

    def nova(self, cor: int | None = None) -> None:
        self._geracao += 1
        self.cor = self.cor if cor is None else cor
        self.partida = Partida(self.pos_inicial)
        self.trajeto: list[int] = []
        self.mensagem = ""
        self.pensando = False
        # O que o agente pensou no último lance (ou está pensando): um estado por profundidade concluída.
        self.pensamento: list[Estado] = []
        self.lance_do_agente: Lance | None = None

    @property
    def explicacao(self) -> Explicacao | None:
        return self.pensamento[-1].explicacao if self.pensamento else None

    @property
    def vez_do_humano(self) -> bool:
        return not self.partida.terminada and self.partida.pos.lado == self.cor

    @property
    def ultimo_lance(self) -> Lance | None:
        return self.partida.historico[-1][0] if self.partida.historico else None

    def jogar(self, lance: Lance) -> None:
        self.partida.jogar(lance)
        self.trajeto = []
        self.mensagem = ""

    def pode_desfazer(self) -> bool:
        """Há algum lance do humano para desfazer?"""
        n = len(self.partida.historico)
        return n >= 2 or (n == 1 and self.partida.pos.lado != self.cor)

    def desfazer(self) -> bool:
        """Volta à última vez do humano, desfazendo o lance dele e a resposta do agente."""
        if not self.pode_desfazer():
            return False
        self._geracao += 1
        self.pensando = False
        self.partida.desfazer()
        while self.partida.pos.lado != self.cor:
            self.partida.desfazer()
        self.trajeto, self.mensagem = [], ""
        self.pensamento, self.lance_do_agente = [], None  # falavam de um lance que não existe mais
        return True

    # ------------------------------------------------------------ lance do humano

    def compativeis(self) -> list[Lance]:
        """Lances legais que começam pelo trajeto já feito."""
        n = len(self.trajeto)
        return [l for l in self.partida.legais if n and list(l.caminho[:n]) == self.trajeto]

    def origens(self) -> set[int]:
        return {l.origem for l in self.partida.legais} if self.vez_do_humano else set()

    def proximas_casas(self) -> set[int]:
        return {l.caminho[len(self.trajeto)] for l in self.compativeis()}

    def destinos_finais(self) -> set[int]:
        return {l.destino for l in self.compativeis()}

    def capturadas_no_trajeto(self) -> tuple[int, ...]:
        """Peças já saltadas no trajeto parcial (continuam no tabuleiro até o fim: golpe turco)."""
        lances = self.compativeis()
        return lances[0].capturadas[: len(self.trajeto) - 1] if lances else ()

    def selecionar(self, casa: int | None) -> bool:
        """Começa um lance pela peça da casa. Devolve False, com o motivo em `mensagem`, se não puder."""
        if casa is None or not self.vez_do_humano:
            return False
        peca = self.partida.pos.casas[casa]
        if peca == VAZIO or (peca > 0) != (self.cor == BRANCAS):
            return False
        if casa not in self.origens():
            motivos = analisar_legalidade(self.partida.pos).motivos
            if LEI_DA_MAIORIA in motivos:
                self.mensagem = "Lei da maioria: jogue com uma das peças marcadas, que capturam mais."
            elif CAPTURA_OBRIGATORIA in motivos:
                self.mensagem = "Captura obrigatória: jogue com uma das peças marcadas."
            else:
                self.mensagem = "Essa peça não tem lance agora."
            return False
        self.trajeto, self.mensagem = [casa], ""
        return True

    def cancelar(self) -> None:
        self.trajeto, self.mensagem = [], ""

    def mover_para(self, casa: int | None) -> Lance | None:
        """Leva a peça selecionada até a casa. Devolve o lance quando ele fica completo (sem jogá-lo)."""
        lances = self.compativeis()
        if casa is None or not lances:
            return None
        if casa in self.proximas_casas():
            self.trajeto.append(casa)
            self.mensagem = ""
            completos = [l for l in self.compativeis() if len(l.caminho) == len(self.trajeto)]
            if completos:
                return completos[0]
            self.mensagem = "Continue a captura com a mesma peça."
            return None
        finais = [l for l in lances if l.destino == casa]
        if len(finais) == 1:
            return finais[0]
        self.mensagem = ("Há mais de um caminho até essa casa: passe pelas casas uma a uma." if finais
                         else "Lance ilegal: vá para uma das casas marcadas.")
        return None

    # ------------------------------------------------------------ lance do agente

    def pedir_lance(self) -> None:
        """Começa a busca numa thread; a resposta é recolhida por `resposta()`."""
        if self.pensando or self.partida.terminada or self.vez_do_humano:
            return
        self.pensando = True
        self.pensamento, self.lance_do_agente = [], None
        threading.Thread(target=self._pensar, daemon=True, args=(
            copy.deepcopy(self.partida), self.profundidade, self._geracao, self.rng.random())).start()

    def _pensar(self, partida: Partida, profundidade: int, geracao: int, semente: float) -> None:
        estado = Estado()

        def acompanhar(evento):
            nonlocal estado
            if geracao != self._geracao:
                raise _Cancelada
            if evento["tipo"] == "best_move":  # o lance final sai do sorteio entre os empatados, abaixo
                return
            estado = aplicar_evento(estado, evento)
            if evento["tipo"] == "depth_done":
                self._respostas.put((geracao, estado, None))

        try:
            resultado = buscar(partida, profundidade, tempo_limite=self.tempo_limite, funcao=self.funcao,
                               on_event=acompanhar)
            # Sorteia entre os lances de mesmo valor, para as partidas não serem todas iguais.
            empatados = sorted(melhores_lances(resultado), key=lambda l: l.caminho)
            if empatados:
                resultado.melhor_lance = random.Random(semente).choice(empatados)
            final = replace(estado, melhor=resultado.melhor_lance, busca_concluida=True,
                            explicacao=explicar(partida, resultado))
            self._respostas.put((geracao, final, resultado.melhor_lance))
        except _Cancelada:
            pass

    def resposta(self) -> Lance | None:
        """Recolhe o que o agente já pensou e devolve o lance dele, quando pronto (sem jogá-lo)."""
        while True:
            try:
                geracao, estado, lance = self._respostas.get_nowait()
            except queue.Empty:
                return self.lance_do_agente
            if geracao != self._geracao:
                continue
            self.pensamento.append(estado)
            if lance is not None:
                self.pensando = False
                self.lance_do_agente = lance
