"""Benchmarkmeting via FM (de mod): wat niet uit de save te halen is. Alleen lezen en navigeren; er wordt niets
gewijzigd. Schermen: Club › Facilities, Club › Finances, Club › Staff (All Staff, vier weergaven), Coach
Assignments (sterren per trainingscategorie, mod ≥ 0.9 `/sterren`), Squad › Dynamics (Happiness) en per speler
het profiel › Personal (Relationship). Zie docs/BENCHMARK.md.

    python -m autofm.mod.fmmeting --sleutel 02da62d8        # meet het geladen spel, schrijft JSON
"""
import argparse
import datetime
import json
import pathlib
import re
import time

from autofm.mod.client import Mod, fm_voor, schoon, speeldatum

UIT = pathlib.Path(__file__).resolve().parents[2] / "data" / "benchmark"
TEAMS = {"Senior Squad", "U19 Squad", "U18 Squad", "U21 Squad", "U23 Squad", "Reserves", "B Team"}
# stafattributen in FM26 als woorden; volgorde en 1-20-waarden geijkt op Adaptability (e+21 in de save, 21 okt 2026):
# Reasonable 5, Competent 7-9, Good 13-14, Very Good 15. Average ligt tussen Competent en Good.
STAFWOORD = {"Unsuited": 3, "Reasonable": 5.5, "Competent": 8, "Average": 11, "Good": 13.5, "Very Good": 15.5,
             "Outstanding": 17.5, "Elite": 19.5}
# welke attributen tellen per functie (kolomkoppen van de weergaven Coaching/Mental/Medical/Scouting)
FUNCTIE_ATTR = [
    ("Goalkeeping Coach", ["GK"]),
    ("Fitness Coach", ["Fit"]),
    ("Set Piece Coach", ["Set"]),
    ("Head of Youth Development", ["Yng", "JPA", "Mgm", "Det"]),
    ("Assistant Manager", ["TCo", "Tct", "JCA", "Mgm"]),
    ("Coach", ["Att", "Def", "Pos", "TCo", "Tec", "Fit", "Set", "Yng"]),      # ook Reserves/U19-coaches
    ("Manager", ["Att", "Def", "Pos", "TCo", "Tec", "Mot", "Mgm"]),
    ("Scout", ["JCA", "JPA"]),
    ("Chief Scout", ["JCA", "JPA"]),
    ("Recruitment Analyst", ["Ana D", "JCA", "JPA"]),
    ("Performance Analyst", ["Ana D", "TCo"]),
    ("Head Performance Analyst", ["Ana D", "TCo"]),
    ("Physio", ["Phy"]),
    ("Head Physio", ["Phy"]),
    ("Sports Scientist", ["SpS"]),
    ("Head of Sports Science", ["SpS"]),
    ("Director of Football", ["JCA", "JPA", "Neg"]),
    ("Technical Director", ["JCA", "JPA", "Yng"]),
    ("Loan Manager", ["JCA", "JPA", "Neg"]),
]
# faciliteiten (FM toont labels; 1-20 bij benadering, oplopend)
FACILITEIT = {"Poor": 2, "Basic": 4, "Limited": 5, "Below Average": 6, "Fairly Basic": 6, "Average": 8,
              "Adequate": 10, "Above Average": 11, "Fairly Good": 11, "Good": 12, "Established": 12, "Great": 14,
              "Very Good": 14, "Superb": 16, "Extensive": 16, "Excellent": 17, "Exceptional": 19,
              "State of the art": 20, "Elite": 20}
TEVREDEN = {"Delighted", "Very Happy", "Happy", "Slightly Happy", "Content", "Okay"}
STERCAT = ["Att Tact", "Att Tech", "Def Tact", "Def Tech", "Poss Tact", "Poss Tech", "Glk", "Fit", "SPC"]


def scherm(mod: Mod) -> list[str]:
    """Teksten van het voorste scherm (niet de navigatiebalk, orde 4)."""
    t = mod._vraag("/tekst2")
    if not isinstance(t, list) or not t:
        return []
    voor = max((x["orde"], x["boven"]) for x in t if x["orde"] < 4)
    return [schoon(x["t"]) for x in t if (x["orde"], x["boven"]) == voor]


def naar(mod: Mod, *stappen, wacht=2.5) -> list[str]:
    for s in stappen:
        mod.klik(s); time.sleep(wacht)
    return scherm(mod)


def na(t: list[str], label: str, n=1, laatste=False):
    idx = [i for i, x in enumerate(t) if x == label]
    if not idx:
        return None
    i = idx[-1] if laatste else idx[0]
    return t[i + n] if i + n < len(t) else None


def bedrag(s: str | None) -> float | None:
    """'€40,07M' → 40070000; '€100K p/w' → 100000; '-€1,2M' → -1200000."""
    if not s:
        return None
    m = re.search(r"(-?)€\s?([\d.,]+)\s*([KM]?)", s)
    if not m:
        return None
    getal = float(m.group(2).replace(".", "").replace(",", "."))
    return (-1 if m.group(1) else 1) * getal * {"K": 1e3, "M": 1e6, "": 1}[m.group(3)]


def faciliteiten(mod: Mod) -> dict:
    t = naar(mod, "Club", "Facilities")
    cap = na(t, "Capacity")
    lab = lambda x, staart: (x or "").replace(staart, "").strip()
    return {"stadion": na(t, "Name"), "capaciteit": int(re.sub(r"\D", "", cap.split()[0])) if cap else None,
            "training": lab(na(t, "Training", laatste=True), " training facilities"),
            "jeugd": lab(na(t, "Youth", laatste=True), " youth facilities"),
            "jeugdopleiding": na(t, "Academy Coaching"), "jeugdwerving": na(t, "Youth Recruitment"),
            "corporate": na(t, "Corporate", laatste=True)}


def financien(mod: Mod) -> dict:
    t = naar(mod, "Club", "Finances")
    i = t.index("Recruitment Budgets") if "Recruitment Budgets" in t else None
    if i is None:
        return {}
    r = t[i:]
    return {"saldo": bedrag(na(t, "Summary")), "transfer_beschikbaar": bedrag(na(r, "Transfer")),
            "loon_beschikbaar": bedrag(na(r, "Wage")),
            "loon_uitgave": bedrag(next((x for x in r if x.startswith("Spending")), None))}


def _stafrijen(t: list[str]) -> tuple[list[str], dict]:
    """Rijen uit de stafllijst: naam, team, functie, dan één waarde per kolom."""
    if "Club Job" not in t:
        return [], {}
    i = t.index("Club Job") + 1
    kol = []
    while i < len(t) and not (i + 1 < len(t) and t[i + 1] in TEAMS):
        kol.append(t[i]); i += 1
    rijen = {}
    while i + 2 + len(kol) <= len(t):
        if t[i + 1] in TEAMS:
            rijen[t[i]] = {"team": t[i + 1], "functie": t[i + 2], "waarden": dict(zip(kol, t[i + 3:i + 3 + len(kol)]))}
            i += 3 + len(kol)
        else:
            i += 1
    return kol, rijen


def staf(mod: Mod, log=print) -> dict:
    """Alle staf met contract en attribuutwoorden (weergaven Contract, Coaching, Mental, Medical, Scouting)."""
    import pyautogui
    naar(mod, "Club", "Staff", "Staff", "All Staff")
    weergaven = ["Contract", "Coaching", "Mental", "Medical", "Scouting"]
    from autofm.mod.routines import _esc

    def huidige() -> str | None:
        """Weergavelabel van de stafllijst: uit de laag met 'Club Job' (niet een open keuzelijst erboven)."""
        t = mod._vraag("/tekst2")
        lagen = {}
        for x in t if isinstance(t, list) else []:
            lagen.setdefault((x["orde"], x["boven"]), []).append(schoon(x["t"]))
        for laag in sorted(lagen, reverse=True):
            if "Club Job" in lagen[laag]:
                tl = lagen[laag]
                return next((x for x in tl[:tl.index("Club Job")] if x in weergaven), None)
        return None

    uit, gelezen = {}, []
    for w in weergaven:
        huidig = huidige()
        if huidig != w:
            gekozen = False
            for poging in range(4):                 # muisklik: FM moet vooraan staan (fm_voor), soms pas na een poging
                if huidig and mod.klik_muis(huidig):
                    time.sleep(1.5)
                    if mod.klik_muis(w):
                        time.sleep(2.5)
                        huidig = huidige()
                        if huidig == w:
                            gekozen = True; break
                _esc(mod); time.sleep(1.5)          # open keuzelijst dicht en opnieuw
                huidig = huidige()
            if not gekozen:
                log(f"  staf: weergave {w} niet te kiezen (staat op {huidig})"); continue
        p = mod._vraag("/waar", t="Club Job")
        if p.get("ok") and fm_voor():
            mod.klik_xy(p["x"], p["y"] + 250, alleen_bewegen=True)
        pyautogui.scroll(3000); time.sleep(0.8)
        leeg = 0
        for _ in range(12):
            _, rijen = _stafrijen(scherm(mod))
            nieuw = 0
            for naam, r in rijen.items():
                d = uit.setdefault(naam, {"team": r["team"], "functie": r["functie"]})
                if w not in d:
                    nieuw += 1
                d.setdefault(w, {}).update(r["waarden"])
            leeg = 0 if nieuw else leeg + 1
            if leeg >= 2:
                break
            pyautogui.scroll(-500); time.sleep(0.9)
        gelezen.append(w)
    uit["_weergaven"] = gelezen
    return uit


def stafscore(s: dict) -> float | None:
    """1-20-schatting van de kwaliteit van één staflid voor zijn functie (gemiddelde van de relevante attributen)."""
    attr = {k: STAFWOORD[v] for w in ("Coaching", "Mental", "Medical", "Scouting") for k, v in s.get(w, {}).items()
            if v in STAFWOORD}
    for functie, sleutels in FUNCTIE_ATTR:
        if functie.lower() in s.get("functie", "").lower():
            xs = [attr[k] for k in sleutels if k in attr]
            return round(sum(xs) / len(xs), 1) if xs else None
    return None


def sterren(mod: Mod) -> dict:
    """Lead Coach Rating per trainingscategorie (Coach Assignments), in sterren 0-5. De mod geeft half-sterren
    (0-10); de rij hoort bij het label 'Lead Coach Rating' (de andere rijen zijn per coach)."""
    naar(mod, "Club", "Staff", "Coach Assignments")
    st = mod._vraag("/sterren")
    boom = mod._vraag("/boom", t="0:2")
    label = next((x for x in boom if x.get("t") == "Lead Coach Rating"), None) if isinstance(boom, list) else None
    if not isinstance(st, list) or not label:
        return {"fout": "geen sterren of label"}
    rij = sorted((s for s in st if abs(s["y"] - label["y"]) <= 15), key=lambda s: s["x"])
    if len(rij) != len(STERCAT):
        return {"fout": f"{len(rij)} sterren in de rij"}
    return {c: s["min"] / 2 for c, s in zip(STERCAT, rij)}


def tevredenheid(mod: Mod) -> dict:
    """Squad › Dynamics: samenvatting + Happiness-lijst (eerste team)."""
    import pyautogui
    t = naar(mod, "Squad", "Dynamics")
    samen = {"ongelukkig_tekst": next((x for x in t if x.endswith("Unhappy players")), None),
             "sfeer": next((x for x in t if "players at the club" in x and "very happy" in x), None)}
    naar(mod, "Happiness")
    spelers = {}
    t = scherm(mod)
    eerste = next((t[i] for i in range(len(t) - 1) if re.match(r"^\d+ year-old ", t[i + 1])), None)
    p = mod._vraag("/waar", t=eerste) if eerste else {}
    if p.get("ok") and fm_voor():                    # scrollen werkt alleen met FM vooraan en de muis boven de lijst
        mod.klik_xy(p["x"] + 100, p["y"] + 300, alleen_bewegen=True)
    for _ in range(8):
        t = scherm(mod)
        for i in range(len(t) - 2):
            if re.match(r"^\d+ year-old ", t[i + 1]):
                spelers[t[i]] = t[i + 2]
        pyautogui.scroll(-400); time.sleep(0.8)
    pyautogui.scroll(4000)
    return samen | {"spelers": spelers}


def relaties(mod: Mod, namen: list[str], log=print) -> dict:
    """Per speler het profiel › Personal › Relationship ('Very Close', 'Close', ...). Vanuit de Happiness-lijst;
    na elk profiel terug ('Back'), alleen bij een mislukte klik opnieuw navigeren."""
    uit = {}
    naar(mod, "Squad", "Dynamics", "Happiness", wacht=1.8)
    for naam in namen:
        if not mod.klik(naam).get("ok"):
            # buiten beeld in de lijst: opnieuw openen en naar beneden scrollen tot de naam klikbaar is
            import pyautogui
            naar(mod, "Squad", "Dynamics", "Happiness", wacht=1.8)
            p = mod._vraag("/waar", t="Happiness")
            if p.get("ok") and fm_voor():
                mod.klik_xy(p["x"], p["y"] + 300, alleen_bewegen=True)
            for _ in range(4):
                if mod.klik(naam).get("ok"):
                    break
                pyautogui.scroll(-500); time.sleep(0.8)
            else:
                log(f"  relatie: {naam} niet te openen"); continue
        time.sleep(2.2)
        t = scherm(mod)
        if "Relationship" not in t:
            mod.klik("Personal"); time.sleep(2); t = scherm(mod)
        uit[naam] = na(t, "Relationship")
        mod.klik("#BackButton"); time.sleep(1.5)
    return uit


def meet(mod: Mod, log=print, met_relaties=True) -> dict:
    t0 = time.time()
    d = speeldatum(mod.staat())
    m = {"datum": d.isoformat() if d else "", "gemeten": datetime.datetime.now().isoformat(timespec="seconds")}
    for naam, f in (("faciliteiten", faciliteiten), ("financien", financien), ("sterren", sterren),
                    ("tevredenheid", tevredenheid)):
        try:
            m[naam] = f(mod); log(f"  {naam}: ok")
        except Exception as e:
            m[naam] = {"fout": repr(e)}; log(f"  {naam}: {e!r}")
    try:
        from autofm.mod.staf import vacatures
        m["vacatures"] = vacatures(mod); log(f"  vacatures: {len(m['vacatures'])}")
    except Exception as e:
        m["vacatures"] = {}; log(f"  vacatures: {e!r}")
    try:
        m["staf"] = staf(mod, log); log(f"  staf: {len(m['staf'])}")
    except Exception as e:
        m["staf"] = {}; log(f"  staf: {e!r}")
    if met_relaties:
        try:
            m["relaties"] = relaties(mod, list((m.get("tevredenheid") or {}).get("spelers", {})), log)
            log(f"  relaties: {len(m['relaties'])}")
        except Exception as e:
            m["relaties"] = {}; log(f"  relaties: {e!r}")
    m["duur_s"] = round(time.time() - t0)
    return m


def jaren(tot: str | None, nu: datetime.date) -> float:
    if not tot or not re.match(r"\d{4}-\d{1,2}-\d{1,2}$", tot):
        return 0.0
    j, mnd, dag = map(int, tot.split("-"))
    return max(0.0, min(5.0, (datetime.date(j, mnd, dag) - nu).days / 365.25))


def waarden(m: dict) -> dict:
    """FM-meting → benchmarkwaarden (sleutels van benchmark.METRIEKEN)."""
    w = {}
    nu = datetime.date.fromisoformat(m["datum"]) if m.get("datum") else datetime.date.today()
    stafdata = {n: s for n, s in (m.get("staf") or {}).items() if not n.startswith("_")}
    compleet = set((m.get("staf") or {}).get("_weergaven") or []) >= {"Contract", "Coaching", "Mental", "Medical", "Scouting"}
    staf_ = [(n, s, stafscore(s)) for n, s in stafdata.items()]
    staf_ = [(n, s, sc) for n, s, sc in staf_ if sc is not None and s.get("functie") != "Manager"]
    # Richard 26 okt: zonder alle vijf weergaven geen stafscore (anders vallen fysio's/scouts weg en is het scheef);
    # oude metingen zonder '_weergaven' blijven meetellen
    if staf_ and (compleet or "_weergaven" not in (m.get("staf") or {})):
        w["staf_ca"] = round(sum(sc for *_, sc in staf_) / len(staf_), 1)
        w["staf_ca_contract"] = round(sum(sc * jaren(s.get("Contract", {}).get("Expiring"), nu)
                                          for _, s, sc in staf_) / len(staf_), 1)
    vac = m.get("vacatures") or {}
    groepen = [f for f in vac if f not in ("Manager", "Chairperson", "Doctor") and vac[f][1] > 0]
    if groepen:
        # stafbezetting (Richard 26 okt): bezette plekken / beschikbare plekken (coaches, recruitment, medisch)
        w["stafbezetting"] = round(100 * sum(vac[f][0] for f in groepen) / sum(vac[f][1] for f in groepen))
    rel = m.get("relaties") or {}
    if rel:
        w["zeer_close"] = sum(1 for v in rel.values() if v == "Very Close")
    tv = (m.get("tevredenheid") or {}).get("spelers") or {}
    if tv:
        w["ongelukkig"] = sum(1 for v in tv.values() if v not in TEVREDEN and v != "-")
    f = m.get("financien") or {}
    if f.get("transfer_beschikbaar") is not None:
        w["transferruimte"] = round(f["transfer_beschikbaar"] / 1e6, 1)
    if f.get("loon_beschikbaar") is not None:
        w["salarisruimte"] = round(f["loon_beschikbaar"] / 1e3, 1)
    st = m.get("sterren") or {}
    if all(c in st for c in STERCAT):
        w["training_5ster"] = sum(1 for c in STERCAT if st[c] >= 5)
        w["training_sterren"] = round(sum(st[c] for c in STERCAT) / len(STERCAT), 2)
    fa = m.get("faciliteiten") or {}
    r = [FACILITEIT.get(fa.get(k) or "") for k in ("jeugdwerving", "jeugdopleiding", "training")]
    if all(r):
        w["faciliteiten"] = r[0] + r[1] + 2 * r[2]
    if fa.get("capaciteit"):
        w["stadion"] = fa["capaciteit"]
    return w


# trainingscategorie → stafattribuut dat de rating vooral bepaalt (Coaching-weergave)
CAT_ATTR = {"Att Tact": "TCo", "Att Tech": "Att", "Def Tact": "TCo", "Def Tech": "Def", "Poss Tact": "TCo",
            "Poss Tech": "Pos", "Glk": "GK", "Fit": "Fit", "SPC": "Set"}


def uitleg(m: dict) -> dict:
    """Toelichting bij de FM-waarden, voor de leerpunten."""
    u = {}
    st = m.get("sterren") or {}
    zwak = sorted((c for c in STERCAT if c in st), key=lambda c: st[c])
    u["training_zwak"] = [f"{c} {st[c]:g}★ (coach met hoge {CAT_ATTR[c]})" for c in zwak if st[c] < 5][:4]
    tv = (m.get("tevredenheid") or {}).get("spelers") or {}
    u["ongelukkig"] = [f"{n} ({v})" for n, v in tv.items() if v not in TEVREDEN and v != "-"]
    rel = m.get("relaties") or {}
    u["niet_close"] = [f"{n} ({v})" for n, v in rel.items() if v not in ("Very Close", "Close")]
    nu = datetime.date.fromisoformat(m["datum"]) if m.get("datum") else datetime.date.today()
    staf_ = [(n, s, stafscore(s)) for n, s in (m.get("staf") or {}).items()
             if not n.startswith("_") and s.get("functie") != "Manager"]
    u["staf_zwak"] = [f"{n} ({s['functie']}, {sc:g})" for n, s, sc in sorted((x for x in staf_ if x[2] is not None),
                                                                            key=lambda x: x[2])[:3]]
    u["staf_kort_contract"] = [f"{n} ({s['functie']}, tot {s['Contract']['Expiring']})" for n, s, sc in staf_
                               if sc and sc >= 13 and (s.get("Contract") or {}).get("Expiring")
                               and jaren(s["Contract"]["Expiring"], nu) < 1.5]
    return u


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--sleutel", required=True)
    a.add_argument("--zonder-relaties", action="store_true")
    x = a.parse_args()
    m = meet(Mod(x.sleutel), met_relaties=not x.zonder_relaties)
    m["waarden"] = waarden(m)
    UIT.mkdir(parents=True, exist_ok=True)
    pad = UIT / f"fm-{m['datum'] or 'onbekend'}.json"
    pad.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(m["waarden"], ensure_ascii=False, indent=1), f"\n→ {pad} ({m['duur_s']} s)")


if __name__ == "__main__":
    main()
