"""Explicação do lance escolhido, gerada por regras (sem LLM): determinística e testável.

Entrada: a posição, o resultado da busca (valores, bounds e principal variations dos lances da
raiz) e os componentes da evaluation function.

Como a explicação é montada:
1. Casos de regra têm prioridade, porque são a explicação mais honesta. Ordem:
   lei da maioria > captura obrigatória > único lance legal. Quando o lance também é o único
   legal por causa de uma regra de captura, isso entra como complemento.
2. Os componentes da evaluation function são calculados na folha da principal variation do melhor
   lance e do segundo melhor; a frase principal vem do componente com a maior diferença ponderada.
3. Eventos na principal variation: capturas, trocas, promoções, vitória ou derrota forçada.
4. Margem para o segundo melhor: "vale X a mais"; se o segundo for só um bound, "pelo menos X".
"""

from __future__ import annotations

from dataclasses import dataclass, field

from damas.board import BRANCAS, Posicao
from damas.evaluation import PESOS, VITORIA, componentes
from damas.game import Partida, fazer_lance
from damas.rules import (
    CAPTURA_OBRIGATORIA,
    LEI_DA_MAIORIA,
    UNICO_LANCE,
    Lance,
    analisar_legalidade,
    lances_legais,
)
from damas.search import EXATO, LIMIAR_FIM, PODADO, ResultadoBusca, ValorRaiz, no_de_jogadas

ORDEM_REGRAS = (LEI_DA_MAIORIA, CAPTURA_OBRIGATORIA, UNICO_LANCE)

NOMES_COMPONENTES = {
    "material": "material",
    "avanco": "avanço",
    "centro": "centro",
    "ultima_linha": "última linha",
    "mobilidade": "mobilidade",
}

FRASES_COMPONENTES = {
    "material": "Ganha material: ao fim da variante principal, fica com {dif} ponto(s) de material a mais (pedra = 1, dama = 3) do que com {segundo}.",
    "avanco": "Avança as pedras rumo à promoção, mais do que {segundo}.",
    "centro": "Ocupa o centro do tabuleiro (c5, d4, e5, f4), mais do que {segundo}.",
    "ultima_linha": "Preserva a defesa da última linha, mais do que {segundo}.",
    "mobilidade": "Deixa as peças com mais liberdade de movimento do que {segundo}.",
}

TOLERANCIA = 1e-9


@dataclass(frozen=True)
class LinhaComponente:
    componente: str
    melhor: float
    segundo: float | None
    diferenca_ponderada: float | None


@dataclass(frozen=True)
class Explicacao:
    lance: str | None
    valor: float | None
    frase: str
    motivo_regra: str | None
    pv: tuple[str, ...] = ()
    segundo_lance: str | None = None
    margem: float | None = None
    margem_minima: bool = False  # True quando o segundo lance só tem um bound ("pelo menos")
    tabela: tuple[LinhaComponente, ...] = ()
    eventos: tuple[str, ...] = field(default_factory=tuple)

    def texto(self) -> str:
        """Explicação completa em texto, para o terminal."""
        linhas = [f"Por que {self.lance}: {self.frase}" if self.lance else self.frase]
        if self.eventos:
            linhas.append("Na variante principal: " + "; ".join(self.eventos) + ".")
        if self.pv:
            linhas.append("Variante principal: " + " ".join(self.pv))
        if self.tabela and self.segundo_lance:
            linhas.append(f"{'Componente':<14}{self.lance:>12}{self.segundo_lance:>12}{'diferença':>12}")
            for l in self.tabela:
                dif = "" if l.diferenca_ponderada is None else f"{l.diferenca_ponderada:+.2f}"
                seg = "" if l.segundo is None else f"{l.segundo:+.2f}"
                linhas.append(f"{NOMES_COMPONENTES[l.componente]:<14}{l.melhor:>+12.2f}{seg:>12}{dif:>12}")
        return "\n".join(linhas)


def _folha(pos: Posicao, pv: tuple[Lance, ...]) -> Posicao:
    folha = pos.copia()
    for lance in pv:
        fazer_lance(folha, lance)
    return folha


def _eventos(pos: Posicao, pv: tuple[Lance, ...], jogador: int, valor: float | None) -> list[str]:
    eventos = []
    atual = pos.copia()
    capturas = {jogador: 0, -jogador: 0}
    for lance in pv:
        lado = atual.lado
        if lance.capturadas:
            capturas[lado] += len(lance.capturadas)
        if lance.promove:
            quem = "você" if lado == jogador else "o adversário"
            eventos.append(f"{quem} promove uma dama ({lance.notacao()})")
        fazer_lance(atual, lance)
    meus, deles = capturas[jogador], capturas[-jogador]
    if meus and deles:
        eventos.insert(0, f"há troca de peças (você captura {meus}, o adversário captura {deles})")
    elif meus:
        eventos.insert(0, f"você captura {meus} peça(s)")
    elif deles:
        eventos.insert(0, f"o adversário captura {deles} peça(s)")
    if valor is not None and valor > LIMIAR_FIM:
        eventos.append(f"vitória forçada em {no_de_jogadas(round(VITORIA - valor))}")
    elif valor is not None and valor < -LIMIAR_FIM:
        eventos.append(f"derrota inevitável em {no_de_jogadas(round(VITORIA + valor))}")
    return eventos


def _segundo_melhor(resultado: ResultadoBusca) -> ValorRaiz | None:
    outros = [v for v in resultado.valores_raiz if v.lance != resultado.melhor_lance and v.bound != PODADO]
    if not outros:
        return None
    # Maior valor; em empate de valor, prefere o exato (informação mais precisa) e depois a ordem.
    return max(outros, key=lambda v: (v.valor, v.bound == EXATO))


def _frase_regra(motivo: str, melhor: Lance, num_legais: int, unico: bool) -> str:
    if motivo == LEI_DA_MAIORIA:
        frase = f"Lei da maioria: a sequência captura {len(melhor.capturadas)} peça(s), o máximo possível; capturas menores são ilegais."
    elif motivo == CAPTURA_OBRIGATORIA:
        frase = "Captura obrigatória: havendo captura, os lances simples são ilegais."
    else:
        return "Único lance legal."
    if unico:
        frase += " É o único lance legal."
    return frase


def explicar(raiz: Partida | Posicao, resultado: ResultadoBusca) -> Explicacao:
    """Explica o melhor lance de `resultado`, a busca feita a partir de `raiz`."""
    pos = raiz.pos if isinstance(raiz, Partida) else raiz
    if resultado.melhor_lance is None:
        return Explicacao(None, None, "Sem lances legais: o lado a jogar perdeu.", None)
    jogador = pos.lado
    funcao = resultado.funcao
    melhor = next(v for v in resultado.valores_raiz if v.lance == resultado.melhor_lance)
    legalidade = analisar_legalidade(pos)
    motivo = next((m for m in ORDEM_REGRAS if m in legalidade.motivos), None)
    unico = UNICO_LANCE in legalidade.motivos
    segundo = _segundo_melhor(resultado)

    # Componentes na folha da principal variation do melhor e do segundo melhor.
    comps_melhor = componentes(_folha(pos, melhor.pv), jogador, funcao)
    comps_segundo = componentes(_folha(pos, segundo.pv), jogador, funcao) if segundo and segundo.pv else None
    tabela = []
    for nome, peso in PESOS[funcao].items():
        seg = comps_segundo[nome] if comps_segundo else None
        dif = peso * (comps_melhor[nome] - seg) if comps_segundo else None
        tabela.append(LinhaComponente(nome, comps_melhor[nome], seg, dif))

    margem = None
    margem_minima = False
    if segundo is not None:
        margem = melhor.valor - segundo.valor
        margem_minima = segundo.bound != EXATO

    # Frase principal.
    partes = []
    if motivo is not None:
        partes.append(_frase_regra(motivo, melhor.lance, len(legalidade.lances), unico and motivo != UNICO_LANCE))
    if melhor.valor > LIMIAR_FIM:
        partes.append(f"Leva a uma vitória forçada em {no_de_jogadas(round(VITORIA - melhor.valor))}.")
    elif segundo is not None and motivo != UNICO_LANCE:
        if abs(margem) <= TOLERANCIA and not margem_minima:
            partes.append(f"Tem o mesmo valor que {segundo.lance.notacao()}; foi escolhido pela ordem de busca.")
        else:
            positivas = [l for l in tabela if l.diferenca_ponderada is not None and l.diferenca_ponderada > TOLERANCIA]
            if positivas:
                principal = max(positivas, key=lambda l: l.diferenca_ponderada)
                dif_bruta = principal.melhor - principal.segundo
                partes.append(FRASES_COMPONENTES[principal.componente].format(
                    dif=f"{dif_bruta:g}", segundo=segundo.lance.notacao()))
            elif melhor.valor < -LIMIAR_FIM:
                partes.append("Todos os lances perdem; este adia a derrota o máximo possível.")
            else:
                partes.append(f"É melhor que {segundo.lance.notacao()} pelo que acontece na variante principal.")
        if margem is not None and margem > TOLERANCIA and abs(margem) < LIMIAR_FIM:
            prefixo = "pelo menos " if margem_minima else ""
            partes.append(f"Vale {prefixo}{margem:.2f} a mais que {segundo.lance.notacao()}.")
    if not partes:
        partes.append("É o melhor lance encontrado pela busca.")

    return Explicacao(
        lance=melhor.lance.notacao(),
        valor=melhor.valor,
        frase=" ".join(partes),
        motivo_regra=motivo,
        pv=tuple(l.notacao() for l in melhor.pv),
        segundo_lance=segundo.lance.notacao() if segundo else None,
        margem=margem,
        margem_minima=margem_minima,
        tabela=tuple(tabela),
        eventos=tuple(_eventos(pos, melhor.pv, jogador, melhor.valor)),
    )
