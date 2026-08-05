"""Fase 2/3 — Seizoenslus, delegatie-first (besluit 2026-07-22).

De bot speelt wedstrijden niet zelf: FM's eigen delegatie doet het zware werk
via per-gebeurtenis-knoppen. De "grote vier" van Richard (2026-07-23):

  1. wedstrijddag        → Quick Pick + pre-match save + Instant Result
  2. persco-inboxitem    → "Send Assistant"
  3. scouting-klaar-item → rechtsklik-flow: nog 4 wedstrijden de pool in
  4. indiv. training     → periodieke praise-ronde bij rating > 8.0

Plus save-scum: uitslag lezen van het Match Day-overzicht en bij een slechte
uitslag de pre-match save zelf herladen via het FM-menu.
Kern-principe (Richard, 2026-07-24): NIET per scherm interpreteren —
op élk scherm dat niet expliciet een eigen flow of oordeel heeft gewoon de
hoek-knop rechtsboven drukken tot we bij een wedstrijd zijn. Plus de
transferraam-guard: een paar dagen vóór het raam stoppen + notificeren.
"""
from __future__ import annotations

import json
import re
import time
from datetime import date
from pathlib import Path

from autofm import notify, safety
from autofm.config import load_settings, load_style
from autofm.perception import capture, ocr
from autofm.perception.screens import Anchor, Screen, ScreenClassifier
from autofm.perception.templates import Match, TemplateMatcher
from autofm.perception.uitslag import lees_uitslag, lees_uitslagen

# De hoek-knop rechtsboven is FM's "ga door"-knop; zijn label wisselt per
# context. Besluit Richard 2026-07-24: standaard klikken (default-allow),
# tenzij het label een commiterende actie noemt die een eigen flow heeft.
# De blacklist is CONTEXT-GEBONDEN (handoff 25/7): een blanket-"go to"
# blokkeerde óók "Go To Match Sun 14:30" op hub-schermen — dat is daar
# gewoon "spring naar wedstrijddag" en komt op team_selection uit (live
# geverifieerd door Richard), waarna de Instant Result-flow het overneemt.
# De lus liep daardoor vóór elke wedstrijd oneindig vast.
BLOKKEER_LABELS = ("attend", "instant result", "kick off", "start")
# Alleen op Team Selection zelf: dáár betekent "Go To Match" wél "start de
# live wedstrijd-ervaring" — precies wat delegatie-first niet wil.
BLOKKEER_OP_TEAM_SELECTION = ("go to match", "match day")
# Hoek-tokens die géén knoplabel zijn: datum/tijd/badge (bevatten cijfers)
# en weekdag-afkortingen uit het datumvak naast de knop.
_HOEK_RUIS = re.compile(r"\d")
_WEEKDAGEN = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}

# Vaste zoekregio's (venster 1920×1080) als (y1, y2, x1, x2): matchTemplate
# op een crop is 5-10× goedkoper dan full-frame, en deze UI-elementen staan
# altijd op dezelfde plek (performance-ronde 26/7, optie 3). Ruim genomen.
BOX_HOEK = (0, 130, 1300, 1920)     # hoek-knop (Continue/News Site/...)
BOX_IR = (20, 130, 1330, 1660)      # Instant Result-knop in de topbalk
BOX_QP = (150, 300, 1590, 1900)     # Quick Pick (beide render-varianten)
BOX_POPUP = (120, 340, 1350, 1580)  # ×-kruisje van modals: Processing-popup
# (~y190) én FM Menu (~y290) — beide gecentreerd, × rechtsboven in de modal
BOX_SEL_OK = (500, 700, 800, 1120)  # Ok-knop van de selectiepopup ("[speler]
# cannot be registered for this match"), gecentreerde dialoog (~963, 604)

# Vensters openen op 1 juli (zomer) en 1 januari (winter).
_RAAM_STARTS = ((7, 1), (1, 1))

# Afgehandelde scouting-spelers, persistent over proces-herstarts (handoff
# 25/7: sidebar-items verdwijnen niet vanzelf en een in-memory set is na elke
# ronde leeg → drie verschillende hertoewijzings-faalwijzen in één run).
# Veilig i.c.m. save-scum: de pre-match save is altijd van ná de
# inbox-verwerking, dus een herlaad draait geen toewijzing terug.
# Handmatig een véél oudere save laden? Dan dit bestand even weggooien.
_SCOUT_DB = Path("logs/scout_klaar.json")


def _laad_scout_db() -> tuple[set[str], dict[str, int]]:
    """→ (klaar, faalteller). Leest ook het oude formaat (kale lijst)."""
    try:
        data = json.loads(_SCOUT_DB.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 — geen/kapot bestand = schone lei
        return set(), {}
    if isinstance(data, list):  # oud formaat (t/m 25/7)
        return set(data), {}
    return set(data.get("klaar", [])), dict(data.get("falen", {}))


def _bewaar_scout_db(klaar: set[str], falen: dict[str, int]) -> None:
    try:
        _SCOUT_DB.parent.mkdir(parents=True, exist_ok=True)
        _SCOUT_DB.write_text(
            json.dumps({"klaar": sorted(klaar), "falen": falen},
                       ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:  # noqa: BLE001 — persistentie mag de lus nooit breken
        pass


# Praise-geheugen, persistent over runs (handoff 26-27/7): de datum van de
# laatste kijk-ronde plus PER SPELER de laatst-geprezen in-game datum, zodat
# het interval per speler afdwingbaar is en de ronde niet elke keer dezelfde
# (net geprezen / in FM-afkoeling zittende) spelers opnieuw probeert.
_PRAISE_DB = Path("logs/laatste_praise.json")


def _laad_praise_db() -> tuple[date | None, dict[str, str]]:
    """→ (laatste ronde-datum, {spelersleutel: iso-datum}). Leest ook het
    oude formaat (alleen {"datum": ...})."""
    try:
        data = json.loads(_PRAISE_DB.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None, {}
    try:
        ronde = date.fromisoformat(data.get("ronde") or data.get("datum"))
    except Exception:  # noqa: BLE001
        ronde = None
    return ronde, dict(data.get("spelers", {}))


def _bewaar_praise_db(ronde: date | None, spelers: dict[str, str]) -> None:
    try:
        _PRAISE_DB.parent.mkdir(parents=True, exist_ok=True)
        _PRAISE_DB.write_text(
            json.dumps({"ronde": ronde.isoformat() if ronde else None,
                        "spelers": spelers}, ensure_ascii=False, indent=1),
            encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def dagen_tot_transferraam(d: date) -> int:
    """Dagen tot de eerstvolgende raam-opening (0 = vandaag open)."""
    kandidaten = []
    for jaar in (d.year, d.year + 1):
        for maand, dag in _RAAM_STARTS:
            start = date(jaar, maand, dag)
            if start >= d:
                kandidaten.append((start - d).days)
    return min(kandidaten)


# Er is bewust GEEN lijst van "veilige" schermen meer (Richard, 24/7): elk
# scherm zonder eigen flow (wedstrijddag, inbox-regels, save-scum) en zonder
# oordeel-vereiste valt terug op de hoek-knop. Alleen deze lijst blijft:
# oordeel nodig → pauzeren + Richard via Telegram (nooit blind klikken).
MELD_EN_WACHT = {
    Screen.PLAYER_TALK,
    Screen.TEAM_TALK,
    Screen.PRESS_CONFERENCE,   # hoort niet voor te komen: persco gaat via Send Assistant
    Screen.TRANSFER_RELATED,
    Screen.SUBSTITUTION,
    Screen.IN_MATCH,           # onverwacht in delegatie-modus
}


def run_season(duur_s: float | None = None, interval: float = 1.0) -> int:
    """Onbeheerde seizoenslus. F12 stopt; transferraam-guard stopt vanzelf."""
    import cv2

    settings = load_settings()
    style = load_style()
    s = settings["safety"]
    titel = settings.get("game", {}).get("window_title", "Football Manager")
    engine = settings.get("perception", {}).get("ocr_engine") or "rapid"
    stop_dagen = int(style.get("guardrails", {}).get("stop_dagen_voor_transferraam", 3))
    team_codes = tuple(t.get("team_code", "") for t in
                       settings.get("game", {}).get("teams", []) if t.get("team_code"))
    # per-team: bij welke codes/namen telt een gelijkspel ook als herlaad-trigger
    scum_gelijk = {t["team_code"] for t in settings.get("game", {}).get("teams", [])
                   if t.get("team_code") and t.get("scum_bij_gelijkspel")}
    team_namen = tuple(t.get("naam", "") for t in
                       settings.get("game", {}).get("teams", []) if t.get("naam"))
    scum_gelijk_namen = {t["naam"] for t in settings.get("game", {}).get("teams", [])
                         if t.get("naam") and t.get("scum_bij_gelijkspel")}
    scum = style.get("save_scum", {})
    scum_aan = bool(scum.get("toegestaan")) \
        and bool(scum.get("trigger_details", {}).get("nederlaag", True))
    scum_max = scum.get("max_retries_per_wedstrijd")  # None = onbeperkt
    quick_pick_aan = style.get("opstelling", {}).get("bron", "handmatig") == "quick_pick"
    it = style.get("individuele_training", {})
    praise_drempel = float(it.get("praise_drempel", 8.0))
    praise_interval = int(it.get("praise_interval_dagen", 30))  # per speler
    praise_ronde_interval = int(it.get("ronde_interval_dagen", 7))
    rr = style.get("response_required", {})
    rr_voorkeur = [str(k).lower() for k in rr.get("voorkeur", [])]

    kill = safety.KillSwitch(s.get("kill_switch_hotkey", "f12"))
    kill.arm()
    backup = safety.backup_save(
        s["save_dir"], s["backup_dir"], s.get("save_glob", "*.fm"), s.get("ignore_saves")
    )
    print(f"Backup vooraf: {backup}" if backup else "LET OP: geen save gevonden voor backup.")

    from autofm.action.input import Actor

    actor = Actor(kill)
    clf = ScreenClassifier(settings)
    targets = TemplateMatcher("assets/targets", threshold=0.80)
    notifier = notify.from_settings(settings)

    def meld(tekst: str, shot=None) -> None:
        """Directe Telegram-melding — alléén nog voor dingen die Richards
        aandacht vragen (Richard 26/7: compact). Screenshots gaan alleen
        naar logs/ (szn_meld_*), nooit meer mee naar Telegram; voortgang en
        successen komen niet hier maar in de eindsamenvatting van de run."""
        print(f"  {tekst}")
        if shot is not None:
            safety.log_screenshot(shot, s["screenshot_log_dir"],
                                  label="szn_meld")
        if notifier is not None:
            notifier.melden(tekst)

    # verzamelaars voor de eindsamenvatting (Richard 26/7)
    t0 = time.monotonic()
    wedstrijd_log: list[tuple[str, bool]] = []  # (uitslagregel, savescum j/n)
    scoutings: list[str] = []                   # verlengde scouting (namen)
    praises: list[tuple[str, float]] = []       # appraisals (naam, rating)
    keuzes: list[str] = []                      # Response Required-keuzes
    persco_teller = 0

    _POSITIE_TOKEN = re.compile(r"^[A-Z]{1,3}(/[A-Z]{1,3})*$")

    def kort_naam(n: str) -> str:
        """'Pablo Aimar M/AM (C) Important Player' → 'Pablo Aimar'."""
        delen = []
        for t in n.split():
            if "(" in t or _POSITIE_TOKEN.match(t):
                break
            delen.append(t)
        return " ".join(delen) or n

    def stuur_samenvatting() -> None:
        """Eén compact eindbericht per run (Richard 26/7)."""
        mins = int((time.monotonic() - t0) / 60)
        regels = [f"🤖 Run beëindigd — ⏱ {mins} min, "
                  f"{wedstrijden} wedstrijd(en) gestart"]
        if wedstrijd_log:
            regels.append("⚽ Gespeelde wedstrijden:")
            regels += [f"• {r} — savescum: {'ja' if scum_j else 'nee'}"
                       for r, scum_j in wedstrijd_log]
        ongelezen = wedstrijden - sum(1 for r, _ in wedstrijd_log
                                      if not r.startswith("uitslag "))
        if ongelezen > 0:
            # nooit stilzwijgend uitslagen missen (handoff 27/7): de teller
            # en de gelezen uitslagen kunnen uit de pas lopen als de run
            # eindigt vóór het resultaatscherm
            regels.append(f"⚠️ Van {ongelezen} gestarte wedstrijd(en) is de "
                          f"uitslag niet gelezen — check de save even.")
        if scoutings:
            regels.append("🔭 Verlengde scouting: " + ", ".join(scoutings))
        if praises:
            regels.append("🏋️ Appraisals: " + ", ".join(
                f"{n} ({r:g})" for n, r in praises))
        if keuzes:
            regels.append("🧭 Keuzes (Response Required): " + ", ".join(keuzes))
        if persco_teller:
            regels.append(f"🎙 Persco's naar de assistent: {persco_teller}")
        if len(regels) == 1:
            regels.append("Alleen doorgeklikt — geen bijzonderheden.")
        tekst = "\n".join(regels)
        print(tekst)
        if notifier is not None:
            notifier.melden(tekst)

    def fm_voor() -> bool:
        return titel.lower() in capture.foreground_title().lower()

    _ocr_cache: dict = {"img": None, "words": []}

    def lees_woorden(img):
        """Eén RapidOCR-pas per frame (handoff 25/7: hetzelfde beeld ging
        2-4x los door OCR — de hoofdoorzaak van de gepercipieerde traagheid).
        Array-identiteit is de cachesleutel; elke verse capture krijgt dus
        precies één pas, en alle checks op datzelfde frame delen die."""
        if _ocr_cache["img"] is not img:
            try:
                _ocr_cache["words"] = ocr.read_words(img, engine)
            except Exception:  # noqa: BLE001
                _ocr_cache["words"] = []
            _ocr_cache["img"] = img
        return _ocr_cache["words"]

    _hoek_cache: dict = {"img": None, "words": []}

    def lees_hoek_woorden(img):
        """Snelpad voor de hoek-knop (26/7, optie 5): OCR alleen de
        rechterbovenhoek, 2× opgeschaald — RapidOCR mangelt kleine crops,
        opschalen ondervangt dat. Ligt er voor dit frame al een volledige
        pas (bv. op INBOX), gebruik die gratis. Coördinaten worden terug
        naar volle-frame-ruimte gerekend. Eigen cache op array-identiteit
        (27/7): de RR-banner-check én hoek_advance lezen dezelfde hoek."""
        if _ocr_cache["img"] is img:
            return _ocr_cache["words"]
        if _hoek_cache["img"] is img:
            return _hoek_cache["words"]
        h, w = img.shape[:2]
        y2, x1 = int(h * 0.10), int(w * 0.75)
        crop = cv2.resize(img[0:y2, x1:], None, fx=2.0, fy=2.0,
                          interpolation=cv2.INTER_CUBIC)
        try:
            ruw = ocr.read_words(crop, engine)
        except Exception:  # noqa: BLE001
            return []
        _hoek_cache["words"] = [ocr.Word(t.text, t.x // 2 + x1, t.y // 2,
                                         t.w // 2, t.h // 2, t.conf)
                                for t in ruw]
        _hoek_cache["img"] = img
        return _hoek_cache["words"]

    def klik(m, regio) -> None:
        actor.click_anchor(Anchor(Screen.UNKNOWN, regio["left"] + m.x,
                                  regio["top"] + m.y, m.w, m.h, m.score))

    def rechtsklik(m, regio) -> None:
        actor.right_click_anchor(Anchor(Screen.UNKNOWN, regio["left"] + m.x,
                                        regio["top"] + m.y, m.w, m.h, m.score))

    def klik_indien_voor(m, regio, wat: str) -> bool:
        """Klik het doel als FM in de voorgrond staat; True = geklikt.

        Zo niet: níet klikken, en `prev` wissen zodat de frame-diff-check de
        volgende tick niet overslaat — anders wordt één gemiste kans op een
        stilstaand scherm permanent. Tijdens meespeelsessies is VS Code
        structureel het actieve venster (Richard chat over dezelfde sessie);
        'wel doel, niet voorgrond' werd eerder ten onrechte gemeld én
        vastgezet als 'geen doel gevonden' (handoff-bug 23/7)."""
        nonlocal prev
        if not fm_voor():
            prev = None
            if "geen_voorgrond" not in gemeld:
                gemeld.add("geen_voorgrond")
                meld("🪟 Doel gevonden maar FM is niet het actieve venster — "
                     "ik klik zodra FM weer in de voorgrond staat.")
            return False
        print(f"    -> {wat}")
        klik(m, regio)
        return True

    def wacht_op_verandering(regio, oud, max_s: float = 1.2) -> bool:
        """Na een door-klik: wachten tot het scherm écht reageert i.p.v. een
        vaste sleep (26/7, optie 7) — meestal ~0.3s, nooit langer dan max_s.
        True = het scherm veranderde zichtbaar (de klik had effect)."""
        tot = time.monotonic() + max_s
        while time.monotonic() < tot:
            kill.check()
            time.sleep(0.15)
            nieuw = capture.grab(regio)
            if nieuw.shape != oud.shape \
                    or cv2.absdiff(nieuw, oud).mean() >= 2.0:
                return True
        return False

    def door_klik(knop, regio, img) -> None:
        """Doorklik mét effect-verificatie (27/7: de lus klikte 19 min lang
        hoek-knoppen zonder enige schermverandering — een openstaande modal
        blokkeert alle kliks op wat eronder ligt, en 'Address Injury' bleef
        eindeloos herhaald). Drie keer op rij hetzelfde label zonder
        zichtbaar effect → één ✋-melding met screenshot als bewijs; het
        klikken zelf gaat door (onschadelijk, en zodra de blokkade weg is
        loopt het vanzelf verder)."""
        nonlocal dood_label, dode_kliks
        if not klik_indien_voor(knop, regio, f"door ({knop.label})"):
            return
        if wacht_op_verandering(regio, img):
            dood_label, dode_kliks = None, 0
            return
        if knop.label == dood_label:
            dode_kliks += 1
        else:
            dood_label, dode_kliks = knop.label, 1
        if dode_kliks == 3:
            meld(f"✋ Ik klik '{knop.label}' maar het scherm verandert niet "
                 f"(3× op rij) — waarschijnlijk blokkeert een popup/dialoog "
                 f"de klik, of doet de knop niets. Kijk even mee; ik blijf "
                 f"het rustig proberen.", shot=img)

    def zoek(img, doel: str, drempel: float | None = None, box=None):
        """Target zoeken; met `box` (y1, y2, x1, x2) alleen in die crop —
        coördinaten komen terug in volle-frame-ruimte."""
        if box is not None:
            y1, y2, x1, x2 = box
            m = targets.match_one(img[y1:y2, x1:x2], doel)
            if m is not None:
                m = Match(m.label, m.x + x1, m.y + y1, m.w, m.h, m.score)
        else:
            m = targets.match_one(img, doel)
        eis = drempel if drempel is not None else targets.threshold
        return m if (m is not None and m.score >= eis) else None

    def zoek_continue(img):
        # strenger dan andere doelen: de "Messages"-knop heeft dezelfde paarse
        # knopvorm en matcht rond 0.86 — echte Continue-knoppen scoren ~1.0
        return zoek(img, "continue", 0.90, BOX_HOEK)

    def hoek_advance(img, extra_blokkeer=()):
        """OCR-fallback voor de hoek-knop rechtsboven, wiens label wisselt
        (Continue/News Site/Messages/...). Default-allow (Richard 24/7):
        elke leesbare labeltekst in de hoek wordt geklikt, behálve
        commiterende acties (BLOKKEER_LABELS + contextspecifieke
        `extra_blokkeer`) — die hebben hun eigen flow. Datum-/tijd-/
        badge-tokens naast de knop tellen niet als label."""
        h, w = img.shape[:2]
        words = lees_hoek_woorden(img)
        hoek = [t for t in words if t.x > w * 0.78 and t.y < h * 0.09]
        label = [t for t in hoek
                 if not _HOEK_RUIS.search(t.text)
                 and t.text.strip().lower() not in _WEEKDAGEN
                 and len(t.text.strip()) >= 2]
        if not label:
            return None  # geen knoplabel leesbaar → fail-safe: niet klikken
        tekst = " ".join(t.text.lower() for t in label)
        if any(b in tekst for b in (*BLOKKEER_LABELS, *extra_blokkeer)):
            return None
        x1 = min(t.x for t in label)
        y1 = min(t.y for t in label)
        naam = "_".join(t.text.strip().lower() for t in label[:2])
        return Match(f"hoek_{naam}", x1, y1,
                     max(t.x + t.w for t in label) - x1,
                     max(t.y + t.h for t in label) - y1, 1.0)

    def voortgang(img, extra_blokkeer=()):
        """Doorklik-doel: eerst het snelle template, anders label-OCR."""
        return zoek_continue(img) or hoek_advance(img, extra_blokkeer)

    def vind_zin(img, zin: str, box=None, mask=None):
        """Zoek een korte, vaste UI-zin via OCR (bv. "load game") en geef er
        een klikbare Match op terug.
        `box` = (x1, y1, x2, y2): beperk de zoekruimte — voor woorden die
        elders ook voorkomen. `mask` = bool-array: token telt alleen als zijn
        gebied grotendeels True is (bv. "wat veranderde na de rechtsklik" =
        het contextmenu). RapidOCR geeft hele regels als één token; staat de
        zin midden in een langere regel, dan klikken we op het
        tekst-segment (naar rato van tekenpositie), niet op de hele regel."""
        words = lees_woorden(img)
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
        # 1) zin als geheel binnen één (regel-)token → segment-klik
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
                       and abs(c.x - t.x) < img.shape[1] * 0.20]
            tekst = " ".join(c.text.lower()
                             for c in sorted(cluster, key=lambda c: c.x))
            if all(d in tekst for d in delen):
                x1 = min(c.x for c in cluster)
                y1 = min(c.y for c in cluster)
                return Match(f"zin_{'_'.join(delen)}", x1, y1,
                             max(c.x + c.w for c in cluster) - x1,
                             max(c.y + c.h for c in cluster) - y1, 1.0)
        return None

    def herlaad_flow(regio) -> bool:
        """Save-scum: pre-match save terugladen via het FM-menu. Flow gevangen
        25/7 (grab_45-48): tandwiel → FM Menu-modal → "Load Game" → "No" op de
        eerst-opslaan-dialoog (Yes zou de mislukte staat bewaren!) → in de
        bestandsbrowser staat de bovenste save voorgeselecteerd — dat is
        altijd onze Ctrl+S-pre-match-save (meest recent) → "Load".
        True = laden ingezet; False = gestrand (al gemeld, Richard neemt over)."""
        # 1. tandwiel in de topbalk → FM Menu
        img = capture.grab(regio)
        m = zoek(img, "fm_menu")
        if m is None:
            meld("📉 Herlaadflow: tandwiel-icoon niet gevonden — herlaad "
                 "even handmatig (screenshot gelogd).", shot=img)
            return False
        if not klik_indien_voor(m, regio, "FM-menu (tandwiel)"):
            return False
        time.sleep(1.5)
        kill.check()
        # 2. "Load Game"-knop onderin de modal
        img = capture.grab(regio)
        safety.log_screenshot(img, s["screenshot_log_dir"], label="szn_scum_menu")
        m = zoek(img, "load_game") or vind_zin(img, "load game")
        if m is None:
            meld("📉 Herlaadflow: FM-menu open maar geen 'Load Game'-knop — "
                 "herlaad even handmatig (screenshot gelogd).", shot=img)
            return False
        if not klik_indien_voor(m, regio, "Load Game"):
            return False
        time.sleep(1.5)
        kill.check()
        # 3. "eerst opslaan?"-dialoog → No (kan overgeslagen worden als FM
        # hem niet toont)
        img = capture.grab(regio)
        m = zoek(img, "laad_nee")
        if m is not None:
            if not klik_indien_voor(m, regio, "No (niet eerst opslaan)"):
                return False
            time.sleep(1.5)
            kill.check()
            img = capture.grab(regio)
        # 4. bestandsbrowser: bovenste save is voorgeselecteerd → Load
        safety.log_screenshot(img, s["screenshot_log_dir"], label="szn_scum_load")
        m = zoek(img, "laad_load")
        if m is None:
            meld("📉 Herlaadflow: Load-knop niet gevonden in de "
                 "bestandsbrowser — kies de save even handmatig "
                 "(screenshot gelogd).", shot=img)
            return False
        if not klik_indien_voor(m, regio, "Load (bovenste save)"):
            return False
        time.sleep(8.0)  # laden duurt even; de lus pikt daarna vanzelf op
        return True

    _SCOUT_ZIN = re.compile(r"finished\s*scouting\s+(.+?)\.?\s*$", re.IGNORECASE)
    # sidebar-/lijsttitel: "Scouting Finished - <naam>" (andere volgorde dan
    # de berichttekst) — nodig om gelezen items alsnog open te klikken.
    # \s* overal: OCR eet soms de spaties op ('ScoutingFinished-XabiAlonso')
    _SCOUT_TITEL = re.compile(r"scouting\s*finished\s*[-–]\s*(.+?)\s*$",
                              re.IGNORECASE)

    def scout_sleutel(naam: str) -> str:
        """Zelfde speler, met of zonder OCR-spaties → zelfde sleutel."""
        return "scout_" + re.sub(r"\s+", "", naam).lower()

    def scout_naam(woorden):
        """Vind de spelersnaam-link in 'I have now finished scouting <naam>.'
        RapidOCR geeft de hele regel als één token; de naam-positie schatten
        we naar rato van tekenpositie binnen die regel. De kop/lijstregel
        ("Scouting Finished - <naam>") matcht bewust niet (andere volgorde)."""
        for t in woorden:
            m = _SCOUT_ZIN.search(t.text)
            if m is None:
                continue
            naam = m.group(1).strip()
            if not naam:
                continue
            lo = t.text
            i = m.start(1)
            x1 = t.x + int(t.w * i / len(lo))
            breed = max(int(t.w * len(naam) / len(lo)), 20)
            return naam, Match("scout_naam", x1, t.y, breed, t.h, 1.0)
        return None, None

    def scout_flow(regio, naam: str, doel) -> bool:
        """'Scouting Finished' → speler nog 4 wedstrijden de pool in (flow
        gevangen 25/7, grab_04-07): RECHTSklik op de naam-link (linksklik
        navigeert!) → Report → Assign to Scouting Pool → For 4 Matches.
        Menu-teksten worden alleen gezocht binnen het schermdeel dat ná de
        rechtsklik veranderd is — "Report" staat ook in de navbalk."""
        voor = capture.grab(regio)
        print(f"    -> rechtsklik '{naam}' (scouting-pool)")
        rechtsklik(doel, regio)
        time.sleep(1.0)
        for zin in ("report", "assign to scouting pool", "for 4 matches"):
            kill.check()
            img2 = capture.grab(regio)
            d = cv2.absdiff(voor, img2).max(axis=2)
            if (d > 40).sum() < 500:
                meld(f"🔭 Scouting-flow: geen contextmenu in beeld bij "
                     f"'{zin}' — doe {naam} even handmatig (4 wedstrijden).",
                     shot=img2)
                return False
            # zoek alleen in wat er sinds de rechtsklik bij kwam (het menu):
            # "report" staat ook in de berichttekst en de navbalk. Dilateren,
            # want donker menu op donkere achtergrond verschilt alleen op de
            # tekstpixels zelf.
            mask = cv2.dilate((d > 40).astype("uint8"),
                              cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9)))
            m = vind_zin(img2, zin, mask=mask > 0)
            if m is None:
                # al-bezig-signalen (wortel gevonden 26/7 via szn_meld-
                # screenshot): loopt er al een opdracht, dan toont het menu
                # grijs "Scouting In Progress" en bevat het Report-submenu
                # "Cancel Assignment" i.p.v. "Assign to Scouting Pool".
                # "Remove from Scouting Pool" (pool-variant) telt ook.
                al_bezig = (
                    vind_zin(img2, "scouting in progress",
                             mask=mask > 0) is not None
                    or vind_zin(img2, "cancel assignment",
                                mask=mask > 0) is not None
                    or (zin == "assign to scouting pool"
                        and vind_zin(img2, "scouting pool",
                                     mask=mask > 0) is not None))
                if al_bezig:
                    print(f"    {naam} wordt al gescout — niets te doen")
                    if fm_voor():
                        actor.press("esc")
                    return True
                meld(f"🔭 Scouting-flow gestrand bij '{zin}' — doe {naam} "
                     f"even handmatig (screenshot gelogd).", shot=img2)
                if fm_voor():
                    actor.press("esc")  # menu niet open laten hangen
                return False
            if not klik_indien_voor(m, regio, f"'{zin}'"):
                return False
            time.sleep(0.9)
        print(f"    🔭 {naam} → scouting-pool voor nog 4 wedstrijden")
        scoutings.append(naam)
        time.sleep(1.0)
        return True

    def response_keuze(img, regio, woorden) -> bool:
        """Generieke afhandeling van de rode "Response Required"-knoppenbalk
        onderaan een bericht (blessure/contract/personal issues — handoff
        26-27/7, drie meldingen met hetzelfde patroon): kies de eerste
        stijlprofiel-voorkeur die als knop aanwezig is. Blessures: specialist
        → physio, nooit injecties; verzoeken: declinen. True = gekozen."""
        h, w = img.shape[:2]
        for keuze in rr_voorkeur:
            m = vind_zin(img, keuze, (0, int(h * 0.80), w, h))
            if m is None:
                continue
            if klik_indien_voor(m, regio, f"Response Required → '{keuze}'"):
                keuzes.append(keuze)
                time.sleep(1.2)
                return True
            return None  # doel gevonden maar geen voorgrond → retry
        return False  # geen enkele voorkeur als knop aanwezig

    def response_afhandeling(img, regio, woorden) -> bool:
        """Rode "Response Required"-balk onderaan een geopend bericht: als
        die er staat, meteen de keuzemodule draaien. True = balk gezien en
        afgehandeld (deze tick is klaar). De hoek-banner met dezelfde tekst
        telt niet: die navigeert alleen — vandaar de onderrand-filter."""
        nonlocal prev
        balk = " ".join(t.text.lower() for t in woorden
                        if t.y > img.shape[0] * 0.80).replace(" ", "")
        if "responserequired" not in balk:
            return False
        r = response_keuze(img, regio, woorden)
        if r:
            prev = None  # gekozen → vers verder
        elif r is False:
            # geen bekende optie: één keer melden, dan wachten op Richard
            # (prev blijft → geen OCR-busyloop)
            if "response_wacht" not in gemeld:
                gemeld.add("response_wacht")
                meld("✋ Response Required-balk zonder bekende "
                     "voorkeursoptie — kies jij even? (screenshot gelogd)",
                     shot=img)
        # r is None: geen voorgrond — klik_indien_voor wiste prev
        return True

    def lees_ratings(img):
        """Individual Training-lijst → [(rating, naam, rij-Match)], zoals op
        het scherm (aflopend gesorteerd door FM zelf)."""
        h, w = img.shape[:2]
        words = lees_woorden(img)
        cijfers = [t for t in words
                   if re.match(r"^\d{1,2}[.,]\d{1,2}$", t.text.strip())
                   and w * 0.24 < t.x < w * 0.33 and t.y > h * 0.20]
        if not cijfers:
            return []

        # elk naam-token hoort bij precies één rating-rij: de dichtstbijzijnde
        # (puur y-nabijheid voegde twee opeenvolgende rijen samen tot spook-
        # spelers als "Andyvan der... Franck Ribery" — handoff 25/7)
        def midden(t):
            return t.y + t.h / 2.0

        toegewezen: dict[int, list] = {id(c): [] for c in cijfers}
        for t in words:
            if not (w * 0.11 < t.x < w * 0.20 and t.y > h * 0.20):
                continue
            beste = min(cijfers, key=lambda c: abs(midden(c) - midden(t)))
            if abs(midden(beste) - midden(t)) < max(beste.h, t.h) * 1.6:
                toegewezen[id(beste)].append(t)
        rijen = []
        for c in cijfers:
            namen = toegewezen[id(c)]
            if not namen:
                continue
            namen.sort(key=lambda t: (t.y, t.x))
            x1 = min(t.x for t in namen)
            y1 = min(t.y for t in namen)
            rijen.append((float(c.text.strip().replace(",", ".")),
                          " ".join(t.text for t in namen),
                          Match("speler_rij", x1, y1,
                                max(t.x + t.w for t in namen) - x1,
                                max(t.y + t.h for t in namen) - y1, 1.0)))
        rijen.sort(key=lambda r: -r[0])
        return rijen

    def praise_flow(regio) -> None:
        """Periodieke praise-ronde (flow gevangen 25/7, grab_11-21): navigeer
        naar Squad > Training > Individual Training, prijs elke speler met
        rating > praise_drempel (strikt: 8.00 telt niet) via Praise
        Training/Development → Quick Chat-optie → End Chat. Strandt een
        stap → melden en overslaan tot de volgende ronde."""
        w, h = regio["width"], regio["height"]
        for zin, box in (("squad", (0, 0, int(w * 0.58), int(h * 0.075))),
                         ("training", (0, int(h * 0.06), int(w * 0.75),
                                       int(h * 0.115))),
                         ("individual training", None)):
            kill.check()
            img2 = capture.grab(regio)
            m = vind_zin(img2, zin, box)
            if m is None:
                meld(f"🏋️ Praise-ronde: navigatiestap '{zin}' niet gevonden "
                     f"— sla deze ronde over (screenshot gelogd).", shot=img2)
                return
            if not klik_indien_voor(m, regio, f"nav '{zin}'"):
                return
            time.sleep(1.5)
        kill.check()
        img2 = capture.grab(regio)
        vandaag = laatste_datum or laatste_praise

        def speler_sleutel(n: str) -> str:
            return re.sub(r"[^a-z0-9]", "", kort_naam(n).lower())

        def in_afkoeling(sk: str) -> bool:
            iso = praise_spelers.get(sk)
            if not iso or vandaag is None:
                return False
            try:
                return (vandaag - date.fromisoformat(iso)).days \
                    < praise_interval
            except ValueError:
                return False

        # per-speler-interval (Richard 27/7, persistent): alleen spelers die
        # boven de drempel zitten ÉN aan de beurt zijn — scheelt de zinloze
        # klik-cycli op spelers die toch in FM's afkoeling zitten
        rijen = [(r, n, m, speler_sleutel(n))
                 for r, n, m in lees_ratings(img2) if r > praise_drempel]
        if not rijen:
            meld("🏋️ Praise-ronde: geen spelers boven de drempel gevonden "
                 "(of lijst niet leesbaar) — screenshot gelogd.", shot=img2)
            return
        due = [r for r in rijen if not in_afkoeling(r[3])]
        if not due:
            print("    🏋️ iedereen boven de drempel zit nog in afkoeling — "
                  "ronde klaar")
            return
        geprezen = 0
        missers = 0
        for rating, naam, rij, sk in due[:12]:  # vangnet tegen OCR-ruis
            kill.check()
            if not klik_indien_voor(rij, regio, f"selecteer {naam} ({rating:g})"):
                return
            time.sleep(1.2)
            img3 = capture.grab(regio)
            m = vind_zin(img3, "praise training",
                         (int(w * 0.72), int(h * 0.25), w, h))
            if m is None:
                # geen Praise-knop = vrijwel altijd FM's eigen afkoeling
                # (speler elders al geprezen, bv. na een goede wedstrijd):
                # noteer als "geprezen" zodat we 'm dit interval niet meer
                # proberen; pas afbreken bij vijf missers op rij (25/7)
                missers += 1
                if vandaag is not None:
                    praise_spelers[sk] = vandaag.isoformat()
                    _bewaar_praise_db(laatste_praise, praise_spelers)
                print(f"    🏋️ geen Praise-knop bij {naam} (afkoeling?) — "
                      f"overgeslagen en genoteerd")
                if missers >= 5:
                    print("    🏋️ vijf missers op rij — ronde afgebroken")
                    return
                continue
            missers = 0
            if not klik_indien_voor(m, regio, "Praise Training/Development"):
                return
            time.sleep(1.4)
            img4 = capture.grab(regio)
            opt = None
            for optzin in ("keep going", "keep it up", "really well",
                           "well done"):
                opt = vind_zin(img4, optzin,
                               (int(w * 0.55), int(h * 0.18), w, int(h * 0.9)))
                if opt is not None:
                    break
            if opt is None:
                meld(f"🏋️ Quick Chat zonder herkenbare praise-optie bij "
                     f"{naam} — ronde afgebroken (screenshot gelogd).",
                     shot=img4)
                if fm_voor():
                    actor.press("esc")
                return
            if not klik_indien_voor(opt, regio, "praise-optie"):
                return
            praises.append((kort_naam(naam), rating))
            if vandaag is not None:
                praise_spelers[sk] = vandaag.isoformat()
                _bewaar_praise_db(laatste_praise, praise_spelers)
            time.sleep(1.2)
            img5 = capture.grab(regio)
            ec = vind_zin(img5, "end chat")
            if ec is not None:
                klik_indien_voor(ec, regio, "End Chat")
            elif fm_voor():
                actor.press("esc")  # modal altijd sluiten
            time.sleep(1.0)
            geprezen += 1
        print(f"    🏋️ praise-ronde klaar: {geprezen} speler(s) geprezen")

    meld(f"🤖 Run gestart — {kill.hotkey} stopt; save-scum "
         f"{'aan' if scum_aan else 'uit'}; stopt {stop_dagen}d vóór het raam.")
    deadline = (time.monotonic() + duur_s) if duur_s else None
    prev = None
    vorig_label: str | None = None
    gemeld: set[str] = set()
    laatste_datum: date | None = None
    laatste_datum_check = 0.0           # throttle voor de datum-OCR (optie 1)
    laatste_praise, praise_spelers = _laad_praise_db()  # persistent (26-27/7)
    laatste_verwerkt = time.monotonic()  # watchdog tegen stille bevriezing
    ir_mislukt = 0                       # IR geklikt maar nooit gestart
    scout_open_pogingen: dict[str, int] = {}  # sidebar-item openklik-pogingen
    # persistent over runs: klaar = nooit opnieuw toewijzen; falen = na 3
    # gestrande runs opgeven i.p.v. eeuwig blijven proberen (handoff 26/7)
    scout_klaar, scout_falen = _laad_scout_db()
    wedstrijden = 0
    wedstrijd_net_gestart = False  # scum-check alleen op verse uitslagen —
    # het Match Day-overzicht toont anders dagen later nog dezelfde (oude)
    # uitslag en zou dan opnieuw een herlaad triggeren
    herlaad_pogingen = 0   # save-scum-retries voor de lopende wedstrijd
    scum_handwerk = False  # herladen bij Richard → niets aanklikken tot bekend scherm
    geen_doel_sinds: float | None = None  # sinds wanneer vindt de hoek-klik niets
    dood_label: str | None = None  # laatste doorklik-label zonder schermeffect
    dode_kliks = 0                 # aantal opeenvolgende effectloze kliks erop
    sel_ok_pogingen = 0            # selectiepopup-Ok's op dezelfde wedstrijddag

    try:
        while deadline is None or time.monotonic() < deadline:
            kill.check()
            regio = capture.window_region(titel)
            if regio is None or regio["width"] < 400 or regio["height"] < 300:
                if time.monotonic() - laatste_verwerkt > 600 \
                        and "watchdog" not in gemeld:
                    gemeld.add("watchdog")
                    meld("⏰ Al 10+ min geen (zichtbaar) FM-venster — "
                         "kijk even mee.")
                time.sleep(interval)
                continue
            if not fm_voor():
                # capture is een kale coördinaat-screenshot: ligt een ander
                # venster over FM heen, dan zouden we andermans pixels
                # classificeren (live gezien 25/7). Dus: FM niet gefocust →
                # niet kijken, niet klikken; vers beginnen zodra het terug is.
                prev = None
                if "geen_voorgrond" not in gemeld:
                    gemeld.add("geen_voorgrond")
                    meld("🪟 FM is niet het actieve venster — ik kijk en klik "
                         "pas weer zodra het focus heeft.")
                time.sleep(interval)
                continue
            if "geen_voorgrond" in gemeld:
                # Richard (27/7): ook laten weten wanneer het weer verdergaat,
                # niet alleen dat het pauzeerde.
                gemeld.discard("geen_voorgrond")
                meld("🪟 FM heeft weer focus — ik ga verder.")
            img = capture.grab(regio)
            if prev is not None and prev.shape == img.shape \
                    and cv2.absdiff(img, prev).mean() < 2.0:
                if time.monotonic() - laatste_verwerkt > 120:
                    # watchdog (26/7: 59 min volledige stilte; drempel op
                    # Richards verzoek 27/7 van 5 naar 2 min): een bevroren
                    # beeld tóch periodiek herbeoordelen zodat de meldpaden
                    # (✋/❓/in_match) kunnen vuren i.p.v. eeuwig te zwijgen
                    prev = None
                    if "watchdog" not in gemeld:
                        gemeld.add("watchdog")
                        meld("⏰ Al 2+ min een bevroren scherm zonder actie — "
                             "ik herbeoordeel; kijk even mee als dit "
                             "aanhoudt.")
                time.sleep(interval)
                continue
            prev = img
            laatste_verwerkt = time.monotonic()
            a = clf.classify(img, lees_woorden)
            naam = a.label or a.screen.value
            if naam != vorig_label:
                print(f"  scherm: {naam} (bron={a.source or '—'})")
                safety.log_screenshot(img, s["screenshot_log_dir"], label=f"szn_{naam}")
                vorig_label = naam
                geen_doel_sinds = None  # nieuw scherm → geen-doel-timer schoon
                ir_mislukt = 0          # nieuw scherm → IR-teller schoon
                dood_label, dode_kliks = None, 0  # dode-klik-teller schoon
            if scum_handwerk and a.screen not in (Screen.UNKNOWN,
                                                  Screen.FULL_TIME_REPORT):
                scum_handwerk = False  # Richard is klaar met herladen

            # ── transferraam-guard: in-game datum volgen op hub-schermen.
            # OCR is duur: hooguit 1× per 30s afdwingen (26/7, optie 1) — de
            # guard stopt dágen vóór het raam, dus die marge is er ruim. Ligt
            # er toevallig al een pas voor dit frame, dan is de check gratis.
            d = None
            if _ocr_cache["img"] is img \
                    or time.monotonic() - laatste_datum_check > 30:
                laatste_datum_check = time.monotonic()
                try:
                    d = ocr.read_game_date(img, engine,
                                           words=lees_woorden(img))
                except Exception:  # noqa: BLE001
                    d = None
            if d is not None and d != laatste_datum:
                laatste_datum = d
                # nieuwe in-game dag = nieuwe context: het ✋-vangnet van een
                # vastgelopen wedstrijddag mag latere wedstrijden niet blokkeren
                gemeld.discard("ir_onbeschikbaar")
                gemeld.discard("duel_zelf")
                gemeld.discard("sel_popup_vast")
                ir_mislukt = 0
                sel_ok_pogingen = 0
                resterend = dagen_tot_transferraam(d)
                if resterend <= stop_dagen:
                    meld(f"🛑 Transferraam over {resterend} dag(en) "
                         f"(in-game {d}) — ik stop; transfers zijn aan jou.")
                    stuur_samenvatting()
                    return 0

            # ── modaal-vangnet (schermonafhankelijk, 27/7): een openstaande
            # modal (Processing-popup, FM Menu) blokkeert álle kliks op wat
            # eronder ligt — de lus bleef 19 min hoek-knoppen klikken achter
            # een FM Menu-modal, en de Processing-popup verschijnt óók op
            # schermen die niet als inbox classificeren. ×-template eerst
            # (goedkoop), OCR-bevestiging alleen bij een treffer zodat een
            # los ×-achtig element nooit zomaar een klik triggert. ──────────
            if not scum_handwerk and a.screen not in MELD_EN_WACHT:
                kruis = zoek(img, "sluit_popup", box=BOX_POPUP)
                if kruis is not None:
                    compact = "".join(w.text.lower()
                                      for w in lees_woorden(img)) \
                        .replace(" ", "")
                    if any(t in compact for t in
                           ("processing", "fmmenu", "quitgameandexit")):
                        if klik_indien_voor(kruis, regio,
                                            "modal sluiten (×)"):
                            time.sleep(1.0)
                        prev = None
                        time.sleep(interval)
                        continue

            # ── selectiepopup "[speler] cannot be registered for this match"
            # (handoff 27/7, Dunga/UCL-registratie): blokkeert als elke
            # modal alle kliks eronder — de dode-klik-melding ving hem, dit
            # lost hem op. Richards handmatige fix geautomatiseerd: Ok
            # wegklikken en met Quick Pick een geldige XI laten kiezen.
            # Ok-template eerst (goedkoop), OCR-bevestiging bij een treffer.
            # Komt de popup 3× terug, dan lost Quick Pick het blijkbaar niet
            # op → ✋ en stoppen met proberen (reset per nieuwe in-game dag).
            if not scum_handwerk and a.screen not in MELD_EN_WACHT:
                okknop = zoek(img, "sel_ok", box=BOX_SEL_OK)
                if okknop is not None:
                    compact = "".join(w.text.lower()
                                      for w in lees_woorden(img)) \
                        .replace(" ", "")
                    if "cannotberegistered" in compact \
                            or "ineligible" in compact:
                        sel_ok_pogingen += 1
                        if sel_ok_pogingen > 3:
                            if "sel_popup_vast" not in gemeld:
                                gemeld.add("sel_popup_vast")
                                meld("✋ Selectiepopup (ongeldige speler) "
                                     "blijft terugkomen — Quick Pick lost "
                                     "het niet op; stel zelf even een "
                                     "geldige opstelling op, dan ga ik "
                                     "verder.", shot=img)
                        elif klik_indien_voor(okknop, regio,
                                              "selectiepopup Ok"):
                            time.sleep(0.8)
                            kill.check()
                            img2 = capture.grab(regio)
                            qp = zoek(img2, "quick_pick", 0.90, BOX_QP) \
                                or vind_zin(img2, "quick pick")
                            if qp is not None and fm_voor():
                                print("    -> Quick Pick (geldige XI na "
                                      "selectiepopup)")
                                klik(qp, regio)
                                time.sleep(1.5)
                            prev = None
                        time.sleep(interval)
                        continue

            # ── Response Required-balk, schermonafhankelijk (root cause
            # 27/7, Sonnet: het geopende blessurebericht (Živković)
            # classificeerde als TEAM_SELECTION door een "Team Selection
            # Advice"-sidebar-item — de RR-check zat alleen in de INBOX-tak
            # en draaide dus nooit; de lus bleef "Address Injury" klikken).
            # Kosten beperkt: volledige OCR alleen als die er voor dit frame
            # tóch al ligt (bron=ocr-classificaties), óf als de goedkope
            # hoek-OCR een blessure-/RR-banner signaleert. ────────────────
            if not scum_handwerk and a.screen not in MELD_EN_WACHT:
                hoektekst = "".join(t.text.lower()
                                    for t in lees_hoek_woorden(img)) \
                    .replace(" ", "")
                if (_ocr_cache["img"] is img
                        or "addressinjury" in hoektekst
                        or "responserequired" in hoektekst):
                    if response_afhandeling(img, regio, lees_woorden(img)):
                        time.sleep(interval)
                        continue

            # ── periodieke praise-ronde: om de praise_interval_dagen in-game
            # naar Individual Training en iedereen > drempel prijzen ─────────
            if (praise_interval > 0 and a.screen is Screen.INBOX
                    and not scum_handwerk and laatste_datum is not None
                    and (laatste_praise is None
                         or (laatste_datum - laatste_praise).days
                         >= praise_ronde_interval)):
                laatste_praise = laatste_datum
                _bewaar_praise_db(laatste_praise, praise_spelers)
                print(f"    🏋️ praise-ronde gestart (in-game {laatste_datum})")
                praise_flow(regio)
                prev = None
                time.sleep(interval)
                continue

            # ── persco → Send Assistant (schermonafhankelijk: het item kan als
            # inbox óf match_preview classificeren door het preview-paneel) ───
            if a.screen not in MELD_EN_WACHT:
                sa = zoek(img, "send_assistant")
                if sa is not None:
                    tekst = " ".join(w.text.lower() for w in lees_woorden(img))
                    if "press conference" in tekst:
                        if klik_indien_voor(sa, regio, "Send Assistant (persco)"):
                            persco_teller += 1
                            time.sleep(1.5)
                        time.sleep(interval)
                        continue

            # ── de grote vier ────────────────────────────────────────────────
            # De Instant Result-knop zelf is het betrouwbaarste wedstrijddag-
            # signaal (handoff 27/7: het opstellingsscherm classificeerde als
            # `tactics` — "Selection Info"-collision — en de wedstrijddag-flow
            # draaide dus niet). Staat de knop in beeld, dan dwingt dat de
            # flow af; schermen met een eigen taak houden voorrang.
            ir_matchdag = (
                a.screen not in (Screen.INBOX, Screen.MATCH_DAY_OVERVIEW,
                                 Screen.FULL_TIME_REPORT)
                and a.screen not in MELD_EN_WACHT
                and zoek(img, "instant_result", box=BOX_IR) is not None)
            if a.screen is Screen.TEAM_SELECTION or ir_matchdag:
                ir = zoek(img, "instant_result", box=BOX_IR)
                if ir is not None:
                    # onderling Ajax-Twente-duel (prioriteit 26/7): FM biedt
                    # dan géén Instant Result — de kop linksboven toont de
                    # tegenstander; is dat een eigen club, dan zelf spelen.
                    # OCR eet spaties ("FCTwente") → compact vergelijken
                    kop = "".join(t.text for t in lees_woorden(img)
                                  if t.y < img.shape[0] * 0.12
                                  and t.x < img.shape[1] * 0.5)
                    kop = kop.lower().replace(" ", "")
                    duel = any(n.lower().replace(" ", "") in kop
                               for n in team_namen)
                    if duel or "ir_onbeschikbaar" in gemeld:
                        if "duel_zelf" not in gemeld:
                            gemeld.add("duel_zelf")
                            meld("✋ Onderling duel — Instant Result bestaat "
                                 "hier niet; deze wedstrijd speel je zelf. "
                                 "Ik wacht tot je klaar bent.", shot=img)
                        time.sleep(interval)
                        continue
                    if quick_pick_aan and fm_voor():
                        # assistent stelt op (optie 2, 2026-07-24): vangt
                        # blessures/schorsingen af zonder handwerk. Dubbel
                        # gegate op instant_result, dus alleen op wedstrijddag.
                        qp = zoek(img, "quick_pick", 0.90, BOX_QP) \
                            or vind_zin(img, "quick pick")
                        if qp is not None:
                            print("    -> Quick Pick (assistent stelt op)")
                            klik(qp, regio)
                            time.sleep(1.5)
                            kill.check()
                        elif "quick_pick_mist" not in gemeld:
                            gemeld.add("quick_pick_mist")
                            meld("🧩 Geen Quick Pick-knop gevonden op Team "
                                 "Selection — ik start de wedstrijd met de "
                                 "opstelling die er staat.", shot=img)
                    if scum_aan and fm_voor():
                        # pre-match save: hier kan de herlaadflow altijd naar
                        # terug. Ctrl+S overschrijft de career-save; FM houdt
                        # zelf een "last save overwrite backup" bij.
                        print("    -> pre-match save (Ctrl+S)")
                        actor.combo("ctrl", "s")
                        for _ in range(8):  # save-dialoog laten passeren
                            time.sleep(1.0)
                            kill.check()
                            if clf.classify(capture.grab(regio)).screen \
                                    is not Screen.SAVING_GAME:
                                break
                    if klik_indien_voor(ir, regio, "Instant Result"):
                        # dialogenreeks na IR (grab 25/7): eerst de bevestiging
                        # ("leave this match to your staff?" → Confirm, match
                        # plan-dropdown laten we op de default staan), daarna
                        # sóms nog een scherpte-waarschuwing ("[speler] is
                        # lacking in match sharpness... Proceed?" → Yes).
                        gestart = False
                        for _ in range(4):
                            time.sleep(1.5)
                            kill.check()
                            img2 = capture.grab(regio)
                            knop2 = zoek(img2, "confirm")
                            wat2 = "Confirm"
                            if knop2 is None:
                                knop2 = zoek(img2, "sim_ja")
                                wat2 = "Yes (scherpte-waarschuwing)"
                            if knop2 is None:
                                break
                            if klik_indien_voor(knop2, regio, wat2):
                                gestart = True
                        if gestart:
                            # echte voortgangs-check (prioriteit 27/7: teller
                            # liep naar 14 "starts" op één nooit gestarte
                            # wedstrijd): een geklikte dialoog telt pas als
                            # start als Team Selection daarna ook écht weg is
                            time.sleep(2.0)
                            kill.check()
                            img3 = capture.grab(regio)
                            if zoek(img3, "instant_result", box=BOX_IR) \
                                    is not None \
                                    and clf.classify(img3, lees_woorden).screen \
                                    is Screen.TEAM_SELECTION:
                                gestart = False
                                print("    ⚠️ dialoog geklikt maar Team "
                                      "Selection staat er nog — geen start")
                        if gestart:
                            if wedstrijd_net_gestart:
                                # vorige wedstrijd is gestart maar zijn
                                # resultaatscherm is nooit gelezen (27/7) —
                                # expliciet in het log i.p.v. stilzwijgend
                                wedstrijd_log.append(
                                    (f"uitslag wedstrijd #{wedstrijden} "
                                     f"niet gelezen", False))
                            wedstrijden += 1
                            wedstrijd_net_gestart = True
                            ir_mislukt = 0
                            print(f"    ⚡ wedstrijd #{wedstrijden} via "
                                  f"Instant Result gestart")
                            time.sleep(2.0)
                        else:
                            # geen dialoog gezien, óf dialoog geklikt zonder
                            # dat de wedstrijd echt startte (26-27/7) → niet
                            # blind blijven herhalen
                            ir_mislukt += 1
                            if ir_mislukt >= 2 \
                                    and "ir_onbeschikbaar" not in gemeld:
                                gemeld.add("ir_onbeschikbaar")
                                meld("✋ Instant Result komt niet op gang "
                                     "(2 pogingen zonder echte start) — "
                                     "speel deze wedstrijd zelf; ik wacht.",
                                     shot=img)
                else:
                    # geen wedstrijddag(-knop) → gewoon doorklikken, maar hiér
                    # nooit "Go To Match": dat zou de live wedstrijd starten
                    knop = voortgang(img, BLOKKEER_OP_TEAM_SELECTION)
                    if knop is not None:
                        door_klik(knop, regio, img)
                    else:
                        prev = None  # blijven proberen
            elif a.screen is Screen.INBOX:
                woorden = lees_woorden(img)
                tekst = " ".join(w.text.lower() for w in woorden)
                if "scoutingfinished" in tekst.replace(" ", ""):
                    # Scouting Finished → speler nog 4 wedstrijden de pool in
                    # (klik-flow, gevangen 25/7); één keer per speler
                    naam, doel = scout_naam(woorden)
                    sl = scout_sleutel(naam) if naam else None
                    if doel is not None and sl not in gemeld \
                            and sl not in scout_klaar \
                            and scout_falen.get(sl, 0) < 3:
                        gemeld.add(sl)
                        if scout_flow(regio, naam, doel):
                            # gelukt (of al-bezig): permanent onthouden,
                            # over proces-herstarts heen
                            scout_klaar.add(sl)
                            scout_falen.pop(sl, None)
                        else:
                            scout_falen[sl] = scout_falen.get(sl, 0) + 1
                            if scout_falen[sl] >= 3:
                                meld(f"🔭 {naam} strandt nu {scout_falen[sl]} "
                                     f"runs op rij — ik geef 'm op; wijs zelf "
                                     f"toe als je wilt.")
                        _bewaar_scout_db(scout_klaar, scout_falen)
                        prev = None
                        time.sleep(interval)
                        continue
                    # niets (onafgehandelds) open, maar de sidebar toont wel
                    # zo'n item — gelezen items komen nooit meer vanzelf open
                    # (handoff 25/7): dan eerst het lijst-item zelf aanklikken
                    item, isleutel = None, None
                    wb = img.shape[1]
                    for t in woorden:
                        if t.x > wb * 0.35:
                            continue  # alleen de sidebar, niet de open kop
                        m2 = _SCOUT_TITEL.search(t.text)
                        if m2 is None:
                            continue
                        s2 = scout_sleutel(m2.group(1).strip(" ."))
                        if s2 not in gemeld and s2 not in scout_klaar \
                                and scout_falen.get(s2, 0) < 3 \
                                and scout_open_pogingen.get(s2, 0) < 3:
                            item, isleutel = t, s2
                            break
                    if item is not None:
                        scout_open_pogingen[isleutel] = \
                            scout_open_pogingen.get(isleutel, 0) + 1
                        if klik_indien_voor(
                                Match("scout_item", item.x, item.y,
                                      item.w, item.h, 1.0),
                                regio, f"open scouting-item ({isleutel})"):
                            prev = None
                            time.sleep(1.2)
                            continue
                # vangnet voor template-geclassificeerde inbox-frames — de
                # schermonafhankelijke check hierboven draait alleen als er
                # al een OCR-pas ligt of de hoek-banner het signaleert
                if response_afhandeling(img, regio, woorden):
                    time.sleep(interval)
                    continue
                if "processing" in tekst:
                    # modaal "Processing..."-popup bij dag-doorrekenen blokkeert
                    # de Continue-knop; alleen het ×-kruisje sluit hem
                    # (handoff-bug 23/7). Check vóór continue: de Messages-knop
                    # achter de popup mag nooit het klikdoel worden.
                    kruis = zoek(img, "sluit_popup", box=BOX_POPUP)
                    if kruis is not None:
                        if klik_indien_voor(kruis, regio, "Processing-popup sluiten"):
                            time.sleep(1.0)
                    elif "processing_popup" not in gemeld:
                        gemeld.add("processing_popup")
                        meld("⏳ Processing-popup maar geen sluitkruis gevonden — "
                             "klik hem even weg, daarna ga ik verder.", shot=img)
                else:
                    knop = voortgang(img)
                    if knop is not None:
                        door_klik(knop, regio, img)
                    elif "press conference" in tekst:
                        # persco-item nog niet open: geen Send Assistant-knop in
                        # beeld en de Continue is vervangen door "Attend..."
                        prev = None  # blijven kijken tot Richard het item opent
                        if "persco_wacht" not in gemeld:
                            gemeld.add("persco_wacht")
                            meld("✋ Persco wacht op reactie maar het item is niet "
                                 "open — open het even, dan klik ik Send Assistant.",
                                 shot=img)
                    else:
                        # geen enkel doel: blijven proberen (frame niet als
                        # 'gezien' markeren) en één keer melden mét OCR-dump
                        # zodat een volgende miss reproduceerbaar is (23/7)
                        prev = None
                        if "inbox_vast" not in gemeld:
                            gemeld.add("inbox_vast")
                            print(f"    (debug) inbox-OCR: {tekst[:250]}")
                            meld("🤔 Inbox zonder bekend doorklik-doel — screenshot "
                                 "bijgevoegd; ik blijf het proberen.", shot=img)
            elif a.screen is Screen.MATCH_DAY_OVERVIEW:
                # in de Instant Result-flow verschijnt géén Full-Time Report
                # (handoff 25/7) — de uitslag staat op dit competitie-
                # overzicht, met volledige clubnamen en soms beide clubs
                # tegelijk. Alleen beoordelen vlak na een zelf gestarte
                # wedstrijd, anders triggert een oude uitslag dagen later
                # opnieuw een herlaad.
                slecht_regel = None
                if scum_aan and wedstrijd_net_gestart:
                    uitslagen = lees_uitslagen(img, engine, team_namen)
                    if uitslagen:
                        wedstrijd_net_gestart = False
                        for naam2, (ei, te), regel in uitslagen:
                            slecht_dit = ei < te or (
                                ei == te and naam2 in scum_gelijk_namen)
                            if all(regel != r for r, _ in wedstrijd_log):
                                wedstrijd_log.append((regel, slecht_dit))
                            if slecht_dit and slecht_regel is None:
                                slecht_regel = (naam2, ei, te, regel)
                        if slecht_regel is None:
                            herlaad_pogingen = 0
                if slecht_regel is not None \
                        and (scum_max is None or herlaad_pogingen < int(scum_max)):
                    key = f"scum_{wedstrijden}_{herlaad_pogingen}"
                    if key not in gemeld:
                        gemeld.add(key)
                        naam2, ei, te, regel = slecht_regel
                        print(f"    📉 slechte uitslag ({regel}) → herladen "
                              f"(poging {herlaad_pogingen + 1})")
                        herlaad_pogingen += 1
                        if herlaad_flow(regio):
                            print("    🔁 herladen ingezet — nieuwe kans")
                        else:
                            scum_handwerk = True
                else:
                    knop = voortgang(img)
                    if knop is not None:
                        door_klik(knop, regio, img)
                    else:
                        prev = None
            elif a.screen in MELD_EN_WACHT:
                if naam not in gemeld:
                    gemeld.add(naam)
                    meld(f"✋ {naam}: dit vraagt een oordeel — ik pauzeer hier "
                         f"tot jij het afhandelt (F12 = stoppen).", shot=img)
                time.sleep(interval * 2)
            elif a.screen is Screen.FULL_TIME_REPORT:
                # save-scum (stijlprofiel): eerst de uitslag lezen; verlies →
                # pre-match save herladen i.p.v. de nederlaag accepteren.
                u = lees_uitslag(img, engine, team_codes) if scum_aan else None
                eigen = None
                onze_code = None
                if u is not None:
                    onze = [c for c in team_codes if u.voor_team(c) is not None]
                    if len(onze) == 1:  # onderling duel (AJX-TWE) → geen scum
                        onze_code = onze[0]
                        eigen = u.voor_team(onze_code)
                if scum_aan and u is None and "scum_onleesbaar" not in gemeld:
                    gemeld.add("scum_onleesbaar")
                    meld("🧐 Uitslag niet leesbaar op het Full-Time Report — "
                         "save-scum-check overgeslagen (screenshot gelogd).",
                         shot=img)
                # slecht = verlies, of gelijkspel bij een team waarvoor dat
                # ook telt (per-team beleid: settings scum_bij_gelijkspel)
                slecht = eigen is not None and (
                    eigen[0] < eigen[1]
                    or (eigen[0] == eigen[1] and onze_code in scum_gelijk))
                if eigen is not None \
                        and all(str(u) != r for r, _ in wedstrijd_log):
                    wedstrijd_log.append((str(u), slecht))
                if slecht and (scum_max is None or herlaad_pogingen < int(scum_max)):
                    key = f"scum_{wedstrijden}_{herlaad_pogingen}"
                    if key not in gemeld:
                        gemeld.add(key)
                        print(f"    📉 slechte uitslag ({u}) → herladen "
                              f"(poging {herlaad_pogingen + 1})")
                        herlaad_pogingen += 1
                        if herlaad_flow(regio):
                            print("    🔁 herladen ingezet — nieuwe kans")
                        else:
                            # herlaad_flow heeft gemeld; Richard herlaadt zelf.
                            # Tot een bekend scherm terug is: nergens op klikken.
                            scum_handwerk = True
                    # bewust géén voortgang zolang dit verlies actief is
                else:
                    if eigen is not None and not slecht:
                        herlaad_pogingen = 0  # goede uitslag → teller schoon
                    knop = voortgang(img)
                    if knop is not None:
                        door_klik(knop, regio, img)
                    else:
                        prev = None
            else:
                # ── ALLE overige schermen (Richard 24/7): niets interpreteren,
                # gewoon de hoek-knop drukken tot we bij een wedstrijd zijn ──
                if a.screen is Screen.UNKNOWN:
                    # alleen een vers onbekend frame krijgt 1.2s bedenktijd,
                    # zodat we niet op overgangsframes klikken (bug 21/7)
                    time.sleep(1.2)
                    kill.check()
                    img = capture.grab(regio)
                    if clf.classify(img, lees_woorden).screen is not Screen.UNKNOWN:
                        prev = None  # inmiddels herkend → gewoon dispatchen
                        time.sleep(interval)
                        continue
                    prev = img
                if scum_handwerk:
                    pass  # Richard zit in de herlaad-menu's: nergens aankomen
                else:
                    # vangnet: IR-zichtbaar dispatcht hierboven al naar de
                    # wedstrijddag-flow, maar een popup kan de IR-knop net
                    # onherkenbaar maken (27/7: selectiepopup + tactics-
                    # classificatie → "Go To Match" werd bijna geklikt, de
                    # popup blokkeerde 'm toevallig) → op tactics-achtige
                    # schermen "Go To Match" áltijd blokkeren; op echte
                    # hub-schermen heet de hoek-knop toch nooit zo
                    extra = (BLOKKEER_OP_TEAM_SELECTION
                             if a.screen is Screen.TACTICS
                             or zoek(img, "instant_result", box=BOX_IR)
                             is not None else ())
                    knop = voortgang(img, extra)
                    if knop is not None:
                        geen_doel_sinds = None
                        door_klik(knop, regio, img)
                    else:
                        # geen leesbaar doel: stil blijven proberen (laad-/
                        # overgangsschermen horen hier vanzelf doorheen te
                        # lopen); pas na 30s aanhoudend niets één keer melden
                        prev = None
                        nu = time.monotonic()
                        if geen_doel_sinds is None:
                            geen_doel_sinds = nu
                        elif nu - geen_doel_sinds > 30 and "geen_doel" not in gemeld:
                            gemeld.add("geen_doel")
                            meld("❓ Al 30s geen hoek-knop te vinden op dit "
                                 "scherm — ik blijf het proberen; navigeer "
                                 "anders even naar Messages.", shot=img)
            time.sleep(interval)
    except KeyboardInterrupt:
        pass  # kill-switch of Ctrl+C

    stuur_samenvatting()
    return 0
