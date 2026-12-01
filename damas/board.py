"""Representação do tabuleiro de damas brasileiras (64 casas, 32 jogáveis).

Convenções (fonte: regras oficiais FMJD/IDF de damas-64, seções 2.1.4, 2.2.2, 3.3, 8.2, 8.4):
- Colunas a–h da esquerda para a direita, vistas pelo jogador das brancas;
  linhas 1–8, com a linha 1 mais próxima das brancas. a1 é uma casa escura (jogável).
- Brancas começam nas linhas 1–3, pretas nas linhas 6–8. As brancas jogam primeiro.

Numeração interna das casas jogáveis (1 a 32): a casa 1 é a1, seguindo da esquerda
para a direita e de baixo para cima (linha 1 = casas 1–4, ..., linha 8 = casas 29–32).
Essa numeração é só interna; para o usuário, tudo é exibido em notação algébrica.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Peças: o sinal indica a cor (brancas > 0, pretas < 0).
VAZIO = 0
PEDRA_BRANCA = 1
DAMA_BRANCA = 2
PEDRA_PRETA = -1
DAMA_PRETA = -2

# Lados.
BRANCAS = 1
PRETAS = -1

NUM_CASAS = 32
CASAS = range(1, NUM_CASAS + 1)

# Direções diagonais como (delta_linha, delta_coluna).
NE = (1, 1)
NO = (1, -1)
SE = (-1, 1)
SO = (-1, -1)
DIRECOES = (NE, NO, SE, SO)

COLUNAS = "abcdefgh"


def casa_para_linha_coluna(casa: int) -> tuple[int, int]:
    """Converte casa (1–32) em (linha, coluna), ambas de 0 a 7.

    linha 0 = linha 1 do tabuleiro (lado das brancas); coluna 0 = coluna 'a'.
    """
    if not 1 <= casa <= NUM_CASAS:
        raise ValueError(f"casa fora do intervalo 1–32: {casa}")
    linha, k = divmod(casa - 1, 4)
    coluna = 2 * k + (linha % 2)
    return linha, coluna


def linha_coluna_para_casa(linha: int, coluna: int) -> int | None:
    """Converte (linha, coluna) em casa (1–32), ou None se a casa for clara ou fora do tabuleiro."""
    if not (0 <= linha < 8 and 0 <= coluna < 8):
        return None
    if (linha + coluna) % 2 != 0:
        return None
    return linha * 4 + coluna // 2 + 1


def nome_casa(casa: int) -> str:
    """Nome algébrico da casa (ex.: 1 -> 'a1')."""
    linha, coluna = casa_para_linha_coluna(casa)
    return f"{COLUNAS[coluna]}{linha + 1}"


def casa_por_nome(nome: str) -> int:
    """Casa (1–32) a partir do nome algébrico (ex.: 'a1' -> 1)."""
    nome = nome.strip().lower()
    if len(nome) != 2 or nome[0] not in COLUNAS or nome[1] not in "12345678":
        raise ValueError(f"nome de casa inválido: {nome!r}")
    casa = linha_coluna_para_casa(int(nome[1]) - 1, COLUNAS.index(nome[0]))
    if casa is None:
        raise ValueError(f"casa clara não é jogável: {nome!r}")
    return casa


def _calcular_vizinhos() -> list[dict[tuple[int, int], int]]:
    vizinhos: list[dict[tuple[int, int], int]] = [{} for _ in range(NUM_CASAS + 1)]
    for casa in CASAS:
        linha, coluna = casa_para_linha_coluna(casa)
        for dl, dc in DIRECOES:
            destino = linha_coluna_para_casa(linha + dl, coluna + dc)
            if destino is not None:
                vizinhos[casa][(dl, dc)] = destino
    return vizinhos


# VIZINHOS[casa][direcao] -> casa vizinha naquela direção (ausente se sair do tabuleiro).
VIZINHOS = _calcular_vizinhos()


def _calcular_raios() -> list[dict[tuple[int, int], tuple[int, ...]]]:
    raios: list[dict[tuple[int, int], tuple[int, ...]]] = [{} for _ in range(NUM_CASAS + 1)]
    for casa in CASAS:
        for direcao in DIRECOES:
            caminho = []
            atual = VIZINHOS[casa].get(direcao)
            while atual is not None:
                caminho.append(atual)
                atual = VIZINHOS[atual].get(direcao)
            raios[casa][direcao] = tuple(caminho)
    return raios


# RAIOS[casa][direcao] -> casas da diagonal a partir da casa (exclusive), em ordem, até a borda.
# Usado pela dama voadora.
RAIOS = _calcular_raios()


def linha_promocao(lado: int) -> int:
    """Índice (0–7) da última linha para o lado: linha 8 para as brancas, linha 1 para as pretas."""
    return 7 if lado == BRANCAS else 0


def _casas_iniciais() -> list[int]:
    casas = [VAZIO] * (NUM_CASAS + 1)
    for casa in range(1, 13):  # linhas 1–3
        casas[casa] = PEDRA_BRANCA
    for casa in range(21, 33):  # linhas 6–8
        casas[casa] = PEDRA_PRETA
    return casas


@dataclass
class Posicao:
    """Posição: conteúdo das 32 casas (índice 0 sem uso) e lado a jogar."""

    casas: list[int] = field(default_factory=lambda: [VAZIO] * (NUM_CASAS + 1))
    lado: int = BRANCAS

    def copia(self) -> Posicao:
        return Posicao(list(self.casas), self.lado)


def posicao_inicial() -> Posicao:
    return Posicao(_casas_iniciais(), BRANCAS)


# ---------------------------------------------------------------------------
# Notação de posição: FEN do PDN (GameType 26, casas em notação algébrica).
# Formato: <lado>:W<casas brancas>:B<casas pretas>, casas separadas por vírgula,
# com 'K' antes da casa quando a peça é dama. Ex.: "W:Wa1,Kc3:Bh8".
# ---------------------------------------------------------------------------

_LETRA_LADO = {BRANCAS: "W", PRETAS: "B"}
_LADO_LETRA = {"W": BRANCAS, "B": PRETAS}


def salvar(pos: Posicao) -> str:
    """Converte a posição em texto FEN (ordem das casas determinística)."""
    partes = [_LETRA_LADO[pos.lado]]
    for cor in (BRANCAS, PRETAS):
        itens = []
        for casa in CASAS:
            peca = pos.casas[casa]
            if peca != VAZIO and (peca > 0) == (cor == BRANCAS):
                prefixo = "K" if abs(peca) == 2 else ""
                itens.append(prefixo + nome_casa(casa))
        partes.append(_LETRA_LADO[cor] + ",".join(itens))
    return ":".join(partes)


def carregar(texto: str) -> Posicao:
    """Lê uma posição em FEN. Levanta ValueError se o texto for inválido."""
    texto = texto.strip()
    if texto.startswith('"') and texto.endswith('"'):
        texto = texto[1:-1]
    blocos = texto.split(":")
    if len(blocos) != 3:
        raise ValueError(f"FEN deve ter 3 blocos separados por ':': {texto!r}")
    lado_txt, *cores = blocos
    if lado_txt not in _LADO_LETRA:
        raise ValueError(f"lado a jogar inválido (use W ou B): {lado_txt!r}")

    pos = Posicao(lado=_LADO_LETRA[lado_txt])
    vistas: set[str] = set()
    for bloco in cores:
        if not bloco or bloco[0] not in _LADO_LETRA:
            raise ValueError(f"bloco de cor inválido: {bloco!r}")
        cor = _LADO_LETRA[bloco[0]]
        if bloco[0] in vistas:
            raise ValueError(f"cor repetida no FEN: {bloco[0]!r}")
        vistas.add(bloco[0])
        corpo = bloco[1:]
        if not corpo:
            continue
        for item in corpo.split(","):
            dama = item.startswith("K")
            casa = casa_por_nome(item[1:] if dama else item)
            if pos.casas[casa] != VAZIO:
                raise ValueError(f"casa ocupada duas vezes: {nome_casa(casa)}")
            pos.casas[casa] = cor * (2 if dama else 1)
    return pos


# ---------------------------------------------------------------------------
# Impressão no terminal
# ---------------------------------------------------------------------------

_SIMBOLO = {
    VAZIO: ".",
    PEDRA_BRANCA: "b",
    DAMA_BRANCA: "B",
    PEDRA_PRETA: "p",
    DAMA_PRETA: "P",
}


def texto_tabuleiro(pos: Posicao) -> str:
    """Tabuleiro legível: linha 8 em cima, colunas a–h; casas claras em branco."""
    linhas = []
    for linha in range(7, -1, -1):
        celulas = []
        for coluna in range(8):
            casa = linha_coluna_para_casa(linha, coluna)
            celulas.append(" " if casa is None else _SIMBOLO[pos.casas[casa]])
        linhas.append(f"{linha + 1} " + " ".join(celulas))
    linhas.append("  " + " ".join(COLUNAS))
    linhas.append("Vez das " + ("brancas" if pos.lado == BRANCAS else "pretas"))
    return "\n".join(linhas)
