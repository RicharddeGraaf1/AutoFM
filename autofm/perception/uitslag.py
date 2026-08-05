"""Einduitslag lezen van het Full-Time Report (save-scum, stijlprofiel).

Het Match Events-paneel toont de uitslag als `TWE  1 - 1  FCU`: teamcode,
score, teamcode op één rij. Dat patroon is robuuster dan de grote kop
(clubnamen zijn dynamische tekst, "FC" matcht zelf als code). We zoeken dus
een score-token met een code-token links én rechts op dezelfde rij, en eisen
dat minstens één code een bekende `game.teams`-code is — anders liever géén
uitslag dan een verkeerde scum-trigger.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from autofm.perception import ocr

_SCORE = re.compile(r"^(\d{1,2})\s*[-–:|]\s*(\d{1,2})$")
_CODE = re.compile(r"^[A-Z]{2,4}$")


@dataclass
class Uitslag:
    thuis_code: str
    thuis: int
    uit_code: str
    uit: int

    def __str__(self) -> str:  # voor meldingen
        return f"{self.thuis_code} {self.thuis}-{self.uit} {self.uit_code}"

    def voor_team(self, code: str) -> tuple[int, int] | None:
        """(eigen, tegenstander) doelpunten voor `code`, of None."""
        if code == self.thuis_code:
            return (self.thuis, self.uit)
        if code == self.uit_code:
            return (self.uit, self.thuis)
        return None


def lees_uitslagen(image, engine: str, namen: tuple[str, ...] = ()):
    """Uitslagen van 'onze' clubs op het Match Day-/competitie-overzicht
    (volledige clubnamen, bv. `FC Twente  2 - 5  PSV`). In de delegatie-
    first-flow verschijnt het Full-Time Report nooit — dit overzicht wél
    (handoff 25/7). → lijst van (clubnaam, (eigen, tegen), regeltekst).

    Alleen één-token-scores ("2 - 5") tellen; losse cijfers worden hier
    bewust NIET gepaard — de Pld/Pts-kolommen van de ranglijst ernaast
    zouden anders spookuitslagen opleveren."""
    h, w = image.shape[:2]
    try:
        words = ocr.read_words(image, engine)
    except Exception:  # noqa: BLE001
        return []
    scores = [(t, int(m.group(1)), int(m.group(2)))
              for t in words
              if (m := _SCORE.match(t.text.strip()))
              # sanity-bound (handoff 26/7: "Roda JC 20-45 Ajax" — een
              # ranglijst-kolompaar dat als één token met streepje OCR'de):
              # échte voetbalscores komen niet boven de 9 per kant
              and int(m.group(1)) <= 9 and int(m.group(2)) <= 9]
    naamloos = [t for t in words
                if not any(ch.isdigit() for ch in t.text) and t.text.strip()]
    res = []
    for st, g1, g2 in scores:
        rij = max(st.h, 14) * 1.5
        links = [t for t in naamloos if abs(t.y - st.y) < rij
                 and 0 < st.x - (t.x + t.w) < w * 0.15]
        rechts = [t for t in naamloos if abs(t.y - st.y) < rij
                  and 0 < t.x - (st.x + st.w) < w * 0.15]
        if not links or not rechts:
            continue
        lt = max(links, key=lambda t: t.x).text.strip()
        rt = min(rechts, key=lambda t: t.x).text.strip()
        for naam in namen:
            pat = re.compile(rf"\b{re.escape(naam)}\b", re.IGNORECASE)
            if pat.search(lt):
                res.append((naam, (g1, g2), f"{lt} {g1}-{g2} {rt}"))
            elif pat.search(rt):
                res.append((naam, (g2, g1), f"{lt} {g1}-{g2} {rt}"))
    return res


def lees_uitslag(image, engine: str, bekende_codes: tuple[str, ...] = ()):
    """Parse de einduitslag uit een Full-Time Report-capture, of None.

    OCR draait op het volle beeld (RapidOCR mangelt kleine crops). De score
    kan als één token ("1-1"/"1 - 1") komen of als losse cijfers rond een
    streepje — beide vormen worden herkend.
    """
    h, w = image.shape[:2]
    try:
        words = ocr.read_words(image, engine)
    except Exception:  # noqa: BLE001 — geen OCR → geen uitslag, aanroeper beslist
        return None

    # 1) score-kandidaten verzamelen: (x, y, w, h, thuis, uit)
    scores: list[tuple[int, int, int, int, int, int]] = []
    losse = [t for t in words if t.text.strip().isdigit() and len(t.text.strip()) <= 2]
    for t in words:
        m = _SCORE.match(t.text.strip())
        if m:
            scores.append((t.x, t.y, t.w, t.h, int(m.group(1)), int(m.group(2))))
    # losse cijfers op dezelfde rij, dicht bij elkaar → samen één score
    losse.sort(key=lambda t: (t.y, t.x))
    for a, b in zip(losse, losse[1:]):
        if abs(a.y - b.y) < max(a.h, b.h) and 0 < b.x - (a.x + a.w) < w * 0.06:
            scores.append((a.x, a.y, (b.x + b.w) - a.x, max(a.h, b.h),
                           int(a.text.strip()), int(b.text.strip())))

    # 2) per score: dichtstbijzijnde code-tokens links en rechts op de rij.
    # Sanity-bound (26/7): scores boven de 9 per kant bestaan niet — dat
    # zijn ranglijst-/statistiek-kolommen die per ongeluk als score parsen.
    scores = [s for s in scores if s[4] <= 9 and s[5] <= 9]
    codes = [t for t in words if _CODE.match(t.text.strip())]
    beste: tuple[int, Uitslag] | None = None
    for sx, sy, sw, sh, g1, g2 in scores:
        rij = max(sh, 14) * 1.5
        links = [c for c in codes if abs(c.y - sy) < rij
                 and 0 < sx - (c.x + c.w) < w * 0.20]
        rechts = [c for c in codes if abs(c.y - sy) < rij
                  and 0 < c.x - (sx + sw) < w * 0.20]
        if not links or not rechts:
            continue
        lc = max(links, key=lambda c: c.x).text.strip()
        rc = min(rechts, key=lambda c: c.x).text.strip()
        punt = (lc in bekende_codes) + (rc in bekende_codes)
        kandidaat = (punt, Uitslag(lc, g1, rc, g2))
        if beste is None or punt > beste[0]:
            beste = kandidaat
    if beste is None:
        return None
    if bekende_codes and beste[0] == 0:
        return None  # geen bekend team in beeld → niet op gokken triggeren
    return beste[1]
