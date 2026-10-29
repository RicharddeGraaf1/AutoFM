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

import cv2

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


def lees_woorden_tegels(image, engine: str, kols: int = 2, rijen: int = 2,
                        overlap: float = 0.15):
    """OCR in overlappende tegels i.p.v. één pas over het hele frame.

    Waarom (22/8, gemiste uitslag Valencia 1-0 Ajax): RapidOCR schaalt het
    aangeboden beeld naar zijn eigen resolutie, dus op een 1920px-breed
    frame verdwijnt kleine tekst. Gemeten op datzelfde frame: full-frame
    vond 4 van de 6 scores in de fixtures-widget (juist de Ajax-regel niet),
    2x2-tegels alle 6. Meer tegels leverden niets extra's op, alleen tijd.

    Coördinaten komen terug in volle-frame-ruimte; tokens die door de
    overlap dubbel gezien worden, worden ontdubbeld op (tekst, positie)."""
    h, w = image.shape[:2]
    tw, th = w // kols, h // rijen
    ov_x, ov_y = int(tw * overlap), int(th * overlap)
    uniek: dict[tuple[str, int, int], ocr.Word] = {}
    for r in range(rijen):
        for c in range(kols):
            x1, x2 = max(0, c * tw - ov_x), min(w, (c + 1) * tw + ov_x)
            y1, y2 = max(0, r * th - ov_y), min(h, (r + 1) * th + ov_y)
            try:
                ruw = ocr.read_words(image[y1:y2, x1:x2], engine)
            except Exception:  # noqa: BLE001
                continue
            for t in ruw:
                x, y = t.x + x1, t.y + y1
                # raster van 10px: hetzelfde token uit twee tegels valt samen
                sleutel = (t.text.strip(), x // 10, y // 10)
                if sleutel not in uniek:
                    uniek[sleutel] = ocr.Word(t.text, x, y, t.w, t.h, t.conf)
    return list(uniek.values())


def lees_uitslagen(image, engine: str, namen: tuple[str, ...] = (),
                   woorden=None, grondig: bool = False):
    """Uitslagen van 'onze' clubs op het Match Day-/competitie-overzicht
    (volledige clubnamen, bv. `FC Twente  2 - 5  PSV`). In de delegatie-
    first-flow verschijnt het Full-Time Report nooit — dit overzicht wél
    (handoff 25/7). → lijst van (clubnaam, (eigen, tegen), regeltekst).

    Alleen één-token-scores ("2 - 5") tellen; losse cijfers worden hier
    bewust NIET gepaard — de Pld/Pts-kolommen van de ranglijst ernaast
    zouden anders spookuitslagen opleveren.

    `woorden` = al gelezen OCR-tokens (season_loop deelt zijn cache).
    `grondig` = vind de gewone pas niets, doe dan een tegel-scan (duurder,
    maar leest kleine scores die full-frame kwijtraakt — zie
    lees_woorden_tegels)."""
    h, w = image.shape[:2]
    if woorden is not None:
        words = woorden
    else:
        try:
            words = ocr.read_words(image, engine)
        except Exception:  # noqa: BLE001
            words = []
    res = _koppel_uitslagen(words, w, namen)
    if not res and grondig:
        res = _koppel_uitslagen(lees_woorden_tegels(image, engine), w, namen)
    return res


def _is_clubcel(tekst: str) -> bool:
    """Ziet dit token eruit als een clubnaam-cel i.p.v. lopende tekst?

    Handoff 22/8: de tegel-scan pikte een nieuwskop op — "Ajax had their
    midfield to thank on a cold and" stond naast een "0-3" uit diezelfde
    alinea, en omdat "Ajax" er als substring in zat werd dat een nederlaag
    mét herlaad. Een echte tabel-/scorebordcel is kort en telt hooguit een
    paar woorden; een zin niet."""
    t = tekst.strip()
    return 0 < len(t) <= 28 and len(t.split()) <= 4


def _dekt(naam: str, cel: str, drempel: float = 0.45) -> bool:
    """Beslaat de clubnaam een substantieel deel van de cel?

    "Valencia" in "Valencia<badge>" haalt ~0.89; "Ajax" in een halve zin
    blijft ver onder de drempel. Tweede zeef naast _is_clubcel()."""
    schoon = cel.strip()
    return bool(schoon) and len(naam) / len(schoon) >= drempel


def _koppel_uitslagen(words, w: int, namen: tuple[str, ...]):
    """Score-tokens aan clubnamen links/rechts op dezelfde rij koppelen."""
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
        if not (_is_clubcel(lt) and _is_clubcel(rt)):
            continue  # lopende tekst naast een score = geen uitslagrij
        for naam in namen:
            pat = re.compile(rf"\b{re.escape(naam)}\b", re.IGNORECASE)
            if pat.search(lt) and _dekt(naam, lt):
                res.append((naam, (g1, g2), f"{lt} {g1}-{g2} {rt}"))
            elif pat.search(rt) and _dekt(naam, rt):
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


# ── Uitslag uit de fixture-lijst (Richards voorstel, 23-08-2026) ─────────
# Het idee: in een fixture-lijst zet FM een gekleurde bol bij elke gespeelde
# wedstrijd, en die beantwoordt precies de vraag die save-scum stelt — goed
# of slecht — zonder clubnamen te matchen. Dat vervangt een hele bugfamilie
# (afgekapte namen "FC Tw...", nieuwsproza met "Ajax" erin, ranglijst-
# kolommen die als score parsen).
#
# **De grens ervan, gemeten 24-08-2026.** De oorspronkelijke aanname was:
# "een fixture-lijst is de lijst van de EIGEN club, dus elke regel is per
# definitie een eigen wedstrijd". Op een willekeurig scherm is dat onwaar:
#   - op `breaking_news` staat een competitiebrede speelrondelijst
#     (`Arsenal [wapen] 0-1 [wapen] Ajax`), en de bol die we meten is dan
#     een clubwapen;
#   - in een opposition report staat de "Fixture Schedule" van de
#     tégenstander, met bollen die vanuit diens perspectief gekleurd zijn —
#     compleet met eigen clublogo linksboven en een keurige "Fixture"-kop.
# Uit de pixels valt niet af te leiden wíens lijst je leest. Daarom filteren
# de zeven hieronder alleen het grofste eruit en beslist de lus zelf waar
# deze functie überhaupt op losgelaten mag worden (season_loop: alleen op
# het cluboverzicht waar hij zelf naartoe genavigeerd is).
#
# Gemeten op echte frames (23/8, FC Twente-seizoen):
#   winst   hue 57-65, gevulde bol   (173-183 verzadigde pixels)
#   gelijk  hue 11-13, halve bol     (136-138)
#   verlies hue 176-178, hol rondje  (87)
#   let op: een geselecteerde (paars gehighlighte) rij geeft hue ~130 met
#   ~2640 pixels — dat is de highlight, niet de bol.
_MAX_BOLPIXELS = 250   # daarboven kijken we naar een highlight of een wapen
_MIN_BOLPIXELS = 8
# Een resultaatbol is één kleur; een clubwapen niet. Gemeten op de
# competitie-widget van 24/8: het Crvena-zvezda-wapen gaf hue-spreiding 178
# (p90-p10) en het Arsenal-wapen 177, terwijl echte bollen op 0-4 zitten.
# Zonder deze eis werd een rood wapen als "verlies" gelezen en wilde de lus
# een gewonnen Champions League-wedstrijd herladen.
_MAX_HUESPREIDING = 12

_FIXTURE_SCORE = re.compile(r"^[●○◖◗O0]?\s*(\d{1,2})\s*[-–]\s*(\d{1,2})$")


def _bolkleur(image, t):
    """Mediane tint van de bol bij een score-token, of (None, n).

    Meet van net links van het token tot en met het token zelf: bij een
    gelijkspel leest de OCR de halve bol namelijk mee als teken ('01-1'),
    en dan valt hij buiten een crop die alleen links kijkt.
    """
    import numpy as np
    h = image.shape[0]
    y0, y1 = max(0, t.y - 6), min(h, t.y + t.h + 6)
    x0, x1 = max(0, t.x - 36), min(image.shape[1], t.x + t.w + 4)
    hsv = cv2.cvtColor(image[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    m = (hsv[:, :, 1] > 90) & (hsv[:, :, 2] > 90)
    n = int(m.sum())
    if n < _MIN_BOLPIXELS or n > _MAX_BOLPIXELS:
        return None, n
    hues = hsv[:, :, 0][m]
    spreiding = float(np.percentile(hues, 90) - np.percentile(hues, 10))
    if spreiding > _MAX_HUESPREIDING:
        return None, n      # meerkleurig → clubwapen/foto, geen bol
    return int(np.median(hues)), n


def _resultaat_uit_tint(hue) -> str | None:
    if hue is None:
        return None
    if hue < 10 or hue > 170:
        return "verlies"
    if hue < 35:
        return "gelijk"
    if hue < 85:
        return "winst"
    return None            # blauw/paars = highlight of iets anders


_MIN_NAAMLETTERS = 2
# Hoe ver boven een regel de widget-kop mag staan, en hoe ver de regel er
# horizontaal van af mag liggen (genormaliseerde 1936x1048-ruimte).
_KOP_HOOGTE = 420
_KOP_BREEDTE = 320


def _onder_fixturekop(words, t) -> bool:
    """Staat deze regel in een widget met een "Fixtures"-kop erboven?

    De hele route leunt op één aanname: *dit is een wedstrijdlijst*. Zonder
    die eis leest hij ook scores uit nieuwsproza en uit ranglijstkolommen —
    gemeten 24/8: van veertien oordelen op willekeurige schermen waren er
    zeker vier onzin ("verlies 9-1" op een competitieoverzicht, een kale
    "4-1" uit een krantenkop). Een kleurbol vlak bij een cijferpaar is
    domweg te weinig bewijs; de kop is het enige signaal dat zegt dat we
    naar een lijst kijken en niet naar een verhaal.
    """
    for u in words:
        if "fixture" not in u.text.lower():
            continue
        if 0 <= t.y - u.y <= _KOP_HOOGTE and abs(u.x - t.x) <= _KOP_BREEDTE:
            return True
    return False


def _twee_clubs(words, t, breedte: int) -> bool:
    """Staat er zowel links áls rechts van de score een naam? Dan is dit een
    competitie-speelrondelijst, geen eigen-clublijst.

    De eigen fixture-lijst zet de tegenstander links van de score en verder
    niets; de speelrondelijst zet twee clubs met twee wapens om de score
    heen (gemeten op de UCL-widget van 24/8: `Arsenal [wapen] 0-1 [wapen]
    Ajax`). Dat verschil is het enige harde signaal dat "deze regel gaat
    niet over ons" — en zonder die test las de lus Crvena 0-2 R. Madrid als
    een eigen nederlaag en wilde ze Ajax' gewonnen wedstrijd herladen.
    """
    rij = max(t.h, 12) * 1.2
    grens = breedte * 0.14
    for u in words:
        if abs(u.y - t.y) >= rij or u.x <= t.x + t.w:
            continue
        if u.x - (t.x + t.w) >= grens:
            continue
        letters = sum(c.isalpha() for c in u.text)
        if letters >= _MIN_NAAMLETTERS:
            return True
    return False


def lees_laatste_fixture(image, engine: str, woorden=None):
    """Laatst gespeelde wedstrijd uit een fixture-lijst/-widget.

    → (resultaat, (thuis, uit), regeltekst) met resultaat in
    {"winst", "verlies", "gelijk"}, of None als er niets bruikbaars staat.

    Gespeelde regels hebben een gekleurde bol; nog te spelen regels tonen
    een tijd en dus geen bol. De onderste regel mét bol is de meest recente.
    Score en kleur controleren elkaar: X == Y hoort 'gelijk' te zijn, en
    wijkt dat af dan geven we niets terug in plaats van te gokken.
    """
    try:
        words = woorden if woorden is not None else ocr.read_words(image, engine)
    except Exception:  # noqa: BLE001
        return None
    kandidaten = []
    for t in words:
        m = _FIXTURE_SCORE.match(t.text.strip())
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2))
        if a > 9 or b > 9:          # ranglijst-/statistiekkolom
            continue
        hue, n = _bolkleur(image, t)
        res = _resultaat_uit_tint(hue)
        if res is None:
            continue
        if (a == b) != (res == "gelijk"):
            continue                # kleur en score spreken elkaar tegen
        if _twee_clubs(words, t, image.shape[1]):
            continue                # speelrondelijst: niet onze wedstrijd
        if not _onder_fixturekop(words, t):
            continue                # geen wedstrijdlijst: geen oordeel
        kandidaten.append((t.y, t.x, res, (a, b), t.text.strip()))
    if not kandidaten:
        return None
    kandidaten.sort()               # op y: de onderste is de recentste
    _y, _x, res, score, tekst = kandidaten[-1]
    return res, score, f"{tekst} ({res})"
