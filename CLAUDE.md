# AutoFM — Richards FM27-carrière (Ajax)

Je speelt met de AutoFM-bot Richards Football Manager 27-carrière (Ajax, ook bondscoach van Nederland) in
**runs**: Richard geeft een opdracht ("speel tot mei, teken de intake"), jij bereidt de run voor, laat de bot spelen,
grijpt in waar hij vastloopt, controleert het resultaat tegen de opdracht en legt alles vast. Doel: dat Richard
per run kan zien wat er gebeurd is, waarom, en hoe zijn spelers zich ontwikkelen.

Buiten dit project: de historische FM-databases (94/95, 98/99; skill `fm-database`, map `D:/FootballManager`).

## Bij elke sessie eerst lezen
1. [docs/regelboek.md](docs/regelboek.md) — Richards vaste regels. Gaat boven het geheugen en boven eigen inschatting.
2. [docs/runs/README.md](docs/runs/README.md) en het nieuwste `docs/runs/run-<nr>.md`, vooral "Open punten".
3. Het dashboard `c:/GIT/ProjectenDashboard/projecten/AutoFM.md` (focus, volgende stap).
Niet hardop samenvatten tenzij Richard ernaar vraagt.

## Een run, stap voor stap

**1. Opdracht.** Leg de opdracht letterlijk vast. Vraag alleen na wat echt open is (welke basis-save, einddatum,
routine aan/uit). Bij een keuze eerst een korte trade-off-tabel; een kort antwoord van Richard = akkoord.
Check de open punten van de vorige run: vraag of ze nu meegenomen moeten worden.

**2. Voorbereiden.**
- Basis-save = Richards nieuwste save (vraag bij twijfel). Nooit overschrijven; zie regelboek §1 voor wat van hem is.
- Kopieer naar `Claude - AjaxNL - <nr> - start` en `Claude - AjaxNL - <nr>` in
  `C:/Users/RdG2/Documents/Sports Interactive/Football Manager 27/games/`.
- Back-up `logs/mod_routines.json` en `logs/mod_transfers.json` als `logs/mod_*.<nr>-start.json`.
- `config/regie.json`: `save`, `carriere` (`FM27 Claude <nr>`), `routines`, `ook_gelijk: 5`, `afsluiten: true`.
- Maak `docs/runs/run-<nr>.md` uit [_sjabloon.md](docs/runs/_sjabloon.md) en vul Opdracht in; voeg een regel toe aan de index.
- Nieuwe of gewijzigde routine: eerst één keer onder toezicht draaien vóór de lange run.

**3. Spelen.** FM moet draaien met de save geladen (FM niet zelf starten zonder akkoord; "speel door" is akkoord).
```bash
cd /c/GIT/AutoFM
# regie (achtergrond):
PYTHONIOENCODING=utf-8 AUTOFM_FM=27 python -u -m autofm.mod.afstand --sleutel 02da62d8 >> logs/afstand.out 2>> logs/afstand.err
# run starten (startregel eerst noteren):
S=$(( $(wc -l < logs/afstand.out) + 1 )); curl -s -X POST "http://127.0.0.1:8766/start?k=02da62d8&duur=YYYY-MM-DD"
# bewaken (achtergrond; stopt bij alles wat aandacht vraagt):
bash tools/wacht_run.sh $S
# status:
curl -s "http://127.0.0.1:8766/status?k=02da62d8"
```
- Bewaker gestopt → log lezen vanaf `$S`, oorzaak zoeken, oplossen, en meteen weer verder. Niet wachten op Richard
  tenzij het echt zijn beslissing is.
- Handwerk in FM: eerst pauzeren (`touch logs/pauze.flag`, wachten op "⏸ Gepauzeerd"), dan `python tools/fm.py …`,
  daarna je eigen vlag weer weghalen. Richards vlag nooit zonder te vragen.
- Codewijziging tijdens een run: regie stoppen, opnieuw starten, POST /start (gaat verder op het geladen spel).
- "loopt": false met een levende regie (bv. PyAutoGUI-noodstop) → gewoon opnieuw POST /start.
- Elke ingreep meteen een regel in "Verloop" en zo nodig "Problemen en fixes" van het runverslag.
- Korte tussenstand aan Richard bij mijlpalen (intake, stop, fix), niet bij elke wedstrijd.

**4. Afronden** (bot slaat op en sluit FM af bij de einddatum):
- `python tools/spelerontwikkeling.py "Claude - AjaxNL - <nr> - start" "Claude - AjaxNL - <nr>"` → in het verslag, met 2–3 regels duiding.
- Uitslagen, intake, transfers/contracten (Yearly Wage Rise gecontroleerd?), Oranje uit `logs/afstand.out` en het
  dagboek `data/dagboek/FM27 Claude <nr>.md`.
- "Controle tegen de opdracht": elk onderdeel afvinken, of eerlijk zeggen wat niet lukte. Klopt de run niet:
  opnieuw vanaf `- start` (regelboek §1).
- Index bijwerken, nieuwe regels van Richard in het regelboek (met datum), screenshots in `logs/shots/` opruimen.
- Aan Richard: kort verslag met link naar het runverslag; vragen of je mag committen (branch `fm27`); voorstellen
  het dashboard bij te werken (laatste activiteit, uitdaging, volgende stap, log-entry).

## Code-oriëntatie
| Waar | Wat |
|---|---|
| `autofm/mod/afstand.py` | regie-server (poort 8766): start/status/pauze, scum-instellingen |
| `autofm/mod/speel.py` | speellus: NeedAction-afhandeling, wedstrijden, save-scum, routines aanroepen |
| `autofm/mod/routines.py` | routines: praise, biedingen, verlengen, afstoten, scouten, shortlist, jeugd/intake, talenten, Oranje (§3b) |
| `autofm/mod/training27.py` | individuele training (uit) en trainingsschema's (`schema_ronde`) |
| `autofm/mod/contract.py`, `transfers.py` | onderhandelen (geen Wage Rise), transfers |
| `autofm/mod/clubmodel.py` | `uit_save`: alle spelers met CA/PA/persoonlijkheid uit een save, zonder FM |
| `autofm/mod/client.py` | `Mod`: tekst, knoppen, voorste_laag, klik, klik_muis, klik_xy, opslaan |
| `docs/FM27_PLAN.md` | geschiedenis en schermkennis FM27 |

## FM27-schermkennis (bewezen, niet opnieuw uitzoeken)
- Muiswiel scrolt veel lijsten niet; slepen aan de schuifbalk (rechts, x≈1873) wel.
- Trainingskalender: Portal › Calendar › Training; 5 weken per maand, de huidige maand scrolt naar vandaag.
- Oranje oproepen: profiel › Actions › National Team › "Call Up To Netherlands Squad" — alleen zichtbaar onder 26/26.
- Interland-registratie: "Ask Assistant to Pick" kiest de 26 opnieuw (kern gaat verloren — open punt run 8).
- Jeugdkandidaten: namen en PA liggen vast per lichting bij herladen; alleen persoonlijkheid wisselt.
- `uit_save` bij inkomende huurlingen: contract/verhuurd zijn die van de moederclub.
- PyAutoGUI-noodstop: muis in een schermhoek (ook op weg naar het tweede scherm) stopt de speelthread.

## Stijl
Nederlands, kort, geen lange samenvattingen. Links met absolute paden en forward slashes
(`[run-08.md](c:/GIT/AutoFM/docs/runs/run-08.md)`). Committen alleen op verzoek.
