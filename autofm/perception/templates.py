"""Template-matching: herken UI-ankers in een capture.

Een 'anker' is een klein, uniek stukje van een FM-scherm (een knop, een label)
opgeslagen als PNG in assets/templates/<label>.png. De matcher zoekt elk anker
in de huidige capture en geeft de beste match boven een drempel terug.

Eén scherm kan meerdere visuele varianten hebben (bv. in_match met en zonder
stats-overlay). Extra ankers voor hetzelfde label heten <label>__<variant>.png
— alles vóór de dubbele underscore is het label dat naar buiten toe geldt.

Bewust losgekoppeld van de Screen-enum: deze module werkt met vrije labels
(bestandsnaam zonder extensie). perception/screens.py vertaalt label → Screen.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


def base_label(stem: str) -> str:
    """'in_match__stats' → 'in_match'; 'inbox' → 'inbox'."""
    return stem.split("__", 1)[0]


def next_variant_path(templates_dir: str | Path, label: str) -> Path:
    """Eerste vrije bestandsnaam voor een nieuw anker van dit label."""
    templates_dir = Path(templates_dir)
    if not (templates_dir / f"{label}.png").exists():
        return templates_dir / f"{label}.png"
    n = 2
    while (templates_dir / f"{label}__{n}.png").exists():
        n += 1
    return templates_dir / f"{label}__{n}.png"


@dataclass
class Match:
    label: str          # basislabel (variant-suffix eraf)
    x: int
    y: int
    w: int
    h: int
    score: float        # 0..1 (TM_CCOEFF_NORMED)


class TemplateMatcher:
    def __init__(self, templates_dir: str | Path, threshold: float = 0.85) -> None:
        self.templates_dir = Path(templates_dir)
        self.threshold = threshold
        self._templates: dict[str, "any"] = {}
        self._laatste_stem: str | None = None  # recency: dit anker eerst
        self._load()

    def _load(self) -> None:
        import cv2

        self._templates.clear()
        for png in sorted(self.templates_dir.glob("*.png")):
            img = cv2.imread(str(png), cv2.IMREAD_COLOR)
            if img is not None:
                self._templates[png.stem] = img

    def reload(self) -> None:
        """Herlaad de map — nodig nadat distillatie een anker bijschreef."""
        self._load()

    @property
    def labels(self) -> list[str]:
        """Unieke basislabels (varianten tellen als één label)."""
        return sorted({base_label(stem) for stem in self._templates})

    def _match_stem(self, image, stem: str) -> Match | None:
        import cv2

        tmpl = self._templates.get(stem)
        if tmpl is None:
            return None
        # Template groter dan het beeld (bv. geminimaliseerd venster) → geen match
        if tmpl.shape[0] > image.shape[0] or tmpl.shape[1] > image.shape[1]:
            return None
        res = cv2.matchTemplate(image, tmpl, cv2.TM_CCOEFF_NORMED)
        _min, max_val, _minloc, max_loc = cv2.minMaxLoc(res)
        h, w = tmpl.shape[:2]
        return Match(base_label(stem), int(max_loc[0]), int(max_loc[1]),
                     w, h, float(max_val))

    def match_one(self, image, label: str) -> Match | None:
        """Beste match voor één label, over al zijn variant-ankers."""
        best: Match | None = None
        for stem in self._templates:
            if base_label(stem) != label:
                continue
            m = self._match_stem(image, stem)
            if m and (best is None or m.score > best.score):
                best = m
        return best

    def best(self, image) -> Match | None:
        """Beste match over álle ankers, of None als niets boven de drempel
        komt. Snelpad (2026-07-26): schermen herhalen zich, dus het
        laatst-geraakte anker wordt éérst geprobeerd — matcht dat vrijwel
        perfect (≥0.97), dan zijn we in één matchTemplate klaar. Anders de
        volledige sweep met max-score, exact als vanouds: géén early-exit
        dáár, want ankers kunnen op elkaars schermen meescoren (bv. het
        tactics-anker "Selection Info" staat ook op Team Selection) en dan
        moet de hóógste winnen, niet de eerste."""
        if self._laatste_stem in self._templates:
            m = self._match_stem(image, self._laatste_stem)
            if m and m.score >= 0.97:
                return m
        best: Match | None = None
        beste_stem: str | None = None
        for stem in self._templates:
            m = self._match_stem(image, stem)
            if m and (best is None or m.score > best.score):
                best, beste_stem = m, stem
        if best and best.score >= self.threshold:
            self._laatste_stem = beste_stem
            return best
        return None
