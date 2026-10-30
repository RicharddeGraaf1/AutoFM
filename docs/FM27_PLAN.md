# AutoFM voor FM27: plan, onderzoek en tests

Opgesteld 15 okt 2026, na terugblik op AutoFM in FM26 (juni–aug 2026).

## 1. Terugblik in het kort

**Goed**: delegatie-first (Instant Result, Send Assistant, Quick Pick), het stijlprofiel en de
kernspelers-YAML (los van de techniek, direct herbruikbaar), het veiligheidsharnas
(backup, kill-switch, transferraam-guard) en Telegram.

**Pijn**: bijna alle 22 handoff-bugs zaten in de *waarneming* (uitslag uit nieuwsproza, afgekapte
clubnamen, tweede venstergrootte, blokkerende popup, grijze Load-knop). De seizoenslus is één
functie van 1.675 regels met ~33 closures; elke root cause was forensiek achteraf op losse
screenshots. De tracer kwam pas in week 5. Repo: één commit en veel open wijzigingen; `logs/` 1,3 GB.

## 2. Gekozen richtingen

| # | Richting | Besluit |
|---|---|---|
| 1 | Spelstand uit de **save** lezen i.p.v. van het scherm | **ja**: onderzoek gestart (§3) |
| 2 | FM's vakantiefunctie als ruggengraat | **nee** (keuze Richard) |
| 3 | **Mod in het spel** (MelonLoader/BepInEx, IL2CPP) | **ja**: eerst een spike (§4) |
| 4 | Schermroute **anders opgezet** (vast venster, toestandsmachine, corpus-tests) | **ja**: tests vóór de herbouw (§5) |

Volgorde: 3 bepaalt hoeveel van 4 nodig is; 1 is in beide gevallen nuttig (controle naast
scherm of mod).

## 3. Onderzoek richting 1: wat staat er in de save

Gereedschap: `D:\FootballManager\tools\fm_container.py` (lijst + uitpakken van losse bestanden uit
een `.fm`), naast het bestaande `fm_extract.py` (game_db.dat).

### Gevonden
- **De save is een container met 100–470 losse bestanden**, niet alleen `game_db.dat`. Per
  subsysteem een eigen bestand: `play_fixture_manager.dat`, `matchday_manager.dat`,
  `injurymanager.dat`, `news.dat`, `scoutman.dat`, `pressconferencemanager.dat`,
  `comp_history_dt.cmt`, `tc_record_man.dat`, enz.
- **Uitpakken**: elk bestand heeft een kop van ~26 bytes en dan een zstd-frame zonder
  inhoudsgrootte. Het frame loopt tot 26 bytes voorbij `offset + grootte` uit de index; daarom gaf
  een naïeve uitpak-poging lege bestanden (opgelost in `fm_container.lees`).
- **Wedstrijdbestanden** `<clubindex>_<wedstrijd-ID>.scm` (header `mst.`, ~70–130 kB): één volledig
  wedstrijdrecord met competitienaam, stadion, scheidsrechter, thuis- en uitclub
  (`03 02 <u32 thuis> 02 <u32 ...> ... 03 02 <u32 uit>`), teamkleuren en statistieken per speler.
  In een gespeelde 98/99-save: 263 stuks (Eredivisie, CL, jeugdinterlands…); welke wedstrijden FM
  bewaart is nog onduidelijk (niet "alle eigen wedstrijden").
- **`play_fixture_manager.dat`** (header `tad.`): de wedstrijd die als eerstvolgende gespeeld wordt,
  met competitie, scheidsrechter, opstelling/formatie en datums.
- **Clubindex**: interne nummering die ook in het spelerrecord staat (`u16` op p+16 vanaf de CA).
  Ajax = 858 in de 98/99-save, 761 in de 94/95-v10-save; per database anders, dus altijd opzoeken
  via een bekende speler (Van der Sar, Litmanen).
- **Datums**: `<u16 dag-van-jaar><u16 jaar>`; in wedstrijd-/programmarecords zitten in de bovenste
  bits van de eerste u16 extra bits (vermoedelijk aftraptijd): `dag = v & 0x1FF`.
- Grondwaarheid voor ijking staat in `AutoFM/logs/trace/r20260824_181533/f000016.jpg`
  (CL 10-12-2024: Arsenal 0-1 Ajax, Monaco 3-4 Barcelona, Leverkusen 0-3 Man Utd, Dortmund 2-0
  Liverpool, Crvena Zvezda 0-2 Real Madrid, Porto 2-4 Bayern).

### Nog niet gevonden
- **Het seizoensprogramma met uitslagen** (alle wedstrijden van een competitie). Brute force op
  datum + clubindex in `game_db.dat` levert vooral spelerrecords en transferinteresse op.

### Volgende stap: gecontroleerd experiment E1 (±15 min FM bedienen)
1. Testcarrière (bv. `test v10b`), dag vóór een wedstrijd: opslaan als **A**.
2. Wedstrijd met Instant Result spelen, uitslag noteren, direct opslaan als **B**.
3. `fm_container` op A en B: welke bestanden veranderen, en in de veranderde bestanden zoeken naar
   de clubindexen van beide clubs met de doelpunten vlak erbij.
4. Herhalen met een tweede wedstrijd (andere score) om het veld te bevestigen.

Klaar als: voor 2 wedstrijden de uitslag en de datum uit de save komen, zonder het scherm.
Daarna `perception/uitslag.py` vervangen door een save-lezer (na de pre-match/na-wedstrijd-save die
de save-scum toch al doet).

### E1 uitgevoerd (16 okt 2026)
Saves `... - v10.fm` (A, 6-9-2025 13:30) en `... - v10 - after.fm` (B, 6-9-2025 15:30); gespeeld:
**Malta – Nederland** (WK-kwalificatie, Richard is ook bondscoach).
- Huidige speldatum + tijd: `game_info.dat` @193 en `save_game_summary.dat` @304:
  `<u16 v><u16 jaar>` met `dag = v & 0x1FF`, `tijd = (v >> 9)` kwartieren (54 → 13:30, 62 → 15:30).
- Gewijzigde bestanden na één wedstrijd: o.a. `game_db.dat`, `news.dat`, `play_fixture_manager.dat`,
  `matchday_manager.dat` (1763 → 27 bytes: wedstrijddag afgesloten), `tc_record_man.dat`,
  `press_conference_manager.dat`; nieuw: `<thuis>_<id>.scm` per gespeelde interland van die dag.
- **Wedstrijdhistorie per team in `game_db.dat`**: per team een lijst records
  `... <u32 team><u32 tegenstander><u16 datum><u16 jaar><u32><u32> 03 00 00 00 ff×16 ...`
  gevolgd door wedstrijdstatistieken als paren (eigen/tegen, gespiegeld in het record van de
  tegenstander). Na E1 kwamen er twee bij (Malta→Nederland en Nederland→Malta). Voor Ajax (761)
  staan alle gespeelde wedstrijden van dit seizoen erin (17-7 t/m 31-8, 7 stuks).
- **Uitslag gevonden** (geijkt op Malta–Nederland 0-10, Ajax 4-1 en 6-0, en terug-gecontroleerd op
  de 98/99-save: Arsenal 0-1 Ajax op 10-12-2024): ná het record volgt de marker `02 02 02`, dan
  `<vlag> <eigen doelpunten> <tegendoelpunten>`. Vlag = 1 in Richards eigen records.
  Elke wedstrijd staat er twee keer in (beide teams), en het geldt voor **alle wedstrijden van alle
  managers**, niet alleen de eigen.
- **Lezer**: `D:\FootballManager	oolsm_uitslagen.py <save> [clubindex]`. Richting 1 is daarmee
  bruikbaar: na Instant Result opslaan → laatste record van de eigen club lezen → save-scum-besluit.
- Open: betekenis van vlag 2, en de exacte eenheid van de tijdcode (bovenste 7 bits van de datum).

## 4. Test richting 3: mod in het spel (spike, 2 avonden)

### Wat we al weten (FM26)
- Unity **IL2CPP**: `GameAssembly.dll` (54 MB) + `fm_Data/il2cpp_data/Metadata/global-metadata.dat`.
- De UI is C# (`FM.UI`, `SI.UI`, `SI.Bindable`, `FMGame`); de spelmotor is native
  (`fm_Data/Plugins/x86_64/game_plugin.dll`, 515 MB). Een mod zit dus in de UI-laag, en dat is
  precies de laag die AutoFM nu via het scherm bedient.
- In de metadata staan de UI-gebeurtenissen die we nodig hebben, op naam:
  `EventFmxRequestInstantResult`, `EventFmxPressConferenceSendAssistant`, `EventFmxSaveGame`,
  `EventFmxSaveGameCompleted`, `ContinueButton`, `CanContinue`, `ProcessInstantResult`,
  `GameDateFunctions_GetGameDate`, `OnProcessMatchResult`, `MatchResultInfo`.

### T3.1 uitgevoerd (16 okt 2026): groen
Il2CppDumper v6.7.46 op FM26 (Unity 6000.0.52f1, metadata v31) → `D:\FootballManager\mod\dump\dump.cs`
(37 MB) + DummyDll. Wat de mod nodig heeft bestaat, met signatuur:
- `ContinueManagerModule` (MonoBehaviour): `ContinueGame(TimerType)`, `ProcessInstantResult(InstantResultEvent)`,
  `SendEvent(InteropEventIDs)`, `IsGameStateSet(ContinueFlowFlags)`; vlaggen `Processing`, `Waiting`,
  `Saving`, `Match`, `PressConference`, `TeamTalk`, `OnHoliday`, …; callbacks op bindings
  (`OnGameProcessingChanged`, `OnGameSavingChanged`, `OnUserImmediateRequiredTaskChanged`).
- `InteropEventIDs` (enum naar de native motor): `EventFmxSaveGame = 14`,
  `EventFmxRequestInstantResult = 1345680225`, `EventFmxPressConferenceSendAssistant = 1330852694`.
- `GameDateFunctions.GetGameDate(TypedValue)`; de UI leest spelgegevens via `Bindings.Key`.
Conclusie: een mod kan de staat lezen (vlaggen + bindings) en dezelfde methodes aanroepen als de
knoppen. Na een FM-patch: dump opnieuw draaien en namen controleren.

### Route: mod met mobiele bediening (besluit 16 okt)
De telefoon is tegelijk testinstrument en eindproduct:
1. **Mod** (BepInEx 6 IL2CPP) met een kleine HTTP-server op de pc (alleen LAN, met sleutel):
   `GET /staat` (datum, vlaggen, eerstvolgende wedstrijd) en `POST /continue`, `/instant-result`,
   `/send-assistant`, `/opslaan`.
2. **Telefoon**: één webpagina met datum, staat en vier knoppen (eerste versie kan ook via de
   bestaande Telegram-bot: /staat, /continue).
3. **Save-lezer** (`fm_uitslagen.py`) als onafhankelijke controle van de uitslag.
4. Pas daarna de automatische lus in Python, op dezelfde commando's.

### Testreeks (stoppen bij de eerste rode)
| Test | Wat | Groen als |
|---|---|---|
| T3.1 Dump | Cpp2IL of Il2CppDumper op GameAssembly.dll + metadata (offline, niets aan het spel) | klassen/methodes van ContinueButton, InstantResult en GameDate met signatuur in de dump |
| T3.2 Loader | BepInEx 6 (IL2CPP) of MelonLoader in de spelmap; terugdraaien = loader-bestanden weg of Steam "bestanden verifiëren" | FM start normaal, loader-log toont een lege plugin geladen |
| T3.3 Alleen lezen | Plugin met een Harmony-patch op een UI-methode logt speldatum en schermwissels naar een bestand/pipe | datum en schermnamen kloppen 1 in-game week lang met wat je ziet |
| T3.4 Eén actie | Plugin krijgt via localhost/pipe het commando "continue" en roept dezelfde methode aan als de knop | het spel gaat een dag verder zonder muis |
| T3.5 Delegatie | Idem voor Instant Result, Send Assistant en opslaan; uitslag via `OnProcessMatchResult` | een wedstrijddag volledig zonder klikken, uitslag in de log |

**Besluit na de spike**: T3.4 groen → AutoFM wordt een dunne Python-regie op een mod-API (scherm
alleen nog als vangnet). T3.2 of T3.3 rood → richting 4.
**Risico's**: elke FM-patch kan namen of signaturen breken (na elke patch T3.1 opnieuw draaien);
een loader kan Steam-prestaties of crashrapportage beïnvloeden; alleen singleplayer.
Doen bij FM27 zodra het uit is; T3.1 en T3.2 kunnen al op FM26 als oefening.

## 5. Test richting 4: schermroute, opnieuw opgezet

Tests die eerst moeten slagen voordat de lus herbouwd wordt; ze gebruiken het bestaande corpus
(`logs/screens`, `logs/trace`).

| Test | Wat | Groen als |
|---|---|---|
| T4.1 Vast venster | Bij de start de clientgrootte controleren; anders weigeren met melding | venster verkleinen → bot start niet, geeft de reden |
| T4.2 Corpusregressie | `pytest` over alle gelabelde frames: classificatie + beslissing (welke klik) vs. verwacht | ≥98% juist, 0 gevaarlijke kliks (Attend/Go To Match op het verkeerde scherm) |
| T4.3 Toestandsmachine | Eén flow (Instant Result-keten) als expliciete toestanden met time-outs; oude traces (Ajax-PSV 23/8) offline erdoorheen | zelfde of betere beslissing op elke oude trace; elke overgang staat in de trace |
| T4.4 Duurtest | Eén in-game maand onbewaakt op een testsave | 0 vastlopers, aantal ✋-meldingen en dode kliks lager dan de FM26-basislijn |
| T4.5 Kruiscontrole met 1 | Na elke wedstrijd uitslag uit de save naast die van het scherm | 100% gelijk over ≥20 wedstrijden |

Daarnaast vanaf dag één: tracer aan, git-commits per handoff, `logs/` met een maximum.

## 6. Status
- [x] Terugblik en keuze (2 afgewezen)
- [x] Onderzoek 1, deel 1: containerformaat, wedstrijdbestanden, clubindex, datums
- [x] E1: voor/na-experiment; uitslagen leesbaar (`fm_uitslagen.py`)
- [x] T3.1 dump
- [x] T3.2 loader: BepInEx 6.0.0-be.789 (IL2CPP) in de FM26-spelmap; laadt zonder fouten, interop gegenereerd
- [x] T3.3 lezen: plugin `D:\FootballManager\mod\FMAfstand` (HTTP op poort 8765, sleutel in
  `BepInEx\config
l.richard.fmafstand.cfg`) geeft de toestand van de hoekknop (CanContinue, Messages, …)
- [x] T3.4 actie: `POST /knop` doet hetzelfde als een klik op de hoekknop (Continue → bij open taken
  Messages; Messages → berichten openen). `POST /continue` (ContinueGame direct) doet bij open taken niets.
- [ ] Telefoon in het eigen wifi: `http://192.168.178.110:8765/?k=<sleutel>` (firewall mogelijk openzetten)
- [~] T3.5 (plugin v0.2): de mod leest de **hele UI-boom** (UI Toolkit) i.p.v. alleen de hoekknop:
  `GET /knoppen` (alle zichtbare knoppen als tekst), `GET /tekst` (alle zichtbare teksten, vervangt OCR),
  `POST /klik?t=<tekst>` (FM's eigen `SIButton.SimulatedButtonClickEvent` naar `SIButton_Clicked`),
  speldatum in `/staat`, `POST /opslaan` (SaveGameHandlerModule.OnSaveGameInput = Ctrl+S).
  Live bewezen: "Load Most Recent Career" laden via klik op naam, hoekknop-lus tot NeedAction,
  "Begin Introduction" geklikt. Nog niet live: Instant Result en Send Assistant (zelfde klik-mechanisme,
  wacht op een wedstrijddag) en `/opslaan` (bewust niet op een echte carrière getest).
  Kleine fixes voor v0.3: opmaaktags (`<color>…`) uit teksten halen; dag + tijd samen in `/staat`.

### NeedAction-aanpak
NeedAction = FM wacht op een keuze in een bericht ("Response Required") of een taak; de hoekknop
toont dan het label van die taak (bv. "Complete Introduction"). Drie lagen:
1. **Herkennen**: `/staat` → `knop: NeedAction`; `/tekst` geeft titel en inhoud van het bericht,
   `/knoppen` de keuzes (bv. "Begin Introduction", "Leave To Physio").
2. **Regels** voor terugkerende typen, als tekstregels in een YAML naast het stijlprofiel
   (titel/knoptekst → knop): blessure → "Leave To Physio", persconferentie → "Send Assistant",
   scouting klaar → verder scouten, trainingsrapport → … De keuzes van AutoFM (`response_keuze`)
   gaan één-op-één over, maar nu op echte tekst i.p.v. OCR.
3. **Telefoon** als vangnet: onbekend type → de lus stopt, Telegram-melding met de titel en de
   knoppen uit `/knoppen` als keuzes; jouw tik = `/klik`. Nooit gokken.
Vermindering aan de bron: in FM taken delegeren (Staff Responsibilities: persco's, contractverlenging
jeugd, vriendschappelijke wedstrijden) en inbox-meldingen dempen. De introductietaken bij een nieuwe
carrière komen maar één keer.

Lessen: Unity pauzeert het laden als FM niet vooraan staat (vóór het hoofdmenu); terugdraaien van de
mod = bestanden uit `bepinex/VERWIJDEREN_OM_TERUG_TE_DRAAIEN.txt` uit de spelmap halen.
- [ ] Tests 4 (T4.1–T4.5), alleen voor zover 3 tekortschiet

## 7. Regie: spelen tot een datum + lokaal model bij NeedAction (17 okt 2026)
`python -m autofm.mod.speel --tot JJJJ-MM-DD --sleutel <sleutel> [--opslaan] [--model qwen2.5:7b-instruct]`
- Lus: `/staat` → stoppen (en evt. opslaan) zodra de speldatum ≥ `--tot`; "Instant Result" op het scherm
  wordt altijd gekozen; bij NeedAction kiest een lokaal model (Ollama, qwen2.5 7b, ±0,5 s warm) één knop.
- Het model ziet alleen het **voorste venster** (`/knoppen2`, `/tekst2`: laag = sortingOrder + bovenste
  venster; gemeten: 1 = bovenbalk, 2 = scherminhoud, 3+ = dialogen) en de hoekknop als pseudo-knop.
  Antwoord via JSON-schema beperkt tot de zichtbare knoppen + "WACHT"; harde verbodslijst vooraf
  (quit, attend, contracten, transfers, budgetten, beloften, …). Instructies: `config/llm_instructies.md`.
- Vangnetten: per scherm elke knop één keer (geen pingpong), max. 30 modelstappen per speldag,
  6× niets veranderd → stoppen + melding; alles in `logs/mod_beslissingen.jsonl`.
- Eerste test (introductietaken aan het begin van een carrière): het model bleef veilig (opende
  budgetvensters en annuleerde), maar verdwaalt in de rondleidingen en stopt dan met WACHT.
  Introductietaken zijn rondleidingen, geen keuzes: eenmalig zelf doen.
- Les: een onopgevangen fout in een HTTP-thread van de mod sloot FM af (client hard gestopt) → per
  verbinding try/catch (v0.3).
- Nog te testen: een gewone week met wedstrijd (Instant Result), persconferentie, blessure, scouting.

## 8. Eerste geslaagde run (18 okt 2026, wegwerpsave "test mod", 6 → 28 sep 2025)
`python -m autofm.mod.speel --tot 2025-09-28 --sleutel <s> --opslaan` speelde zelfstandig 3 weken:
4 wedstrijden (Instant Result → "Confirm" → "Proceed with simulate match?" Yes), persconferenties
→ Send Assistant, blessure → Leave To Physio (Free), onbeschikbare speler in de opstelling → Ok +
Quick Pick, contract Reiziger (PA 170) via de vaste routine, opslaan via FM-menu → "Save Game".
Uitslagen daarna uit de save (`fm_uitslagen.py`): Ajax 2-0 FC Twente, 2-0; Nederland 7-0 Oezbekistan.

Werking in het kort:
- **Mod (FMAfstand v0.6)**: leest staat, knoppen/teksten per laag, keuzelijsten; drukt knoppen op tekst,
  op elementnaam (`#naam`) en per regel (`rij=`); keuzelijsten via `TriggerSelectionEvent`/
  `Increment/DecrementSelectedIndex`.
- **Lus (`autofm/mod/speel.py`)**, per tick: datum bereikt → opslaan + stop; pop-up "onbeschikbaar"
  → Ok + Quick Pick; IR-bevestigingen; contractscherm → `contract.py`; "Instant Result" → één klik
  (max 3 per wedstrijd); NeedAction → eerst hoekknop (1× per dag), dan het model; anders hoekknop.
- **Contractroutine (`contract.py`)**: ons bod = looptijd max, salaris 2 stappen lager, geen
  min-fee-release-clause → "Suggest Terms" → tegenbod accepteren ("Finalise Deal") als er geen
  min-fee-clausule in staat (max 3 rondes). Gemeten: zaakwaarnemer accepteerde lager salaris, eiste
  4 i.p.v. 5 jaar.
- **Model**: alleen voorste venster + kernspelers-context (`config/kernspelers_pa.json`, PA ≥ 160) +
  instructies (`config/llm_instructies.md`); geen escalatie naar Richard (besluit 18 okt).

Lessen: een kaal ClickEvent laat FM crashen (niet gebruiken); herhaald klikken stapelt dialogen
(één klik, dan het venster afhandelen); `OnSaveGameInput(default)` faalt → menu-route; Unity pauzeert
het laden zonder vensterfocus; vangnet "vast" moet ook acties tellen die het scherm wel veranderen.
Open: bonussen toevoegen ("Add Bonus"-lijst koos de verkeerde lijst), klik op rijen in lijsten
(Load Game), kernspelerscontext ook zonder naam in de schermtekst.

## 9. Testrun 28 sep → 31 dec 2025 (18 okt 2026)
Zelfstandig gespeeld en opgeslagen (twee keer hervat na een nieuw scherm). 21 wedstrijden via Instant
Result, 104 modelkeuzes, 2 interlandselecties door de assistent, 4× Quick Pick na een opstellingsmelding.
Nieuw opgelost: interlandselectie (Squad Planner koos 26 spelers → nu "Ask Assistant to Pick" + Confirm),
knoppen met dezelfde naam in scherm en dialoog (mod kiest nu de voorste laag), dialoogknoppen die alleen
op 'submit' reageren (`klik_zeker`), melding "tien veldspelers" (algemene Team Selection-regel).
Open: `fm_uitslagen.py` vindt niet alle Ajax-wedstrijden van deze periode terug (5 van ±12; vlag 1 is
ook niet uniek voor Richard) → recordindeling verder ijken; model wisselt bij vriendschappelijke
uitnodigingen (accepteren/afwijzen) → regel in de instructies.

## 10. Opnieuw spelen bij verlies + transferraam (18 okt 2026, wegwerpsave "test reeks", 6 sep → 31 dec)
- **Save-scum** (`speel.py --save <naam>` of telefoonpagina): vóór Instant Result opslaan + kopie
  "<naam> - voor wedstrijd.fm"; na de wedstrijddag opslaan en uitslag uit de save (`fm_uitslagen.py`,
  ±10 s); bij verlies kopie terugzetten en herladen via FM-menu → Load Game (max. 5×). Bewezen:
  30 sep 0-1 → 1-1, 25 nov 0-2 → 3-1. Seizoensdeel: 21 wedstrijden, geen verlies over.
- **Transferraam-stop**: 1 jan–2 feb en 1 jul–1 sep → opslaan en stoppen (transfers doet Richard).
- **Uitslagenlezer gerepareerd**: score staat 7 bytes na `03 00 00 00` (byte ervoor 02 = competitie,
  00 = beker); de vier u32-velden na het record zijn niet altijd ff. Alle 30 Ajax-wedstrijden gevonden.
- **Speldatum alleen uit de bovenbalk** (mod v0.7.2): een spelersrapport ("Contract Expires 2028-6-30")
  liet de lus eerder stoppen.
- FM raakte na een paar uur spelen in een toestand waarin niets meer reageerde (ook geen echte muis);
  herstart + laatste save lost het op. Volgende stap: automatisch herstarten bij zo'n toestand.
- Instructies: oefenwedstrijden accepteren; beloften alleen aan kernspelers/talenten.
- Talenten: via een match plan in FM (keuzelijst in het Instant Result-venster) — naam van het plan nodig.

## 11. FM27 overgezet (29 okt 2026, Launch Preview 27.0.0)
FM26-stand bevroren als git-tag `fm26` (hier en in `D:\FootballManager`, dat nu ook een repo is); verder op branch `fm27`.
- **Mod**: BepInEx be.789 laadt in FM27 (Unity 6000.3.18, metadata v39). FMAfstand gebouwd tegen de FM27-interop.
  Wijzigingen: veldoffsets van ContinueManagerModule bij het draaien opgezocht (FM27: m_gameStateFlags 0xA0,
  m_continueState 0x100; FM26 0x58/0xB8); datum uit de bovenbalk in laag 3, formaat "6/7/2026" → /staat geeft
  nog steeds "2026-7-6"; `/kies` (rij selecteren) werkt nog niet: TableRowNavigatable bestaat niet meer
  (tabellen = SI.Bindable.StreamedListView), de regie valt terug op een muisklik.
- **Regie**: `AUTOFM_FM` (standaard 27) bepaalt venstertitel en savemap. FM-menu = keuzelijst `FMMenuDropdown`
  (tandwiel), items als tekst → `Mod.fm_menu()`; opslaan herkent snelle saves aan het bestand; herladen werkt.
- **Beslisser**: menu's in hoofdletters (SQUAD, RECRUITMENT) en widgetkoppen gefilterd; verboden: TransferRoom-
  wensen ("requirement"), trainingssessies. Eerste tests: het model maakte in de introductie een TransferRoom-wens
  aan en ging het trainingsschema omgooien → gestopt, save herladen.
- **Save-lezer**: game_db en namen lezen werkt; CA/PA kloppen (Haaland 187/195). Ajax = clubindex 796, maar het
  veld op p+16 wijkt voor ±40% van de selectie af (Šutalo 921, Godts 707); contractblokken uit FM26
  ('ff ff ff ff <team> <datums>') niet gevonden → clubveld/contract opnieuw ijken vóór transfers/benchmark.
- **Nog te doen**: introductietaken (rondleidingen) eenmalig zonder model; alle routines (rotatie, contracten,
  transfers, staf, praise: 'Squad' heet nu 'SQUAD') op de nieuwe schermen nalopen; Ajax-index 761 → instelbaar.

### 11b. Nacht 29→30 okt: basislus speelt zelfstandig
- **Werkt**: dagen doorspelen, Instant Result, rotatie (Pick Rotated Squad), opslaan vóór/na de wedstrijd en
  opnieuw spelen bij verlies én gelijkspel (`ook_gelijk` in regie.json; bv. Juventus 0-4 → 3-2 na 3 pogingen),
  uitslagen uit de save, persconferenties/selecties via de assistent, praise (Actions › Interaction › Praise).
- **Vaste regels i.p.v. model**: introducties/tutorials overslaan (`INTRO_UIT`), wizards ('Step x of y' → stafvoorkeur),
  'Expectations and Promises Meeting' (gedragscode bevestigen, geen beloften).
- **Pauzeknop**: venster linksonder (`autofm/mod/pauze.py`) + knop op de telefoonpagina; vlag `logs/pauze.flag`.
- **Routines aan/uit**: `regie.json` "routines" (nu alleen "praise"); clubindexen in `config/club.json`.
- **Staf**: Ajax begon met 2 coaches (manager + assistent) en 18 vacatures; salarisbudget €0 p/w → €3,7M transfer-
  budget naar salaris geschoven (+€71K p/w) en het aannemen van staf gedelegeerd (voorzitter). Recruitment Focus
  'Talent onder 18' (15-17 jr, PA ≥ 4 sterren, Top) voor de bestuurswens.
- **Nog niet in FM27**: biedingen, contracten verlengen, werving, eigen stafwerving (5★-training), jeugdinstroom.

### 11c. Nacht 29→30 okt (vervolg): seizoen doorgespeeld tot de winterstop
- **Resultaten** (Claude-save): Ajax bovenaan de Eredivisie; jul–okt 18 van 24 gewonnen, +32 (na opnieuw spelen; gemiddeld
  2 pogingen per wedstrijd). Benchmark 6 jul → 31 okt: totaal 20 → 14 (prestatie 0 door het aantal pogingen; contracten
  liepen af: management 11 → 6). Metingen in `data/benchmark/fm27-claude-*.json`.
- **Nieuw in FM27 werkend**: praise via profiel › Actions › Interaction › Praise (hele selectie, lijst scrollen);
  coaches verdelen + Lead Coach Rating lezen (5★-doel: nu 2–4,5★); contract verlengen (zaakwaarnemer: 'geen beloften
  voor hoger loon', extra beloften schrappen, vrijgaveclausule weg → Ouazane 5 jaar); persconferenties gedelegeerd;
  'Use Suggested Team' bij geschorste/geblesseerde spelers; Processing telt niet als vastloper; Nederland = 637.
- **Les (Klaassen, 12 nov)**: een hard antwoord in een spelersgesprek ('I can't envisage…') liet als enige uitweg een
  verkoopbelofte; FM blokkeert ('Response Required'). Gekozen: belofte (hij is 33, PA 146) + `verkoopbelofte` in het
  geheugen. Routine kiest nu verzoenend vóór hard en logt elke stap (`logs/bijeenkomst.jsonl`).
- **Open**: eigen stafwerving (nu gedelegeerd aan de voorzitter), contractblok in de FM27-save (gehuurde spelers
  herkennen), aankopen/werving/jeugdinstroom, scoutingfocus O18 heeft nog geen scouts.

### 11d. Seizoen 2026/27 uitgespeeld (30 okt 2026, 05:45)
- Claude-save: Ajax kampioen (21 mrt 2027), 47W-1G-2V in 50 wedstrijden (na opnieuw spelen), CL-finale(?) 2 jun 2-1.
- Benchmark: 20 (6 jul) → 14 (31 okt) → 18 (31 dec) → 13 (28 feb) → 12 (1 jun). Laag door pogingen per wedstrijd
  (tot 14 bij oefenduels) en geen transfers (toekomst/ontwikkeling stil); schaal geijkt op 94/95.
- **Seizoenssave** (wens Richard): op 1 juni automatisch opslaan, benchmark, kopie `Claude - AjaxNL - <nr> - <score>.fm`
  en daarin verder (`speel.seizoen_save`); eerste: `Claude - AjaxNL - 1 - 12`.
- Nieuwe vaste regels: Leave To Physio, deadline day Decline, Leave Match, 'wants improved deal' → zelf onderhandelen,
  hoekknop met de muis na 10/20 stappen, teambijeenkomst op FM27-soort (Convince > Accept > Insist, nooit Promise).
- Model-verboden erbij: focus, take control, match report, approach to sign/offer contract/make offer
  (29 mei: model bood Lukaku en Leo Ceara een contract; Lukaku ingetrokken, Ceara lukte niet).
- Volgende: aankopen/werving voor FM27 (zomerraam 22 jun), stafwerving op PA, speeltijdafspraken in contracten.

### 11e. Seizoen 2 voorbereid (30 okt 2026, ochtend)
- Seizoenssave: `Claude - AjaxNL - <nr> - <score>` is voortaan een bevroren eindpunt (Richard speelt er zelf ook
  vanaf om te vergelijken); de bot speelt verder in `Claude - AjaxNL - <nr + 1>`. Seizoen 2 = `Claude - AjaxNL - 2`.
- Waarom niet alles opnieuw gespeeld werd in seizoen 1: 5 sep (opslaan mislukt, al gerepareerd), 10 okt (regie
  herstart midden in een wedstrijd: geen 'voor wedstrijd'-save), 18 okt (herladen mislukte stil en de bot speelde
  door). Nu: `herlaad_voor` controleert de datum na het laden (3 pogingen), anders stoppen. UECL-finale 2 jun:
  2-2 na 90 min, 3-2 na verlenging gewonnen.
- Benchmark-hefbomen (dekking 70%, dus prestatie en management wegen elk ±21%): pogingen per wedstrijd (2,62 →
  0 punten) en 'overtollig' (45 → 0 punten). Maatregelen: gelijkspel accepteren (`ook_gelijk` uit; de metriek
  telt tot winst óf gelijk), beste elf vanaf poging 2, overtollige spelers op de transferlijst (`afstoten27`,
  wekelijks juni-aug en dec-jan) en elk transferbod op hen accepteren.
- Verkoop: veteranen (≥ 29, buiten de beste 11) vanaf 1× marktwaarde, 0,5× bij een contract dat binnen een jaar
  afloopt (Berghuis: Diriyah bood €575K, de bot annuleerde en hij vertrok gratis).
- Contractgesprekken: alleen eigen spelers (niet op de transferlijst) en eigen werving; anders Exit Talks
  (zo tekenden Lukaku en Ceara in seizoen 1).
- FM27-staf in de save geijkt (`D:\FootballManager\tools\fm27_staf.py`): Determination p+27 (1-100); toplijsten
  jonge spelers/staf/clubloze staf via `tools\fm27_toplijsten.py`.

### 11f. Seizoen 2 tot 17 sep 2027; Richard neemt over (30 okt 2026, middag)
- Bot speelde tot 17 sep 2027 (laatste bot-save `Claude - AjaxNL - 2`, 15 sep; benchmark 16; tussenmeting 30 aug: 18).
  Richard speelt zelf verder in `Claude - AjaxNL - 2x`; later benchmark-vergelijking op zijn save.
- Bugs gerepareerd na de run: Oranje-selectie ('Use Suggested Squad' + bevestiging "suggested squad"), vertrokken
  spelers niet wekelijks opnieuw op de transferlijst, model mag individuele training/zwakkere voet niet aanraken,
  trainingskamp-keuzelijst, spelersgesprek Back Down achteraan, biedingen niet in bulk afwijzen.
- Open: Ceara (binnengekomen via een door het model gedelegeerde transfer) lukt niet op de transferlijst; Ayyıldız
  niet te vinden via zoeken; regie stopte één keer zonder foutmelding (exitcode 4).
- Structureel: in de Champions League kost de selectie (basis-11 CA ±138) veel pogingen (14 sep: 8). Benchmark-
  winst zit nu vooral in een sterkere selectie (werving FM27 nog niet gebouwd).
