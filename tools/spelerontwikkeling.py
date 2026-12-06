"""Spelerontwikkeling tussen twee saves (begin en eind van een run) als markdowntabel. FM hoeft niet te draaien.

    python tools/spelerontwikkeling.py "Claude - AjaxNL - 8 - start" "Claude - AjaxNL - 8" [--pa 150]

Leest alle spelers van de club (A-selectie, Jong Ajax, U19, verhuurd) met clubmodel.uit_save; toont iedereen met
PA >= --pa, plus wie er bij is gekomen of weg is. Let op: bij inkomende huurlingen zijn contract_tot/verhuurd die
van de moederclub (Nunes, run 8)."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from autofm.mod import clubmodel, kern  # noqa: E402

TEAMS = {"jeugd 5336": "Jong Ajax", "jeugd 25956": "Ajax U19"}       # interne teamindexen (FM27-save Ajax)
GAMES = Path.home() / "Documents/Sports Interactive/Football Manager 27/games"


def pad(naam: str) -> str:
    p = Path(naam)
    return str(p if p.suffix == ".fm" and p.exists() else GAMES / f"{naam.removesuffix('.fm')}.fm")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("begin"); ap.add_argument("eind")
    ap.add_argument("--pa", type=int, default=150)
    a = ap.parse_args()
    sa, sb = pad(a.begin), pad(a.eind)
    da, db_ = kern.speeldatum(sa), kern.speeldatum(sb)
    A = {r["volledig"]: r for r in clubmodel.uit_save(sa, nu=da)}
    B = clubmodel.uit_save(sb, nu=db_)
    print(f"Spelerontwikkeling {da} → {db_} (PA ≥ {a.pa})\n")
    print("| Speler | Lft | Team | PA | CA begin | CA eind | Δ | Contract tot |")
    print("|---|---|---|---|---|---|---|---|")
    for r in sorted(B, key=lambda r: (-r["pa"], -r["ca"])):
        if r["pa"] < a.pa:
            continue
        o = A.get(r["volledig"])
        d = f"{r['ca'] - o['ca']:+d}" if o else "nieuw"
        team = "verhuurd" if r.get("verhuurd") else TEAMS.get(r["team"], r["team"])
        print(f"| {r['naam']} | {r['leeftijd']} | {team} | {r['pa']} | {o['ca'] if o else '–'} | {r['ca']} | {d} | {r['contract_tot']} |")
    nieuw = [f"{r['naam']} ({r['pa']})" for r in B if r["volledig"] not in A]
    weg = [f"{n} ({r['pa']})" for n, r in A.items() if n not in {x["volledig"] for x in B}]
    print(f"\nNieuw: {', '.join(nieuw) or '–'}\n\nWeg: {', '.join(weg) or '–'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
