"""FM27 individuele training volgens Richard (3 nov 2026): veldspelers focus Quickness, keepers Agility and Balance,
IP-rol op de positie uit de wedstrijd ('<positie> - Playing position'). Geldt voor het eerste elftal, Jong Ajax en de U19.

Scherm: Training › Individual Training. Links de spelerslijst (gevirtualiseerd), rechts het paneel van de gekozen speler.
De rij aanklikken op x=420: over de keuzerondjes (x≈85) ligt onderin het pauzevenster van de regie.
"""
import datetime
import re
import time

from autofm.mod.client import Mod, fm_voor, schoon
from autofm.mod import pauze, routines

FOCUS_VELD = "Quickness"
FOCUS_KEEPER = "Agility and Balance"
TEAMS = ("First Team", "Jong Ajax", "Ajax U19s")
RONDE_DAGEN = 91                 # Richard 10 nov 2026: eens per kwartaal (focus verandert alleen bij delegeren)
POSITIE = re.compile(r"^(GK|SW|DM|D|WB|M|AM|ST)\b|/")
GEEN_NAAM = {"Detailed", "Summary", "Filter", "Player", "Position"}
FOCUS_XY, IP_XY, ACTIONS_XY = (1390, 272), (1390, 339), (1818, 1010)
LEIDING_TEAMS = ("AFC Ajax", "B", "U19")
MANAGER = "Richard de Graaf"
STAFVRAAG = "Do you want to take control of individual training?"


def _lijst(mod: Mod) -> tuple[list[str], list[str]]:
    t = [schoon(x) for x in mod.voorste_laag()[1]]
    i = t.index("Training Rating") + 1 if "Training Rating" in t else 0
    e = t.index("Current Ability") if "Current Ability" in t else len(t)
    return t, t[i:e]


def _rijen(rs: list[str]) -> list[tuple[str, str]]:
    """Rij = naam, rol of uitlenende club, positie, cijfer. → [(naam, positie)]"""
    return [(x, rs[k + 2]) for k, x in enumerate(rs[:-2])
            if len(x) > 3 and x not in GEEN_NAAM and re.match(r"^[^\d(]+$", x) and POSITIE.search(rs[k + 2])]


def _paneel(t: list[str]) -> dict:
    uit = {k: t[t.index(k) + 1] for k in ("Individual Training Focus", "IP Role", "OOP Role") if k in t[:-1]}
    if "Current Ability" in t:
        j = t.index("Current Ability")
        uit["speler"] = t[max(0, j - 3):j]
    return uit


def _balk() -> tuple[int, int] | None:
    """Schuifbalk van de lijst (x=583). Het muiswiel doet in deze lijst niets; slepen wel."""
    import pyautogui
    im = pyautogui.screenshot(region=(583, 225, 1, 800)).convert("RGB")
    ys = [y + 225 for y in range(800) if sum(im.getpixel((0, y))) > 180]
    return (ys[0], ys[-1]) if ys else None


def _sleep_balk(naar_y) -> bool:
    """Schuifbalk slepen; naar_y krijgt de balk (boven, onder) en geeft de y waarheen. False = geen balk."""
    import pyautogui
    b = _balk()
    if not b or not fm_voor():
        return False
    pyautogui.moveTo(583, (b[0] + b[1]) // 2); pyautogui.mouseDown()
    pyautogui.moveTo(583, naar_y(b), duration=0.3); pyautogui.mouseUp()
    pyautogui.moveTo(1000, 106); time.sleep(1)
    return True


def _naar_boven():
    _sleep_balk(lambda b: 120)


def _omlaag() -> bool:
    """Lijst een stuk omlaag. False = de lijst staat al onderaan (of heeft geen balk)."""
    voor = _balk()
    if not voor or voor[1] >= 1015:
        return False
    return _sleep_balk(lambda b: (b[0] + b[1]) // 2 + 200)


def _kies_rij(mod: Mod, naam: str) -> dict | None:
    """Rij kiezen en alleen het paneel teruggeven als het echt bij deze speler hoort."""
    import pyautogui
    w = mod._vraag("/waar", t=naam)
    if not (w.get("ok") and 235 < w["y"] < 1005 and fm_voor()):
        return None
    pyautogui.click(420, w["y"] + 12); time.sleep(1.5)
    p = _paneel(_lijst(mod)[0])
    return p if naam in p.get("speler", []) else None


def _zet_focus(mod: Mod, naam: str, doel: str) -> dict | None:
    import pyautogui
    pyautogui.click(*FOCUS_XY); time.sleep(1.1)
    # de lijst opent gescrold op de huidige keuze: 'Quickness' staat dan boven beeld, dus eerst zijn schuifbalk omhoog
    if not mod._vraag("/waar", t=doel).get("ok"):
        pyautogui.moveTo(1534, 700); pyautogui.mouseDown()
        pyautogui.moveTo(1534, 120, duration=0.3); pyautogui.mouseUp(); time.sleep(0.8)
    if not mod.klik_muis(doel):
        routines._esc(mod)
    time.sleep(1.2)
    p = _paneel(_lijst(mod)[0])
    return p if naam in p.get("speler", []) else None


def _zet_positie(mod: Mod, naam: str, huidig: str) -> tuple[dict | None, bool]:
    """De optie '<positie> - Playing position' kiezen als FM die aanbiedt. → (paneel, optie gevonden)"""
    import pyautogui
    pyautogui.click(*IP_XY); time.sleep(1.1)
    optie = next((o for o in (schoon(x) for x in mod.tekst()) if o.endswith(" - Playing position") and o != huidig), None)
    if optie is None or not mod.klik_muis(optie):
        routines._esc(mod); time.sleep(0.8)
        return _paneel(_lijst(mod)[0]), False
    time.sleep(1.2)
    return _paneel(_lijst(mod)[0]), True


def _naar_delegatie(mod: Mod) -> bool:
    """Club › Responsibilities › Delegation › Training."""
    routines._esc(mod); time.sleep(0.5)
    routines.clubweergave(mod)
    mod.klik("CLUB"); time.sleep(2.5)
    w = mod._vraag("/waar", t="CLUB")
    if not w.get("ok"):
        return False
    mod.klik_xy(w["x"] + 38, w["y"]); time.sleep(1.2)
    if not mod.klik_muis("Responsibilities", haaks=True):
        return False
    time.sleep(3.5)
    mod.klik_muis("Delegation"); time.sleep(2)
    mod.klik_xy(200, 557); time.sleep(2.5)
    return f"Leads Individual Training ({LEIDING_TEAMS[0]})" in mod.voorste_laag()[1]


def leiding(mod: Mod) -> dict[str, str]:
    t = mod.voorste_laag()[1]
    return {k: t[t.index(r) + 2] for k in LEIDING_TEAMS if (r := f"Leads Individual Training ({k})") in t}


def neem_leiding(mod: Mod, log=print) -> dict[str, str]:
    """Individuele training van alle teams op de naam van de manager: de coaches van Jong Ajax en de U19 zetten anders
    focus en rol terug (18 feb-4 mrt 2029: 45 van de 49 spelers). De algemene training blijft gedelegeerd."""
    import pyautogui
    if not _naar_delegatie(mod):
        log("🎯 leiding: scherm niet geopend")
        return {}
    for team in LEIDING_TEAMS:
        wie = leiding(mod).get(team)
        if wie == MANAGER or not fm_voor():
            continue
        pyautogui.moveTo(1000, 650)
        w = mod._vraag("/waar", t=f"Leads Individual Training ({team})")
        for _ in range(4):
            if w.get("ok") and w["y"] < 960:
                break
            pyautogui.scroll(-240); time.sleep(1)
            w = mod._vraag("/waar", t=f"Leads Individual Training ({team})")
        if w.get("ok"):
            pyautogui.click(1795, w["y"] + 11); time.sleep(2)
        na = leiding(mod).get(team)
        log(f"🎯 leiding individuele training {team}: {wie} → {na}")
    uit = leiding(mod)
    routines._esc(mod); mod.klik("PORTAL"); time.sleep(2)
    return uit


def _staf_leidt(mod: Mod) -> bool:
    """FM vraagt of je de training wilt overnemen: niet zomaar beantwoorden, neem_leiding doet dat in de volgende ronde."""
    vk, vt = mod.voorste_laag()
    if STAFVRAAG not in vt:
        return False
    if "Cancel" in vk:
        mod.klik_zeker("Cancel"); time.sleep(1.2)
    return True


def team_ronde(mod: Mod, team: str, wijzig: bool = True, log=print) -> dict:
    """Alle spelers van 'team' langs. → {speler: {positie, focus, ip, oop, gewijzigd: [...], fout/geen_positie}}"""
    if not routines.naar_individuele_training(mod, team):
        log(f"🎯 training {team}: scherm niet geopend")
        return {}
    uit = {}
    _naar_boven()
    while fm_voor() and not pauze.gepauzeerd():
        nieuw = [r for r in _rijen(_lijst(mod)[1]) if r[0] not in uit]
        if not nieuw:
            if not _omlaag():
                break
            continue
        naam, positie = nieuw[0]
        p = _kies_rij(mod, naam)
        if p is None:                                    # rij net buiten beeld: omlaag en nog één keer
            _omlaag()
            p = _kies_rij(mod, naam)
        if p is None:
            uit[naam] = {"positie": positie, "fout": "rij niet te kiezen"}
            continue
        r = {"positie": positie, "gewijzigd": []}
        doel = FOCUS_KEEPER if positie == "GK" else FOCUS_VELD
        if wijzig and p.get("Individual Training Focus") != doel:
            voor = p.get("Individual Training Focus")
            p = _zet_focus(mod, naam, doel) or p
            if _staf_leidt(mod):
                uit[naam] = {"positie": positie, "fout": "staf heeft de leiding"}
                return uit
            if p.get("Individual Training Focus") == doel:
                r["gewijzigd"].append(f"focus {voor} → {doel}")
            else:
                r["vast"] = True
        if positie != "GK" and wijzig and not str(p.get("IP Role", "")).endswith(" - Playing position"):
            voor = p.get("IP Role")
            p, gevonden = _zet_positie(mod, naam, voor)
            if _staf_leidt(mod):
                uit[naam] = {"positie": positie, "fout": "staf heeft de leiding"}
                return uit
            if gevonden and str(p.get("IP Role", "")).endswith(" - Playing position"):
                r["gewijzigd"].append(f"IP {voor} → {p['IP Role']}")
            elif not gevonden:
                r["geen_positie"] = True
        r.update(focus=p.get("Individual Training Focus"), ip=p.get("IP Role"), oop=p.get("OOP Role"))
        uit[naam] = r
    return uit


def afwijkingen(uit: dict) -> list[str]:
    """Wat nog niet aan Richards regels voldoet (spelers zonder wedstrijdpositie apart: FM biedt daar geen optie)."""
    fout = []
    for team, spelers in uit.items():
        for naam, r in spelers.items():
            if "fout" in r:
                fout.append(f"{team}: {naam}: {r['fout']}")
                continue
            if r.get("vast"):                            # jeugdkandidaat zonder contract: FM laat de keuze niet wijzigen
                continue
            doel = FOCUS_KEEPER if r["positie"] == "GK" else FOCUS_VELD
            if r.get("focus") != doel:
                fout.append(f"{team}: {naam}: focus {r.get('focus')}")
            if r["positie"] != "GK" and not r.get("geen_positie") and not str(r.get("ip", "")).endswith(" - Playing position"):
                fout.append(f"{team}: {naam}: IP {r.get('ip')}")
    return fout


def training_nodig(d: datetime.date) -> bool:
    g = routines.geheugen()
    if not d or g.get("training_poging") == d.isoformat():
        return False
    laatst = g.get("training_ronde")
    return not laatst or (d - datetime.date.fromisoformat(laatst)).days >= RONDE_DAGEN


def ronde(mod: Mod, d: datetime.date, wijzig: bool = True, log=print) -> dict:
    """Alle teams controleren en corrigeren. Een ronde telt alleen als gedaan als er niets openstaat."""
    g = routines.geheugen()
    g["training_poging"] = d.isoformat(); routines.bewaar(g)
    uit = {}
    try:
        if wijzig:
            log(f"🎯 {d} leiding: {neem_leiding(mod, log)}")
        for team in TEAMS:
            if pauze.gepauzeerd():
                break
            uit[team] = team_ronde(mod, team, wijzig, log)
        if pauze.gepauzeerd():                           # Richard neemt over: de ronde opnieuw zodra hij hervat
            g = routines.geheugen(); g["training_poging"] = ""; routines.bewaar(g)
            return uit
        gewijzigd = [f"{n}: {'; '.join(r['gewijzigd'])}" for s in uit.values() for n, r in s.items() if r.get("gewijzigd")]
        open_ = afwijkingen(uit)
        zonder = [n for s in uit.values() for n, r in s.items() if r.get("geen_positie")]
        log(f"🎯 {d} training: {sum(map(len, uit.values()))} spelers ({', '.join(f'{k} {len(v)}' for k, v in uit.items())}), "
            f"{len(gewijzigd)} gewijzigd, {len(open_)} open, {len(zonder)} zonder wedstrijdpositie")
        for x in gewijzigd + [f"OPEN {x}" for x in open_]:
            log(f"🎯   {x}")
        if zonder:
            log(f"🎯   zonder wedstrijdpositie: {', '.join(zonder)}")
        vast = [n for s in uit.values() for n, r in s.items() if r.get("vast")]
        if vast:
            log(f"🎯   niet te wijzigen: {', '.join(vast)}")
        if all(uit.values()) and not open_:
            g = routines.geheugen(); g["training_ronde"] = d.isoformat(); routines.bewaar(g)
        return uit
    finally:
        if not pauze.gepauzeerd():
            routines._esc(mod); time.sleep(0.6)
            mod.klik("PORTAL"); time.sleep(2)
