"""Geração de lances (regras FMJD/IDF de damas-64, versão brasileira).

Lances simples (Etapa 2):
- Pedra: uma casa na diagonal, só para a frente (FMJD 3.5).
- Dama voadora: qualquer distância na diagonal, enquanto as casas estiverem livres (FMJD 3.8).
- Promoção: pedra que para na última linha vira dama (FMJD 3.6, 3.7).

Capturas por DFS (Etapa 3):
- Pedra captura para frente e para trás (FMJD 4.1).
- Dama captura à distância e pode parar em qualquer casa livre após a peça capturada (FMJD 4.3, 4.6).
- Uma mesma peça não pode ser saltada duas vezes (FMJD 4.8).
- Peças capturadas só saem do tabuleiro no fim da sequência ("golpe turco", FMJD 4.11):
  durante a sequência continuam bloqueando o caminho.
- Captura obrigatória (FMJD 4.2, 4.3, 5.4.6).
- Lei da maioria, versão brasileira: só valem as sequências com o maior número de peças
  capturadas, sem importar a qualidade (FMJD 4.16.1).
- Pedra que passa pela última linha e continua capturando segue como pedra (FMJD 4.16.2);
  se a captura termina na última linha, é promovida (FMJD 3.6, 4.16.3 — ver plano.md).
"""

from __future__ import annotations

from dataclasses import dataclass

from damas.board import (
    BRANCAS,
    CASAS,
    NE,
    NO,
    PRETAS,
    RAIOS,
    SE,
    SO,
    VAZIO,
    VIZINHOS,
    Posicao,
    casa_para_linha_coluna,
    linha_promocao,
    nome_casa,
)

# Direções "para a frente" de cada lado (brancas sobem, pretas descem).
DIRECOES_FRENTE = {BRANCAS: (NE, NO), PRETAS: (SE, SO)}
DIRECOES_DAMA = (NE, NO, SE, SO)


@dataclass(frozen=True)
class Lance:
    """Lance como caminho percorrido + peças capturadas.

    caminho: (origem, casas de pouso..., destino). Num lance simples: (origem, destino).
    capturadas: casas das peças capturadas, na ordem em que foram saltadas (vazio num lance simples).
    promove: True se a peça movida é pedra e termina o lance na última linha.
    """

    caminho: tuple[int, ...]
    capturadas: tuple[int, ...] = ()
    promove: bool = False

    @property
    def origem(self) -> int:
        return self.caminho[0]

    @property
    def destino(self) -> int:
        return self.caminho[-1]

    def notacao(self) -> str:
        """Notação algébrica: '-' no lance simples (FMJD 8.5.2) e ':' na captura (FMJD 8.5.3).

        Na captura, o caminho completo (todas as casas de pouso) é sempre escrito.
        """
        separador = ":" if self.capturadas else "-"
        return separador.join(nome_casa(c) for c in self.caminho)


def _promove(destino: int, lado: int) -> bool:
    linha, _ = casa_para_linha_coluna(destino)
    return linha == linha_promocao(lado)


def lances_simples(pos: Posicao) -> list[Lance]:
    """Todos os lances sem captura do lado a jogar, em ordem determinística (origem, destino)."""
    lado = pos.lado
    lances: list[Lance] = []
    for origem in CASAS:
        peca = pos.casas[origem]
        if peca == VAZIO or (peca > 0) != (lado == BRANCAS):
            continue
        if abs(peca) == 1:  # pedra
            for direcao in DIRECOES_FRENTE[lado]:
                destino = VIZINHOS[origem].get(direcao)
                if destino is not None and pos.casas[destino] == VAZIO:
                    lances.append(Lance((origem, destino), promove=_promove(destino, lado)))
        else:  # dama voadora
            for direcao in DIRECOES_DAMA:
                for destino in RAIOS[origem][direcao]:
                    if pos.casas[destino] != VAZIO:
                        break
                    lances.append(Lance((origem, destino)))
    lances.sort(key=lambda lance: lance.caminho)
    return lances


# ---------------------------------------------------------------------------
# Capturas (DFS)
# ---------------------------------------------------------------------------

def _capturas_da_peca(pos: Posicao, origem: int) -> list[Lance]:
    """Todas as sequências de captura completas da peça em `origem`, por DFS.

    Uma sequência é completa quando a peça não tem mais capturas a partir do último pouso.
    """
    lado = pos.lado
    dama = abs(pos.casas[origem]) == 2
    casas = list(pos.casas)
    casas[origem] = VAZIO  # a peça saiu da origem; pode passar por ela de novo
    ultima_linha = linha_promocao(lado)
    resultado: list[Lance] = []

    def adversaria(peca: int) -> bool:
        return peca != VAZIO and (peca > 0) != (lado == BRANCAS)

    def dfs(atual: int, caminho: tuple[int, ...], capturadas: tuple[int, ...]) -> None:
        continuou = False
        for direcao in DIRECOES_DAMA:
            if dama:
                raio = RAIOS[atual][direcao]
                i = 0
                while i < len(raio) and casas[raio[i]] == VAZIO:
                    i += 1
                if i == len(raio):
                    continue
                alvo = raio[i]
                pousos = []
                for casa in raio[i + 1:]:
                    if casas[casa] != VAZIO:
                        break
                    pousos.append(casa)
            else:
                alvo = VIZINHOS[atual].get(direcao)
                if alvo is None:
                    continue
                pouso = VIZINHOS[alvo].get(direcao)
                pousos = [pouso] if pouso is not None and casas[pouso] == VAZIO else []
            # Peças já capturadas continuam no tabuleiro (golpe turco) e não podem ser saltadas de novo.
            if not pousos or not adversaria(casas[alvo]) or alvo in capturadas:
                continue
            for pouso in pousos:
                continuou = True
                dfs(pouso, caminho + (pouso,), capturadas + (alvo,))
        if not continuou and capturadas:
            promove = not dama and casa_para_linha_coluna(atual)[0] == ultima_linha
            resultado.append(Lance(caminho, capturadas, promove))

    dfs(origem, (origem,), ())
    return resultado


def capturas(pos: Posicao) -> list[Lance]:
    """Todas as sequências de captura completas do lado a jogar (antes da lei da maioria)."""
    lado = pos.lado
    lances: list[Lance] = []
    for origem in CASAS:
        peca = pos.casas[origem]
        if peca != VAZIO and (peca > 0) == (lado == BRANCAS):
            lances.extend(_capturas_da_peca(pos, origem))
    lances.sort(key=lambda lance: lance.caminho)
    return lances


# ---------------------------------------------------------------------------
# Lances legais e motivo da legalidade
# ---------------------------------------------------------------------------

CAPTURA_OBRIGATORIA = "captura_obrigatoria"
LEI_DA_MAIORIA = "lei_da_maioria"
UNICO_LANCE = "unico_lance"


@dataclass(frozen=True)
class Legalidade:
    """Lances legais e os motivos de regra que restringiram a escolha.

    motivos pode conter, nesta ordem:
    - UNICO_LANCE: há exatamente um lance legal;
    - LEI_DA_MAIORIA: havia capturas menores que foram descartadas;
    - CAPTURA_OBRIGATORIA: há captura, então os lances simples são ilegais.
    """

    lances: tuple[Lance, ...]
    motivos: tuple[str, ...]


def analisar_legalidade(pos: Posicao) -> Legalidade:
    todas_capturas = capturas(pos)
    motivos: list[str] = []
    if todas_capturas:
        maximo = max(len(l.capturadas) for l in todas_capturas)
        lances = [l for l in todas_capturas if len(l.capturadas) == maximo]
        if len(lances) == 1:
            motivos.append(UNICO_LANCE)
        if len(lances) < len(todas_capturas):
            motivos.append(LEI_DA_MAIORIA)
        motivos.append(CAPTURA_OBRIGATORIA)
    else:
        lances = lances_simples(pos)
        if len(lances) == 1:
            motivos.append(UNICO_LANCE)
    return Legalidade(tuple(lances), tuple(motivos))


def lances_legais(pos: Posicao) -> list[Lance]:
    return list(analisar_legalidade(pos).lances)


def encontrar_lance(pos: Posicao, texto: str) -> Lance:
    """Encontra o lance legal escrito em notação algébrica com o caminho completo.

    Aceita '-', ':' ou 'x' como separador (FMJD 8.5 e CODEX Art. 06 A).
    Levanta ValueError se o texto não corresponder a nenhum lance legal.
    """
    normalizado = texto.strip().lower().replace("x", ":").replace("-", ":")
    for lance in lances_legais(pos):
        if ":".join(nome_casa(c) for c in lance.caminho) == normalizado:
            return lance
    raise ValueError(f"lance ilegal ou mal escrito: {texto!r}")
