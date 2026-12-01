"""Gravar e carregar traces: a lista de eventos emitidos pela busca, em JSON."""

from __future__ import annotations

import json
from pathlib import Path


class Gravador:
    """Callback para on_event que guarda os eventos numa lista."""

    def __init__(self) -> None:
        self.eventos: list[dict] = []

    def __call__(self, evento: dict) -> None:
        self.eventos.append(evento)


def gravar(eventos: list[dict], caminho: str | Path) -> None:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(eventos, ensure_ascii=False, indent=1), encoding="utf-8")


def carregar(caminho: str | Path) -> list[dict]:
    return json.loads(Path(caminho).read_text(encoding="utf-8"))
