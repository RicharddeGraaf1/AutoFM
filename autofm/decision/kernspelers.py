"""Kernspelers per opstellings-slot: depth chart voor concrete wisseladviezen.

config/kernspelers.yaml (door Richard ingevuld, bijgewerkt per transferraam)
spiegelt de opstelling als lijst van slots: dubbele posities (twee D (C)'s,
twee AM (C)'s) zijn twee blokken met elk hun eigen rangorde
(eerste_keus / tweede_keus / talent); ongebruikte posities ontbreken gewoon.

Slot-keuze voor een vermoeide speler: eerst het slot waarin hij zélf in de
rangorde staat; anders het eerste slot met passende positie ("familie-match":
zelfde positietype en overlappende of onbekende zijde — "D (C)" dekt "D (RLC)").
Het oude dict-formaat ({positie: rangorde}) wordt nog begrepen.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable

from autofm.perception.conditie import Rij

POS_TYPES = ("GK", "D", "WB", "DM", "M", "AM", "ST")

_POS_DEEL = re.compile(r"([A-Za-z/]+)\s*(?:\(([RLCrlc]+)\))?")


def parse_posities(tekst: str) -> list[tuple[str, frozenset[str]]]:
    """'D (LC), WB (L)' → [('D', {L,C}), ('WB', {L})]; 'M/AM (R)' → M én AM."""
    out: list[tuple[str, frozenset[str]]] = []
    for deel in tekst.split(","):
        m = _POS_DEEL.match(deel.strip())
        if not m:
            continue
        zijden = frozenset((m.group(2) or "").upper())
        for t in m.group(1).upper().split("/"):
            if t.strip() in POS_TYPES:
                out.append((t.strip(), zijden))
    return out


def familie_match(a: str, b: str) -> bool:
    """Zelfde positietype en zijden overlappen (of één kant onbekend)."""
    for ta, za in parse_posities(a):
        for tb, zb in parse_posities(b):
            if ta == tb and (not za or not zb or za & zb):
                return True
    return False


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def naam_match(kern_naam: str, ocr_naam: str) -> bool:
    """'M. Ballack' ↔ 'Ballack' ↔ 'Michael Ballack' — match op achternaam."""
    delen = [d for d in _norm(kern_naam).replace(".", " ").split() if len(d) >= 3]
    if not delen:
        return False
    return delen[-1] in _norm(ocr_naam)


@dataclass
class Vervanger:
    naam: str        # naam zoals in kernspelers.yaml
    rol: str         # "1e keus" | "2e keus" | "talent"
    bankrij: Rij     # de bank-rij (voor de latere drag-flow)


_RANGORDE = ("eerste_keus", "tweede_keus", "talent")


def als_slots(kern) -> list[dict]:
    """Normaliseer naar één slot-lijst. Drie formaten worden begrepen:

    1. dict  {positie: [keten, keten, ...]}   ← Richards formaat (2026-07-21)
    2. dict  {positie: keten}                 ← oud enkel-keten-formaat
    3. list  [{positie: ..., eerste_keus: ...}, ...]
    """
    if isinstance(kern, list):
        return [s for s in kern if isinstance(s, dict) and s.get("positie")]
    if isinstance(kern, dict):
        slots: list[dict] = []
        for pos, v in kern.items():
            if isinstance(v, dict):
                slots.append({"positie": str(pos), **v})
            elif isinstance(v, list):
                slots.extend({"positie": str(pos), **k}
                             for k in v if isinstance(k, dict))
        return slots
    return []


def _vind_slot(slots: list[dict], positie_uit: str, speler_uit: str) -> dict | None:
    """Eerst het slot waarin de vermoeide speler zelf staat; anders familie-match."""
    if speler_uit:
        for slot in slots:
            if any(naam_match(str(slot.get(k) or ""), speler_uit)
                   for k in _RANGORDE if slot.get(k)):
                return slot
    return next((s for s in slots
                 if familie_match(str(s["positie"]), positie_uit)), None)


def kies_vervanger(beleid: str, positie_uit: str, bank: Iterable[Rij],
                   kernspelers, al_gebruikt: Iterable[str] = (),
                   speler_uit: str = "") -> Vervanger | None:
    """Hoogst-geprioriteerde kernspeler uit het juiste slot die op de bank zit.

    None = geen passend slot of niemand beschikbaar → aanroeper valt terug op
    het generieke categorie-advies.
    """
    slot = _vind_slot(als_slots(kernspelers), positie_uit, speler_uit)
    if slot is None:
        return None
    if beleid == "talenten_minuten_geven":
        volgorde = [("talent", "talent"), ("tweede_keus", "2e keus"),
                    ("eerste_keus", "1e keus")]
    else:
        volgorde = [("eerste_keus", "1e keus"), ("tweede_keus", "2e keus"),
                    ("talent", "talent")]
    gebruikt = {_norm(n) for n in al_gebruikt}
    for sleutel, rol in volgorde:
        kandidaat = str(slot.get(sleutel) or "").strip()
        if not kandidaat or _norm(kandidaat) in gebruikt:
            continue
        if speler_uit and naam_match(kandidaat, speler_uit):
            continue  # de vermoeide speler zelf is geen vervanger
        bankrij = next((b for b in bank if naam_match(kandidaat, b.naam)), None)
        if bankrij is not None:
            return Vervanger(kandidaat, rol, bankrij)
    return None
