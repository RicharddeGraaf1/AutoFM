"""Geheugen van de routines (logs/mod_routines.json, logs/mod_transfers.json) passend maken bij de speldatum.

Wie een eerdere save laadt (een nieuwe tak, bv. "Autonoom 2027" vanaf dec 2026), heeft in het geheugen nog
afspraken uit de toekomst van een andere tak: kandidaten "net geprobeerd", biedingen in "deze" transferperiode,
maandmarkers, jeugdlichting "al gedaan". Dan doet de bot niets (22 okt: geen transfers in januari 2027).
Regel: alles met een datum ná de huidige speldatum vervalt. Aangeroepen bij het begin van elke sessie.
"""
import datetime
import re

DATUM = re.compile(r"^\d{4}-\d{2}-\d{2}")


def _na(waarde, nu: str) -> bool:
    """True als 'waarde' een datum (of een record met 'datum') later dan nu is."""
    if isinstance(waarde, str) and DATUM.match(waarde):
        return waarde[:10] > nu
    if isinstance(waarde, dict) and isinstance(waarde.get("datum"), str):
        return waarde["datum"][:10] > nu
    return False


def opschonen(nu: datetime.date, log=print) -> int:
    from autofm.mod import routines, transfers
    n, s = 0, nu.isoformat()
    for mod_ in (routines, transfers):
        g = mod_.geheugen()
        for k, v in list(g.items()):
            if isinstance(v, dict):
                for naam in [x for x, w in v.items() if _na(w, s)]:
                    del v[naam]; n += 1
            elif k.endswith("_maand") and isinstance(v, str) and v[:7] > s[:7]:   # ook "2027-08a" (halve maand)
                del g[k]; n += 1
            elif k.endswith("_maand") and isinstance(v, str) and v[:7] == s[:7]:
                pass                                       # deze maand al gedaan: laten staan
            elif isinstance(v, str) and DATUM.match(v) and v[:10] > s:
                g[k] = ""; n += 1
        if mod_ is routines and g.get("jeugd_jaar") == nu.year and nu < datetime.date(nu.year, 6, 1):
            # de jeugdlichting (eind maart) is in deze tak nog niet geweest als we vóór juni zitten en het
            # geheugen uit een tak komt die verder was; voorzichtig: alleen als de markering later is gezet
            if not g.get("jeugd_datum") or g["jeugd_datum"] > s:
                g.pop("jeugd_jaar", None); n += 1
        mod_.bewaar(g)
    if n:
        log(f"🧹 geheugen: {n} afspraken uit een andere tak (na {s}) vervallen")
    return n
