"""Fase D (v1): zelf kopen volgens de clubkoers "Oranje-dynastie" (docs/AUTONOOM_PLAN.md §7).

Doelwitten uit de save (verborgen PA): Nederlanders van hoogstens 21 jaar met PA ≥ 165 die niet bij Ajax
spelen, gesorteerd op PA; Model Citizens en hoge Professionalism wegen mee. Alleen in een transferperiode,
hoogstens twee biedingen per periode, één bod per speler.

Biedroute in FM26 (verkend 20 okt): Search (bovenbalk) → naam typen → spelerknop in de resultaten →
profiel → Actions → Make An Offer → biedscherm (FM stelt een bedrag voor) → Make Offer → Exit Talks.
De club antwoordt via de inbox; daarna contractgesprek met de speler (contract.py).
"""
import datetime
import json
import pathlib
import re
import time

from autofm.mod.client import FM, Mod, fm_voor, schoon

GEHEUGEN = pathlib.Path(__file__).resolve().parents[2] / "logs" / "mod_transfers.json"
from autofm.mod import club as _club
AJAX = {_club.AJAX} | _club.JEUGD
ZOEKRAND = (218, 113, 254)           # FM27: kleur van het zoekvak op (960, 115)
VROUWEN = range(44000, 46000)        # FM27-clubindexen van vrouwenteams (fm27_toplijsten.py)
MAX_PER_RAAM = 6                      # Richard 27 okt: hij koopt per transferperiode meer dan 1-2 spelers
MAX_TOTAAL_DEEL = 0.6                 # incl. termijnen/bonussen, als deel van het transferbudget
MAX_BOD_DEEL = 0.35                  # hoogstens dit deel van het beschikbare transferbudget per speler
GELD = re.compile(r"€\s?([\d.,]+)\s?([KM]?)")


def geld(t: str) -> float | None:
    m = GELD.search(t or "")
    if not m:
        return None
    from autofm.mod.client import FM
    if FM != "26":
        v = float(m.group(1).replace(",", ""))         # FM27: Engelse notatie (€20.5M, €1,250K); 1 nov 2026: €5.5M werd 55M
    else:
        v = float(m.group(1).replace(".", "").replace(",", ".")) if m.group(2) else float(m.group(1).replace(".", "").replace(",", ""))
    return v * {"K": 1e3, "M": 1e6}.get(m.group(2), 1)


def geheugen() -> dict:
    try:
        return json.loads(GEHEUGEN.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"biedingen": {}}


def bewaar(g: dict):
    GEHEUGEN.parent.mkdir(exist_ok=True)
    GEHEUGEN.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")


def raam_id(d: datetime.date) -> str:
    return f"{d.year}-{'winter' if d.month <= 2 else 'zomer'}"


def doelwitten(save_pad: str, nu: datetime.date, n: int = 8) -> list[dict]:
    """Nederlandse talenten buiten Ajax, beste eerst (PA, dan persoonlijkheid)."""
    from autofm.mod.clubmodel import uit_save
    spelers = uit_save(save_pad, teams=set(range(65536)), nu=nu)
    uit = [s for s in spelers if s.get("nationaliteit_code") == 158 and s["clubindex"] not in AJAX
           and s.get("leeftijd") is not None and s["leeftijd"] <= 21 and s["pa"] >= 165]
    def score(s):
        v = s.get("verborgen", {})
        return s["pa"] + 3 * (s.get("persoonlijkheid_afgeleid") == "Model Citizen") + (v.get("Professionalism", 10) - 10) / 2
    return sorted(uit, key=score, reverse=True)[:n]


def _kaal(tekst: str) -> str:
    import unicodedata
    # pyautogui typt geen letters met accenten (César werd "Csar"): zonder accenten typen, FM zoekt daar ook op
    kaal = "".join(c for c in unicodedata.normalize("NFKD", tekst) if not unicodedata.combining(c))
    # letters zonder ontleding (Ayyıldız, Ødegaard, Łukasz, Đuričić): zelf vervangen, anders typt pyautogui niets
    return kaal.translate(str.maketrans({"ı": "i", "ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D",
                                         "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "þ": "th", "ð": "d"}))


def _typ(tekst: str) -> bool:
    import pyautogui
    if not fm_voor():
        return False                                     # nooit typen in een ander programma
    kaal = _kaal(tekst)
    # oude zoektekst weg: ctrl+a pakte niet altijd (30 okt: "Luca NLausca Nas"), dus naar het eind en wissen
    pyautogui.hotkey("ctrl", "a"); time.sleep(0.2)
    pyautogui.press("end"); pyautogui.press("backspace", presses=45, interval=0.01); time.sleep(0.2)
    pyautogui.write(kaal, interval=0.05)
    return True


def _zoekvak_open() -> bool:
    """FM27: de mod ziet het lege zoekvak niet, de roze rand (1920x1080) wel."""
    import pyautogui
    return pyautogui.pixel(960, 115) == ZOEKRAND


def _zoekvak_dicht():
    """FM27: Escape wist alleen de zoekterm; het vak blijft open en houdt geen toetsenbordfocus (3 nov 2026)."""
    import pyautogui
    if fm_voor() and _zoekvak_open():
        pyautogui.click(1000, 106)                       # lege plek rechts van het kruimelpad
        time.sleep(1)


def _typ_zoekterm(mod: Mod, term: str) -> bool:
    """FM27: zonder focus op het zoekvak werkt een spatie als 'Continue' (de dag sprong door in een praise-ronde).
    Dus eerst het eerste woord; de spatie pas als er resultaten staan."""
    import pyautogui
    if not (fm_voor() and _zoekvak_open()):
        return False
    eerste, _, rest = term.partition(" ")
    if not _typ(eerste):
        return False
    if not rest:
        return True
    for _ in range(6):
        time.sleep(1)
        if "Entities" in [schoon(x["t"]) for x in mod._vraag("/tekst2") if x["boven"] > 2]:
            if not fm_voor():
                return False
            pyautogui.write(_kaal(" " + rest), interval=0.05)
            return True
    return False


def profiel_openen(mod: Mod, naam: str, volledig: str | None = None) -> bool:
    """Via de zoekbalk naar het profiel van 'naam' (bij mislukken één keer opnieuw). 'volledig' = voor- en
    achternaam uit de save: voor roepnamen (Raúl, Figo) vindt zoeken op de roepnaam de speler vaak niet."""
    for poging in range(2):
        # tweede poging: eerste twee woorden van de volledige naam ("Raul Gonzalez" vindt "Raúl", Real Madrid)
        zoek = " ".join(volledig.split()[:2]) if (poging == 1 and volledig and volledig != naam) else None
        if _profiel_openen(mod, naam, zoek):
            return True
        if FM != "26":
            _zoekvak_dicht()
        elif fm_voor():
            import pyautogui
            pyautogui.press("esc")                       # zoekvenster dicht
        time.sleep(1.5)
    return False


def _profiel_openen(mod: Mod, naam: str, zoek: str | None = None) -> bool:
    vt = mod.voorste_laag()[1]
    if len(vt) > 1 and vt[1].startswith("See All Results"):
        # zoekvenster staat nog open met de vorige zoekterm: op die term (het invoerveld) klikken, anders
        # komt de nieuwe tekst nergens terecht (22 okt: tweede en volgende zoekopdrachten deden niets)
        ok = mod.klik_muis(vt[0])
    else:
        if FM != "26":
            _zoekvak_dicht()                             # een achtergebleven vak heeft geen focus meer
        ok = mod.klik_muis("Search")
    if not ok:
        return False
    time.sleep(1.5)
    if not (_typ(zoek or naam) if FM == "26" else _typ_zoekterm(mod, zoek or naam)):
        return False
    from autofm.mod.client import schoon
    achter = (zoek or naam).split()[-1]
    for _ in range(8):                                   # wachten tot de resultaten bij DEZE zoekterm horen
        time.sleep(1)
        res = [schoon(x["t"]) for x in mod._vraag("/tekst2") if x["boven"] > 2]
        if "Entities" in res and any(achter in t for t in res[res.index("Entities"):]):
            break
    r = mod.klik(naam)                                   # de spelerknop in de resultaten (laag boven het scherm)
    if not r.get("ok"):
        # roepnaam in FM wijkt af (Boudewijn → "Bolo" Zenden): resultaat met dezelfde achternaam
        achter = naam.split()[-1]
        from autofm.mod.client import schoon
        kn = [schoon(b["t"]) for b in mod._vraag("/knoppen2") if b["boven"] > 2]
        alt = next((k for k in kn if k.split() and k.split()[-1] == achter and k != naam), None)
        if alt:
            r = mod.klik(alt); naam = alt
    time.sleep(3)
    t = mod.voorste_laag()[1]
    if bool(r.get("ok")) and "Player Report" in t and naam in t:
        return True
    # FM27: profiel heeft geen 'Player Report' meer; kop = 'A. Ouazane', daaronder Overview/Personal/Contract
    alles = mod.tekst()[:40]
    kort = f"{naam.split()[0][0]}. {naam.split()[-1]}" if len(naam.split()) > 1 else naam
    return bool(r.get("ok")) and (("Personal" in alles and "Contract" in alles and (kort in alles or naam in alles))
                                  or mod.voorste_laag()[1][:1] == [naam])     # 'M. van der Lans' staat er anders


def bied(mod: Mod, naam: str, budget: float, log=print) -> str:
    """Bod op 'naam' tegen het door FM voorgestelde bedrag, als dat binnen het maximum valt."""
    from autofm.mod import routines
    if not profiel_openen(mod, naam):
        return "profiel niet gevonden"
    if not mod.klik_muis("Actions"):
        return "Actions niet gevonden"
    time.sleep(1.5)
    menu = routines._menu(mod)
    if not menu or menu[0] != naam or "Make An Offer" not in menu:
        routines._esc(mod)
        return "geen 'Make An Offer' (al bezig of niet te koop?)"
    mod.klik_muis("Make An Offer", haaks=True); time.sleep(3.5)
    vk, vt = mod.voorste_laag()
    if "Make Offer" not in vk:
        return "biedscherm niet herkend"
    fee = geld(vt[vt.index("Fee") + 1]) if "Fee" in vt else None
    for i in range(len(vt) - 2):                         # het echte budget staat op het biedscherm zelf
        if vt[i] == "Transfer" and vt[i + 1] == "Available" and geld(vt[i + 2]):
            budget = geld(vt[i + 2]); break
    if "Suggest Terms" in vk:
        uitgesloten = doorverkoop_uitsluiten(mod)
        # de verkopende club zijn eisen laten noemen (22 okt: FM's voorstel was bij talenten de lage marktwaarde,
        # €0,1-0,3M, en werd direct afgewezen); binnen de grenzen → 'Accept Demands' (= bod met die voorwaarden)
        for _ in range(3):
            # 28 okt: de eerste klik kwam soms niet aan (assistent-advies in beeld): kosten bleven €0
            if _ == 0:
                mod.klik_zeker("Suggest Terms")
            else:
                mod.klik_muis("Suggest Terms")                # echte muisklik als de knop niet reageert
            time.sleep(3.5)
            vk, vt = mod.voorste_laag()
            kost = next((geld(vt[i + 1]) for i in range(len(vt) - 1)
                         if vt[i].startswith("Current Transfer Budget Cost")), None)
            if kost or "Suggest Terms" not in vk:
                break
        nu_ = next((geld(vt[i + 1]) for i in range(len(vt) - 1) if vt[i].startswith("Current Transfer Budget Cost")), None)
        tot = next((geld(vt[i + 1]) for i in range(len(vt) - 1) if vt[i].startswith("Future & Potential Total")), None)
        knop = "Accept Demands" if "Accept Demands" in vk else "Make Offer" if "Make Offer" in vk else None
        # geen 'Accept Demands' = de club vraagt niets extra's (Bejarano €750K): dan gewoon 'Make Offer'
        if knop and nu_ and nu_ <= MAX_BOD_DEEL * budget and (tot or nu_) <= MAX_TOTAAL_DEEL * budget:
            mod.klik_zeker(knop); time.sleep(3)
            vk, vt = mod.voorste_laag()
            ok = any("An offer has been made" in t for t in vt)
            if "Exit Talks" in vk:
                mod.klik_zeker("Exit Talks"); time.sleep(2)
            return (f"bod uitgebracht (eisen club): €{nu_ / 1e6:.1f}M nu, €{(tot or nu_) / 1e6:.1f}M totaal"
                    + (" (doorverkoop uitgesloten)" if uitgesloten else "") if ok else "bod niet bevestigd")
        for k in ("Exit Talks", "Withdraw Offer"):
            if k in vk:
                mod.klik_zeker(k); time.sleep(2); break
        if not nu_:
            # eisen niet gelezen (28 okt: Van Bronckhorst '€0,0M'): scherm bewaren om het label te ijken
            with (GEHEUGEN.parent / "eisenscherm.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps({"naam": naam, "knoppen": vk, "tekst": vt}, ensure_ascii=False) + "\n")
            return "eisen van de club niet gelezen (scherm in logs/eisenscherm.jsonl)"
        return f"te duur: club vraagt €{(nu_ or 0) / 1e6:.1f}M nu / €{(tot or 0) / 1e6:.1f}M totaal"
    if fee is None or fee > MAX_BOD_DEEL * budget:
        if "Exit Talks" in vk:
            mod.klik_zeker("Exit Talks")
        return f"te duur (FM stelt {fee} voor, max {MAX_BOD_DEEL * budget:.0f})"
    mod.klik_zeker("Make Offer"); time.sleep(3)
    vk, vt = mod.voorste_laag()
    ok = any("An offer has been made" in t for t in vt)
    if "Exit Talks" in vk:
        mod.klik_zeker("Exit Talks"); time.sleep(2)
    return f"bod uitgebracht: €{fee / 1e6:.1f}M" if ok else "bod niet bevestigd"


def bied27(mod: Mod, naam: str, max_nu: float | None = None, max_totaal: float | None = None, log=print,
           naar_max: bool = False, delen: tuple[float, float] | None = None) -> str:
    """FM27 (verkend 1 nov 2026 op Arena): profiel → Actions → Make An Offer → 'Use <assistent>' Suggestion'
    (openingsbod van de assistent, deels in termijnen) → Make Offer → 'An offer has been made' → Exit Talks.
    Grenzen standaard als deel van het transferbudget op het biedscherm (MAX_BOD_DEEL/MAX_TOTAAL_DEEL)."""
    from autofm.mod import routines
    if not profiel_openen(mod, naam):
        return "profiel niet gevonden"
    if not mod.klik_muis("Actions"):
        return "Actions niet gevonden"
    time.sleep(1.5)
    menu = routines._menu(mod)
    if "Make An Offer" not in menu:
        routines._esc(mod)
        return f"geen 'Make An Offer' ({', '.join(menu[1:6])})"
    mod.klik_muis("Make An Offer", haaks=True); time.sleep(4)
    vk, vt = mod.voorste_laag()
    if "Make Offer" not in vk:
        return "biedscherm niet herkend"
    advies = next((k for k in vk if k.startswith("Use ") and k.endswith("Suggestion")), None)
    if advies:
        mod.klik_zeker(advies); time.sleep(3)
        vk, vt = mod.voorste_laag()
    if naar_max:
        # tweede poging na een afwijzing (Ateya, Schütze): het directe bedrag ophogen tot het maximum van de assistent
        # ("... but don't go above €12M"); '+' op de Fee-regel = €0,25M
        grens = next((geld(t.split("go above", 1)[1]) for t in vt if "go above" in t), None)
        for _ in range(60):
            tot_ = next((geld(vt[i + 1]) for i in range(len(vt) - 1) if vt[i].startswith("Future & Potential Total")), None)
            if not grens or not tot_ or tot_ + 250_000 > grens:
                break
            mod.klik("+", rij="Fee"); time.sleep(0.5)
            vk, vt = mod.voorste_laag()
    # Richard 1 nov 2026: 'Suggest' doen tot ze akkoord zijn → de club zijn eisen laten noemen (Ateya: het
    # assistentbod werd afgewezen); daarna 'Accept Demands' als dat binnen de grenzen valt
    for _ in range(3):
        if "Suggest Terms" not in vk:
            break
        mod.klik_muis("Suggest Terms"); time.sleep(3.5)
        vk, vt = mod.voorste_laag()
        if "Accept Demands" in vk:
            break

    def bedrag(label):
        return next((geld(vt[i + 1]) for i in range(len(vt) - 1) if vt[i].startswith(label)), None)
    nu_, tot = bedrag("Current Transfer Budget Cost"), bedrag("Future & Potential Total")
    budget = next((geld(vt[i + 2]) for i in range(len(vt) - 2)
                   if vt[i] == "Transfer" and vt[i + 1] == "Available" and geld(vt[i + 2])), None) or 0
    deel_nu, deel_tot = delen or (MAX_BOD_DEEL, MAX_TOTAAL_DEEL)    # delen: eigen grenzen (bv. een gewenste speler)
    max_nu = max_nu if max_nu is not None else deel_nu * budget
    max_totaal = max_totaal if max_totaal is not None else deel_tot * budget
    if not nu_ or nu_ > max_nu or (tot or nu_) > max_totaal:
        if "Exit Talks" in vk:
            mod.klik_zeker("Exit Talks"); time.sleep(2)
        return f"te duur: €{(nu_ or 0) / 1e6:.1f}M nu / €{(tot or 0) / 1e6:.1f}M totaal (budget €{budget / 1e6:.0f}M)"
    mod.klik_zeker("Accept Demands" if "Accept Demands" in vk else "Make Offer"); time.sleep(4)
    vk, vt = mod.voorste_laag()
    ok = any("An offer has been made" in t for t in vt)
    if "Exit Talks" in vk:
        mod.klik_zeker("Exit Talks"); time.sleep(2)
    g = geheugen(); g.setdefault("biedingen", {})[naam] = {"nu": nu_, "totaal": tot}; bewaar(g)
    return (f"bod uitgebracht: €{nu_ / 1e6:.1f}M nu, €{(tot or nu_) / 1e6:.1f}M totaal" if ok
            else f"bod niet bevestigd ({vt[:3]})")


DOORVERKOOP = ("Percentage Of Profit From Next Sale", "Percentage Of Next Sale")


def _element(mod: Mod, test) -> dict | None:
    """Element uit de boom van het biedscherm (laag 0:2) dat aan test(x) voldoet."""
    b = mod._vraag("/boom", t="0:2")
    return next((x for x in b if test(x)), None) if isinstance(b, list) else None


def _schaal(mod: Mod) -> float:
    """Factor paneelcoördinaten (boom) → clientpixels (/waar): via een tekst die in beide staat."""
    e = _element(mod, lambda x: x.get("t") == "Additional Clauses")
    w = mod._vraag("/waar", t="Additional Clauses")
    if e and w.get("ok") and e["x"] + e["w"] / 2:
        return w["x"] / (e["x"] + e["w"] / 2)
    return 1920 / 1798.22                                  # gemeten 22 okt


def doorverkoop_uitsluiten(mod: Mod) -> list[str]:
    """Richard (22 okt): vóór de onderhandeling doorverkoopclausules 'Remove & Exclude' — anders verdien je
    nooit aan doorverkoop; liever €1-2M meer transfersom. Op het biedscherm: Additional Clauses › Add ›
    clausule, dan het slotje van die regel › Remove & Exclude."""
    uit = []
    f = _schaal(mod)
    for clausule in DOORVERKOOP:
        add = _element(mod, lambda x: x.get("naam") == "clauses-add-dropdown")
        if not add:
            break
        mod.klik_xy(int((add["x"] + 30) * f), int((add["y"] + 10) * f)); time.sleep(1.3)
        if not mod.klik_muis(clausule):
            from autofm.mod import routines
            routines._esc(mod); continue
        time.sleep(1.8)
        regel = _element(mod, lambda x: x.get("naam") == "primary-text" and x.get("t") == clausule)
        slot = regel and _element(mod, lambda x: x.get("naam") == "lock-button-remapper"
                                  and abs(x["y"] - regel["y"]) <= 12)
        if not slot:
            continue
        mod.klik_xy(int((slot["x"] + 21) * f), int((slot["y"] + 16) * f)); time.sleep(1.3)
        if mod.klik_muis("Remove & Exclude"):
            uit.append(clausule); time.sleep(1.5)
    return uit


def transferbudget(mod: Mod) -> float:
    """Beschikbaar transferbudget (Recruitment-overzicht / biedscherm: 'Transfer', 'Available', '€40,11M')."""
    t = mod.tekst()
    for i in range(len(t) - 2):
        if t[i] == "Transfer" and t[i + 1] == "Available":
            return geld(t[i + 2]) or 0
    return 0


def ronde(mod: Mod, save_pad: str, d: datetime.date, log=print) -> list[tuple[str, str]]:
    """Eén koopronde: tot MAX_PER_RAAM nieuwe biedingen in deze transferperiode."""
    g = geheugen()
    raam = raam_id(d)
    # alleen echte biedingen tellen (29 okt: 'te duur'-pogingen telden mee; de bot stopte met €14M over)
    al = [n for n, b in g["biedingen"].items() if b.get("raam") == raam
          and str(b.get("uitkomst", "")).startswith("bod uitgebracht")]
    if len(al) >= MAX_PER_RAAM:
        return []
    mod.klik("Recruitment"); time.sleep(2.5)
    budget = transferbudget(mod) or 20e6
    uit = []
    for s in doelwitten(save_pad, d):
        if len(al) >= MAX_PER_RAAM:
            break
        if s["naam"] in g["biedingen"]:
            continue
        r = bied(mod, s["naam"], budget, log)
        if "niet gelezen" not in r:                        # leesfout: volgende ronde opnieuw proberen
            g["biedingen"][s["naam"]] = {"raam": raam, "datum": d.isoformat(), "uitkomst": r, "pa": s["pa"]}
            bewaar(g)
        uit.append((s["naam"], r, s))
        log(f"💶 {s['naam']} (PA {s['pa']}, {s['leeftijd']} jr): {r}")
        if r.startswith("bod uitgebracht"):
            al.append(s["naam"])
    mod.klik("Portal"); time.sleep(2)
    return uit


# ---- proactief werven (Richard 20 okt) -----------------------------------------------------------
# - doelwitten: hoge PA én goede persoonlijkheid (Professionalism, Determination, Model Citizen), voorkeur
#   voor Nederlanders; clubloze spelers (Bergkamp, Juninho) zijn ideaal: geen transfersom;
# - interesse ALTIJD bij de zaakwaarnemer navragen (het interessescherm loopt vaak achter);
# - bieden en contracten aanbieden mag ook buiten de transferperiode (het contract gaat dan in het raam in).

GEEN_CLUB = 65535
MAX_LOON = 25_000                      # hoogste weekloon dat we accepteren bij de eisen van de zaakwaarnemer
LOON = re.compile(r"wage of between (€[\d.,]+[KM]?) per week and (€[\d.,]+[KM]?) per week")


def kandidaten(save_pad: str, nu: datetime.date, n: int = 40, min_pa: float = 0) -> list[dict]:
    """min_pa: ondergrens uit de meting van het eerste team (een aankoop moet de selectie beter maken)."""
    from autofm.mod.benchmark import lees_acties
    from autofm.mod.clubmodel import uit_save
    a = lees_acties()
    nodig = a.get("werving_posities") or {}
    versterking = a.get("versterking") or {}
    uit = []
    for s in uit_save(save_pad, teams=set(range(65535 + 1)), nu=nu):
        lft, v = s.get("leeftijd"), s.get("verborgen", {})
        if lft is None or s["clubindex"] in AJAX or not (1 <= v.get("Professionalism", 0) <= 20):
            continue
        if s["clubindex"] in VROUWEN:                     # FM27: vrouwenclubs (Orschmann, Ndlovu stonden in de lijst)
            continue
        prof, det = v["Professionalism"], s["attributen"]["Determination"]
        mc = s.get("persoonlijkheid_afgeleid") == "Model Citizen"
        nl = s.get("nationaliteit_code") == 158
        vrij = s["clubindex"] == GEEN_CLUB
        grens = max(min_pa, 170)
        beter = [slot for slot, v in versterking.items()
                 if max((s.get("posities") or {}).get(c, 0) for c in v["codes"]) >= 15 and s["ca"] >= v["ca"] + 3]
        if beter and lft <= 27 and s["pa"] >= 175 and prof >= 12 and det >= 12:
            pass                                          # Richard 27 okt: meteen beter dan de zwakste basisspeler
        elif vrij and 18 <= lft <= 30 and (s["ca"] >= 150 or s["pa"] >= 170) and (prof >= 14 or mc):
            pass                                          # clubloos: geen transfersom
        elif nl and lft <= 23 and s["pa"] >= max(min_pa - 5, 160) and prof >= 12:
            pass                                          # Nederlander (Oranje-dynastie)
        elif lft <= 23 and s["pa"] >= grens and (prof >= 14 or mc) and det >= 13:
            pass                                          # jong toptalent met goede persoonlijkheid
        elif lft <= 21 and s["pa"] >= max(min_pa - 3, 175) and prof >= 12 and det >= 12:
            pass                                          # Richard 22 okt: jong, hoogste PA, redelijk karakter
        else:
            continue
        s["score"] = s["pa"] + (prof - 12) + (det - 12) / 2 + 5 * nl + 4 * mc + 6 * vrij
        # benchmark-actie: zwakste/ontbrekende posities eerst (natuurlijk op die positie: beheersing ≥ 15)
        if any(max((s.get("posities") or {}).get(c, 0) for c in codes) >= 15 for codes in nodig.values()):
            s["score"] += 8; s["voor_positie"] = True
        if beter:
            s["score"] += 15; s["versterking"] = beter
        uit.append(s)
    return sorted(uit, key=lambda s: -s["score"])[:n]


def max_loon(pa: int) -> int:
    """Hoogste weekloon dat we accepteren: binnen de Ajax-structuur (De Boer €38,5K, Rijkaard €29,5K)."""
    return 35_000 if pa >= 182 else MAX_LOON


def vraag_zaakwaarnemer(mod: Mod, naam: str, pa: int = 0, volledig: str | None = None) -> tuple[bool | None, str]:
    """'Ask Agent About Availability' → 'very keen' → eisen lezen. True = bereid en loon binnen MAX_LOON
    (akkoord gegeven), False = niet bereid of te duur, None = optie niet beschikbaar."""
    from autofm.mod import routines
    if not profiel_openen(mod, naam, volledig) or not mod.klik_muis("Actions"):
        return None, "profiel/Actions niet gevonden"
    time.sleep(1.5)
    menu = routines._menu(mod)
    if not menu or menu[0] != naam or "Ask Agent About Availability" not in menu:
        routines._esc(mod)
        return None, "geen 'Ask Agent About Availability'"
    mod.klik_muis("Ask Agent About Availability", haaks=True); time.sleep(3)
    vk = mod.voorste_laag()[0]
    keen = next((k for k in vk if "very keen on signing" in k.lower()), None)
    if not keen:
        if "End Chat" in vk:
            mod.klik_zeker("End Chat")
        return False, "zaakwaarnemer: geen gesprek mogelijk"
    mod.klik_zeker(keen); time.sleep(3)
    vk, vt = mod.voorste_laag()
    tekst = " ".join(vt)
    m = LOON.search(tekst)
    hoog = geld(m.group(2)) if m else None
    belang = next((t for t in vt if "interested" in t.lower() and len(t) > 30), "")
    akkoord = next((k for k in vk if k.startswith("Thanks for the feedback. These demands")), None)
    bereid = bool(akkoord) and "not interested" not in belang.lower() and (hoog is None or hoog <= max_loon(pa))
    if bereid:
        mod.klik_zeker(akkoord); time.sleep(2.5)
    else:
        nee = next((k for k in vk if "do some thinking" in k or "need more time" in k), None)
        if nee:
            mod.klik_zeker(nee); time.sleep(2)
    if "End Chat" in mod.voorste_laag()[0]:
        mod.klik_zeker("End Chat"); time.sleep(2)
    return bereid, (belang[:120] + (f" | loon tot €{hoog:,.0f} p/w" if hoog else "")).strip()


def teken_transfervrij(mod: Mod, naam: str) -> str:
    from autofm.mod import routines
    from autofm.mod.contract import onderhandel, in_onderhandeling
    if not profiel_openen(mod, naam) or not mod.klik_muis("Actions"):
        return "profiel niet gevonden"
    time.sleep(1.5)
    menu = routines._menu(mod)
    if not menu or menu[0] != naam or "Approach To Sign" not in menu:
        routines._esc(mod)
        return "geen 'Approach To Sign'"
    mod.klik_muis("Approach To Sign", haaks=True); time.sleep(3.5)
    if "Finalise Promises" in mod.voorste_laag()[0]:
        routines.beloften_afronden(mod, naam)
    if "Negotiate Contract" in mod.voorste_laag()[0]:
        mod.klik_zeker("Negotiate Contract"); time.sleep(2.5)
    if not in_onderhandeling(mod):
        return "onderhandelscherm niet herkend"
    uit = onderhandel(mod, log=lambda *_: None, zakken=0); time.sleep(2)     # de vraag bieden: race winnen
    vt = mod.voorste_laag()[1]
    loon = next((t for t in vt if t.endswith("p/w")), "")
    looptijd = next((t for t in vt if "years (" in t or "year (" in t), "")
    if "Exit Talks" in mod.voorste_laag()[0]:
        mod.klik_zeker("Exit Talks"); time.sleep(2)
    return f"contract aangeboden ({uit}): {looptijd} {loon}".strip()


def werf_ronde(mod: Mod, save_pad: str, d: datetime.date, log=print, max_succes: int = 2) -> list[tuple[str, str, dict]]:
    """Maandelijks: kandidaten langs; eerst de zaakwaarnemer, dan contract (transfervrij) of bod."""
    g = geheugen(); geprobeerd = g.setdefault("werving", {})
    mod.klik("Recruitment"); time.sleep(2.5)
    budget = transferbudget(mod) or 20e6
    uit, succes, mislukt = [], 0, 0
    from autofm.mod.routines import selectie_meting
    meting = selectie_meting(save_pad, d)
    for s in kandidaten(save_pad, d, min_pa=meting.get("pa", 0)):
        if succes >= max_succes:
            break
        vorig = geprobeerd.get(s["naam"])
        if vorig and (d - datetime.date.fromisoformat(vorig["datum"])).days < 90:
            continue
        bereid, info = vraag_zaakwaarnemer(mod, s["naam"], s["pa"], s.get("volledig"))
        if bereid is None and "profiel" in info:
            # zoeken/profiel lukte niet (meestal: FM staat niet vooraan, dan typt de bot niets) → geen poging
            # vastleggen; na 3 keer de ronde afbreken en een andere dag opnieuw (Richard werkt op de pc, 22 okt)
            mislukt += 1
            log(f"🔎 {s['naam']}: profiel niet te openen ({mislukt}×)")
            if mislukt >= 3:
                from autofm.mod import routines
                rg = routines.geheugen(); rg.pop("werf_maand", None); routines.bewaar(rg)
                log("🔎 werving afgebroken: zoeken lukt niet (FM niet vooraan?) — volgende rustige dag opnieuw")
                break
            continue
        mislukt = 0
        if bereid is None:
            r = f"overgeslagen: {info}"
        elif not bereid:
            r = f"niet bereid/te duur: {info}"
        elif s["clubindex"] == GEEN_CLUB:
            r = teken_transfervrij(mod, s["naam"]); succes += 1
        else:
            r = bied(mod, s["naam"], budget, log); succes += r.startswith("bod uitgebracht")
        geprobeerd[s["naam"]] = {"datum": d.isoformat(), "uitkomst": r}; bewaar(g)
        uit.append((s["naam"], r, s))
        log(f"🔎 {s['naam']} ({s['leeftijd']} jr, PA {s['pa']}): {r}")
    mod.klik("Portal"); time.sleep(2)
    return uit


def verkoop_ronde(mod: Mod, d: datetime.date, log=print) -> list[tuple[str, str]]:
    """Spelers op de verkooplijst (routines.geheugen()['verkopen']) die 14 dagen geen actie hadden: zaakwaarnemer
    naar marktinteresse vragen ("we're looking to sell") en de geïnteresseerde club uitnodigen een bod te doen."""
    from autofm.mod import routines
    g = routines.geheugen(); uit = []
    for naam, v in g.get("verkopen", {}).items():
        laatst = v.get("actie") or v.get("sinds")
        if laatst and (d - datetime.date.fromisoformat(laatst)).days < 14:
            continue
        v["actie"] = d.isoformat(); routines.bewaar(g)
        if not profiel_openen(mod, naam) or not mod.klik_muis("Actions"):
            uit.append((naam, "profiel niet gevonden")); continue
        time.sleep(1.5)
        if (routines._menu(mod) or [""])[0] != naam:
            routines._esc(mod); uit.append((naam, "menu klopte niet")); continue
        mod.klik_muis("Transfer", haaks=True); time.sleep(1.3)
        if "Ask Agent About Market Interest" not in routines._menu(mod):
            routines._esc(mod); uit.append((naam, "geen 'Ask Agent About Market Interest'")); continue
        mod.klik_muis("Ask Agent About Market Interest", haaks=True); time.sleep(3)
        vk = mod.voorste_laag()[0]
        keen = next((k for k in vk if k.startswith("We're looking to sell")), None)
        if keen:
            mod.klik_zeker(keen); time.sleep(3)
        vk, vt = mod.voorste_laag()
        uitnodigen = next((k for k in vk if k.startswith("I'd like to invite")), None)
        verwacht = next((t for t in vt if "offers worth around" in t), "")
        if uitnodigen:
            mod.klik_zeker(uitnodigen); time.sleep(2.5)
            r = f"club uitgenodigd: {uitnodigen[len('I' + chr(39) + 'd like to invite '):].split(' to propose')[0]}; {verwacht[-60:]}"
        else:
            r = "geen geïnteresseerde club genoemd"
        if "End Chat" in mod.voorste_laag()[0]:
            mod.klik_zeker("End Chat"); time.sleep(1.5)
        uit.append((naam, r)); log(f"💶 verkoop {naam}: {r}")
    if uit:
        mod.klik("Portal"); time.sleep(2)
    return uit
