"""Kernspelers en talenten van de eigen club uit de save halen → config/kernspelers_pa.json.

- kern: PA >= drempel (160): spelers die we moeten behouden;
- talent: <= 21 jaar en PA >= 150: spelers die we vooral moeten ontwikkelen.
De beslisser geeft beide lijsten altijd mee aan het model (config/llm_instructies.md).
PA staat niet in de UI, wel in de save; parser: D:\\FootballManager\\tools\\fm_extract.py.

    python -m autofm.mod.kern "<save.fm>" --club 761 [--drempel 160]
Clubindex = interne index uit de save (Ajax 761 in de 94/95-v10; zie fm_uitslagen.py).
"""
import argparse
import bisect
import json
import pathlib
import struct
import sys

sys.path.insert(0, r"D:\FootballManager\tools")
UIT = pathlib.Path(__file__).resolve().parents[2] / "config" / "kernspelers_pa.json"
DATUM = bytes([1, 1, 1])              # de speldatum in game_info.dat volgt direct op 01 01 01


def speeldatum(save: str):
    """Huidige speldatum uit game_info.dat: <u16 dag|tijd><u16 jaar> direct na 01 01 01. De positie
    verschilt per save (192 vs 207: er staat een stuk van wisselende lengte voor)."""
    import datetime
    import fm_container as fc
    data, lijst = fc.inhoud(save)
    from autofm.mod.client import FM
    if FM != "26":
        # FM27: game_info.dat bevat een andere datum (30 okt: 30-12 i.p.v. 31-12); de summary klopt (offset 282)
        s = fc.lees(data, *lijst["save_game_summary.dat"])
        for i in range(len(s) - 4):
            v, jaar = struct.unpack_from("<HH", s, i)
            if 2000 <= jaar <= 2100 and 1 <= (v & 0x1FF) <= 366:
                return datetime.date(jaar, 1, 1) + datetime.timedelta(days=(v & 0x1FF) - 1)
    b = fc.lees(data, *lijst["game_info.dat"])
    i = 0
    while (i := b.find(DATUM, i)) >= 0:
        v, jaar = struct.unpack_from("<HH", b, i + 3)
        if 1990 <= jaar <= 2100 and 1 <= (v & 0x1FF) <= 366:
            return datetime.date(jaar, 1, 1) + datetime.timedelta(days=(v & 0x1FF) - 1)
        i += 1
    # FM27: niet meer in game_info.dat; in save_game_summary.dat is de eerste geldige datum de speldatum
    # (FM26 en FM27 gecontroleerd op 29 okt 2026, direct na de landnaam en 'e0 03 00 00')
    s = fc.lees(data, *lijst["save_game_summary.dat"])
    for i in range(len(s) - 4):
        v, jaar = struct.unpack_from("<HH", s, i)
        if 2000 <= jaar <= 2100 and 1 <= (v & 0x1FF) <= 366:
            return datetime.date(jaar, 1, 1) + datetime.timedelta(days=(v & 0x1FF) - 1)
    raise ValueError("speldatum niet gevonden in game_info.dat of save_game_summary.dat")


def kernspelers(save: str, club: int, drempel: int = 160, talent_pa: int = 150, talent_leeftijd: int = 21) -> list[dict]:
    """Spelers van de club met PA >= drempel (kern) of jong (<= talent_leeftijd) met PA >= talent_pa (talent)."""
    import fm_extract as fx
    nu = speeldatum(save)
    db = fx.read_game_db(save)
    persons, players, _ = fx.extract(db)
    starts = [r[3] for r in persons]
    uit = {}
    for p, ca, pa, _ in players:
        k = bisect.bisect_left(starts, p)
        if k >= len(persons) or struct.unpack_from("<H", db, p + 16)[0] != club:
            continue
        geb = fx.dob_of(db, persons[k][4])
        leeftijd = (nu.year - geb.year - ((nu.month, nu.day) < (geb.month, geb.day))) if geb else 99
        talent = leeftijd <= talent_leeftijd and pa >= talent_pa
        if pa >= drempel or talent:
            vn, an = persons[k][0], persons[k][1]
            uit[(vn, an)] = {"voornaam": vn, "achternaam": an, "ca": ca, "pa": pa, "leeftijd": leeftijd,
                             "talent": talent, "kern": pa >= drempel}
    return sorted(uit.values(), key=lambda r: -r["pa"])


def main():
    a = argparse.ArgumentParser()
    a.add_argument("save"); a.add_argument("--club", type=int, required=True)
    a.add_argument("--drempel", type=int, default=160)
    x = a.parse_args()
    lijst = kernspelers(x.save, x.club, x.drempel)
    UIT.write_text(json.dumps({"drempel": x.drempel, "club": x.club, "spelers": lijst}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"{sum(s['kern'] for s in lijst)} kernspelers (PA >= {x.drempel}), "
          f"{sum(s['talent'] for s in lijst)} talenten (<= 21 jaar, PA >= 150) → {UIT}")
    for sp in lijst:
        print(f"  {sp['voornaam']} {sp['achternaam']}: {sp['leeftijd']} jr, CA {sp['ca']} / PA {sp['pa']}"
              f"{'  [talent]' if sp['talent'] else ''}")


if __name__ == "__main__":
    main()
