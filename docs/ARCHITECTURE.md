# AutoFM — Architectuur

## De crux: geen API

FM2026 (Unity-engine) biedt geen officiële haak om wedstrijden te spelen of door
het seizoen te klikken. Alles loopt via **kijken naar het scherm** en
**muis/toets simuleren**. De moeilijkheid zit niet in *beslissen* maar in
betrouwbaar *waarnemen* (welk scherm zie ik?) en *navigeren* zonder vastlopen.

## Vier lagen

```
┌─────────────────────────────────────────────┐
│  Orchestrator (seizoens-event-loop)          │
├──────────────┬──────────────┬───────────────┤
│  Perceptie   │  Beslissing  │   Actie        │
│  scherm→staat│  jouw stijl  │  klik/toets    │
└──────────────┴──────────────┴───────────────┘
        ▲                              │
        └──────── FM2026 venster ──────┘
```

### 1. Perceptie — scherm → gamestaat

Schermherkenning is een **cascade** die zichzelf bootstrap't — niemand legt
handmatig templates vast:

```
capture (mss, elke tick)
  1. template-cache   OpenCV-match op ankers      snel, gratis
  2. OCR-keywords     "Team Talk", "Inbox", ...    lokaal, gratis
  3. vision-LLM       Claude benoemt het scherm    centen per call
        └── distillatie: Claude wijst óók een klein uniek UI-element aan;
            dat wordt gecropt en als template gecachet → stap 1 pakt dit
            scherm voortaan gratis. De cache vult én herstelt zichzelf.
```

| Onderdeel | Techniek | Wanneer |
|-----------|----------|---------|
| Capture | `mss` screenshot van FM-venster | elke tick |
| Stap 1: templates | OpenCV-match op zelf-gedistilleerde ankers | bekende schermen (95%+ na inspelen) |
| Stap 2: OCR | PaddleOCR/Tesseract keyword-match | tekstrijke schermen; ook datum/score/namen |
| Stap 3: vision | Claude classificeert + wijst anker aan | onbekende schermen; vult de cache |
| Squad-status | savegame parsen (optioneel) | blessures/fitness tussen wedstrijden |

**Zelf-bootstrap (`autofm verken`).** Richard start FM en klikt gewoon rond (of
laat de bot met `--stuur` zelf veilige voortgangsknoppen klikken op een
wegwerp-save); de verkenner classificeert elke schermwissel en distilleert
ankers. Geen capture-sessies, geen watchtests. Kostenrem via
`llm.vision_max_calls`.

**Ankers, geen vaste pixels.** Coördinaten worden afgeleid van herkende
UI-elementen, zodat resolutie/layout-drift minder breekt. FM rendert eigen UI
(Unity) → Windows UIAutomation ziet de knoppen niet → coördinaat-klikken op
basis van perceptie.

### 2. Beslissing — jouw stijl

Stijlprofiel (config) + regels + LLM-oordeel met guardrails:

- **Profiel** ([config/stijlprofiel.yaml](../config/stijlprofiel.yaml)): formatie,
  rollen, default-mentaliteit, mentaliteit per scoreverloop, wisselregels,
  team-talk-toon, persco-toon.
- **Regelmotor**: deterministische beslissingen (vermoeid >X min → wissel;
  achterstand na 70' → mentaliteit omhoog).
- **LLM-oordeel**: grijze gevallen, met het profiel als systeemprompt.
- **Guardrails**: harde grenzen die de LLM nooit mag overtreden (max 3 wissels,
  nooit keeper wisselen zonder blessure, nooit buiten transferraam handelen).

### 3. Actie — input simuleren

- **DirectInput** (`pydirectinput`) i.p.v. gewone SendInput; games negeren die vaak.
- Anchor-based klikken: perceptielaag levert doel-rechthoek → klik op midden.
- Alle acties via één gateway zodat Fase 0 (logging/kill-switch) ze kan onderscheppen.

### 4. Orchestrator — seizoensloop, delegatie-first (besluit 2026-07-22)

**Kernprincipe: de bot speelt wedstrijden niet zelf uit.** FM's eigen
delegatie doet het zware werk — betrouwbaarder én sneller dan CV-automatisering
van de wedstrijd. Delegatie gebeurt **per gebeurtenis** (knoppen als "Instant
Result" en "Send Assistant" klikken wanneer ze verschijnen), niet door globale
Staff Responsibilities om te zetten: geen half-gedelegeerde staat na een crash,
en als Richard zelf speelt staat er niets verkeerd.

```
loop:
    druk Continue
    screen = classificeer(capture())
    match screen:
        wedstrijddag        -> Instant Result (+ save-scum-herkansing: goedkoop!)
        persco-inboxitem    -> "Send Assistant"
        scouting-klaar-item -> speler nogmaals 4 wedstrijden laten scouten (regel Richard)
        trainingsrapport    -> speler met trainingsrating > 8.0 -> "praise training
                               performance" (regel Richard; het praise-gesprekje valt
                               onder de nooit-beloften-guardrail)
        opstelling vóór wedstrijd -> rotatie in Richards stijl (kernspelers + talentenbeleid)
        spelersgesprek/contract   -> regels + Telegram-vraag bij twijfel (NOOIT delegeren:
                                     de assistent maakt beloften — guardrail-schending)
        transferraam nadert -> STOP + save + notificeer Richard
        onbekend            -> pauzeer + Telegram
```

Permanent handmatig geregeld door Richard (geen automatisering nodig):
trainingsschema (eigen standaard voor het hele seizoen; automatiseren =
backlog-idee) en het instellen van scoutingopdrachten.

De in-match automatisering (matchstate, team-talk, persco-keuzes,
wisseladvies) blijft bestaan als **bijrijder-modus** voor wedstrijden die
Richard zelf wil spelen (toppers, bekerfinales).

**Transferraam-guard:** OCR de in-game datum elke iteratie. Ramen zijn bekend
(zomer ~1 jul–1 sep, winter jan). Stop **een paar dagen vóór** opening (squad nog
intact), save, en stuur notificatie. Hervatten doet Richard handmatig.

## Notificaties & keuzes (Telegram)

`autofm/notify.py` — stdlib-only, kanaal-onafhankelijk opgezet:

- **`melden(tekst, screenshot=None)`** — voortgang pushen: wedstrijd klaar,
  transferraam nadert (Fase 3), bot gepauzeerd/gecrasht (met laatste screenshot).
- **`vraag(tekst, opties, timeout, default)`** — keuze voorleggen als échte
  knoppen (inline keyboard); de gekozen optie komt als string terug. De
  orchestrator gebruikt dit als de vision-laag er óók niet uitkomt.

**Guardrail:** geen antwoord binnen `notify.vraag_timeout_s` → veilige default
(meestal: pauzeren + save, niet gokken). Notify-fouten crashen de bot nooit;
zonder config draait alles gewoon zonder meldingen.

Setup (eenmalig): @BotFather → token in env `AUTOFM_TELEGRAM_TOKEN` →
`autofm notify-setup` (chat_id) → `autofm notify-test`.

## Save-scum-lus

Beleid in [config/stijlprofiel.yaml](../config/stijlprofiel.yaml) → `save_scum`:
liever opnieuw dan verliezen. Per wedstrijd:

```
pre-match: maak een herkenbare save (bv. quicksave-slot)
speel wedstrijd (match_autopilot)
als uitkomst ∈ save_scum.trigger:
    leer_eerst -> analyseer wat misging (tactiek/mentaliteit/wissels/opstelling)
    laad de pre-match save IN-GAME (Load Game UI) — NIET het bestand terugkopiëren
                                                     (FM houdt de save in geheugen)
    pas aan volgens save_scum.pas_aan_voor_retry
    speel opnieuw  (tot succes of max_retries_per_wedstrijd)
```

Raakvlak: de pre-match save hoort bij Fase 1; "leren wat misging" leunt op de
LLM-laag (Fase 4) en uiteindelijk stijl-leren (Fase 5).

## Fase 0 — Veiligheidsharnas (eerst!)

Zonder dit sloop je een save.

- **Auto-backup** van de career-save vóór elke sessie/actie.
- **Screenshot-log** van elke stap (debugbaar achteraf).
- **Kill-switch hotkey** (bv. `F12`) die de bot direct stopt.
- **Action-gateway**: elke klik/toets loopt door één functie die logt en de
  kill-switch checkt.

## Stack

Python 3.11+ · `mss` · `opencv-python` · `paddleocr`/`pytesseract` ·
`pydirectinput` · `keyboard` (hotkey) · `pyyaml` · `anthropic` (LLM-oordeel).

## Risico's

1. **UI-broosheid** is de grootste kostenpost (niet de AI). Anchor-based bouwen;
   breekt een FM-patch een template, dan valt de cascade terug op vision en
   distilleert die zelf een vers anker — geen handmatig herstel.
2. **Bot speelt zo goed als het profiel.** Test eerst op een wegwerp-save.
3. **EULA/saves**: single-player tooling (FMRTE e.d.) wordt getolereerd, maar
   draai onbeheerd met backups; geen online component aanraken.
