"""Archief per carrière (docs/AUTONOOM_PLAN.md §8): uitslagen, besluiten en clubmodel-snapshots per seizoen,
bewaard in data/archief/<carrière>.sqlite. De telefoonpagina toont het met een seizoenskiezer.

Seizoen = 1 juli t/m 30 juni ("2025/26"). Carrière = naam van de save zonder volgnummer
("Richard - AjaxNL - AutoFM4" → "Richard - AjaxNL - AutoFM"), of instelling 'carriere' in config/regie.json.

    python -m autofm.mod.archief --importeer      # bestaande logs/mod_beslissingen.jsonl inlezen
"""
import datetime
import json
import pathlib
import re
import sqlite3

MAP = pathlib.Path(__file__).resolve().parents[2] / "data" / "archief"
SCHEMA = """
create table if not exists uitslagen (datum text, seizoen text, team text, tegenstander text, competitie text,
    thuis text, voor int, tegen int, pogingen int, unique (datum, team));
create table if not exists besluiten (tijd text, datum text, seizoen text, soort text, speler text, inhoud text,
    reden text, unique (tijd, soort, speler, inhoud));
create table if not exists snapshots (datum text primary key, seizoen text, json text);
create table if not exists benchmarks (datum text primary key, seizoen text, save text, meting text, vergelijking text);
"""
from autofm.mod import club as _club
TEAMS = {_club.AJAX: "Ajax", **({_club.NEDERLAND: "Nederland"} if _club.NEDERLAND else {})}


def seizoen(d) -> str:
    if isinstance(d, str):
        d = datetime.date.fromisoformat(d[:10])
    j = d.year if d.month >= 7 else d.year - 1
    return f"{j}/{(j + 1) % 100:02d}"


def carriere(save: str) -> str:
    return re.sub(r"\s*\d+$", "", pathlib.Path(save).stem if save.endswith(".fm") else save).strip() or "carriere"


def db(naam: str) -> sqlite3.Connection:
    MAP.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(MAP / f"{naam}.sqlite")
    c.executescript(SCHEMA)
    return c


def uitslag(c, datum, team, voor, tegen, pogingen=1, tegenstander="", competitie="", thuis=""):
    team = TEAMS.get(team, team) if isinstance(team, int) else team
    c.execute("insert or replace into uitslagen values (?,?,?,?,?,?,?,?,?)",
              (str(datum)[:10], seizoen(datum), str(team), tegenstander, competitie, thuis, voor, tegen, pogingen))
    c.commit()


def besluit(c, tijd, datum, soort, speler="", inhoud="", reden=""):
    c.execute("insert or ignore into besluiten values (?,?,?,?,?,?,?)",
              (tijd, str(datum)[:10] if datum else "", seizoen(datum) if datum else "", soort, speler, inhoud, reden))
    c.commit()


def snapshot(c, model: dict):
    d = model["speldatum"]
    c.execute("insert or replace into snapshots values (?,?,?)", (d, seizoen(d), json.dumps(model, ensure_ascii=False)))
    c.commit()


def benchmark(c, meting: dict, vergelijking: dict | None = None):
    """Benchmarkmeting (autofm/mod/benchmark.py), eventueel met de vergelijking met de vorige meting."""
    d = meting["datum"]
    c.execute("insert or replace into benchmarks values (?,?,?,?,?)",
              (d, seizoen(d), meting["save"], json.dumps(meting, ensure_ascii=False),
               json.dumps(vergelijking, ensure_ascii=False) if vergelijking else None))
    c.commit()


def vastleggen(c, r: dict):
    """Eén regel uit het beslissingenlog (speel.log) in het archief zetten, als die er thuishoort."""
    soort, t, d = r.get("soort"), r.get("t", ""), r.get("datum")
    if soort == "uitslag" and d:
        info = r.get("info") or [{}] * len(r.get("uitslagen", []))
        for (team, voor, tegen), i in zip(r.get("uitslagen", []), info):
            uitslag(c, d, team, voor, tegen, r.get("pogingen", 1), i.get("tegenstander", ""),
                    i.get("competitie", ""), i.get("thuis", ""))
    elif soort == "contract" and d:
        besluit(c, t, d, "contract", r.get("speler", ""), r.get("uitkomst", ""))
    elif soort == "praise" and d and r.get("spelers"):
        for s in r["spelers"]:
            besluit(c, t, d, "praise", s.split(" (")[0], s)
    elif soort == "scouting" and d:
        besluit(c, t, d, "scouting", r.get("speler", ""), r.get("uitkomst", ""))
    elif soort in ("transfer", "verlenging", "verkoop", "verhuur", "jeugd", "meting", "staf") and d:   # fase C/D
        besluit(c, t, d, soort, r.get("speler", ""), r.get("inhoud", ""), r.get("reden", ""))


def seizoenen(c) -> list[str]:
    rij = c.execute("select seizoen from uitslagen union select seizoen from besluiten where seizoen != '' "
                    "union select seizoen from snapshots union select seizoen from benchmarks order by 1 desc").fetchall()
    return [r[0] for r in rij]


def overzicht(c, sz: str) -> dict:
    """Alles van één seizoen + het seizoensverslag."""
    u = [dict(zip(("datum", "team", "tegenstander", "competitie", "thuis", "voor", "tegen", "pogingen"), r))
         for r in c.execute("select datum, team, tegenstander, competitie, thuis, voor, tegen, pogingen from uitslagen "
                            "where seizoen=? order by datum desc", (sz,))]
    b = [dict(zip(("datum", "soort", "speler", "inhoud", "reden"), r))
         for r in c.execute("select datum, soort, speler, inhoud, reden from besluiten where seizoen=? "
                            "order by datum desc, tijd desc", (sz,))]
    verslag = {"teams": {}}
    for x in u:
        t = verslag["teams"].setdefault(x["team"], {"gespeeld": 0, "W": 0, "G": 0, "V": 0, "voor": 0, "tegen": 0,
                                                     "opnieuw": 0})
        t["gespeeld"] += 1; t["voor"] += x["voor"]; t["tegen"] += x["tegen"]
        t["W" if x["voor"] > x["tegen"] else "G" if x["voor"] == x["tegen"] else "V"] += 1
        t["opnieuw"] += (x["pogingen"] or 1) > 1
    verslag["besluiten"] = {s: sum(1 for x in b if x["soort"] == s) for s in sorted({x["soort"] for x in b})}
    snaps = c.execute("select datum, json from snapshots where seizoen=? order by datum", (sz,)).fetchall()
    if snaps:
        eerste, laatste = json.loads(snaps[0][1]), json.loads(snaps[-1][1])
        begin = {s["naam"]: s for s in eerste["spelers"]}
        groei = []
        for s in laatste["spelers"]:
            if s["naam"] in begin and len(snaps) > 1:
                groei.append({"naam": s["naam"], "leeftijd": s.get("leeftijd"), "ca_van": begin[s["naam"]]["ca"],
                              "ca": s["ca"], "pa": s["pa"]})
        groei.sort(key=lambda g: -(g["ca"] - g["ca_van"]))
        verslag["ontwikkeling"] = {"van": snaps[0][0], "tot": snaps[-1][0], "spelers": groei[:15]}
        verslag["selectie"] = {
            "spelers": len(laatste["spelers"]),
            "nederlanders": sum(1 for s in laatste["spelers"] if s.get("nationaliteit_code") == 158),
            "model_citizens": [s["naam"] for s in laatste["spelers"]
                               if s.get("persoonlijkheid_afgeleid") == "Model Citizen"]}
    bm = []
    for d, mt, vg in c.execute("select datum, meting, vergelijking from benchmarks where seizoen=? order by datum desc",
                               (sz,)):
        m, v = json.loads(mt), json.loads(vg) if vg else None
        bm.append({"datum": d, "save": m.get("save"), "niveau": m.get("niveau"), "fm": "fm" in m,
                   "vergelijking": {"oud": v["oud"], "niveau_oud": v.get("niveau_oud"), "leerpunten": v["leerpunten"],
                                    "score": v["score"],
                                    "rijen": [{k: r.get(k) for k in ("categorie", "omschrijving", "oud", "nieuw",
                                                                     "oordeel")} for r in v["rijen"]]} if v else None,
                   "waarden": m.get("waarden")})
    plan = None
    try:
        r = c.execute("select json from plannen where datum >= ? and datum <= ? order by datum desc limit 1",
                      (f"{sz[:4]}-07-01", f"{int(sz[:4]) + 1}-06-30")).fetchone()
        plan = json.loads(r[0]) if r else None
    except sqlite3.OperationalError:
        pass
    return {"seizoen": sz, "uitslagen": u, "besluiten": b, "verslag": verslag, "benchmarks": bm, "plan": plan}


def importeer(c, log: pathlib.Path) -> int:
    n = 0
    for regel in log.read_text(encoding="utf-8").splitlines():
        try:
            vastleggen(c, json.loads(regel)); n += 1
        except (ValueError, KeyError, TypeError):
            pass
    return n


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("--carriere", default="")
    a.add_argument("--importeer", action="store_true")
    x = a.parse_args()
    from autofm.mod.afstand import instellingen, laatste_save
    naam = x.carriere or instellingen().get("carriere") or carriere(instellingen()["save"] or laatste_save())
    c = db(naam)
    if x.importeer:
        from autofm.mod.speel import LOG
        importeer(c, LOG)
    print(naam, {sz: overzicht(c, sz)["verslag"]["teams"] for sz in seizoenen(c)})
