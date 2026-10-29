# Meespeelsessie — runbook voor Claude (Sonnet)

**Doel van dit soort sessies**: de template-cache van de schermherkenning vullen
terwijl Richard FM26 speelt. **Claude ís de vision-laag** — er zijn geen
API-credits (`llm.vision_max_calls: 0` in settings.yaml), dus jij bekijkt de
gelogde screenshots en distilleert de ankers. Architectuur-/bouwwerk hoort
níet in deze sessies thuis; daarvoor heeft Richard een aparte (Fable-)sessie.

## De cyclus (herhalen zolang Richard speelt)

1. Start een verken-ronde op de achtergrond (8 min, passief):

   ```powershell
   Set-Location c:\GIT\AutoFM
   $env:AUTOFM_TELEGRAM_TOKEN = [Environment]::GetEnvironmentVariable('AUTOFM_TELEGRAM_TOKEN','User')
   & .\.venv\Scripts\python.exe -u -m autofm verken --duur 480
   ```

   (`-u` is nodig, anders zie je geen tussentijdse output. Richard krijgt na
   elke ronde automatisch een Telegram-samenvatting.)

   **Telegram is compact (Richard 26/7)**: één "Run gestart"-bericht, één
   eindsamenvatting (wedstrijden + savescum j/n, verlengde scouting,
   appraisals, persco-teller) en tussendoor alléén meldingen die actie
   vragen. Geen screenshots meer via Telegram — alles staat wel als
   `szn_meld_*` in logs/screens/. De console-output blijft volledig; monitor
   dáár de voortgang.

2. Als de ronde klaar is: lees de output. Voor elk `unknown`:
   - Bekijk het bijbehorende screenshot in `logs/screens/*verken_unknown*.png`
     (Read op het png-bestand — jij kunt het beeld zien).
   - Benoem het schermtype. Bestaat het nog niet in
     `autofm/perception/screens.py` → voeg toe aan `Screen`, `LABEL_TO_SCREEN`
     én `_KEYWORDS` (echte FM26-UI-termen, Engels).
   - Distilleer het anker:
     `autofm distill logs/screens/<bestand>.png "<stabiele ui-tekst>" <label>`
   - Verifieer: TemplateMatcher.best op het bronbestand moet het label geven
     met score ≈ 1.0.

3. Start de volgende ronde en meld Richard in de chat kort wat de oogst was.

## Ankerregels

- Anker = **statische** UI-tekst of -element: schermtitels, tab-koppen, vaste
  knoppen ("Team Meeting Room", "Load Most Recent Career").
- **Nooit** dynamische tekst: spelersnamen, datums, scores, onderwerpregels.
- Label = snake_case, consistent met `LABEL_TO_SCREEN`.
- Meerdere treffers van dezelfde tekst: `distill` kiest zelf de grootste
  letterhoogte (kop wint van navbalk).
- **Varianten**: één scherm mag meerdere ankers hebben (`<label>__2.png` etc.).
  `autofm distill` doet dit automatisch: dekt een bestaand anker het screenshot
  al, dan slaat hij over; anders schrijft hij een variant bij.
- **Tekstloze schermen** (icoonclusters zoals de wedstrijd-pauzeknop): crop
  handmatig op coördinaat met cv2 en verifieer daarna altijd positief (matcht
  de bron + zusterschermen) én negatief (matcht géén hub-/andere schermen).
- **Niet ankeren**: overgangsframes, laadbalken, cutscenes zonder UI-tekst —
  die blijven terecht unknown en zijn onschadelijk. Screenshots die per ongeluk
  het bureaublad/andere apps tonen: verwijderen (privacy).

## Stand van zaken (2026-07-20)

- Cache: 25 labels, waaronder in_match met 3 varianten (stats-overlay,
  veldweergave, veldweergave+grafiekicoon — geankerd op de knoppencluster
  rechtsboven). Alle achterstallige unknowns uit de sessie van 19/7 verwerkt.
- Cascade: templates → OCR (RapidOCR, "rapid") → vision (uit, geen credits).
- KOERS 2026-07-22: delegatie-first (zie ARCHITECTURE.md) — wedstrijden via
  Instant Result, persco via Send Assistant. AANGESCHERPT 2026-07-24
  (Richard): de lus interpreteert zo min mogelijk — hoek-knop drukken tot er
  een wedstrijd komt. ALLE flows zijn sinds 2026-07-25 gebouwd uit de
  grab-captures: herlaadflow (save-scum) volledig automatisch, scouting-flow
  (rechtsklik → Report → Assign to Scouting Pool → For 4 Matches),
  periodieke praise-ronde (om de `praise_interval_dagen`, spelers strikt
  > 8.0), sharpness-dialoog na Instant Result. Validatiepunten voor de
  volgende run: (a) eerste nederlaag → doet de herlaadflow het live? (b)
  eerste geopend Scouting Finished-item → landt de menu-cascade goed? (c)
  eerste praise-ronde (triggert meteen bij de eerste run) → navigatie +
  Quick Chat; (d) de voorgrond-gate: lus doet níets zolang FM geen focus
  heeft — dat is nu verwacht gedrag, geen bug.
  Uit de oude checklist alleen match_preview nog open (lage prio).
- FM26-taal is **Engels**; venstertitel is "Football Manager 26"; inbox heet
  in FM26 "Messages".
- Voor de latere autopilot: klik-doelen (zoals de Continue-knop) NIET als
  scherm-anker in assets/templates zetten — dat vervuilt de classificatie;
  daar komt een aparte targets-map voor (bouw-sessie).

## Seizoenslus-validatierun (vanaf 2026-07-23)

Naast verken-rondes kan een meespeelsessie de **delegatie-first seizoenslus**
begeleid draaien. Start (achtergrond, altijd met `-u`):

```powershell
Set-Location c:\GIT\AutoFM
$env:AUTOFM_TELEGRAM_TOKEN = [Environment]::GetEnvironmentVariable('AUTOFM_TELEGRAM_TOKEN','User')
& .\.venv\Scripts\python.exe -u -m autofm seizoen --duur 480
```

- Richard heeft FM open met zijn career geladen; de bot klikt dagen door,
  doet Instant Result op wedstrijddagen en stuurt persco's naar de assistent.
- **Tip (Richard, 25/7): zet de Messages-lijst op de "New"-tab** — verwerkte
  (gelezen) items verdwijnen dan uit de sidebar, waardoor oude "Scouting
  Finished"-items niet eens meer in beeld komen. De bot heeft daarnaast
  `logs/scout_klaar.json` als permanent geheugen van al-toegewezen spelers
  (overleeft proces-herstarts; weggooien als je handmatig een véél oudere
  save laadt).
- **Quick Pick (vanaf 2026-07-24)**: op wedstrijddag klikt de bot eerst
  "Quick Pick" (assistent vult de XI — vangt blessures/schorsingen af) en dan
  pas de pre-match save + Instant Result. Check in de run: wordt de opstelling
  echt gevuld, en opent Quick Pick misschien een dropdown/menu i.p.v. direct
  te kiezen? Zo ja: screenshot naar FABLE_HANDOFF.
- Monitor de output per ronde; herstart net als bij verken-rondes. Meld
  Richard in de chat wat de lus deed.
- **Bugs of verkeerd gedrag**: NIET zelf de orchestrator herschrijven — leg
  het vast (output + screenshot uit logs/screens/szn_*) en meld dat het naar
  de bouw-sessie (Fable) moet. Kleine keyword-/anker-fixes mogen wel.
- De lus stopt zichzelf 3 dagen vóór het transferraam (Telegram-melding).
- **Venstergrootte: gedeeltelijk opgevangen (2026-08-22, bijgesteld 24/8 —
  zie het punt hierboven)**: FM schaalt
  zijn hele UI mee met de venstergrootte, en alle targets zijn op
  1936×1048 gemaakt. Bij een venster van 1936×1096 zakten confirm/
  quick_pick/instant_result onder de drempel — dát was de wortel van de
  "onderling duel"-meldingen bij gewone wedstrijden, van de niet-startende
  Instant Result én van misclassificaties als `tactics`. Elk frame wordt nu
  naar 1048 genormaliseerd. Dat lost de géometrie op, maar niet de
  letterrasterisatie — vandaar de aanscherping hierboven.
- **Venstergrootte is een corréctheidsvereiste (aangescherpt 24/8)**: FM
  schaalt zijn UI met de vensterhóógte. De lus normaliseert elk frame terug
  naar 1048 px, en dat herstelt de géometrie exact — maar niet de
  letterrasterisatie: lettergroottes springen in hele punten, dus tekst komt
  ~4% te klein of te groot uit. Kleine, tekstrijke targets vallen daardoor
  door hun drempel (24/8: `sim_ja` 0.675 bij drempel 0.80 — er stond gewoon
  een scherpte-dialoog open, maar de bot herkende de knop niet en meldde
  "Instant Result komt niet op gang"). Grote targets als `instant_result`
  overleven het (0.90). **Houd het venster dus op 1936x1048.** Zie je toch
  zo'n melding: het screenshot bij de melding is nu dat van de dialoog zelf
  en de console logt de beste score — crop daar een `<label>__2.png` uit
  (`autofm distill` of met de hand), dat is precies waar het
  varianten-mechanisme voor is.

- **Uitslag-detectie schermonafhankelijk (vanaf 2026-08-22)**: na een
  zelf gestarte wedstrijd zoekt de bot de uitslag op élk scherm (dus ook
  op `breaking_news`, waar de Valencia 1-0 Ajax-uitslag stond en de scum
  daarom oversloeg). Vindt de gewone OCR niets, dan volgt een tegel-scan
  — die is traag (~8s), dus hooguit 1×/4s en maximaal 12 schermen per
  wedstrijd. Daarna komt er een 🧐-melding "uitslag op geen enkel scherm
  gevonden"; dan zelf even kijken of het resultaat oké is.
- **Mislukt herladen = de bot wacht (vanaf 2026-08-22)**: lukt de
  automatische herlaad niet, dan raakt de lus niets meer aan en meldt
  ✋ "zet de pre-match save even zelf terug". Zodra de in-game datum
  terugspringt gaat hij vanzelf verder (↩️); doe je niets, dan pakt hij na
  15 minuten de draad weer op (⌛). In de eindsamenvatting staat per
  wedstrijd `savescum: nee / ja / geprobeerd, MISLUKT` — dus je ziet nu of
  het herladen ook écht gelukt is.
- **Herlaad controleert de save (vanaf 2026-08-22)**: vóór de Load-klik
  vergelijkt de bot de "Game Date" van de geselecteerde save met de dag
  van de pre-match save. Klopt dat niet → 🛑 hij laadt niets en jij kiest
  zelf. In de log zie je anders `✔ save geverifieerd (Game Date ...)`.
- **Modaal-vangnet + dode-klik-detectie (vanaf 2026-07-27)**: een
  openstaande modal (Processing-popup, FM Menu) wordt nu op élk scherm
  herkend en via het ×-kruisje gesloten. Daarnaast verifieert elke
  doorklik of het scherm echt reageerde — 3× hetzelfde hoek-label zonder
  effect → ✋-melding mét screenshot als bewijs voor de handoff.
- **Selectiepopup / niet-registreerbare speler (vanaf 2026-07-27)**: staat
  er een popup "[speler] cannot be registered for this match" (bv.
  UCL-registratie), dan klikt de bot zelf Ok en daarna Quick Pick voor een
  geldige XI. De Instant Result-knop in disabled (grijze) stijl wordt nu
  ook herkend (`instant_result__2`), en een zichtbare IR-knop dwingt de
  wedstrijddag-flow af, óók als het scherm als `tactics` classificeert.
  Blijft de popup 3× terugkomen → ✋: dan zelf een geldige opstelling
  neerzetten.
- **Response Required is schermonafhankelijk (root cause 27/7 opgelost)**:
  de keuzebalk (specialist/physio/decline, nooit injecties) wordt nu op
  élk scherm afgehandeld, ook als het geopende bericht misclassificeert
  (het Živković-geval: sidebar-item "Team Selection Advice" → scherm werd
  team_selection en de oude INBOX-gebonden check draaide nooit). In de
  log zie je dan gewoon `Response Required → 'leave to physio'` terwijl
  het schermlabel iets anders zegt — dat is correct gedrag.
- **Save-scum (volledig automatisch sinds 2026-07-25)**: vóór elke Instant
  Result doet de bot een pre-match save (Ctrl+S); na afloop leest hij de
  uitslag van het **Match Day-/competitie-overzicht** (`match_day_overview`
  — het Full-Time Report verschijnt nooit in de IR-flow, gefixt 25/7; de
  check vuurt alleen vers na een eigen wedstrijd, oude uitslagen op dat
  scherm zijn onschadelijk). Bij een nederlaag (of Ajax-gelijkspel,
  zie settings `scum_bij_gelijkspel`) herlaadt hij zelf: tandwiel → FM Menu
  → Load Game → No → bovenste save → Load. Let op: één save voor beide
  clubs — een herlaad zet óók de wedstrijd van de andere club terug
  (geaccepteerd door Richard). Strandt een stap → 📉-melding + screenshot;
  dan pas handmatig ingrijpen.

- **Elke run schrijft nu een beslis-trace (vanaf 2026-08-23)**: naast de
  screenshots komt er per run één `logs/trace/r<datum_tijd>/trace.jsonl`
  met per tick de classificatie, welke vangnet-check vuurde, de gekozen
  tak + reden, **alle zoekscores inclusief missers**, de kliks (genormaliseerd
  én echt schermpunt), of het scherm reageerde en de tellerstanden. Bij een
  melding, flowstap, dode klik of schermwissel staat het frame er als JPEG
  bij. Uitzetten kan met `trace: {aan: false}` in settings.yaml, maar laat
  het aan staan — dit is het bewijsmateriaal voor de handoff.
- **Na de run: maak de replay** en kijk 'm door voordat je rapporteert:

  ```powershell
  & .\.venv\Scripts\python.exe -m autofm replay logs\trace\r<datum_tijd>
  ```

  Dat schrijft `replay.html` in diezelfde map: alle ticks doorbladerbaar
  (pijltjes of `j`/`k`, `n` = volgende tick met beeld), per tick het frame
  met kaders om elk gezocht target (groen = boven de drempel, róód = eronder,
  met score) en een kruis op het klikpunt. Ging er iets mis, verwijs in de
  handoff naar het **ticknummer** — daarmee kan de bouwsessie exact
  reconstrueren wat de bot zag en waarom hij koos wat hij koos.
- **Één los screenshot uitleggen** kan met:

  ```powershell
  & .\.venv\Scripts\python.exe -m autofm wat logs\screens\<bestand>.png
  ```

  Console toont tak, reden, klikdoel en alle zoekscores; de overlay-PNG komt
  in `logs/uitleg/`. Handig als je je afvraagt "waarom klikte hij dáár?"
  zonder de hele run terug te kijken.

## Wat je NIET doet in een meespeelsessie

- **Geen `--stuur`**: zonder vision-API kan de bot geen klikdoelen aanwijzen;
  passief meekijken is het hele spel hier.
- Geen architectuurwijzigingen of refactors — kleine fixes in keywords/enum
  mogen, de rest is voor de bouw-sessie.
- Telegram-setup, venv, deps: staan al; niets herinstalleren.

## Bekende eigenaardigheden

- Geanimeerde schermen (hoofdmenu) → verken logt per label maar één keer.
- Geminimaliseerd FM-venster → verken wacht vanzelf ("Geen (zichtbaar) venster").
- PaddleOCR is kapot op Windows-CPU; we gebruiken RapidOCR. Niet "terugfixen".
