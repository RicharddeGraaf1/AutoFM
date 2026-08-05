"""Spelersrijen uitlezen van het (in-match) tactiekscherm.

Per rij: naam (Player-kolom), speelbare posities (Positions-kolom), conditie
(Con-kolom: gekleurd hart-icoon → HSV-classificatie) en of de speler op de
bank zit (S-slot in de Pkd-kolom). FM26 toont conditie niet als percentage
maar als kleur: groen = fit, geel = vermoeid rakend, oranje/rood = toe aan
een wissel.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from autofm.perception import ocr

# Kleuren die als "moe genoeg om te wisselen" tellen (profiel: drempel ~70%).
MOE = ("oranje", "rood")

_SLOT = re.compile(r"^S(\d{1,2})$")


@dataclass
class Rij:
    naam: str
    posities: str            # ruwe Positions-tekst, bv. "D (LC), WB (L)"
    kleur: str               # "groen" | "geel" | "oranje" | "rood" | "onbekend"
    bank_slot: int | None    # S-nummer (bank) of None (basiself)
    y: int                   # rij-positie (voor latere drag-doelen)


def _hart_kleur(image, x_col: int, y: int, h: int) -> str:
    import cv2
    import numpy as np

    ih, iw = image.shape[:2]
    y1, y2 = max(0, y - 2), min(ih, y + max(h, 16) + 2)
    x1, x2 = max(0, x_col - 8), min(iw, x_col + 30)
    patch = image[y1:y2, x1:x2]
    if patch.size == 0:
        return "onbekend"
    hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
    mask = (hsv[:, :, 1] > 90) & (hsv[:, :, 2] > 90)
    if int(mask.sum()) < 8:
        return "onbekend"
    mh = float(np.median(hsv[:, :, 0][mask]))
    if mh < 12 or mh > 165:
        return "rood"
    if mh < 22:
        return "oranje"
    if mh < 38:
        return "geel"
    if mh < 90:
        return "groen"
    return "onbekend"  # blauw/paars: geen conditie-icoon in beeld


def lees_rijen(image, engine: str) -> list[Rij]:
    """Alle spelersrijen (basis + bank). Leeg = kolomkoppen niet gevonden."""
    try:
        words = ocr.read_words(image, engine)
    except Exception:  # noqa: BLE001
        return []

    def kop(naam: str):
        return next((w for w in words
                     if w.text.strip().lower().rstrip(".") == naam), None)

    kop_con, kop_speler, kop_pos = kop("con"), kop("player"), kop("positions")
    if kop_con is None or kop_speler is None:
        return []
    naam_tot = (kop_pos.x - 10) if kop_pos is not None else kop_speler.x + 180

    rijen: list[Rij] = []
    for w in words:
        if w.y <= kop_con.y + 8:
            continue  # kop-rij zelf
        # portret-icoon leest als losse 'A ' vóór de naam — alleen dié strippen
        naam = re.sub(r"^[Aa]\s+", "", w.text.strip())
        if len(naam) < 3 or not (kop_speler.x - 30 <= w.x < naam_tot):
            continue
        buur = next((r for r in rijen if abs(r.y - w.y) <= 8), None)
        if buur is not None:
            if len(naam) > len(buur.naam):
                buur.naam = naam
            continue
        rijen.append(Rij(naam, "", _hart_kleur(image, kop_con.x, w.y, w.h), None, w.y))

    # posities + bank-slot per rij aanvullen uit woorden op dezelfde hoogte
    for r in rijen:
        delen: list[tuple[int, str]] = []
        for w in words:
            if abs(w.y - r.y) > 8:
                continue
            m = _SLOT.match(w.text.strip())
            if m and w.x < kop_speler.x:
                r.bank_slot = int(m.group(1))
            elif kop_pos is not None and kop_pos.x - 10 <= w.x < kop_con.x - 40:
                delen.append((w.x, w.text.strip()))
        r.posities = " ".join(t for _x, t in sorted(delen))

    # OCR mist soms een S-label; de lijst is altijd basis-eerst-dan-bank,
    # dus alles vanaf de eerste bank-rij ís bank (slot -1 = onbekend nummer)
    rijen.sort(key=lambda r: r.y)
    bank_vanaf = next((r.y for r in rijen if r.bank_slot is not None), None)
    if bank_vanaf is not None:
        for r in rijen:
            if r.y >= bank_vanaf - 5 and r.bank_slot is None:
                r.bank_slot = -1
    return rijen


def lees_conditie(image, engine: str) -> list[Rij]:
    """Compat-alias; zie lees_rijen()."""
    return lees_rijen(image, engine)
