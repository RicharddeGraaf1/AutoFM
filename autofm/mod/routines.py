"""Vaste routines naast de speel-lus (regels van Richard, overgenomen uit de schermvariant van AutoFM).

1. Praise — elke maand: Squad › Training › Individual Training; elke speler met een trainingsrating
   strikt hoger dan 8.0 prijzen (Praise Training/Development → "keep going" → End Chat). Per speler
   hooguit één keer per 30 dagen (FM heeft zelf ook een afkoeling: dan is de knop er niet).
2. Scouting Finished — bericht "I have now finished scouting <naam>." → die speler opnieuw scouten:
   rechtsklik op de naam → Report → Assign to Scouting Pool → For 4 Matches (dan blijft zijn
   interesse in onze club warm).

Contextmenu's zijn geen gewone knoppen: die gaan met de muis (positie via de mod, /waar).
Geheugen (laatste praise per speler, al opnieuw gescoute spelers) in logs/mod_routines.json.
"""
import datetime
import json
import pathlib
import re
import time

from autofm.mod import pauze
from autofm.mod.client import Mod, schoon

GEHEUGEN = pathlib.Path(__file__).resolve().parents[2] / "logs" / "mod_routines.json"
PRAISE_DREMPEL = 8.0          # strikt groter dan (8.00 telt niet)
PRAISE_INTERVAL = 30          # dagen per speler
PRAISE_DREMPEL_27 = 7.0       # FM27: Richard wil altijd prijzen (29 okt 2026)
# FM27 (1 nov 2026): de ronde viel op de 1e-3e van de maand en 30 dagen afkoeling sloeg zo elke tweede maand over
# (2 sep → 1 okt = 29 dagen); nu om de 14 dagen een ronde en 25 dagen per speler
PRAISE_INTERVAL_27 = 25
PRAISE_RONDE_27 = 14
PRAISE_DREMPEL_JEUGD = 8.0    # Jong Ajax en U19: strikt boven de 8 (Richard 2 nov 2026)
JEUGDTEAMS_27 = ("Jong Ajax", "Ajax U19s")
PRAISE_DREMPEL_BAND = 7.0     # lagere drempel voor spelers zonder goede band met de manager (benchmark-actie)
PRAISE_OPTIES = ("keep going", "well done", "keep it up")       # Quick Chat: training, ontwikkeling, positie/rol
PRAISE_ITEM = "Praise Training/Development"
PRAISE_TERUG = ("won't push the issue", "leave you be")     # speler vindt dat hij het niet verdient: niet doordrukken
SCOUT_ZIN = re.compile(r"finished scouting (.+?)\.(?:\s|$)", re.IGNORECASE)   # zin loopt door na de naam
RATING = re.compile(r"^\d{1,2}[.,]\d{1,2}$")


def geheugen() -> dict:
    try:
        return json.loads(GEHEUGEN.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"praise_ronde": "", "praise": {}, "gescout": {}}


def bewaar(g: dict):
    GEHEUGEN.parent.mkdir(exist_ok=True)
    GEHEUGEN.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")


def geheugen_bewaar(naam: str):
    """Geheugen vastleggen bij een herlaadpunt: wat de routines ná dat punt doen, is na het laden in FM niet gebeurd."""
    import shutil
    from autofm.mod import transfers
    for f in (GEHEUGEN, transfers.GEHEUGEN):
        shutil.copy(f, f.with_suffix(f".{naam}.json"))


def geheugen_terug(naam: str):
    """Praise, verlengingen e.d. uit een herladen poging tellen niet (3 nov 2026: praise 'gedaan' maar in de save verdwenen)."""
    import shutil
    from autofm.mod import transfers
    for f in (GEHEUGEN, transfers.GEHEUGEN):
        kopie = f.with_suffix(f".{naam}.json")
        if kopie.exists():
            shutil.copy(kopie, f)


def _menu(mod: Mod) -> list[str]:
    """Teksten van open contextmenu's (alles boven de bovenbalk en het gewone scherm)."""
    t = mod._vraag("/tekst2")
    if not isinstance(t, list) or not t:
        return []
    # alleen de bovenste laag: in een geopend FM27-bericht (laag 6) telde anders het hele scherm als menu;
    # het contextmenu zelf ligt daarboven (laag 19, 1 nov 2026)
    top = max(x["boven"] for x in t)
    return [schoon(x["t"]) for x in t if x["boven"] == top] if top > 2 else []


def _esc(mod: Mod = None):
    """Open contextmenu sluiten. Escape doet dat in FM niet; een klik op een lege plek (rechts van het
    kruimelpad bovenin) wel. Zonder mod: alleen Escape (Quick Chat e.d.)."""
    import pyautogui
    if mod is None:
        pyautogui.press("esc")
        return
    for _ in range(2):
        if not _menu(mod):
            return
        mod.klik_xy(1000, 106); time.sleep(0.6)


# ---- 1. praise -------------------------------------------------------------------------------

def praise_nodig(d: datetime.date) -> bool:
    """Eén ronde per kalendermaand (de eerste rustige dag van de maand); mislukt → de volgende dag opnieuw."""
    g = geheugen()
    if not d or g.get("praise_poging") == d.isoformat():
        return False
    from autofm.mod.client import FM
    if FM != "26":
        laatst = g.get("praise_ronde")
        return not laatst or (d - datetime.date.fromisoformat(laatst)).days >= PRAISE_RONDE_27
    return g.get("praise_ronde", "")[:7] != d.isoformat()[:7]


def _wacht_klik(mod: Mod, tekst: str, wacht: float = 8) -> bool:
    """Klik zodra de knop in beeld is (schermen bouwen soms even op)."""
    t0 = time.time()
    while time.time() - t0 < wacht:
        # hoofdletterongevoelig: FM27 heeft de menu's in hoofdletters (SQUAD, TRAINING)
        if tekst.lower() in {k.lower() for k in mod.knoppen()} and mod.klik(tekst).get("ok"):
            return True
        time.sleep(1)
    return False


def ratings(mod: Mod) -> dict[str, float]:
    """Individual Training-lijst → {speler: trainingsrating}. Volgorde in de lijst: naam, rol, positie, rating."""
    kn = mod._vraag("/knoppen2")
    namen = {schoon(b["t"]) for b in kn if b["boven"] == 2} if isinstance(kn, list) else set()
    uit, naam = {}, None
    for x in mod._vraag("/tekst2"):
        if x["boven"] != 2:
            continue
        t = schoon(x["t"])
        if t in namen:
            naam = t
        elif naam and (RATING.match(t) or t == "-"):
            if t != "-":
                uit[naam] = float(t.replace(",", "."))
            naam = None
    return uit


CATEGORIEEN27 = ["Attacking Tactical", "Attacking Technical", "Defending Tactical", "Defending Technical",
                 "Possession Tactical", "Possession Technical", "Goalkeeping", "Fitness", "Set Pieces"]


def clubweergave(mod: Mod) -> bool:
    """FM27: als manager én bondscoach staat de bovenbalk soms op het nationale team (menu's NATIONAL POOL/NATION);
    dan het tweede icoon linksboven (wissel naar de club, x≈180) aanklikken. True = clubweergave."""
    for _ in range(2):
        kop = mod.tekst()[:10]
        if "NATION" not in kop and "NATIONAL POOL" not in kop:
            return True
        mod.klik_xy(180, 25); time.sleep(3)
    return "NATION" not in mod.tekst()[:10]


def coaches_verdelen(mod: Mod, log=print) -> dict[str, float]:
    """FM27: Training › Coach Assignments › 'Ask Assistant to Assign' (nieuwe coaches over de categorieën), daarna de
    'Lead Coach Rating' per categorie lezen (sterren, /sterren: onderste rij). Richard: zo dicht mogelijk bij 5★."""
    r = {}
    for poging in range(3):                               # scherm bouwt soms traag op (na een wedstrijddag)
        clubweergave(mod)
        mod.klik("TRAINING"); time.sleep(2.5)
        mod.klik_muis("Coach Assignments"); time.sleep(3)
        if _wacht_klik(mod, "Ask Assistant to Assign", wacht=8):
            r = {"ok": True}; time.sleep(2.5)
            break
        _esc(mod); time.sleep(2)
    vk = mod.voorste_laag()[0]
    for ja in ("Yes", "Confirm", "OK", "Ok"):
        if ja in vk:
            mod.klik_zeker(ja); time.sleep(2)
            break
    sterren = mod._vraag("/sterren")
    uit = {}
    if isinstance(sterren, list) and sterren:
        rijen = {}
        for s in sterren:
            rijen.setdefault(s["y"], []).append(s)
        # Lead Coach Rating: de rij met 9 sterren die het dichtst bij het label 'Lead Coach Rating' ligt
        w = mod._vraag("/waar", t="Lead Coach Rating")
        kand = [y for y, r in rijen.items() if len(r) >= len(CATEGORIEEN27)]
        # /sterren geeft UI-eenheden (panel 1679 breed), /waar schermpixels (1920): omrekenen
        doel = w["y"] * 1679 / w["breed"] if w.get("ok") else None
        onder = (min(kand, key=lambda y: abs(y - doel)) if doel is not None and kand else max(kand, default=None))
        rij = sorted(rijen.get(onder, []), key=lambda s: s["x"])
        # m_minValue in halve sterren (1 = ½★); 10 = 5★
        uit = {c: s["min"] / 2 for c, s in zip(CATEGORIEEN27, rij)}
    log(f"🧑‍🏫 coaches verdeeld ({'ok' if r.get('ok') else 'knop niet gevonden'}): "
        + ", ".join(f"{c} {v:g}★" for c, v in uit.items()))
    mod.klik("PORTAL"); time.sleep(2)
    return uit


def ratings27(mod: Mod) -> dict[str, float]:
    """FM27 Training › Individual Training: teksten per regel naam, rol (of uitlenende club), positie, rating."""
    uit = {}

    def lees():
        t = [schoon(x) for x in mod.tekst()]
        for i, x in enumerate(t):
            if (RATING.match(x) and i >= 3 and t[i - 3] not in ("Player", "Training Rating")
                    and "(" not in t[i - 3] and len(t[i - 3]) > 3):      # niet de opstellingsrijen van een verborgen tab
                uit.setdefault(t[i - 3], float(x.replace(",", ".")))

    # 1 nov 2026: bij een grote selectie staan alleen de eerste ±14 regels in beeld en het slepen hieronder
    # werkte niet (Mokio, Ouazane, Rosa, Felida 8.8-9.5 nooit geprezen). Daarom eerst aflopend op rating
    # sorteren (echte muisklik op de kop wisselt op/af): de hoogste staan dan altijd in beeld.
    for _ in range(3):
        rs = [float(x.replace(",", ".")) for x in mod.tekst() if RATING.match(x)]
        if len(rs) < 2 or rs[0] >= rs[-1]:
            break
        mod.klik_muis("Training Rating"); time.sleep(2)
    lees()
    # de lijst is gevirtualiseerd (±14 regels in beeld): schuifbalk (x≈583) in stappen omlaag slepen
    try:
        import pyautogui
        from autofm.mod.client import fm_voor
        if fm_voor():
            y = 300
            for _ in range(4):
                pyautogui.moveTo(583, y); pyautogui.mouseDown(); pyautogui.moveTo(583, y + 180, duration=0.3)
                pyautogui.mouseUp(); y += 180; time.sleep(1); lees()
    except Exception:
        pass
    return uit


def naar_individuele_training(mod: Mod, team: str = "First Team") -> bool:
    """Individual Training van 'team' openen en controleren dat het scherm er echt staat: TRAINING opende na een
    wedstrijd of team-selectie soms niets (19-29 dec 2028: vier praise-rondes zonder cijfers, 3 nov 2026)."""
    for poging in range(3):
        _esc(mod); time.sleep(0.6)
        clubweergave(mod)
        if team == "First Team":
            mod.klik("TRAINING"); time.sleep(2.5)
            mod.klik_muis("Individual Training"); time.sleep(3)
        else:
            # het filter op het trainingsscherm van het eerste elftal toont deze spelers niet (2 nov 2026)
            mod.klik("SQUAD"); time.sleep(2.5)
            w = mod._vraag("/waar", t="SQUAD")
            if not w.get("ok"):
                continue
            mod.klik_xy(w["x"] + 38, w["y"]); time.sleep(1.2)
            menu = _menu(mod)
            if team not in menu:
                continue
            # op positie: op tekst kan de klik op een clublink elders in beeld belanden (2 nov 2026). Regels: y = 67 + 34,3 per stuk
            mod.klik_xy(357, round(67 + 34.3 * menu.index(team))); time.sleep(1.2)
            if "Individual Training" not in _menu(mod) or not mod.klik_muis("Individual Training", haaks=True):
                continue
            time.sleep(4)
        t = mod.voorste_laag()[1]
        if "Training Rating" in t and "Detailed" in t:
            return True
        mod.klik("PORTAL"); time.sleep(2.5)
    return False


def _prijs27(mod: Mod, g: dict, naam: str, r: float, d: datetime.date, geprezen: list[str]) -> bool:
    """Rij is gekozen op Individual Training: paneel-Actions › 'Praise Training/Development'. Die regel ontbreekt als de
    speler net iets gehoord heeft of verhuurd is (Bouwman en Janse, 6 feb 2029); dan niet alsnog over iets anders prijzen.
    Antwoordt de speler dat hij het niet verdient, dan niet doordrukken. → False als het menu niet openging."""
    import pyautogui
    from autofm.mod.training27 import ACTIONS_XY
    pyautogui.click(*ACTIONS_XY); time.sleep(1.5)
    menu = _menu(mod)
    if PRAISE_ITEM not in menu:
        _esc(mod); time.sleep(0.6)
        if "Request Training Report" not in menu:
            return False
        g["praise"][naam] = d.isoformat(); bewaar(g)
        geprezen.append(f"{naam}: geen optie")
        return True
    if not mod.klik_muis(PRAISE_ITEM):
        _esc(mod); return False
    time.sleep(2.5)
    vk = mod.voorste_laag()[0]
    optie = next((k for o in PRAISE_OPTIES for k in vk if o in k.lower()), None)
    if optie:
        mod.klik_zeker(optie); time.sleep(2)
    for _ in range(3):
        vk = mod.voorste_laag()[0]
        if "End Chat" in vk:
            mod.klik_zeker("End Chat"); time.sleep(1.5)
            break
        terug = next((k for o in PRAISE_TERUG for k in vk if o in k), None)
        if not terug:
            break
        mod.klik_zeker(terug); time.sleep(2)
    g["praise"][naam] = d.isoformat(); bewaar(g)
    geprezen.append(f"{naam} ({r:.2f})" if optie else f"{naam}: geen optie")
    return True


def _prijs_team(mod: Mod, team: str, doelen: dict[str, float], g: dict, d: datetime.date, geprezen: list[str], log=print) -> int:
    """De lijst van Individual Training langs (geen zoekvak, Richard 3 nov 2026). → aantal spelers dat niet gelukt is."""
    from autofm.mod import training27 as tr
    from autofm.mod.client import fm_voor
    open_ = dict(doelen)
    for _ in range(1 if pauze.gepauzeerd() else 2):      # tweede keer vanaf boven: rijen die boven de schuifpositie bleven staan
        tr._naar_boven()
        while open_ and fm_voor() and not pauze.gepauzeerd():
            rijen = [n for n, _p in tr._rijen(tr._lijst(mod)[1]) if n in open_]
            naam = next((n for n in rijen if tr._kies_rij(mod, n)), None)
            if naam is None:
                if not tr._omlaag():
                    break
                continue
            r = open_.pop(naam)
            if not _prijs27(mod, g, naam, r, d, geprezen):
                log(f"🏋️ praise {team}: {naam}: Actions-menu niet goed")
            if "Training Rating" not in mod.voorste_laag()[1]:   # gesprek hield het scherm vast
                if not naar_individuele_training(mod, team):
                    return len(open_)
                tr._naar_boven()
        if not open_:
            break
    if pauze.gepauzeerd():
        return len(open_)
    for naam in open_:
        log(f"🏋️ praise {team}: {naam} niet in de lijst te kiezen")
    return len(open_)


def praise27(mod: Mod, d: datetime.date, log=print) -> list[str]:
    """FM27: prijzen vanaf Individual Training. Eerste elftal vanaf 7.0 (Richard 29 okt 2026: altijd spelers prijzen), Jong Ajax
    en U19 strikt boven de 8 (2 nov 2026); elke speler hooguit eens per PRAISE_INTERVAL_27 dagen."""
    g = geheugen()
    g["praise_poging"] = d.isoformat(); bewaar(g)
    geprezen = []
    mislukt = 0
    jeugd_gelezen = False
    vorige_ronde = g.get("praise_ronde")

    def aan_de_beurt(naam: str) -> bool:
        vorig = g["praise"].get(naam)
        return not vorig or (d - datetime.date.fromisoformat(vorig)).days >= PRAISE_INTERVAL_27

    def cijfers(team: str) -> dict[str, float]:
        for _ in range(2):                               # 5 feb 2029: één keer geen cijfers van Jong Ajax
            rs = ratings27(mod) if naar_individuele_training(mod, team) else {}
            if rs:
                return rs
        return {}

    try:
        rs = cijfers("First Team")
        if not rs:
            log("🏋️ praise: geen trainingsratings gelezen — morgen opnieuw")
            return geprezen
        g["praise_ronde"] = d.isoformat()
        mislukt += _prijs_team(mod, "First Team", {n: r for n, r in rs.items() if r >= PRAISE_DREMPEL_27 and aan_de_beurt(n)},
                               g, d, geprezen, log)
        jeugd_gelezen = True
        for team in JEUGDTEAMS_27:
            if pauze.gepauzeerd():
                jeugd_gelezen = False
                break
            cijf = cijfers(team)
            if not cijf:
                jeugd_gelezen = False
                log(f"🏋️ praise: geen cijfers van {team} — morgen opnieuw")
            mislukt += _prijs_team(mod, team, {n: r for n, r in cijf.items()
                                               if r > PRAISE_DREMPEL_JEUGD and n not in rs and aan_de_beurt(n)},
                                   g, d, geprezen, log)
        return geprezen
    finally:
        g["praise_mislukt"] = mislukt
        if mislukt or not jeugd_gelezen:                 # 3 nov 2026: mislukte rondes telden toch als gedaan; wie al geprezen is slaat aan_de_beurt over
            g["praise_ronde"] = vorige_ronde
        bewaar(g)
        if not pauze.gepauzeerd():
            _esc(mod); time.sleep(0.6)
            mod.klik("PORTAL"); time.sleep(2)


def praise(mod: Mod, d: datetime.date, log=print) -> list[str]:
    """Praise-ronde; geeft de geprezen spelers terug. Eindigt altijd weer op de Portal."""
    from autofm.mod.client import FM
    if FM != "26":
        return praise27(mod, d, log)
    g = geheugen()
    g["praise_poging"] = d.isoformat(); bewaar(g)           # mislukt het, dan morgen opnieuw (niet elke stap)
    geprezen = []
    try:
        for stap in ("Squad", "Training", "Individual Training"):
            if not _wacht_klik(mod, stap):
                log(f"🏋️ praise: '{stap}' niet gevonden — morgen opnieuw (knoppen: {mod.knoppen()[:25]})")
                return geprezen
            time.sleep(2)
        rs = ratings(mod)
        if not rs:
            log("🏋️ praise: geen trainingsratings gelezen — morgen opnieuw")
            return geprezen
        g["praise_ronde"] = d.isoformat()
        from autofm.mod.benchmark import lees_acties
        band_laag = set(lees_acties().get("band_laag") or [])     # benchmark: nog geen goede band met de manager
        for naam, r in sorted(rs.items(), key=lambda x: -x[1]):
            if r <= (PRAISE_DREMPEL_BAND if naam in band_laag else PRAISE_DREMPEL):
                continue
            vorig = g["praise"].get(naam)
            if vorig and (d - datetime.date.fromisoformat(vorig)).days < PRAISE_INTERVAL:
                continue
            if not mod._vraag("/kies", post=True, t=naam).get("ok"):
                continue
            time.sleep(1.5)
            if "Praise Training/Development" not in mod.knoppen():
                g["praise"][naam] = d.isoformat()            # FM's eigen afkoeling (net al geprezen)
                continue
            mod.klik_zeker("Praise Training/Development"); time.sleep(1.5)
            vk = mod.voorste_laag()[0]
            optie = next((k for o in PRAISE_OPTIES for k in vk if o in k.lower()), None)
            if not optie:
                log(f"🏋️ praise {naam}: geen bekende Quick Chat-optie ({vk[:5]})")
                if "End Chat" in vk:
                    mod.klik_zeker("End Chat")
                else:
                    _esc()
                time.sleep(1)
                continue
            mod.klik_zeker(optie); time.sleep(1.5)
            if "End Chat" in mod.voorste_laag()[0]:
                mod.klik_zeker("End Chat"); time.sleep(1.2)
            g["praise"][naam] = d.isoformat()
            geprezen.append(f"{naam} ({r:.2f})")
        return geprezen
    finally:
        bewaar(g)
        mod.klik("Portal"); time.sleep(2)


# ---- 2. scouting finished ----------------------------------------------------------------------

def scout_naam(teksten: list[str]) -> str | None:
    """Naam uit 'I have now finished scouting <naam>.' (de berichttekst; de kop heeft een andere volgorde)."""
    for t in teksten:
        m = SCOUT_ZIN.search(t)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return None


def opnieuw_scouten(mod: Mod, naam: str, d: datetime.date, log=print, via_profiel: bool = False) -> str:
    """Rechtsklik op de naam-link → Report → Assign to Scouting Pool → For 4 Matches. via_profiel: eerst het
    profiel via de zoekbalk openen en het menu onder 'Actions' gebruiken (zelfde items, FM27)."""
    g = geheugen()
    if g["gescout"].get(naam) == d.isoformat():
        return "al gedaan"
    g["gescout"][naam] = d.isoformat(); bewaar(g)
    uitkomst = "gestrand"
    try:
        if via_profiel:
            from autofm.mod.transfers import profiel_openen
            if not profiel_openen(mod, naam):
                uitkomst = "profiel niet gevonden"
                return uitkomst
            if not mod.klik_muis("Actions"):
                return "Actions niet gevonden"
        elif not mod.klik_muis(naam, "right"):
            return "naam niet gevonden"
        time.sleep(1.2)
        for stap in ("Report", "Assign to Scouting Pool", "For 4 Matches"):
            menu = _menu(mod)
            if any(t in menu for t in ("Scouting In Progress", "Cancel Assignment", "Remove From Scouting Pool")):
                uitkomst = "wordt al gescout"
                return uitkomst
            if stap not in menu:
                log(f"🔭 {naam}: '{stap}' niet in het menu ({menu[:8]})")
                return uitkomst
            mod.klik_muis(stap, haaks=True); time.sleep(1.0)
        uitkomst = "4 wedstrijden in de scoutingpool"
        return uitkomst
    finally:
        _esc(mod)                                            # menu nooit open laten staan
        log(f"🔭 {naam}: {uitkomst}")


SCOUT_ONDERWERP = re.compile(r"^Scouting Finished - (.+)$")
DAGKOP = re.compile(r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \w{3} \d{1,2}\w\w$")


def scoutberichten_nodig(d: datetime.date) -> bool:
    return bool(d) and geheugen().get("scoutbericht_dag") != d.isoformat()


def scoutberichten(mod: Mod, d: datetime.date, log=print) -> list[str]:
    """FM27 (Richard 1 nov 2026: 'werkte altijd op het Scouting Finished-nieuwsbericht'): de bot ziet zo'n bericht
    alleen als het toevallig vooraan staat (2R-run: 6× in 4 maanden). Daarom eens per dag Portal › Messages
    doorlopen: elk nieuw 'Scouting Finished - <naam>' openen en de speler opnieuw in de scoutingpool zetten."""
    g = geheugen()
    g["scoutbericht_dag"] = d.isoformat(); bewaar(g)
    gedaan = set(g.get("scoutberichten", []))
    uit = []
    clubweergave(mod)
    mod.klik("PORTAL"); time.sleep(2)
    if not mod.klik_muis("Messages"):
        return uit
    time.sleep(2.5)
    dag, nieuw = "", []
    for t in (schoon(x) for x in mod.tekst()):
        if DAGKOP.match(t):
            dag = t
        elif (m := _scout_onderwerp(t)) and f"{m}|{dag}" not in gedaan and (m, dag) not in nieuw:
            nieuw.append((m, dag))
    for naam, dag in nieuw:
        if pauze.gepauzeerd():
            break
        if mod.klik_muis(f"Scouting Finished - {naam}"):
            time.sleep(2.5)
            uit.append(f"{naam}: {opnieuw_scouten(mod, naam, d, log=log)}")
        else:
            # 1 nov 2026: oudere berichten staan buiten beeld in de (gevirtualiseerde) lijst → via het profiel
            uit.append(f"{naam}: {opnieuw_scouten(mod, naam, d, log=log, via_profiel=True)} (via profiel)")
            mod.klik("PORTAL"); time.sleep(1.5); mod.klik_muis("Messages"); time.sleep(2)
        g = geheugen()
        g["scoutberichten"] = (g.get("scoutberichten", []) + [f"{naam}|{dag}"])[-300:]
        bewaar(g)
    mod.klik("PORTAL"); time.sleep(1.5)
    return uit


def _scout_onderwerp(t: str) -> str | None:
    m = SCOUT_ONDERWERP.match(t)
    return m.group(1).strip() if m else None


# ---- 2b. FM27: shortlist blijven scouten (Richard 31 okt 2026) --------------------------------------

# 1 nov 2026: hoofdroute is weer het Scouting Finished-bericht (scoutberichten); de shortlistronde is het vangnet
# voor spelers zonder lopende opdracht en leest de interesse
SHORTLIST_DAGEN = 28
POOL_DUUR = ("Until Further Notice", "Indefinitely", "For 6 Months", "For 3 Months", "For 1 Month", "For 4 Matches")


def shortlist_nodig(d: datetime.date) -> bool:
    g = geheugen(); laatst = g.get("shortlist_dag")
    if g.get("shortlist_poging") == d.isoformat():
        return False                                 # vandaag al geprobeerd (mislukt): morgen opnieuw
    return not laatst or (d - datetime.date.fromisoformat(laatst)).days >= SHORTLIST_DAGEN


def _shortlist_rijen(vt: list[str]) -> dict[str, str]:
    """{naam: Player's Interest} uit de shortlisttabel: naam, leeftijd, land (3 hoofdletters), club, positie,
    rol, interesse, waarde, ..."""
    rijen = {}
    for i in range(len(vt) - 7):
        if vt[i + 1].isdigit() and len(vt[i + 2]) == 3 and vt[i + 2].isupper() and not vt[i].isdigit():
            rijen[vt[i]] = vt[i + 6]
    return rijen


def shortlist_scouten(mod: Mod, d: datetime.date, log=print) -> dict[str, str]:
    """Recruitment › Shortlists: rapporten maandelijks laten verversen en elke speler zonder lopende opdracht weer
    laten scouten (rechtsklik › 'Fully Scout …'; 'Scouting In Progress' = loopt nog; anders Report › 'Assign to
    Scouting Pool'). Houdt de
    'Player's Interest' bij, zodat te zien is of iemand in januari wil komen. Geeft {naam: uitkomst}."""
    g = geheugen(); g["shortlist_poging"] = d.isoformat(); bewaar(g)
    if not mod.klik("RECRUITMENT").get("ok"):
        # bondscoach (Richards save): FM staat soms in de Oranje-omgeving (NATIONAL POOL i.p.v. RECRUITMENT);
        # 'First Team' bovenin brengt je terug naar de club
        mod.klik("First Team"); time.sleep(2.5)
        mod.klik("RECRUITMENT")
    time.sleep(2)
    mod.klik("Shortlists"); time.sleep(2)
    vt = mod.voorste_laag()[1]
    if not any(t.startswith("Shortlists (") for t in vt):
        log("🔭 shortlist: scherm niet gevonden"); return {}
    g = geheugen(); g["shortlist_dag"] = d.isoformat(); bewaar(g)
    if mod.lijst("Scout report updates:").get("tekst") == "Never":
        mod.lijst("Scout report updates:", "1"); time.sleep(1.5)          # index 1 = '1 month'
        if "Confirm" in mod.voorste_laag()[0]:
            mod.klik_zeker("Confirm"); time.sleep(1.2)
        log(f"🔭 shortlist: rapporten verversen → {mod.lijst('Scout report updates:').get('tekst')}")
    # de tabel tekent ±20 rijen en scrollen met het muiswiel werkt niet (31 okt): tabel groot, dan op naam
    # sorteren (oplopend en aflopend) zodat elke speler een keer in beeld komt
    rijen, oud, uit = {}, g.get("shortlist", {}), {}
    if "Expand Table" in mod.voorste_laag()[0]:
        mod.klik("Expand Table"); time.sleep(2)
    for sorteer in (False, True, True):
        if pauze.gepauzeerd():
            return uit
        if sorteer:
            mod.klik_muis("Name"); time.sleep(2)              # alleen een echte muisklik sorteert
        alle = _shortlist_rijen(mod.voorste_laag()[1])
        rijen.update(alle)
        zicht = {n: i for n, i in alle.items() if n not in uit and mod._vraag("/waar", t=n).get("ok")}
        _shortlist_ronde(mod, zicht, oud, uit, log)
    if "Minimise Table" in mod.voorste_laag()[0]:
        mod.klik("Minimise Table"); time.sleep(1)
    for n in rijen:
        uit.setdefault(n, "niet in beeld")
    g = geheugen(); g["shortlist"] = rijen; bewaar(g)
    nieuw = [n for n, u in uit.items() if u != "loopt"]
    willen = [n for n, i in rijen.items() if i not in ("None", "No interest")]
    log(f"🔭 shortlist {d}: {len(rijen)} spelers, {len(nieuw)} opnieuw/anders ({', '.join(f'{n}: {uit[n]}' for n in nieuw[:6])})"
        + (f"; interesse: {', '.join(f'{n} ({rijen[n]})' for n in willen)}" if willen else ""))
    return uit


def _shortlist_ronde(mod: Mod, rijen: dict, oud: dict, uit: dict, log):
    for naam, interesse in rijen.items():
        if pauze.gepauzeerd():
            return
        if oud.get(naam) and oud[naam] != interesse:
            log(f"🔭 {naam}: interesse {oud[naam]} → {interesse}")
        uitkomst = "loopt"
        try:
            if not mod.klik_muis(naam, "right"):
                continue
            time.sleep(1.2)
            menu = _menu(mod)
            volledig = next((x for x in menu if x.startswith("Fully Scout")), None)
            if volledig:                             # geen opdracht: 'Fully Scout (Any Scout - Until Extensive Knowledge)'
                mod.klik_muis(volledig, haaks=True); time.sleep(1.0)
                uitkomst = "volledig scouten"
            elif "Scouting In Progress" in menu:
                uitkomst = "loopt"
            elif mod.klik_muis("Report", haaks=True):
                time.sleep(1.2)
                menu = _menu(mod)
                if "Assign to Scouting Pool" in menu:
                    mod.klik_muis("Assign to Scouting Pool", haaks=True); time.sleep(1.2)
                    menu = _menu(mod)
                    duur = next((x for x in POOL_DUUR if x in menu), None)
                    if duur:
                        mod.klik_muis(duur, haaks=True); time.sleep(1.0)
                    uitkomst = f"opnieuw toegewezen ({duur or 'standaard'})"
                elif "Cancel Assignment" not in menu:
                    uitkomst = f"geen toewijzing in menu ({[x for x in menu if 'Scout' in x or 'Assign' in x][:4]})"
        finally:
            _esc(mod)
        uit[naam] = uitkomst


# ---- 3. selectie: onbeschikbare spelers eruit ------------------------------------------------------

NIET_BESCHIKBAAR = re.compile(r"^(.+?) (?:is|are) not available and must be removed from the squad", re.IGNORECASE)


def _namen(deel: str) -> list[str]:
    """'Virgil van Dijk and Donyell Malen' / 'A, B and C' → losse namen."""
    return [n.strip() for n in re.split(r",\s*|\s+and\s+", deel) if n.strip()]


def onbeschikbaren_eruit(mod: Mod, log=print) -> list[str]:
    """Squad Registration (interland): 'Ask Assistant to Pick' laat geblesseerden/geschorsten staan en dan blijft
    Confirm grijs. Per melding '<naam> is not available …' (FM27 ook: 'A and B are not available …', 17 sep 2027)
    de registratieschakelaar (kolom Reg) van die speler uitzetten. De rij moet in beeld zijn; scrollen met het
    muiswiel werkt in FM27 niet. Dus achter elkaar: op naam sorteren (twee richtingen), filter 'Provisionally
    Registered players only' omzetten, weer twee richtingen, tot de rij in beeld is (de stand van filter en
    sortering is niet te lezen; 4 nov 2027 stond het filter nog aan van de vorige keer)."""
    import pyautogui
    weg = []
    meldingen = [(m.group(0), _namen(m.group(1))) for m in map(NIET_BESCHIKBAAR.match, mod.tekst()) if m]
    for zin, namen in meldingen:
        for naam in namen:
            reg = mod._vraag("/waar", t="Reg")
            melding = mod._vraag("/waar", t=zin[:40])
            if not (reg.get("ok") and melding.get("ok")):
                continue

            def rij():
                # een rij buiten beeld geeft soms een positie rechts in de tabel (x ±1250): alleen de naamkolom telt
                w = mod._vraag("/waar", t=naam)
                return w if (w.get("ok") and reg["y"] < w["y"] < melding["y"] - 25
                             and reg["x"] < w["x"] < reg["x"] + 400) else None

            def sorteer():
                mod.klik_xy(reg["x"] + 104, reg["y"]); time.sleep(2)      # kolomkop 'Player' naast 'Reg'/'Inf'

            def filter_om():
                f = mod._vraag("/waar", t="Provisionally Registered players only")
                if f.get("ok"):
                    mod.klik_xy(f["x"] + 145, f["y"]); time.sleep(2)

            r = rij()
            for stap in (sorteer, sorteer, filter_om, sorteer, sorteer):
                if r:
                    break
                stap(); r = rij()
            if r is None:                                # FM26: muiswiel
                for _ in range(10):
                    mod.klik_xy(reg["x"] + 300, (reg["y"] + melding["y"]) // 2, alleen_bewegen=True)
                    pyautogui.scroll(-240); time.sleep(0.5)
                    if (r := rij()):
                        break
            if r is None:
                log(f"📋 selectie: {naam} niet gevonden in de lijst")
                continue
            mod.klik_xy(reg["x"] + 14, r["y"]); time.sleep(1.5)
            if any(naam in t and "not available" in t for t in mod.tekst()):
                log(f"📋 selectie: {naam} aangeklikt, maar de melding staat er nog")
                continue
            weg.append(naam)
            log(f"📋 selectie: {naam} (niet beschikbaar) eruit gehaald")
    # 2 dec 2026: na de eerste speler verandert de melding ('A and B are …' → 'B is …'), dus de oude zin wordt niet
    # meer gevonden en B bleef staan; opnieuw lezen zolang er voortgang is
    if weg and any(NIET_BESCHIKBAAR.match(t) for t in mod.tekst()):
        weg += onbeschikbaren_eruit(mod, log)
    return weg


# ---- 3b. Oranje-selectie: vaste kern op PA ---------------------------------------------------------
# Richard 2 dec 2026: de selectie van Oranje doen we zelf; de vijf Nederlanders met de hoogste PA gaan altijd mee,
# de rest komt uit het voorstel van de assistent. Nog niet in FM getest: de labels in het Actions-menu zijn een
# gok (OPROEP/UIT_SELECTIE); lukt het niet, dan staat het hele menu in de log en speelt de bot gewoon door.
ORANJE_VAST = 5
ORANJE_LEEFTIJD = (16, 37)
_NIET_NATIONAAL = r"planner|shortlist|development|reserve|first team|senior|u1\d|u2\d|loan|transfer"
OPROEP = re.compile(rf"^(?!.*(?:{_NIET_NATIONAAL}))(?=.*(?:squad|netherlands))(?:call|add|select|include|pick)",
                    re.IGNORECASE)
UIT_SELECTIE = re.compile(rf"^(?!.*(?:{_NIET_NATIONAAL}))(?=.*(?:squad|netherlands))(?:remove|drop|withdraw|release)",
                          re.IGNORECASE)


def oranje_top(save_pad: str, n: int = ORANJE_VAST, nu: datetime.date | None = None) -> list[dict]:
    """De n Nederlanders met de hoogste PA in de hele save (gelijke PA: hogere CA eerst). Alleen de eerste
    nationaliteit telt: wie Nederlander is via een tweede paspoort valt erbuiten (Cornelis, Fernandez: 131)."""
    import bisect
    import sys
    sys.path.insert(0, r"D:\FootballManager\tools")
    import fm_extract as fx
    from autofm.mod import club as _club
    from autofm.mod.kern import speeldatum
    nu = nu or speeldatum(save_pad)
    db = fx.read_game_db(save_pad)
    persons, players, _ = fx.extract(db)
    starts = [r[3] for r in persons]
    gekozen = {}                                   # persoonsindex → spelersrecord (zoals clubmodel.uit_save)
    for p, ca, pa, _r in players:
        k = bisect.bisect_left(starts, p)
        if k < len(persons) and (k not in gekozen or (db[p + 6] == 0xff, p) > (db[gekozen[k][0] + 6] == 0xff, gekozen[k][0])):
            gekozen[k] = (p, ca, pa)
    uit = []
    for k, (p, ca, pa) in gekozen.items():
        vn, an, _a, _o, e, _b, roep = persons[k]
        if db[e + 13 + _club.PERS_SCHUIF] != NEDERLAND:
            continue
        geb = fx.dob_of(db, e)
        if not geb or not ORANJE_LEEFTIJD[0] <= nu.year - geb.year <= ORANJE_LEEFTIJD[1]:
            continue
        uit.append({"naam": roep or f"{vn} {an}", "volledig": f"{vn} {an}", "pa": pa, "ca": ca,
                    "geboren": geb.isoformat()})
    uit.sort(key=lambda s: (-s["pa"], -s["ca"]))
    return uit[:n]


def oranje_kern(save_pad: str, d: datetime.date) -> list[dict]:
    """oranje_top, één keer per maand uit de save gelezen (±1,5 minuut) en daarna uit het geheugen. Bewaart ook de
    CA van alle Nederlanders vanaf CA 120 (om bij een volle selectie de zwakste eruit te halen)."""
    g = geheugen()
    oud = g.get("oranje_kern", {})
    if oud.get("maand") == d.strftime("%Y-%m") and oud.get("spelers") and oud.get("ca"):
        return oud["spelers"]
    alle = oranje_top(save_pad, n=100000, nu=d)
    g["oranje_kern"] = {"maand": d.strftime("%Y-%m"), "spelers": alle[:ORANJE_VAST],
                        "ca": {s["naam"]: s["ca"] for s in alle if s["ca"] >= 120}}
    bewaar(g)
    return alle[:ORANJE_VAST]


def _oranje_menu(mod: Mod, naam: str, volledig: str | None = None) -> list[str]:
    """Profiel › Actions › National Team (submenu; 17 mrt 2031: 'Call Up To Netherlands Squad' / 'Remove From
    Netherlands Squad' staan daar, in club- én nationale weergave). [] = profiel niet gevonden."""
    from autofm.mod import transfers as tr
    if not tr.profiel_openen(mod, naam, volledig) or not mod.klik_muis("Actions"):
        return []
    time.sleep(1.5)
    menu = _menu(mod)
    if not any(OPROEP.match(m) or UIT_SELECTIE.match(m) for m in menu):
        sub = next((m for m in menu if m == "National Team"), None) or             next((m for m in menu if "netherlands" in m.lower() or "national team" in m.lower()), None)
        if sub:
            mod.klik_muis(sub, haaks=True); time.sleep(1.2)
            menu = _menu(mod) or menu
    return menu


def _ja(mod: Mod):
    """Bevestiging ('Do you want to remove … from the Netherlands squad?' → Yes)."""
    vk = mod.voorste_laag()[0]
    if "Yes" in vk:
        mod.klik_zeker("Yes"); time.sleep(2)
    elif "OK" in vk:
        mod.klik_zeker("OK"); time.sleep(1.5)


def _oranje_plaats(mod: Mod, kern: set[str], ca: dict[str, int], log=print) -> str | None:
    """Volle selectie (26/26: dan biedt FM 'Call Up' niet aan). De speler met de laagste CA die niet in de vaste kern
    zit en geen keeper is eruit halen. Kandidaten: de namen in de tabel van Squad (nationale weergave), CA uit de save."""
    if "NATION" not in mod.tekst()[:10]:
        mod.klik_xy(180, 25); time.sleep(3)              # wissel naar het nationale team (zie clubweergave)
    mod.klik("SQUAD"); time.sleep(3)
    t = mod.voorste_laag()[1]
    kand = sorted({(ca[x], x) for k, x in enumerate(t[:-1]) if x in ca and x not in kern and t[k + 1] != "GK"})
    clubweergave(mod)
    for _, naam in kand[:5]:
        menu = _oranje_menu(mod, naam)
        weg = next((m for m in menu if UIT_SELECTIE.match(m)), None)
        if not weg:
            _esc(mod); continue
        mod.klik_muis(weg, haaks=True); time.sleep(2); _ja(mod); _esc(mod)
        log(f"🇳🇱 plaats gemaakt: {naam} (CA {ca[naam]}) uit de selectie")
        return naam
    return None


def oranje_aanvullen(mod: Mod, save_pad: str, d: datetime.date, log=print) -> list[str]:
    """Na 'Use Suggested Squad': elk lid van de vaste kern dat nog niet in de selectie zit oproepen (profiel ›
    Actions › National Team › Call Up To Netherlands Squad). Zit hij er al in, dan staat er 'Remove From …'.
    Bij een volle selectie eerst de zwakste niet-kernspeler eruit (_oranje_plaats)."""
    uit = []
    spelers = oranje_kern(save_pad, d)
    kern = {s["naam"] for s in spelers}
    ca = geheugen().get("oranje_kern", {}).get("ca", {})
    for s in spelers:
        r = ""
        for poging in range(2):
            menu = _oranje_menu(mod, s["naam"], s["volledig"])
            if not menu:
                r = "profiel niet gevonden"; break
            if any(UIT_SELECTIE.match(m) for m in menu):
                r = "zat er al in" if not r else r; _esc(mod); break
            oproep = next((m for m in menu if OPROEP.match(m)), None)
            if not oproep:
                _esc(mod)
                weg = _oranje_plaats(mod, kern, ca, log) if poging == 0 else None
                if not weg:
                    r = f"geen oproepoptie en geen plaats gemaakt (menu: {' | '.join(menu[:16])})"; break
                r = f"plaats gemaakt ({weg} eruit)"
                continue
            mod.klik_muis(oproep, haaks=True); time.sleep(2.5); _ja(mod)
            menu = _oranje_menu(mod, s["naam"], s["volledig"]); _esc(mod)
            r = (f"opgeroepen" + (f", {r}" if r else "")) if any(UIT_SELECTIE.match(m) for m in menu) else                 f"'{oproep}' geklikt, niet bevestigd ({' | '.join(menu[:12])})"
            break
        uit.append(f"{s['naam']} (PA {s['pa']}): {r}")
        log(f"🇳🇱 {d} vaste kern: {s['naam']} (PA {s['pa']}): {r}")
    clubweergave(mod)
    return uit


# ---- 4. wedstrijdinfo voor het archief ---------------------------------------------------------

FIXTURE_DAG = re.compile(r"^[A-Z][a-z]{2} (\d{1,2})-(\d{1,2})$")      # 'Sat 12-13' = 13 december


def wedstrijd_info(mod: Mod, d: datetime.date) -> dict:
    """Tegenstander, competitie en thuis/uit van de wedstrijd op datum d, uit het blok 'Fixture Schedule'
    (datum, competitie, tegenstander, H/A, uitslag). Leeg als het blok niet in beeld is."""
    try:
        t = mod.tekst()
    except Exception:
        return {}
    for i, x in enumerate(t[:-3]):
        m = FIXTURE_DAG.match(x)
        if m and (int(m.group(1)), int(m.group(2))) == (d.month, d.day) and t[i + 3] in ("H", "A", "N"):
            return {"competitie": t[i + 1], "tegenstander": t[i + 2], "thuis": t[i + 3]}
    return {}


# ---- 5. youth intake ---------------------------------------------------------------------------
# Regel (Richard, 19 okt): contract voor elke kandidaat met PA > 110 of persoonlijkheid Model Citizen; de
# staf biedt zelf ook een deel een contract aan — die aanbiedingen aan anderen worden ingetrokken.

JEUGD_PA = 110


def _sluit_menu(mod: Mod):
    _esc(mod)


def _naar_kandidaten(mod: Mod) -> bool:
    for stap in ("Squad", "Youth Setup", "Youth Candidates"):
        if not _wacht_klik(mod, stap):
            return False
        time.sleep(2)
    return True


def _kandidaat_in_beeld(mod: Mod, naam: str) -> bool:
    import pyautogui
    mod.klik_xy(900, 650, alleen_bewegen=True)
    for richting in (-240, 240):
        for _ in range(15):
            w = mod._vraag("/waar", t=naam)
            if w.get("ok") and 330 < w["y"] < 900:
                return True
            pyautogui.scroll(richting); time.sleep(0.5)
    return False


def _contractmenu(mod: Mod, naam: str) -> list[str] | None:
    """Rechtsklik op de kandidaat → Contract; geeft de items van het submenu (na 'Misc'), of None."""
    _sluit_menu(mod)
    if not _kandidaat_in_beeld(mod, naam) or not mod.klik_muis(naam, "right"):
        return None
    time.sleep(1.3)
    menu = _menu(mod)
    if not menu or menu[0] != naam:                      # menu van een andere speler: niets doen
        _sluit_menu(mod)
        return None
    mod.klik_muis("Contract", haaks=True); time.sleep(1.3)
    menu = _menu(mod)
    return menu[menu.index("Misc") + 1:] if "Misc" in menu else []


def _intrekken(mod: Mod, naam: str) -> str:
    sub = _contractmenu(mod, naam)
    if not sub or "Withdraw Contract Offer" not in sub:
        _sluit_menu(mod)
        return "geen aanbod"
    mod.klik_muis("Withdraw Contract Offer", haaks=True); time.sleep(1.8)
    vk, vt = mod.voorste_laag()
    if "Yes" in vk and any(naam in t for t in vt):        # bevestiging moet over DEZE speler gaan
        mod.klik_zeker("Yes"); time.sleep(1.5)
        return "aanbod ingetrokken"
    if "No" in vk:
        mod.klik_zeker("No")
    _sluit_menu(mod)
    return "bevestiging klopte niet — niets gedaan"


def _aanbieden(mod: Mod, naam: str) -> str:
    from autofm.mod.contract import onderhandel
    _naar_kandidaten(mod)
    if not _kandidaat_in_beeld(mod, naam):
        return "niet in beeld"
    w = mod._vraag("/waar", t=naam)
    mod.klik_xy(128, w["y"] + 10); time.sleep(1.2)       # selectievakje (Sel.) van deze rij
    mod.klik_muis("Actions"); time.sleep(1.5)
    menu = _menu(mod)
    if not menu or menu[0] != naam or "Approach To Sign" not in menu:
        _sluit_menu(mod)
        return f"Actions-menu klopte niet"
    mod.klik_muis("Approach To Sign", haaks=True); time.sleep(3)
    if "Finalise Promises" in mod.voorste_laag()[0]:
        beloften_afronden(mod, naam)
    if "Negotiate Contract" in mod.voorste_laag()[0]:
        mod.klik_zeker("Negotiate Contract"); time.sleep(2.5)
    uit = onderhandel(mod, log=lambda *_: None); time.sleep(2)
    if "Exit Talks" in mod.voorste_laag()[0]:
        mod.klik_zeker("Exit Talks"); time.sleep(2)
    return f"contract aangeboden ({uit})"


def jeugd_kandidaten(mod: Mod) -> list[str]:
    """Namen in Youth Candidates (knop gevolgd door een land)."""
    kn = mod._vraag("/knoppen2")
    knoppen = [schoon(b["t"]) for b in kn if b["boven"] == 2] if isinstance(kn, list) else []
    t = [schoon(x["t"]) for x in mod._vraag("/tekst2") if x["boven"] == 2]
    uit = []
    for i in range(len(t) - 2):
        if t[i] in knoppen and t[i] not in uit and re.match(r"^(GK|SW|D|DM|M|AM|ST|WB)\b", t[i + 2] or ""):
            uit.append(t[i])
    return uit


JEUGD_PA_27 = 130             # Richard 11 nov 2026: alleen de PA (save) telt, niet het label Elite/Top/Good


def _naar_kandidaten27(mod: Mod) -> list[str]:
    clubweergave(mod)
    mod.klik("SQUAD"); time.sleep(2.5); mod.klik_muis("Youth Setup"); time.sleep(1.2)
    mod.klik_muis("Youth Candidates"); time.sleep(3.5)
    return mod.voorste_laag()[1]


def _kandidaten27(vt: list[str]) -> list[tuple[str, str]]:
    """Rijen van Youth Candidates: naam, land, positie, rol, 'Offer Contract'. → [(naam, sectie: Elite/Top/Good)]"""
    sectie, uit = "", []
    for i, t in enumerate(vt):
        if t.endswith(")") and "Prospects" in t:
            sectie = t.split(" Prospects")[0]
        elif sectie and i + 2 < len(vt) and re.match(r"^(GK|SW|D|DM|M|AM|ST|WB)\b", vt[i + 2]):
            uit.append((t, sectie))
    return uit


def _kandidaat27_in_beeld(mod: Mod, naam: str) -> dict | None:
    """Rij van naam in Youth Candidates; lager in de lijst (Good Prospects) eerst naar beneden scrollen
    (28 mrt 2031: Cleonise, PA 134, stond onder de vouw en kreeg zo geen contract). Het muiswiel doet hier niets
    in FM27; de schuifbalk (x≈1873) slepen wel: van y 500 naar 1000 = helemaal naar beneden (lijst ~1,5 scherm)."""
    import pyautogui
    for i in range(2):
        w = mod._vraag("/waar", t=naam)
        if w.get("ok") and 320 < w["y"] < w["hoog"] - 60:
            return w
        if i == 0:
            if not mod.klik_xy(1873, 500, alleen_bewegen=True):     # FM niet vooraan: niet slepen
                return None
            x, y = pyautogui.position()
            pyautogui.mouseDown(); time.sleep(0.2)
            pyautogui.moveTo(x, y + 500, duration=0.6); time.sleep(0.2)
            pyautogui.mouseUp(); time.sleep(1)
    return None


def youth_intake27(mod: Mod, save_pad: str, d: datetime.date, log=print, info: dict | None = None) -> list[tuple[str, str]]:
    """FM27 (verkend 2 apr 2028 in 2RF): Squad › Youth Setup › Youth Candidates; per rij 'Offer Contract' (x≈1780) →
    beloftenscherm (beloften27) → Negotiate Contract → onderhandel27. Contract vanaf JEUGD_PA_27 (verborgen PA uit de
    save); is die onbekend, dan alleen Elite en Top Prospects. Vorig jaar kreeg Felida (PA 180) zo geen contract."""
    from autofm.mod.contract import beloften27, onderhandel27
    g = geheugen(); g["jeugd_poging"] = d.isoformat(); bewaar(g)
    rijen = _kandidaten27(_naar_kandidaten27(mod))
    if not rijen:
        log("🌱 youth intake: (nog) geen kandidaten"); mod.klik("PORTAL"); time.sleep(2)
        return []
    info = info if info is not None else _kandidaat_info(save_pad, [n for n, _ in rijen], d)
    kies = [(n, x) for n, x in rijen if info.get(n, {}).get("pa", 999 if x in ("Elite", "Top") else 0) >= JEUGD_PA_27]
    g = geheugen(); g["jeugd_jaar"] = d.year; g["jeugd_datum"] = d.isoformat(); bewaar(g)
    uit = []
    for naam, sectie in kies:
        _naar_kandidaten27(mod)
        w = _kandidaat27_in_beeld(mod, naam)
        if not w:
            uit.append((naam, "niet in beeld")); continue
        mod.klik_xy(1780, w["y"] + 8); time.sleep(3.5)
        vk = mod.voorste_laag()[0]
        if vk[:1] != [naam]:
            uit.append((naam, "geen contractgesprek")); continue
        if "Finalise Promises" in vk:
            beloften27(mod); time.sleep(2)
        if "Negotiate Contract" in mod.voorste_laag()[0]:
            mod.klik_zeker("Negotiate Contract"); time.sleep(3)
        r = onderhandel27(mod, log=lambda *_: None)
        if "Exit Talks" in mod.voorste_laag()[0]:
            mod.klik_zeker("Exit Talks"); time.sleep(2.5)
        uit.append((naam, f"aangeboden ({sectie}, PA {info.get(naam, {}).get('pa', '?')}): {r}"))
    mod.klik("PORTAL"); time.sleep(2)
    return uit


# Save-scum op de intake (Richard 3 nov 2026): opnieuw vanaf de dag ervoor tot er een kandidaat met PA > 180 of twee
# Model Citizens bij zitten; "een beetje", dus maximaal INTAKE_MAX keer, en dan de beste lichting tot dan toe.
# Namen, CA en PA blijven gelijk bij herladen vanaf de dag ervoor (27 mrt 2029, drie pogingen): alleen persoonlijkheid kan nog schuiven.
INTAKE_PA, INTAKE_MC, INTAKE_MAX = 180, 2, 5


def _kandidaat_info(save_pad: str, namen: list[str], d: datetime.date) -> dict[str, dict]:
    """Kandidaten staan nog bij geen team: alle clubs lezen, leeftijd als extra check op naamgenoten."""
    from autofm.mod.clubmodel import uit_save
    uit = {}
    for s in uit_save(save_pad, teams=set(range(65536)), nu=d):
        if s["naam"] in namen and (s.get("leeftijd") or 99) <= 18:
            uit.setdefault(s["naam"], s)
    return uit


def intake_nodig(d: datetime.date) -> bool:
    g = geheugen()
    return g.get("jeugd_jaar") != d.year and (3, 20) <= (d.month, d.day) and d.month <= 5 and g.get("jeugd_poging") != d.isoformat()


def intake_na_wedstrijd(d: datetime.date):
    """Herlaadpunt ook ná de wedstrijd van die dag, anders speelt elke intakepoging die wedstrijd opnieuw (interland 26 mrt 2029)."""
    g = geheugen()
    if g.get("jeugd_jaar") != d.year and g.get("jeugd_poging") == d.isoformat():
        g["jeugd_poging"] = ""; bewaar(g)


def intake27(mod: Mod, spel: pathlib.Path, d: datetime.date, log=print) -> str:
    """Eén stap. → 'geen' (nog geen kandidaten: dit is het herlaadpunt), 'herlaad' (save teruggezet,
    de aanroeper moet laden), 'klaar'. Het geheugen gaat mee terug naar het herlaadpunt, op de tellers na."""
    import shutil
    basis, beste = spel.with_name(f"{spel.stem} - intake basis.fm"), spel.with_name(f"{spel.stem} - intake beste.fm")
    g = geheugen(); g["jeugd_poging"] = d.isoformat(); bewaar(g)
    rijen = _kandidaten27(_naar_kandidaten27(mod))
    mod.klik("PORTAL"); time.sleep(2)
    if not rijen:
        if mod.opslaan():
            shutil.copy(spel, basis)
            geheugen_bewaar("intake")
        return "geen"
    if not mod.opslaan():
        log(f"⚠️ {d} intake: opslaan mislukt"); return "geen"
    info = _kandidaat_info(str(spel), [n for n, _ in rijen], d)
    pa = max((s["pa"] for s in info.values()), default=0)
    mc = sum(s.get("persoonlijkheid_afgeleid") == "Model Citizen" for s in info.values())
    g = geheugen(); poging = g.get("intake_poging", 0) + 1; g["intake_poging"] = poging; bewaar(g)
    log(f"🌱 {d} intake poging {poging}: {len(rijen)} kandidaten, {len(info)} in de save, hoogste PA {pa}, {mc} Model Citizens: "
        + ", ".join(f"{n} {info.get(n, {}).get('pa', '?')}" + (" MC" if info.get(n, {}).get("persoonlijkheid_afgeleid") == "Model Citizen" else "")
                    for n, _ in rijen))
    with open(GEHEUGEN.with_name("intake_pogingen.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"poging": poging, "datum": d.isoformat(), "spelers": {n: {"pa": s["pa"], "ca": s["ca"], "pers": s.get("persoonlijkheid_afgeleid"),
                                                                                    "v": s["verborgen"]} for n, s in info.items()}}, ensure_ascii=False) + "\n")
    raak = pa > INTAKE_PA or mc >= INTAKE_MC
    score = pa * 100 + mc                    # Richard 10 nov 2026: hoogste PA van één speler telt; Model Citizens bij gelijke PA
    if not raak and not g.get("intake_definitief") and basis.exists():
        if score > g.get("intake_score", -1):
            shutil.copy(spel, beste)
            g["intake_score"] = score; bewaar(g)
        if poging < INTAKE_MAX:
            teller = {k: g[k] for k in ("intake_poging", "intake_score") if k in g}
            shutil.copy(basis, spel)
            geheugen_terug("intake")
            g = geheugen(); g.update(teller); bewaar(g)
            return "herlaad"
        if score < g["intake_score"] and beste.exists():     # maximum bereikt: terug naar de beste lichting
            shutil.copy(beste, spel)
            g["intake_definitief"] = True; g["jeugd_poging"] = ""; bewaar(g)
            log(f"🌱 maximum van {INTAKE_MAX} pogingen: terug naar de beste lichting (score {g['intake_score']})")
            return "herlaad"
    uit = youth_intake27(mod, str(spel), d, log, info)
    for naam, r in uit:
        log(f"🌱 {naam}: {r}")
    mod.opslaan()
    g = geheugen()
    for k in ("intake_poging", "intake_score", "intake_definitief"):
        g.pop(k, None)
    bewaar(g)
    for f in (basis, beste):
        f.unlink(missing_ok=True)
    return "klaar"


def youth_intake(mod: Mod, save_pad: str, d: datetime.date, log=print) -> list[tuple[str, str]]:
    """Alle kandidaten langs: aanbieden of intrekken volgens de regel. PA/persoonlijkheid uit de save."""
    from autofm.mod.client import FM
    if FM != "26":
        return youth_intake27(mod, save_pad, d, log)
    from autofm.mod.clubmodel import uit_save
    import pyautogui
    g = geheugen()
    g["jeugd_poging"] = d.isoformat(); bewaar(g)          # vandaag niet nog eens
    if not _naar_kandidaten(mod):
        return []
    namen = []
    mod.klik_xy(900, 650, alleen_bewegen=True)
    for _ in range(10):
        namen += [n for n in jeugd_kandidaten(mod) if n not in namen]
        pyautogui.scroll(-480); time.sleep(0.6)
    if not namen:
        log("🌱 youth intake: (nog) geen kandidaten")
        mod.klik("Portal"); time.sleep(2)
        return []
    g["jeugd_jaar"] = d.year; g["jeugd_datum"] = d.isoformat(); bewaar(g)                     # kandidaten gevonden: dit jaar klaar
    info = {s["naam"]: s for s in uit_save(save_pad, teams=set(range(65536)), nu=d)} if save_pad else {}
    uit = []
    for naam in namen:
        s = info.get(naam)
        if not s:
            uit.append((naam, "niet in de save — overgeslagen")); continue
        mc = s.get("persoonlijkheid_afgeleid") == "Model Citizen"
        wil = s["pa"] > JEUGD_PA or mc
        _naar_kandidaten(mod)
        sub = _contractmenu(mod, naam)
        heeft = bool(sub and "Withdraw Contract Offer" in sub)
        _sluit_menu(mod)
        if wil and not heeft:
            r = _aanbieden(mod, naam)
        elif not wil and heeft:
            _naar_kandidaten(mod); r = _intrekken(mod, naam)
        else:
            r = "aanbod staat" if heeft else "geen aanbod (zo laten)"
        uit.append((naam, f"PA {s['pa']}{', Model Citizen' if mc else ''}: {r}"))
        log(f"🌱 {naam}: PA {s['pa']}{' MC' if mc else ''} → {r}")
    mod.klik("Portal"); time.sleep(2)
    return uit


def youth_intake_nodig(mod: Mod, d: datetime.date, teksten: list[str]) -> bool:
    """Eén keer per jaar: vanaf 26 maart (FM's intakedag in deze database) dagelijks proberen tot er
    kandidaten zijn; een bericht over de intake triggert ook."""
    g = geheugen()
    if g.get("jeugd_jaar") == d.year or not (3 <= d.month <= 5) or g.get("jeugd_poging") == d.isoformat():
        return False
    bericht = any("youth intake" in t.lower() for t in teksten)
    return bericht or (d.month, d.day) >= (3, 26)


# ---- 6. binnenkomende biedingen ----------------------------------------------------------------
# v1 (testrun 20 okt): alle binnenkomende transfer- en huurbiedingen afwijzen (transfers doet Richard;
# verhuur voor speeltijd komt in fase B). Scherm: Recruitment › Transfer Activity — links per speler de
# biedingen, rechts de details; het vakje links onderin selecteert alle biedingen van die speler, dan
# wordt 'Reject Offer' actief (de knoppen zijn geen FM-knoppen: muis).

def _biedlijst(t: list[str]) -> list[tuple[str, str]]:
    """Linkerlijst 'Most Recent Offers': (speler, status) — status 'Offer Made', '2 Offers', 'Work Permit', …"""
    if "Most Recent Offers" not in t:
        return []
    i = t.index("Most Recent Offers") + 1
    eind = next((k for k in range(i, len(t)) if t[k].startswith("Potential Transfer")), len(t))
    rij = t[i:eind]
    return [(rij[k], rij[k + 1]) for k in range(0, len(rij) - 1, 2)]


NEDERLAND = 158
GOED_BOD = 1.5                 # buitenlander: verkopen vanaf 1,5× de marktwaarde (bovenkant van FM's schatting)
GOED_BOD_TALENT = 2.5          # … en vanaf 2,5× bij PA ≥ 180 en hoogstens 23 jaar
# Richard 10 nov 2026 (Sunderland bood €86M op Bouwman, PA 149, en de bot wees af): PA onder 160 verkopen vanaf €70M
# (totaalbedrag in de kop), ongeacht nationaliteit, leeftijd of basisplaats
GROOT_BOD = 70e6               # geld() geeft euro's
GROOT_BOD_PA = 160
BIEDSCHERM_LOG = pathlib.Path(__file__).resolve().parents[2] / "logs" / "biedscherm.jsonl"


def marktwaarde(t: list[str]) -> float | None:
    """Marktwaarde op het biedingenscherm ('Value' / 'Transfer Value', ook een bereik '€8M - €12M': de bovenkant)."""
    from autofm.mod.transfers import GELD, geld
    for i, x in enumerate(t[:-1]):
        if x in ("Value", "Transfer Value", "Estimated Value", "Market Value"):
            bedragen = [geld(m.group(0)) for m in GELD.finditer(t[i + 1])]
            if bedragen:
                return max(bedragen)
    return None


def bod_bedragen(t: list[str]) -> list[float]:
    """Transfersom per openstaand bod op het biedingenscherm: het bedrag direct na 'Offer Made' ('€2,3M (€3,2M)':
    nu, tussen haakjes inclusief termijnen/bonussen → het eerste). Een huurbod ('€71K (€105K) p/m') telt als 0.
    28 okt: eerder telde elk bedrag in 'Status & Fees' mee, ook 'Buy-back: €25,5M' — Nesta ging zo voor €1,9M weg."""
    from autofm.mod.transfers import geld
    return [0.0 if ("p/m" in d["bedrag"] or "p/w" in d["bedrag"]) else (geld(d["bedrag"]) or 0.0)
            for d in bod_details(t)]


BOD27 = re.compile(r"^(?P<club>.+?) (?:make|makes|submit|submits|have made|has made) (?:an? )?(?P<bedrag>€[\d.,]+[KM]?)?\s*"
                   r"(?P<soort>loan |transfer )?(?:offer|approach) for (?P<naam>.+?)\.?$", re.I)


def bod_kop(vt: list[str]) -> str:
    """Kop van het geopende biedingsbericht ('Southampton make loan approach for Lucas Rosa'). 24 aug 2029: in de
    berichtenlijst staan ook koppen van andere biedingen ('Fulham make loan approach for Cristão'); de open kop heeft
    de berichttekst vlak eronder."""
    koppen = [i for i, x in enumerate(vt) if len(x) < 120 and BOD27.match(schoon(x))]
    open_ = [i for i in koppen if any(len(y) > 120 for y in vt[i + 1:i + 4])]
    i = (open_ or koppen or [None])[-1]
    return schoon(vt[i]) if i is not None else ""


def bod27(mod: Mod, vt: list[str], vk: list[str], save_pad: str | None, log=print) -> str:
    """FM27-biedingsbericht ('Diriyah make €575K offer for Berghuis', knoppen View Offer / Accept): bod openen,
    scherm vastleggen (logs/biedscherm.jsonl, om het FM27-scherm verder te ijken) en beslissen met Richards regels:
    huur zonder koopoptie → accepteren (geen kernspeler); buitenlander (of Nederlander met te weinig PA) met een
    goed bod (verkoopgrens) → accepteren; anders afwijzen. Nooit accepteren zonder marktwaarde en speler uit de save."""
    from autofm.mod.transfers import geld
    kop = bod_kop(vt)
    m = BOD27.match(kop)
    BIEDSCHERM_LOG.parent.mkdir(exist_ok=True)
    with BIEDSCHERM_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"fm27": "bericht", "kop": kop, "knoppen": vk, "tekst": vt[:200]}, ensure_ascii=False) + "\n")
    if "View Offer" in vk:
        mod.klik_zeker("View Offer"); time.sleep(3)
    t = [schoon(x) for x in mod.tekst()]
    vk2, vt2 = mod.voorste_laag()
    with BIEDSCHERM_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"fm27": "bod", "kop": kop, "knoppen": vk2, "tekst": t[:400]}, ensure_ascii=False) + "\n")
    naam = m.group("naam").strip() if m else ""
    spelers = eigen_spelers(save_pad)
    sp = spelers.get(naam) or next((s for n, s in spelers.items() if naam and (n.endswith(" " + naam) or n == naam)), None)
    huur = bool(m and m.group("soort") and "loan" in m.group("soort").lower()) or any(x.startswith("Loan") for x in t[:60])
    waarde = marktwaarde(t)
    bedrag = geld(m.group("bedrag")) if m and m.group("bedrag") else None
    knop_ja = next((k for k in vk2 + vk if k.lower().startswith("accept")), None)
    knop_nee = next((k for k in vk2 if k.lower().startswith("reject")), None)
    g = geheugen()
    belofte = next((n for n in g.get("verkoopbelofte", {}) if naam and (n == naam or n.endswith(" " + naam))), None)
    if belofte and not huur and knop_ja:
        # verkoopbelofte (bv. Klaassen 12 nov 2026): elk transferbod accepteren, zodat de belofte wordt nagekomen
        mod.klik_muis(knop_ja); g.setdefault("verkocht", {})[belofte] = str(datetime.date.today()); bewaar(g)
        uit = f"verkocht (belofte): {kop}"
    elif (knop_ja and (tl := next((n for n in g.get("transferlijst", {}) if naam and (n == naam or n.endswith(" " + naam))
                                   and not str(g["transferlijst"][n]).startswith("mislukt")), None))):
        # overtollig (benchmark 'selectiebalans', Richard 30 okt) en lage PA (Richard 5 nov 2026): elk bod accepteren,
        # ook huur (Rosa, 24 aug 2029: Southampton huurt hem met €16,5M na 20 wedstrijden)
        mod.klik_muis(knop_ja); g.setdefault("verhuren" if huur else "verkocht", {})[tl] = str(datetime.date.today()); bewaar(g)
        uit = f"{'verhuurd' if huur else 'verkocht'} (transferlijst): {kop}"
    elif (not huur and knop_ja and sp and sp["naam"] in overtollig_namen(spelers) and waarde and bedrag
          and bedrag >= AFLOPEND_BOD * waarde):
        # benchmark 'overtollig', ook verhuurde spelers (Rijkhoff, 31 jul 2027: €850K van Groningen afgewezen)
        mod.klik_muis(knop_ja); g.setdefault("verkocht", {})[sp["naam"]] = str(datetime.date.today()); bewaar(g)
        uit = f"verkocht (overtollig): {kop} (waarde {waarde:.1f}M)"
    elif (huur and sp and naam not in kern(spelers) and sp["naam"] not in {x[0] for x in TALENTEN_27}
          and (huur_zonder_koop(bod_details(t)) or huur_zonder_koop27(vt)) and knop_ja):
        mod.klik_muis(knop_ja); g.setdefault("verhuren", {})[sp["naam"]] = str(datetime.date.today()); bewaar(g)
        uit = f"huurbod geaccepteerd ({kop})"
    elif not huur and sp and bedrag and bedrag >= GROOT_BOD and sp.get("pa", 999) < GROOT_BOD_PA and knop_ja:
        mod.klik_muis(knop_ja); g.setdefault("verkocht", {})[sp["naam"]] = str(datetime.date.today()); bewaar(g)
        uit = f"verkocht (groot bod, PA {sp['pa']}): {kop}"
    elif not huur and sp and waarde and bedrag and (grens := verkoopgrens(sp, waarde, spelers, _speeldag(mod))) and bedrag >= grens and knop_ja:
        mod.klik_muis(knop_ja); g.setdefault("verkocht", {})[sp["naam"]] = str(datetime.date.today()); bewaar(g)
        uit = f"verkocht: {kop} (waarde {waarde:.1f}M, grens {grens:.1f}M)"
    elif knop_nee:
        mod.klik_muis(knop_nee); uit = f"afgewezen: {kop}"
    else:
        uit = f"laten liggen (geen knop/gegevens): {kop}"
    time.sleep(2)
    log(f"💶 {uit}")
    mod.klik("PORTAL"); time.sleep(2)
    return uit


KERN = 18                      # zoveel beste spelers (CA, A-selectie) worden nooit verhuurd


BOD_BEDRAG = re.compile(r"^€[\d.,]+[KM]? \(€[\d.,]+[KM]?\)")


def bod_details(t: list[str]) -> list[dict]:
    """Openstaande biedingen op het biedingenscherm: club, soort ('Transfer', 'Loan', 'Loan To Buy'), de regels
    (voorwaarden) en het bedrag na 'Offer Made'. Volgorde in 'Status & Fees': club, soort, voorwaarden…,
    'Offer Made', bedrag."""
    j = t.index("Status & Fees") + 1 if "Status & Fees" in t else 0
    k = next((n for n, x in enumerate(t) if "Unresponded Offers" in x), len(t))
    uit, blok = [], []
    n = j
    while n < k:
        # een bod eindigt met <status> <bedrag>, bv. 'Offer Made' '€2,3M (€3,2M)' of 'Contract' '€430 (€430) p/m'
        # (29 okt: al geaccepteerde biedingen hebben status 'Contract'; alleen 'Offer Made' staat nog open)
        if n + 1 < k and BOD_BEDRAG.match(t[n + 1]) and blok:
            if t[n] == "Offer Made":
                uit.append({"club": blok[0], "soort": blok[1] if len(blok) > 1 else "", "regels": blok[2:],
                            "bedrag": t[n + 1]})
            blok = []; n += 2; continue
        if not blok and t[n].startswith("Wages:"):          # hoort nog bij het vorige (huur)bod
            if uit:
                uit[-1]["regels"].append(t[n])
            n += 1; continue
        blok.append(t[n]); n += 1
    return uit


def huur_zonder_koop(details: list[dict]) -> bool:
    """Richard 28 okt: huurbiedingen zonder koopoptie doorgaans accepteren (spelers maken minuten). Alleen als
    álle openstaande biedingen gewone huur zijn ('Accept Offer' geldt voor alle geselecteerde biedingen)."""
    koop = ("buy", "option", "mandatory", "obligat", "future fee")
    return bool(details) and all(d["soort"] == "Loan" and not any(w in r.lower() for r in d["regels"] for w in koop)
                                 for d in details)


def huur_zonder_koop27(vt: list[str]) -> bool:
    """FM27: 'View Offer' opent het onderhandelscherm, geen lijst 'Status & Fees' (Ünüvar, 24 aug 2029: gewone huur
    afgewezen). De voorwaarden staan in de berichttekst ('… plus a conditional future fee of €16.5M')."""
    tekst = next((x for x in vt if "made an offer to loan" in x), "").lower()
    return bool(tekst) and not any(w in tekst for w in ("buy", "option", "mandatory", "obligat", "future fee"))


def kern(spelers: dict[str, dict]) -> set[str]:
    a = sorted((s for s in spelers.values() if s.get("clubindex") == _club().AJAX), key=lambda s: -s["ca"])
    return {s["naam"] for s in a[:KERN]}


def _speeldag(mod: Mod) -> datetime.date | None:
    from autofm.mod.client import speeldatum
    try:
        return speeldatum(mod.staat())
    except Exception:
        return None


def top11(spelers: dict[str, dict]) -> set[str]:
    a = sorted((s for s in spelers.values() if s.get("clubindex") == _club().AJAX), key=lambda s: -s["ca"])
    return {s["naam"] for s in a[:11]}


def pa_grens(spelers: dict[str, dict], n: int = 30) -> int:
    pas = sorted((s["pa"] for s in spelers.values()), reverse=True)
    return pas[n - 1] if len(pas) >= n else 0


def verkoopbaar(speler: dict | None, spelers: dict[str, dict]) -> bool:
    """Buitenlanders altijd (voor een goed bod); Nederlanders alleen vanaf 23 jaar met een PA buiten de beste 30
    van de selectie — er zijn betere Nederlandse alternatieven (Richard 28 okt: zo verkocht hij Grim, CA 144/PA 147)."""
    if not speler:
        return False
    if speler.get("nationaliteit_code") != NEDERLAND:
        return True
    return (speler.get("leeftijd") or 0) >= 23 and speler["pa"] < pa_grens(spelers)


VETERAAN = 29                  # vanaf hier daalt de CA (benchmark: DALING_29); verkopen ongeacht nationaliteit
VETERAAN_BOD = 1.0             # … vanaf 1× de marktwaarde
AFLOPEND_BOD = 0.5             # … en vanaf 0,5× als het contract binnen een jaar afloopt (anders gratis weg)


def verkoopgrens(speler: dict | None, waarde: float | None, spelers: dict | None = None,
                 nu: datetime.date | None = None) -> float | None:
    """Richard 27-28 okt: verkopen voor een goed bod — buitenlanders, en Nederlanders met te weinig PA
    (verkoopbaar); de rest nooit. Goed bod = 1,5× de bovenkant van FM's Transfer Value (2,5× bij toptalent).
    Richard 30 okt: Diriyah bood €575K op Berghuis (35, contract tot juni 2027) en dat liet de bot liggen; hij
    vertrok gratis. Veteranen (≥ 29, niet in de beste 11 op CA) dus verkopen vanaf de marktwaarde, en voor de helft
    daarvan als hun contract binnen een jaar afloopt."""
    if not waarde or not speler:
        return None
    nu = nu or datetime.date.today()
    if (speler.get("leeftijd") or 0) >= VETERAAN and speler["naam"] not in top11(spelers or {}):
        tot = speler.get("contract_tot")
        aflopend = bool(tot) and datetime.date.fromisoformat(tot) <= nu + datetime.timedelta(days=365)
        return waarde * (AFLOPEND_BOD if aflopend else VETERAAN_BOD)
    if not verkoopbaar(speler, spelers or {}):
        return None
    talent = speler.get("pa", 0) >= 180 and (speler.get("leeftijd") or 99) <= 23
    return waarde * (GOED_BOD_TALENT if talent else GOED_BOD)


_EIGEN = {}


def _club():
    from autofm.mod import club
    return club


def eigen_spelers(save_pad: str | None) -> dict[str, dict]:
    """Ajax-spelers uit de save op naam (nationaliteit, PA, leeftijd); per save-versie onthouden (±30 s)."""
    if not save_pad:
        return {}
    try:
        sleutel = (save_pad, pathlib.Path(save_pad).stat().st_mtime)
        if sleutel not in _EIGEN:
            from autofm.mod.clubmodel import uit_save
            _EIGEN.clear(); _EIGEN[sleutel] = {s["naam"]: s for s in uit_save(save_pad)}
        return _EIGEN[sleutel]
    except Exception:
        return {}


def _lijst_scrollen(mod: Mod, naam: str) -> dict:
    """29 okt: spelers onderaan 'Most Recent Offers' (Cracea, Finidi George) staan buiten beeld; /waar vindt ze
    dan niet. Muis op de lijst en naar beneden scrollen tot de naam zichtbaar is."""
    import pyautogui
    from autofm.mod.client import fm_voor
    kop = mod._vraag("/waar", t="Most Recent Offers")
    if not kop.get("ok") or not fm_voor():
        return {"ok": False}
    for _ in range(4):
        mod.klik_xy(kop["x"], kop["y"] + 250, alleen_bewegen=True)
        pyautogui.scroll(-600); time.sleep(1.2)
        w = mod._vraag("/waar", t=naam)
        if w.get("ok"):
            return w
    pyautogui.scroll(5000); time.sleep(0.8)                       # terug naar boven voor de volgende speler
    return {"ok": False}


def biedingen_afwijzen(mod: Mod, log=print, max_spelers: int = 30, save_pad: str | None = None) -> list[str]:
    """Alle spelers met openstaande biedingen (status 'Offer Made' of 'N Offers') langs; andere statussen
    (bv. 'Work Permit' = deal al rond) overslaan. Per speler: verkooplijst → accepteren vanaf 90% van het
    minimum, verkoopbelofte → accepteren, buitenlander met een goed bod (verkoopgrens) → accepteren,
    anders afwijzen (Nederlanders altijd)."""
    spelers = eigen_spelers(save_pad)
    if "Most Recent Offers" not in mod.tekst():
        if "View All Offers" in mod.knoppen() and mod.klik_zeker("View All Offers").get("ok"):
            time.sleep(3)
        if "Most Recent Offers" not in mod.tekst():
            # 29 okt: 'View All Offers' stond in de knoppenlijst maar was niet zichtbaar (weggescrold in het bericht)
            mod.klik("Recruitment"); time.sleep(2.5); mod.klik("Transfer Activity"); time.sleep(3)
    weg, gehad = [], set()
    for _ in range(max_spelers):
        t = mod.tekst()
        open_ = [n for n, st in _biedlijst(t) if (st == "Offer Made" or st.endswith("Offers")) and n not in gehad]
        if not open_:
            break
        naam = open_[0]; gehad.add(naam)
        w = mod._vraag("/waar", t=naam)                             # speler in de linkerlijst kiezen: op de
        if not w.get("ok"):                                        # statusregel onder de naam klikken (de naam
            w = _lijst_scrollen(mod, naam)                         # zelf is een link naar het profiel)
        if not w.get("ok"):
            continue
        mod.klik_xy(w["x"], w["y"] + 24); time.sleep(2)
        t = mod.tekst()
        if not any("Unresponded Offers" in x for x in t):
            continue
        u = mod._vraag("/waar", t="Unresponded Offers")
        c = mod._vraag("/waar", t="Club")
        if c.get("ok") and not u.get("ok"):
            # veel biedingen (Larkin: 12): de regel 'N Unresponded Offers' staat onder in het paneel, buiten beeld
            import pyautogui
            from autofm.mod.client import fm_voor
            for _ in range(5):
                if not fm_voor():
                    break
                mod.klik_xy(c["x"], c["y"] + 250, alleen_bewegen=True)
                pyautogui.scroll(-600); time.sleep(1.2)
                u = mod._vraag("/waar", t="Unresponded Offers")
                if u.get("ok"):
                    break
            c2 = mod._vraag("/waar", t="Club")
            c = c2 if c2.get("ok") else c
        if not (u.get("ok") and c.get("ok")):
            log("💶 biedingen: scherm niet herkend"); break
        mod.klik_xy(c["x"] - 97, u["y"]); time.sleep(1.2)        # alle biedingen van deze speler selecteren
        verkoop = geheugen().get("verkopen", {}).get(naam)
        if verkoop:
            # alle biedingen staan geselecteerd: alleen accepteren als elk bod goed genoeg is
            sommen = bod_bedragen(t)
            hoogste = min(sommen) if sommen else 0
            if hoogste >= 0.9 * verkoop["minimum"] and mod.klik_muis("Accept Offer"):
                weg.append(f"{naam} (verkocht: bod €{hoogste / 1e6:.1f}M geaccepteerd)")
                log(f"💶 {naam}: bod van €{hoogste / 1e6:.1f}M geaccepteerd (verkooplijst)")
            else:
                mod.klik_xy(c["x"] - 97, u["y"]); time.sleep(0.8)  # selectie weer weg, bod blijft staan
                weg.append(f"{naam} (verkooplijst: hoogste bod €{hoogste / 1e6:.1f}M te laag, blijft staan)")
                log(f"💶 {naam}: hoogste bod €{hoogste / 1e6:.1f}M onder het minimum — blijft staan")
            time.sleep(2.5)
            continue
        sp = spelers.get(naam)
        details = bod_details(t)
        if (sp and huur_zonder_koop(details) and naam not in kern(spelers)
                and naam not in geheugen().get("verkoopbelofte", {})):
            # gewone huur zonder koopoptie, speler buiten de kern: accepteren (Richard 28 okt)
            if mod.klik_muis("Accept Offer"):
                time.sleep(2.5)
                # op de verhuurlijst, anders annuleert de vaste regel de laatste bevestiging (28 okt: Jung, Zwaagstra)
                g_ = geheugen(); g_.setdefault("verhuren", {})[naam] = {"sinds": datetime.date.today().isoformat(),
                                                                        "reden": "huurbod geaccepteerd"}
                bewaar(g_)
                clubs = ", ".join(d["club"] for d in details)
                weg.append(f"{naam} (verhuurd: huurbod {clubs} geaccepteerd)")
                log(f"💶 {naam}: huurbod geaccepteerd ({clubs})")
                continue
        if sp and verkoopbaar(sp, spelers) and naam not in geheugen().get("verkoopbelofte", {}):
            # buitenlander: verkopen bij een goed bod (Richard 27 okt); het scherm vastleggen om het tegenbod
            # ('eerst opslaan, dan optimaliseren') later te ijken
            # alle biedingen staan geselecteerd ('Accept Offer' geldt voor allemaal): het laagste bod telt
            sommen = bod_bedragen(t)
            hoogste = min(sommen) if sommen else 0
            waarde = marktwaarde(t); grens = verkoopgrens(sp, waarde, spelers, _speeldag(mod))
            try:
                with BIEDSCHERM_LOG.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"naam": naam, "hoogste": hoogste, "waarde": waarde, "grens": grens,
                                        "tekst": t, "knoppen": mod.knoppen()}, ensure_ascii=False) + "\n")
            except OSError:
                pass
            if grens and hoogste >= grens and mod.klik_muis("Accept Offer"):
                time.sleep(2.5)
                g_ = geheugen(); g_.setdefault("verkocht", {})[naam] = {"bod": hoogste, "grens": grens}
                bewaar(g_)
                wie_ = "buitenlander" if sp.get("nationaliteit_code") != NEDERLAND else "Nederlander met lage PA"
                weg.append(f"{naam} (verkocht: {wie_}, bod €{hoogste / 1e6:.1f}M ≥ €{grens / 1e6:.1f}M)")
                log(f"💶 {naam}: bod van €{hoogste / 1e6:.1f}M geaccepteerd ({wie_}, waarde €{waarde / 1e6:.1f}M)")
                continue
            reden_ = (f"bod €{hoogste / 1e6:.1f}M < €{grens / 1e6:.1f}M" if grens else "marktwaarde niet gevonden")
            if mod.klik_muis("Reject Offer"):
                time.sleep(2.5)
                weg.append(f"{naam} (afgewezen: verkoopbaar, {reden_})")
            continue
        # verkoopbelofte of verhuurbelofte ('verhuren': beschikbaar voor verhuur) → accepteren, anders afwijzen
        actie = ("Accept Offer" if naam in geheugen().get("verkoopbelofte", {}) or naam in geheugen().get("verhuren", {})
                 else "Reject Offer")
        if not mod.klik_muis(actie):
            log(f"💶 {naam}: '{actie}' niet gevonden"); continue
        time.sleep(2.5)
        weg.append(naam if actie == "Reject Offer" else f"{naam} (geaccepteerd: verkoopbelofte)")
        log(f"💶 {naam}: {'bod geaccepteerd (belofte)' if actie == 'Accept Offer' else 'bod/biedingen afgewezen'}")
    mod.klik("Portal"); time.sleep(2)
    return weg


VERKOOPBELOFTE = re.compile(r"Ensure the player is sold if a bid of (€[\d.,]+[KM]?) is received")


def beloften_bijwerken(teksten: list[str]):
    """Verkoopbeloften onthouden zodra ze in beeld zijn (bericht 'Player Targets and Promises', Squad › Promises):
    tekst na de spelersnaam."""
    g = geheugen(); vb = g.setdefault("verkoopbelofte", {}); nieuw = False
    for i, t in enumerate(teksten[1:], 1):
        m = VERKOOPBELOFTE.search(t)
        if m and teksten[i - 1] in ("Richard de Graaf", "Manager", "Promises"):
            continue                                   # tekst ervoor is niet de speler
        if m and vb.get(teksten[i - 1]) != m.group(1):
            vb[teksten[i - 1]] = m.group(1); nieuw = True
    if nieuw:
        bewaar(g)


# ---- teambijeenkomst (einde seizoen, 31 mei 2027: het model kwam er niet uit) ---------------------------------
# Nooit beloften of doelen (Richard): de onderwerpen 'aims' en 'promises' overslaan; het onderwerp clubvisie
# kiezen, dan positieve/respectvolle antwoorden, afsluiten met 'nothing else to talk about' en End Chat.
VERBODEN_PRAAT = ("promise", "aim", "target", "expect", "win the", "title")


def teambijeenkomst(mod: Mod, log=print) -> str:
    gekozen = []
    for _ in range(10):
        vk, _vt = mod.voorste_laag()
        if "End Chat" in vk:
            mod.klik_zeker("End Chat"); time.sleep(2)
            break
        _vk, _vt = mod.voorste_laag()
        try:
            with open(GEHEUGEN.parent / "bijeenkomst.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"t": datetime.datetime.now().isoformat(timespec="seconds"), "knoppen": _vk,
                                    "tekst": _vt[-40:]}, ensure_ascii=False) + chr(10))
        except OSError:
            pass
        opties = [k for k in vk if k not in ("Leave Meeting", "Richard de Graaf") and len(k) > 25]
        if len(opties) == 1 and "promise" not in opties[0].lower():
            # verplichte openingszin van FM (voorseizoen: "...chance of winning the title...") — geen keus
            gekozen.append(opties[0][:60]); mod.klik_zeker(opties[0]); time.sleep(3.5); continue
        goed = [k for k in opties if not any(v in k.lower() for v in VERBODEN_PRAAT + ("approach",))]
        # FM27 'Expectations and Promises Meeting': gedragscode bevestigen; uitstellen ('not the right time') pas
        # als niets anders kan (anders blijft de taak terugkomen)
        uitstel = [k for k in goed if "right time" in k.lower() or "wasting" in k.lower()]
        goed = [k for k in goed if k not in uitstel] or uitstel
        # spelersgesprek (FM27 'Player Happiness'): verzoenend vóór hard (30 okt: 'I can't envisage you getting what
        # you want' escaleerde Klaassen tot alleen nog een verkoopbelofte over was)
        HARD = ("can't envisage", "not going to happen", "sell you", "leave the club", "won't", "not interested",
                "deal with it", "your problem")
        ZACHT = ("understand", "patience", "work hard", "keep working", "earn", "chance", "opportunit", "keep going")
        # FM27 zet de soort vóór elke optie (Convince/Accept/Insist/Promise/Threaten): Promise nooit, Threaten als laatste
        soort = {_vt[i]: _vt[i - 1] for i in range(1, len(_vt)) if _vt[i - 1] in (
            "Convince", "Accept", "Insist", "Promise", "Threaten", "Back Down", "Reject", "Compromise")}
        goed = [k for k in goed if soort.get(k) != "Promise"] or goed
        # 'Back Down' bij een transferverzoek = toezeggen dat hij weg mag (Baas, 4 jun 2027: "I'll offer you around
        # … next transfer window"): pas als niets anders kan. Reject (blijven) en Compromise (loonsverhoging) eerst.
        RANG = {"Convince": 0, "Accept": 1, "Compromise": 2, "Insist": 3, "Reject": 4, "Back Down": 8, "Threaten": 9}
        goed = sorted(goed, key=lambda k: (RANG.get(soort.get(k), 4), any(h in k.lower() for h in HARD),
                                           not any(z in k.lower() for z in ZACHT)))
        keuze = (next((k for k in goed if "code of conduct" in k.lower()), None)
                 or next((k for k in goed if "club vision" in k.lower()), None)
                 or next((k for k in goed if "reaction i was after" in k.lower()), None)
                 or next((k for k in goed if "respect" in k.lower() and "happy" in k.lower()), None)
                 or next((k for k in goed if "pleased" in k.lower() or "thank" in k.lower()), None)
                 or next((k for k in goed if "nothing else" in k.lower()), None)
                 or (goed[0] if goed else None))
        if not keuze:
            if "Leave Meeting" in vk:
                mod.klik_zeker("Leave Meeting"); time.sleep(2)
            break
        gekozen.append(keuze[:60]); mod.klik_zeker(keuze); time.sleep(3.5)
    log(f"🗣️ teambijeenkomst: {' | '.join(gekozen) or 'verlaten'}")
    return "; ".join(gekozen)


def beloften_afronden(mod: Mod, naam: str = "") -> list[str]:
    """Scherm 'Finalise Promises' (begin van een contractgesprek): de gevraagde beloften vastleggen
    (logs/beloften_scherm.jsonl, om dit scherm later beloftevrij te kunnen afhandelen — Richard: nooit beloften)
    en een huurbelofte meteen inplannen (geheugen 'verhuur_gepland' → verhuur_aanbieden), zodat die altijd wordt
    nagekomen. Daarna door (Finalise Promises)."""
    vk, vt = mod.voorste_laag()
    try:
        with open(GEHEUGEN.parent / "beloften_scherm.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": datetime.datetime.now().isoformat(timespec="seconds"), "speler": naam,
                                "knoppen": vk, "teksten": vt}, ensure_ascii=False) + chr(10))
    except OSError:
        pass
    beloften = [t for t in vt if len(t) > 15 and any(w in t.lower() for w in ("loan", "playing time", "promise",
                                                                                "first team", "sold if"))]
    if naam and any("loan move" in t.lower() for t in beloften):
        g = geheugen(); g.setdefault("verhuur_gepland", {})[naam] = datetime.date.today().isoformat(); bewaar(g)
    mod.klik_zeker("Finalise Promises"); time.sleep(2.5)
    return beloften


def verhuur_aanbieden(mod: Mod, naam: str, log=print) -> bool:
    """Speler op 'Available for loan' (profiel › Actions › Transfer › Loan Status). Voor de belofte 'Find a suitable
    loan move' (jeugdcontracten, jun 2027) en later voor talenten zonder speeltijd. Biedingen voor deze spelers
    worden in biedingen_afwijzen geaccepteerd (geheugen 'verhuren')."""
    from autofm.mod.transfers import profiel_openen
    if not profiel_openen(mod, naam) or not mod.klik_muis("Actions"):
        return False
    time.sleep(1.5)
    for stap in ("Transfer", "Loan Status"):               # eerst horizontaal, dan verticaal (submenu's)
        if not mod.klik_muis(stap, haaks=True):
            _esc(mod); return False
        time.sleep(1.3)
    if not mod.klik_muis("Available for loan", haaks=True):
        _esc(mod); return False
    time.sleep(2)
    if "Yes" in mod.voorste_laag()[0]:
        mod.klik_zeker("Yes"); time.sleep(2)
    g = geheugen(); g.setdefault("verhuren", {})[naam] = datetime.date.today().isoformat(); bewaar(g)
    log(f"🔁 {naam}: beschikbaar voor verhuur")
    return True


def aanvoerder(mod: Mod, log=print) -> str:
    """Nieuwe aanvoerder kiezen (8 jun 2027: Danny Blind vertrok, het model kwam er niet uit). Squad › Dynamics ›
    Captains; in het kaartje van de assistent 'Select Captain' aanwijzen (submenu met spelers, FM zet de meest
    geschikte bovenaan: Frank de Boer, Leadership 20) → eerste naam → Yes → Acknowledge and Move On."""
    mod.klik("Squad"); time.sleep(2); mod.klik("Dynamics"); time.sleep(3); mod.klik("Captains"); time.sleep(3)
    w = mod._vraag("/waar", t="Select Captain")
    if not w.get("ok"):
        return "Select Captain niet gevonden"
    mod.klik_xy(w["x"], w["y"], alleen_bewegen=True); time.sleep(1.8)
    t = mod._vraag("/tekst2")
    laag = max((x["orde"], x["boven"]) for x in t if x["orde"] < 4)
    namen = [schoon(x["t"]) for x in t if (x["orde"], x["boven"]) == laag]
    if not namen or not mod.klik_muis(namen[0], haaks=True):
        return "geen spelerslijst"
    time.sleep(2.5)
    if "Yes" in mod.voorste_laag()[0]:
        mod.klik_zeker("Yes"); time.sleep(2.5)
    if "Acknowledge and Move On" in mod.voorste_laag()[0]:
        mod.klik_zeker("Acknowledge and Move On"); time.sleep(2)
    log(f"©️ aanvoerder: {namen[0]}")
    return namen[0]


def maandelijks(soort: str, d: datetime.date, halve: bool = False) -> bool:
    """True als routine 'soort' deze kalendermaand nog niet gedraaid heeft; markeert hem meteen als gedaan
    (een mislukte ronde wordt dus niet elke dag opnieuw geprobeerd). halve=True: per halve maand (1-15, 16-eind),
    bv. werving in een transferperiode (29 okt: er bleef €14M over)."""
    g = geheugen(); sleutel = f"{soort}_maand"
    periode = d.isoformat()[:7] + (("a" if d.day <= 15 else "b") if halve else "")
    if g.get(sleutel) == periode or g.get(f"{soort}_poging") == d.isoformat():
        return False                                        # deze periode gedaan, of vandaag al geprobeerd
    g[f"{soort}_poging"] = d.isoformat()
    g[sleutel] = periode; bewaar(g)
    return True


# ---- 7. rotatie vóór elke wedstrijd ---------------------------------------------------------------
# Richard 20 okt: de vaste kern kreeg alle minuten (veel 'Heavy'/'High risk'), talenten met hoge PA (Stam, Van
# Nistelrooij, Makaay, Hasselbaink) bijna niets, Blind te veel → Bogarde boos. Quick Pick-keuzelijst (FM26):
# Pick Without Restriction / Pick Rotated Squad / Pick Youth Prospects / Manage Team Line-up / Pick Roles / Clear;
# de knop 'Quick Pick' zelf kiest direct de beste ploeg.

TOPDUELS = ("Champions League", "Super Cup", "Europa League", "Final", "World Cup", "Euro", "Nations League",
            "Intercontinental", "International League")     # interlands (Oranje): beste elf
TOPCLUBS = ("PSV", "Feyenoord")
WEDSTRIJD = re.compile(r"^(.+?) ?\((H|A|N)\) (Today|Tomorrow)$")


def wizard(mod: Mod) -> bool:
    """FM's tactiekwizard ('Create New Tactic' / 'Choose a Tactical Style') in beeld: de opstelling is dan
    ongeldig en Instant Result loopt eindeloos rond."""
    return any(t in ("Create New Tactic", "Choose a Tactical Style") for t in mod.voorste_laag()[1])


# Richard 2 nov 2026: Accorsini zo veel mogelijk ontwikkelen, in mindere mate Arena, Amaaouch en Megnan. Quick Pick zet
# Accorsini (16, CA 94) er anders uit. Rust: de conditie is niet leesbaar (hartje), dus een maximum aan basisplaatsen per
# 14 dagen. Vanaf poging TALENT_POGINGEN de beste elf, anders blijft een wedstrijd eindeloos overgespeeld worden.
# Richard 5 nov 2026: voorkeur voor spelers met een hoge PA. Volgorde = voorrang; per plek één talent (Leôncio op
# links als Accorsini rust, anders op DM), hoogstens TALENTEN_MAX per wedstrijd en in topduels alleen wie 'top' heeft.
# Richard 10 nov 2026: hoogste PA's zo veel mogelijk speeltijd; volgorde op PA en maximum 3 zodat iedereen aan bod komt.
# (vol, kort, plekken [(positie, nde)], maximum per 14 dagen, ook in topduels)
# Richard 1 dec 2026 (run 7): huurling Nunes (PA 198) en de nieuwe Cornelis en Yeh erbij; Amaaouch (PA 160) eraf
TALENTEN_27 = (("Wagner Leôncio", "W. Leôncio", (("AM (L)", 0), ("DM", 0)), 5, True),
               ("Márcio Henrique Nunes", "M. Nunes", (("DM", 0), ("DM", 1), ("AM (C)", 0)), 5, True),
               ("Orlando Accorsini", "O. Accorsini", (("AM (R)", 0), ("AM (L)", 0)), 4, True),
               ("Franz Schütze", "F. Schütze", (("GK", 0),), 3, False),
               ("Srđan Ožegović", "S. Ožegović", (("D (C)", 0), ("D (C)", 1)), 3, False),
               ("Malcom De Diego", "M. De Diego", (("AM (C)", 0), ("DM", 1), ("DM", 0)), 3, True),
               ("Irdjoailly Felida", "I. Felida", (("DM", 1),), 3, False),
               ("Sorandley Albertus", "S. Albertus", (("WB (R)", 0), ("D (R)", 0)), 3, False),
               ("Leo Burić", "L. Burić", (("AM (R)", 0),), 3, False),
               ("Marty Bogers", "M. Bogers", (("ST (C)", 0), ("AM (C)", 0)), 3, False),   # gekocht jan 2031 (Richard)
               ("Jordan Cornelis", "J. Cornelis", (("DM", 1), ("DM", 0)), 3, False),
               ("Carlos Enrique Yeh", "C. Yeh", (("D (C)", 1), ("D (C)", 0)), 3, False))
TALENTEN_MAX = 5
# Richard 1 dec 2026: huurling Nunes (PA 198, van AS Roma) wil hij kopen. Hij wilde in september niet ('net bij zijn
# nieuwe club'); daarom maandelijks een bod, tot het hele beschikbare budget nu en anderhalf keer dat in totaal
KOPEN_27 = ("Márcio Henrique Nunes",)
KOPEN_DELEN = (1.0, 1.5)
ORANJE_27 = (("Irdjoailly Felida", "I. Felida", (("DM", 1), ("DM", 0))),
             ("Sorandley Albertus", "S. Albertus", (("WB (R)", 0), ("D (R)", 0))))
SPITSEN_27 = (("Antonio Arena", "A. Arena"), ("Sebastián Obeso", "S. Obeso"), ("Laciné Megnan", "L. Megnan"))
SPITS_MAX_14 = 5
TALENT_POGINGEN = 3
NATIONAAL = ("World Cup", "European Championship", "Nations League", "International",
             "Euro/SAM",                  # Finalissima-achtig duel Nederland - Brazilië (22 mrt 2030)
             "European League")           # Nations League heet in FM27 'European League Div. A' (28 sep 2030)
ONBESCHIKBAAR = {"Inj", "Sus", "Ine", "Unf", "Int", "Ban", "Unr"}
SLOT = re.compile(r"^(GK|SW|DM|D \([RLC]\)|WB \([RL]\)|M \([RLC]\)|AM \([RLC]\)|ST \(C\))$")


def _rijen(mod: Mod) -> list[tuple[str, str]]:
    """Basiself op het tactiekscherm als (positie, naam): rij = positie, IP-rol, OOP-rol, [rugnummer], naam."""
    t = [schoon(x) for x in mod.tekst()]
    if "Av Rat" not in t:
        return []
    i, rijen = t.index("Av Rat") + 1, []
    while i < len(t) - 4 and len(rijen) < 11:
        if SLOT.match(t[i]) and t[i + 1].isalpha() and t[i + 2].isalpha():      # positiekolom: daarna 'PR', '0' o.i.d.
            naam = t[i + 4] if t[i + 3].isdigit() else t[i + 3]
            rijen.append((t[i], naam)); i += 4
        else:
            i += 1
    return rijen


def _zet_talent(mod: Mod, vol: str, kort: str, slot: str, nde: int) -> str:
    """Zet een speler via de keuzelijst op de spelerscel (naam + 140) in de elf. Geeft 'ok', 'stond al' of de reden terug."""
    rijen = _rijen(mod)
    if any(n == kort for _, n in rijen):
        return "stond al"
    bezet = [n for s, n in rijen if s == slot]
    if len(bezet) <= nde:
        return f"geen positie {slot}"
    w = mod._vraag("/waar", t=bezet[nde])
    if not w.get("ok"):
        return "rij niet gevonden"
    # keuzepijl rechts in de spelerscel; /waar geeft het midden van de naam. 27.1.1: de pijl staat op x≈1232 (was 1205)
    for x in (w["x"] + 152, 1232, w["x"] + 140, 1205):
        mod.klik_xy(x, w["y"]); time.sleep(1.5)
        menu = _menu(mod)
        if "Go to Player Selection" in menu:
            break
        _esc(mod); time.sleep(0.5)
    else:
        return "geen keuzelijst"
    if vol not in menu:
        mod.klik_muis("All Players", haaks=True); time.sleep(1.3)
        menu = _menu(mod)
    if vol not in menu:
        _esc(mod); return "niet in de lijst"
    i = menu.index(vol)
    if ONBESCHIKBAAR & set(menu[i + 1:i + 3]):
        _esc(mod); return "niet beschikbaar"
    mod.klik_muis(vol, haaks=True); time.sleep(1.5)
    if "Go to Player Selection" in _menu(mod):
        _esc(mod)
    return "ok" if any(n == kort for _, n in _rijen(mod)) else "keuze niet doorgekomen"


def talenten_opstellen(mod: Mod, dag, comp: str, poging: int, top: bool, log=print) -> str:
    """Na de rotatie de talenten in de elf; per wedstrijddag telt één basisplaats, ook bij overspelen."""
    d = dag if isinstance(dag, datetime.date) else datetime.date.fromisoformat(str(dag))
    if poging >= TALENT_POGINGEN:
        return ""
    if any(n in comp for n in NATIONAAL) or "NATION" in mod.tekst()[:10]:
        # Richard 10 nov 2026: Ajax-Nederlanders met PA > 175 zo veel mogelijk in Oranje (als ze in de selectie zitten)
        uit, bezet = [], set()
        for vol, kort, plekken in ORANJE_27:
            for plek in plekken:
                if plek in bezet:
                    continue
                r = _zet_talent(mod, vol, kort, *plek)
                if r in ("ok", "stond al"):
                    bezet.add(plek); break
            uit.append(f"{kort} {r}")
        return "Oranje: " + ", ".join(uit)
    g = geheugen(); starts = g.setdefault("talent_starts", {})

    def gestart(naam: str) -> int:
        return sum(1 for x in starts.get(naam, []) if 0 < (d - datetime.date.fromisoformat(x)).days < 14)

    def zet(vol: str, kort: str, slot: str, nde: int) -> str:
        r = _zet_talent(mod, vol, kort, slot, nde)
        if r in ("ok", "stond al"):
            rij = starts.setdefault(vol, [])
            if d.isoformat() not in rij:
                rij.append(d.isoformat())
            starts[vol] = rij[-12:]
        return f"{kort} {r}"

    uit, bezet, n = [], set(), 0
    for vol, kort, plekken, maximum, ook_top in TALENTEN_27:
        if gestart(vol) >= maximum or (top and not ook_top) or n >= TALENTEN_MAX:
            uit.append(f"{kort} rust"); continue
        redenen = []
        for plek in plekken:
            if plek in bezet:
                redenen.append(f"{plek[0]} bezet"); continue
            r = zet(vol, kort, *plek)
            if r.endswith((" ok", " stond al")):
                bezet.add(plek); n += 1; uit.append(r)
                break
            redenen.append(r[len(kort) + 1:])
        else:
            uit.append(f"{kort} geen plek ({'; '.join(redenen)})")
    # spits: Arena in topduels, anders wie de minste basisplaatsen had
    spitsen = sorted(SPITSEN_27, key=lambda x: (0 if top and x[0].startswith("Antonio") else 1, gestart(x[0])))
    vol, kort = next((x for x in spitsen if gestart(x[0]) < SPITS_MAX_14), spitsen[0])
    uit.append(zet(vol, kort, "ST (C)", 0))
    bewaar(g)
    return ", ".join(uit)


def rotatie(mod: Mod, log=print, poging: int = 0, dag=None) -> str:
    """Op het opstellingsscherm: beste elf voor topduels, jeugd voor oefenwedstrijden, anders geroteerd.
    poging: zoveel keer is deze wedstrijd al opnieuw gespeeld. Vanaf de tweede poging de beste elf (30 okt: minder
    pogingen per wedstrijd = hogere benchmark; 29 okt: een
    testimonial tegen Real Madrid en een oefenduel tegen Man Utd met Full Rotation kostten 11 en 10 pogingen;
    Richard: ook oefenduels moeten gewonnen worden)."""
    t = mod.tekst()
    comp = next((x[len("Rules - "):] for x in t if x.startswith("Rules - ")), "")
    tegen = next((m.group(1) for m in map(WEDSTRIJD.match, t) if m), "")
    sub = None                      # 'Pick Rotated Squad' heeft een submenu (Richard 20 okt: anders gebeurt er niets)
    if any(k in comp for k in TOPDUELS) or any(c == tegen.strip() for c in TOPCLUBS) or poging >= 1:
        keuze = "Quick Pick"
    elif "Friendly" in comp:
        # 'Pick Youth Prospects' viel twee keer samen met de wizard 'Create New Tactic' (oefenduel FC Volendam,
        # 28 mrt 2027; de save bleef daarna onspeelbaar) → ook oefenduels via Full Rotation
        keuze, sub = "Pick Rotated Squad", "Full Rotation"
    elif "Cup" in comp:
        keuze, sub = "Pick Rotated Squad", "Full Rotation"
    else:
        keuze, sub = "Pick Rotated Squad", "More Rotation"
    w = mod._vraag("/waar", t="Quick Pick")
    if not w.get("ok"):
        return f"geen Quick Pick in beeld ({comp or '?'})"
    if keuze == "Quick Pick":
        ok = mod.klik_muis("Quick Pick")
    else:
        # pijltje naast Quick Pick: eerst FM's eigen keuzelijst (mod /lijst op die regel), anders met de muis op
        # een paar afstanden proberen (selectiescherm +77, wedstrijdscherm +61) en controleren wat er opent
        # alleen de twee gemeten posities van het pijltje (selectiescherm +77, wedstrijd-/tactiekscherm +62);
        # verandert het scherm op een andere manier (geen Quick Pick-menu), dan direct stoppen — een misklik
        # op 28 mrt 2027 liet waarschijnlijk de wizard 'Create New Tactic' openen
        open_ = False
        for dx in (77, 62):
            voor = mod.voorste_laag()[1][:8]
            mod.klik_xy(w["x"] + dx, w["y"]); time.sleep(1.2)
            if keuze in _menu(mod) or "Pick Rotated Squad" in _menu(mod):
                open_ = True
                break
            if _menu(mod):
                _esc(mod); time.sleep(0.5)
            if mod.voorste_laag()[1][:8] != voor or any("Create New Tactic" in t for t in mod.tekst()):
                return f"onverwacht scherm na klik naast Quick Pick — gestopt ({comp})"
        if not open_:
            return f"keuzelijst Quick Pick niet herkend ({comp})"
        if sub:
            mod.klik_muis(keuze, haaks=True); time.sleep(1.3)
            if sub not in _menu(mod):
                _esc(mod)
                return f"submenu '{sub}' niet gevonden ({comp})"
            ok = mod.klik_muis(sub, haaks=True)
            keuze = f"{keuze} › {sub}"
        else:
            ok = mod.klik_muis(keuze)
    time.sleep(1.5)
    if wizard(mod):
        mod.klik("#BackButton"); time.sleep(2)
        r = f"WIZARD: 'Create New Tactic' na {keuze} ({tegen or '?'}, {comp or '?'})"
        log(f"✋ opstelling: {r}")
        return r
    r = f"{tegen or '?'} ({comp or '?'}): {keuze}{'' if ok else ' — klik mislukt'}"
    if dag:
        top = any(k in comp for k in TOPDUELS) or any(c == tegen.strip() for c in TOPCLUBS)
        talenten = talenten_opstellen(mod, dag, comp, poging, top, log)
        if talenten:
            r += f" | {talenten}"
    log(f"🔄 opstelling: {r}")
    return r


def overtollig(save_pad: str, nu: datetime.date | None = None) -> list[dict]:
    """Benchmark-metriek 'overtollig' (selectiebalans): spelers van 18+ die niet bij de beste 30 op CA én niet bij
    de beste 30 op PA horen (alle eigen teams). Uitgeleende spelers blijven buiten beschouwing (niet te verkopen)."""
    from autofm.mod.clubmodel import uit_save
    sp = uit_save(save_pad, nu=nu)
    top = {s["naam"] for s in sorted(sp, key=lambda s: -s["ca"])[:30]} |           {s["naam"] for s in sorted(sp, key=lambda s: -s["pa"])[:30]}
    return [s for s in sp if s["naam"] not in top and (s.get("leeftijd") or 0) >= 18 and not s.get("verhuurd")]


LAGE_PA = 140


def lage_pa(save_pad: str, nu: datetime.date | None = None) -> list[dict]:
    """Richard 5 nov 2026: 'probeer de lage PA spelers te verkopen'. Spelers van 18+ met PA onder LAGE_PA die niet
    bij de beste 11 op CA horen; verhuurde spelers niet (niet te verkopen)."""
    sp = eigen_spelers(save_pad)
    beste = top11(sp)
    return [s for s in sp.values() if s["pa"] < LAGE_PA and (s.get("leeftijd") or 0) >= 18
            and not s.get("verhuurd") and s["naam"] not in beste]


def overtollig_namen(spelers: dict[str, dict]) -> set[str]:
    """Zelfde regel als overtollig(), op een al gelezen spelerslijst (eigen_spelers), verhuurde spelers inbegrepen."""
    sp = list(spelers.values())
    top = {s["naam"] for s in sorted(sp, key=lambda s: -s["ca"])[:30]} |           {s["naam"] for s in sorted(sp, key=lambda s: -s["pa"])[:30]}
    return {s["naam"] for s in sp if s["naam"] not in top and (s.get("leeftijd") or 0) >= 18}


def transferlijst_zetten(mod: Mod, naam: str, volledig: str | None = None) -> bool:
    """FM27: profiel › Overview › Actions › Transfer › Transfer Status › Transfer listed › Yes (30 okt 2026).
    'Transfer' staat twee keer in beeld (tabblad en menu-item): het menu-item zit twee regels onder
    'Add To National Squad Planner'."""
    from autofm.mod.transfers import profiel_openen
    if not profiel_openen(mod, naam, volledig):
        return False
    kop = mod.voorste_laag()[1][:12]
    if "Free Agent" in kop or not any("Ajax" in t for t in kop):     # Ajax, Jong Ajax, Ajax U19s
        return None                                  # al vertrokken (de save kan dagen oud zijn, Kalokoh jul 2027)
    mod.klik_muis("Overview"); time.sleep(1.8)
    if not mod.klik_muis("Actions"):
        return False
    time.sleep(1.4)
    # anker: 'Add To National Squad Planner' staat altijd twee regels boven 'Transfer' ('Discuss New Contract With
    # Agent' eronder ontbreekt bij sommige spelers, Tijn Peters 30 okt)
    w = mod._vraag("/waar", t="Add To National Squad Planner")
    if not w.get("ok"):
        # 1 nov 2026: buitenlanders (Henrion, BEL) hebben geen National-item (Richard is bondscoach van Nederland);
        # dan staat 'Transfer' twee regels onder 'Add To Club Squad Planner' (Club, Training, Transfer)
        w = mod._vraag("/waar", t="Add To Club Squad Planner")
    if not w.get("ok"):
        _esc(mod); return False
    mod.klik_xy(w["x"], w["y"] + 70); time.sleep(1.3)
    if not mod.klik_muis("Transfer Status"):
        _esc(mod); return False
    time.sleep(1.3)
    if not mod.klik_muis("Transfer listed"):
        _esc(mod)                                   # staat er al op (dan alleen 'No status set' e.d.)
        return "Lst" in mod.voorste_laag()[1][:12]
    time.sleep(2)
    if "Yes" in mod.voorste_laag()[0]:
        mod.klik_zeker("Yes"); time.sleep(2)
        return True                                  # in de zomerstop toont de badge 'Hol' i.p.v. 'Lst' (2 nov 2026)
    return "Lst" in mod.voorste_laag()[1][:12]


def afstoten27(mod: Mod, save_pad: str, d: datetime.date, log=print, max_n: int = 12) -> list[str]:
    """Richard 30 okt 2026: benchmark zo hoog mogelijk; 'overtollig' (45 jeugdspelers van 18+ buiten de beste 30)
    weegt ±21% van het totaal. Die spelers op de transferlijst; bod27 accepteert transferbiedingen op hen."""
    g = geheugen(); lijst = g.setdefault("transferlijst", {})
    g["afstoten_dag"] = d.isoformat(); bewaar(g)
    gedaan = []
    # ongewenst: spelers die het model in seizoen 1 zelf contracteerde (Lukaku, Ceara; komen per 1 juli binnen)
    ongewenst = [{"naam": n} for n in g.get("ongewenst", []) if n in eigen_spelers(save_pad)]
    gehad = set()
    for s in ongewenst + overtollig(save_pad, d) + lage_pa(save_pad, d):
        if s["naam"] in gehad or s["naam"] in lijst and not str(lijst[s["naam"]]).startswith("mislukt"):
            continue                                 # al gedaan, al op de lijst of vertrokken
        gehad.add(s["naam"])
        if len(gedaan) >= max_n:
            break
        ok = transferlijst_zetten(mod, s["naam"], s.get("volledig"))
        g = geheugen(); g.setdefault("transferlijst", {})[s["naam"]] = (
            d.isoformat() if ok else "vertrokken " + d.isoformat() if ok is None else "mislukt " + d.isoformat())
        bewaar(g)
        gedaan.append(f"{s['naam']} ({'ok' if ok else 'vertrokken' if ok is None else 'mislukt'})")
    if gedaan:
        log(f"📤 transferlijst: {', '.join(gedaan)}")
    mod.klik("PORTAL"); time.sleep(2)
    return gedaan


def afstoten_nodig(d: datetime.date) -> bool:
    """Eens per week, in de zomer vanaf 1 juni en in de winterstop (nieuwe 18-jarigen, nieuwe jeugd)."""
    laatst = geheugen().get("afstoten_dag")
    return (d.month in (6, 7, 8, 12, 1)) and (not laatst or (d - datetime.date.fromisoformat(laatst)).days >= 7)


def verkoop_nodig(d: datetime.date) -> bool:
    """Is er een speler op de verkooplijst die 14 dagen geen actie had?"""
    for v in geheugen().get("verkopen", {}).values():
        laatst = v.get("actie") or v.get("sinds")
        if not laatst or (d - datetime.date.fromisoformat(laatst)).days >= 14:
            return True
    return False


def selectie_meting(save_pad: str, d: datetime.date, n: int = 25) -> dict:
    """Gemiddelde CA en PA van het eerste team (de n beste spelers op CA van Ajax, clubindex 761)."""
    from autofm.mod.clubmodel import uit_save
    a = sorted([s for s in uit_save(save_pad, teams={_club().AJAX}, nu=d)], key=lambda s: -s["ca"])[:n]
    if not a:
        return {}
    return {"spelers": len(a), "ca": round(sum(s["ca"] for s in a) / len(a), 1),
            "pa": round(sum(s["pa"] for s in a) / len(a), 1),
            "ca_basis": round(sum(s["ca"] for s in a[:11]) / min(11, len(a)), 1)}
