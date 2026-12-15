"""Limites da API, ajustáveis por variável de ambiente (ver .env.example)."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from damas.limites import PROFUNDIDADE_MAXIMA, PROFUNDIDADE_PADRAO


@dataclass(frozen=True)
class Config:
    profundidade_maxima: int = PROFUNDIDADE_MAXIMA
    tempo_maximo: float = 10.0  # segundos de busca por requisição


def carregar_config() -> Config:
    """Lê o ambiente (e o .env, se existir). Levanta ValueError se algum limite não fizer sentido."""
    load_dotenv()
    config = Config(
        profundidade_maxima=int(os.getenv("API_PROFUNDIDADE_MAXIMA", Config.profundidade_maxima)),
        tempo_maximo=float(os.getenv("API_TEMPO_MAXIMO", Config.tempo_maximo)),
    )
    if config.profundidade_maxima < PROFUNDIDADE_PADRAO:
        raise ValueError(f"API_PROFUNDIDADE_MAXIMA deve ser pelo menos {PROFUNDIDADE_PADRAO}, a profundidade padrão")
    if not 0 < config.tempo_maximo < float("inf"):
        raise ValueError("API_TEMPO_MAXIMO deve ser maior que zero")
    return config


config = carregar_config()
