"""Stafronde (benchmark-actie, docs/BENCHMARK.md): coachvacatures vullen met clubloze coaches die sterk zijn in de
zwakste trainingscategorieën, daarna de assistent de coaches laten verdelen (Coach Assignments). Maandelijks.

Route (FM26, geijkt 21 okt 2026): Club › Staff › Staff (vacatures: 'n / m <functie>'), Staff Database (kolommen GK Att
Def Fit Pos Tec TCo Set Yng als woorden; klik op de kolomkop sorteert; 'FrA' = clubloos), profiel › Actions ›
Approach To Sign → contractvoorstel (Job, Wage) → Finalise Deal → 'I'll be in touch…' → Exit Talks. Het staflid
beslist later (inbox).

Keuze (Richard 27 okt): zoals Richard zelf staf aanneemt — hoge PA (uit de save, clubmodel.staf_uit_save),
Professionalism (save) en Determination (profiel) allebei boven de 12, goedkoop, zo lang mogelijk contract.
Elke coachvacature vullen, ook jeugdtrainers (kolom Yng); Richard nam er 8 aan (PA 171-190, €290-1.900 p/w).
"""
import datetime
import re
import time

from autofm.mod.client import Mod
from autofm.mod.fmmeting import STAFWOORD, naar, na, scherm

KOLOMMEN = ["GK", "Att", "Def", "Fit", "Pos", "Tec", "TCo", "Set", "Yng"]
COACHFUNCTIES = {"Coach", "Assistant Manager", "Goalkeeping Coach", "Fitness Coach", "Set Piece Coach"}
SLECHT_KARAKTER = {"Temperamental", "Unprofessional", "Slack", "Casual", "Low Determination", "Spineless",
                   "Low Self-Belief", "Unambitious", "Easily Discouraged", "Volatile", "Mercenary", "Fickle",
                   "Unsporting"}             # 29 okt: "Realist" eruit (neutraal; Noah van Vliet, PA 173)
MIN_WOORD = 13.5               # minimaal 'Good' in het gezochte attribuut (de PA weegt nu zwaarder)
MIN_PA = 160                   # staf-PA uit de save
MIN_PROF = 13                  # Professionalism (save) en Determination (profiel) boven de 12
MAX_PER_RONDE = 3
MAX_LOON = 12_000              # per week (loonruimte ±€100K p/w)
OPNIEUW_NA = 120               # dagen voordat een afgewezen/geprobeerde kandidaat opnieuw mag


def vacatures(mod: Mod) -> dict[str, tuple[int, int]]:
    """{functie: (bezet, plekken)} uit Club › Staff › Staff."""
    t = naar(mod, "Club", "Staff", "Staff")
    uit = {}
    for i in range(len(t) - 3):
        if t[i].isdigit() and t[i + 1] == "/" and t[i + 2].isdigit():
            uit[t[i + 3]] = (int(t[i]), int(t[i + 2]))
    return uit


def coachplekken(v: dict) -> int:
    return sum(m - b for f, (b, m) in v.items() if f.startswith("Coaches") or f == "Set Piece Coach")


def rijen(t: list[str]) -> list[dict]:
    """Rijen van de Staff Database: [FrA] naam, gewenste functie, [club], 9 waarden (woorden)."""
    uit, i = [], 0
    while i + 9 <= len(t):
        if all(x in STAFWOORD for x in t[i:i + 9]) and i >= 2:
            if t[i - 1] in COACHFUNCTIES or t[i - 1].endswith(("Manager", "Coach", "Scout", "Physio", "Analyst",
                                                                     "Director", "Scientist", "Development")):
                naam, functie, club = t[i - 2], t[i - 1], None
                vrij = i >= 3 and t[i - 3] == "FrA"
            else:
                naam, functie, club, vrij = t[i - 3], t[i - 2], t[i - 1], False
            uit.append({"naam": naam, "functie": functie, "club": club, "vrij": vrij,
                        "waarden": dict(zip(KOLOMMEN, t[i:i + 9]))})
            i += 9
        else:
            i += 1
    return uit


def sorteer(mod: Mod, kolom: str) -> list[dict]:
    """Staff Database aflopend op 'kolom': klik op de kolomkop (wisselt op-/aflopend), lijst naar boven
    scrollen, controleren dat de bovenste rij een hoge waarde heeft."""
    import pyautogui
    from autofm.mod.client import fm_voor
    for _ in range(3):
        if not mod.klik_muis(kolom):
            return []
        time.sleep(3.5)
        p = mod._vraag("/waar", t=kolom)
        if p.get("ok") and fm_voor():
            mod.klik_xy(p["x"], p["y"] + 300, alleen_bewegen=True)
            pyautogui.scroll(20000); time.sleep(1.5)
        r = rijen(scherm(mod))
        if r and STAFWOORD[r[0]["waarden"][kolom]] >= MIN_WOORD:
            return r
    return []


def verzamel(mod: Mod, kolom: str, n: int = 150) -> list[dict]:
    """Staff Database aflopend op 'kolom' en dan naar beneden scrollen tot n rijen (29 okt: alleen de bovenste 25
    rijen bekijken leverde in twee maanden geen enkele aanwinst op). Rijen op naam ontdubbeld, volgorde behouden."""
    import pyautogui
    from autofm.mod.client import fm_voor
    rijen_ = sorteer(mod, kolom)
    gezien = {r["naam"] for r in rijen_}
    p = mod._vraag("/waar", t=kolom)
    for _ in range(12):
        if len(rijen_) >= n or not (p.get("ok") and fm_voor()):
            break
        mod.klik_xy(p["x"], p["y"] + 300, alleen_bewegen=True)
        pyautogui.scroll(-700); time.sleep(1.2)
        nieuw = [r for r in rijen(scherm(mod)) if r["naam"] not in gezien]
        if not nieuw:
            break
        rijen_ += nieuw; gezien |= {r["naam"] for r in nieuw}
    if p.get("ok") and fm_voor():
        pyautogui.scroll(20000); time.sleep(1)
    return rijen_


def profiel_ok(mod: Mod, naam: str) -> tuple[bool, str]:
    if not mod.klik(naam).get("ok"):
        return False, "profiel niet te openen"
    time.sleep(3)
    t = scherm(mod)
    karakter, det = na(t, "Personality"), na(t, "Determination")
    if karakter in SLECHT_KARAKTER:
        return False, f"persoonlijkheid {karakter}"
    if STAFWOORD.get(det or "", 0) <= 12:                  # 'Good' (13,5) of hoger
        return False, f"Determination {det}"
    return True, f"{karakter}, Determination {det}"


def uit_save(save_pad: str | None, namen) -> dict[str, dict]:
    """PA en Professionalism van de kandidaten uit de save (leeg als er geen save is)."""
    if not save_pad or not namen:
        return {}
    from autofm.mod.clubmodel import staf_uit_save
    try:
        return staf_uit_save(save_pad, namen)
    except Exception:
        return {}


def aanbieden(mod: Mod, naam: str) -> str:
    from autofm.mod import routines
    if not mod.klik_muis("Actions"):
        return "Actions niet gevonden"
    time.sleep(1.5)
    menu = routines._menu(mod)
    if not menu or menu[0] != naam or "Approach To Sign" not in menu:
        routines._esc(mod)
        return "geen 'Approach To Sign'"
    mod.klik_muis("Approach To Sign", haaks=True); time.sleep(3.5)
    vk, vt = mod.voorste_laag()
    if "Finalise Deal" not in vk:
        return f"geen contractvoorstel ({vk[:4]})"
    functie, loon = na(vt, "Job"), na(vt, "Wage")
    from autofm.mod.fmmeting import bedrag
    if functie not in COACHFUNCTIES or (bedrag(loon) or 0) > MAX_LOON:
        mod.klik_zeker("Cancel Negotiations"); time.sleep(2)
        if "Confirm" in mod.voorste_laag()[0]:              # 'Are you sure you want to cancel negotiations?'
            mod.klik_zeker("Confirm"); time.sleep(2)
        return f"afgebroken: functie {functie}, loon {loon}"
    mod.lijst("Contract Length", "max"); time.sleep(0.8)      # Richard: staf zo lang mogelijk vast (5 jaar)
    vt = mod.voorste_laag()[1]
    lengte = na(vt, "Contract Length")
    mod.klik_zeker("Finalise Deal"); time.sleep(3.5)
    vk = mod.voorste_laag()[0]
    if "Exit Talks" in vk:
        mod.klik_zeker("Exit Talks"); time.sleep(2)
    return f"aanbod gedaan: {functie}, {loon}, {lengte}"


def verdelen(mod: Mod) -> bool:
    """Coach Assignments → Ask Assistant to Assign (de assistent verdeelt alle coaches over de categorieën)."""
    naar(mod, "Club", "Staff", "Coach Assignments")
    return bool(mod.klik("Ask Assistant to Assign").get("ok"))


def zichtbaar(mod: Mod, kolom: str, naam: str) -> bool:
    """Kandidaat diep in de lijst: opnieuw sorteren op de kolom waarin hij stond en scrollen tot hij in beeld is."""
    import pyautogui
    from autofm.mod.client import fm_voor
    naar(mod, "Club", "Staff", "Staff", "Staff Database", wacht=3)
    sorteer(mod, kolom)
    if mod._vraag("/waar", t=naam).get("ok"):
        return True
    p = mod._vraag("/waar", t=kolom)
    for _ in range(14):
        if not (p.get("ok") and fm_voor()):
            return False
        mod.klik_xy(p["x"], p["y"] + 300, alleen_bewegen=True)
        pyautogui.scroll(-700); time.sleep(1.2)
        if mod._vraag("/waar", t=naam).get("ok"):
            return True
    return False


def staf_ronde(mod: Mod, d: datetime.date, log=print, max_aanbod: int = MAX_PER_RONDE,
               save_pad: str | None = None) -> list[tuple[str, str]]:
    """Kandidatenpool uit de Staff Database (per zoekkolom: zwakste trainingscategorieën + Yng, tot ±150 rijen
    door te scrollen), clubloos en coachfunctie, minstens één coachattribuut 'Good'; PA/Professionalism uit de
    save; hoogste PA eerst (29 okt: van 409 bekeken stafleden voldeden er 9, waarvan 2 clubloos)."""
    from autofm.mod import routines
    from autofm.mod.benchmark import lees_acties
    g = routines.geheugen(); geprobeerd = g.setdefault("staf", {})
    uit = []
    vrij = coachplekken(vacatures(mod))
    zoek = list(dict.fromkeys(list((lees_acties().get("staf_zoek") or {}).values()) + ["Yng"]))
    if len(zoek) == 1:
        zoek = ["Att", "TCo", "Def", "Tec", "Yng"]
    if vrij > 0:
        naar(mod, "Club", "Staff", "Staff", "Staff Database", wacht=3)
        pool = {}
        for kolom in zoek:
            for r in verzamel(mod, kolom):
                if r["naam"] not in pool:
                    pool[r["naam"]] = {**r, "kolom": kolom}
        rijen_ = [r for r in pool.values() if r["vrij"] and r["functie"] in COACHFUNCTIES
                  and max(STAFWOORD.get(w, 0) for w in r["waarden"].values()) >= MIN_WOORD]
        rijen_ = [r for r in rijen_ if not (v := geprobeerd.get(r["naam"]))
                  or (d - datetime.date.fromisoformat(v["datum"])).days >= OPNIEUW_NA]
        info_save = uit_save(save_pad, [r["naam"] for r in rijen_])
        kand = [r for r in rijen_ if (s := info_save.get(r["naam"]))
                and s["pa"] >= MIN_PA and s["verborgen"]["Professionalism"] >= MIN_PROF]
        kand.sort(key=lambda r: -info_save[r["naam"]]["pa"])
        log(f"🧑‍🏫 stafronde: {len(pool)} rijen bekeken, {len(rijen_)} clubloze coaches, {len(kand)} met PA ≥ {MIN_PA} "
            f"en Professionalism ≥ {MIN_PROF}")
        for r in kand[:8]:
            if len([u for u in uit if u[1].startswith("aanbod")]) >= min(max_aanbod, vrij):
                break
            s = info_save[r["naam"]]
            extra = f"PA {s['pa']}, Prof {s['verborgen']['Professionalism']}"
            if not zichtbaar(mod, r["kolom"], r["naam"]):
                uit.append((r["naam"], f"niet in beeld te krijgen ({extra})")); continue
            ok, info = profiel_ok(mod, r["naam"])
            res = aanbieden(mod, r["naam"]) if ok else f"overgeslagen: {info}"
            geprobeerd[r["naam"]] = {"datum": d.isoformat(), "uitkomst": res}; routines.bewaar(g)
            uit.append((r["naam"], f"{res} ({extra}; {info})"))
            log(f"🧑‍🏫 {r['naam']} ({r['functie']}): {uit[-1][1]}")
        routines.bewaar(g)
    verdelen(mod)
    mod.klik("Portal"); time.sleep(2)
    return uit
