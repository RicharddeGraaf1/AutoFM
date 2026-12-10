# Regelboek FM27-carrière (Ajax)

Vaste regels van Richard voor alles wat Claude en de bot in zijn FM27-carrière doen. Bron: zijn opdrachten
okt–dec 2026. Nieuwe regel of wijziging → hier bijwerken met datum. Bij twijfel: dit bestand wint van het geheugen.

## 1. Saves en de pc

| Regel | Sinds |
|---|---|
| Richards saves nooit overschrijven: alles met `Richard - …` in de naam, én de `Claude - AjaxNL - <n><letter><cijfer>`-saves die hij zelf heeft opgeslagen (bv. 7a1, 7a2). Bij twijfel: van hem. | okt 2026 |
| Elke run op een eigen kopie: `Claude - AjaxNL - <n> - start` (kopie van de basis, blijft ongemoeid) en `Claude - AjaxNL - <n>` (werkkopie). Geheugen van de bot back-uppen als `logs/mod_*.<n>-start.json`. | nov 2026 |
| FM niet zelf starten zonder akkoord; Richard gebruikt de pc ook. Een opdracht "speel door" is akkoord voor die run. | 28 okt 2026 |
| Muis alleen gebruiken als FM vooraan staat. Windows-beveiligingsdialogen nooit aanraken; wachten. | nov 2026 |
| Nooit "Publiceren naar Steam" aanklikken. | nov 2026 |
| Een opdracht is klaar als: opgeslagen, FM afgesloten (`afsluiten: true`), en gecontroleerd dat de run deed wat gevraagd werd. Klopt het niet: opnieuw vanaf de start van de run. | 3 nov 2026 |
| Richards `logs/pauze.flag` nooit weghalen zonder te vragen; een eigen pauzevlag weghalen mag. | 3 nov 2026 |
| Screenshots met privé-inhoud weggooien na gebruik. Telegram-token alleen in env `AUTOFM_TELEGRAM_TOKEN`; Denuvo-aanvraagcodes nooit delen. | nov 2026 |

## 2. Wedstrijden

| Regel | Sinds |
|---|---|
| Save-scum: verlies altijd opnieuw; gelijkspel opnieuw binnen de eerste 5 pogingen (`ook_gelijk: 5`). | 1 nov 2026 |
| Speeltijd naar de hoogste PA: talenten (TALENTEN_27, gesorteerd op PA) moeten spelen; de kern niet alle minuten. | 10 nov 2026 |
| Persconferenties naar de assistent; nooit "Delegate…"/"Take control"/"Assign all"/"Apply"-knoppen van stafadvies. | 3 nov 2026 |

## 3. Training en spelersmanagement

| Regel | Sinds |
|---|---|
| Trainingsschema's eerste elftal: ZaZ-schema's per week op aantal clubwedstrijden — 0 → `ZaZ - Training 1.2 - Free`, 1 → `…Wed` of `…Sat` (wedstrijd vóór/na donderdag), 2+ → `…Wed-Sat`. Full Week of Rest en Pre-Season laten staan. | 6 dec 2026 |
| Individuele training niet door de bot laten wijzigen (sinds run 7 regelt Richard training zelf; routine `training` staat uit). | 3 nov / 1 dec 2026 |
| Prijzen (praise) bij een trainingscijfer boven 8 voor jeugd (Jong Ajax, U19), boven 7 voor het eerste elftal. | nov 2026 |
| Nooit beloften doen, in geen enkel gesprek (ook geen targets). | okt 2026 |

## 4. Contracten

| Regel | Sinds |
|---|---|
| Nooit een Yearly Wage Rise, in geen enkel contract (verlenging, jeugdintake, aankoop, clubloos); liever geen akkoord. Ook geen release clauses. | 3 nov / 9 dec 2026 |
| Spelers met hoge CA/PA minstens 3 seizoenen vast; jonge spelers met hoge PA 5 jaar. Verlengen via de zaakwaarnemer. | okt 2026 |
| Eigen aankopen: doorverkoopclausules op "Remove & Exclude"; liever €1–2M meer betalen. | 22 okt 2026 |

## 5. Transfers

| Regel | Sinds |
|---|---|
| Bod ≥ €70M op een speler met PA < 160: accepteren. | 10 nov 2026 |
| Buitenlandse spelers mogen weg voor een goed bod; Nederlanders alleen als CA/PA tegenvalt en er betere Nederlandse alternatieven zijn. Lage PA op de transferlijst. | 27–28 okt 2026 |
| Huurbiedingen zonder koopoptie voor overbodige spelers doorgaans accepteren (minuten). | 28 okt 2026 |
| Kopen: "Suggest" tot akkoord, bod richting de max van de assistent; contracten via de zaakwaarnemer. Interesse altijd bij de zaakwaarnemer navragen. | 1 nov 2026 |
| Routine `kopen` alleen aan als Richard een doelwit noemt (run 7: Nunes; run 8 uit, hij is gehuurd van Roma). | 6 dec 2026 |

## 6. Jeugd

| Regel | Sinds |
|---|---|
| Jeugdintake: contract voor elke kandidaat met PA ≥ 130 (verborgen PA uit de save), plus Elite/Top als PA onbekend. | 11 nov 2026 |
| Intake save-scummen: opnieuw vanaf de dag ervoor tot PA > 180 of ≥ 2 Model Citizens, maximaal 5 keer; daarna de beste lichting. Namen en PA liggen vast per lichting, alleen persoonlijkheid wisselt. | 3 nov / 6 dec 2026 |

## 7. Oranje (Richard is ook bondscoach)

| Regel | Sinds |
|---|---|
| De bot kiest de selectie zelf; de 5 Nederlanders met de hoogste PA gaan altijd mee (vaste kern). Is de selectie vol, dan gaat de laagste CA buiten de kern eruit (nooit een keeper). | 2 dec 2026 |
| Felida en Albertus in de Oranje-opstelling als ze geselecteerd zijn (ORANJE_27). | 10 nov 2026 |
| Uitzondering: een eindtoernooi-selectie (WK/EK) kiest Richard zelf; dan opslaan en stoppen (ORANJE_ZELF). | 10–11 nov 2026 |

## 8. Communicatie en werkwijze

| Regel | Sinds |
|---|---|
| Nederlands; links met absolute paden (`c:/GIT/AutoFM/...`), korte antwoorden, geen lange samenvattingen. | altijd |
| Trade-off-tabel vóór keuzes; een kort antwoord van Richard = akkoord. | altijd |
| Committen alleen op verzoek; commitregel `Co-Authored-By: Claude …`. | altijd |
| Na significant werk voorstellen het Projectendashboard (`c:/GIT/ProjectenDashboard/projecten/AutoFM.md`) bij te werken. | altijd |
| Elke run krijgt een verslag in `docs/runs/` (zie CLAUDE.md). | 6 dec 2026 |
