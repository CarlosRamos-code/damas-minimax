"""Limite de profundidade para quem joga ou analisa, com a mesma regra na tela, nos comandos e na API.

Os experimentos (torneio e comparação de buscas) não passam por aqui: lá a profundidade é escolhida
por quem roda o estudo.
"""

from __future__ import annotations

import sys
from typing import Callable

PROFUNDIDADE_MINIMA = 1
PROFUNDIDADE_MAXIMA = 10  # acima disso, um único lance pode levar minutos nos finais com damas
PROFUNDIDADE_PADRAO = 6


def ler_profundidade(valor: object, maxima: int = PROFUNDIDADE_MAXIMA) -> int:
    """Converte e confere a profundidade. Levanta ValueError com uma mensagem para o usuário."""
    faixa = f"use um número inteiro de {PROFUNDIDADE_MINIMA} a {maxima}"
    texto = str(valor).strip()
    if not texto:
        raise ValueError(f"Faltou a profundidade: {faixa}.")
    try:
        numero = int(texto)
    except ValueError:
        raise ValueError(f"“{texto}” não é um número inteiro: {faixa}.") from None
    if numero > maxima:
        raise ValueError(f"{numero} passa do máximo, que é {maxima}: {faixa}.")
    if numero < PROFUNDIDADE_MINIMA:
        raise ValueError(f"{numero} é menor que o mínimo, que é {PROFUNDIDADE_MINIMA}: {faixa}.")
    return numero


def pedir_profundidade(valor: object, parser, entrada: Callable[[str], str] | None = None,
                       saida: Callable[[str], None] = print) -> int:
    """Confere a profundidade de um comando. Se for inválida, mostra o erro e pergunta de novo.

    Sem um terminal para perguntar (script, CI), termina com o erro em vez de ficar esperando.
    """
    while True:
        try:
            return ler_profundidade(valor)
        except ValueError as erro:
            if entrada is None and not sys.stdin.isatty():
                parser.error(f"--profundidade: {erro}")
            saida(f"Erro: {erro}")
        try:
            valor = (entrada or input)("Digite a profundidade: ")
        except (EOFError, KeyboardInterrupt):
            parser.exit(1, "\nCancelado.\n")
