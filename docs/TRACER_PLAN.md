# Bouwplan: beslis-tracer + visuele replay + corpus-regressie

**Voor**: een uitvoerende (Opus-)bouwsessie zonder voorkennis van de
gesprekken. Dit document is zelfstandig leesbaar; bij twijfel wint dit
document boven aannames, en bij een écht gat: klein houden, noteren in
"Afwijkingen" onderaan, doorbouwen.

**Opgesteld**: 2026-08-23 (Fable-sessie, in opdracht van Richard).

---

## 1. Waarom (context in vijf zinnen)

AutoFM bestuurt FM2026 via schermwaarneming (template-matching + RapidOCR)
en muisklikken; de seizoenslus (`autofm/orchestrator/season_loop.py::run_season`)
is één functie van ~1450 regels met ~33 closures. In vier weken zijn 22
handoff-bugs verwerkt en vrijwel elke root-cause-analyse was forensiek
achteraf op losse screenshots — want de *beslissing* (welke tak vuurde, wat
werd waar geklikt, wat zag de verificatie) wordt nergens vastgelegd. Het
incident van 23/8 (Ajax–PSV, "Instant Result komt niet op gang") is
daardoor onbeslisbaar gebleven tussen twee hypotheses. Richards besluit:
maak de logica per frame zichtbaar t.o.v. de schermen. Dit plan bouwt dat
in vier fasen: (1) trace-instrumentatie, (2) besliskern uit de closure,
(3) visuele replay, (4) corpus-regressie.

## 2. Harde randvoorwaarden (niet onderhandelbaar)

- **Gedrag van de lus verandert niet** in fase 1 en 2 — alleen meetbaarheid
  komt erbij. Elke gedragswijziging is een bug van deze verbouwing.
- Geen `--stuur`/drag-activering; team-talk-keywordlogica niet aanraken
  (gefixt 2026-07-21); guardrails (nooit beloften, geen transfers) staan.
- **Geen extra OCR-passes in de live lus.** OCR kost 1–5 s per pass; de
  tracer serialiseert alleen wat de lus al weet. Overlays en analyses zijn
  offline werk.
- Windows: bestanden met niet-ASCII inhoud altijd via de Write-tool of
  Python `io.open(..., encoding="utf-8")` schrijven — nooit via
  PowerShell 5.1 `Get-Content`/`Set-Content` round-trips (mojibake).
- Interpreter: `.venv\Scripts\python.exe`; syntaxcheck met
  `python -m py_compile`; offline scripts met `PYTHONPATH=c:\GIT\AutoFM`.
- `logs/` is gitignored en uitgesloten van Pylance/watcher — traces horen
  daar dus onder (`logs/trace/`).
- Frames uit `logs/screens/` nooit verwijderen; testbestanden die je zelf
  schrijft altijd opruimen.

## 3. Relevante bestaande bouwstenen

| bouwsteen | waar | status |
|---|---|---|
| `TemplateMatcher` (targets, `__2`-varianten, recency-fastpath) | `autofm/perception/templates.py` | module-niveau, importeerbaar |
| `ScreenClassifier.classify(img, words_fn)` | `autofm/perception/screens.py` | module-niveau, importeerbaar |
| `lees_uitslag(en)`, tegel-OCR, clubcel-zeven | `autofm/perception/uitslag.py` | module-niveau, importeerbaar |
| `ocr.read_words`, `read_game_date`, `lees_lange_datum` | `autofm/perception/ocr.py` | module-niveau, importeerbaar |
| schaalnormalisatie (`grab()` → REF_HOOGTE 1048, `beeld_schaal`, `_echt()`) | closure in `run_season` | **te extraheren** |
| `lees_woorden`/`lees_hoek_woorden` (frame-identiteit-caches) | closure | **te extraheren** |
| `zoek`/`zoek_continue`/`hoek_advance`/`voortgang`/`vind_zin` | closure | **te extraheren** |
| pre-checks: modaal-vangnet, selectiepopup, RR-balk, uitslag-scan, persco | inline in de hoofdlus | **te extraheren (beslisdeel)** |
| meerstaps-flows: IR-dialoogketen, `scout_flow`, `praise_flow`, `herlaad_flow`, `response_keuze` | closures | blijven imperatief; krijgen alleen trace-events |
| funnel-punten: `klik_indien_voor`, `door_klik`, `wacht_op_verandering`, `meld` | closures | instrumentatiepunten fase 1 |

Cruciaal om te begrijpen vóór het bouwen: de dispatch is
klassificatie-gebaseerd (`a.screen`) met een reeks schermonafhankelijke
pre-checks ervóór, en `ir_matchdag` (Instant Result-knop zichtbaar) dwingt
de wedstrijddag-flow af óók bij misclassificatie. Lees de hoofdlus één keer
volledig voordat je iets verplaatst.

## 4. Fase 1 — Trace-instrumentatie in de bestaande lus

**Doel**: elke tick één JSONL-record met alles wat nodig is om de
beslissing achteraf te reconstrueren. Laag risico: alleen registreren op
de bestaande funnel-punten.

### 4.1 Nieuw: `autofm/trace.py`

Een kleine `Tracer`-klasse, per run geïnstantieerd:

- `logs/trace/<runid>/trace.jsonl` — runid = `r<YYYYMMDD_HHMMSS>`.
- Per tick bouwt de lus een record op (dict), de tracer flusht 'm aan het
  eind van de tick (append + `\n`, geen fsync per regel).
- `tracer.frame_opslaan(img) -> relpad` — schrijft het frame als JPEG
  (kwaliteit 70, al genormaliseerd dus ≤1936×1048, typisch 50–120 KB)
  in dezelfde map, alléén voor "acted ticks" (er is geklikt, een flow
  gestart of gemeld) en bij label-wisselingen. Overgeslagen frames
  (frame-diff-skip) krijgen géén record — wel een teller `overgeslagen`
  in het volgende record.
- Uitzetbaar via settings (`trace.aan: true/false`, default aan) en nooit
  een crash-oorzaak: elke tracer-methode vangt zijn eigen excepties en
  degradeert naar no-op (één waarschuwing).

### 4.2 Recordschema (richtinggevend, velden weglaten als n.v.t.)

```json
{"tick": 123, "t": "2026-08-23T16:02:04.512", "overgeslagen": 4,
 "frame": {"px": [1936, 1048], "schaal": 1.0, "jpg": "f000123.jpg"},
 "classificatie": {"label": "team_selection", "bron": "template", "score": 0.98},
 "prechecks": {"modal": false, "sel_popup": false, "rr": false,
               "uitslag_scan": null, "persco": false},
 "tak": "wedstrijddag",
 "zoek": [{"doel": "instant_result", "box": "BOX_IR", "score": 1.0,
           "xy": [1428, 58], "wh": [152, 32]}],
 "acties": [{"soort": "klik", "wat": "Instant Result",
             "xy_norm": [1504, 74], "xy_echt": [1504, 74], "voorgrond": true},
            {"soort": "toets", "wat": "ctrl+s"},
            {"soort": "flowstap", "flow": "ir_dialoog", "stap": "confirm",
             "score": 0.9, "geklikt": true}],
 "effect": {"veranderd": true},
 "meld": {"tekst": "✋ ...", "shot": "szn_meld_...png"},
 "staat": {"ir_mislukt": 0, "wedstrijd_net_gestart": true, "wedstrijden": 3,
           "dode_kliks": 0, "scum_handwerk": false, "laatste_datum": "2024-11-10",
           "gemeld_delta": ["+ir_onbeschikbaar"]}}
```

Regels:
- **`zoek` logt ook missers** (score onder drempel) voor doelen die de
  beslissing bepaalden — bv. `instant_result` 0.45 was op 23/8 precies het
  ontbrekende bewijs. Log niet elke tussenzoekactie van flows, wel elke
  zoekactie waarvan het resultaat een tak of klik bepaalde.
- `staat` is een **snapshot ná de tick** van de beslissingsrelevante
  lus-variabelen (de lijst in het voorbeeld + `sel_ok_pogingen`,
  `herlaad_pogingen`, `scum_scans`); `gemeld_delta` alleen de wijzigingen.
- Meerstaps-flows (`scout_flow`, `praise_flow`, `herlaad_flow`,
  IR-dialoogketen incl. de 12s-verificatie, `response_keuze`) loggen elke
  stap als `flowstap`-actie met eigen zoekscores. De 12s-verificatie logt
  per poll wat hij zag (`confirm`-score, IR-score, classificatie) — dat
  beslist het Ajax–PSV-mysterie de volgende keer definitief.

### 4.3 Implementatiestrategie

De funnel-punten bestaan al: `klik`/`rechtsklik`, `klik_indien_voor`,
`door_klik`, `wacht_op_verandering`, `meld`, de `classify`-aanroep, de
pre-check-blokken, en de takken. Voeg dáár `tracer`-aanroepen toe; bouw
het tick-record op in een dict die bovenin de while-lus leeg begint.
Verplaats in deze fase nog **niets**.

**Acceptatie fase 1**
1. `py_compile` groen; een mini-run produceert `trace.jsonl` waarin elke
   klik, meld en flowstap terug te vinden is (handmatig checken op één
   wedstrijddag-cyclus).
2. Overhead gemeten: tick-tijd met/zonder tracer verschilt < 30 ms
   (JPEG-schrijf van acted ticks meegerekend).
3. Een gesimuleerde tracer-fout (bv. map read-only) crasht de lus niet.

## 5. Fase 2 — Besliskern uit de closure

**Doel**: dezelfde waarneming + primaire beslissing offline kunnen draaien
op een los screenshot. Dit is de voorwaarde voor replay én regressie.

### 5.1 Nieuw: `autofm/perception/frame.py` — klasse `FrameAnalyse`

Constructor: `FrameAnalyse(img_ruw, targets: TemplateMatcher, clf:
ScreenClassifier, engine: str)`. Verantwoordelijk voor:
- schaalnormalisatie (verplaats `REF_HOOGTE`, de norm-logica uit `grab()`
  en `_echt()` hierheen; de lus houdt alleen de mss-capture zelf);
- de OCR-caches (`lees_woorden`, `lees_hoek_woorden` met eigen crop-cache);
- `zoek(doel, drempel=None, box=None)`, `zoek_continue()`,
  `hoek_advance(extra_blokkeer)`, `voortgang(extra_blokkeer)`,
  `vind_zin(zin, box, mask)`;
- `classificeer()` (memoized), en de box-constanten (`BOX_HOEK`, `BOX_IR`,
  `BOX_QP`, `BOX_POPUP`, `BOX_SEL_OK` verhuizen mee of blijven in
  season_loop en worden geïmporteerd — kies één plek, geen duplicatie).

Dit is grotendeels **tekstueel verplaatsen** van bestaande closures met
`self.` ervoor; de docstrings en comments (met datums/bug-verwijzingen)
verhuizen mee — die zijn de institutionele kennis van dit project.

### 5.2 Nieuw: `autofm/orchestrator/beslis.py` — pure primaire beslissing

```python
@dataclass
class LusStaat:  # alléén wat de beslissing beïnvloedt
    gemeld: set[str]; ir_mislukt: int; sel_ok_pogingen: int
    wedstrijd_net_gestart: bool; scum_handwerk: bool
    dode_kliks: int; dood_label: str | None
    laatste_datum: date | None; scum_scans: int; ...

@dataclass
class Besluit:
    tak: str                 # "modal", "sel_popup", "rr", "uitslag",
                             # "persco", "wedstrijddag", "inbox", ...
    actie: str               # "klik", "flow", "meld", "wacht", "niets"
    doel: Match | None       # waar geklikt zou worden (genormaliseerd)
    flow: str | None         # "ir", "scout", "praise", "herlaad", ...
    reden: str               # één leesbare zin, komt in trace én overlay
```

`beslis(analyse: FrameAnalyse, staat: LusStaat, cfg) -> Besluit` bevat de
volgorde die nu inline staat: modaal-vangnet → selectiepopup → RR-balk →
uitslag-scan-trigger → persco → dispatch (incl. `ir_matchdag`-vangnet en
de blacklist-logica). De **uitvoering** (klikken, sleeps, flows, teller-
mutaties, meldingen) blijft in `run_season`, dat nu doet:

```python
analyse = FrameAnalyse(img_ruw, ...)
b = beslis(analyse, staat, cfg)
tracer.beslissing(b, analyse)
uitvoeren(b)   # bestaande code, per tak
```

Scope-bewaking: de meerstaps-flows worden **niet** herschreven; alleen hun
*trigger* verhuist naar `beslis()`. Als een tak te verweven blijkt om de
beslissing los te trekken (kandidaat: de INBOX-scoutinglogica met zijn
persistente sets), mag die tak in fase 2 als `actie="tak_inline"`
terugvallen op de oude inline-code — noteer dat in "Afwijkingen" en laat
de replay die tak als "inline, niet gesimuleerd" tonen. Liever een eerlijk
gat dan een stille herschrijving.

**Acceptatie fase 2**
1. `py_compile` + de bestaande offline validatiescripts blijven groen.
2. De **gecureerde gevallensuite** (zie §7) is groen.
3. Een korte live-run gedraagt zich identiek (console-output vergelijken
   met een run van vóór de refactor op dezelfde schermen; kleine
   volgorde-/timingverschillen ok, andere kliks niet).
4. `beslis()` doet aantoonbaar géén I/O (geen capture, geen actor, geen
   Telegram, geen schijf) — alleen via `FrameAnalyse` lezen.

## 6. Fase 3 — Visuele replay

**Doel**: Richards vraag letterlijk — de logica visueel op het scherm.

### 6.1 `python -m autofm wat <screenshot.png> [--staat staat.json]`

Draait `FrameAnalyse` + `beslis()` op één beeld en produceert:
- console: tak, actie, reden, klikdoel, relevante zoekscores;
- `<naam>_overlay.png`: het (genormaliseerde) beeld met rechthoeken om
  gezochte targets (groen ≥ drempel met score-label, rood eronder),
  een kruis op het klikpunt, en een tekstmarge met classificatie + tak +
  reden. cv2-rendering, geen externe libs.
- Default-staat: neutrale `LusStaat`; met `--staat` (JSON, zelfde velden
  als het trace-snapshot) elke situatie naspeelbaar — bv.
  `{"wedstrijd_net_gestart": true}` om de uitslag-scan te activeren.

### 6.2 `python -m autofm replay <logs/trace/rXXXX>/`

Leest `trace.jsonl` + de opgeslagen JPEG's en genereert één zelfstandig
`replay.html`: filmstrip van acted ticks, per tick het frame met dezelfde
overlay (uit de trace-data, niet opnieuw berekend), beslissing, acties,
effect en staat-delta. Verschil tussen "wat de trace zegt" en "wat
`beslis()` nú zou zeggen" (na een fix) optioneel tonen met `--herbereken`.

**Acceptatie fase 3**
1. Overlay-klikpunt valt binnen de knopgrenzen op drie met de hand
   gecontroleerde frames (waaronder één 1096-frame → bewijst de
   schaal-terugrekening visueel).
2. `replay.html` van een echte run opent lokaal zonder netwerk en is
   navigeerbaar bij ≥ 200 ticks.

## 7. Fase 4 — Gecureerde gevallensuite + corpus-diff

### 7.1 `tools/gevallen.yaml` + `python -m autofm regressie`

Startset — elk geval komt uit een echt incident (details in
`docs/FABLE_HANDOFF.md` § Afgehandeld, nummers erbij):

| frame (`logs/screens/`) | staat | verwacht besluit | bron |
|---|---|---|---|
| `20260823_160429_szn_meld.png` | neutraal | tak wedstrijddag, IR-score ≥ 0.9 | #42 |
| `20260823_161725_szn_meld.png` | neutraal | confirm gevonden ≥ 0.9 → retry-klik | #42 |
| `20260727_214727_szn_meld.png` | neutraal | selectiepopup: Ok-klik (sel_ok + "cannot be registered") | #33 |
| `20260727_194950_szn_team_selection.png` | neutraal | modaal-vangnet: ×-klik (FM Menu) | #31 |
| `20260727_202823_szn_team_selection.png` | neutraal | modaal-vangnet: ×-klik (Processing) | #31 |
| `20260727_211859_szn_team_selection.png` | neutraal | RR: klik "leave to physio", nóóit "give injection" | #32 |
| `20260822_203606_szn_breaking_news.png` | `wedstrijd_net_gestart=true` | uitslag "Valencia 1-0 Ajax" → herlaad-flow | #34 |
| `20260822_213932_szn_match_day_overview.png` | `wedstrijd_net_gestart=true` | géén uitslag (nieuwsproza-zeef) | #38 |
| `20260822_213354_szn_scum_load.png` | in herlaad-flow | save-rij selecteren vóór Load | #41 |
| `20260727_214317_szn_tactics.png` | neutraal | na normalisatie team_selection → wedstrijddag-flow | #36 |
| `assets/screens_raw/grab_43.png` | in IR-dialoog | sim_ja ("Proceed with simulate match?") | #13 |
| `20260726_143404_szn_team_selection.png` | neutraal | ✋ onderling duel, niets aanraken | #26 |
| hub-frame met "Go To Match"-hoek (zie #20) | neutraal | hoek-klik toegestaan | #20 |

Uitvoerder: controleer élke verwachting eerst zelf tegen het screenshot en
het genoemde Afgehandeld-punt; vul aan tot ±25 gevallen (goede bronnen:
scouting-finished-frames, persco/send_assistant, Continue-hoek, praise-
lijst). De suite print een tabel groen/rood en exit-code ≠ 0 bij rood.

### 7.2 Corpus-snapshot

`python -m autofm regressie --corpus [--sample N] [--diff vorige.json]`:
draait `FrameAnalyse` + `beslis()` (neutrale staat) over `logs/screens/`
en schrijft per frame `{classificatie, tak, actie, doel}` naar JSON.
`--diff` toont veranderde beslissingen t.o.v. een eerder snapshot — dat is
het vangnet na elke toekomstige fix. OCR maakt een volle corpusrun traag
(uren); daarom `--sample` (default 150, deterministische keuze) voor
dagelijks gebruik en de volle run als expliciete keuze. Documenteer de
gemeten looptijd.

**Acceptatie fase 4**: suite groen; snapshot + diff werkend gedemonstreerd
door één bewuste tijdelijke drempelwijziging die als diff zichtbaar wordt
(en daarna teruggedraaid is).

## 8. Volgorde, omvang, rapportage

- Volgorde is 1 → 2 → 3 → 4; fase 1 en 2 niet mengen in één commit-slag.
  Na elke fase: `py_compile`, gevallensuite (vanaf fase 2), en een korte
  notitie in `docs/FABLE_HANDOFF.md` § Afgehandeld (doornummeren) plus het
  dashboard (`c:\GIT\ProjectenDashboard\projecten\AutoFM.md`, conventies:
  frontmatter-velden + log-entry bovenaan, geen `laatst_bijgewerkt`).
- Geschat: fase 1 ≈ halve sessie, fase 2 ≈ één sessie (het echte werk),
  fase 3+4 samen ≈ één sessie.
- Als een live-validatierun met Richard/Sonnet ertussen komt: fase 1 alleen
  is al waardevol — de eerstvolgende ✋ levert dan een volledige trace.

## 9. Afwijkingen (invullen door de uitvoerder)

**Fase 1, uitgevoerd 2026-08-23 (Fable):**

1. **Frames spaarzamer dan "acted ticks".** Het plan zei: bewaar een JPEG
   bij elke acted tick. Gemeten kost een echt FM-frame ~190 KB (niet de
   geschatte 50–120 KB), en een doorklik-run heeft duizenden acted ticks —
   dat zou honderden MB's per run zijn. Aangescherpt naar: bewaren bij
   **melding, flowstap, effectloze klik (dode klik) of schermwissel**, met
   cap 250 frames (~45 MB). Meldingen tellen niet mee in de cap; die zijn
   het bewijsmateriaal. Instelbaar via `trace:` in settings.yaml.
2. **`eind()` is impliciet gemaakt.** De hoofdlus verlaat een tick via ~12
   `continue`-paden; elk pad zelf laten afsluiten is te breekbaar. Nu sluit
   `begin()` het vorige record af, en zet de lus `tracer.staat(...)` vlak
   vóór `begin()` — dat vult dus nog het *vorige* record, wat semantisch
   klopt ("staat ná die tick"). Na de lus volgt één expliciete afsluiting.
3. **Records buiten een tick** (bv. de "Run gestart"-melding vóór het eerste
   frame) krijgen `"soort": "los"`, zodat elke regel óf een `tick` óf een
   `soort` heeft en consumenten nooit hoeven te raden.
4. **Console-encoding.** De tracer print bewust ASCII en vangt print-fouten
   apart af: een cp1252-console mag de tracer niet uitschakelen (dit gebeurde
   in de eerste testronde met een emoji in de startregel).
5. **`zoek()` is volledig geïnstrumenteerd**, niet alleen "beslissende"
   zoekacties. Het onderscheid bleek niet scherp te maken zonder de
   aanroepplekken te verbouwen, en de kosten zijn verwaarloosbaar (JSON).
   Filteren kan bij de analyse.

Gemeten: overhead **3,1 ms per tick** (criterium < 30 ms), 0 ontsnapte
excepties bij een gesimuleerde schijffout, end-to-end trace op de
Ajax-PSV-frames bevat de volledige keten
`quick_pick → ctrl+s → Instant Result → Confirm → poll → gestart`.

**Fase 2, uitgevoerd 2026-08-23 (Fable):**

6. **Bewijsmiddel eerst gebouwd.** Het plan noemde de gevallensuite (§7) als
   acceptatie van fase 2, maar die hoort pas bij fase 4. In plaats daarvan
   zijn `tools/replay_harness.py` (dezelfde frames deterministisch door de
   échte lus, zonder FM) en `tools/trace_diff.py` (twee traces vergelijken
   op classificatie, tak, kliks, zoekuitkomsten en meldingen) gebouwd. Elke
   verplaatsing is daarmee vóór/ná gemeten in plaats van beredeneerd. De
   frameset groeide van 10 naar 17 zodat ook de restgroep, meld-en-wacht en
   het onbekend-scherm-vangnet in de diff zitten (26 ticks).
7. **De closures in `run_season` blijven bestaan als doorgeefluik.**
   `zoek(img, ...)` heet nog `zoek(img, ...)` en roept `FrameAnalyse` aan.
   Dat scheelt ±200 aanroepplekken aanpassen — precies de plek waar een
   refactor stilletjes gedrag verandert.
8. **Drie takken blijven expliciet inline** (`actie="tak_inline"`), zoals
   §5.2 toestaat: de uitslag-scan (navigeert zelf en throttlet), de
   INBOX-tak (persistente scouting-sets, valt intern door) en het
   Full-Time Report (uitslag lezen en herladen in één keten). Hun *trigger*
   zit wél in `beslis()`, dus de trace laat zien dát ze kozen.
9. **`fase="restgroep"`.** Na de 1,2s bedenktijd van een onbekend scherm
   werkte de oude lus verder met de *oude* classificatie en het *nieuwe*
   beeld: het IR-vangnet werd daar niet opnieuw gewogen. Een volledige
   herbeslissing op het verse frame liet in de diff één extra
   `instant_result`-zoekactie zien — en had een net verschenen IR-knop
   ineens een wedstrijd kunnen laten starten waar de oude lus doorklikte.
   Daarom kent `beslis()` een derde fase die alleen de hoek-knop-tail
   weegt. Zonder de diff was dit niet opgevallen.
10. **Nieuwe tak-namen.** De restgroep had vóór deze fase géén tak in de
    trace (alleen de takken met een eigen blok logden er een). Nu logt elke
    tick er één: `overig`, `overig_onbekend` en `uitslag_scan` zijn nieuw.
    Dat is het enige verschil dat de vóór/ná-diff overhoudt — 8 van de 26
    ticks, allemaal `tak: None → "overig"`.

Gemeten fase 2: `beslis()` roept aantoonbaar alleen `FrameAnalyse`-methodes
en built-ins aan (AST-check: geen capture, actor, notify, sleep, print of
schijf-I/O); imports beperkt tot `dataclasses`, `datetime` en
`autofm.perception.*`.

**Fase 3, uitgevoerd 2026-08-23 (Fable):**

11. **Eén module, `autofm/uitleg.py`**, voor beide ingangen (`autofm wat`
    en `autofm replay`) — ze delen de tekenroutine en de configuratie, en
    dat scheelt precies het soort verschil dat de bot en zijn uitleg uit
    elkaar laat lopen. Om dezelfde reden bouwen lus én uitleg hun cfg nu
    via `BeslisCfg.uit(settings, style)`: één bron.
12. **Overlays naast de bron zou `logs/screens/` vervuilen** — dat is
    template-materiaal voor de matching. Ze gaan naar `logs/uitleg/`.
13. **Geen base64 in `replay.html`.** Het plan vroeg één zelfstandig
    bestand; met 250 frames à ~190 KB zou dat tientallen MB's worden. De
    frames staan al naast de HTML in de trace-map, dus relatieve
    verwijzingen werken offline en houden het bestand klein (285 ticks →
    372 KB). Geen enkele externe verwijzing: geverifieerd op de gegenereerde
    HTML.
14. **De overlay in de HTML is CSS, geen ingebakken pixels**: kaders en
    klikkruis zijn percentueel gepositioneerde divs over het frame. Ze komen
    dus uit de trace-data (zoals het plan eist: "niet opnieuw berekend"), en
    schalen mee als je het venster verkleint.
15. **Fout in fase 1 gevonden dóór fase 3**: `raak` in de trace stond op
    "is er een beste match", niet "haalt de match de drempel" — dus
    `raak: true` bij een score van 0.0. De replay kleurde daardoor élk
    gemist target groen. Gefixt in `trace.py`; oude traces worden bij het
    inlezen alsnog juist gezet (score en drempel staan er immers in) — in
    de eerste echte run die ik terugkeek waren dat 216 van de zoekregels.

De `raak`-fix raakt alleen wat er in de trace *staat*, niet wat de lus
*doet* — nagemeten met de replay-harness: over 26 ticks 0 verschillen in
scherm, bron, tak, acties en meldingen, en in `zoek` zijn doel en score
overal identiek; alleen `raak` klapt om waar hij eerder ten onrechte `true`
was (18 ticks). `logs/replay_fase3.jsonl` is daarmee de actuele basislijn
voor volgende refactors — de oudere snapshots dateren van vóór deze fix en
zijn dus niet meer één-op-één vergelijkbaar.

Gemeten fase 3: klikpunt handmatig gecontroleerd op drie frames (Instant
Result 1048px, "Review Team Selection" op een 1096px-frame → schaal 1,046
en klik (1647,54) → (1722,56) op het scherm, en de Response Required-balk);
in alle drie valt het kruis binnen de knop. `replay.html` op een echte run
van 57 ticks en op een samengestelde van 285: alle ticks renderen zonder
fout (de render-logica is uitgevoerd tegen een DOM-stub in node, want in
deze sessie is geen browser beschikbaar — visueel in een browser is dus
níet getoetst), JS-syntax geldig, geen externe verwijzingen.
