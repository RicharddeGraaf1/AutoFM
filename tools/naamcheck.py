"""Namen die gebruikt worden maar nergens bestaan — vóórdat de lus erop klapt.

Aanleiding (24/8): `_SCUM_TEKST` en `SCUM_MAX_SCANS` stonden wél in de code
maar waren nergens gedefinieerd. Allebei zitten ze op een pad dat pas geraakt
wordt als er écht een wedstrijd gespeeld is, dus `py_compile` was groen, drie
validatierondes waren groen, en de vierde — de eerste mét wedstrijd — klapte
om met een NameError. Precies het soort gat waar deze hele
tracer-/regressie-verbouwing tegen bedoeld is: niet-gedraaide paden zijn niet
bewezen.

Deze check gebruikt `symtable` (dezelfde scope-analyse die CPython zelf doet)
en kost milliseconden, dus hij kan vóór elke run.

Gebruik:  python tools/naamcheck.py [pad ...]      (default: autofm/)
Exitcode 1 als er iets gevonden is.
"""
from __future__ import annotations

import builtins
import io
import sys
from pathlib import Path
from symtable import SymbolTable, symtable

# Module-dunders bestaan altijd, maar staan nergens als toekenning.
_MODULE_DUNDERS = frozenset({"__file__", "__name__", "__doc__", "__package__",
                             "__spec__", "__loader__", "__builtins__",
                             "__debug__"})
_INGEBOUWD = frozenset(dir(builtins)) | _MODULE_DUNDERS


def _globale_namen(top: SymbolTable) -> set[str]:
    return {s.get_name() for s in top.get_symbols()
            if s.is_assigned() or s.is_imported()}


def onbekende_namen(pad: Path) -> list[tuple[str, str]]:
    """[(scope, naam)] van namen die nergens een waarde krijgen."""
    src = io.open(pad, encoding="utf-8").read()
    top = symtable(src, str(pad), "exec")
    globaal = _globale_namen(top)
    gevonden: set[tuple[str, str]] = set()

    def loop(tab: SymbolTable) -> None:
        for s in tab.get_symbols():
            naam = s.get_name()
            if not s.is_referenced():
                continue
            # toegekend, parameter, import of uit een omsluitende scope
            # (closure) → prima. Blijft over: een naam die alleen als
            # *globaal* kan resolven terwijl er geen globale definitie is.
            if s.is_assigned() or s.is_parameter() or s.is_imported() \
                    or s.is_free() or s.is_declared_global() and naam in globaal:
                continue
            if naam in globaal or naam in _INGEBOUWD:
                continue
            gevonden.add((tab.get_name(), naam))
        for kind in tab.get_children():
            loop(kind)

    loop(top)
    return sorted(gevonden)


def main(paden: list[str]) -> int:
    doelen: list[Path] = []
    for p in (paden or ["autofm"]):
        pad = Path(p)
        doelen += sorted(pad.rglob("*.py")) if pad.is_dir() else [pad]
    fout = 0
    for d in doelen:
        if "__pycache__" in d.parts:
            continue
        for scope, naam in onbekende_namen(d):
            print(f"{d}: in {scope}(): '{naam}' bestaat nergens")
            fout += 1
    print(f"{len(doelen)} bestand(en) gecontroleerd; "
          f"{fout or 'geen'} onbekende na(a)m(en).")
    return 1 if fout else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
