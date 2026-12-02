"""Torneio todos contra todos entre configurações (profundidade × evaluation function).

- Profundidade fixa, nunca limite de tempo (o tempo muda de máquina para máquina).
- Aberturas: todas as combinações dos 2 primeiros meio-lances (lance das brancas + resposta das
  pretas), 49 a partir da posição inicial. Cada abertura é jogada duas vezes em cada confronto,
  uma com cada configuração de brancas.
- Semente fixa: define a semente de desempate de cada agente em cada partida.
- Retomável: as partidas já gravadas em results/partidas.csv são puladas.
- Paralelo (--processos): resultados e contagens de nós não mudam; só o tempo medido por lance
  sofre com a concorrência.

Exemplo:
    python scripts/tournament.py --semente 42
    python scripts/tournament.py --profundidades 2 4 --partidas 20 --semente 42
"""

from __future__ import annotations

import argparse
import csv
import itertools
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import _comum  # noqa: F401  (ajusta o caminho de importação)
from _comum import RAIZ

from damas.agents import AgenteMinimax
from damas.board import BRANCAS, posicao_inicial
from damas.evaluation import FUNCOES
from damas.game import EMPATE, Partida, aplicar_lance
from damas.rules import lances_legais

CAMPOS_PARTIDAS = [
    "partida_id", "brancas", "pretas",
    "brancas_profundidade", "brancas_avaliacao", "pretas_profundidade", "pretas_avaliacao",
    "abertura", "semente_brancas", "semente_pretas",
    "vencedor", "vencedor_config", "motivo", "num_jogadas",
]
CAMPOS_LANCES = [
    "partida_id", "jogada", "lado", "config", "profundidade", "avaliacao",
    "lance", "valor", "lances_legais", "nos_visitados", "nos_expandidos", "cortes",
    "acertos_tt", "fator_efetivo", "tempo",
]
NOME_LADO = {BRANCAS: "brancas", -BRANCAS: "pretas", EMPATE: "empate"}


def nome_config(profundidade: int, avaliacao: str) -> str:
    return f"d{profundidade}-{avaliacao}"


def aberturas() -> list[tuple[str, str]]:
    """Todas as aberturas de 2 meio-lances, em ordem determinística."""
    pos = posicao_inicial()
    lista = []
    for primeiro in lances_legais(pos):
        for segundo in lances_legais(aplicar_lance(pos, primeiro)):
            lista.append((primeiro.notacao(), segundo.notacao()))
    return lista


def planejar(profundidades, avaliacoes, partidas_por_confronto, semente):
    """Lista de partidas a jogar (cada uma é um dict de parâmetros)."""
    configs = [(p, a) for p in profundidades for a in avaliacoes]
    todas = aberturas()
    if partidas_por_confronto is None:
        escolhidas = todas
    else:
        if partidas_por_confronto % 2:
            raise ValueError("--partidas deve ser par (cada abertura é jogada com as duas cores)")
        escolhidas = random.Random(semente).sample(todas, min(partidas_por_confronto // 2, len(todas)))
    rng = random.Random(semente)
    plano = []
    for a, b in itertools.combinations(configs, 2):
        for abertura in escolhidas:
            for brancas, pretas in ((a, b), (b, a)):
                plano.append({
                    "partida_id": f"{nome_config(*brancas)}_x_{nome_config(*pretas)}_{abertura[0]}_{abertura[1]}",
                    "brancas": brancas,
                    "pretas": pretas,
                    "abertura": abertura,
                    "semente_brancas": rng.randrange(2**31),
                    "semente_pretas": rng.randrange(2**31),
                })
    return plano


def jogar(item: dict) -> tuple[dict, list[dict]]:
    """Joga uma partida e devolve a linha de partidas.csv e as linhas de lances.csv."""
    (pb, ab), (pp, ap) = item["brancas"], item["pretas"]
    agentes = {
        BRANCAS: AgenteMinimax(pb, ab, semente=item["semente_brancas"]),
        -BRANCAS: AgenteMinimax(pp, ap, semente=item["semente_pretas"]),
    }
    partida = Partida()
    for texto in item["abertura"]:
        partida.jogar(next(l for l in partida.legais if l.notacao() == texto))
    lances = []
    while not partida.terminada:
        lado = partida.pos.lado
        agente = agentes[lado]
        num_legais = len(partida.legais)
        lance = agente.escolher_lance(partida)
        r = agente.ultimo_resultado
        lances.append({
            "partida_id": item["partida_id"],
            "jogada": len(partida.historico) + 1,
            "lado": NOME_LADO[lado],
            "config": nome_config(agente.profundidade, agente.funcao),
            "profundidade": agente.profundidade,
            "avaliacao": agente.funcao,
            "lance": lance.notacao(),
            "valor": r.valor,
            "lances_legais": num_legais,
            "nos_visitados": r.nos_visitados,
            "nos_expandidos": r.nos_expandidos,
            "cortes": r.cortes,
            "acertos_tt": r.acertos_tt,
            "fator_efetivo": r.nos_visitados ** (1 / agente.profundidade),
            "tempo": r.tempo,
        })
        partida.jogar(lance)
    vencedor = partida.vencedor
    config_vencedora = ""
    if vencedor == BRANCAS:
        config_vencedora = nome_config(pb, ab)
    elif vencedor == -BRANCAS:
        config_vencedora = nome_config(pp, ap)
    linha = {
        "partida_id": item["partida_id"],
        "brancas": nome_config(pb, ab),
        "pretas": nome_config(pp, ap),
        "brancas_profundidade": pb, "brancas_avaliacao": ab,
        "pretas_profundidade": pp, "pretas_avaliacao": ap,
        "abertura": " ".join(item["abertura"]),
        "semente_brancas": item["semente_brancas"],
        "semente_pretas": item["semente_pretas"],
        "vencedor": NOME_LADO[vencedor],
        "vencedor_config": config_vencedora,
        "motivo": partida.motivo,
        "num_jogadas": len(partida.historico),
    }
    return linha, lances


def _ja_jogadas(caminho: Path) -> set[str]:
    if not caminho.exists():
        return set()
    with caminho.open(newline="", encoding="utf-8") as f:
        return {linha["partida_id"] for linha in csv.DictReader(f)}


def _limpar_lances_orfaos(caminho: Path, feitas: set[str]) -> None:
    """Remove lances de partidas que não chegaram a ser gravadas (execução interrompida)."""
    if not caminho.exists():
        return
    with caminho.open(newline="", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    validas = [l for l in linhas if l["partida_id"] in feitas]
    if len(validas) != len(linhas):
        with caminho.open("w", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=CAMPOS_LANCES)
            escritor.writeheader()
            escritor.writerows(validas)


def _abrir_csv(caminho: Path, campos: list[str]):
    novo = not caminho.exists() or caminho.stat().st_size == 0
    arquivo = caminho.open("a", newline="", encoding="utf-8")
    escritor = csv.DictWriter(arquivo, fieldnames=campos)
    if novo:
        escritor.writeheader()
    return arquivo, escritor


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Torneio todos contra todos entre configurações.")
    parser.add_argument("--profundidades", type=int, nargs="+", default=[2, 4, 6])
    parser.add_argument("--avaliacoes", nargs="+", choices=FUNCOES, default=list(FUNCOES))
    parser.add_argument("--partidas", type=int, default=None,
                        help="partidas por confronto (par); padrão: todas as aberturas × 2 cores")
    parser.add_argument("--semente", type=int, default=42)
    parser.add_argument("--processos", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    parser.add_argument("--saida", default=str(RAIZ / "results"), help="pasta dos CSVs (padrão: results/)")
    args = parser.parse_args(argv)

    pasta = Path(args.saida)
    pasta.mkdir(parents=True, exist_ok=True)
    caminho_partidas, caminho_lances = pasta / "partidas.csv", pasta / "lances.csv"

    plano = planejar(args.profundidades, args.avaliacoes, args.partidas, args.semente)
    feitas = _ja_jogadas(caminho_partidas)
    _limpar_lances_orfaos(caminho_lances, feitas)
    pendentes = [item for item in plano if item["partida_id"] not in feitas]
    # Partidas mais caras primeiro, para equilibrar a carga entre os processos.
    pendentes.sort(key=lambda i: -(i["brancas"][0] + i["pretas"][0]))
    print(f"{len(plano)} partidas no plano, {len(feitas & {i['partida_id'] for i in plano})} já gravadas, "
          f"{len(pendentes)} a jogar com {args.processos} processos.", flush=True)

    arq_p, esc_p = _abrir_csv(caminho_partidas, CAMPOS_PARTIDAS)
    arq_l, esc_l = _abrir_csv(caminho_lances, CAMPOS_LANCES)
    inicio = time.time()
    try:
        with ProcessPoolExecutor(max_workers=args.processos) as executor:
            futuros = [executor.submit(jogar, item) for item in pendentes]
            for n, futuro in enumerate(as_completed(futuros), 1):
                linha, lances = futuro.result()
                esc_l.writerows(lances)
                esc_p.writerow(linha)  # partida gravada só depois dos seus lances
                arq_l.flush()
                arq_p.flush()
                decorrido = time.time() - inicio
                restante = decorrido / n * (len(pendentes) - n)
                print(f"[{n}/{len(pendentes)}] {linha['brancas']} x {linha['pretas']} "
                      f"({linha['abertura']}): {linha['vencedor']} por {linha['motivo']} "
                      f"em {linha['num_jogadas']} jogadas | {decorrido/60:.1f} min, "
                      f"faltam ~{restante/60:.0f} min", flush=True)
    finally:
        arq_p.close()
        arq_l.close()
    print("Torneio concluído.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
