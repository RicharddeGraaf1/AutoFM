"""Benchmark: is de club het afgelopen halfjaar beter geworden? Vergelijkt twee momenten (twee saves, of een
save met de meting van een half jaar eerder) op prestaties, ontwikkeling, toekomst, tevredenheid, financiën en
club. Wat uit de save komt, kan zonder FM; de rest (staf, faciliteiten, budget, tevredenheid) komt via de mod
en staat tot die tijd als 'nog niet gemeten' in de tabel. Overzicht van de bronnen: docs/BENCHMARK.md.

    python -m autofm.mod.benchmark "<save>"                 # meting over het halfjaar vóór de speldatum
    python -m autofm.mod.benchmark "<oude save>" "<nieuwe save>" [--opslaan]
"""
import argparse
import datetime
import json
import pathlib
import sqlite3
import sys

sys.path.insert(0, r"D:\FootballManager\tools")

from autofm.mod import club as _club
CLUB, NED = _club.AJAX, _club.NAT_NL                         # clubindex Ajax (A-selectie), nationaliteit Nederland
HALFJAAR = datetime.timedelta(days=182)
RUIS = 0.5                                   # verschil in een gemiddelde kleiner dan dit telt als gelijk
TELLINGEN = {"overtollig", "aanwinsten", "gewonnen", "doelsaldo", "herladen", "model_citizens", "zeer_close", "ongelukkig", "training_5ster",
             "faciliteiten", "stadion"}
# niveauscore 0-100 per metriek: waarde 'nul' → 0, 'vol' → 100 (lineair, afgekapt); 'per' = eerst delen door het
# aantal wedstrijden. Ijkpunten: een topclub in de Eredivisie die Europees meedoet zit rond 60-80.
# Richard 27 okt: prestatie alleen via simulaties per wedstrijd (eerlijk bij een ander aantal wedstrijden);
# winstpercentage, doelsaldo en 'opnieuw gespeeld' blijven zichtbaar maar tellen niet in de score
SCHAAL = {"pogingen_pw": (2.0, 1.0), "pa_groei": (-2, 3), "pa_groei_ned": (-2, 3),
          "ca_positie_gem": (130, 185), "ca_top15": (120, 180), "ca_top10_ned": (120, 180), "ca_contract": (200, 700),
          "pa_min_ca": (50, 10), "karakter": (8, 17), "model_citizens": (0, 8), "staf_ca": (6, 16),
          "staf_ca_contract": (10, 50), "pa_top30": (140, 185), "staf_pa": (140, 170), "pa_top20_ned": (140, 185), "zeer_close": (0, 22),
          "ongelukkig": (6, 0), "transferruimte": (0, 60), "salarisruimte": (0, 150), "training_5ster": (0, 9),
          "training_sterren": (2, 5), "faciliteiten": (20, 80), "stadion": (15000, 55000),
          "meerwaarde": (-2, 4), "aanwinsten": (0, 3), "plan_gehaald": (0, 100),
          # Richard 26 okt: basis-11/diepte, selectiebalans, stafbezetting
          "basis11": (150, 185), "diepte": (120, 170), "overtollig": (40, 5), "stafbezetting": (40, 100)}
PER_WEDSTRIJD = {"gewonnen": 0.02, "doelsaldo": 0.15, "herladen": 0.02}      # met ruisdrempel per wedstrijd
# weging (Richard, 21 okt: ontwikkeling en tevredenheid zwaarder; 22 okt: management erbij — natuurlijke groei
# en goede uitslagen alleen zijn niet genoeg, elke periode moet het management iets toevoegen)
GEWICHT = {"prestatie": 15, "ontwikkeling": 25, "toekomst": 15, "tevredenheid": 15, "financiën": 5, "club": 10,
           "management": 15}
# natuurlijke CA-groei per 155 dagen (geijkt 22 okt op Ajax jul → dec 2026, 68 spelers): deel van het gat PA − CA
# per leeftijd; vanaf 29 jaar een vaste daling
GROEI = [(17, 0.195), (19, 0.074), (21, 0.068), (24, 0.079), (28, 0.024)]
DALING_29 = 1.5
ACTIES = pathlib.Path(__file__).resolve().parents[2] / "data" / "benchmark" / "acties.json"
NATUURLIJK = 15                              # positiebeheersing vanaf hier telt een speler mee op die positie
POSGROEP = {"keeper": ["GK"], "centrale verdediger": ["DC"], "linksback": ["DL", "WBL"],
            "rechtsback": ["DR", "WBR"], "verdedigende middenvelder": ["DM"], "centrale middenvelder": ["MC"],
            "linkervleugel": ["ML", "AML"], "rechtervleugel": ["MR", "AMR"], "aanvallende middenvelder": ["AMC"],
            "spits": ["ST"]}
KARAKTER = ["Professionalism", "Ambition", "Pressure", "Temperament", "Sportsmanship", "Loyalty", "Adaptability"]

# sleutel, categorie, omschrijving, richting (+1 hoger is beter, -1 lager is beter), bron
METRIEKEN = [
    ("gespeeld", "prestatie", "gespeelde wedstrijden (eerste team)", 0, "save"),
    ("pogingen_pw", "prestatie", "simulaties per wedstrijd tot winst of gelijk (lager = beter)", -1, "save/archief"),
    ("gewonnen", "prestatie", "gewonnen wedstrijden", 1, "save"),
    ("winstpct", "prestatie", "winstpercentage", 1, "save"),
    ("doelsaldo", "prestatie", "doelsaldo", 1, "save"),
    ("herladen", "prestatie", "keer opnieuw gespeeld (savescum)", -1, "archief"),
    ("ca_positie_gem", "ontwikkeling", "gem. CA van de beste speler per positie", 1, "save"),
    ("ca_top15", "ontwikkeling", "gem. CA beste 15", 1, "save"),
    ("basis11", "ontwikkeling", "gem. CA basis-11 (4-2-3-1, natuurlijke posities)", 1, "save"),
    ("diepte", "ontwikkeling", "gem. CA tweede elf (diepte per positie)", 1, "save"),
    ("ca_top10_ned", "ontwikkeling", "gem. CA beste 10 Nederlanders", 1, "save"),
    ("ca_contract", "ontwikkeling", "gem. CA × contractjaren (beste 25, max 5 jaar)", 1, "save"),
    ("pa_min_ca", "ontwikkeling", "gem. PA − CA (beste 30 op PA)", -1, "save"),
    ("karakter", "ontwikkeling", "gem. persoonlijkheid (beste 25; 1-20)", 1, "save"),
    ("model_citizens", "ontwikkeling", "Model Citizens in de club", 1, "save"),
    ("staf_ca", "ontwikkeling", "gem. CA staf", 1, "mod"),
    ("staf_ca_contract", "ontwikkeling", "gem. CA × contractjaren staf", 1, "mod"),
    ("pa_top30", "toekomst", "gem. PA beste 30", 1, "save"),
    ("pa_groei", "toekomst", "verandering gem. PA beste 30 t.o.v. de vorige meting", 1, "save"),
    ("pa_groei_ned", "toekomst", "verandering gem. PA beste 20 Nederlanders t.o.v. de vorige meting", 1, "save"),
    ("pa_top20_ned", "toekomst", "gem. PA beste 20 Nederlanders", 1, "save"),
    ("staf_pa", "toekomst", "gem. PA coaches (incl. assistent), uit de save", 1, "mod+save"),
    ("meerwaarde", "management", "CA beste 15 boven de natuurlijke groei (aanwinsten + betere ontwikkeling)", 1, "save"),
    ("aanwinsten", "management", "kwaliteitsaanwinsten (CA ≥ nr. 15 of PA ≥ gem. beste 30)", 1, "save"),
    ("overtollig", "management", "selectiebalans: overtollige spelers (≥ 18 jr, buiten beste 30 CA én PA)", -1, "save"),
    ("plan_gehaald", "management", "doelen uit het vorige plan gehaald (%)", 1, "plan"),
    ("zeer_close", "tevredenheid", "spelers zeer close met de manager", 1, "mod"),
    ("ongelukkig", "tevredenheid", "ongelukkige spelers", -1, "mod"),
    ("transferruimte", "financiën", "ruimte transferbudget (€M)", 1, "mod"),
    ("salarisruimte", "financiën", "ruimte salarisbudget (€K p/w)", 1, "mod"),
    ("stafbezetting", "club", "stafbezetting: bezette plekken (coaches, recruitment, medisch, %)", 1, "mod"),
    ("training_5ster", "club", "trainingscategorieën op 5 sterren", 1, "mod"),
    ("training_sterren", "club", "gem. sterren per trainingscategorie (0-5)", 1, "mod"),
    ("faciliteiten", "club", "jeugdwerving + jeugdopleiding + 2× trainingsfaciliteiten", 1, "mod"),
    ("stadion", "club", "stadioncapaciteit", 1, "mod"),
]


def _gem(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 1) if xs else None


def _jaren(tot: str | None, nu: datetime.date) -> float:
    if not tot:
        return 0.0
    return max(0.0, min(5.0, (datetime.date.fromisoformat(tot) - nu).days / 365.25))


# basis-11 volgens Richards tactiek (4-2-3-1 DM AM Wide): slot → FM-posities (beheersing ≥ 15)
SLOTS = [("GK", ["GK"]), ("RB", ["DR", "WBR"]), ("CV", ["DC"]), ("CV", ["DC"]), ("LB", ["DL", "WBL"]),
         ("DM", ["DM"]), ("DM/CM", ["DM", "MC"]), ("RV", ["AMR", "MR"]), ("AM", ["AMC"]), ("LV", ["AML", "ML"]),
         ("ST", ["ST"])]


def elftal(spelers: list[dict], bezet: set) -> list[tuple]:
    """Elf met de hoogste totale CA: elke speler op een slot waar hij natuurlijk is, hoogstens één slot per speler
    (optimale toewijzing). 29 okt: slot voor slot kiezen zette Overmars (CA 179) rechtsvoor en liet linksvoor aan
    Cocu (152), terwijl Overmars links kan en Finidi George (159) rechts. 'bezet' wordt bijgewerkt: tweemaal
    aanroepen geeft de basis-11 en de tweede elf (diepte)."""
    kand = [s for s in spelers if s["naam"] not in bezet]
    try:
        import numpy as np
        from scipy.optimize import linear_sum_assignment
    except ImportError:
        return _elftal_gretig(spelers, bezet)
    if not kand:
        return [(slot, None, None) for slot, _ in SLOTS]
    # waarde = CA (natuurlijk op het slot), anders niet toegestaan; leeg slot kost 0 (dummy-kolommen)
    w = np.full((len(SLOTS), len(kand) + len(SLOTS)), 0.0)
    for i, (slot, codes) in enumerate(SLOTS):
        for j, sp in enumerate(kand):
            nat = max((sp.get("posities") or {}).get(c, 0) for c in codes) >= NATUURLIJK
            w[i, j] = sp["ca"] + 1000 if nat else -1e6
    rij, kol = linear_sum_assignment(w, maximize=True)
    uit = []
    for i, j in sorted(zip(rij, kol)):
        slot = SLOTS[i][0]
        if j < len(kand) and w[i, j] > 0:
            sp = kand[j]; bezet.add(sp["naam"]); uit.append((slot, sp["naam"], sp["ca"]))
        else:
            uit.append((slot, None, None))
    return uit


def _elftal_gretig(spelers: list[dict], bezet: set) -> list[tuple]:
    """Oude methode (zonder scipy): beste speler per slot, slot voor slot."""
    uit = []
    for slot, codes in SLOTS:
        kand = [s for s in spelers if s["naam"] not in bezet
                and max((s.get("posities") or {}).get(c, 0) for c in codes) >= NATUURLIJK]
        if kand:
            b = max(kand, key=lambda s: s["ca"]); bezet.add(b["naam"]); uit.append((slot, b["naam"], b["ca"]))
        else:
            uit.append((slot, None, None))
    return uit


def spelersmetingen(spelers: list[dict], nu: datetime.date) -> tuple[dict, dict]:
    """Ontwikkeling en toekomst uit de spelers van de club (clubmodel.uit_save). Geeft (waarden, toelichting)."""
    op_ca = sorted(spelers, key=lambda s: -s["ca"])
    op_pa = sorted(spelers, key=lambda s: -s["pa"])
    ned_ca = [s for s in op_ca if s.get("nationaliteit_code") == NED]
    ned_pa = [s for s in op_pa if s.get("nationaliteit_code") == NED]
    w, uitleg = {}, {}
    beste = {}
    for groep, codes in POSGROEP.items():
        kand = [s for s in op_ca if max((s.get("posities") or {}).get(c, 0) for c in codes) >= NATUURLIJK]
        if kand:
            beste[groep] = f"{kand[0]['naam']} {kand[0]['ca']}"
    w["ca_positie_gem"] = _gem(int(v.rsplit(" ", 1)[1]) for v in beste.values())
    uitleg["ca_positie_gem"] = beste
    w["ca_top15"] = _gem(s["ca"] for s in op_ca[:15])
    bezet = set()
    beschikbaar = [s for s in spelers if not s.get("verhuurd")]        # verhuurd: wel PA, niet in de elf
    e1, e2 = elftal(beschikbaar, bezet), elftal(beschikbaar, bezet)
    w["basis11"] = _gem(c for *_, c in e1 if c)
    w["diepte"] = _gem(c for *_, c in e2 if c)
    uitleg["basis11"] = [f"{slot}: {n} {c}" if n else f"{slot}: —" for slot, n, c in e1]
    uitleg["diepte"] = [f"{slot}: {n} {c}" if n else f"{slot}: —" for slot, n, c in e2]
    top_ca = {s["naam"] for s in op_ca[:30]}
    top_pa = {s["naam"] for s in op_pa[:30]}
    over = [s for s in spelers if s["naam"] not in top_ca and s["naam"] not in top_pa and (s.get("leeftijd") or 0) >= 18]
    w["overtollig"] = len(over)
    uitleg["overtollig"] = [f"{s['naam']} ({s.get('leeftijd')} jr, CA {s['ca']}/PA {s['pa']})" for s in over]
    w["ca_top10_ned"] = _gem(s["ca"] for s in ned_ca[:10])
    w["ca_contract"] = _gem(s["ca"] * _jaren(s.get("contract_tot"), nu) for s in op_ca[:25])
    w["pa_min_ca"] = _gem(s["pa"] - s["ca"] for s in op_pa[:30])
    w["karakter"] = _gem(sum([s["verborgen"][k] for k in KARAKTER] + [s["attributen"]["Determination"]]) / 8
                         for s in op_ca[:25])
    mc = [s["naam"] for s in spelers if s.get("persoonlijkheid_afgeleid") == "Model Citizen"]
    w["model_citizens"], uitleg["model_citizens"] = len(mc), mc
    w["pa_top30"] = _gem(s["pa"] for s in op_pa[:30])
    w["pa_top20_ned"] = _gem(s["pa"] for s in ned_pa[:20])
    uitleg["kort_contract"] = [f"{s['naam']} (CA {s['ca']}, tot {s.get('contract_tot')})" for s in op_ca[:25]
                               if _jaren(s.get("contract_tot"), nu) < 1.5]
    return w, uitleg


def prestaties(db: bytes, van: datetime.date, tot: datetime.date) -> dict:
    """Uitslagen van het eerste team in (van, tot] uit de wedstrijdhistorie in de save (alle wedstrijden,
    ook oefenduels: de save zegt niet welke competitie)."""
    import fm_uitslagen as fu
    gezien, w = set(), []
    for r in fu.wedstrijden(db, CLUB):
        if van < r["datum"] <= tot and (r["datum"], r["tegen"]) not in gezien:
            gezien.add((r["datum"], r["tegen"]))
            w.append(r)
    n = len(w)
    gew = sum(1 for r in w if r["voor"] > r["tegendoel"])
    return {"gespeeld": n, "gewonnen": gew, "gelijk": sum(1 for r in w if r["voor"] == r["tegendoel"]),
            "verloren": sum(1 for r in w if r["voor"] < r["tegendoel"]),
            "winstpct": round(100 * gew / n, 1) if n else None,
            "doelsaldo": sum(r["voor"] - r["tegendoel"] for r in w)}


def herladen(carriere: str | None, van: datetime.date, tot: datetime.date):
    """Aantal keer opnieuw gespeeld (pogingen − 1) in (van, tot], uit het archief; None zonder archief."""
    from autofm.mod.archief import MAP
    pad = MAP / f"{carriere}.sqlite" if carriere else None
    if not pad or not pad.exists():
        return None
    c = sqlite3.connect(pad)
    r = c.execute("select count(*), sum(pogingen - 1) from uitslagen where team = 'Ajax' and datum > ? and datum <= ?",
                  (van.isoformat(), tot.isoformat())).fetchone()
    return (r[1] or 0) if r[0] else None


def pogingen_per_wedstrijd(carriere: str | None, van: datetime.date, tot: datetime.date, p: dict):
    """Gemiddeld aantal simulaties per wedstrijd tot winst of gelijk (Richard 27 okt). Uit het archief van de bot
    (pogingen per uitslag); zonder archief (zelf gespeelde save) uit de uitslagen: winst/gelijk = 1, een
    geaccepteerde nederlaag telt als 2 (één poging te weinig)."""
    from autofm.mod.archief import MAP
    pad = MAP / f"{carriere}.sqlite" if carriere else None
    if pad and pad.exists():
        r = sqlite3.connect(pad).execute(
            "select count(*), sum(pogingen) from uitslagen where team = 'Ajax' and datum > ? and datum <= ?",
            (van.isoformat(), tot.isoformat())).fetchone()
        if r[0]:
            return round((r[1] or r[0]) / r[0], 2)
    if p.get("gespeeld"):
        return round((p["gespeeld"] + p["verloren"]) / p["gespeeld"], 2)
    return None


def meet(save: str, van: datetime.date | None = None, carriere: str | None = None, fm: dict | None = None,
         log=print, met_spelers=False) -> dict:
    """Eén meting op de speldatum van de save. 'van' = begin van de periode voor prestaties (standaard een
    halfjaar terug); 'fm' = meting via FM (fmmeting.meet) van dezelfde stand, voor de mod-punten."""
    import fm_extract as fx
    from autofm.mod.clubmodel import uit_save
    from autofm.mod.kern import speeldatum
    nu = speeldatum(save)
    van = van or nu - HALFJAAR
    log(f"meten: {pathlib.Path(save).stem} ({nu})")
    db = fx.read_game_db(save)
    spelers = uit_save(save, nu=nu, db=db)
    w, uitleg = spelersmetingen(spelers, nu)
    p = prestaties(db, van, nu)
    w.update({k: p[k] for k in ("gespeeld", "gewonnen", "winstpct", "doelsaldo")})
    uitleg["wedstrijden"] = f"{p['gespeeld']} gespeeld: {p['gewonnen']}W {p['gelijk']}G {p['verloren']}V"
    w["herladen"] = herladen(carriere, van, nu)
    w["pogingen_pw"] = pogingen_per_wedstrijd(carriere, van, nu, p)
    if fm:
        from autofm.mod import fmmeting
        w.update(fmmeting.waarden(fm))
        uitleg.update(fmmeting.uitleg(fm))
        # staf-PA (Richard 29 okt: hij neemt jonge staf met hoge PA aan; staf_ca beloont dat niet)
        coaches = [n for n, x in (fm.get("staf") or {}).items() if isinstance(x, dict)
                   and ("Coach" in (x.get("functie") or "") or x.get("functie") == "Assistant Manager")]
        if coaches:
            from autofm.mod.clubmodel import staf_uit_save
            r = staf_uit_save(save, coaches, db=db)
            if r:
                w["staf_pa"] = _gem(x["pa"] for x in r.values())
                uitleg["staf_pa"] = sorted((f"{n} ({x['ca']}/{x['pa']})" for n, x in r.items()),
                                           key=lambda t: -int(t.rsplit("/", 1)[1][:-1]))[:8]
    m = {"save": pathlib.Path(save).stem, "datum": nu.isoformat(), "van": van.isoformat(), "spelers": len(spelers),
         "waarden": w, "uitleg": uitleg,
         # compacte selectie: nodig voor de verwachte groei en de aanwinsten bij de volgende vergelijking
         "selectie": [{k: s_.get(k) for k in ("naam", "leeftijd", "ca", "pa", "nationaliteit_code", "posities")}
                      for s_ in spelers]}
    if fm:
        m["fm"] = fm                            # ruwe FM-meting: ook ijkmateriaal om deze velden in de save te vinden
        if fm.get("datum") and fm["datum"] != nu.isoformat():
            log(f"  let op: FM-meting is van {fm['datum']}, de save van {nu}")
    m["niveau"] = niveau(m)
    if met_spelers:
        m["_spelers"] = spelers                 # voor de snapshot in het archief; niet mee opslaan
    return m


def niveau(m: dict) -> dict:
    """Niveauscores 0-100: per metriek, per categorie (gemiddelde) en totaal (gewogen met GEWICHT, alleen over
    gemeten categorieën; 'dekking' = welk deel van het gewicht gemeten is)."""
    w, per = m["waarden"], {}
    for k, cat, *_ in METRIEKEN:
        if k not in SCHAAL or w.get(k) is None:
            continue
        nul, vol, *rest = SCHAAL[k]
        v = w[k]
        if rest:
            if not w.get("gespeeld"):
                continue
            v = v / w["gespeeld"]
        per[k] = round(max(0.0, min(100.0, 100 * (v - nul) / (vol - nul))))
    cats = {}
    for k, cat, *_ in METRIEKEN:
        if k in per:
            cats.setdefault(cat, []).append(per[k])
    cats = {c: round(sum(x) / len(x)) for c, x in cats.items()}
    g = sum(GEWICHT[c] for c in cats)
    totaal = round(sum(GEWICHT[c] * v for c, v in cats.items()) / g) if g else None
    return {"per_metriek": per, "categorieen": cats, "totaal": totaal, "dekking": round(100 * g / sum(GEWICHT.values()))}


def verwacht(s: dict, dagen: int) -> float:
    """Verwachte CA van speler s na 'dagen' zonder ingrijpen (natuurlijke groei, GROEI)."""
    lft, gat = s.get("leeftijd") or 25, max(0, s["pa"] - s["ca"])
    if lft >= 29:
        return s["ca"] - DALING_29 * dagen / 155
    deel = next((f for grens, f in GROEI if lft <= grens), GROEI[-1][1])
    return s["ca"] + gat * deel * dagen / 155


def management(oud: dict, nieuw: dict, plan: dict | None = None) -> tuple[dict, dict]:
    """Management-metrieken van een periode: CA beste 15 boven verwachting, kwaliteitsaanwinsten, plan gehaald."""
    w, u = {}, {}
    so, sn = oud.get("selectie"), nieuw.get("selectie")
    if so and sn:
        dagen = (datetime.date.fromisoformat(nieuw["datum"]) - datetime.date.fromisoformat(oud["datum"])).days
        verw = sorted((verwacht(s, dagen) for s in so), reverse=True)[:15]
        echt = sorted((s["ca"] for s in sn), reverse=True)[:15]
        w["meerwaarde"] = round(sum(echt) / len(echt) - sum(verw) / len(verw), 1)
        u["verwacht_ca_top15"] = round(sum(verw) / len(verw), 1)
        oude = {s["naam"] for s in so}
        grens_ca = sorted((s["ca"] for s in so), reverse=True)[:15][-1]
        grens_pa = sum(sorted((s["pa"] for s in so), reverse=True)[:30]) / 30
        nieuwkomers = [s for s in sn if s["naam"] not in oude]
        goed = [s for s in nieuwkomers if s["ca"] >= grens_ca or s["pa"] >= grens_pa]
        w["aanwinsten"] = len(goed)
        # toekomst: verandering in PA (Richard 27 okt: positieve PA-wijziging belonen)
        if oud["waarden"].get("pa_top30") is not None and nieuw["waarden"].get("pa_top30") is not None:
            w["pa_groei"] = round(nieuw["waarden"]["pa_top30"] - oud["waarden"]["pa_top30"], 1)
        if oud["waarden"].get("pa_top20_ned") is not None and nieuw["waarden"].get("pa_top20_ned") is not None:
            w["pa_groei_ned"] = round(nieuw["waarden"]["pa_top20_ned"] - oud["waarden"]["pa_top20_ned"], 1)
        u["aanwinsten"] = [f"{s['naam']} (CA {s['ca']}, PA {s['pa']})" for s in goed]
        u["vertrokken"] = [s["naam"] for s in so if s["naam"] not in {x["naam"] for x in sn}
                           and s["ca"] >= grens_ca]
    if plan:
        from autofm.mod.plan import toets
        t = toets(plan, nieuw)
        if t["doelen"]:
            w["plan_gehaald"] = t["pct"]
            u["plan"] = t
    return w, u


def vergelijk(oud: dict, nieuw: dict, plan: dict | None = None) -> dict:
    """Per metriek oud → nieuw, verschil en oordeel; per categorie het aantal verbeteringen; leerpunten.
    Vult bij 'nieuw' de management-metrieken aan (afhankelijk van de vorige meting en het vorige plan)."""
    mw, mu = management(oud, nieuw, plan)
    nieuw["waarden"].update(mw); nieuw["uitleg"].update(mu); nieuw["niveau"] = niveau(nieuw)
    rijen, per_cat = [], {}
    for k, cat, oms, richting, bron in METRIEKEN:
        a, b = oud["waarden"].get(k), nieuw["waarden"].get(k)
        d = round(b - a, 1) if a is not None and b is not None else None
        ruis = 0 if k in TELLINGEN else RUIS
        go, gn = oud["waarden"].get("gespeeld"), nieuw["waarden"].get("gespeeld")
        if k in PER_WEDSTRIJD and d is not None and go and gn:
            # periodes met een ander aantal wedstrijden: oordeel per wedstrijd
            d_ = b / gn - a / go
            oordeel = "=" if abs(d_) <= PER_WEDSTRIJD[k] else "beter" if d_ * richting > 0 else "slechter"
            oms = f"{oms} (per wedstrijd {a / go:.2f} → {b / gn:.2f})"
        else:
            oordeel = (None if d is None or richting == 0 else "=" if abs(d) <= ruis
                       else "beter" if d * richting > 0 else "slechter")
        rijen.append({"sleutel": k, "categorie": cat, "omschrijving": oms, "oud": a, "nieuw": b, "verschil": d,
                      "oordeel": oordeel, "bron": bron})
        if oordeel:
            c = per_cat.setdefault(cat, {"beter": 0, "slechter": 0, "=": 0})
            c[oordeel] += 1
    gemeten = [r for r in rijen if r["oordeel"]]
    score = round(100 * sum(r["oordeel"] == "beter" for r in gemeten) / len(gemeten)) if gemeten else None
    no, nn = niveau(oud), niveau(nieuw)
    # totaal over alleen de categorieën die in beide metingen gemeten zijn (eerlijk bij ongelijke dekking)
    samen = [c for c in GEWICHT if c in no["categorieen"] and c in nn["categorieen"]]
    g = sum(GEWICHT[c] for c in samen)
    if g:
        for n_ in (no, nn):
            n_["totaal_gedeeld"] = round(sum(GEWICHT[c] * n_["categorieen"][c] for c in samen) / g)
    for r in rijen:
        r["score_oud"], r["score_nieuw"] = no["per_metriek"].get(r["sleutel"]), nn["per_metriek"].get(r["sleutel"])
    return {"oud": {k: oud[k] for k in ("save", "datum")}, "nieuw": {k: nieuw[k] for k in ("save", "datum")},
            "rijen": rijen, "per_categorie": per_cat, "score": score, "niveau_oud": no, "niveau_nieuw": nn,
            "leerpunten": leerpunten(oud, nieuw, rijen)}


def leerpunten(oud: dict, nieuw: dict, rijen: list[dict]) -> list[str]:
    """Wat de bot hiervan leert: elke verslechtering → een concrete aanpassing van de routines."""
    r = {x["sleutel"]: x for x in rijen}
    uit = []
    slechter = lambda k: r[k]["oordeel"] == "slechter"
    if slechter("winstpct") or slechter("doelsaldo"):
        uit.append("Prestaties omlaag: rotatie minder ver laten gaan in competitieduels tegen sterke tegenstanders "
                   "en de opstelling vóór topduels controleren.")
    if slechter("herladen"):
        uit.append("Vaker opnieuw gespeeld: kijken bij welke tegenstanders/competities het misging (archief).")
    posities = nieuw["uitleg"].get("ca_positie_gem") or {}
    if posities:
        zwak = min(posities.items(), key=lambda kv: int(kv[1].rsplit(" ", 1)[1]))
        uit.append(f"Zwakste positie: {zwak[0]} ({zwak[1]}) → werving richt zich hier eerst op.")
    weg = [g for g in (oud["uitleg"].get("ca_positie_gem") or {}) if g not in posities]
    if weg:
        uit.append(f"Geen natuurlijke speler meer op: {', '.join(weg)}.")
    if slechter("ca_top10_ned") or slechter("pa_top20_ned"):
        uit.append("Nederlandse kern verzwakt: Nederlanders voorrang geven in werving en jeugdcontracten.")
    if slechter("ca_contract") or nieuw["uitleg"].get("kort_contract"):
        kort = nieuw["uitleg"].get("kort_contract") or []
        uit.append("Contracten: " + (", ".join(kort) if kort else "gemiddelde contractduur van de kern daalde")
                   + " → verlengronde eerder/vaker.")
    if slechter("pa_top30"):
        uit.append("Toekomst zwakker (PA beste 30 omlaag): meer jonge spelers met hoge PA halen of houden.")
    if slechter("karakter") or slechter("model_citizens"):
        uit.append("Karakter van de selectie gedaald: zwaarder wegen op Professionalism/Determination bij werving.")
    u = nieuw["uitleg"]
    if u.get("training_zwak"):
        uit.append("Training niet op 5 sterren: " + ", ".join(u["training_zwak"]) + " → stafwerving hierop richten.")
    if u.get("ongelukkig"):
        uit.append("Ongelukkig: " + ", ".join(u["ongelukkig"]) + " → oorzaak in het profiel (Happiness) aanpakken.")
    if u.get("niet_close"):
        uit.append("Geen goede band met de manager: " + ", ".join(u["niet_close"]) + ".")
    if u.get("staf_kort_contract"):
        uit.append("Goede staf met aflopend contract: " + ", ".join(u["staf_kort_contract"]) + " → verlengen.")
    if slechter("staf_ca") and u.get("staf_zwak"):
        uit.append("Staf zwakker: zwakste " + ", ".join(u["staf_zwak"]) + " → vervangen door een Model Citizen.")
    if r["ca_top15"]["oordeel"] == "slechter" and r["pa_min_ca"]["oordeel"] == "slechter":
        uit.append("Spelers groeien niet naar hun PA: speeltijd talenten (rotatie) en training nalopen.")
    return uit


def tekst(v: dict) -> str:
    """Leesbare tabel (terminal/markdown)."""
    def f(x):
        return "—" if x is None else f"{x:g}" if isinstance(x, (int, float)) else str(x)
    regels = [f"Benchmark {v['oud']['save']} ({v['oud']['datum']}) → {v['nieuw']['save']} ({v['nieuw']['datum']})", "",
              "| categorie | metriek | oud | nieuw | verschil | oordeel |", "|---|---|---|---|---|---|"]
    for r in v["rijen"]:
        oordeel = r["oordeel"] or ("" if r["sleutel"] == "gespeeld" else "geen eerdere FM-meting" if r["bron"] == "mod"
                                   else "geen gegevens")
        regels.append(f"| {r['categorie']} | {r['omschrijving']} | {f(r['oud'])} | {f(r['nieuw'])} | "
                      f"{'' if r['verschil'] is None else format(r['verschil'], '+g')} | {oordeel} |")
    no, nn = v.get("niveau_oud") or {}, v.get("niveau_nieuw") or {}
    if nn:
        regels += ["", "| niveau (0-100) | oud | nieuw | verschil |", "|---|---|---|---|"]
        for c in GEWICHT:
            a_, b_ = no.get("categorieen", {}).get(c), nn.get("categorieen", {}).get(c)
            regels.append(f"| {c} ({GEWICHT[c]}%) | {f(a_)} | {f(b_)} | "
                          f"{'' if a_ is None or b_ is None else format(b_ - a_, '+g')} |")
        if no.get("dekking") != nn.get("dekking") and no.get("totaal_gedeeld") is not None:
            regels.append(f"| totaal over gedeelde categorieën | {no['totaal_gedeeld']} | {nn['totaal_gedeeld']} | "
                          f"{format(nn['totaal_gedeeld'] - no['totaal_gedeeld'], '+g')} |")
        regels.append(f"| **totaal** | **{f(no.get('totaal'))}** (dekking {f(no.get('dekking'))}%) | "
                      f"**{f(nn.get('totaal'))}** (dekking {f(nn.get('dekking'))}%) | "
                      f"{'' if no.get('totaal') is None or nn.get('totaal') is None else format(nn['totaal'] - no['totaal'], '+g')} |")
    regels += ["", "Per categorie: " + "; ".join(f"{k} {c['beter']} beter / {c['slechter']} slechter"
                                                 for k, c in v["per_categorie"].items()),
               f"Vooruitgang: {v['score']}% van de gemeten punten verbeterd", "", "Leerpunten:"]
    regels += [f"- {x}" for x in v["leerpunten"]] or ["- geen"]
    return "\n".join(regels)


def opvolger(m: dict, slot: str) -> dict | None:
    """Jong toptalent (≤ 23 jaar, PA ≥ 180) dat natuurlijk is op dit slot, nog niet in de basis-11 staat en
    hoogstens 15 CA onder de huidige basisspeler zit: daar niet kopen maar hem laten spelen (Richard 29 okt:
    Nesta, PA 186, kan linksback; CA 140 nog net onder Bogarde 144)."""
    codes = dict((s, c) for s, c in reversed(SLOTS))[slot]
    basis = {}
    for r in (m.get("uitleg") or {}).get("basis11") or []:
        sl, rest = r.split(": ", 1); naam, ca = rest.rsplit(" ", 1)
        basis[naam] = (sl, int(ca))
    nu = min((ca for naam, (sl, ca) in basis.items() if sl == slot), default=0)
    kand = [s for s in m.get("selectie") or [] if (s.get("leeftijd") or 99) <= 23 and s.get("pa", 0) >= 180
            and s["naam"] not in basis and s.get("ca", 0) >= nu - 15
            and max(((s.get("posities") or {}).get(c, 0) for c in codes), default=0) >= 15]
    return max(kand, key=lambda s: s["pa"]) if kand else None


def zwakste_basis(u: dict, n: int = 2, m: dict | None = None) -> list[tuple[str, str, int]]:
    """De n zwakste plekken van de basis-11: (slot, naam, CA). Richard 27 okt: daar een speler kopen die meteen
    beter is (Nedvěd op LV voor Cocu 150); de beste speler per positie wees de verkeerde plekken aan (RB/CV).
    Met m: plekken waar al een jong toptalent klaarstaat (opvolger) slaan we over."""
    rijen = []
    for r in u.get("basis11") or []:
        slot, rest = r.split(": ", 1)
        naam, ca = rest.rsplit(" ", 1)
        if m is not None and opvolger(m, slot):
            continue
        rijen.append((slot, naam, int(ca)))
    return sorted(rijen, key=lambda x: x[2])[:n]


def acties(m: dict) -> dict:
    """Machineleesbare actiepunten uit een meting, voor de routines (werving, praise, staf, verlengen).
    Wordt bij elke meting met FM-punten naar data/benchmark/acties.json geschreven."""
    u, w = m["uitleg"], m["waarden"]
    codes = {}
    for slot, c in SLOTS:
        codes.setdefault(slot, c)
    pos = u.get("ca_positie_gem") or {}
    zwak = sorted(pos.items(), key=lambda kv: int(kv[1].rsplit(" ", 1)[1]))[:2]
    ontbreekt = [g for g in POSGROEP if g not in pos]
    fm = m.get("fm") or {}
    rel = fm.get("relaties") or {}
    tv = (fm.get("tevredenheid") or {}).get("spelers") or {}
    from autofm.mod.fmmeting import CAT_ATTR, STERCAT, TEVREDEN
    st = fm.get("sterren") or {}
    return {
        "datum": m["datum"], "save": m["save"],
        # werving: zwakste posities (groep → FM-positiecodes) eerst
        "werving_posities": {g: POSGROEP[g] for g in ontbreekt + [g for g, _ in zwak]},
        # versterking: zwakste plekken van de basis-11 → wie daar natuurlijk is én meer CA heeft, gaat voor
        "versterking": {slot: {"codes": codes[slot], "naam": naam, "ca": ca} for slot, naam, ca in zwakste_basis(u, m=m)},
        # opvolgers: jonge toptalenten op een zwakke plek → speeltijd (rotatie), niet kopen
        "opvolgers": {slot: o["naam"] for slot, *_ in zwakste_basis(u, n=11) if (o := opvolger(m, slot))},
        # praise met lagere drempel: band met de manager niet (zeer) close
        "band_laag": [n for n, v in rel.items() if v not in ("Very Close", "Close")],
        "ongelukkig": [n for n, v in tv.items() if v not in TEVREDEN and v != "-"],
        # staf: trainingscategorieën onder 5 sterren → gezocht attribuut (Coaching-weergave)
        "staf_zoek": {c: CAT_ATTR[c] for c in sorted((c for c in STERCAT if c in st), key=lambda c: st[c])
                      if st[c] < 5},
        "staf_verlengen": u.get("staf_kort_contract") or [],
        "kort_contract": u.get("kort_contract") or [],
        "niveau": m.get("niveau"),
    }


def schrijf_acties(m: dict):
    if m.get("fm"):
        ACTIES.parent.mkdir(parents=True, exist_ok=True)
        ACTIES.write_text(json.dumps(acties(m), ensure_ascii=False, indent=1), encoding="utf-8")


def lees_acties() -> dict:
    try:
        return json.loads(ACTIES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def vorige(c, datum: str, minimaal=datetime.timedelta(days=150)) -> dict | None:
    """De laatste opgeslagen meting van minstens ~5 maanden vóór 'datum' (de vergelijkingsbasis)."""
    grens = (datetime.date.fromisoformat(datum) - minimaal).isoformat()
    r = c.execute("select meting from benchmarks where datum <= ? order by datum desc limit 1", (grens,)).fetchone()
    return json.loads(r[0]) if r else None


def main():
    a = argparse.ArgumentParser()
    a.add_argument("saves", nargs="+", help="één save (meting) of twee (oud, nieuw)")
    a.add_argument("--carriere", default="", help="archief voor 'opnieuw gespeeld' (standaard uit config/regie.json)")
    a.add_argument("--opslaan", action="store_true", help="metingen en vergelijking in het archief zetten")
    a.add_argument("--fm", default="", help="sleutel van de mod: de laatste save meten mét FM (moet geladen zijn)")
    a.add_argument("--fm-oud", default="", help="JSON van een eerdere FM-meting (fmmeting) bij de oude save")
    a.add_argument("--fm-nieuw", default="", help="JSON van een FM-meting bij de (laatste) save, in plaats van --fm")
    x = a.parse_args()
    from autofm.mod.afstand import instellingen
    from autofm.mod.speel import GAMES
    carriere = x.carriere or instellingen().get("carriere") or None
    pad = [s if s.endswith(".fm") else str(GAMES / f"{s}.fm") for s in x.saves]
    fm = None
    if x.fm:
        from autofm.mod import fmmeting
        from autofm.mod.client import Mod
        print("FM-meting (geladen spel)…")
        fm = fmmeting.meet(Mod(x.fm))
    if x.fm_nieuw:
        fm = json.loads(pathlib.Path(x.fm_nieuw).read_text(encoding="utf-8"))
    fm_oud = json.loads(pathlib.Path(x.fm_oud).read_text(encoding="utf-8")) if x.fm_oud else None
    if len(pad) == 1:
        m = meet(pad[0], carriere=carriere, fm=fm)
        print(json.dumps({k: m[k] for k in ("save", "datum", "waarden", "niveau", "uitleg")}, ensure_ascii=False, indent=1))
        if x.opslaan and carriere:
            from autofm.mod import archief
            c = archief.db(carriere)
            o = vorige(c, m["datum"])
            archief.benchmark(c, m, vergelijk(o, m) if o else None)
        return
    oud = meet(pad[0], carriere=carriere, fm=fm_oud)
    nieuw = meet(pad[1], van=datetime.date.fromisoformat(oud["datum"]), carriere=carriere, fm=fm)
    from autofm.mod import archief, plan as planmod
    c = archief.db(carriere) if carriere else None
    vp = planmod.vorig_plan(c, nieuw["datum"]) if c else None
    v = vergelijk(oud, nieuw, vp)
    print(tekst(v))
    pl = planmod.maak_plan(nieuw, v)
    print()
    print(planmod.tekst(pl, nieuw["uitleg"].get("plan")))
    if x.opslaan and c:
        archief.benchmark(c, oud); archief.benchmark(c, nieuw, v)
        pad_ = planmod.bewaar(c, pl, nieuw["uitleg"].get("plan"))
        print(f"opgeslagen in data/archief/{carriere}.sqlite en {pad_}")


if __name__ == "__main__":
    main()
