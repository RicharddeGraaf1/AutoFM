"""Dagboek per carrière (Richard, 22 okt): alle updates, besluiten en benchmarkresultaten terug te lezen in één
markdown, met uitleg. Gemaakt uit het archief (data/archief/<carrière>.sqlite): uitslagen, besluiten, benchmarks,
plannen en notities (soort 'notitie': toelichting van de bot bij problemen en keuzes).

    python -m autofm.mod.dagboek [--carriere "<naam>"]      → data/dagboek/<carrière>.md

De regie schrijft het opnieuw na elke benchmark en aan het eind van elke sessie.
"""
import collections
import datetime
import json
import pathlib
import sqlite3

UIT = pathlib.Path(__file__).resolve().parents[2] / "data" / "dagboek"
MAANDEN = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
           "november", "december"]
KOP = {"transfer": "Transfers", "verkoop": "Verkoop", "verlenging": "Contracten", "contract": "Contracten",
       "staf": "Staf", "jeugd": "Jeugdlichting", "verhuur": "Verhuur", "notitie": "Notities", "meting": "Metingen"}


def notitie(c, datum: str, tekst: str, onderwerp: str = ""):
    """Toelichting in het dagboek (bv. een probleem en hoe het is opgelost)."""
    from autofm.mod.archief import besluit
    besluit(c, datetime.datetime.now().isoformat(timespec="seconds"), datum, "notitie", onderwerp, tekst)


def _maand(d: str) -> str:
    j, m = int(d[:4]), int(d[5:7])
    return f"{MAANDEN[m - 1]} {j}"


def maak(c: sqlite3.Connection, naam: str) -> str:
    uitslagen = c.execute("select datum, team, tegenstander, competitie, voor, tegen, pogingen from uitslagen "
                          "order by datum").fetchall()
    besluiten = c.execute("select datum, soort, speler, inhoud, reden from besluiten where datum != '' "
                          "order by datum, tijd").fetchall()
    bench = {d: (json.loads(m), json.loads(v) if v else None)
             for d, m, v in c.execute("select datum, meting, vergelijking from benchmarks order by datum")}
    try:
        plannen = {d: json.loads(j) for d, j in c.execute("select datum, json from plannen order by datum")}
    except sqlite3.OperationalError:
        plannen = {}
    maanden = sorted({r[0][:7] for r in uitslagen} | {r[0][:7] for r in besluiten} | {d[:7] for d in bench},
                     reverse=True)
    regels = [f"# Dagboek — {naam}", "",
              f"*Bijgewerkt {datetime.datetime.now():%d-%m-%Y %H:%M}. Nieuwste maand bovenaan. Gemaakt uit het "
              f"archief; uitleg bij de benchmark: docs/BENCHMARK.md.*", ""]
    # laatste benchmark bovenaan: in één oogopslag
    if bench:
        d = max(bench)
        m, v = bench[d]
        n = m.get("niveau") or {}
        regels += [f"**Laatste benchmark ({d}, {m.get('save')}): totaal {n.get('totaal')}** — "
                   + " · ".join(f"{k} {w}" for k, w in (n.get("categorieen") or {}).items()), ""]
    for mnd in maanden:
        regels += [f"## {_maand(mnd + '-01')}", ""]
        u = [r for r in uitslagen if r[0].startswith(mnd)]
        if u:
            per_team = collections.defaultdict(list)
            for r in u:
                per_team[r[1]].append(r)
            for team, rs in per_team.items():
                w = sum(r[4] > r[5] for r in rs); g = sum(r[4] == r[5] for r in rs); v_ = len(rs) - w - g
                opnieuw = [r for r in rs if (r[6] or 1) > 1]
                regels.append(f"**{team}:** {len(rs)} wedstrijden, {w}W {g}G {v_}V, doelsaldo "
                              f"{sum(r[4] - r[5] for r in rs):+d}"
                              + (f"; {len(opnieuw)}× opnieuw gespeeld" if opnieuw else ""))
                verloren = [r for r in rs if r[4] < r[5]]
                for r in verloren:
                    regels.append(f"- verloren {r[0]}: {r[4]}-{r[5]} tegen {r[2] or '?'} ({r[3] or '?'})")
            regels.append("")
        b = [r for r in besluiten if r[0].startswith(mnd)]
        afgewezen = [r for r in b if r[1] == "transfer" and r[3] == "bod afgewezen"]
        groepen = collections.defaultdict(list)
        for r in b:
            if r[1] in ("praise", "scouting", "werving", "verlenging_poging", "staf_poging", "meting") or r in afgewezen:
                continue
            groepen[KOP.get(r[1], r[1])].append(r)
        for kop in ["Notities", "Transfers", "Verkoop", "Contracten", "Staf", "Jeugdlichting", "Verhuur"]:
            if groepen.get(kop):
                regels.append(f"**{kop}**")
                for r in groepen[kop]:
                    regels.append(f"- {r[0]} · {r[2]}: {r[3]}" + (f" — *{r[4]}*" if r[4] else ""))
                regels.append("")
        if afgewezen:
            namen = sorted({r[2] for r in afgewezen})
            regels += [f"*Biedingen op eigen spelers afgewezen ({len(afgewezen)}×): {', '.join(namen)}.*", ""]
        praise = [r for r in b if r[1] == "praise"]
        if praise:
            regels += [f"*Praise: {len(praise)}× ({', '.join(sorted({r[2] for r in praise})[:12])}"
                       f"{' …' if len({r[2] for r in praise}) > 12 else ''}).*", ""]
        for d in sorted((d for d in bench if d.startswith(mnd)), reverse=True):
            m, v = bench[d]
            n = m.get("niveau") or {}
            regels += [f"### Benchmark {d} ({m.get('save')})", "",
                       f"Totaal **{n.get('totaal')}** (dekking {n.get('dekking')}%): "
                       + " · ".join(f"{k} {w}" for k, w in (n.get("categorieen") or {}).items())]
            if v:
                no = v.get("niveau_oud") or {}
                regels.append(f"t.o.v. {v['oud']['datum']}: {no.get('totaal')} → {n.get('totaal')}; "
                              f"vooruitgang: {v.get('score')}% van de punten beter.")
                bt = [r for r in v["rijen"] if r.get("oordeel") in ("beter", "slechter")]
                if bt:
                    regels.append("")
                    regels += [f"- {'⬆️' if r['oordeel'] == 'beter' else '⬇️'} {r['omschrijving']}: "
                               f"{r['oud']} → {r['nieuw']}" for r in bt]
                if v.get("leerpunten"):
                    regels += ["", "Leerpunten:"] + [f"- {x}" for x in v["leerpunten"]]
            pl = plannen.get(d)
            if pl:
                tv = pl.get("toetsing_vorig")
                if tv and tv.get("doelen"):
                    regels += ["", f"Vorig plan ({tv['plan_van']}): **{tv['pct']}% gehaald** — "
                               + ", ".join(f"{x['omschrijving']} {'✅' if x['gehaald'] else '❌'}" for x in tv["doelen"])]
                regels += ["", f"**Plan tot de volgende meting** (doel totaal ≥ {pl.get('niveau_doel')}):", ""]
                regels += [f"- {x['omschrijving']}: {x['nu']} → {x['richting']} {x['doel']}" for x in pl["doelen"]]
                regels += ["", "Acties:"] + [f"{i}. {x['wat']}" for i, x in enumerate(pl["acties"], 1)]
            regels.append("")
    return "\n".join(regels)


def schrijf(naam: str) -> pathlib.Path:
    from autofm.mod.archief import db
    c = db(naam)
    UIT.mkdir(parents=True, exist_ok=True)
    pad = UIT / f"{naam}.md"
    pad.write_text(maak(c, naam), encoding="utf-8")
    return pad


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("--carriere", default="")
    x = a.parse_args()
    from autofm.mod.afstand import instellingen
    print(schrijf(x.carriere or instellingen().get("carriere") or "Autonoom test"))
