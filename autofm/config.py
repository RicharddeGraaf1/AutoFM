"""Config laden: settings.yaml (lokaal) + stijlprofiel.yaml."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"


def _load(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(
            f"Ontbrekend configbestand: {path}. "
            f"Kopieer eventueel de .example variant en vul in."
        )
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_settings() -> dict[str, Any]:
    return _load(CONFIG_DIR / "settings.yaml")


def load_style() -> dict[str, Any]:
    return _load(CONFIG_DIR / "stijlprofiel.yaml")


def load_kernspelers(pad: str | Path | None = None) -> Any:
    """Depth chart; per team een eigen bestand (settings game.teams[].kernspelers).

    Leeg ({}) als het bestand er (nog) niet is — de bot valt dan terug op het
    generieke categorie-advies.
    """
    p = Path(pad) if pad else CONFIG_DIR / "kernspelers.yaml"
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return {}
    with p.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}
