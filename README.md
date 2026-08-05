# AutoFM

**Auto-manager** voor **Football Manager 2026**: runt je club volledig zelf door
het seizoen in **jouw stijl** — wedstrijden, inbox, persconferenties,
spelersmoraal, training, contracten — en geeft de besturing pas terug bij het
**transferraam**, zodat jij de transfers doet. Een wedstrijd is één onderdeel,
niet het geheel.

Randvoorwaarden uit je profiel: nooit beloften, salarishuis bewaken, en
belangrijke + talentvolle spelers met voorrang tevreden houden.

> FM heeft geen API. Alles loopt via **scherm waarnemen + muis/toets simuleren**,
> net als een mens. Zie [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Lagen

```
Orchestrator (seizoens-event-loop + transferraam-guard)
   ├─ Perceptie   scherm → gamestaat   (capture + template-match + OCR)
   ├─ Beslissing  jouw stijl           (profiel + regels + LLM-oordeel)
   └─ Actie       klik/toets           (DirectInput, anchor-based)
```

## Bouwpad

| Fase | Wat | Status |
|------|-----|--------|
| 0 | Veiligheidsharnas: backup, screenshot-log, kill-switch | ✅ |
| 1 | Zelf-bootstrappende schermherkenning (`verken`) + match-autopilot | 🔧 in opbouw |
| 2 | Seizoenslus **delegatie-first**: Instant Result + Send Assistant + inbox-regels | 🔧 in opbouw |
| 3 | Transferraam-guard + notificatie | ⬜ |
| 4 | Stijllaag: profiel + LLM-oordeel met guardrails | ⬜ |
| 5 | Stijl-leren: eigen potjes loggen → profiel kalibreren | ⬜ |

**Fase 2 — delegatie-first** (besluit 2026-07-22): wedstrijden gaan via
**Instant Result**, persco's via **Send Assistant** — FM's eigen delegatie is
robuuster dan zelf klikken. De stijl van Richard zit waar die telt: opstelling
& rotatie (kernspelers), inbox-beslissingen, spelersgesprekken (nooit
beloften), scouting-vervolgopdrachten. Stopt alleen bij het transferraam.
Zelf een wedstrijd spelen kan altijd nog, met de bot als bijrijder.

> Schermherkenning (Fase 1) is de **fundering voor álles** hierboven — inbox,
> persco en training zijn óók maar schermen. De herkenning bootstrap't zichzelf:
> een cascade (template-cache → OCR → vision-LLM) waarbij de vision-stap zelf
> ankers distilleert naar de cache. `autofm verken` vult de cache terwijl jij
> (of de bot, met `--stuur`) door FM klikt — geen handmatige capture-sessies.

## Snel starten (later)

```powershell
# venv + deps (zodra we Fase 0 afhebben)
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -e .
copy config\settings.example.yaml config\settings.yaml   # vul resolutie/paden in
python -m autofm --help
```

## Belangrijke randvoorwaarden

- FM draaien **gevensterd op vaste resolutie** → stabiele ankers.
- **Altijd** een verse save + backup vóór elke automatische actie (Fase 0).
- `ANTHROPIC_API_KEY` in je omgeving — de vision-fallback (schermherkenning)
  gebruikt die al in Fase 1; zonder key draait alleen de lokale cascade.
- Optioneel: **Telegram-meldingen + keuzeknoppen** (voortgang, alarm, "wat zal
  ik doen?"-vragen). Eenmalig: bot maken via @BotFather, token in env
  `AUTOFM_TELEGRAM_TOKEN`, dan `autofm notify-setup` en `autofm notify-test`.
- De bot speelt zo goed als je **stijlprofiel** ([config/stijlprofiel.yaml](config/stijlprofiel.yaml)).
