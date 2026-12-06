"""Speel door tot een datum via de mod; NeedAction laat een lokaal model beslissen.

    python -m autofm.mod.speel --tot 2025-08-01 --sleutel 02da62d8 [--opslaan] [--model qwen2.5:7b-instruct]

Lus: staat lezen → klaar als de speldatum >= --tot → bij NeedAction (of als de hoekknop niets meer
doet) kiest het model één knop → anders de hoekknop. Bij "Instant Result" op het scherm wordt die
altijd gekozen (wedstrijden nooit live). Elke beslissing gaat naar logs/mod_beslissingen.jsonl.
Stopt (en meldt) bij: model kiest WACHT, of 6 acties zonder zichtbare verandering.
"""
import argparse
import datetime
import json
import pathlib
import re
import time

from autofm.mod import club as _club
from autofm.mod import routines
from autofm.mod import training27
from autofm.mod.beslisser import HOEK, kies
from autofm.mod.contract import in_onderhandeling, onderhandel
from autofm.mod.client import FM as _FMVERSIE, VENSTER, Mod, speeldatum

LOG = pathlib.Path(__file__).resolve().parents[2] / "logs" / "mod_beslissingen.jsonl"


ARCHIEF = [None]          # naam van de carrière (archief.carriere); None = niet archiveren


def log(**r):
    LOG.parent.mkdir(exist_ok=True)
    regel = {"t": datetime.datetime.now().isoformat(timespec="seconds"), **r}
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(regel, ensure_ascii=False, default=str) + "\n")
    if ARCHIEF[0]:
        try:
            from autofm.mod import archief
            c = archief.db(ARCHIEF[0])
            archief.vastleggen(c, json.loads(json.dumps(regel, default=str)))
            c.close()
        except Exception as e:                      # het archief mag de lus nooit stoppen
            print(f"  [!] archief: {e!r}")


def hoekknop_label(knoppen: list[str]) -> str:
    """Label van de hoekknop: de knop direct na de speldatum ('2025-9-6') in de bovenbalk."""
    for i, k in enumerate(knoppen[:-1]):
        if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", k):
            return knoppen[i + 1]
    return ""


_TELEGRAM = []


def telegram():
    """Telegram-melder uit config/settings.yaml + env AUTOFM_TELEGRAM_TOKEN (None als niet ingesteld)."""
    if not _TELEGRAM:
        try:
            import yaml
            from autofm import notify
            cfg = yaml.safe_load((pathlib.Path(__file__).resolve().parents[2] / "config" / "settings.yaml")
                                 .read_text(encoding="utf-8"))
            _TELEGRAM.append(notify.from_settings(cfg))
        except Exception:
            _TELEGRAM.append(None)
    return _TELEGRAM[0]


def telegram_aan() -> bool:
    """Instelling 'telegram' in config/regie.json (Richard 20 okt: 's nachts geen meldingen op het horloge)."""
    try:
        return json.loads((pathlib.Path(__file__).resolve().parents[2] / "config" / "regie.json")
                          .read_text(encoding="utf-8")).get("telegram", True)
    except (OSError, ValueError):
        return True


def meld(tekst: str):
    print(tekst)
    log(soort="melding", tekst=tekst)
    t = telegram() if telegram_aan() else None
    if t:
        try:
            t.melden(tekst)
        except Exception:
            pass                                # Telegram is optioneel


def aan(routine: str) -> bool:
    """Routine aan? config/regie.json "routines": lijst namen of "alle" (standaard). FM27: één voor één aanzetten
    naarmate ze op de nieuwe schermen getest zijn (29 okt 2026)."""
    try:
        r = json.loads((pathlib.Path(__file__).resolve().parents[2] / "config" / "regie.json").read_text(encoding="utf-8")).get("routines", "alle")
    except (OSError, ValueError):
        r = "alle"
    return r == "alle" or routine in r


# FM27-introducties en tutorials: eerst overslaan, anders doorklikken
INTRO_UIT = ("Decline Introduction", "Skip Introduction", "Hide Tutorial", "Skip Tutorial", "End Introduction")
INTRO_DOOR = ("Understood", "Got It", "Let’s go", "Let's go")


# Nederlandse transferperiodes (maand, dag) t/m (maand, dag); Richard doet transfers zelf
TRANSFERRAMEN = [((1, 1), (2, 2)), ((7, 1), (9, 1))]


def in_transferraam(d: datetime.date) -> bool:
    return any((a <= (d.month, d.day) <= b) for a, b in TRANSFERRAMEN)


_FM27 = _FMVERSIE != "26"
GAMES = pathlib.Path.home() / "Documents" / "Sports Interactive" / VENSTER / "games"


SEIZOEN_START = 2026          # eerste seizoen 2026/27 = 1
ORANJE_ZELF = datetime.date(2030, 4, 20)   # vanaf hier kiest Richard de Oranje-selectie zelf
ORANJE_ZELF_TOT = datetime.date(2030, 7, 31)   # alleen het WK; daarna kiest de assistent weer (1 dec 2026)


def seizoen_save(mod: Mod, save: str, d: datetime.date) -> str | None:
    """Einde seizoen: opslaan, benchmark op de save, bevroren kopie 'Claude - AjaxNL - <nr> - <score>.fm' en een
    werkkopie 'Claude - AjaxNL - <nr + 1>.fm' die geladen wordt (regie.json bijgewerkt). Geeft de werkkopie of None."""
    import shutil
    from autofm.mod import benchmark
    g = routines.geheugen(); g["seizoen_save"] = d.year; routines.bewaar(g)
    if not mod.opslaan():
        meld("⚠️ Seizoenssave: opslaan mislukt"); return None
    try:
        m = benchmark.meet(str(GAMES / f"{save}.fm"), carriere=ARCHIEF[0] or None, log=lambda *_: None)
        score = m["niveau"]["totaal"]
        pathlib.Path(__file__).resolve().parents[2].joinpath("data", "benchmark", f"fm27-claude-{m['datum']}.json")             .write_text(json.dumps(m, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    except Exception as e:
        meld(f"⚠️ Seizoenssave: benchmark mislukt ({e!r})"); score = "x"
    nr = d.year - SEIZOEN_START
    # Richard 30 okt: '<nr> - <score>' is het bevroren eindpunt van het seizoen (hij speelt er zelf ook vanaf om te
    # vergelijken); de bot speelt verder in de werkkopie 'Claude - AjaxNL - <nr + 1>'
    shutil.copy(GAMES / f"{save}.fm", GAMES / f"Claude - AjaxNL - {nr} - {score}.fm")
    nieuw = f"Claude - AjaxNL - {nr + 1}"
    shutil.copy(GAMES / f"{save}.fm", GAMES / f"{nieuw}.fm")
    ins_pad = pathlib.Path(__file__).resolve().parents[2] / "config" / "regie.json"
    ins = json.loads(ins_pad.read_text(encoding="utf-8")); ins["save"] = nieuw
    ins_pad.write_text(json.dumps(ins, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = mod.herlaad(nieuw)
    meld(f"🏆 Seizoen {nr} klaar: benchmark {score} → bewaard als 'Claude - AjaxNL - {nr} - {score}', verder in '{nieuw}'" + ("" if ok else " (laden mislukt!)"))
    return nieuw if ok else None


def herlaad_voor(mod, save: str, wedstrijd: datetime.date, pogingen: int = 3) -> bool:
    """Save van vóór de wedstrijd laden en controleren dat FM echt terug is (datum ≤ wedstrijddag)."""
    for _ in range(pogingen):
        mod.herlaad(save)
        time.sleep(3)
        try:
            d = speeldatum(mod.staat())
        except Exception:
            d = None
        if d and d <= wedstrijd:
            return True
        from autofm.mod.client import fm_voor
        if fm_voor():
            import pyautogui
            pyautogui.press("esc")
        time.sleep(3)
    return False


def uitslagen_op(save: str, datum: datetime.date, clubs: set) -> list:
    """Uitslagen van onze clubs op 'datum', uit het savebestand (fm_uitslagen.py)."""
    import sys
    sys.path.insert(0, r"D:\FootballManager\tools")
    import fm_extract as fx, fm_uitslagen as fu
    db = fx.read_game_db(str(GAMES / f"{save}.fm"))
    return [r for r in fu.wedstrijden(db) if r["datum"] == datum and r["team"] in clubs]


def speel(mod: Mod, tot: datetime.date, model: str, opslaan: bool, pauze: float = 1.5, stop_bij: str = "",
          stop=None, scum=None, transferstop: bool = True):
    """stop: optioneel threading.Event (telefoonpagina: knop Stop).
    scum: {"save": naam, "clubs": {761, 604}, "max": 50, "gelijk": False} → vóór elke wedstrijd opslaan
    + kopie; na de wedstrijddag opslaan en de uitslag uit de save lezen; bij verlies (of gelijk) de
    kopie terugzetten en opnieuw laden, max. 'max' keer per wedstrijd."""
    import shutil
    laatst_d, wacht_uitslag, scum_gedaan, scum_pogingen = None, None, None, {}
    niet_verloren = {}                                # wedstrijddag → eerste poging zonder nederlaag
    start_d = None                                    # startdatum: begon de run al ín een transferperiode, dan geen stop
    vorige, stil = None, 0
    geschiedenis, zonder_effect, laatste = [], {}, None   # zonder_effect: scherm -> al geprobeerde knoppen
    stappen, stap_datum = 0, None                          # modelstappen sinds de laatste datumwissel
    ir_pogingen, hoek_dagen, selectie_dag, wacht_teller = 0, set(), None, 0
    oranje_weg = {}                                # datum → keren dat de Oranje-selectie is weggeklikt
    bied_pogingen = {}                                     # dag → aantal keer biedingen afgehandeld
    bod_gezien = {}                                        # FM27: biedingsbericht → dag waarop afgehandeld
    koop_dag = None                                        # laatste koopronde
    rotatie_dag = None                                     # wedstrijddag waarvoor de opstelling al is gekozen
    klok, klok_sinds = None, time.time()
    from autofm.mod import pauze as pauzeknop
    pauzeknop.start_venster()                                  # knop voor Richard: bot pauzeren en zelf spelen
    gemeld_pauze = False
    while not (stop and stop.is_set()):
        if pauzeknop.gepauzeerd():
            if not gemeld_pauze:
                meld("⏸ Gepauzeerd (pauzeknop); ik wacht tot 'Hervat'."); gemeld_pauze = True
            klok_sinds = time.time(); vorige, stil, laatste = None, 0, None
            time.sleep(2); continue
        if gemeld_pauze:
            meld("▶ Hervat."); gemeld_pauze = False
            stap_datum, stappen, hoek_dagen = None, 0, set()
        try:
            s = mod.staat()
        except Exception:
            s = {}
        # FM hangt: de mod beantwoordt /staat nog, maar zijn klok (elke seconde bijgewerkt op FM's hoofdthread)
        # staat stil. Na 2 minuten: terug naar de regie, die FM herstart en de laatste save laadt.
        if s.get("klok") != klok:
            klok, klok_sinds = s.get("klok"), time.time()
        elif time.time() - klok_sinds > 120:
            meld(f"🧊 FM reageert niet meer ({laatst_d}); FM wordt herstart en de laatste save geladen.")
            return "hangt"
        if not s.get("klaar"):
            time.sleep(3); continue
        d = speeldatum(s)
        if d and laatst_d and abs((d - laatst_d).days) > 40:
            d = None                  # geen speeldatum maar een datum uit een rapport (bv. 'Contract Expires 2028-6-30')
        if d:
            laatst_d = d
        if scum and wacht_uitslag and d and d > wacht_uitslag:
            # wedstrijddag voorbij: opslaan en uitslag uit de save lezen
            mod.opslaan()
            rs = uitslagen_op(scum["save"], wacht_uitslag, scum["clubs"])
            n = scum_pogingen.get(wacht_uitslag, 0)
            # gelijk: True = altijd opnieuw, getal = alleen binnen de eerste zoveel pogingen (Richard 1 nov 2026: 5)
            gelijk = scum.get("gelijk")
            gelijk_opnieuw = gelijk is True or (type(gelijk) is int and n < gelijk)
            slecht = [r for r in rs if r["voor"] < r["tegendoel"]
                      or (gelijk_opnieuw and r["voor"] == r["tegendoel"])]
            if not any(r["voor"] < r["tegendoel"] for r in rs):
                niet_verloren.setdefault(wacht_uitslag, n + 1)    # benchmark: simulaties tot winst of gelijk
            tekst = ", ".join(f"{r['voor']}-{r['tegendoel']}" for r in rs) or "geen uitslag gevonden"
            if slecht and n >= scum.get("max", 50):
                # Richard (22 okt): nooit een nederlaag accepteren; na het vangnet stoppen, niet doorspelen
                meld(f"✋ {wacht_uitslag}: na {n + 1} pogingen nog steeds verloren ({tekst}); gestopt zonder te accepteren.")
                shutil.copy(GAMES / f"{scum['save']} - voor wedstrijd.fm", GAMES / f"{scum['save']}.fm")
                mod.herlaad(scum["save"])
                return
            if slecht:
                scum_pogingen[wacht_uitslag] = n + 1
                shutil.copy(GAMES / f"{scum['save']} - voor wedstrijd.fm", GAMES / f"{scum['save']}.fm")
                routines.geheugen_terug("voor-wedstrijd")
                meld(f"🔁 {wacht_uitslag}: {tekst} → opnieuw (poging {n + 2})")
                if not herlaad_voor(mod, scum["save"], wacht_uitslag):
                    # 18 okt 2026 (FM27): het laden mislukte stil en de bot speelde door met de nederlaag
                    meld(f"✋ {wacht_uitslag}: de save van vóór de wedstrijd laadt niet; gestopt zonder door te spelen.")
                    return
                vorige, stil, zonder_effect, ir_pogingen, hoek_dagen = None, 0, {}, 0, set()
                scum_gedaan = None
                rotatie_dag = None        # 29 okt: opnieuw kiezen (vanaf poging 3 de beste elf, routines.rotatie)
            else:
                meld(f"✅ {wacht_uitslag}: {tekst}" + (f" (na {n + 1} pogingen)" if n else ""))
                info = routines.wedstrijd_info(mod, wacht_uitslag)
                # pogingen = simulaties tot de eerste winst of gelijkspel (zo meet de benchmark); gelijkspellen die
                # we daarna nog overspeelden staan in 'herhaald'
                log(soort="uitslag", datum=wacht_uitslag, pogingen=niet_verloren.pop(wacht_uitslag, n + 1), herhaald=n + 1,
                    uitslagen=[(r["team"], r["voor"], r["tegendoel"]) for r in rs],
                    info=[info if r["team"] == _club.AJAX else {} for r in rs])
            wacht_uitslag = None
            continue
        if d and start_d is None:
            start_d = d
        if transferstop and d and in_transferraam(d) and not in_transferraam(start_d):
            # transfers doet Richard: bij het begin van een transferperiode opslaan en stoppen
            meld(f"🛑 {d}: transferperiode begonnen; transfers doe jij. Ik stop"
                 + (" en sla op." if opslaan else "."))
            if opslaan:
                mod.opslaan()
            return "transfer"
        if d and d >= tot:
            meld(f"🏁 Speeldatum {d} bereikt (doel {tot}).")
            if opslaan:
                meld("💾 Opgeslagen." if mod.opslaan() else "⚠️ Opslaan is NIET gelukt.")
            return "klaar"
        knoppen = mod.knoppen()
        if stop_bij and stop_bij in knoppen:              # debug: stilstaan bij een scherm om het te verkennen
            meld(f"⏸ '{stop_bij}' in beeld ({d}); gestopt voor verkenning.")
            return
        beeld = (s.get("knop"), s.get("datum"), tuple(knoppen))
        stil = stil + 1 if beeld == vorige else 0
        if s.get("knop") == "Processing" or "Processing" in s.get("vlaggen", []):
            # FM verwerkt (kan in FM27 minutenlang duren op wedstrijddagen): niets doen, niet als 'vast' tellen;
            # de klok-bewaking (2 min stil) vangt een echte hang
            stil, vorige = 0, None
            time.sleep(2); continue
        if laatste:                                   # effect van de vorige modelkeuze vastleggen
            geschiedenis.append((laatste[1], beeld != laatste[0]))
            # per scherm elke knop maar één keer: voorkomt heen-en-weer tussen twee tabs
            zonder_effect.setdefault(laatste[0], set()).add(laatste[1])
            geschiedenis[:] = geschiedenis[-6:]
            laatste = None
        if d and d != stap_datum:                       # schermen zonder datum (gesprekken) wissen niets
            stap_datum, stappen, zonder_effect, ir_pogingen = d, 0, {}, 0
        vorige = beeld
        if stil >= 6:
            meld(f"✋ Vast op {s.get('knop')} ({d}); niets verandert meer. Knoppen: {knoppen[:12]}")
            return
        ir = next((k for k in knoppen if k.lower().startswith("instant result")), None)
        vk, vt = mod.voorste_laag()
        if any("Ensure the player is sold" in t for t in vt):
            routines.beloften_bijwerken(vt)
        if "Ok" in vk and ("Team Selection" in vt or any("unavailable for this match" in t or "cannot be registered" in t
                              or "not eligible" in t or "outfield players" in t for t in vt)):
            # speler in de opstelling die niet mag/kan spelen: melding weg, FM laat Quick Pick kiezen
            while "Ok" in mod.voorste_laag()[0]:
                if not mod.klik("Ok").get("ok"):
                    break
                time.sleep(0.15)
            # opnieuw kiezen volgens de rotatieregel (een kale Quick Pick zette altijd de beste elf neer)
            keuze = routines.rotatie(mod) if "Quick Pick" in mod.knoppen() else "geen Quick Pick"
            # FM27: 'Use Suggested Team' bevestigen (anders blijft de geschorste/geblesseerde speler staan → lus, 30 okt)
            for _ in range(3):
                vk2, vt2 = mod.voorste_laag()
                if "Yes" in vk2 and any("suggested team" in x.lower() for x in vt2):
                    mod.klik_zeker("Yes"); time.sleep(2); keuze = f"{keuze} + voorgestelde elf"
                else:
                    break
            ir_pogingen = 0; log(soort="opstelling", datum=d, reden=[t for t in vt if "match" in t][:1], keuze=keuze)
            print("🩹 onbeschikbare speler in de opstelling → Quick Pick")
        elif "Captain to be selected" in vt or ("Confirm Captain" in vk and "Review Captaincy" in vk):
            # aanvoerder vertrokken: vaste routine (de door FM meest geschikte speler)
            wie = routines.aanvoerder(mod)
            log(soort="besluit", datum=d, wat=f"aanvoerder: {wie}")
            if "Confirm Captain" in mod.knoppen():
                mod.klik_zeker("Confirm Captain"); time.sleep(2)
        elif (kop := next((k for k in ("Discuss Plans for Next Season", "Welcome Squad Back for Pre-Season",
                                                     "Discuss Competition Expectations and Promises") if k in vk),
                          None)) or ("Leave Meeting" in vk and "Team Meeting Room" in vt):
            # teambijeenkomst (einde seizoen / voorseizoen): vaste routine zonder beloften/doelen
            if kop:
                mod.klik_zeker(kop); time.sleep(3.5)
            log(soort="vangnet", datum=d, wat="teambijeenkomst: " + routines.teambijeenkomst(mod))
        elif any(t in ("Create New Tactic", "Choose a Tactical Style") for t in vt):
            # tactiekwizard op het opstellingsscherm: niet opslaan (dan blijft de save onspeelbaar), stoppen
            meld(f"✋ {d}: FM toont de wizard 'Create New Tactic' op het opstellingsscherm — gestopt zonder opslaan.")
            return
        elif "Confirmation" in vt and "Offer made" in vt and (bevestig := next((k for k in vk if k.startswith("Confirm") or k == "Accept"), None)):
            # laatste bevestiging van een transfer/huur (22 okt: het model klikte hier 'Cancel' en liet zo Gallas,
            # Riquelme, Bejarano en de huurdeals van Lieder/Boldewijn sneuvelen). Vaste regel: inkomend (de speler
            # komt van een andere club) → bevestigen; uitgaand alleen als het een verhuur is van een speler op de
            # verhuurlijst of een verkoop met belofte; anders annuleren.
            i = next((k for k, t in enumerate(vt) if re.match(r"^\d+ year-old", t)), None)
            wie = vt[i - 1] if i else ""
            club = vt[i + 1] if i is not None and i + 1 < len(vt) else ""
            g_ = routines.geheugen()
            eigen = club in ("Ajax", "AFC Ajax")
            ok = ((not eigen) or wie in g_.get("verhuren", {}) or wie in g_.get("verkoopbelofte", {})
                  or wie in g_.get("verkocht", {}))           # verkocht = bod geaccepteerd (buitenlander, goed bod)
            mod.klik_zeker(bevestig if ok else "Cancel"); time.sleep(2)
            log(soort="transfer" if not eigen else "verhuur", datum=d, speler=wie,
                inhoud=("bevestigd" if ok else "geannuleerd") + (" (inkomend)" if not eigen else " (uitgaand)"),
                reden="vaste regel bevestiging")
            print(f"✍️ {d} {wie}: {'bevestigd' if ok else 'geannuleerd'} ({'uitgaand' if eigen else 'inkomend'})")
        elif "Reject Loan Back" in vk and "Accept Loan Back" in vk:
            # terughuurverzoek van de verkopende club: afwijzen — aanwinsten komen naar Ajax (beste faciliteiten,
            # rotatie/eigen verhuur bepalen we zelf); 22 okt: het model koos willekeurig accept/reject
            mod.klik_zeker("Reject Loan Back"); time.sleep(2)
            log(soort="transfer", datum=d, speler="", inhoud="terughuur afgewezen", reden="vaste regel")
        elif "Confirm" in vk and any("leave this match to your staff" in t for t in vt):
            mod.klik_zeker("Confirm"); log(soort="instant_result", datum=d, knop="Confirm")     # IR-keten stap 2
        elif "Yes" in vk and (any("simulate match" in t.lower() for t in vt)
                              or (vt[:1] == ["Team Selection"] and set(vk) <= {"Yes", "No"})):
            # 'Proceed with simulate match?' — soms is de vraagtekst niet leesbaar, alleen de titel
            mod.klik_zeker("Yes"); log(soort="instant_result", datum=d, knop="Yes")             # IR-keten stap 3
            print(f"⚽ wedstrijd gesimuleerd"); ir_pogingen = 0
            if laatst_d:
                routines.intake_na_wedstrijd(laatst_d)
            if scum:
                wacht_uitslag = laatst_d
        elif "Confirm" in vk and any("collective win bonuses" in t for t in vt):
            # teambonussen per competitie: overal 'Normal' (redelijk voor de selectie, budget in balans)
            for k in [k for k in vk if k.startswith("Normal (")]:
                mod.klik(k); time.sleep(0.6)
            mod.klik_zeker("Confirm"); log(soort="vangnet", datum=d, wat="teambonussen: Normal + Confirm")
            print(f"💰 {d} teambonussen op Normal gezet")
        elif "Finalise Promises" in vk and any("before entering into proper contract talks" in t
                                               or "willing to enter into contract talks" in t for t in vt):
            # 1 nov 2026 (Ateya): variant 'willing to enter into contract talks but … further incentives'; het
            # model brak die af. Vaste routine: beloften schrappen en afronden
            from autofm.mod.client import FM as _FM
            if _FM != "26":
                from autofm.mod.contract import beloften27
                weg = beloften27(mod); log(soort="vangnet", datum=d, wat=f"beloften: geschrapt {weg}, afgerond")
            else:
                routines.beloften_afronden(mod); log(soort="vangnet", datum=d, wat="voorlopige afspraken afgerond")
        elif "Negotiate Contract" in vk:
            mod.klik_zeker("Negotiate Contract"); log(soort="vangnet", datum=d, wat="contractgesprek gestart")
        elif "Enter Contract Negotiations" in vk and (any(k.startswith("Hand Over to") for k in vk) or "Walk Away" in vk):
            # 28 okt: het model gaf de contractgesprekken van Vieira/Sagnol aan de assistent ('Hand Over to …'),
            # dan gelden onze regels (5 jaar, min-fee-clausules weg) niet: zelf onderhandelen
            mod.klik_zeker("Enter Contract Negotiations"); log(soort="vangnet", datum=d, wat="contractgesprek zelf gestart")
        elif (d and scum and aan("kopen") and in_transferraam(d) and s.get("knop") in ("CanContinue", "Messages")
              and (koop_dag is None or (d - koop_dag).days >= 7)):
            # koopronde (transfers.py): doelwitten uit de save, max. 2 biedingen per transferperiode
            koop_dag = d
            from autofm.mod import transfers
            for naam, r, sp in transfers.ronde(mod, str(GAMES / f"{scum['save']}.fm"), d):
                log(soort="transfer", datum=d, speler=naam, inhoud=r,
                    reden=f"Nederlands talent: {sp['leeftijd']} jr, PA {sp['pa']}"
                          f"{', ' + sp['persoonlijkheid_afgeleid'] if sp.get('persoonlijkheid_afgeleid') else ''}")
            vorige, stil = None, 0
        elif (s.get("knop") == "NeedAction" and d and aan("biedingen") and bied_pogingen.get(d, 0) < 2
              and ("View All Offers" in vk or "Review Transfer Offer" in hoekknop_label(knoppen))):
            # binnenkomende transfer-/huurbiedingen: v1 alles afwijzen (routines.biedingen_afwijzen); max 2× per
            # dag (8 jan 2027: de eerste ronde viel te vroeg, daarna bleef FM op 'Review Transfer Offer' staan)
            bied_pogingen[d] = bied_pogingen.get(d, 0) + 1
            for naam in routines.biedingen_afwijzen(mod, save_pad=str(GAMES / f"{scum['save']}.fm") if scum else None):
                extra = naam.split(" (", 1)[1].rstrip(")") if " (" in naam else ""
                log(soort="transfer", datum=d, speler=naam.split(" (")[0],
                    inhoud=extra or "bod afgewezen",
                    reden=("huur zonder koopoptie: minuten maken (Richard 28 okt)" if "verhuurd" in extra
                           else "verkopen voor een goed bod (Richard 27-28 okt)" if ("buitenlander" in extra
                                                                                     or "lage PA" in extra
                                                                                     or "verkoopbaar" in extra)
                           else "verkooplijst/verkoopbelofte" if extra else "kernspeler of Nederlander: niet verkopen"))
            vorige, stil = None, 0
        elif (deleg := next((k for k in vk if k.startswith("Delegate") and "Press Conference" in k), None)):
            # persconferenties blijvend aan de assistent (testrun 24 jan 2027: 'Send …' deed soms niets)
            mod.klik_zeker(deleg); log(soort="vangnet", datum=d, wat=f"gedelegeerd: {deleg}")
        elif "Training Sessions" in vt and "Cancel" in vk:
            # sessiekiezer van het trainingsschema staat open (niet door ons bedoeld): dicht, niets wijzigen
            mod.klik_zeker("Cancel"); log(soort="vangnet", datum=d, wat="trainingssessie-kiezer gesloten")
        elif d and aan("scouten") and (scout := routines.scout_naam(vt)) and routines.geheugen()["gescout"].get(scout) != d.isoformat():
            # Scouting Finished: dezelfde speler opnieuw scouten (houdt zijn interesse in onze club warm)
            uitkomst = routines.opnieuw_scouten(mod, scout, d)
            log(soort="scouting", datum=d, speler=scout, uitkomst=uitkomst)
        elif d and ORANJE_ZELF <= d <= ORANJE_ZELF_TOT and ("Ask Assistant to Pick" in knoppen or ("Use Suggested Squad" in vk
                                         and not any(x.startswith("Are you sure") for x in vt))):
            # Richard 10-11 nov 2026: de WK-selectie kiest hij zelf → niets kiezen. Run 6: selectie op 3 mei ('Use
            # Suggested Squad'), registratie op 14 mei ('Ask Assistant to Pick'). Wegklikken en doorspelen; komt het
            # scherm dezelfde dag steeds terug (doorspelen geblokkeerd), dan opslaan en stoppen
            oranje_weg[d] = oranje_weg.get(d, 0) + 1
            if oranje_weg[d] > 3:
                meld(f"✋ {d}: de Oranje-selectie houdt het doorspelen tegen; die kies jij. Ik sla op en stop.")
                if opslaan:
                    meld("💾 Opgeslagen." if mod.opslaan() else "⚠️ Opslaan is NIET gelukt.")
                return "klaar"
            print(f"🇳🇱 {d}: Oranje-selectie in beeld; niets gekozen, terug naar de club")
            routines.clubweergave(mod); mod.klik("PORTAL"); time.sleep(2)
            vorige, stil = None, 0
        elif "Ask Assistant to Pick" in knoppen and selectie_dag != d:
            # selectie/registratie (bv. interlandselectie): de assistent kiest, dan indienen en bevestigen
            selectie_dag = d
            mod.klik_zeker("Ask Assistant to Pick"); time.sleep(1.5)
            routines.onbeschikbaren_eruit(mod)            # geblesseerde/geschorste speler houdt Confirm anders grijs
            mod.klik_zeker("Confirm"); time.sleep(1.5)
            if "Confirm" in mod.voorste_laag()[0]:
                mod.klik_zeker("Confirm")
            print(f"📋 {d} selectie door de assistent gekozen en ingediend"); log(soort="selectie", datum=d)
        elif ("Suggest Terms" in knoppen or "Finalise Deal" in knoppen) and in_onderhandeling(mod):
            wie = next((t[1:-1] for t in vt if t.startswith("(") and t.endswith(")") and len(t) > 4), "")
            from autofm.mod import transfers as tr_
            tg = tr_.geheugen()
            # eigen aankoop (bod of werving: jonge spelers met hoge PA) → 5 jaar (Richard 27 okt)
            eigen = wie and (wie in tg.get("biedingen", {}) or wie in tg.get("werving", {}))
            from autofm.mod.client import FM as _FM
            from autofm.mod.contract import onderhandel27
            # 30 okt 2026: zo tekenden Lukaku (34) en Ceara (32) — het model had ze benaderd en deze routine rondde
            # elk gesprek af — en kreeg overtollige jeugd (Álvarez Pérez) een nieuw contract. Alleen eigen spelers
            # die niet op de transferlijst staan, en eigen aankopen/werving; anders het gesprek beëindigen.
            ajax = routines.eigen_spelers(str(GAMES / f"{scum['save']}.fm")) if scum else {}
            lijst = routines.geheugen().get("transferlijst", {})
            van_ons = wie and any(n == wie or n.endswith(" " + wie.split()[-1]) and n.split()[0][0] == wie[0] for n in ajax)
            op_lijst = wie and any(n == wie or n.endswith(" " + wie.split()[-1]) for n in lijst)
            if _FM != "26" and wie and not eigen and (not van_ons or op_lijst):
                # 7 dec 2027: contractverlenging (Ayyıldız) heeft alleen 'Cancel Negotiations' → 318× hetzelfde scherm
                stop_knop = next((k for k in ("Exit Talks", "Cancel Negotiations", "Walk Away")
                                  if k in mod.voorste_laag()[0]), None)
                if stop_knop:
                    mod.klik_zeker(stop_knop); time.sleep(1.5)
                    bev = next((k for k in ("Confirm", "Yes") if k in mod.voorste_laag()[0]), None)
                    if bev:                              # 'Are you sure you want to cancel negotiations?'
                        mod.klik_zeker(bev)
                else:
                    routines._esc(mod)
                print(f"📝 {d} contract {wie}: niet onderhandeld ({'transferlijst' if op_lijst else 'geen eigen speler'})")
                log(soort="contract", datum=d, speler=wie, uitkomst="gesprek beëindigd", reden="geen eigen speler of overtollig")
                vorige, stil = None, 0
                continue
            uitkomst = (onderhandel27(mod, log=print, min_jaren=5 if eigen else None, verlenging=bool(van_ons) and not eigen) if _FM != "26"
                        else onderhandel(mod, log=print, min_jaren=5 if eigen else None))   # vaste routine, niet het model
            if _FM != "26" and "Exit Talks" in mod.voorste_laag()[0]:
                mod.klik_zeker("Exit Talks")
            print(f"📝 {d} contract {wie}: {uitkomst}"); log(soort="contract", datum=d, speler=wie, uitkomst=uitkomst)
        elif ir and rotatie_dag != laatst_d and "Quick Pick" in knoppen:
            # vóór de wedstrijd: opstelling roteren (routines.rotatie), daarna pas opslaan + Instant Result
            rotatie_dag = laatst_d
            log(soort="rotatie", datum=laatst_d, keuze=routines.rotatie(mod, poging=scum_pogingen.get(laatst_d, 0),
                                                                  dag=laatst_d if aan("talenten") else None))
        elif ir:
            # één klik opent het bevestigingsvenster (geen herhaalklikken: die stapelen vensters)
            if scum and scum_gedaan != laatst_d:
                # vóór de wedstrijd: opslaan + kopie (de kopie is het herlaadpunt bij verlies)
                if mod.opslaan():
                    shutil.copy(GAMES / f"{scum['save']}.fm", GAMES / f"{scum['save']} - voor wedstrijd.fm")
                    routines.geheugen_bewaar("voor-wedstrijd")
                    print(f"💾 {laatst_d} opgeslagen vóór de wedstrijd")
                scum_gedaan = laatst_d
                continue
            ir_pogingen += 1
            if ir_pogingen > 3:
                meld(f"✋ Instant Result lukt niet na 3 pogingen ({d}); voorste venster: {vk[:8]} {vt[:3]}")
                return
            r = mod.klik(ir); log(soort="instant_result", datum=d, knop=ir, antwoord=r)
        elif (d and aan("biedingen") and ({"View Offer", "Accept"} & set(vk)) and (bkop := routines.bod_kop(vt))
              and bod_gezien.get(bkop) != d):
            # FM27-biedingsbericht: vaste regels (routines.bod27), nooit het model
            bod_gezien[bkop] = d
            r = routines.bod27(mod, vt, vk, str(GAMES / f"{scum['save']}.fm") if scum else None)
            log(soort="transfer", datum=d, inhoud=r)
            vorige, stil = None, 0
        elif "Leave Match" in vk and not ir and s.get("knop") == "CanContinue":
            # wedstrijdscherm/-verslag dat het model opende (10 apr 2027): terug, niet blijven hangen
            mod.klik_zeker("Leave Match"); log(soort="vangnet", datum=d, wat="Leave Match")
            vorige, stil = None, 0
        elif "Take Part" in vk and "Decline" in vk and any("deadline day" in x.lower() for x in vt):
            # media-uitnodiging voor deadline day: niet meedoen
            mod.klik_zeker("Decline"); log(soort="vangnet", datum=d, wat="deadline day: Decline")
            vorige, stil = None, 0
        elif s.get("knop") == "NeedAction" and "Confirm Destination" in (alles_ := mod.tekst()):
            # FM27 'Must Respond' met keuzelijst (trainingskamp, 4 jun 2027: model bleef 30 stappen hangen):
            # lijst openen en een bestemming in Europa kiezen (korte reis), anders de eerste
            mod.klik_muis("Confirm Destination"); time.sleep(1.5)
            opties = [x for x in mod.tekst() if x not in alles_ and ", " in x]
            keuze = next((o for o in opties if any(l in o for l in ("Netherlands", "Austria", "Germany", "Spain",
                                                                     "Portugal", "Switzerland", "Belgium"))),
                         opties[0] if opties else None)
            if keuze:
                mod.klik_muis(keuze); time.sleep(1.5)
            log(soort="vangnet", datum=d, wat=f"trainingskamp: {keuze}")
            vorige, stil = None, 0
        elif (fysio := next((b for b in vk if b.startswith("Leave To Physio")), None)):
            # blessure: medische staf laat het (gratis) afhandelen — vaste regel, niet het model
            mod.klik_zeker(fysio); log(soort="vangnet", datum=d, wat=f"blessure: {fysio}")
            vorige, stil = None, 0
        elif "Use Suggested Squad" in vk and not any(x.startswith("Are you sure") for x in vt):
            # bondscoach (17 sep 2027): selectie voor Oranje via het voorstel van de assistent; het model klikte
            # wel 'Use Suggested Squad' maar daarna 'No' en bleef 30 stappen rondlopen
            mod.klik_zeker("Use Suggested Squad"); log(soort="vangnet", datum=d, wat="Oranje: voorgestelde selectie")
            vorige, stil = None, 0
        elif "Yes" in vk and any(x.startswith("Are you sure you wish to use")
                                 and ("suggested team" in x or "suggested squad" in x) for x in vt):
            squad = any(x.startswith("Are you sure you wish to use") and "suggested squad" in x for x in vt)
            mod.klik_zeker("Yes"); log(soort="vangnet", datum=d, wat="voorgestelde elf bevestigd")
            if squad and d and aan("oranje") and scum:
                # Richard 2 dec 2026: de vijf Nederlanders met de hoogste PA altijd in de Oranje-selectie
                time.sleep(2)
                try:
                    uit = routines.oranje_aanvullen(mod, str(GAMES / f"{scum['save']}.fm"), d)
                    log(soort="selectie", datum=d, wat="Oranje: vaste kern", uitkomst=uit)
                except Exception as e:                    # nooit de speellus breken op een ongeteste routine
                    print(f"⚠️ {d} Oranje-kern: {e!r}")
                routines.clubweergave(mod); mod.klik("PORTAL"); time.sleep(2)
            vorige, stil = None, 0
        elif "Yes" in vk and any(x.startswith("Are you sure you want to delegate") and "press" in x.lower() for x in vt):
            mod.klik_zeker("Yes"); log(soort="vangnet", datum=d, wat="delegeren bevestigd")
            vorige, stil = None, 0
        elif "Send Assistant" in vk and (s.get("knop") == "PressConference" or any("press conference" in x.lower() for x in vt)):
            # persconferentie (FM27): de assistent sturen. Nooit 'Delegate to …': die knop hoort bij stafadvies en geeft de
            # individuele training van een team weg; de oude test sloeg ook aan op nieuwskoppen in de inbox (De Blois en
            # Van Breugel, feb 2029: 45 van de 49 jeugdspelers teruggezet, 3 nov 2026)
            mod.klik_zeker("Send Assistant"); log(soort="vangnet", datum=d, wat="persconferentie: Send Assistant")
            vorige, stil = None, 0
        elif (intro := next((b for b in INTRO_UIT if b in vk), None)):
            # FM27 (29 okt): tientallen introductierondleidingen; voor de bot nutteloos en het model verdwaalt erin
            # (TransferRoom-wens, trainingsschema). Altijd overslaan, zonder model en buiten de 30 stappen per dag.
            mod.klik_zeker(intro); log(soort="vangnet", datum=d, wat=f"introductie overgeslagen ({intro})")
            vorige, stil = None, 0
        elif "Confirm" in vk and "Cancel" in vk and any(("skip" in x.lower() or "decline" in x.lower()) and "?" in x for x in vt):
            # 'Are you sure you want to skip this tutorial?' → niet meer tonen + bevestigen
            if any("Do not show" in x for x in vt):
                mod.klik_muis(next(x for x in vt if "Do not show" in x)); time.sleep(0.8)
            mod.klik_zeker("Confirm"); log(soort="vangnet", datum=d, wat="overslaan bevestigd")
            vorige, stil = None, 0
        elif any(re.match(r"^Step \d+ of \d+$", x) for x in vt) and ({"Next", "Confirm"} & set(vk)):
            # FM27-wizard (standaardsituaties e.d.): per stap de keuze van de staf ('Staff Preference'), dan verder
            if "Staff Preference" in vt:
                mod.klik_muis(vt[vt.index("Staff Preference") - 1]); time.sleep(0.8)
            knop = "Next" if "Next" in vk else "Confirm"
            mod.klik_zeker(knop); log(soort="vangnet", datum=d, wat=f"wizard: stafvoorkeur + {knop}")
            vorige, stil = None, 0
        elif (door := next((b for b in INTRO_DOOR if b in vk), None)):
            mod.klik_zeker(door); log(soort="vangnet", datum=d, wat=f"rondleiding: {door}")
            vorige, stil = None, 0
        elif "Confirm pre-season dates" in vt:
            # taak bij deelname aan het WK voor clubs (28 mei 2029): keuzelijst, de voorgestelde datum houden; het model zag hem niet
            mod.klik_muis("Confirm pre-season dates"); time.sleep(1.5)
            datum = next((x for x in routines._menu(mod) if "Pre-season lasts" in x), None)
            if datum:
                mod.klik_muis(datum); time.sleep(2)
            log(soort="vangnet", datum=d, wat=f"voorseizoen: {datum}")
            vorige, stil = None, 0
        elif (d and scum and _FM27 and aan("jeugd") and s.get("knop") in ("CanContinue", "Messages", "NeedAction")
              and routines.intake_nodig(d)):
            # vóór de berichten: de kandidaten staan er zodra de intakedag begint; opnieuw vanaf de dag ervoor (Richard 3 nov 2026)
            r = routines.intake27(mod, GAMES / f"{scum['save']}.fm", d, log=meld)
            if r == "herlaad":
                # terug naar de beste lichting is dezelfde dag; anders moet de datum echt terug zijn
                doel = d if routines.geheugen().get("intake_definitief") else d - datetime.timedelta(days=1)
                if not herlaad_voor(mod, scum["save"], doel):
                    meld(f"✋ {d}: de save van vóór de intake laadt niet; gestopt.")
                    return
                scum_gedaan, rotatie_dag = None, None
            elif r == "klaar":
                meld(f"🌱 {d} youth intake klaar")
            vorige, stil, zonder_effect, ir_pogingen, hoek_dagen = None, 0, {}, 0, set()
        elif s.get("knop") == "NeedAction" and d and d not in hoek_dagen:
            # eerst FM zelf laten wijzen: de hoekknop brengt je naar het item dat een antwoord vraagt
            print(f"➡️  {d} NeedAction: hoekknop '{hoekknop_label(knoppen)}'")
            mod.hoekknop()
            hoek_dagen.add(d)                            # één keer per dag; niet midden in een gesprek
            time.sleep(2)                                # FM wisselt van scherm; daarna pas kijken
            laatste = (beeld, HOEK)
        elif s.get("knop") == "NeedAction" or stil >= 2:
            stappen += 1
            if stappen in (10, 20):
                # FM27: soms reageert de hoekknop alleen op een echte muisklik (22 mrt 2027, Action message)
                mod.hoek_muis(); log(soort="vangnet", datum=d, wat="hoekknop met de muis"); time.sleep(2)
                laatste = None; continue
            if stappen > 30:
                meld(f"✋ 30 modelstappen op {d} zonder dat de dag verder gaat; ik stop. Laatste knoppen: {knoppen[:12]}")
                return
            if stil >= 2 and "Confirm" in vk and "Confirm" not in zonder_effect.get(beeld, set()) \
                    and len(zonder_effect.get(beeld, set())) >= 2:
                # formulier (opties + Confirm) waar het model alleen opties blijft kiezen: bevestigen
                mod.klik_zeker("Confirm"); laatste = (beeld, "Confirm")
                log(soort="vangnet", datum=d, wat="formulier bevestigd", opties=sorted(zonder_effect.get(beeld, set())))
                time.sleep(pauze); continue
            # alleen het voorste venster aan het model (vk, vt hierboven gelezen)
            scherm = [f"(corner button: {s.get('knop')})"] + vt
            hoeklabel = hoekknop_label(knoppen)
            keuze = kies(scherm, vk or knoppen, model=model, hoeklabel=hoeklabel,
                         zonder_effect=zonder_effect.get(beeld, set()), geschiedenis=geschiedenis)
            log(soort="llm", datum=d, staat=s.get("knop"), keuze=keuze, scherm=scherm[:80])
            if keuze["knop"] == "WACHT" and HOEK not in zonder_effect.get(beeld, set()):
                keuze = {**keuze, "knop": HOEK, "reden": "model wist het niet; hoekknop laat FM de weg wijzen"}
            if keuze["knop"] == "WACHT":
                wacht_teller += 1
                if wacht_teller < 3:                     # scherm was misschien nog niet gewisseld: opnieuw kijken
                    zonder_effect.pop(beeld, None)
                    time.sleep(2.5)
                    continue
                meld(f"✋ Model wacht ({d}): {keuze.get('reden')}. Keuzes: {keuze['opties'][:10]}")
                return
            wacht_teller = 0
            print(f"🤖 {d} {s.get('knop')}: '{keuze['knop']}' — {keuze.get('reden')}")
            mod.hoekknop() if keuze["knop"] == HOEK else mod.klik_zeker(keuze["knop"])
            laatste = (beeld, keuze["knop"])
        elif (d and scum and s.get("knop") in ("CanContinue", "Messages")
              and aan("jeugd") and routines.youth_intake_nodig(mod, d, vt + knoppen)):
            # jeugdlichting: eerst opslaan (dan staan de kandidaten met PA in de save), dan de regel toepassen
            mod.opslaan()
            uit = routines.youth_intake(mod, str(GAMES / f"{scum['save']}.fm"), d)
            for naam, r in uit:
                log(soort="jeugd", datum=d, speler=naam, inhoud=r)
            meld(f"🌱 {d} youth intake: {sum('aangeboden' in r or 'aanbod staat' in r for _, r in uit)} contracten, "
                 f"{sum('ingetrokken' in r for _, r in uit)} ingetrokken")
            vorige, stil = None, 0
        elif d and scum and aan("verlengen") and s.get("knop") in ("CanContinue", "Messages") and routines.maandelijks("verleng", d):
            # verlengronde: hoge CA/PA met < 3 seizoenen contract (eerst de zaakwaarnemer, vanaf 30 jaar max 3 jaar)
            from autofm.mod.contract import verleng_ronde
            for naam, r, sp in verleng_ronde(mod, str(GAMES / f"{scum['save']}.fm"), d):
                log(soort="verlenging" if r.startswith("akkoord") else "verlenging_poging", datum=d, speler=naam, inhoud=r,
                    reden=f"CA {sp['ca']} / PA {sp['pa']}, contract tot {sp['contract_tot']}")
            vorige, stil = None, 0
        elif d and scum and aan("werven") and s.get("knop") in ("CanContinue", "Messages") and routines.maandelijks("werf", d, halve=in_transferraam(d)):
            # wervingsronde: hoge PA + goede persoonlijkheid, NL-voorkeur, clubloze spelers; eerst de zaakwaarnemer
            from autofm.mod import transfers
            meting = routines.selectie_meting(str(GAMES / f"{scum['save']}.fm"), d)
            log(soort="meting", datum=d, speler="Ajax eerste team",
                inhoud=f"gem. CA {meting.get('ca')} / PA {meting.get('pa')} (basis-11 CA {meting.get('ca_basis')}, {meting.get('spelers')} spelers)")
            for naam, r, sp in transfers.werf_ronde(mod, str(GAMES / f"{scum['save']}.fm"), d,
                                                    max_succes=4 if in_transferraam(d) else 2):
                echt = r.startswith(("contract aangeboden", "bod uitgebracht"))
                log(soort="transfer" if echt else "werving", datum=d, speler=naam, inhoud=r,
                    reden=f"{sp['leeftijd']} jr, PA {sp['pa']}, Professionalism {sp['verborgen']['Professionalism']}"
                          f"{', ' + sp['persoonlijkheid_afgeleid'] if sp.get('persoonlijkheid_afgeleid') else ''}")
            vorige, stil = None, 0
        elif d and scum and aan("staf") and s.get("knop") in ("CanContinue", "Messages") and routines.maandelijks("staf", d):
            # stafronde (benchmark-actie): coachvacatures vullen voor de zwakste trainingscategorieën, dan
            # de assistent de coaches laten verdelen
            from autofm.mod import staf
            for naam, r in staf.staf_ronde(mod, d, save_pad=str(GAMES / f"{scum['save']}.fm")):
                log(soort="staf" if r.startswith("aanbod") else "staf_poging", datum=d, speler=naam, inhoud=r)
            vorige, stil = None, 0
        elif d and aan("verhuren") and s.get("knop") in ("CanContinue", "Messages") and routines.geheugen().get("verhuur_gepland"):
            # huurbeloften nakomen: speler op 'Available for loan' (biedingen worden dan geaccepteerd)
            g_ = routines.geheugen()
            for naam in list(g_.get("verhuur_gepland", {})):
                ok = routines.verhuur_aanbieden(mod, naam)
                g_ = routines.geheugen(); g_["verhuur_gepland"].pop(naam, None); routines.bewaar(g_)
                log(soort="verhuur", datum=d, speler=naam, inhoud="beschikbaar voor verhuur" if ok else "niet gelukt",
                    reden="belofte: suitable loan move")
            vorige, stil = None, 0
        elif d and aan("verkopen") and s.get("knop") in ("CanContinue", "Messages") and routines.verkoop_nodig(d):
            # verkooplijst opvolgen: zaakwaarnemer naar marktinteresse, geïnteresseerde club uitnodigen
            from autofm.mod import transfers
            for naam, r in transfers.verkoop_ronde(mod, d):
                log(soort="verkoop", datum=d, speler=naam, inhoud=r, reden="verkooplijst: actief aanbieden")
            vorige, stil = None, 0
        elif d and scum and aan("afstoten") and s.get("knop") in ("CanContinue", "Messages") and routines.afstoten_nodig(d):
            # benchmark 'overtollig': spelers buiten de beste 30 (CA én PA) op de transferlijst
            for r in routines.afstoten27(mod, str(GAMES / f"{scum['save']}.fm"), d, log=meld):
                log(soort="verkoop", datum=d, wat="transferlijst", inhoud=r)
            vorige, stil = None, 0
        elif (d and aan("scouten") and _FM27 and s.get("knop") in ("CanContinue", "Messages")
              and routines.scoutberichten_nodig(d)):
            # Scouting Finished-berichten in de inbox: die spelers opnieuw scouten (interesse warm houden)
            r = routines.scoutberichten(mod, d, log=print)
            if r:
                meld(f"🔭 {d} scoutberichten: {', '.join(r)}")
            log(soort="scouting", datum=d, wat="berichten", inhoud=r)
            vorige, stil = None, 0
        elif d and aan("shortlist") and s.get("knop") in ("CanContinue", "Messages") and routines.shortlist_nodig(d):
            # Richard 31 okt 2026: shortlist blijven scouten, in de hoop dat ze in januari willen komen
            r = routines.shortlist_scouten(mod, d, log=meld)
            log(soort="scouting", datum=d, wat="shortlist", inhoud=r)
            vorige, stil = None, 0
        elif d and aan("kopen") and s.get("knop") in ("CanContinue", "Messages") and routines.maandelijks("kopen", d):
            from autofm.mod import transfers as tr_
            for naam in routines.KOPEN_27:
                uit = tr_.bied27(mod, naam, delen=routines.KOPEN_DELEN)
                print(f"💰 {d} bod op {naam}: {uit}"); log(soort="transfer", datum=d, speler=naam, uitkomst=uit)
            routines.clubweergave(mod); mod.klik("PORTAL"); time.sleep(2)
            vorige, stil = None, 0
        elif d and aan("coaches") and s.get("knop") in ("CanContinue", "Messages") and routines.maandelijks("coaches", d):
            sterren = routines.coaches_verdelen(mod)
            log(soort="staf", datum=d, wat="coaches verdeeld", sterren=sterren)
            vorige, stil = None, 0
        elif (d and scum and d.month == 6 and s.get("knop") in ("CanContinue", "Messages")
              and routines.geheugen().get("seizoen_save") != d.year):
            # einde seizoen (Richard 30 okt 2026): opslaan, benchmark meten en verder in een nieuwe save
            # 'Claude - AjaxNL - <seizoennummer> - <benchmarkscore>'
            nieuw = seizoen_save(mod, scum["save"], d)
            if nieuw:
                scum["save"] = nieuw
            vorige, stil = None, 0
        elif d and aan("praise") and s.get("knop") in ("CanContinue", "Messages") and routines.praise_nodig(d):
            # eens per maand, op een rustig moment: spelers met trainingsrating > 8.0 prijzen
            geprezen = routines.praise(mod, d)
            log(soort="praise", datum=d, spelers=geprezen)
            mislukt = routines.geheugen().get("praise_mislukt", 0)
            print(f"🏋️ {d} praise: {', '.join(geprezen) or 'niemand geprezen'}"
                  + (f"; {mislukt} niet gelukt" if mislukt else ""))
            vorige, stil = None, 0
        elif d and aan("training") and s.get("knop") in ("CanContinue", "Messages") and training27.training_nodig(d):
            # focus Quickness/Agility en IP-rol op de wedstrijdpositie (Richard, 3 nov 2026)
            training27.ronde(mod, d)
            vorige, stil = None, 0
        elif d and aan("schema") and s.get("knop") in ("CanContinue", "Messages") and training27.schema_nodig(d):
            # ZaZ-weekschema naar het aantal wedstrijden in die week (Richard, 6 dec 2026); wekelijks, want
            # bekerrondes en Europese data komen er later bij
            training27.schema_ronde(mod, d)
            vorige, stil = None, 0
        else:
            mod.hoekknop()
        time.sleep(pauze)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--tot", required=True, help="speeldatum JJJJ-MM-DD waarop gestopt wordt")
    a.add_argument("--sleutel", required=True)
    a.add_argument("--adres", default="http://127.0.0.1:8765")
    a.add_argument("--model", default="qwen2.5:7b-instruct")
    a.add_argument("--opslaan", action="store_true", help="opslaan zodra de datum bereikt is")
    a.add_argument("--stop-bij", default="", help="debug: stop zodra deze knop in beeld is")
    a.add_argument("--save", default="", help="naam van de save: zet 'opnieuw bij verlies' aan")
    a.add_argument("--clubs", default=",".join(map(str, sorted(_club.ONZE_TEAMS))), help="clubindexen van onze teams (config/club.json)")
    a.add_argument("--ook-gelijk", action="store_true", help="ook bij gelijkspel opnieuw")
    x = a.parse_args()
    scum = ({"save": x.save, "clubs": {int(c) for c in x.clubs.split(",")}, "max": 50, "gelijk": x.ook_gelijk}
            if x.save else None)
    speel(Mod(x.sleutel, x.adres), datetime.date.fromisoformat(x.tot), x.model, x.opslaan, stop_bij=x.stop_bij,
          scum=scum)


if __name__ == "__main__":
    main()
