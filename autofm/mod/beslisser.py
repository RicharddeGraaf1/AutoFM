"""NeedAction-beslisser: een lokaal model (Ollama) kiest één knop uit wat er op het scherm staat.

Het antwoord is via een JSON-schema beperkt tot de zichtbare knoppen + "WACHT", dus het model kan
geen knop verzinnen. Gevaarlijke knoppen worden vooraf weggefilterd (harde vangrail, los van het model).
"""
import json
import pathlib
import re
import urllib.request

INSTRUCTIES = pathlib.Path(__file__).resolve().parents[2] / "config" / "llm_instructies.md"

# knoppen die nooit door de bot gedrukt worden, ongeacht wat het model wil (kleine letters, 'bevat')
# 2029: het model startte een trait-training (Mokio) en zette Bissouma op vertrek ("Set For Release")
VERBODEN = ["delegate", "assign all", "start training", "set for release", "promise", "target", "withdraw", "delay transfer", "holiday", "quit", "resign", "delete", "apply for job", "attend", "go to match", "watch", "retire",
            # FM27 (29 okt 2026): het model maakte in de introductie een TransferRoom-wens aan
            "requirement", "transferroom", "scouting assignment",
            # biedingen accepteren/afwijzen doet alleen de vaste routine (routines.biedingen_afwijzen)
            "accept offer", "accept bid", "reject offer", "remaining offers", "reject all",
            # 17 sep 2027: model begon een zaakwaarnemergesprek over een keeper (vastgelopen in de keuzes)
            "ask agent", "make an offer", "approach to sign",
            # scoutingfocus aanmaken/wijzigen (29 dec 2026: model bleef in 'Create New Focus' hangen)
            "focus", "scouting range", "assign scouts",
            # verantwoordelijkheden/training overnemen (2 jan 2027: model nam Mokio's individuele training over)
            "take control", "match report",
            # spelers/staf benaderen (29 mei 2027: model benaderde Lukaku en Ceara; aankopen alleen via transfers.py)
            "approach to sign", "offer contract", "make offer",
            # 2 jan 2028 (2J): model brak de onderhandeling met Ateya af op het beloftescherm (speel.py rondt dat af)
            "cancel negotiations",
            # 3 nov 2026: stafadviezen ('Apply Available Actions', 'Actions (8)', 'Apply Advice') beëindigden individuele
            # training en wijzigden focus; 'Propose Playing Time' is een belofte
            "apply", "actions (", "playing time", "trait"]


# navigatie/menu-knoppen die bij een beslissing niet relevant zijn
MENU = {"Portal", "Squad", "Recruitment", "Match Day", "Club", "Career", "Search", "Overview",
        "Messages", "Calendar", "News Site", "Fixture Schedule", "Stages", "Opposition Report",
        "All", "New", "Bookmarks", "See All News",
        # kalender/trainingsschema: daar heeft het model niets te zoeken (2 feb: sessies omgegooid)
        "Training", "General", "Fixtures", "Today", "Tactics", "Set Pieces", "Pens", "Opposition"}


MENU_KLEIN = {m.lower() for m in MENU} | {"player database", "transfer activity", "competitions", "first team",
                                         "data hub", "news", "portal", "dynamics", "loans", "youth setup",
                                         # FM27 (29 okt): het model ging in de introductie het trainingsschema omgooien
                                         "rest", "travel", "initial pre-season schedule", "copy", "paste", "clear"}
# trainingssessies (FM27-namen): nooit door het model
TRAINING = ("conditioning", "ball work", "possession shape", "pressing", "build up", "chance creation",
            "line of engagement", "passing style", "individual development", "schedule", "intensity",
            # FM27 seizoen 2: model stopte/startte individuele training en zwakkere-voet-training (verboden terrein)
            "individual training", "weaker foot", "new position", "new role", "training focus")

FILTER = re.compile(r"^((Tasks|Unread|New|All)( \(\d+\))?|Calendar \d{4})$")   # inbox-filtertabs, kalenderwidget: navigatie


def kandidaten(knoppen: list[str]) -> list[str]:
    # FM27: menu's in hoofdletters (SQUAD, RECRUITMENT) en widgetkoppen in hoofdletters (NEXT OPPOSITION REPORT)
    return [k for k in knoppen if k.lower() not in MENU_KLEIN and not (k.isupper() and len(k) > 3) and not FILTER.match(k) and (len(k) > 2 or k in ('No', 'Ok', 'OK')) and len(k) <= 60 and not k.isdigit()
            and not any(v in k.lower() for v in VERBODEN + list(TRAINING))]


HOEK = "CORNER BUTTON"          # pseudo-knop: de hoekknop rechtsboven (FM brengt je zelf naar de taak)

# Transfer-/contractschermen: het model mag hier nooit iets afbreken (22 okt: 18× 'Cancel' op 'Offer made' liet
# eigen aankopen en huurdeals sneuvelen; ook 'Walk Away', 'Withdraw', 'Delay Transfer', 'Exit Talks'). Afhandelen
# van biedingen, bevestigingen, contracten en terughuur gebeurt met vaste regels in speel.py; het model krijgt op
# zulke schermen alleen niet-afbrekende knoppen, en anders WACHT/hoekknop.
TRANSFER_CONTEXT = ("Offer made", "Transfer Offer", "Confirm Transfer", "Contract Negotiation", "loan back",
                    "Loan Offer", "Negotiate Contract", "Finalise Deal", "transfer offer", "Approach To Sign",
                    # FM27-bericht: 'Diriyah make €575K offer for Berghuis' met knoppen View Offer / Accept (30 jul 2026)
                    " offer for ", " approach for ", "View Offer")
AFBREKEN = ("cancel", "reject", "withdraw", "walk away", "exit talks", "delay", "decline", "remove", "leave",
            "not interested", "refuse", "end negotiations", "break off")


def transferscherm(scherm: list[str]) -> bool:
    tekst = " ".join(scherm)
    return any(w in tekst for w in TRANSFER_CONTEXT)


KERN = pathlib.Path(__file__).resolve().parents[2] / "config" / "kernspelers_pa.json"


def selectie_context() -> str:
    """Kernspelers en talenten als vaste context (ook als hun naam niet in de schermtekst staat)."""
    if not KERN.exists():
        return ""
    sp = json.loads(KERN.read_text(encoding="utf-8"))["spelers"]
    kern = ", ".join(f"{s['voornaam']} {s['achternaam']}" for s in sp if s.get("kern", True))
    tal = ", ".join(f"{s['voornaam']} {s['achternaam']} ({s.get('leeftijd', '?')})" for s in sp if s.get("talent"))
    return (f"KEY PLAYERS (must keep): {kern}\n"
            + (f"HIGH-POTENTIAL TALENTS (develop them): {tal}\n" if tal else ""))


def kernspeler_in(scherm: list[str]) -> str:
    """Naam van een kernspeler (PA >= drempel, zie autofm/mod/kern.py) die in de schermtekst voorkomt."""
    if not KERN.exists():
        return ""
    tekst = " ".join(scherm).lower()
    for sp in json.loads(KERN.read_text(encoding="utf-8"))["spelers"]:
        if sp["achternaam"].lower() in tekst:
            return f"{sp['voornaam']} {sp['achternaam']} (PA {sp['pa']})"
    return ""


def kies(scherm: list[str], knoppen: list[str], model: str = "qwen2.5:7b-instruct",
         ollama: str = "http://127.0.0.1:11434", hoeklabel: str = "", zonder_effect=(),
         geschiedenis=()) -> dict:
    kern = kernspeler_in(scherm)               # context voor het model, geen stop: het model beslist
    opties = [k for k in kandidaten(knoppen) if k not in zonder_effect]
    if not kern:
        # beloften alleen aan kernspelers/talenten (testrun 8 jan 2027: model beloofde reservekeeper Grim iets)
        opties = [k for k in opties if not k.lower().startswith(("promise", "make promise", "offer promise"))]
    if transferscherm(scherm):
        # niet afbreken, maar ook niet accepteren: biedingen doet routines.biedingen_afwijzen (verkoopregels Richard)
        opties = [k for k in opties if not any(w in k.lower() for w in AFBREKEN + ("accept",))]
    if hoeklabel and HOEK not in zonder_effect:
        opties.append(HOEK)
    if not opties:
        return {"knop": "WACHT", "reden": "geen veilige knoppen", "opties": []}
    schema = {"type": "object", "required": ["knop", "reden"],
              "properties": {"knop": {"type": "string", "enum": opties + ["WACHT"]},
                             "reden": {"type": "string"}}}
    tekst = "\n".join(scherm[:220])
    hist = "\n".join(f"- pressed '{k}': {'screen changed' if e else 'NOTHING changed'}" for k, e in geschiedenis)
    vraag = (selectie_context() + f"\nSCREEN TEXT:\n{tekst}\n\n"
             + (f"NOTE: this concerns KEY PLAYER {kern} - a player we must keep at the club.\n\n" if kern else "")
             + (f"CORNER BUTTON currently says: '{hoeklabel}' (pressing it lets the game lead you to what "
                f"it waits for)\n\n" if hoeklabel else "")
             + (f"YOUR LAST ACTIONS:\n{hist}\n\n" if hist else "")
             + "BUTTONS YOU MAY PRESS:\n" + "\n".join(f"- {o}" for o in opties)
             + '\n\nAnswer as JSON: {"knop": <exact button text or "WACHT">, "reden": <short reason>}')
    body = {"model": model, "stream": False, "format": schema, "options": {"temperature": 0},
            "messages": [{"role": "system", "content": INSTRUCTIES.read_text(encoding="utf-8")},
                         {"role": "user", "content": vraag}]}
    req = urllib.request.Request(f"{ollama}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        antwoord = json.loads(json.loads(r.read())["message"]["content"])
    antwoord["opties"] = opties
    if antwoord.get("knop") not in opties:
        antwoord["knop"] = "WACHT"
    return antwoord
