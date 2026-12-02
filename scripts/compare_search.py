"""Compara o custo dos algoritmos de busca nas mesmas posições (Etapa 11).

As posições vêm das partidas do torneio (results/partidas.csv e results/lances.csv), sem
repetição, numa amostra com o mesmo número de posições por fase (abertura, meio-jogo e final com
damas). Cada posição é analisada por todos os algoritmos, em cada profundidade, com a mesma
evaluation function. Todos devolvem o mesmo valor (garantido pelos testes); o que muda é o custo.

Algoritmos:
- minimax: sem pruning;
- alphabeta_sem_ordenacao / alphabeta: alpha-beta numa profundidade, sem e com move ordering;
- id_sem_tabela / id_com_tabela: iterative deepening, sem e com transposition table.

Cada busca tem um limite de tempo (--limite-tempo); se estourar, a linha fica com status "estourou".
Retomável: (posição, profundidade) já gravadas são puladas.

Exemplo:
    python scripts/compare_search.py --por-fase 300 --semente 42
"""

from __future__ import annotations

import argparse
import csv
import os
import random
import signal
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import _comum  # noqa: F401  (ajusta o caminho de importação)
from _comum import RAIZ

from damas.board import carregar, salvar
from damas.evaluation import FUNCOES
from damas.game import ABERTURA, FINAL_COM_DAMAS, MEIO_JOGO, Partida, fase
from damas.search import alphabeta, buscar, minimax

FASES = (ABERTURA, MEIO_JOGO, FINAL_COM_DAMAS)
ALGORITMOS = {
    "minimax": lambda pos, d, f: minimax(pos, d, f),
    "alphabeta_sem_ordenacao": lambda pos, d, f: alphabeta(pos, d, f, ordenar=False),
    "alphabeta": lambda pos, d, f: alphabeta(pos, d, f),
    "id_sem_tabela": lambda pos, d, f: buscar(pos, d, funcao=f, usar_tt=False),
    "id_com_tabela": lambda pos, d, f: buscar(pos, d, funcao=f, usar_tt=True),
}
CAMPOS = [
    "fen", "fase", "profundidade", "avaliacao", "algoritmo", "status", "valor", "melhor_lance",
    "nos_visitados", "nos_expandidos", "cortes", "acertos_tt", "tempo",
]


def posicoes_por_fase(pasta: Path) -> dict[str, list[str]]:
    """Posições distintas (FEN) das partidas do torneio, separadas por fase."""
    lances = defaultdict(list)
    with (pasta / "lances.csv").open(newline="", encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            lances[linha["partida_id"]].append(linha["lance"])
    vistas: dict[str, dict[str, None]] = {f: {} for f in FASES}
    with (pasta / "partidas.csv").open(newline="", encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            partida = Partida()
            for texto in linha["abertura"].split() + lances[linha["partida_id"]]:
                vistas[fase(partida.pos, len(partida.historico))].setdefault(salvar(partida.pos))
                partida.jogar(next(l for l in partida.legais if l.notacao() == texto))
    return {f: list(v) for f, v in vistas.items()}


def amostrar(posicoes: dict[str, list[str]], por_fase: int, semente: int) -> list[tuple[str, str]]:
    rng = random.Random(semente)
    amostra = []
    for f in FASES:
        disponiveis = sorted(posicoes[f])
        if len(disponiveis) < por_fase:
            raise ValueError(f"só há {len(disponiveis)} posições de {f}; pedidas {por_fase}")
        amostra.extend((fen, f) for fen in rng.sample(disponiveis, por_fase))
    return amostra


class _Estourou(Exception):
    pass


def _alarme(*_):
    raise _Estourou


def medir(fen: str, nome_fase: str, profundidade: int, avaliacao: str, limite: int) -> list[dict]:
    """Roda todos os algoritmos numa posição e profundidade; devolve uma linha por algoritmo."""
    signal.signal(signal.SIGALRM, _alarme)
    linhas = []
    for nome, algoritmo in ALGORITMOS.items():
        linha = {"fen": fen, "fase": nome_fase, "profundidade": profundidade,
                 "avaliacao": avaliacao, "algoritmo": nome}
        signal.alarm(limite)
        inicio = time.perf_counter()
        try:
            r = algoritmo(carregar(fen), profundidade, avaliacao)
            linha.update(
                status="ok", valor=r.valor,
                melhor_lance=r.melhor_lance.notacao() if r.melhor_lance else "",
                nos_visitados=r.nos_visitados, nos_expandidos=r.nos_expandidos,
                cortes=r.cortes, acertos_tt=r.acertos_tt, tempo=time.perf_counter() - inicio,
            )
        except _Estourou:
            linha.update(status="estourou", tempo=limite)
        finally:
            signal.alarm(0)
        linhas.append(linha)
    return linhas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compara o custo dos algoritmos de busca por fase.")
    parser.add_argument("--por-fase", type=int, default=300)
    parser.add_argument("--profundidades", type=int, nargs="+", default=[2, 4, 6])
    parser.add_argument("--avaliacao", choices=FUNCOES, default="posicional")
    parser.add_argument("--semente", type=int, default=42)
    parser.add_argument("--limite-tempo", type=int, default=300, help="segundos por busca (padrão: 300)")
    parser.add_argument("--processos", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    parser.add_argument("--entrada", default=str(RAIZ / "results"), help="pasta com partidas.csv e lances.csv")
    parser.add_argument("--saida", default=str(RAIZ / "results" / "buscas.csv"))
    args = parser.parse_args(argv)

    amostra = amostrar(posicoes_por_fase(Path(args.entrada)), args.por_fase, args.semente)
    saida = Path(args.saida)
    feitas = set()
    if saida.exists():
        with saida.open(newline="", encoding="utf-8") as f:
            feitas = {(l["fen"], int(l["profundidade"])) for l in csv.DictReader(f)}
    tarefas = [(fen, f, d) for fen, f in amostra for d in args.profundidades if (fen, d) not in feitas]
    tarefas.sort(key=lambda t: -t[2])  # mais caras primeiro
    print(f"{len(amostra)} posições ({args.por_fase} por fase), {len(tarefas)} medições a fazer "
          f"com {args.processos} processos.", flush=True)

    novo = not saida.exists() or saida.stat().st_size == 0
    saida.parent.mkdir(parents=True, exist_ok=True)
    inicio = time.time()
    with saida.open("a", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS)
        if novo:
            escritor.writeheader()
        with ProcessPoolExecutor(max_workers=args.processos) as executor:
            futuros = [executor.submit(medir, fen, f, d, args.avaliacao, args.limite_tempo) for fen, f, d in tarefas]
            for n, futuro in enumerate(as_completed(futuros), 1):
                linhas = futuro.result()
                escritor.writerows(linhas)
                arquivo.flush()
                estouros = sum(l["status"] == "estourou" for l in linhas)
                aviso = f" ({estouros} estouraram o limite)" if estouros else ""
                decorrido = time.time() - inicio
                print(f"[{n}/{len(tarefas)}] {linhas[0]['fase']} d{linhas[0]['profundidade']}{aviso} | "
                      f"{decorrido/60:.1f} min, faltam ~{decorrido/n*(len(tarefas)-n)/60:.0f} min", flush=True)
    print("Comparação concluída.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
