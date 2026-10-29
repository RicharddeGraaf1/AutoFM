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
from autofm.trace import maak_tracer
from autofm.config import load_settings, load_style
from autofm.perception import capture, ocr
from autofm.perception.screens import Anchor, Screen, ScreenClassifier
from autofm.perception.frame import (BOX_CLUBLOGO, BOX_FM_MENU, BOX_HOEK,
                                     BOX_IR, BOX_POPUP, BOX_QP, BOX_SEL_OK,
                                     REF_HOOGTE, FrameAnalyse,
                                     normaliseer)
from autofm.orchestrator.beslis import (BLOKKEER_LABELS, BeslisCfg, LusStaat,
                                        beslis)
from autofm.perception.templates import Match, TemplateMatcher
from autofm.perception.uitslag import (lees_laatste_fixture, lees_uitslag,
                                       lees_uitslagen)

# De doorklik-blacklists, de meld-en-wacht-schermen en de beslisvolgorde
# staan in autofm/orchestrator/beslis.py — daar worden ze genomen, hier
# alleen uitgevoerd (fase 2b). Namen blijven identiek voor de aanroepers.
# Zoekregio's, referentiehoogte en hoek-heuristiek staan in
# autofm/perception/frame.py — één bron, zodat lus en offline analyse nooit
# uit elkaar lopen.
# Vensters openen op 1 juli (zomer) en 1 januari (winter).
_RAAM_STARTS = ((7, 1), (1, 1))

# Hoeveel schermen we na een eigen wedstrijd grondig afzoeken op een uitslag
# voordat we het opgeven. De tegel-scan kost ~8s per scherm, dus zonder
# bovengrens zou een gemiste uitslag de rest van de run blijven scannen
# (handoff 22/8). Daarna volgt een 🧐-melding i.p.v. stilte.
SCUM_MAX_SCANS = 12

# Leesbare save-scum-status per wedstrijd in de eindsamenvatting. De
# samenvatting moet zeggen wat er écht gebeurde (handoff 22/8: "savescum: ja"
# terwijl de Load-knop nooit gevonden werd), dus "geprobeerd" en "gelukt"
# zijn hier bewust verschillende woorden.
_SCUM_TEKST = {"nee": "nee",
               "ja": "ja",
               "mislukt": "geprobeerd, MISLUKT",
               "bezig": "geprobeerd, afgebroken (run eindigde ertussen)",
               "n.v.t.": "n.v.t."}

# Takken die vóór de schermdispatch vallen: die krijgen in de trace een
# `precheck`-vlag, zodat een analyse kan zien wélke vangnet-check vuurde.
_PRECHECK_TAKKEN = ("modal", "sel_popup", "response_required", "persco")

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
# oordeel-vereiste valt terug op de hoek-knop. De enige lijst die blijft
# (MELD_EN_WACHT: oordeel nodig → pauzeren + Richard via Telegram) staat bij
# de beslislogica, want die gebruikt hem in elke pre-check.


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
    tracer = maak_tracer(settings)

    def meld(tekst: str, shot=None) -> None:
        """Directe Telegram-melding — alléén nog voor dingen die Richards
        aandacht vragen (Richard 26/7: compact). Screenshots gaan alleen
        naar logs/ (szn_meld_*), nooit meer mee naar Telegram; voortgang en
        successen komen niet hier maar in de eindsamenvatting van de run."""
        print(f"  {tekst}")
        pad = None
        if shot is not None:
            pad = safety.log_screenshot(shot, s["screenshot_log_dir"],
                                        label="szn_meld")
        tracer.meld(tekst, str(pad) if pad else None)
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
            regels += [f"• {r} — savescum: {_SCUM_TEKST.get(st, st)}"
                       for r, st in wedstrijd_log]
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

    def _wacht_op_handwerk() -> None:
        """Herladen mislukt → stilstaan tot Richard de save zelf terugzet."""
        nonlocal scum_handwerk, scum_wacht_datum, scum_wacht_sinds
        scum_handwerk = True
        scum_wacht_datum = laatste_datum
        scum_wacht_sinds = time.monotonic()

    def _boek_scum(regel: str, gelukt: bool) -> None:
        """Status van deze wedstrijd in het log bijwerken na een herlaad."""
        for i, (r, _st) in enumerate(wedstrijd_log):
            if r == regel:
                wedstrijd_log[i] = (r, "ja" if gelukt else "mislukt")

    def _meld_eenmalig(b, img) -> None:
        """Melding uit een besluit, één keer per sleutel.

        Zonder die sleutel zou een blijvende situatie (een onderling duel,
        een vastzittende selectiepopup) élke tick opnieuw een Telegram-
        bericht sturen — vandaar dat `gemeld` bij elke ✋-melding hoort.
        """
        if not b.meld_sleutel or b.meld_sleutel in gemeld:
            return
        gemeld.add(b.meld_sleutel)
        meld(b.meld_tekst, shot=img if b.shot else None)

    def fm_voor() -> bool:
        return titel.lower() in capture.foreground_title().lower()

    _analyse_cache: dict = {"img": None, "fa": None}

    def analyse(img) -> FrameAnalyse:
        """FrameAnalyse voor dit beeld, gecachet op array-identiteit.

        Sinds fase 2 (TRACER_PLAN.md) staat alle waarneming in
        `autofm.perception.frame`, zodat offline replay/validatie exact
        dezelfde code draait als de lus — daarvoor moest elk testscript de
        logica nabouwen en valideerde het dus een kopie. De closures
        hieronder blijven bestaan als dunne doorgeefluiken, zodat de
        aanroepen in de lus onveranderd zijn (en het gedrag dus ook).
        """
        if _analyse_cache["img"] is not img:
            _analyse_cache["fa"] = FrameAnalyse(
                img, targets, clf, engine,
                op_zoek=lambda d, m, e, b: tracer.zoek(d, m, e, b))
            _analyse_cache["img"] = img
        return _analyse_cache["fa"]

    def lees_woorden(img):
        return analyse(img).woorden()

    def lees_hoek_woorden(img):
        return analyse(img).hoek_woorden()

    beeld_schaal = 1.0   # verhouding echte venstergrootte / REF_HOOGTE
    laatste_frame_px = (0, 0)  # afmeting van het laatst gegrabte frame

    def grab(regio):
        """Capture, genormaliseerd naar de referentie-venstergrootte.

        Richards FM-venster is meestal 1936x1048 maar soms 1936x1096 (30 van
        1138 gelogde frames) — FM schaalt dan zijn hele UI mee en de targets
        matchen niet meer. Door elk frame uniform terug te schalen werken
        alle bestaande targets/boxen op élke venstergrootte."""
        nonlocal beeld_schaal, laatste_frame_px
        img, beeld_schaal = normaliseer(capture.grab(regio))
        laatste_frame_px = (img.shape[1], img.shape[0])
        return img

    def _echt(m):
        """Frame-coördinaten → echte schermcoördinaten (zie grab())."""
        if beeld_schaal == 1.0:
            return m.x, m.y, m.w, m.h
        return (round(m.x * beeld_schaal), round(m.y * beeld_schaal),
                round(m.w * beeld_schaal), round(m.h * beeld_schaal))

    def klik(m, regio) -> None:
        x, y, w2, h2 = _echt(m)
        actor.click_anchor(Anchor(Screen.UNKNOWN, regio["left"] + x,
                                  regio["top"] + y, w2, h2, m.score))

    def rechtsklik(m, regio) -> None:
        x, y, w2, h2 = _echt(m)
        actor.right_click_anchor(Anchor(Screen.UNKNOWN, regio["left"] + x,
                                        regio["top"] + y, w2, h2, m.score))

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
            tracer.actie("klik_geblokkeerd", wat=wat, voorgrond=False,
                         xy=[int(m.x), int(m.y)])
            if "geen_voorgrond" not in gemeld:
                gemeld.add("geen_voorgrond")
                meld("🪟 Doel gevonden maar FM is niet het actieve venster — "
                     "ik klik zodra FM weer in de voorgrond staat.")
            return False
        print(f"    -> {wat}")
        x, y, _w, _h = _echt(m)
        tracer.actie("klik", wat=wat, voorgrond=True,
                     xy_norm=[int(m.x + m.w // 2), int(m.y + m.h // 2)],
                     xy_echt=[int(x + _w // 2), int(y + _h // 2)],
                     score=round(float(m.score), 3))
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
            nieuw = grab(regio)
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
            tracer.effect(True)
            dood_label, dode_kliks = None, 0
            return
        tracer.effect(False)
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
        return analyse(img).zoek(doel, drempel, box)

    def zoek_continue(img):
        return analyse(img).zoek_continue()

    def hoek_advance(img, extra_blokkeer=()):
        return analyse(img).hoek_advance(extra_blokkeer, BLOKKEER_LABELS)

    def voortgang(img, extra_blokkeer=()):
        return analyse(img).voortgang(extra_blokkeer, BLOKKEER_LABELS)

    def vind_zin(img, zin: str, box=None, mask=None):
        return analyse(img).vind_zin(zin, box, mask)

    def herlaad_flow(regio) -> bool:
        """Save-scum: pre-match save terugladen via het FM-menu. Flow gevangen
        25/7 (grab_45-48): tandwiel → FM Menu-modal → "Load Game" → "No" op de
        eerst-opslaan-dialoog (Yes zou de mislukte staat bewaren!) → in de
        bestandsbrowser staat de bovenste save voorgeselecteerd — dat is
        altijd onze Ctrl+S-pre-match-save (meest recent) → "Load".
        True = laden ingezet; False = gestrand (al gemeld, Richard neemt over)."""
        # 1. tandwiel in de topbalk → FM Menu
        img = grab(regio)
        # drempel + box: het icoon is maar 24x24 en matcht anders op een
        # donkere achtergrondfoto (handoff 24/8, zie BOX_FM_MENU)
        m = zoek(img, "fm_menu", 0.90, BOX_FM_MENU)
        if m is None:
            meld("📉 Herlaadflow: tandwiel-icoon niet gevonden — herlaad "
                 "even handmatig (screenshot gelogd).", shot=img)
            return False
        tracer.actie("flowstap", flow="herlaad", stap="fm_menu")
        if not klik_indien_voor(m, regio, "FM-menu (tandwiel)"):
            return False
        time.sleep(1.5)
        kill.check()
        # 2. "Load Game"-knop onderin de modal
        img = grab(regio)
        safety.log_screenshot(img, s["screenshot_log_dir"], label="szn_scum_menu")
        m = zoek(img, "load_game") or vind_zin(img, "load game")
        if m is None:
            meld("📉 Herlaadflow: FM-menu open maar geen 'Load Game'-knop — "
                 "herlaad even handmatig (screenshot gelogd).", shot=img)
            return False
        tracer.actie("flowstap", flow="herlaad", stap="load_game")
        if not klik_indien_voor(m, regio, "Load Game"):
            return False
        time.sleep(1.5)
        kill.check()
        # 3. "eerst opslaan?"-dialoog → No (kan overgeslagen worden als FM
        # hem niet toont)
        img = grab(regio)
        m = zoek(img, "laad_nee")
        if m is not None:
            if not klik_indien_voor(m, regio, "No (niet eerst opslaan)"):
                return False
            time.sleep(1.5)
            kill.check()
            img = grab(regio)
        # 4. bestandsbrowser: bovenste save selecteren, dan Load.
        # Vóór die (onomkeerbare) klik verifiëren dat het écht onze
        # pre-match save is: het detailpaneel rechts toont "Game Date" van
        # de geselecteerde save, en die hoort de dag van de wedstrijd te
        # zijn. Klopt dat niet, dan laden we liever niets — een verkeerde
        # save terugzetten kost uren voortgang. Lukt het lezen niet, dan
        # gaat het door zoals voorheen (geen nieuwe blokkade).
        safety.log_screenshot(img, s["screenshot_log_dir"], label="szn_scum_load")
        # 4a. save-rij selecteren. De capture van 25/7 toonde de bovenste rij
        # al voorgeselecteerd, maar dat is niet altijd zo (22/8: niets
        # geselecteerd, rechterpaneel leeg, Load-knop disabled → flow strandde
        # met "Load-knop niet gevonden"). De lijst staat gesorteerd op laatst
        # opgeslagen, dus de bovenste rij ís onze pre-match save; de
        # Game Date-check hieronder blijft de vangrail.
        woorden4 = lees_woorden(img)
        kop4 = next((t for t in woorden4
                     if t.text.strip().lower() == "name"), None)
        if kop4 is not None:
            rijen4 = sorted((t for t in woorden4
                             if t.y > kop4.y + kop4.h
                             and kop4.x - 30 <= t.x <= kop4.x + 260
                             and t.text.strip()), key=lambda t: t.y)
            if rijen4:
                r4 = rijen4[0]
                if not klik_indien_voor(
                        Match("save_rij", r4.x, r4.y, r4.w, r4.h, 1.0),
                        regio, f"save selecteren ({r4.text.strip()[:28]})"):
                    return False
                time.sleep(1.0)
                kill.check()
                img = grab(regio)
        if scum_save_datum is not None:
            tekst4 = " ".join(t.text for t in
                              sorted(lees_woorden(img), key=lambda t: t.y)
                              if t.x > img.shape[1] * 0.45)
            save_datum = ocr.lees_lange_datum(tekst4)
            if save_datum is None:
                print("    🧐 Game Date niet leesbaar — ik laad de "
                      "voorgeselecteerde save zoals voorheen")
            elif abs((save_datum - scum_save_datum).days) > 2:
                meld(f"🛑 De voorgeselecteerde save is van {save_datum}, "
                     f"maar onze pre-match save hoort van "
                     f"{scum_save_datum} te zijn — ik laad niets. Kies de "
                     f"juiste save even zelf (screenshot gelogd).", shot=img)
                if fm_voor():
                    actor.press("esc")
                return False
            else:
                print(f"    ✔ save geverifieerd (Game Date {save_datum})")
                tracer.actie("flowstap", flow="herlaad", stap="save_geverifieerd",
                             game_date=str(save_datum))
        m = zoek(img, "laad_load")
        if m is None:
            meld("📉 Herlaadflow: Load-knop niet gevonden in de "
                 "bestandsbrowser — kies de save even handmatig "
                 "(screenshot gelogd).", shot=img)
            return False
        tracer.actie("flowstap", flow="herlaad", stap="load")
        if not klik_indien_voor(m, regio, "Load (bovenste save)"):
            return False
        time.sleep(8.0)  # laden duurt even; de lus pikt daarna vanzelf op
        return True

    def actieve_club(img) -> str | None:
        """Welke club bestuurt de manager op dit scherm? (clublogo linksboven)

        Nodig voor het gelijkspel-beleid: Ajax scumt bij een gelijkspel,
        FC Twente niet (settings `scum_bij_gelijkspel`). Bewust op het logo
        en niet op tekst: de manager-dropdown kapt af, en bij een lange
        managersnaam ("Richard de ...") verdwijnt de clubnaam volledig uit
        beeld — gemeten 23/8. Het logo staat er altijd.
        Geen match → None; de aanroeper behandelt een gelijkspel dan als
        niet-slecht (liever geen herlaad dan de verkeerde).
        """
        beste, best_score = None, 0.0
        for n in team_namen:
            slug = "club_" + n.lower().replace(" ", "")
            m = zoek(img, slug, 0.80, BOX_CLUBLOGO)
            if m is not None and m.score > best_score:
                beste, best_score = n, m.score
        return beste

    def fixture_uitslag(img, regio, woorden=None) -> bool:
        """Uitslag lezen uit de fixture-lijst van de eigen club.

        Richards route (23/8) en sinds die dag de primaire: de fixture-lijst
        is per definitie van de eigen club, dus clubnamen matchen hoeft niet
        meer — precies de stap waar de oude aanpak telkens op stukliep
        (afgekapte namen als "FC Tw...", nieuwsproza, ranglijstkolommen).
        FM's gekleurde bol beantwoordt direct de vraag die save-scum stelt.
        True = uitslag verwerkt.
        """
        nonlocal wedstrijd_net_gestart, herlaad_pogingen, scum_handwerk
        # Poort vóór alles (handoff 24/8): een fixture-oordeel telt alleen op
        # een scherm van een eigen club. Op `breaking_news` staat linksboven
        # het wapen van de *andere* club, en de "Fixtures"-widget is daar een
        # competitiebrede speelrondelijst — de lus las daar Crvena 0-2 R.Madrid
        # als "eigen verlies" en wilde Ajax' gewonnen UCL-wedstrijd herladen.
        # Gemeten over 75 eigen schermen (mdo/inbox/team_selection) wordt het
        # logo 73x herkend (mediaan 0.93-1.00) en op breaking_news 0 van 9,
        # dus deze poort kost vrijwel niets en sluit precies het gat.
        club = actieve_club(img)
        if club is None:
            tracer.actie("flowstap", flow="uitslag", stap="fixture_geweigerd",
                         reden="geen eigen clublogo linksboven")
            return False
        fx = lees_laatste_fixture(img, engine, woorden)
        if fx is None:
            return False
        res, (a_, b_), regel = fx
        slecht = res == "verlies" or (
            res == "gelijk" and club in scum_gelijk_namen)
        wedstrijd_net_gestart = False
        tekst = f"{regel}{' — ' + club if club else ''}"
        if all(tekst != r for r, _ in wedstrijd_log):
            wedstrijd_log.append((tekst, "bezig" if slecht else "nee"))
        print(f"    ⚽ uitslag uit fixture-lijst: {a_}-{b_} = {res}"
              f"{' (' + club + ')' if club else ''}"
              f" → {'slecht' if slecht else 'oké'}")
        tracer.actie("flowstap", flow="uitslag", stap="fixture",
                     resultaat=res, score=[a_, b_], club=club, slecht=slecht)
        if not slecht:
            herlaad_pogingen = 0
            return False            # goede uitslag → gewoon doorklikken
        if scum_max is not None and herlaad_pogingen >= int(scum_max):
            return False
        print(f"    📉 slechte uitslag ({regel}) → herladen "
              f"(poging {herlaad_pogingen + 1})")
        herlaad_pogingen += 1
        gelukt = herlaad_flow(regio)
        _boek_scum(tekst, gelukt)
        if gelukt:
            print("    🔁 herladen ingezet — nieuwe kans")
        else:
            _wacht_op_handwerk()
        return True

    def beoordeel_uitslag(img, regio, woorden=None) -> bool:
        """Uitslag van een zojuist gestarte wedstrijd zoeken en beoordelen.

        Draait sinds 22/8 schermonafhankelijk: de uitslag bleek niet alleen
        op `match_day_overview` te verschijnen maar bv. ook op een
        `breaking_news`-scherm (Valencia 1-0 Ajax) — die tak bestond niet,
        dus er werd niet gescumd. Alleen actief zolang `wedstrijd_net_gestart`
        (een oude uitslag mag dagen later nooit een herlaad triggeren).

        Vindt de gewone OCR-pas niets, dan volgt een tegel-scan (kleine
        scores overleven full-frame OCR niet). Die is duur, dus begrensd:
        na `SCUM_MAX_SCANS` schermen zonder uitslag geven we deze wedstrijd
        op mét melding, i.p.v. de rest van de run te blijven scannen.
        True = uitslag verwerkt (deze tick is klaar)."""
        nonlocal wedstrijd_net_gestart, herlaad_pogingen, scum_handwerk
        nonlocal scum_scans, scum_scan_tijd, fixture_nav
        # Fixture-route (23/8) — sinds 24/8 alléén op een scherm dat de lus
        # zélf heeft opgezocht (`fixture_nav`, het cluboverzicht). De route
        # rustte op "een fixture-lijst is per definitie van de eigen club",
        # en dat is op een willekeurig scherm aantoonbaar onwaar: op
        # `breaking_news` staat er een competitiebrede speelrondelijst
        # (Crvena 0-2 R.Madrid werd als eigen nederlaag gelezen terwijl Ajax
        # 0-1 gewónnen had) en in een opposition report staat de "Fixture
        # Schedule" van de tégenstander — met bollen die vanuit diens
        # perspectief gekleurd zijn. Uit pixels valt niet af te leiden wiens
        # lijst je leest; alleen de navigatie ernaartoe weet dat.
        if fixture_nav and fixture_uitslag(img, regio, woorden):
            return True
        if scum_scans >= SCUM_MAX_SCANS:
            return False
        # throttle: een tegel-scan kost ~8s, en de lus ziet makkelijk tien
        # frames per scherm (animaties tikken de frame-diff aan). Zonder dit
        # zou het scan-budget op zijn vóór de uitslag überhaupt in beeld is.
        nu_s = time.monotonic()
        if nu_s - scum_scan_tijd < 4.0:
            return False
        scum_scan_tijd = nu_s
        scum_scans += 1
        uitslagen = lees_uitslagen(img, engine, team_namen, woorden=woorden,
                                   grondig=True)
        if not uitslagen and not fixture_nav and scum_scans >= 2:
            # nog niets gezien: zelf naar het cluboverzicht, daar staat de
            # fixture-widget met de laatste uitslagen (Richard 23/8)
            nav = vind_zin(img, "overview", (0, 0, img.shape[1],
                                             int(REF_HOOGTE * 0.14)))
            if nav is not None and klik_indien_voor(nav, regio,
                                                    "naar Overview (uitslag)"):
                fixture_nav = True
                tracer.actie("flowstap", flow="uitslag", stap="nav_overview")
                time.sleep(1.5)
                return False
        if not uitslagen:
            if scum_scans >= SCUM_MAX_SCANS:
                wedstrijd_net_gestart = False
                meld(f"🧐 Wedstrijd #{wedstrijden} is gespeeld maar ik vond "
                     f"de uitslag op geen enkel scherm — geen save-scum "
                     f"gedaan. Check zelf even of het resultaat oké is.",
                     shot=img)
            return False
        # past er één bij de tegenstander uit de wedstrijdkop? Die krijgt
        # voorrang; vinden we die niet, dan gewoon alles beoordelen (nooit
        # blokkeren op dit filter — liever een scum te veel dan te weinig)
        if laatste_kop:
            passend = []
            for u in uitslagen:
                for deel in re.split(r"\d+\s*[-–:]\s*\d+", u[2]):
                    kern = re.sub(r"[^a-z]", "", deel.lower())[:6]
                    eigen = any(kern in re.sub(r"[^a-z]", "", n.lower())
                                for n in team_namen)
                    if len(kern) >= 4 and not eigen and kern in laatste_kop:
                        passend.append(u)
                        break
            if passend:
                uitslagen = passend
        wedstrijd_net_gestart = False
        slecht_regel = None
        for naam2, (ei, te), regel in uitslagen:
            slecht_dit = ei < te or (ei == te and naam2 in scum_gelijk_namen)
            if all(regel != r for r, _ in wedstrijd_log):
                # status wordt na de herlaadpoging bijgewerkt naar ja/mislukt
                wedstrijd_log.append((regel, "bezig" if slecht_dit else "nee"))
            print(f"    ⚽ uitslag gelezen: {regel} "
                  f"({'slecht' if slecht_dit else 'oké'})")
            if slecht_dit and slecht_regel is None:
                slecht_regel = (naam2, ei, te, regel)
        if slecht_regel is None:
            herlaad_pogingen = 0
            return False  # goede uitslag → gewoon doorklikken
        if scum_max is not None and herlaad_pogingen >= int(scum_max):
            return False
        naam2, ei, te, regel = slecht_regel
        print(f"    📉 slechte uitslag ({regel}) → herladen "
              f"(poging {herlaad_pogingen + 1})")
        herlaad_pogingen += 1
        gelukt = herlaad_flow(regio)
        # de samenvatting moet zeggen wat er écht gebeurde (handoff 22/8:
        # "savescum: ja" terwijl de Load-knop nooit gevonden werd)
        _boek_scum(regel, gelukt)
        if gelukt:
            print("    🔁 herladen ingezet — nieuwe kans")
        else:
            _wacht_op_handwerk()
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
        voor = grab(regio)
        print(f"    -> rechtsklik '{naam}' (scouting-pool)")
        rechtsklik(doel, regio)
        time.sleep(1.0)
        for zin in ("report", "assign to scouting pool", "for 4 matches"):
            kill.check()
            img2 = grab(regio)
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
        tracer.actie("flowstap", flow="scout", stap="toegewezen", speler=naam)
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
            tracer.actie("flowstap", flow="response", stap="keuze",
                         keuze=keuze)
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
            img2 = grab(regio)
            m = vind_zin(img2, zin, box)
            if m is None:
                meld(f"🏋️ Praise-ronde: navigatiestap '{zin}' niet gevonden "
                     f"— sla deze ronde over (screenshot gelogd).", shot=img2)
                return
            if not klik_indien_voor(m, regio, f"nav '{zin}'"):
                return
            time.sleep(1.5)
        kill.check()
        img2 = grab(regio)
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
            img3 = grab(regio)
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
            img4 = grab(regio)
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
            img5 = grab(regio)
            ec = vind_zin(img5, "end chat")
            if ec is not None:
                klik_indien_voor(ec, regio, "End Chat")
            elif fm_voor():
                actor.press("esc")  # modal altijd sluiten
            time.sleep(1.0)
            geprezen += 1
        tracer.actie("flowstap", flow="praise", stap="ronde_klaar",
                     aantal=geprezen)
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
    scum_handwerk = False  # herladen bij Richard → niets aanklikken tot hij klaar is
    scum_wacht_datum: date | None = None  # in-game datum toen het wachten begon
    scum_wacht_sinds = 0.0                # monotonic-stempel van datzelfde moment
    geen_doel_sinds: float | None = None  # sinds wanneer vindt de hoek-klik niets
    dood_label: str | None = None  # laatste doorklik-label zonder schermeffect
    dode_kliks = 0                 # aantal opeenvolgende effectloze kliks erop
    sel_ok_pogingen = 0            # selectiepopup-Ok's op dezelfde wedstrijddag
    scum_scans = 0                 # grondige uitslag-scans sinds de laatste start
    scum_scan_tijd = 0.0           # throttle: niet elke tick opnieuw scannen
    fixture_nav = False            # al naar Overview genavigeerd voor de uitslag?
    laatste_kop = ""               # wedstrijdkop (tegenstander) bij de start
    scum_save_datum: date | None = None   # in-game datum van de pre-match save

    def _trace_staat() -> dict:
        """Beslissingsrelevante tellers, zoals ze ná een tick staan."""
        return {"wedstrijden": wedstrijden,
                "wedstrijd_net_gestart": wedstrijd_net_gestart,
                "ir_mislukt": ir_mislukt,
                "sel_ok_pogingen": sel_ok_pogingen,
                "herlaad_pogingen": herlaad_pogingen,
                "scum_handwerk": scum_handwerk,
                "scum_scans": scum_scans,
                "dode_kliks": dode_kliks,
                "dood_label": dood_label,
                "laatste_datum": str(laatste_datum) if laatste_datum else None,
                # nodig om een tick later exact te kunnen naspelen: zonder
                # deze staat de praise-teller bij een replay op None en
                # denkt beslis() dat er een praise-ronde openstaat (gezien
                # bij de eerste --herbereken, 23/8)
                "laatste_praise": str(laatste_praise) if laatste_praise else None,
                "gemeld": sorted(gemeld)}

    bcfg = BeslisCfg.uit(settings, style)

    def _staat() -> LusStaat:
        """Snapshot van de tellers die de keuze beïnvloeden (fase 2b)."""
        return LusStaat(gemeld=frozenset(gemeld),
                        scum_handwerk=scum_handwerk,
                        wedstrijd_net_gestart=wedstrijd_net_gestart,
                        sel_ok_pogingen=sel_ok_pogingen,
                        laatste_datum=laatste_datum,
                        laatste_praise=laatste_praise)

    tracer.start({"titel": titel, "engine": engine, "interval": interval,
                  "teams": list(team_namen), "scum_aan": scum_aan,
                  "quick_pick": quick_pick_aan, "ref_hoogte": REF_HOOGTE})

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
                tracer.overgeslagen("geen venster")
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
                # ook dit telt als overgeslagen tick (handoff 24/8, meetpunt
                # B): anders is "hij wachtte op mij" in de trace niet te
                # onderscheiden van "hij was traag"
                tracer.overgeslagen("geen voorgrond")
                time.sleep(interval)
                continue
            if "geen_voorgrond" in gemeld:
                # Richard (27/7): ook laten weten wanneer het weer verdergaat,
                # niet alleen dat het pauzeerde.
                gemeld.discard("geen_voorgrond")
                meld("🪟 FM heeft weer focus — ik ga verder.")
            img = grab(regio)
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
                tracer.overgeslagen()
                time.sleep(interval)
                continue
            prev = img
            laatste_verwerkt = time.monotonic()
            # staat van de zojuist afgeronde tick vastleggen, dan pas de
            # nieuwe openen (begin() flusht het vorige record) — zo hoeft
            # geen van de vele continue-paden zelf iets af te sluiten
            tracer.staat(**_trace_staat())
            tracer.begin(laatste_frame_px, beeld_schaal)
            tracer.beeld(img)
            a = clf.classify(img, lees_woorden)
            naam = a.label or a.screen.value
            tracer.classificatie(a, gewisseld=naam != vorig_label)
            if naam != vorig_label:
                print(f"  scherm: {naam} (bron={a.source or '—'})")
                safety.log_screenshot(img, s["screenshot_log_dir"], label=f"szn_{naam}")
                vorig_label = naam
                geen_doel_sinds = None  # nieuw scherm → geen-doel-timer schoon
                ir_mislukt = 0          # nieuw scherm → IR-teller schoon
                dood_label, dode_kliks = None, 0  # dode-klik-teller schoon
            if scum_handwerk:
                # Wachten tot Richard écht heeft herladen. Tot 22/8 ging deze
                # vlag uit bij het eerste bekende scherm — en omdat de
                # laadbrowser gewoon als bekend scherm classificeert, klikte
                # het modaal-vangnet 'm meteen weg en liep de lus door alsof
                # er niets was gebeurd. Signaal dat het herladen gelukt is:
                # de in-game datum springt terug. Gebeurt er 15 min niets,
                # dan pakt de lus de draad zelf weer op (nooit stil blijven
                # staan voor een hele nachtrun).
                terug = (laatste_datum is not None
                         and scum_wacht_datum is not None
                         and laatste_datum != scum_wacht_datum)
                if terug:
                    scum_handwerk = False
                    scum_wacht_datum = None
                    gemeld.discard("scum_wacht")
                    meld("↩️ Save is teruggezet — ik pak de draad weer op.")
                elif time.monotonic() - scum_wacht_sinds > 900:
                    scum_handwerk = False
                    scum_wacht_datum = None
                    gemeld.discard("scum_wacht")
                    meld("⌛ 15 min gewacht op een handmatige herlaad — ik ga "
                         "verder met het seizoen zoals het er nu voor staat.")
                elif "scum_wacht" not in gemeld:
                    gemeld.add("scum_wacht")
                    meld("✋ Het automatisch herladen is niet gelukt — zet de "
                         "pre-match save even zelf terug. Ik raak niets aan "
                         "tot de datum terugspringt (max 15 min).")

            # ── transferraam-guard: in-game datum volgen op hub-schermen.
            # OCR is duur: hooguit 1× per 30s afdwingen (26/7, optie 1) — de
            # guard stopt dágen vóór het raam, dus die marge is er ruim. Ligt
            # er toevallig al een pas voor dit frame, dan is de check gratis.
            d = None
            if analyse(img).heeft_woorden() \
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

            # ── beslissing (fase 2b): wélke tak en waarom staat in
            # beslis.py, hieronder alleen de uitvoering. Twee takken zijn
            # "probeer"-takken die niets hoeven te doen; die vragen daarna
            # opnieuw een besluit — precies de oude doorvalvolgorde.
            b = beslis(analyse(img), _staat(), bcfg)

            if b.tak == "uitslag_scan":
                # uitslag van een zojuist gestarte wedstrijd (22/8): niet
                # wachten tot FM toevallig een bekend scherm toont — de
                # Valencia 1-0 Ajax-uitslag stond op `breaking_news` en werd
                # daarom nooit gelezen, dus geen save-scum. De scan navigeert
                # zelf en blijft daarom inline (plan §5.2).
                if beoordeel_uitslag(img, regio, lees_woorden(img)):
                    tracer.precheck("uitslag_scan", True)
                    tracer.tak("uitslag", "uitslag gelezen na eigen wedstrijd")
                    prev = None
                    time.sleep(interval)
                    continue
                b = beslis(analyse(img), _staat(), bcfg,
                           vanaf="uitslag_scan")

            if b.tak == "overig_onbekend":
                # alleen een vers onbekend frame krijgt 1.2s bedenktijd, zodat
                # we niet op overgangsframes klikken (bug 21/7)
                time.sleep(1.2)
                kill.check()
                img = grab(regio)
                if analyse(img).scherm is not Screen.UNKNOWN:
                    prev = None  # inmiddels herkend → gewoon dispatchen
                    time.sleep(interval)
                    continue
                prev = img
                b = beslis(analyse(img), _staat(), bcfg,
                           fase="restgroep")

            if b.tak in _PRECHECK_TAKKEN:
                tracer.precheck(b.tak, True)
            tracer.tak(b.tak, b.reden)

            if b.tak == "modal":
                if klik_indien_voor(b.doel, regio, b.wat):
                    time.sleep(1.0)
                prev = None
                time.sleep(interval)
                continue

            if b.tak == "sel_popup":
                # Richards handmatige fix geautomatiseerd: Ok wegklikken en
                # met Quick Pick een geldige XI laten kiezen.
                sel_ok_pogingen += 1
                if b.actie == "meld":
                    _meld_eenmalig(b, img)
                elif klik_indien_voor(b.doel, regio, b.wat):
                    time.sleep(0.8)
                    kill.check()
                    img2 = grab(regio)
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

            if b.tak == "response_required":
                if b.actie == "meld":
                    _meld_eenmalig(b, img)
                else:
                    tracer.actie("flowstap", flow="response", stap="keuze",
                                 keuze=b.data["keuze"])
                    if klik_indien_voor(b.doel, regio, b.wat):
                        keuzes.append(b.data["keuze"])
                        time.sleep(1.2)
                        prev = None  # gekozen → vers verder
                time.sleep(interval)
                continue

            if b.tak == "praise":
                laatste_praise = laatste_datum
                _bewaar_praise_db(laatste_praise, praise_spelers)
                print(f"    🏋️ praise-ronde gestart (in-game {laatste_datum})")
                praise_flow(regio)
                prev = None
                time.sleep(interval)
                continue

            if b.tak == "persco":
                if klik_indien_voor(b.doel, regio, b.wat):
                    persco_teller += 1
                    time.sleep(1.5)
                time.sleep(interval)
                continue

            # ── de grote vier ────────────────────────────────────────────────
            if b.tak == "wedstrijddag":
                if "kop" in b.data:
                    # wedstrijdkop (tegenstander) vasthouden: de uitslag-scan
                    # gebruikt hem straks om de juiste uitslag te herkennen
                    laatste_kop = re.sub(r"[^a-z]", "", b.data["kop"])
                if b.actie == "meld":
                    _meld_eenmalig(b, img)   # onderling duel: zelf spelen
                elif b.actie == "wacht":
                    pass                     # IR-vangnet heeft al gemeld
                elif b.actie == "doorklik":
                    # geen wedstrijddag(-knop) → gewoon doorklikken; het
                    # blokkeren van "Go To Match" zit in het besluit
                    if b.doel is not None:
                        door_klik(b.doel, regio, img)
                    else:
                        prev = None  # blijven proberen
                else:
                    ir = b.doel
                    if quick_pick_aan and fm_voor():
                        # assistent stelt op (optie 2, 2026-07-24): vangt
                        # blessures/schorsingen af zonder handwerk. Dubbel
                        # gegate op instant_result, dus alleen op wedstrijddag.
                        qp = zoek(img, "quick_pick", 0.90, BOX_QP) \
                            or vind_zin(img, "quick pick")
                        if qp is not None:
                            tracer.actie("flowstap", flow="wedstrijddag",
                                         stap="quick_pick")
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
                        # in-game datum vastleggen: de herlaadflow verifieert
                        # hiermee dat hij straks écht déze save terugzet
                        scum_save_datum = laatste_datum
                        tracer.actie("toets", wat="ctrl+s",
                                     reden="pre-match save",
                                     datum=str(laatste_datum))
                        actor.combo("ctrl", "s")
                        for _ in range(8):  # save-dialoog laten passeren
                            time.sleep(1.0)
                            kill.check()
                            if clf.classify(grab(regio)).screen \
                                    is not Screen.SAVING_GAME:
                                break
                    if klik_indien_voor(ir, regio, "Instant Result"):
                        # dialogenreeks na IR (grab 25/7): eerst de bevestiging
                        # ("leave this match to your staff?" → Confirm, match
                        # plan-dropdown laten we op de default staan), daarna
                        # sóms nog een scherpte-waarschuwing ("[speler] is
                        # lacking in match sharpness... Proceed?" → Yes).
                        gestart = False
                        dialoogbeeld = None   # beeld van de laatste poll
                        for _ in range(4):
                            time.sleep(1.5)
                            kill.check()
                            img2 = grab(regio)
                            knop2 = zoek(img2, "confirm")
                            wat2 = "Confirm"
                            if knop2 is None:
                                knop2 = zoek(img2, "sim_ja")
                                wat2 = "Yes (scherpte-waarschuwing)"
                            if knop2 is None:
                                break
                            tracer.actie("flowstap", flow="ir_dialoog",
                                         stap=wat2,
                                         score=round(float(knop2.score), 3))
                            if klik_indien_voor(knop2, regio, wat2):
                                gestart = True
                        if gestart:
                            # echte voortgangs-check (27/7), verlengd 23/8
                            # (Ajax-PSV, handoff): één check na 2s was te
                            # vroeg — na Confirm kan FM seconden bezig zijn
                            # met de speeldag doorrekenen terwijl Team
                            # Selection nog zichtbaar is, en het 16:17-shot
                            # toont bovendien een Confirm-dialoog die géén
                            # klik ontving. Dus: tot 12s blijven kijken, en
                            # een dialoog die nog openstaat alsnog klikken.
                            gestart = False
                            tot3 = time.monotonic() + 12.0
                            while time.monotonic() < tot3:
                                time.sleep(2.0)
                                kill.check()
                                img3 = grab(regio)
                                dialoogbeeld = img3
                                knop3 = (zoek(img3, "confirm")
                                         or zoek(img3, "sim_ja"))
                                tracer.actie("flowstap", flow="ir_verificatie",
                                             stap="poll",
                                             dialoog_open=knop3 is not None)
                                if knop3 is not None:
                                    # dialoog staat (nog/weer) open: de
                                    # eerdere klik miste -> opnieuw
                                    klik_indien_voor(knop3, regio,
                                                     "Confirm/Yes (retry)")
                                    continue
                                a3 = clf.classify(img3, lees_woorden)
                                weg = (zoek(img3, "instant_result",
                                            box=BOX_IR) is None
                                       or a3.screen
                                       is not Screen.TEAM_SELECTION)
                                if weg:
                                    tracer.actie("flowstap",
                                                 flow="ir_verificatie",
                                                 stap="gestart",
                                                 scherm=a3.label
                                                 or a3.screen.value)
                                    gestart = True  # echt weg -> gestart
                                    break
                            if not gestart:
                                # wát hij dan wél zag hoort in het log
                                # (handoff 24/8): de melding "IR komt niet
                                # op gang" verhulde dat er gewoon een
                                # dialoog openstond die net onder de
                                # drempel bleef — sim_ja scoorde 0.675 bij
                                # drempel 0.80, zes polls lang.
                                scores = ""
                                if dialoogbeeld is not None:
                                    bc = zoek(dialoogbeeld, "confirm", 0.0)
                                    bs = zoek(dialoogbeeld, "sim_ja", 0.0)
                                    scores = (
                                        f" - beste confirm "
                                        f"{bc.score:.2f}" if bc else " - ")
                                    scores += (f", sim_ja {bs.score:.2f}"
                                               if bs else "sim_ja -")
                                print(f"    ⚠️ dialoog geklikt maar Team "
                                      f"Selection staat er nog na 12s"
                                      f"{scores}")
                        if gestart:
                            if wedstrijd_net_gestart:
                                # vorige wedstrijd is gestart maar zijn
                                # resultaatscherm is nooit gelezen (27/7) —
                                # expliciet in het log i.p.v. stilzwijgend
                                wedstrijd_log.append(
                                    (f"uitslag wedstrijd #{wedstrijden} "
                                     f"niet gelezen", "n.v.t."))
                            tracer.actie("flowstap", flow="wedstrijddag",
                                         stap="wedstrijd_gestart",
                                         nummer=wedstrijden + 1)
                            wedstrijden += 1
                            wedstrijd_net_gestart = True
                            scum_scans = 0
                            scum_scan_tijd = 0.0
                            fixture_nav = False
                            ir_mislukt = 0
                            print(f"    ⚡ wedstrijd #{wedstrijden} via "
                                  f"Instant Result gestart")
                            time.sleep(2.0)
                        else:
                            # geen dialoog gezien, óf dialoog geklikt zonder
                            # dat de wedstrijd echt startte (26-27/7) → niet
                            # blind blijven herhalen. Maar: stond FM niet op
                            # de voorgrond, dan is er niets mislukt — dan kon
                            # er alleen niet geklikt worden (dezelfde
                            # verwarring als bug 23/7, nu voor dit pad).
                            if not fm_voor():
                                prev = None
                                time.sleep(interval)
                                continue
                            ir_mislukt += 1
                            if ir_mislukt >= 2 \
                                    and "ir_onbeschikbaar" not in gemeld:
                                gemeld.add("ir_onbeschikbaar")
                                # eerlijker dan "IR komt niet op gang"
                                # (handoff 24/8): het scherm reageert niet,
                                # en de waarschijnlijkste reden is een
                                # dialoog die we niet herkennen. Het
                                # screenshot is dat van de dialoog zelf —
                                # precies wat een handoff nodig heeft om er
                                # een target van te maken.
                                meld("✋ Instant Result geklikt maar Team "
                                     "Selection blijft staan (2 pogingen) — "
                                     "waarschijnlijk een dialoog die ik niet "
                                     "herken. Speel 'm zelf; screenshot "
                                     "gelogd.",
                                     shot=dialoogbeeld
                                     if dialoogbeeld is not None else img)
            elif b.tak == "inbox":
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
                        # op het KLIKPUNT filteren, niet op de linkerrand:
                        # klik() mikt op het midden van het token, dus een
                        # breed token dat net binnen de grens begint liet de
                        # klik buiten de sidebar landen (tracer 23/8: 2x op
                        # x=765 terwijl de grens op 635 lag -> flow gaf op).
                        if t.x + t.w // 2 > wb * 0.35:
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
            elif b.tak == "match_day_overview":
                # de uitslag-beoordeling draait sinds 22/8 schermonafhankelijk
                # (beoordeel_uitslag, vóór de dispatch) — hier alleen nog
                # doorklikken
                if b.doel is not None:
                    door_klik(b.doel, regio, img)
                else:
                    prev = None
            elif b.tak == "meld_en_wacht":
                if naam not in gemeld:
                    gemeld.add(naam)
                    meld(f"✋ {naam}: dit vraagt een oordeel — ik pauzeer hier "
                         f"tot jij het afhandelt (F12 = stoppen).", shot=img)
                time.sleep(interval * 2)
            elif b.tak == "full_time_report":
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
                    wedstrijd_log.append((str(u), "bezig" if slecht else "nee"))
                if slecht and (scum_max is None or herlaad_pogingen < int(scum_max)):
                    key = f"scum_{wedstrijden}_{herlaad_pogingen}"
                    if key not in gemeld:
                        gemeld.add(key)
                        print(f"    📉 slechte uitslag ({u}) → herladen "
                              f"(poging {herlaad_pogingen + 1})")
                        herlaad_pogingen += 1
                        gelukt = herlaad_flow(regio)
                        _boek_scum(str(u), gelukt)
                        if gelukt:
                            print("    🔁 herladen ingezet — nieuwe kans")
                        else:
                            # herlaad_flow heeft gemeld; Richard herlaadt zelf
                            _wacht_op_handwerk()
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
                # gewoon de hoek-knop drukken tot we bij een wedstrijd zijn.
                # Wélke knop (en of "Go To Match" geblokkeerd is) beslist
                # beslis.py; hier alleen het klikken.
                if b.actie == "niets":
                    pass  # Richard zit in de herlaad-menu's: nergens aankomen
                else:
                    knop = b.doel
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

    tracer.staat(**_trace_staat())
    tracer.eind()
    tracer.afsluiten(f"{wedstrijden} wedstrijd(en) gestart")
    stuur_samenvatting()
    return 0
