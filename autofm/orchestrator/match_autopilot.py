"""Fase 1 — Match-autopilot, eerste rijdende versie ("bijrijder-modus").

Wat hij al doet:
  * veilige voortgangsschermen zelf doorklikken (Continue-target uit
    assets/targets/), alleen als FM de voorgrond heeft;
  * tijdens de wedstrijd de matchstate volgen (klok/score via OCR) en
    doelpunten direct naar Telegram pushen;
  * bij interactieschermen (team-talk, persco, wissels, gesprekken) pauzeren
    en Richard via Telegram waarschuwen: mens neemt over, bot kijkt mee —
    en de verkenner-distillatie leert die schermen ondertussen kennen.

Wat bewust nog níet: zelf team-talks/wissels doen (stijlmotor, Fase 4) en
onbeheerd het seizoen doorklikken (transferraam-guard, Fase 3). Draai dit dus
alleen begeleid, met F12 binnen handbereik.

Save-scum (profiel `save_scum`) volgt later; zie docs/ARCHITECTURE.md.
"""
from __future__ import annotations

import time

from autofm import notify, safety
from autofm.config import load_kernspelers, load_settings
from autofm.decision.kernspelers import kies_vervanger
from autofm.decision.style import MatchState as RuleState
from autofm.decision.style import replacement_policy
from autofm.perception import capture, conditie, matchstate
from autofm.perception.screens import Screen, ScreenClassifier
from autofm.perception.templates import TemplateMatcher

# Schermen waar de Continue-/voortgangsknop zonder oordeel geklikt mag worden.
SAFE_CONTINUE = {
    Screen.SAVING_GAME,
    Screen.MATCH_LOADING,
    Screen.LINEUP,
    Screen.KICKOFF,
    Screen.TEAM_NEWS,
    Screen.FULL_TIME_REPORT,
    Screen.BREAKING_NEWS,
}

# Interactie vereist een oordeel → mens neemt over (bijrijder-modus).
# Team-talk en persco zitten hier bewust NIET in: die doet de bot zelf.
HANDS_OFF = {
    Screen.PLAYER_TALK,
    Screen.SUBSTITUTION,
    Screen.TRANSFER_RELATED,
    Screen.INBOX,
    Screen.TEAM_SELECTION,
}


def _groepeer_rijen(words) -> list[list]:
    """Groepeer OCR-woorden per regel (zelfde y ± 14px), links→rechts."""
    rijen: list[list] = []
    for w in sorted(words, key=lambda t: (t.y, t.x)):
        for rij in rijen:
            if abs(rij[0].y - w.y) <= 14:
                rij.append(w)
                break
        else:
            rijen.append([w])
    return [sorted(rij, key=lambda t: t.x) for rij in rijen]


def _rij_box(rij) -> tuple[int, int, int, int]:
    x1 = min(t.x for t in rij)
    y1 = min(t.y for t in rij)
    return (x1, y1, max(t.x + t.w for t in rij) - x1,
            max(t.y + t.h for t in rij) - y1)


def _vind_optie(words, keywords: list[str]):
    """Zoek een OCR-regel die een van de keywords bevat; geef (box, tekst).

    Binnen een regel zoeken we het kleinste venster van opeenvolgende woorden
    dat het keyword bevat, zodat we het optie-element zelf aanklikken en niet
    de hele regel.
    """
    rijen = _groepeer_rijen(words)
    for kw in keywords:  # keywords in profiel-volgorde = voorkeursvolgorde
        for rij in rijen:
            for i in range(len(rij)):
                for j in range(i, min(i + 8, len(rij))):
                    tekst = " ".join(t.text for t in rij[i:j + 1]).lower()
                    if kw in tekst:
                        return _rij_box(rij[i:j + 1]), tekst
    return None


def kies_persco_optie(words, breedte: int, style: dict):
    """Kies een persco-antwoord in Richards toon (respectvol, zelfverzekerd).

    Alleen het rechterpaneel telt (de antwoordopties); regels met vermijd-
    woorden (scheidsrechter, beloften) vallen áltijd af. None = niets past →
    aanroeper draagt over aan Richard.
    """
    p = style.get("persconferentie", {})
    voorkeur = [str(k).lower() for k in p.get("voorkeur_keywords", [])]
    vermijd = [str(k).lower() for k in p.get("vermijd_keywords",
                                             ["referee", "promise"])]
    rechts = [w for w in words if w.x > breedte * 0.55]
    kandidaten = []
    for rij in _groepeer_rijen(rechts):
        tekst = " ".join(t.text for t in rij).lower()
        if len(tekst) < 8 or any(v in tekst for v in vermijd):
            continue
        kandidaten.append((tekst, rij))
    for tekst, rij in kandidaten:      # persco nog niet begonnen → starten
        if "start press conference" in tekst:
            return _rij_box(rij), tekst
    for kw in voorkeur:
        for tekst, rij in kandidaten:
            if kw in tekst:
                return _rij_box(rij), tekst
    return None


def kies_team_talk(words, marge: int, style: dict):
    """Richards regel: 2+ voor → tevreden; anders faith / show what you can do."""
    tt = style.get("team_talk", {})
    if marge >= 2:
        kws = tt.get("optie_bij_voorsprong_2plus", ["pleased", "delighted"])
    else:
        kws = tt.get("optie_anders", ["faith", "show what you can do"])
    return _vind_optie(words, [k.lower() for k in kws])


def bepaal_team(teams: list[dict], thuis: str, uit: str,
                huidig: dict | None = None) -> dict | None:
    """Welk geconfigureerd team speelt hier? Blijf bij `huidig` als dat kan.

    Bij een onderling duel (Ajax–Twente) wint het al actieve team; zonder
    match op de codes verandert er niets.
    """
    codes = {str(t.get("team_code", "")).upper(): t
             for t in teams if t.get("team_code")}
    kandidaten = [codes[c] for c in (thuis.upper(), uit.upper()) if c in codes]
    if not kandidaten or huidig in kandidaten:
        return huidig if huidig in kandidaten else (kandidaten[0] if kandidaten else huidig)
    return kandidaten[0]


def play_match(duur_s: float | None = None, interval: float = 2.0) -> int:
    """Bijrijder-run: klik veilige voortgang, volg de wedstrijd, meld de rest."""
    import cv2

    from autofm.config import load_style

    settings = load_settings()
    style = load_style()
    s = settings["safety"]
    titel = settings.get("game", {}).get("window_title", "Football Manager")
    engine = settings.get("perception", {}).get("ocr_engine") or "rapid"
    teams: list[dict] = settings.get("game", {}).get("teams") or []
    if not teams and settings.get("game", {}).get("team_code"):
        teams = [{"naam": settings["game"]["team_code"],
                  "team_code": settings["game"]["team_code"],
                  "kernspelers": "config/kernspelers.yaml"}]
    actief_team: dict | None = teams[0] if len(teams) == 1 else None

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
        print(f"  {tekst}")
        if notifier is not None:
            notifier.melden(tekst, screenshot=shot)

    meld(f"🤖 Autopilot (bijrijder) gestart — '{kill.hotkey}' stopt direct.")
    deadline = (time.monotonic() + duur_s) if duur_s else None
    laatste_score: tuple[int, int] | None = None
    thuis_code = ""
    eindstand_gemeld = False
    vorig_label: str | None = None
    overgedragen: set[str] = set()
    talk_pogingen = 0
    advies_gedaan = False
    persco_klikken = 0

    def marge() -> int:
        """Eigen doelpunten minus tegen, op basis van de laatst geziene score."""
        code = str((actief_team or {}).get("team_code", "")).upper()
        if laatste_score is None or not code:
            return 0
        if thuis_code.upper() == code:
            return laatste_score[0] - laatste_score[1]
        return laatste_score[1] - laatste_score[0]

    def update_team(st: matchstate.MatchState) -> None:
        nonlocal actief_team
        nieuw = bepaal_team(teams, st.thuis or "", st.uit or "", actief_team)
        if nieuw is not None and nieuw is not actief_team:
            actief_team = nieuw
            meld(f"🏟 Actief team herkend: {actief_team.get('naam', '?')}")

    try:
        while deadline is None or time.monotonic() < deadline:
            kill.check()
            regio = capture.window_region(titel)
            if regio is None or regio["width"] < 400 or regio["height"] < 300:
                time.sleep(interval)
                continue
            img = capture.grab(regio)
            a = clf.classify(img)
            naam = a.label or a.screen.value
            if naam != vorig_label:
                print(f"  scherm: {naam} (bron={a.source or '—'})")
                safety.log_screenshot(img, s["screenshot_log_dir"], label=f"auto_{naam}")
                vorig_label = naam
                talk_pogingen = 0
                advies_gedaan = False
                persco_klikken = 0

            if a.screen is Screen.IN_MATCH:
                st = matchstate.read_match_state(img, engine)
                update_team(st)
                if st.thuis:
                    thuis_code = st.thuis
                if st.score is not None and st.score != laatste_score:
                    if laatste_score is not None:
                        meld(f"⚽ {st.thuis or 'thuis'} {st.score[0]}-{st.score[1]} "
                             f"{st.uit or 'uit'} ({st.minuut or '?'}')", shot=img)
                    laatste_score = st.score
            elif a.screen is Screen.TEAM_TALK:
                from autofm.perception import ocr as _ocr

                talk_pogingen += 1
                keuze = None
                try:
                    keuze = kies_team_talk(_ocr.read_words(img, engine), marge(), style)
                except Exception:  # noqa: BLE001 — OCR-fout → overdragen
                    pass
                fm_voor = titel.lower() in capture.foreground_title().lower()
                verder = None  # doorklik-knop als de talk al gedaan is
                for doel in ("go_to_dugout", "second_half"):
                    m = targets.match_one(img, doel)
                    if m is not None and m.score >= targets.threshold:
                        verder = (doel, m)
                        break
                from autofm.perception.screens import Anchor

                if keuze is not None and talk_pogingen <= 2 and fm_voor:
                    (x, y, bw, bh), tekst = keuze
                    meld(f"🗣 Team-talk (marge {marge():+d}): '{tekst}'")
                    actor.click_anchor(Anchor(
                        a.screen, regio["left"] + x, regio["top"] + y, bw, bh, 1.0))
                    time.sleep(1.0)
                elif verder is not None and fm_voor:
                    doel, m = verder
                    print(f"    -> {doel}")
                    actor.click_anchor(Anchor(
                        a.screen, regio["left"] + m.x, regio["top"] + m.y,
                        m.w, m.h, m.score))
                    time.sleep(1.0)
                elif naam not in overgedragen:
                    overgedragen.add(naam)
                    meld("✋ team_talk: geen passende optie gevonden — neem even over.",
                         shot=img)
            elif a.screen is Screen.TACTICS:
                # Wissel-ADVIES (dry-run): nog niet slepen, wel melden wat het
                # beleid zou doen — validatie vóór we de automaat aanzetten.
                st = matchstate.read_match_state(img, engine)
                update_team(st)
                if st.thuis:
                    thuis_code = st.thuis
                if st.minuut is not None and not advies_gedaan:
                    advies_gedaan = True
                    rijen = conditie.lees_rijen(img, engine)
                    bank = [r for r in rijen if r.bank_slot is not None]
                    moe = [r for r in rijen
                           if r.kleur in conditie.MOE and r.bank_slot is None
                           and "GK" not in r.posities.upper()]  # keeper-guardrail
                    if rijen and moe:
                        w = style.get("wissels", {})
                        beleid = replacement_policy(style, RuleState(
                            minute=st.minuut, score_diff=marge()))
                        kern = load_kernspelers(
                            (actief_team or {}).get("kernspelers"))
                        adviezen, gebruikt = [], []
                        for r in moe:
                            v = kies_vervanger(beleid, r.posities, bank, kern,
                                               gebruikt, speler_uit=r.naam) if kern else None
                            if v is not None:
                                gebruikt.append(v.naam)
                                adviezen.append(f"{r.naam} ({r.kleur}) → "
                                                f"{v.naam} erin ({v.rol})")
                            else:
                                adviezen.append(f"{r.naam} ({r.kleur}) eruit — "
                                                f"{beleid.replace('_', ' ')}")
                        if st.minuut >= int(w.get("niet_voor_minuut", 60)):
                            meld(f"🔁 Wisseladvies ({st.minuut}'): "
                                 + "; ".join(adviezen)
                                 + ". (advies-modus: ik sleep nog niet zelf)")
                        else:
                            meld(f"🔁 Conditie-signaal ({st.minuut}'): "
                                 + "; ".join(adviezen)
                                 + f" — nog vóór wisselminuut "
                                   f"{w.get('niet_voor_minuut', 60)}.")
                    elif rijen:
                        print(f"    conditie: {len(rijen)} spelers gelezen, "
                              f"iedereen fit (bank: {len(bank)})")
            elif a.screen is Screen.PRESS_CONFERENCE:
                # Persco in Richards toon: per tick verse OCR (content wisselt
                # per vraag binnen hetzelfde schermlabel), klik-cap als rem.
                from autofm.perception import ocr as _ocr

                keuze = None
                try:
                    keuze = kies_persco_optie(_ocr.read_words(img, engine),
                                              img.shape[1], style)
                except Exception:  # noqa: BLE001 — OCR-fout → overdragen
                    pass
                fm_voor = titel.lower() in capture.foreground_title().lower()
                if keuze is not None and persco_klikken < 40 and fm_voor:
                    (x, y, bw, bh), tekst = keuze
                    persco_klikken += 1
                    if persco_klikken == 1:
                        meld("🎙 Persconferentie — ik beantwoord in jouw toon "
                             "(respectvol, zelfverzekerd; geen scheids, geen beloften).")
                    print(f"    -> persco: '{tekst[:60]}'")
                    from autofm.perception.screens import Anchor

                    actor.click_anchor(Anchor(
                        a.screen, regio["left"] + x, regio["top"] + y, bw, bh, 1.0))
                    time.sleep(1.5)
                elif keuze is None and naam not in overgedragen:
                    overgedragen.add(naam)
                    meld("✋ persco: geen optie die bij je toon past — neem even over.",
                         shot=img)
            elif a.screen in HANDS_OFF:
                if naam not in overgedragen:
                    overgedragen.add(naam)
                    meld(f"✋ {naam}: neem even over (dit handel ik nog niet zelf af).",
                         shot=img)
            elif a.screen in SAFE_CONTINUE or a.screen is Screen.UNKNOWN:
                if a.screen is Screen.UNKNOWN:
                    # laadframes classificeren even als unknown mét zichtbare
                    # Continue-knop (hub-navbalk) — niet blind klikken maar
                    # eerst kijken of het scherm zich binnen ~1s herpakt
                    time.sleep(1.2)
                    kill.check()
                    img2 = capture.grab(regio)
                    a2 = clf.classify(img2)
                    if a2.screen is not Screen.UNKNOWN:
                        prev = img2  # echt scherm verscheen → volgende tick verwerkt het
                        vorig_label = None
                        continue
                    img = img2
                if a.screen is Screen.MATCH_LOADING:
                    # nieuwe wedstrijd → scoregeheugen leeg (post-match talk
                    # van de vórige wedstrijd had de eindstand nog nodig)
                    laatste_score = None
                    thuis_code = ""
                    eindstand_gemeld = False
                knop = targets.match_one(img, "continue")
                if knop is not None and knop.score >= targets.threshold:
                    if titel.lower() in capture.foreground_title().lower():
                        print(f"    -> Continue ({knop.score:.2f})")
                        from autofm.perception.screens import Anchor

                        actor.click_anchor(Anchor(
                            a.screen, regio["left"] + knop.x, regio["top"] + knop.y,
                            knop.w, knop.h, knop.score))
                        time.sleep(1.0)  # UI de tijd geven om te reageren
                if a.screen is Screen.FULL_TIME_REPORT and laatste_score is not None \
                        and not eindstand_gemeld:
                    # zelfde rapport-scherm verschijnt ook bij rust → alleen
                    # als de klok 90+ zegt (of onleesbaar is) is het einde
                    st = matchstate.read_match_state(img, engine)
                    if st.minuut is None or st.minuut >= 90:
                        meld(f"🏁 Eindstand {laatste_score[0]}-{laatste_score[1]} — "
                             f"wedstrijd afgerond.")
                        eindstand_gemeld = True
            time.sleep(interval)
    except KeyboardInterrupt:
        pass  # kill-switch of Ctrl+C

    meld("🤖 Autopilot gestopt.")
    return 0
