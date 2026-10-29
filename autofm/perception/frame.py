"""Waarneming van één frame: schaal, OCR-caches, targets, zinnen.

Fase 2 van docs/TRACER_PLAN.md. Deze logica zat als closures in
`run_season` (een functie van ~1500 regels) en was daardoor van buitenaf
onbereikbaar: elk validatiescript moest hem nabouwen, en valideerde dus een
kopie in plaats van de code die 's avonds draait. Hier staat hij één keer,
aanroepbaar vanuit de lus én vanuit offline analyse/replay.

Verantwoordelijkheid: **kijken, niet handelen.** Geen kliks, geen sleeps,
geen meldingen — alleen "wat staat er op dit beeld".
"""
from __future__ import annotations

import re

import cv2

from autofm.perception import ocr
from autofm.perception.screens import ScreenClassifier
from autofm.perception.templates import Match, TemplateMatcher

# Vensterhoogte waarop alle targets/templates gemaakt zijn. FM schaalt zijn
# hele UI mee met de venstergrootte (22/8: bij 1936x1096 i.p.v. 1936x1048
# zakten confirm 0.70 en quick_pick 0.62 onder de drempel — de Instant
# Result-dialoog werd daardoor nooit bevestigd). Elk frame wordt uniform
# naar deze hoogte teruggeschaald; klikposities gaan via `schaal` terug.
REF_HOOGTE = 1048

# Vaste zoekregio's (1920x1080) als (y1, y2, x1, x2): matchTemplate op een
# crop is 5-10x goedkoper dan full-frame, en deze UI-elementen staan altijd
# op dezelfde plek (performance-ronde 26/7). Ruim genomen.
BOX_HOEK = (0, 130, 1300, 1920)      # hoek-knop (Continue/News Site/...)
BOX_IR = (20, 130, 1330, 1660)       # Instant Result-knop in de topbalk
BOX_QP = (150, 300, 1590, 1900)      # Quick Pick (beide render-varianten)
BOX_POPUP = (120, 340, 1350, 1580)   # x-kruisje van modals (Processing/FM Menu)
BOX_SEL_OK = (500, 700, 800, 1120)   # Ok van de selectiepopup
BOX_CLUBLOGO = (10, 130, 60, 340)    # clublogo linksboven (actieve club)
# Het FM-menu-tandwiel staat in de topbalk. Zonder box matchte dit 24x24-icoon
# op de donkere studiofoto áchter een breaking_news-paneel (0.83 op y=861,
# handoff 24/8) — de herlaadflow klikte in het niets en strandde daarna op de
# ontbrekende "Load Game"-knop. Gemeten over 120 frames (1048 én 1096 px):
# het echte tandwiel zit altijd in deze band, met score >= 0.945.
BOX_FM_MENU = (20, 90, 800, 1920)

BOX_NAMEN = {BOX_HOEK: "BOX_HOEK", BOX_IR: "BOX_IR", BOX_QP: "BOX_QP",
             BOX_POPUP: "BOX_POPUP", BOX_SEL_OK: "BOX_SEL_OK",
             BOX_CLUBLOGO: "BOX_CLUBLOGO", BOX_FM_MENU: "BOX_FM_MENU"}

# Hoek-tokens die geen knoplabel zijn: datum/tijd/badge (bevatten cijfers)
# en weekdag-afkortingen uit het datumvak naast de knop.
_HOEK_RUIS = re.compile(r"\d")
_WEEKDAGEN = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}


def normaliseer(img):
    """(genormaliseerd beeld, schaal) — schaal = echte hoogte / REF_HOOGTE.

    Richards FM-venster is meestal 1936x1048 maar soms 1936x1096 of 1119:
    het staat als vrij venster op zijn tweede monitor, dus de hoogte is
    variabel. Door elk frame uniform terug te schalen werken alle targets
    en boxen op elke venstergrootte.
    """
    h = img.shape[0]
    if not h or h == REF_HOOGTE:
        return img, 1.0
    schaal = h / REF_HOOGTE
    breed = max(1, round(img.shape[1] / schaal))
    return cv2.resize(img, (breed, REF_HOOGTE),
                      interpolation=cv2.INTER_AREA), schaal


class FrameAnalyse:
    """Alle waarneming op één (genormaliseerd) frame, met caches per frame.

    `op_zoek` is een optionele callback (doel, match, drempel, boxnaam) die
    elke zoekactie meekrijgt — de tracer hangt daaraan, zodat ook *missers*
    worden vastgelegd ("knop stond er, score net te laag" was bij meerdere
    incidenten het ontbrekende bewijs).
    """

    def __init__(self, img_ruw, targets: TemplateMatcher,
                 clf: ScreenClassifier, engine: str, op_zoek=None) -> None:
        self.img, self.schaal = normaliseer(img_ruw)
        self.targets = targets
        self.clf = clf
        self.engine = engine
        self._op_zoek = op_zoek
        self._woorden = None
        self._hoek = None
        self._anchor = None

    # ── afmetingen ──────────────────────────────────────────────────────
    @property
    def hoogte(self) -> int:
        return self.img.shape[0]

    @property
    def breedte(self) -> int:
        return self.img.shape[1]

    def echt(self, m: Match):
        """Frame-coördinaten -> echte schermcoördinaten (x, y, w, h)."""
        if self.schaal == 1.0:
            return m.x, m.y, m.w, m.h
        return (round(m.x * self.schaal), round(m.y * self.schaal),
                round(m.w * self.schaal), round(m.h * self.schaal))

    # ── OCR ─────────────────────────────────────────────────────────────
    def woorden(self):
        """Eén RapidOCR-pas per frame (handoff 25/7: hetzelfde beeld ging
        2-4x los door OCR — de hoofdoorzaak van de gepercipieerde traagheid).
        Alle checks op ditzelfde frame delen deze pas."""
        if self._woorden is None:
            try:
                self._woorden = ocr.read_words(self.img, self.engine)
            except Exception:  # noqa: BLE001
                self._woorden = []
        return self._woorden

    def heeft_woorden(self) -> bool:
        """Is de volle OCR-pas al gedaan voor dit frame?

        Sommige checks zijn alleen de moeite als de pas er tóch al ligt
        (datum-throttle, RR-trigger): dan zijn ze gratis in plaats van een
        extra pas van 1-5 seconden.
        """
        return self._woorden is not None

    def hoek_woorden(self):
        """Snelpad voor de hoek-knop (26/7): OCR alleen de rechterbovenhoek,
        2x opgeschaald — RapidOCR mangelt kleine crops, opschalen ondervangt
        dat. Ligt er al een volledige pas, gebruik die gratis."""
        if self._woorden is not None:
            return self._woorden
        if self._hoek is not None:
            return self._hoek
        h, w = self.img.shape[:2]
        y2, x1 = int(h * 0.10), int(w * 0.75)
        crop = cv2.resize(self.img[0:y2, x1:], None, fx=2.0, fy=2.0,
                          interpolation=cv2.INTER_CUBIC)
        try:
            ruw = ocr.read_words(crop, self.engine)
        except Exception:  # noqa: BLE001
            return []
        self._hoek = [ocr.Word(t.text, t.x // 2 + x1, t.y // 2,
                               t.w // 2, t.h // 2, t.conf) for t in ruw]
        return self._hoek

    # ── classificatie ───────────────────────────────────────────────────
    def anchor(self):
        if self._anchor is None:
            self._anchor = self.clf.classify(self.img, lambda _i: self.woorden())
        return self._anchor

    @property
    def scherm(self):
        return self.anchor().screen

    @property
    def label(self) -> str:
        a = self.anchor()
        return a.label or a.screen.value

    # ── targets ─────────────────────────────────────────────────────────
    def zoek(self, doel: str, drempel: float | None = None, box=None):
        """Target zoeken; met `box` (y1, y2, x1, x2) alleen in die crop —
        coördinaten komen terug in volle-frame-ruimte."""
        if box is not None:
            y1, y2, x1, x2 = box
            m = self.targets.match_one(self.img[y1:y2, x1:x2], doel)
            if m is not None:
                m = Match(m.label, m.x + x1, m.y + y1, m.w, m.h, m.score)
        else:
            m = self.targets.match_one(self.img, doel)
        eis = drempel if drempel is not None else self.targets.threshold
        raak = m if (m is not None and m.score >= eis) else None
        if self._op_zoek is not None:
            self._op_zoek(doel, raak if raak is not None else m, eis,
                          BOX_NAMEN.get(box, "" if box is None else str(box)))
        return raak

    def zoek_continue(self):
        # strenger dan andere doelen: de "Messages"-knop heeft dezelfde
        # paarse knopvorm en matcht rond 0.86 — echte Continue-knoppen ~1.0
        return self.zoek("continue", 0.90, BOX_HOEK)

    def hoek_advance(self, extra_blokkeer=(), blokkeer=()):
        """OCR-fallback voor de hoek-knop rechtsboven, wiens label wisselt
        (Continue/News Site/Messages/...). Default-allow (Richard 24/7):
        elke leesbare labeltekst wordt geklikt, behalve commiterende acties
        (`blokkeer` + contextspecifieke `extra_blokkeer`) — die hebben hun
        eigen flow. Datum-/tijd-/badge-tokens tellen niet als label."""
        h, w = self.img.shape[:2]
        hoek = [t for t in self.hoek_woorden()
                if t.x > w * 0.78 and t.y < h * 0.09]
        label = [t for t in hoek
                 if not _HOEK_RUIS.search(t.text)
                 and t.text.strip().lower() not in _WEEKDAGEN
                 and len(t.text.strip()) >= 2]
        if not label:
            return None   # geen knoplabel leesbaar -> fail-safe: niet klikken
        tekst = " ".join(t.text.lower() for t in label)
        if any(b in tekst for b in (*blokkeer, *extra_blokkeer)):
            return None
        x1 = min(t.x for t in label)
        y1 = min(t.y for t in label)
        naam = "_".join(t.text.strip().lower() for t in label[:2])
        return Match(f"hoek_{naam}", x1, y1,
                     max(t.x + t.w for t in label) - x1,
                     max(t.y + t.h for t in label) - y1, 1.0)

    def voortgang(self, extra_blokkeer=(), blokkeer=()):
        """Doorklik-doel: eerst het snelle template, anders label-OCR."""
        return self.zoek_continue() or self.hoek_advance(extra_blokkeer,
                                                         blokkeer)

    # ── tekst ───────────────────────────────────────────────────────────
    def vind_zin(self, zin: str, box=None, mask=None):
        """Zoek een korte, vaste UI-zin via OCR (bv. "load game") en geef er
        een klikbare Match op terug.
        `box` = (x1, y1, x2, y2): beperk de zoekruimte — voor woorden die
        elders ook voorkomen. `mask` = bool-array: token telt alleen als zijn
        gebied grotendeels True is (bv. "wat veranderde na de rechtsklik" =
        het contextmenu). RapidOCR geeft hele regels als één token; staat de
        zin midden in een langere regel, dan klikken we op het tekst-segment
        (naar rato van tekenpositie), niet op de hele regel."""
        words = self.woorden()
        if box is not None:
            x1b, y1b, x2b, y2b = box
            words = [t for t in words
                     if x1b <= t.x <= x2b and y1b <= t.y <= y2b]
        if mask is not None:
            def bedekt(t):
                reg = mask[t.y:t.y + t.h, t.x:t.x + t.w]
                return reg.size > 0 and reg.mean() > 0.5
            words = [t for t in words if bedekt(t)]
        laag = zin.lower()
        delen = laag.split()
        # 1) zin als geheel binnen één (regel-)token -> segment-klik
        for t in words:
            lo = t.text.lower()
            if laag not in lo:
                continue
            if len(lo) <= len(laag) + 4:
                return Match(f"zin_{'_'.join(delen)}", t.x, t.y, t.w, t.h, 1.0)
            i = lo.index(laag)
            x1 = t.x + int(t.w * i / len(lo))
            breed = max(int(t.w * len(laag) / len(lo)), 12)
            return Match(f"zin_{'_'.join(delen)}", x1, t.y, breed, t.h, 1.0)
        # 2) zin verspreid over losse woord-tokens op één rij
        kand = [t for t in words if any(d in t.text.lower() for d in delen)]
        for t in kand:
            cluster = [c for c in kand
                       if abs(c.y - t.y) < max(t.h, c.h) * 1.2
                       and abs(c.x - t.x) < self.img.shape[1] * 0.20]
            tekst = " ".join(c.text.lower()
                             for c in sorted(cluster, key=lambda c: c.x))
            if all(d in tekst for d in delen):
                x1 = min(c.x for c in cluster)
                y1 = min(c.y for c in cluster)
                return Match(f"zin_{'_'.join(delen)}", x1, y1,
                             max(c.x + c.w for c in cluster) - x1,
                             max(c.y + c.h for c in cluster) - y1, 1.0)
        return None
