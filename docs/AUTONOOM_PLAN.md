# AutoFM Autonoom — plan voor de variant die het hele managen overneemt

Stand 20 oktober 2026. Bouwt voort op de mod-route (`docs/MOD_UITLEG.md`): de mod kijkt en klikt, de
regie beslist. Nu regelt AutoFM het *doorspelen*: wedstrijden, inbox, persco, blessures, contracten
op verzoek, praise, scouting, youth intake. Jij doet nog: transfers, verhuur, contractverlengingen op
eigen initiatief, staf, tactiek en de lange lijn. Dit plan haalt dat stap voor stap naar de bot.

## 1. Wat "alles managen" inhoudt

| Domein | Nu | Autonoom |
|---|---|---|
| Wedstrijden | Instant Result, assistent kiest, opnieuw bij verlies | idem + matchplan per type wedstrijd, rotatie op conditie/speeltijd-afspraken |
| Selectie & speeltijd | assistent | beloofde speeltijd bewaken, talenten minuten geven, bekerwedstrijden voor de B-kern |
| Ontwikkeling | praise per maand | individuele trainingsfocus per talent, mentorgroepen, verhuren van talenten die niet spelen, doorschuiven U19 → B → A |
| Contracten | routine als FM erom vraagt | zelf verlengen vóór het laatste jaar, aflopende spelers laten gaan of verkopen, salarisplafond bewaken |
| Transfers | jij | seizoensplan per positie, scouten → shortlist → bod → onderhandelen; verkopen op het juiste moment |
| Jeugd | youth intake op verzoek | elk jaar zelf: PA-drempel, persoonlijkheid, tekenen/intrekken |
| Staf | jij | gaten vullen (scouts, coaches, physio) op rating en budget |
| Bestuur & financiën | jij | budgetverdeling, faciliteiten aanvragen, affiliates |
| Spelers & media | regels + model | idem, plus gesprekken bij onvrede vóór het escaleert |
| Oranje | selectie via assistent | idem + onbeschikbaren eruit (gebouwd) |

## 2. Architectuur — drie lagen

```
 ┌──────────── STRATEGIE (wekelijks / maandelijks / per transferraam) ───────────┐
 │ Clubmodel uit de save: alle spelers met CA/PA/leeftijd/contract/salaris,     │
 │ financiën, staf.  → seizoensplan: wie verlengen, wie weg, welke posities     │
 │ zoeken, wie verhuren, budget.  (sterk model of regels — zie vraag 2)          │
 └──────────────────────────────┬──────────────────────────────────────────────┘
                                │ opdrachten ("verleng Seedorf", "bied op X tot €Y")
 ┌──────────────────────────────▼──────────────────────────────────────────────┐
 │ UITVOERING: vaste routines per scherm (contract, transferbod, verhuur,       │
 │ trainingsfocus, staf aannemen) — deterministisch, getest, met naamcontroles  │
 └──────────────────────────────┬──────────────────────────────────────────────┘
 ┌──────────────────────────────▼──────────────────────────────────────────────┐
 │ DAGELIJKS: de huidige speel-lus (hoekknop, IR, inbox) + klein lokaal model  │
 │ voor onbekende schermen; vangnetten (verbodslijst, naamcontrole, max stappen)│
 └─────────────────────────────────────────────────────────────────────────────┘
```

Principes (geleerd van de afgelopen weken):
- **Strategie apart van klikken.** Het kleine model faalt bij navigatie (kalender, vakantie); strategische
  keuzes horen bij een planner met het hele clubbeeld, niet bij een model dat één scherm ziet.
- **Elke actie met effect heeft een routine met controles** (juiste naam in menu en bevestiging) — zie
  de bijna-intrekking bij Nieuwendaal.
- **Opslaan vóór elke strategische actie** + logboek met reden; terugdraaien kan altijd.
- **Clubmodel uit de save, niet uit het scherm**: PA, contracten en financiën lezen we betrouwbaar uit
  de save (al gedaan voor PA en uitslagen); het scherm alleen om te handelen.

## 3. Ritme

| Moment | Wat de bot doet |
|---|---|
| Elke dag | speel-lus (zoals nu) |
| Elke week | speeltijd-afspraken en conditie → rotatie; nieuwe scoutrapporten op de shortlist |
| Elke maand | praise; ontwikkelingsreview talenten (trainingsfocus, mentor, verhuur?); contractlijst |
| 6 weken vóór een transferraam | seizoensplan herzien: wie weg, welke posities, budget, shortlist |
| Transferraam | biedingen en verkopen volgens plan; deadline-dag: niets meer starten |
| Youth intake | zelf (regel: PA-drempel + persoonlijkheid) |
| Seizoenseinde | aflopende contracten, vrijgeven, staf, budgetten, nieuw seizoensplan |

## 4. Bouwvolgorde

| Fase | Inhoud | Klaar als |
|---|---|---|
| A. Clubmodel | save-lezer uitbreiden: contracteinde, salaris, positie, speeltijdstatus, financiën, staf | één JSON per save, gecontroleerd tegen het scherm |
| B. Ontwikkeling | trainingsfocus, mentorgroepen, verhuur van talenten, doorschuiven, youth intake als routine | een seizoen talenten met minuten, geen talent zonder plan |
| C. Contracten | proactief verlengen, laten aflopen, salarisplafond | geen kernspeler of talent in zijn laatste jaar zonder besluit |
| D. Transfers | seizoensplan → shortlist → bod/onderhandeling → verkoop | één transferraam op een wegwerpsave, alle besluiten verklaarbaar |
| E. Staf & bestuur | vacatures vullen, budgetten, faciliteiten | geen lege stafposten, budget in balans |
| F. Wedstrijden | matchplannen per wedstrijdtype, rotatie | bekerwedstrijden met B-kern, talenten speeltijd |
| G. Volledig seizoen | wegwerpsave, dan echte save | een heel seizoen zonder ingreep, met seizoensverslag |

Elke fase eerst kort in **schaduwmodus** op een wegwerpsave: de bot schrijft op wat hij zou doen
(pagina) zodat de regels bijgesteld kunnen worden; daarna autonoom (besluit 1).

## 5. Bediening

- Telefoonpagina en Telegram blijven; erbij: **seizoensplan** (wie verlengen/weg/zoeken), **besluiten**
  met reden, uitslagen en seizoensverslagen per seizoen (zie 8), en per besluit "terugdraaien" (laad de
  save van vóór de actie).
- Instellingen per domein: uit / schaduw / autonoom.

## 6. Besluiten (20 okt, Richard)

1. **Zeggenschap: volledig autonoom + verslag.** Geen goedkeuringen vooraf; wekelijks verslag met
   redenen, terugdraaien via de save van vóór de actie. (Schaduwmodus per fase blijft als testfase.)
2. **Brein: Claude API + regels.** Strategische momenten (maandreview, plan vóór elk transferraam,
   grote besluiten in het raam) via de Claude API met het clubmodel als invoer; vaste routines en het
   lokale model voor de dagelijkse lus. Kosten: enkele euro's per seizoen.
3. **Clubkoers: Oranje-dynastie** (zie 7).
4. **Voorkennis: alles.** Verborgen PA uit de save bij jeugd, transfers en verkoop; verloren wedstrijden
   opnieuw spelen.

## 7. Clubkoers: Oranje-dynastie

Twee soorten spelers, twee beleidslijnen:

| | Nederlanders (en naturaliseerbaren) | Overige buitenlanders |
|---|---|---|
| Doel | prijzen pakken, kern vasthouden, Oranje sterker | ontwikkelen en verkopen (Ajax-model): geld verdienen |
| Verkopen | nooit (kern), behalve op eigen verzoek als hij geen rol meer heeft | op piekwaarde — maar alleen met gelijkwaardige vervanger, bij voorkeur in de zomer |
| Kopen | Nederlands talent overal vandaan (Eredivisie, Nederlanders in het buitenland) | jong, hoge PA, lage prijs; voorkeur voor spelers **zonder A-interland** (naturaliseerbaar) |
| Contract | lang, vroeg verlengen | lang (hoge transferwaarde), geen minimum-afkoopclausule |

**Naturaliseren**: een buitenlander zonder officiële A-interland voor een ander land die op termijn
Nederlander kan worden, valt in de linkerkolom — houden tot het zover is. FM bepaalt naturalisatie zelf
(verblijfsduur; na een A-interland voor een ander land kan het niet meer). Uitzoeken: waar FM de
termijn toont ("eligible in X years") en of er een actieve handeling bestaat. Voorbeeld: Nesta (18, ITA)
is kandidaat, Hyypiä (FIN, al interlands) niet.

**Bouwen**: elke youth intake + Nederlandse talenten kopen; Oranje-selectie volgt hetzelfde beeld.

**Kern (relatief)**: een Nederlander is onverkoopbaar als hij
- bij de **beste 2 Nederlanders op zijn positie** hoort, of
- **PA > 165** heeft — tenzij er op zijn positie al minstens 2 Nederlanders staan met ≥ 15 PA meer
  (bij twintig Nederlanders van PA 190 mag die van 170 dus weg; is de beste Nederlander PA 160, dan blijft hij).

## 8. Geld, wedstrijden, verslag (20 okt, Richard)

**Budget**: het hele transferbudget mag gebruikt worden, maar het seizoen eindigt financieel neutraal
of positief — verkopen van buitenlanders dekken de aankopen.

**Tactiek**: Richards tactiek (4-2-3-1, balbezit, hoog druk) blijft de basis; de bot mag alleen
afwijken met een onderbouwing (bv. structureel slechte resultaten tegen een type tegenstander) en meldt
dat in het verslag. Matchplannen roteren niet: **rotatie gaat via Quick Pick** in de opstelling —
"Rotated Team" bij een volle week of tegen een zwakkere tegenstander, "Youth Prospects" (of vergelijkbaar)
tegen duidelijk zwakke tegenstanders (beker) zodat talenten minuten maken. Te verkennen: de exacte
Quick Pick-opties in FM26 en hoe de bot "zwakke tegenstander" bepaalt (stand/reputatie/odds).

**Verslag — op de pagina, per seizoen bewaard en terug te bladeren**:
- elke uitslag, cumulatief (met "na 2 pogingen");
- elk transfer- en contractbesluit, cumulatief, met reden;
- seizoensverslag: prijzen, ontwikkeling talenten (CA/PA begin → eind), transferbalans, financiën,
  Nederlanders in de selectie en in Oranje.
Opslag: één database per carrière (`data/<carrière>.sqlite`: tabellen uitslagen, besluiten, seizoenen,
spelers-snapshots), los van het logboek; de pagina krijgt een seizoenskiezer.
Telegram blijft voor storingen en de bestaande commando's.

## 8b. Persoonlijkheid, tevredenheid en staf (20 okt, Richard: "heel belangrijk")

- **Model Citizens** zoeken, bij spelers én staf: persoonlijkheid weegt mee bij youth intake, aankopen,
  verkoop (een buitenlandse Model Citizen eerder houden) en stafaanstellingen.
- **Tevredenheid** bewaken: speeltijdafspraken, beloften, contractwensen, sociale groepen; gesprekken
  vóór onvrede escaleert. Maandelijkse praise hoort hierbij.
- **Staf: training op alle categorieën 5 sterren.** De bot berekent per categorie de rating uit de
  coach-attributen en werklast en vult gaten met nieuwe coaches (bij voorkeur Model Citizens); ook
  scouts, physio's en Head of Youth Development (beïnvloedt de persoonlijkheid van youth intakes).
- Onderzoek naar drempels en formules: `docs/RESEARCH_FM26.md`.

## 9a. Stand (20 okt)

- **Fase A — clubmodel: grotendeels af.** `autofm/mod/clubmodel.py --alleen-save`: uit de save (±25 s, geen FM)
  CA/PA, alle attributen incl. verborgen, persoonlijkheidswaarden (+ afgeleid label), contracteinde (25/25),
  geboortedatum, nationaliteit, team. Via FM (profielroute, ±10 s/speler): salaris, interlands, waarde,
  tevredenheid, vorm, trainingsrating. Open: verhuurde spelers (staan in de save bij de huurclub), salaris en
  interlands uit de save.
- **Verslagopslag: af.** `autofm/mod/archief.py` → `data/archief/<carrière>.sqlite` (uitslagen met
  tegenstander/competitie uit het 'Fixture Schedule'-blok, besluiten, clubmodel-snapshots bij begin en eind
  van elke sessie). Pagina: kaart *Archief* met seizoenskiezer, tabbladen Uitslagen / Besluiten /
  Seizoensverslag (W-G-V per team, besluiten, selectie, ontwikkeling CA van → tot).
- Onderzoek: `docs/RESEARCH_FM26.md`. Tactiek en training: Richard zit al op die lijn.
  Te doen: standaardsituaties (ZaZ Set Pieces 2.0 importeren?), HoYD controleren (Professionalism ≥ 16,
  persoonlijkheid) — beide met FM open.

## 9b. Testrun 20 okt ("Autonoom test", 19 jul → 22 dec 2026, ±3 uur)

Resultaat: Ajax 31 wedstrijden, 26 W / 5 G / 0 V (117-26), 5× opnieuw gespeeld; Oranje 6/6. Super Cup
gewonnen, Barcelona uit 5-0. 36 praise-besluiten, 35 scoutingopdrachten, 15 biedingen afgehandeld,
Kluivert verlengd (belofte nagekomen), eerste eigen bod (Van Bommel, €3,5M).

Opgelost tijdens de run (lessen):
- teambonussen-formulier → vaste regel (Normal + Confirm); algemeen: formulier met Confirm na 2 keer
  zonder effect → Confirm;
- binnenkomende biedingen (Transfer Activity) → routine; verkoopbeloften worden nagekomen;
- muis/toetsenbord alleen als FM aantoonbaar vooraan staat (`client.fm_voor`), anders niets doen;
- FM hangt na ±2,5 uur (3,3 GB, reageert niet) → automatische herstart + laatste save;
- het model neemt geen initiatief: contracten verlengen en kopen moeten eigen routines zijn
  (contractgesprek altijd eerst via de zaakwaarnemer, anders wordt de speler ontevreden).

Open: rotatie (veel basisspelers "Heavy"/"High risk"; Quick Pick-knop kiest direct, opties zitten in het
pijltje), proactief verlengen (kernspelers vóór laatste jaar), vervolg op eigen biedingen, verhuur voor
speeltijd (fase B), Oranje-uitslagen met tegenstander.

## 9c. Januari-run (22 dec 2026 → 15 feb 2027) — wat misging en is gerepareerd

| Probleem | Oorzaak | Reparatie |
|---|---|---|
| Bergkamp tekende bij Real Madrid | wij boden het minimum van zijn vraag; geen opvolging | clubloze spelers: hun vraag bieden (`onderhandel(zakken=0)`) |
| Finidi niet verkocht (Liverpool bood €35M) | biedingenroutine liet het bod staan, niets accepteerde; model koos "Delay Transfer" | verkooplijst: bod ≥ 90% van minimum → accepteren; elke 14 dagen zaakwaarnemer + club uitnodigen (`transfers.verkoop_ronde`) |
| Bod op Vieira ingetrokken | model koos "Withdraw" op het antwoord van AS Cannes | "withdraw", "delay transfer" verboden voor het model |
| Beloften (Grim, targets) | model koos "Promise"/"Propose Target" | NOOIT beloften: "promise", "target" verboden; instructies aangepast |
| Zoeken faalde (César, Zenden) | pyautogui typt geen accenten; zoekveld hield oude tekst | zonder accenten typen, Ctrl+A, wachten op de juiste resultaten, terugval op achternaam |
| Rotatie werkte niet op wedstrijddag | pijltje naast Quick Pick op andere plek | mod-keuzelijst + meerdere posities, controle op de opties |
| Juninho ontevreden | niet ingeschreven voor de CL-knock-outfase | open: inschrijving nieuwe spelers controleren |

Open: beloften die spelers zelf eisen in contractgesprekken (speeltijdstatus is verplicht in FM; extra
"targets" proberen te verwijderen), opvolging van eigen biedingen (antwoord club → contract), CL-inschrijving.

## 9d. Stand 21 okt (vóór compact)

Gebouwd en werkend: rotatie met submenu (More/Full Rotation), biedingenroutine (per speler, lopende deals
overslaan), verkoop (verkooplijst, opvolging), verlengronde, wervingsronde (zaakwaarnemer eerst; 40
kandidaten; loongrens getrapt), meting eerste team (gem. CA 151 / PA 173 in jan 2027), persconferenties
gedelegeerd, nooit beloften, automatische herstart bij hangende FM, Telegram-meldingen uitschakelbaar.

Saves: Richards eigen stand "Richard - AjaxNL - na autonoom" (23 dec 2026) blijft onaangeroerd; de bot speelt
op de kopie **"Autonoom 2028"** (laatste save 28 mrt 2027, vlak vóór Willem II uit). Doel: door tot 30 juni 2028.

Open problemen:
1. Op 28 mrt 2027 toonde het wedstrijdscherm de wizard *Create New Tactic* en hing FM; er bleken **twee
   FM-processen** te draaien (oorzaak onbekend). Beide gestopt; de regie weigert nu bij twee processen.
   Bij herstart eerst controleren dat het wedstrijdscherm de eigen tactiek toont.
2. Youth intake 2027 nog niet uitgevoerd (trigger nu op datum; opnieuw testen).
3. Opvolging eigen biedingen (antwoord club, tegenbod) nog zonder vaste regel; CL-inschrijving nieuwe spelers.
4. Eigenschappen (PPM's) trainen: plan in `docs/PPM_PLAN.md`, nog niet gebouwd.
5. Staf: 9 trainersvacatures (9/18) en 10 scoutingvacatures — routine voor 5 sterren nog niet gebouwd.
6. Verhuur voor speeltijd (fase B), mentorgroepen.

## 9e. Blokkade 28 mrt 2027 (21 okt)

Op zondag 28 maart 2027 speelt Oranje het tweede interlandduel van de maart-interlandperiode. Het opstellingsscherm
toont daar FM's wizard "Create New Tactic". Volgens FM is er geen tactiek en zijn er geen spelers geselecteerd ("You
have not selected any outfield players … You need to select a goalkeeper"). Instant Result loopt dan eindeloos rond.

- Het eerste duel in die periode (26 maart) ging wel goed.
- De rotatie heeft het niet veroorzaakt: de wizard verscheen ook zonder rotatieklik.
- Klikken in de wizard heeft geen effect.
- De lus stopt nu zonder op te slaan ("✋ … wizard"). "Autonoom 2028" is in die toestand opgeslagen en dus onbruikbaar;
  de bot speelt verder op "Autonoom vervolg".
- Te doen: voor Oranje een tactiek/opstelling klaarzetten vóór dit duel (handmatig of via de mod), daarna verder.

## 9. Eerstvolgende stappen (bijgewerkt 21 okt)

1. FM schoon opstarten (één proces), "Autonoom 2028" laden, wedstrijdscherm controleren, run tot 30 juni 2028
   hervatten en volgen; youth intake 2027 testen.
2. Benchmark (`BENCHMARK.md`) staat: na elk laden een volledige meting. Volgende stap: de leerpunten laten
   meewegen in werving (zwakste positie, trainingscategorie), verlengen (staf met aflopend contract) en gesprekken.
3. Opvolging eigen biedingen: antwoord club → contract; tegenbod binnen de grens accepteren.
4. Staf naar 5 sterren op alle trainingscategorieën (`RESEARCH_FM26.md` §10): vacatures vullen, Model Citizens.
5. Eigenschappen trainen volgens `PPM_PLAN.md` (spelers aan hun plafond).
6. Fase B: verhuur voor speeltijd, mentorgroepen, CL-inschrijving nieuwe spelers.
