"""Fase A van docs/AUTONOOM_PLAN.md: het clubmodel — alle spelers van de club in één JSON.

Hybride: wat FM laat zien (persoonlijkheid, contract, salaris, waarde, interlands, attributen,
tevredenheid, vorm, trainingsrating) uit de spelersprofielen via de mod; wat FM verbergt (CA/PA) uit de
save. Profielen lezen = alleen navigeren, er wordt niets gewijzigd.

    python -m autofm.mod.clubmodel --sleutel 02da62d8 [--save "<naam>"] [--teams "First Team,B Team,Under 19s"]
→ data/clubmodel/<speldatum>.json en data/clubmodel/laatste.json
"""
import argparse
import datetime
import json
import pathlib
import re
import time

from autofm.mod.client import Mod, schoon, speeldatum

UIT = pathlib.Path(__file__).resolve().parents[2] / "data" / "clubmodel"
TEAMS = ("First Team", "B Team", "Under 19s")
STATUSSEN = {"Star Player", "Important Player", "Regular Starter", "Squad Player", "Fringe Player", "Backup",
             "Emergency Backup", "Hot Prospect", "Breakthrough Prospect", "Future Prospect", "Youngster",
             "Decent Young Player", "Not Needed", "Surplus to Requirements", "First Team", "Rotation"}
GEEN_NAAM = {"In Possession", "Out of Possession"}          # tactiekbord boven de tabel
POSITIE = re.compile(r"^(GK|SW|D|DM|M|AM|ST|WB)\b")
LEEFTIJD = re.compile(r"^(\d+) years old \((\d{4}-\d{1,2}-\d{1,2})\)$")
CAPS = re.compile(r"^(\d+) caps? / (\d+) goals?$")
DATUM = re.compile(r"^\d{4}-\d{1,2}-\d{1,2}$")
ATTRIBUTEN = {
    "technisch": ["Corners", "Crossing", "Dribbling", "Finishing", "First Touch", "Free Kick Taking", "Heading",
                  "Long Shots", "Long Throws", "Marking", "Passing", "Penalty Taking", "Tackling", "Technique"],
    "mentaal": ["Aggression", "Anticipation", "Bravery", "Composure", "Concentration", "Decisions", "Determination",
                "Flair", "Leadership", "Off The Ball", "Positioning", "Teamwork", "Vision", "Work Rate"],
    "fysiek": ["Acceleration", "Agility", "Balance", "Jumping Reach", "Natural Fitness", "Pace", "Stamina", "Strength"],
    "keeper": ["Aerial Reach", "Command Of Area", "Communication", "Eccentricity", "Handling", "Kicking",
               "One On Ones", "Reflexes", "Rushing Out (Tendency)", "Punching (Tendency)", "Throwing"],
}
LABELS = {"Personality": "persoonlijkheid", "Happiness": "tevredenheid", "Positives": "positief",
          "Negatives": "negatief", "Fitness": "fitheid", "Form": "vorm", "Training Rating": "trainingsrating",
          "Height": "lengte", "Reputation": "reputatie", "Left Foot": "linkervoet", "Right Foot": "rechtervoet",
          "Positions": "posities"}


def _laag2(mod: Mod) -> list[str]:
    t = mod._vraag("/tekst2")
    return [schoon(x["t"]) for x in t if x["boven"] == 2] if isinstance(t, list) else []


def _namen_zichtbaar(mod: Mod) -> list[str]:
    """Spelersnamen in de selectietabel: een knop gevolgd door een positie ('D (C)', 'AM (L), ST (C)')."""
    kn = mod._vraag("/knoppen2")
    knoppen = {schoon(b["t"]) for b in kn if b["boven"] == 2} if isinstance(kn, list) else set()
    t = _laag2(mod)
    return [t[i] for i in range(len(t) - 1) if t[i] in knoppen and POSITIE.match(t[i + 1])
            and not POSITIE.match(t[i]) and t[i] not in GEEN_NAAM]


def namen(mod: Mod, team: str) -> list[str]:
    """Alle spelers van een team (Squad › First Team/B Team/Under 19s); de tabel toont maar een deel, dus scrollen."""
    import pyautogui
    mod.klik("Squad"); time.sleep(2.5)
    if not mod.klik(team).get("ok"):
        return []
    time.sleep(3)
    gezien = list(dict.fromkeys(_namen_zichtbaar(mod)))
    if not gezien:
        return []
    w = mod._vraag("/waar", t=gezien[0])
    if w.get("ok"):
        mod.klik_xy(w["x"] + 400, min(w["y"] + 250, w["hoog"] - 150), alleen_bewegen=True)
    leeg = 0
    for _ in range(40):
        pyautogui.scroll(-400); time.sleep(0.8)
        nieuw = [n for n in _namen_zichtbaar(mod) if n not in gezien]
        leeg = 0 if nieuw else leeg + 1
        if leeg >= 3:                               # drie keer niets nieuws: onderaan
            break
        gezien += nieuw
    return gezien


def teams(mod: Mod) -> list[str]:
    """De teams in het Squad-menu (First Team, Reserves of B Team, Under 19s …): tussen Overview en Training."""
    mod.klik("Squad"); time.sleep(2.5)
    k = mod.knoppen()
    if "Overview" in k and "Training" in k:
        i, j = k.index("Overview"), k.index("Training")
        if i < j:
            return [t for t in k[i + 1:j] if not t.isdigit()]
    return list(TEAMS)


def lees_profiel(t: list[str], naam: str) -> dict:
    """Profielteksten (Player Report) → velden. Robuust op labels en patronen, niet op vaste posities."""
    p = {"naam": naam}
    for i, x in enumerate(t):
        if (m := LEEFTIJD.match(x)) and "leeftijd" not in p:
            p["leeftijd"], p["geboren"] = int(m.group(1)), m.group(2)
            if i >= 1 and re.fullmatch(r"[A-Z]{3}", t[i - 1]):
                p["nationaliteit"] = t[i - 1]
            if i + 1 < len(t):
                p["club"] = t[i + 1]
            # selectiestatus; bij een verhuurde speler staat eerst de club waar hij speelt
            for k in range(i + 2, min(i + 5, len(t))):
                if t[k] in STATUSSEN:
                    p["status"] = t[k]
                    break
                p.setdefault("verhuurd_aan", t[k])
        elif (m := CAPS.match(x)) and "interlands" not in p:
            p["interlands"], p["interlandgoals"] = int(m.group(1)), int(m.group(2))
            p["landenploeg"] = t[i - 1]
        elif x.endswith("p/w") and "salaris" not in p:
            p["salaris"] = x
            if i >= 1 and x != t[i - 1] and t[i - 1].startswith("€"):
                p["waarde"] = t[i - 1]
            if i + 1 < len(t) and DATUM.match(t[i + 1]):
                p["contract_tot"] = t[i + 1]
        elif x in LABELS and i + 1 < len(t) and LABELS[x] not in p:
            p[LABELS[x]] = t[i + 1]
    p.setdefault("interlands", 0)
    attr = {}
    for groep, namen_ in ATTRIBUTEN.items():
        for a in namen_:
            if a in t:
                i = t.index(a)
                if i + 1 < len(t) and t[i + 1].isdigit():
                    attr[a] = int(t[i + 1])
    p["attributen"] = attr
    for k in ("trainingsrating", "vorm"):
        if k in p:
            try:
                p[k] = float(p[k].replace(",", "."))
            except ValueError:
                pass
    for k in ("positief", "negatief"):
        if str(p.get(k, "")).isdigit():
            p[k] = int(p[k])
    return p


def profiel(mod: Mod, naam: str) -> dict | None:
    if not mod.klik(naam).get("ok"):
        return None
    time.sleep(2.8)
    t = _laag2(mod)
    if naam not in t[:8]:
        time.sleep(2); t = _laag2(mod)
    p = lees_profiel(t, naam) if naam in t else None
    mod.klik("#BackButton"); time.sleep(2)
    return p


def ca_pa(save: str) -> dict[str, tuple[int, int]]:
    """{volledige naam: (CA, PA)} uit de save (verborgen in FM)."""
    import bisect
    import sys
    sys.path.insert(0, r"D:\FootballManager\tools")
    import fm_extract as fx
    db = fx.read_game_db(save)
    persons, players, _ = fx.extract(db)
    starts = [r[3] for r in persons]
    uit = {}
    for p, ca, pa, _ in players:
        k = bisect.bisect_left(starts, p)
        if k < len(persons):
            uit.setdefault(f"{persons[k][0]} {persons[k][1]}", (ca, pa))
            if persons[k][6]:                                   # roepnaam (Ronaldo, Cafú)
                uit.setdefault(persons[k][6], (ca, pa))
    return uit


def bouw(mod: Mod, save: str | None, teamlijst=None, log=print) -> dict:
    d = speeldatum(mod.staat())
    spelers, per_team = [], {}
    for team in teamlijst or teams(mod):
        per_team[team] = namen(mod, team)
        log(f"{team}: {len(per_team[team])} spelers")
    gedaan = set()
    for team, lijst in per_team.items():
        for naam in lijst:
            if naam in gedaan:
                continue
            gedaan.add(naam)
            # na 'Back' staat de tabel weer bovenaan: speler eerst in beeld scrollen
            mod.klik("Squad"); time.sleep(2); mod.klik(team); time.sleep(2.5)
            _in_beeld(mod, naam)
            p = profiel(mod, naam)
            if p:
                p["team"] = team
                spelers.append(p)
                log(f"  {naam}: {p.get('persoonlijkheid')}, {p.get('salaris')}, tot {p.get('contract_tot')}")
            else:
                log(f"  {naam}: profiel niet gelezen")
    if save:
        cp = ca_pa(save)
        for p in spelers:
            if p["naam"] in cp:
                p["ca"], p["pa"] = cp[p["naam"]]
    model = {"speldatum": d.isoformat() if d else "", "gelezen": datetime.datetime.now().isoformat(timespec="seconds"),
             "save": save or "", "spelers": spelers}
    UIT.mkdir(parents=True, exist_ok=True)
    tekst = json.dumps(model, ensure_ascii=False, indent=1)
    (UIT / f"{model['speldatum'] or 'onbekend'}.json").write_text(tekst, encoding="utf-8")
    (UIT / "laatste.json").write_text(tekst, encoding="utf-8")
    return model


def _in_beeld(mod: Mod, naam: str) -> bool:
    """Scroll de selectietabel tot 'naam' gerenderd is (de tabel tekent alleen zichtbare rijen)."""
    import pyautogui
    if naam in _namen_zichtbaar(mod):
        return True
    v = mod._vraag("/waar", t="Expires")
    if v.get("ok"):
        mod.klik_xy(v["x"] - 600, v["y"] + 300, alleen_bewegen=True)
    for richting in (-600, 600):
        for _ in range(12):
            pyautogui.scroll(richting); time.sleep(0.7)
            if naam in _namen_zichtbaar(mod):
                return True
    return False


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--sleutel", required=True)
    a.add_argument("--save", default="", help="naam van de save voor CA/PA (standaard: geen)")
    a.add_argument("--teams", default="", help="standaard: de teams uit het Squad-menu")
    a.add_argument("--alleen-save", action="store_true", help="zonder FM: alles uit de save (geen salaris/interlands)")
    x = a.parse_args()
    from autofm.mod.speel import GAMES
    save = str(GAMES / f"{x.save}.fm") if x.save else None
    if x.alleen_save:
        from autofm.mod.kern import speeldatum as save_datum
        d = save_datum(save)
        model = {"speldatum": d.isoformat(), "gelezen": datetime.datetime.now().isoformat(timespec="seconds"),
                 "save": save, "bron": "save", "spelers": uit_save(save, nu=d)}
        UIT.mkdir(parents=True, exist_ok=True)
        tekst = json.dumps(model, ensure_ascii=False, indent=1)
        (UIT / f"{model['speldatum']}-save.json").write_text(tekst, encoding="utf-8")
        (UIT / "laatste-save.json").write_text(tekst, encoding="utf-8")
        print(f"{len(model['spelers'])} spelers → {UIT / 'laatste-save.json'}")
        return
    m = bouw(Mod(x.sleutel), save, [t.strip() for t in x.teams.split(",") if t.strip()] or None)
    print(f"{len(m['spelers'])} spelers → {UIT / 'laatste.json'}")



# ---- uit de save (zonder FM): geijkt 20 okt 2026 op AutoFM4, zie fm-database/formaten.md ----------------

ATTR_OFFSET = {  # t.o.v. de CA in het spelerrecord; schaal 1-100 (in beeld round(v/5))
    "Crossing": 39, "Dribbling": 40, "Finishing": 41, "Heading": 42, "Long Shots": 43, "Marking": 44,
    "Off The Ball": 45, "Passing": 46, "Penalty Taking": 47, "Tackling": 48, "Vision": 49, "Handling": 50,
    "Aerial Reach": 51, "Command Of Area": 52, "Communication": 53, "Kicking": 54, "Throwing": 55,
    "Anticipation": 56, "Decisions": 57, "One On Ones": 58, "Positioning": 59, "Reflexes": 60,
    "First Touch": 61, "Technique": 62, "Left Foot": 63, "Right Foot": 64, "Flair": 65, "Corners": 66,
    "Teamwork": 67, "Work Rate": 68, "Long Throws": 69, "Eccentricity": 70, "Rushing Out (Tendency)": 71,
    "Punching (Tendency)": 72, "Acceleration": 73, "Free Kick Taking": 74, "Strength": 75, "Stamina": 76,
    "Pace": 77, "Jumping Reach": 78, "Leadership": 79, "Dirtiness": 80, "Balance": 81, "Bravery": 82,
    "Consistency": 83, "Aggression": 84, "Agility": 85, "Important Matches": 86, "Injury Proneness": 87,
    "Versatility": 88, "Natural Fitness": 89, "Determination": 90, "Composure": 91, "Concentration": 92}
# verborgen persoonlijkheid, 1-20, t.o.v. het einde van de naam in het persoonsrecord
PERS_OFFSET = {"Adaptability": 21, "Ambition": 22, "Loyalty": 23, "Pressure": 24, "Professionalism": 25,
               "Sportsmanship": 26, "Temperament": 27, "Controversy": 28}
from autofm.mod import club as _club
CLUBTEAMS = {_club.AJAX: "Ajax"}            # clubindex (u16 op CA+16) → team; jeugdteams: 4976, 775, 762, 30669
JEUGDTEAMS = _club.JEUGD
# positiebeheersing 1-20 op CA+24..38 (geijkt 21 okt 2026 op 28 profielen: ≥ 15 = staat in het profiel)
POSITIES = ["GK", "SW", "DL", "DC", "DR", "DM", "ML", "MC", "MR", "AML", "AMC", "AMR", "ST", "WBL", "WBR"]
# drempels uit docs/RESEARCH_FM26.md §8.1 (FMScout 2022, niet FM26-specifiek); eerste match wint
PERSOONLIJKHEID = [
    ("Model Citizen", {"Ambition": (12, 20), "Determination": (14, 20), "Loyalty": (15, 20), "Pressure": (14, 20),
                       "Professionalism": (15, 20), "Sportsmanship": (15, 20), "Temperament": (15, 20)}),
    ("Model Professional", {"Professionalism": (20, 20), "Temperament": (10, 20)}),
    ("Perfectionist", {"Ambition": (14, 20), "Determination": (14, 20), "Professionalism": (14, 20), "Temperament": (1, 9)}),
    ("Resolute", {"Ambition": (5, 20), "Determination": (15, 17), "Pressure": (1, 16), "Professionalism": (15, 20),
                  "Sportsmanship": (12, 20)}),
    ("Professional", {"Professionalism": (18, 20), "Temperament": (10, 20)}),
    ("Fairly Professional", {"Determination": (1, 14), "Professionalism": (15, 20)}),
    ("Driven", {"Ambition": (12, 20), "Determination": (17, 20)}),
    ("Determined", {"Ambition": (1, 11), "Determination": (17, 20)}),
    ("Iron Willed", {"Determination": (15, 17), "Pressure": (20, 20), "Sportsmanship": (5, 20)}),
    ("Ambitious", {"Ambition": (16, 20), "Determination": (1, 17), "Loyalty": (1, 10)}),
    ("Spirited", {"Determination": (1, 17), "Pressure": (15, 20), "Professionalism": (11, 17),
                  "Sportsmanship": (1, 14), "Temperament": (10, 20)}),
]


def persoonlijkheid(w: dict) -> str:
    """Benadering van FM's persoonlijkheidslabel uit de verborgen waarden (alleen de goed onderbouwde typen)."""
    for naam, eisen in PERSOONLIJKHEID:
        if all(lo <= w.get(k, 0) <= hi for k, (lo, hi) in eisen.items()):
            return naam
    return ""


def contract_einde(db, naam_start: int):
    """Contracteinde: contractblokken vóór het naamrecord, ff ff ff ff <u32> <einddatum> <begindatum>
    (formaten.md). Jeugdspelers hebben er meer (jeugd- én profcontract): de laatste einddatum telt."""
    import struct
    beste = None
    for i in range(naam_start - 4, naam_start - 1500, -1):
        if db[i - 8:i - 4] == b"\xff\xff\xff\xff":
            v, j = struct.unpack_from("<HH", db, i)
            v2, j2 = struct.unpack_from("<HH", db, i + 4)        # direct erna: de begindatum
            if (2000 <= j <= 2100 and 1 <= (v & 0x1FF) <= 366 and 1990 <= j2 <= j
                    and 1 <= (v2 & 0x1FF) <= 366):
                d = datetime.date(j, 1, 1) + datetime.timedelta(days=(v & 0x1FF) - 1)
                beste = max(beste or d, d)
    return beste.isoformat() if beste else None


def eigendom(db, starts: list[int], teams) -> dict[int, int]:
    """Spelers met een contract bij een van 'teams', ook als ze verhuurd zijn: contractblokken
    'ff ff ff ff <u32 team> <einddatum> <begindatum>' (formaten.md; 29 okt geijkt op Sagnol: 4976 = Ajax-team,
    plus een huurblok met ff ff ff ff). Geeft {persoonsindex: team}."""
    import bisect
    import struct
    uit = {}
    for team in teams:
        if team >= 65535:
            continue
        sleutel = bytes([255, 255, 255, 255]) + struct.pack("<I", team)
        i = 0
        while (i := db.find(sleutel, i)) != -1:
            j, j2 = struct.unpack_from("<H", db, i + 10)[0], struct.unpack_from("<H", db, i + 14)[0]
            if 2000 <= j <= 2100 and 1990 <= j2 <= j:
                k = bisect.bisect_left(starts, i)
                if k < len(starts) and starts[k] - i < 1500:
                    uit[k] = team
            i += 1
    return uit


def uit_save(save: str, teams=None, nu: datetime.date | None = None, db: bytes | None = None) -> list[dict]:
    """Alle spelers van de club (A-selectie + jeugdteams) uit de save: CA/PA, alle attributen (ook verborgen),
    persoonlijkheid (waarden + afgeleid label), geboortedatum, nationaliteit, contracteinde. Geen FM nodig."""
    import bisect
    import struct
    import sys
    sys.path.insert(0, r"D:\FootballManager\tools")
    import fm_extract as fx
    from autofm.mod.kern import speeldatum as save_datum
    teams = teams or (set(CLUBTEAMS) | JEUGDTEAMS)
    nu = nu or save_datum(save)
    db = db or fx.read_game_db(save)
    persons, players, _ = fx.extract(db)
    starts = [r[3] for r in persons]
    # persoonsindex → team met het contract (ook bij verhuur); alleen voor een handvol eigen teams, niet bij
    # 'alle clubs' (65.536 zoekslagen: de werving liep daar vast, 29 okt)
    eigen = eigendom(db, starts, teams) if len(teams) <= 50 else {}
    # per persoon alleen het spelersrecord vlak vóór de naam (29 okt: sinds de extractor ook records met
    # p+6 ≠ ff meeneemt, stonden sommige spelers er twee keer in, bv. Nesta)
    laatste = {}
    for p, ca, pa, rep in players:
        k = bisect.bisect_left(starts, p)
        # voorkeur: record met ff op p+6 (het gewone), daarna het dichtst bij de naam
        if k < len(persons) and (k not in laatste or (db[p + 6] == 0xff, p) > (db[laatste[k][0] + 6] == 0xff, laatste[k][0])):
            laatste[k] = (p, ca, pa, rep)
    uit = []
    for k, (p, ca, pa, _) in sorted(laatste.items()):
        club = struct.unpack_from("<H", db, p + 16)[0]
        if club not in teams and k not in eigen:
            continue
        vn, an, _, o, e, _, roep = persons[k]
        geb = fx.dob_of(db, e)
        if geb and not (nu.year - 60 <= geb.year <= nu.year - 10):
            continue                                       # geen geldige speler (leeftijd −25 e.d.)
        attr = {a: round(db[p + off] / 5) for a, off in ATTR_OFFSET.items()}
        pers = {a: db[e + off + _club.PERS_SCHUIF] for a, off in PERS_OFFSET.items()}
        uit.append({
            "naam": roep or f"{vn} {an}", "volledig": f"{vn} {an}", "geboren": geb.isoformat() if geb else "",
            "leeftijd": (nu.year - geb.year - ((nu.month, nu.day) < (geb.month, geb.day))) if geb else None,
            "nationaliteit_code": db[e + 13 + _club.PERS_SCHUIF], "clubindex": club, "team": CLUBTEAMS.get(club, f"jeugd {club}"),
            "ca": ca, "pa": pa, "positie_code": db[p + 5],
            "posities": {k: db[p + 24 + i] for i, k in enumerate(POSITIES) if db[p + 24 + i] >= 10},
            "attributen": attr, "verborgen": pers,
            "persoonlijkheid_afgeleid": persoonlijkheid({**pers, "Determination": attr["Determination"]}),
            "contract_tot": contract_einde(db, o),
            # verhuurd: speler staat bij een andere club maar heeft een contract met een eigen team (29 okt: Sagnol
            # en Gallas, teruggehuurd, vielen bij Richard weg uit de benchmark)
            "verhuurd": club not in teams})
    return sorted(uit, key=lambda r: -r["pa"])


def staf_uit_save(save: str, namen=None, db: bytes | None = None) -> dict[str, dict]:
    """Stafleden uit de save (geijkt 27 okt 2026 op 33 stafleden in twee saves, formaten.md): het stafrecord
    staat vóór het persoonsrecord (afstand wisselt, ±540-2100 bytes) met dezelfde vorm als een spelersrecord
    zonder de 02 ervoor: <u16 rep ×3><u16 CA><u16 PA>. Het dichtstbijzijnde zo'n blok dat geen spelersrecord
    is, is de staf-CA/PA (Van Rijswijk 173, Smit 20; manager 159/200). Persoonlijkheid zoals bij spelers
    (e+21 …), dus ook Professionalism. namen: alleen deze (weergavenaam of volledige naam)."""
    import struct
    import sys
    sys.path.insert(0, r"D:\FootballManager\tools")
    import fm_extract as fx
    db = db or fx.read_game_db(save)
    persons, players, _ = fx.extract(db)
    spelers = {p for p, *_ in players}
    gezocht = set(namen) if namen else None
    uit = {}
    for vn, an, full, o, e, nat, roep in persons:
        naam = roep or full or f"{vn} {an}"
        if gezocht is not None and naam not in gezocht and full not in gezocht:
            continue
        for i in range(o - 7, o - 2600, -1):
            p = i + 7
            ca, pa = struct.unpack_from("<HH", db, p)
            if not (db[p + 1] == 0 and db[p + 3] == 0 and 1 <= ca <= 200 and ca <= pa <= 200) or p in spelers:
                continue
            if all(1 <= x <= 10000 for x in struct.unpack_from("<HHH", db, p - 6)):
                pers = {a: db[e + off + _club.PERS_SCHUIF] for a, off in PERS_OFFSET.items()}
                uit[naam] = {"naam": naam, "volledig": full, "ca": ca, "pa": pa, "nationaliteit_code": nat,
                             "verborgen": pers}
                break
    return uit


if __name__ == "__main__":
    main()
