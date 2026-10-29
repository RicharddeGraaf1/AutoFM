"""Vergelijkt twee replay-traces op beslissingen (niet op tijdstempels).

Fase 2 van docs/TRACER_PLAN.md eist dat een refactor het gedrag niet
verandert. Deze diff maakt dat toetsbaar: dezelfde frames moeten dezelfde
classificatie, tak, kliks en zoekuitkomsten opleveren.

Gebruik:  python tools/trace_diff.py voor.jsonl na.jsonl
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def kern(regel: dict) -> dict | None:
    """Alleen wat gedrag beschrijft; tijd, tellers en frames laten we los."""
    if "tick" not in regel:
        return None
    c = regel.get("classificatie", {})
    return {
        "scherm": c.get("label"),
        "bron": c.get("bron"),
        "tak": regel.get("tak"),
        "acties": [(a.get("soort"), a.get("wat") or a.get("stap"),
                    tuple(a.get("xy_norm") or ()))
                   for a in regel.get("acties", [])],
        "zoek": [(z["doel"], z["raak"], z.get("score")) for z in regel.get("zoek", [])],
        "meld": [m["tekst"][:40] for m in (regel.get("meld") or [])],
    }


def laad(p: str) -> list[dict]:
    uit = []
    for r in Path(p).read_text(encoding="utf-8").splitlines():
        k = kern(json.loads(r))
        if k is not None:
            uit.append(k)
    return uit


def main(a: str, b: str) -> int:
    va, vb = laad(a), laad(b)
    print(f"voor: {len(va)} ticks   na: {len(vb)} ticks")
    verschillen = 0
    for i in range(max(len(va), len(vb))):
        x = va[i] if i < len(va) else None
        y = vb[i] if i < len(vb) else None
        if x == y:
            continue
        verschillen += 1
        print(f"\n--- tick {i + 1} verschilt ---")
        for veld in ("scherm", "bron", "tak", "acties", "zoek", "meld"):
            xv = x.get(veld) if x else "(ontbreekt)"
            yv = y.get(veld) if y else "(ontbreekt)"
            if xv != yv:
                print(f"   {veld}:")
                print(f"      voor: {xv}")
                print(f"      na  : {yv}")
    if verschillen == 0:
        print("\nGEEN GEDRAGSVERSCHIL — identieke beslissingen.")
    else:
        print(f"\n{verschillen} tick(s) met verschil.")
    return 0 if verschillen == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
