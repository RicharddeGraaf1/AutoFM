"""Contractonderhandeling (FM26-scherm "Contract Negotiation") volgens Richards regels, vast geprogrammeerd.

Regels (config/llm_instructies.md): zo lang mogelijk, zo laag mogelijk basissalaris (bonussen mogen),
nooit een release clause met een minimumbedrag.

Hoe FM onderhandelt (gemeten 18-10-2026, Reiziger):
- de hoofdknop rechts heet "Suggest Terms" zolang ons bod afwijkt: indrukken = ons voorstel indienen;
- de zaakwaarnemer antwoordt met een tegenbod (velden worden ingevuld) en een hint als
  "offering him the requested contract length would go a long way";
- de knop heet dan "Finalise Deal": indrukken = zijn laatste voorstel accepteren.

Routine: ronde 1 ons bod (maximale looptijd, salaris STAPPEN lager, min-fee-clausules weg) →
tegenbod accepteren als er geen min-fee-clausule in staat; anders clausule weg en opnieuw (max RONDES).
"""
import re
import time

from autofm.mod.client import Mod

STAPPEN = 2          # zoveel keer "-" op het salaris in ons eerste bod
RONDES = 3
MIN_CLAUSULE = re.compile(r"^(Minimum Fee Release Clause|Yearly Wage Rise)")   # FM26-route; wage rise sinds 9 dec 2026


def in_onderhandeling(mod: Mod) -> bool:
    t = mod.tekst()
    if "Contract Negotiation" in t and ("Current Offer" in t or "Contract Length" in t):
        return True
    # FM27: geen kop 'Contract Negotiation'; wel 'Current Offer' + 'Contract Length' + Suggest Terms/Finalise Deal
    return "Current Offer" in t and "Contract Length" in t and any(k in t for k in ("Suggest Terms", "Finalise Deal"))


# Richard 9 dec 2026: nooit een Yearly Wage Rise, in geen enkel contract (verlenging, intake, aankoop, clubloos);
# release clauses ook nooit. Liever geen akkoord.
VERBODEN = ("Release Clause", "Yearly Wage Rise")


def verboden_regels(teksten: list[str]) -> list[str]:
    return [t for t in teksten if any(c in t for c in VERBODEN)]


def onderhandel27(mod: Mod, log=print, min_jaren: int | None = None, verlenging: bool = False) -> str:
    """FM27-onderhandelscherm (geijkt 1 nov 2026, Ouazane): alle vrijgaveclausules en jaarlijkse loonstijgingen weg
    (prullenbak rechts op de regel, x≈1453), 'Suggest Terms', en akkoord ('Finalise Deal') zodra er geen van beide meer
    in staat. Richard 1 nov 2026: 'Suggest' blijven doen tot ze akkoord zijn → max 10 rondes. Tot 9 dec 2026 ging de
    Wage Rise alleen bij een verlenging weg (verlenging=True); nu altijd — de parameter doet niets meer.
    Na 'Finalise Deal' wordt het scherm nog eens gelezen: staat er dan toch een verboden regel, dan een ✋-regel in het
    log (de bewaker stopt daarop)."""
    import time
    for ronde in range(1, 11):
        for _ in range(4):
            w = next((mod._vraag("/waar", t=k) for k in verboden_regels(mod.tekst())), None)
            if not w or not w.get("ok"):
                break
            mod.klik_xy(1453, w["y"] + 10); time.sleep(1.2)
        t = mod.tekst()
        jaren = next((x for x in t if "years (" in x or "year (" in x), "")
        if min_jaren and jaren[:1].isdigit() and int(jaren[0]) < min_jaren:
            log(f"   looptijd {jaren} < {min_jaren} jaar")
        vk = mod.voorste_laag()[0]
        if "Suggest Terms" in vk:
            mod.klik_zeker("Suggest Terms"); time.sleep(3)
            continue
        if "Finalise Deal" in vk and not verboden_regels(mod.tekst()):
            mod.klik_zeker("Finalise Deal"); time.sleep(3)
            na = verboden_regels(mod.voorste_laag()[1])
            if na:
                wie = mod.voorste_laag()[1][:1]
                print(f"✋ contract {wie}: na Finalise Deal staat er nog {na} — controleren en zo nodig opnieuw vanaf de save")
                return f"akkoord (ronde {ronde}) MET VERBODEN REGEL {na}"
            return f"akkoord (ronde {ronde}), geen wage rise/clausule"
    return "geen akkoord zonder vrijgaveclausule en loonstijging"


def beloften27(mod: Mod) -> list[str]:
    """FM27 'Finalise Promises': extra beloften verwijderen (Richard: nooit beloften, zeker geen 'Will find loan move'),
    'Suggest Promises', door. Een jeugdkandidaat gaat daarna gewoon akkoord (Dadić, 27 mrt 2029); zet Suggest er een terug,
    dan nog een keer weg."""
    import time
    weg = []
    for _ in range(3):
        for _ in range(4):
            t = mod.tekst()
            if "Additional Promises" not in t:
                break
            i = t.index("Additional Promises") + 1
            if i >= len(t) or t[i] in ("Reset", "PLAYING TIME"):
                break
            w = mod._vraag("/waar", t=t[i])
            if not w.get("ok"):
                break
            weg.append(t[i]); mod.klik_xy(1453, w["y"] + 10); time.sleep(1.2)
        if "Suggest Promises" not in mod.voorste_laag()[0]:
            break
        mod.klik_zeker("Suggest Promises"); time.sleep(3)
    if "Finalise Promises" in mod.voorste_laag()[0]:
        mod.klik_zeker("Finalise Promises"); time.sleep(3)
    return weg


def _regels(mod: Mod) -> list[str]:
    # alleen het contractpaneel zelf; een open "Add Clause"-lijst noemt dezelfde clausules
    return mod.tekst_laag("Contract Length")


def _zet_bod(mod: Mod, log, max_jaren: int | None = None, zakken: int = STAPPEN):
    mod.lijst("Contract Length", "max")
    if max_jaren:                                   # oudere spelers: niet langer dan max_jaren
        for _ in range(8):
            t = mod.lijst("Contract Length", "lees").get("tekst", "")
            m = re.search(r"(\d+) years?", t)
            if not m or int(m.group(1)) <= max_jaren:
                break
            mod.lijst("Contract Length", "vorige"); time.sleep(0.3)
    for _ in range(zakken):
        mod.klik("-", rij="Wage")
        time.sleep(0.3)
    _weg_min_clausules(mod, log)


def _weg_min_clausules(mod: Mod, log) -> int:
    n = 0
    for regel in [t for t in _regels(mod) if MIN_CLAUSULE.match(t)]:
        r = mod.klik("#buttons-controls-pc-default", rij=regel)
        log(f"clausule weg: {regel} → {r.get('ok')}")
        n += 1
        time.sleep(0.5)
    return n


def hint(mod: Mod) -> str:
    return next((t for t in _regels(mod) if "would go a long way" in t or "apart" in t), "")


def jaren(mod: Mod) -> int | None:
    m = re.search(r"(\d+) years?", mod.lijst("Contract Length", "lees").get("tekst", ""))
    return int(m.group(1)) if m else None


def min_jaren(leeftijd: int | None, pa: int | None) -> int | None:
    """Richard 27 okt: jonge spelers met hoge PA 5 jaar vast (Nesta, PA 186, kreeg er 3)."""
    return 5 if (leeftijd or 99) <= 25 and (pa or 0) >= 175 else None


def onderhandel(mod: Mod, log=print, max_jaren: int | None = None, zakken: int = STAPPEN,
                min_jaren: int | None = None) -> str:
    """Voert de onderhandeling uit tot 'Finalise Deal' is gedrukt; geeft een korte samenvatting terug.
    zakken: zoveel stappen lager dan het gevraagde salaris beginnen (0 = de vraag bieden: bij gewilde
    clubloze spelers, anders kiest de speler een andere club — Bergkamp ging zo naar Real Madrid).
    min_jaren: kort de zaakwaarnemer de looptijd in tot minder, dan één keer opnieuw de maximale looptijd
    voorstellen (salaris zoals hij vraagt)."""
    herkansing = bool(min_jaren)
    for ronde in range(1, RONDES + 1 + bool(min_jaren)):
        knoppen = mod.knoppen()
        if "Finalise Deal" in knoppen:
            if ronde == 1:
                # we zitten al in een tegenbod: eerst ons eigen bod proberen
                _zet_bod(mod, log, max_jaren, zakken)
            elif herkansing and (j := jaren(mod)) is not None and j < min_jaren:
                herkansing = False
                mod.lijst("Contract Length", "max"); time.sleep(0.5)
                log(f"ronde {ronde}: looptijd {j} jaar < {min_jaren}: opnieuw de maximale looptijd")
            elif not any(MIN_CLAUSULE.match(t) for t in _regels(mod)):
                mod.klik("Finalise Deal"); time.sleep(2)
                if "Yes" in mod.knoppen():
                    mod.klik("Yes"); time.sleep(2)
                return f"akkoord na {ronde} ronde(s): {hint(mod)[:80]}"
            else:
                _weg_min_clausules(mod, log)
        else:
            _zet_bod(mod, log, max_jaren, zakken)
        if "Suggest Terms" in mod.knoppen():
            mod.klik("Suggest Terms"); time.sleep(3)
            log(f"ronde {ronde}: zaakwaarnemer: {hint(mod)[:120]}")
    if "Finalise Deal" in mod.knoppen():
        _weg_min_clausules(mod, log)
        if not any(MIN_CLAUSULE.match(t) for t in _regels(mod)):
            mod.klik("Finalise Deal"); time.sleep(2)
            return "akkoord (laatste ronde)"
    return "geen akkoord"


# ---- proactief verlengen (Richard 20 okt: spelers met hoge CA en PA minimaal 3 seizoenen vast) --------------
# Route (verkend met Kluivert): eerst de zaakwaarnemer ("Discuss New Contract With Agent" → "very keen" →
# akkoord met de eisen); direct onderhandelen zonder dat gesprek maakt speler en zaakwaarnemer ontevreden.

def verleng(mod, naam: str, log=print, max_jaren: int | None = None, min_jaren_: int | None = None) -> str:
    import time
    from autofm.mod import routines
    from autofm.mod.transfers import profiel_openen

    def menu_van_speler():
        if not mod.klik_muis("Actions"):
            return None
        time.sleep(1.5)
        m = routines._menu(mod)
        # FM26: menu begint met de naam; FM27: soms een losse teller ervoor ('0')
        if m and naam in m:
            return m[m.index(naam):]
        return None

    if not profiel_openen(mod, naam):
        return "profiel niet gevonden"
    m = menu_van_speler()
    if not m:
        routines._esc(mod); return "Actions-menu klopte niet"
    if "Discuss New Contract With Agent" in m:
        mod.klik_muis("Discuss New Contract With Agent", haaks=True); time.sleep(3)
        vk = mod.voorste_laag()[0]
        keen = next((k for k in vk if "very keen on re-signing" in k.lower()), None) \
            or next((k for k in vk if "keen on renewing" in k.lower()), None)
        if not keen:
            if "End Chat" in vk:
                mod.klik_zeker("End Chat")
            return f"zaakwaarnemer: geen gespreksopties ({vk[:4]})"
        mod.klik_zeker(keen); time.sleep(2.5)
        vk = mod.voorste_laag()[0]
        eis = [x for x in mod.voorste_laag()[1] if "wage rise" in x.lower()]
        if eis:                                           # wordt in de onderhandeling weggehaald; hier alleen vastleggen
            log(f"   zaakwaarnemer noemt een loonstijging: {eis[:2]}")
        geen_belofte = next((k for k in vk if "not interested in offering any promises" in k), None)
        if geen_belofte:                                  # FM27: beloften afwijzen voor een hoger basisloon
            mod.klik_zeker(geen_belofte); time.sleep(2.5)
            vk = mod.voorste_laag()[0]
        akkoord = next((k for k in vk if k.startswith("Thanks for the feedback. These demands sound fine")
                        or "same page except for promises" in k), None)
        if akkoord:
            mod.klik_zeker(akkoord); time.sleep(2.5)
        if "End Chat" in mod.voorste_laag()[0]:
            mod.klik_zeker("End Chat"); time.sleep(2)
        if not akkoord:
            return "zaakwaarnemer: eisen niet akkoord gegeven (geen 'demands sound fine')"
        if not profiel_openen(mod, naam):
            return "profiel niet terug gevonden"
        m = menu_van_speler()
        if not m:
            routines._esc(mod); return "Actions-menu klopte niet (2)"
    if "Contract" not in m:
        routines._esc(mod); return "geen Contract-menu"
    mod.klik_muis("Contract", haaks=True); time.sleep(1.3)
    if "Enter Contract Negotiations" not in routines._menu(mod):
        routines._esc(mod); return "geen 'Enter Contract Negotiations' (al bezig?)"
    mod.klik_muis("Enter Contract Negotiations", haaks=True); time.sleep(3)
    vk, vt = mod.voorste_laag()
    if "Yes" in vk and any("without discussing this with their agent" in t for t in vt):
        mod.klik_zeker("No")                              # niet buiten de zaakwaarnemer om
        return "FM waarschuwt (zaakwaarnemer niet gesproken) — afgebroken"
    from autofm.mod.client import FM
    if "Finalise Promises" in vk and FM != "26":
        weg = beloften27(mod)
        if weg:
            log(f"   beloften geschrapt: {weg}")
    elif "Finalise Promises" in vk:
        routines.beloften_afronden(mod, naam)
    if "Negotiate Contract" in mod.voorste_laag()[0]:
        mod.klik_zeker("Negotiate Contract"); time.sleep(2.5)
    if not in_onderhandeling(mod):
        return "onderhandelscherm niet herkend"
    uit = (onderhandel27(mod, log=log, min_jaren=min_jaren_, verlenging=True) if FM != "26"
           else onderhandel(mod, log=log, max_jaren=max_jaren, min_jaren=min_jaren_)); time.sleep(2)
    vt = mod.voorste_laag()[1]
    looptijd = next((t for t in vt if "years (" in t or "year (" in t), "")
    loon = next((t for t in vt if t.endswith("p/w")), "")
    if "Exit Talks" in mod.voorste_laag()[0]:
        mod.klik_zeker("Exit Talks"); time.sleep(2)
    return f"{uit}; {looptijd} {loon}".strip()


def verleng_ronde(mod, save_pad: str, d, log=print, max_per_ronde: int = 4) -> list[tuple[str, str]]:
    """Maandelijks: spelers met hoge CA (≥150) of PA (≥160) bij Ajax (A-selectie en jeugd/reserves) met minder
    dan 3 seizoenen contract → verlengen. Vanaf 30 jaar hoogstens 3 jaar. Spelers op de verkooplijst of met een
    verkoopbelofte niet. Elke speler hoogstens eens per 60 dagen proberen."""
    import datetime
    from autofm.mod import routines
    from autofm.mod.clubmodel import uit_save
    routines.clubweergave(mod)
    g = routines.geheugen(); pogingen = g.setdefault("verleng_pogingen", {})
    seizoen_eind = d.year + 1 if d.month >= 7 else d.year
    grens = f"{seizoen_eind + 2}-06-30"
    uit = []
    for s in uit_save(save_pad, nu=d):
        if not (s["ca"] >= 150 or s["pa"] >= 160) or (s["contract_tot"] or "9") >= grens:
            continue
        if s["naam"] in g.get("verkopen", {}) or s["naam"] in g.get("verkoopbelofte", {}):
            continue
        vorig = pogingen.get(s["naam"])
        if vorig and (d - datetime.date.fromisoformat(vorig)).days < 60:
            continue
        if len(uit) >= max_per_ronde:
            break
        max_jaren = 3 if (s.get("leeftijd") or 0) >= 30 else None
        r = verleng(mod, s["naam"], log, max_jaren=max_jaren, min_jaren_=min_jaren(s.get("leeftijd"), s["pa"]))
        pogingen[s["naam"]] = d.isoformat(); routines.bewaar(g)
        uit.append((s["naam"], r, s))
        log(f"📝 verlengen {s['naam']} (CA {s['ca']}/PA {s['pa']}, tot {s['contract_tot']}): {r}")
    mod.klik("Portal"); time.sleep(2)
    return uit
