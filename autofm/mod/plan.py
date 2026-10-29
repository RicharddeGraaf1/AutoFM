"""Plan na elke benchmark (Richard, 22 okt): doelen voor de volgende meting met concrete getallen, en per doel de
acties waarmee de bot ze wil halen. De volgende benchmark toetst de doelen ('plan_gehaald', categorie
management). Opslag: tabel 'plannen' in het archief, data/benchmark/plan-<datum>.md en data/benchmark/acties.json
(die lezen de routines: werving, praise, staf).

Uitgangspunt: natuurlijke groei en goede uitslagen zijn niet genoeg; elk doel vraagt een verbetering die
alleen met ingrijpen haalbaar is (aanwinsten, staf, verlengen, gesprekken).
"""
import datetime
import json
import pathlib

UIT = pathlib.Path(__file__).resolve().parents[2] / "data" / "benchmark"


def _w(m, k):
    return (m.get("waarden") or {}).get(k)


def maak_plan(m: dict, v: dict | None = None) -> dict:
    """Doelen en acties voor de periode na meting m (v = de vergelijking met de vorige meting)."""
    from autofm.mod.benchmark import POSGROEP, acties as basis_acties, niveau
    w, u = m["waarden"], m["uitleg"]
    a = basis_acties(m)
    doelen, acties = [], []

    def doel(sleutel, oms, nu, waarde, richting=">=", acties_=()):
        if nu is None:
            return
        doelen.append({"sleutel": sleutel, "omschrijving": oms, "nu": nu, "doel": round(waarde, 1),
                       "richting": richting, "acties": list(acties_)})

    def actie(id_, wat, routine, waarom):
        acties.append({"id": id_, "wat": wat, "routine": routine, "waarom": waarom})
        return id_

    sel = m.get("selectie") or []
    grens_ca = sorted((s["ca"] for s in sel), reverse=True)[:15][-1] if len(sel) >= 15 else None
    grens_pa = round(sum(sorted((s["pa"] for s in sel), reverse=True)[:30]) / 30) if len(sel) >= 30 else None
    from autofm.mod.benchmark import SLOTS, zwakste_basis
    codes = {}
    for slot, c in SLOTS:
        codes.setdefault(slot, c)

    # 1. management: aanwinsten en meerwaarde (de kern van Richards kritiek: geen transfers in januari)
    w1 = actie("werving", f"Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de "
                          f"transferperiode; doel: aanwinsten met CA ≥ {grens_ca} of PA ≥ {grens_pa}",
               "transfers.werf_ronde / transfers.ronde", "selectie moet sterker worden dan natuurlijke groei")
    pos_acties = []
    for slot, naam, ca in zwakste_basis(u, m=m):
        # Richard 27 okt: kopen voor de zwakste plek van de basis-11, niet voor de zwakste 'beste per positie'
        pos_acties.append(actie(f"basis-{slot}", f"basis {slot}: speler kopen die natuurlijk is op "
                                                 f"{'/'.join(codes[slot])} met CA ≥ {ca + 3} en PA ≥ 175 (nu {naam}, {ca})",
                                "transfers.kandidaten (versterking uit acties.json)", "zwakste plekken basis-11"))
        doel(f"basis:{slot}", f"basis {slot} (CA)", ca, ca + 3, ">=", [pos_acties[-1]])
    doel("aanwinsten", "kwaliteitsaanwinsten in de periode", w.get("aanwinsten", 0), 2, ">=", [w1] + pos_acties)
    doel("meerwaarde", "CA beste 15 boven natuurlijke groei", w.get("meerwaarde"), 1.0, ">=", [w1])

    # 2. ontwikkeling en toekomst
    w2 = actie("talent", f"Talenten ≤ 21 jaar met PA ≥ {grens_pa} halen of houden; youth intake: PA > 110 en "
                         f"Model Citizens tekenen", "transfers.kandidaten / routines.youth_intake",
               "PA van de selectie staat stil")
    doel("pa_top30", "gem. PA beste 30", w.get("pa_top30"), (w.get("pa_top30") or 0) + 1, ">=", [w2])
    doel("pa_top20_ned", "gem. PA beste 20 Nederlanders", w.get("pa_top20_ned"), (w.get("pa_top20_ned") or 0) + 1,
         ">=", [w2])
    w3 = actie("karakter", "Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge "
                           "Professionalism", "transfers.kandidaten", "persoonlijkheid van de selectie")
    doel("model_citizens", "Model Citizens", w.get("model_citizens"), (w.get("model_citizens") or 0) + 1, ">=", [w3])
    from autofm.mod.routines import geheugen as rgeheugen
    weg = set((rgeheugen().get("verkoopbelofte") or {})) | set((rgeheugen().get("verkopen") or {}))
    kort = [k for k in (a.get("kort_contract") or []) if k.split(" (")[0] not in weg]   # verkochten niet verlengen
    w4 = actie("verlengen", "Verlengronde: " + (", ".join(kort) if kort else "kern op ≥ 3 seizoenen houden"),
               "contract.verleng_ronde", "CA × contractjaren")
    doel("ca_contract", "CA × contractjaren (beste 25)", w.get("ca_contract"), w.get("ca_contract") or 0, ">=", [w4])

    if w.get("basis11") is not None:
        doel("basis11", "gem. CA basis-11", w["basis11"], w["basis11"] + 1, ">=", [w1] + pos_acties)
    if w.get("overtollig") is not None:
        w9 = actie("opschonen", "Selectie opschonen: overtollige spelers (buiten beste 30 CA én PA, ≥ 18 jr) verkopen, "
                                "verhuren of laten gaan", "nog handmatig/fase B", "selectiebalans")
        doel("overtollig", "overtollige spelers", w["overtollig"], max(0, w["overtollig"] - 3), "<=", [w9])

    # 3. staf en club
    zoek = a.get("staf_zoek") or {}
    w5 = actie("staf", "Stafronde: coaches 'Very Good'+ in " + ", ".join(sorted(set(zoek.values())) or ["-"])
               + "; daarna de assistent laten verdelen", "staf.staf_ronde", "trainingssterren en stafkwaliteit")
    if w.get("training_sterren") is not None:
        doel("training_sterren", "gem. trainingssterren", w["training_sterren"],
             min(5.0, w["training_sterren"] + 0.3), ">=", [w5])
        doel("staf_ca", "stafkwaliteit (1-20)", w.get("staf_ca"), (w.get("staf_ca") or 0) + 0.5, ">=", [w5])
    if w.get("stafbezetting") is not None:
        doel("stafbezetting", "stafbezetting (%)", w["stafbezetting"], min(100, w["stafbezetting"] + 10), ">=", [w5])

    # 4. tevredenheid
    band, ongel = a.get("band_laag") or [], a.get("ongelukkig") or []
    if _w(m, "zeer_close") is not None:
        w6 = actie("band", "Praise vanaf trainingsrating 7,0 voor: " + (", ".join(band) or "-"), "routines.praise",
                   "band met de manager")
        doel("zeer_close", "spelers zeer close met de manager", w["zeer_close"], min(22, w["zeer_close"] + 2), ">=",
             [w6])
    if _w(m, "ongelukkig") is not None:
        w7 = actie("ongelukkig", "Ongelukkige spelers: " + (", ".join(ongel) or "-")
                   + " → reden lezen; speeltijd → rotatie of verhuur; anders verkopen", "nog handmatig/fase B",
                   "ongelukkige spelers")
        doel("ongelukkig", "ongelukkige spelers", w["ongelukkig"], max(0, w["ongelukkig"] - 1), "<=", [w7])

    # 5. prestatie vasthouden
    if w.get("pogingen_pw") is not None:
        w8 = actie("rotatie", "Rotatie zoals nu; topduels en interlands beste elf", "routines.rotatie",
                   "prestatie vasthouden")
        doel("pogingen_pw", "simulaties per wedstrijd tot winst/gelijk", w["pogingen_pw"],
             max(1.0, min(w["pogingen_pw"], 1.3)), "<=", [w8])

    n = m.get("niveau") or niveau(m)
    return {"datum": m["datum"], "save": m["save"], "gemaakt": datetime.datetime.now().isoformat(timespec="seconds"),
            "niveau_nu": n.get("totaal"), "niveau_doel": (n.get("totaal") or 0) + 3,
            "doelen": doelen, "acties": acties, "routines": a}


def waarde(m: dict, sleutel: str):
    if sleutel.startswith("basis:"):
        slot = sleutel.split(":", 1)[1]
        cas = [int(r.rsplit(" ", 1)[1]) for r in (m.get("uitleg") or {}).get("basis11") or []
               if r.split(": ", 1)[0] == slot]
        return min(cas) if cas else None
    if sleutel.startswith("positie:"):
        t = (m.get("uitleg") or {}).get("ca_positie_gem", {}).get(sleutel.split(":", 1)[1])
        return int(t.rsplit(" ", 1)[1]) if t else None
    return _w(m, sleutel)


def toets(plan: dict, m: dict) -> dict:
    """Welke doelen van 'plan' zijn bij meting m gehaald?"""
    uit = []
    for d in plan.get("doelen", []):
        v = waarde(m, d["sleutel"])
        if v is None:
            continue
        ok = v >= d["doel"] if d["richting"] == ">=" else v <= d["doel"]
        uit.append({"sleutel": d["sleutel"], "omschrijving": d["omschrijving"], "doel": d["doel"], "nu": v,
                    "richting": d["richting"], "gehaald": ok})
    pct = round(100 * sum(x["gehaald"] for x in uit) / len(uit)) if uit else None
    return {"plan_van": plan.get("datum"), "doelen": uit, "pct": pct}


def tekst(p: dict, toetsing: dict | None = None) -> str:
    regels = [f"## Plan na de benchmark van {p['datum']} ({p['save']})", "",
              f"Niveau nu {p['niveau_nu']} → doel volgende meting ≥ {p['niveau_doel']}", ""]
    if toetsing and toetsing.get("doelen"):
        regels += [f"**Vorig plan ({toetsing['plan_van']}): {toetsing['pct']}% van de doelen gehaald**", "",
                   "| doel | gevraagd | gehaald? |", "|---|---|---|"]
        regels += [f"| {d['omschrijving']} | {d['richting']} {d['doel']:g} (nu {d['nu']:g}) | "
                   f"{'✅' if d['gehaald'] else '❌'} |" for d in toetsing["doelen"]]
        regels.append("")
    regels += ["| doel | nu | volgende meting |", "|---|---|---|"]
    regels += [f"| {d['omschrijving']} | {d['nu']:g} | {d['richting']} {d['doel']:g} |" for d in p["doelen"]]
    regels += ["", "**Acties**", ""]
    regels += [f"{i}. {x['wat']} — *{x['routine']}*" for i, x in enumerate(p["acties"], 1)]
    return "\n".join(regels)


def bewaar(c, p: dict, toetsing: dict | None = None) -> pathlib.Path:
    """In het archief (tabel plannen), als markdown en als acties.json voor de routines."""
    c.execute("create table if not exists plannen (datum text primary key, save text, json text, tekst text)")
    md = tekst(p, toetsing)
    c.execute("insert or replace into plannen values (?,?,?,?)",
              (p["datum"], p["save"], json.dumps({**p, "toetsing_vorig": toetsing}, ensure_ascii=False), md))
    c.commit()
    UIT.mkdir(parents=True, exist_ok=True)
    pad = UIT / f"plan-{p['datum']}.md"
    pad.write_text(md, encoding="utf-8")
    (UIT / "acties.json").write_text(json.dumps({**p["routines"], "plan": p["acties"]}, ensure_ascii=False,
                                                indent=1), encoding="utf-8")
    return pad


def vorig_plan(c, datum: str) -> dict | None:
    try:
        r = c.execute("select json from plannen where datum < ? order by datum desc limit 1", (datum,)).fetchone()
    except Exception:
        return None
    return json.loads(r[0]) if r else None
