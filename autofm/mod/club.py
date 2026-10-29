"""Clubindexen en recordverschuivingen per FM-versie (config/club.json; AUTOFM_FM kiest de versie)."""
import json
import pathlib

from autofm.mod.client import FM

_CFG = json.loads((pathlib.Path(__file__).resolve().parents[2] / "config" / "club.json").read_text(encoding="utf-8"))[FM]

AJAX: int = _CFG["ajax"]                               # A-selectie
JEUGD: set[int] = set(_CFG["jeugd"])                   # Jong Ajax, O19, ...
NEDERLAND: int | None = _CFG["nederland"]              # nationaal team (uitslagen); onbekend tot de eerste interland
NAT_NL: int = _CFG["nat_nl"]                           # nationaliteitscode Nederland
ONZE_TEAMS = {AJAX} | ({NEDERLAND} if NEDERLAND else set())
# persoonsrecord: FM27 heeft één byte extra vóór nationaliteit/persoonlijkheid (29 okt 2026: NL op e+14, Ambition e+23)
PERS_SCHUIF = 1 if FM == "27" else 0
