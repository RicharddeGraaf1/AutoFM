"""Matchstate uitlezen tijdens de wedstrijd: klok, score, teamcodes.

Leest de bovenbalk van het in-match scherm via OCR. Positie-onafhankelijk:
we OCR'en de middelste strook bovenin en herkennen de klok (mm:ss) en de
score (n-n) op patroon, niet op pixelpositie — robuust voor alle
in-match-varianten (veld, stats-overlay).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from autofm.perception import ocr


@dataclass
class MatchState:
    minuut: int | None = None            # speelminuut (uit mm:ss)
    score: tuple[int, int] | None = None  # (thuis, uit)
    thuis: str = ""                       # teamcode links, bv. "AJX"
    uit: str = ""                         # teamcode rechts

    @property
    def compleet(self) -> bool:
        return self.minuut is not None and self.score is not None


_KLOK = re.compile(r"^(\d{1,3}):\d{2}$")
_SCORE = re.compile(r"^(\d{1,2})\s*[-–:|]\s*(\d{1,2})$")
_TEAM = re.compile(r"^[A-Z]{2,4}$")


def read_match_state(image, engine: str) -> MatchState:
    """Parse klok/score/teams uit de bovenbalk van een in-match capture.

    OCR draait bewust op het vólle beeld (kleine crops mangelt RapidOCR's
    interne schaling); daarna filteren we op de bovenste ~10% van het scherm.
    """
    h, _w = image.shape[:2]
    try:
        words = ocr.read_words(image, engine)
    except Exception:  # noqa: BLE001 — geen OCR → lege state, aanroeper beslist
        return MatchState()
    words = [t for t in words if t.y < h * 0.10]

    st = MatchState()
    # sorteer op x zodat teamcodes links/rechts van de score correct landen
    words = sorted(words, key=lambda t: t.x)
    score_x: int | None = None
    losse_cijfers: list[tuple[int, int]] = []  # (x, waarde) voor "2 | 4"-vorm
    for t in words:
        tekst = t.text.strip()
        m = _KLOK.match(tekst)
        if m and st.minuut is None:
            st.minuut = int(m.group(1))
            continue
        m = _SCORE.match(tekst)
        if m and st.score is None:
            st.score = (int(m.group(1)), int(m.group(2)))
            score_x = t.x
            continue
        if tekst.isdigit() and len(tekst) <= 2:
            losse_cijfers.append((t.x, int(tekst)))
            continue
    if st.score is None and len(losse_cijfers) >= 2:
        # score als twee losse tokens ("2", "4"); neem het dichtstbijzijnde paar
        losse_cijfers.sort()
        paar = min(zip(losse_cijfers, losse_cijfers[1:]),
                   key=lambda p: p[1][0] - p[0][0], default=None)
        if paar is not None and (paar[1][0] - paar[0][0]) < image.shape[1] * 0.1:
            st.score = (paar[0][1], paar[1][1])
            score_x = paar[0][0]
    if score_x is not None:
        links = [t for t in words if _TEAM.match(t.text.strip()) and t.x < score_x]
        rechts = [t for t in words if _TEAM.match(t.text.strip()) and t.x > score_x]
        if links:
            st.thuis = links[-1].text.strip()
        if rechts:
            st.uit = rechts[0].text.strip()
    return st
