# Benchmark — gaat de club vooruit?

Stand 21 oktober 2026. Code: `autofm/mod/benchmark.py` (save, scores, leerpunten) en `autofm/mod/fmmeting.py`
(FM-schermen); opslag: tabel `benchmarks` in `data/archief/<carrière>.sqlite`.

## Doel
Elk halfjaar meten of de club beter is geworden dan het halfjaar ervoor. Zo kan de bot zelf zien of zijn
routines werken en leerpunten opstellen. Elke meting hoort bij een save en een speldatum. Vergelijken kan tussen
twee saves, of automatisch met de meting van een halfjaar eerder.

```
python -m autofm.mod.benchmark "<save>"                              # één meting (JSON)
python -m autofm.mod.benchmark "<oude save>" "<nieuwe save>" [--opslaan] [--carriere "<naam>"]
    [--fm <sleutel>]            # de nieuwe save is in FM geladen: FM-punten meteen meten
    [--fm-oud <json>] [--fm-nieuw <json>]                           # eerdere FM-metingen (data/benchmark/)
python -m autofm.mod.fmmeting --sleutel <sleutel>                   # alleen de FM-kant → data/benchmark/fm-<datum>.json
```

**Automatisch:** de regie meet **direct na het laden van een save** (instelling `benchmark`, standaard aan):
eerst de FM-schermen (±4 min), daarna op de achtergrond de save. Alles gaat in het archief, met de vergelijking
met de meting van minstens 5 maanden eerder. Op de pagina staat het onder Archief › **Benchmark**: totaal,
categorieën, leerpunten en per punt oud → nieuw. Aan het eind van een sessie volgt nog een meting uit alleen de
save; een meting met FM-punten op dezelfde datum blijft dan staan.

## Wat komt waarvandaan

| Categorie | Metriek | Bron |
|---|---|---|
| Prestatie | gewonnen wedstrijden, winstpercentage, doelsaldo | save (wedstrijdhistorie; oordeel per wedstrijd) |
| | keer opnieuw gespeeld | archief (`pogingen`), alleen carrières van de bot |
| Ontwikkeling | CA van de beste speler per positie (+ gemiddelde) | save: CA + positiebeheersing (≥ 15) |
| | gem. CA beste 15; beste 10 Nederlanders | save |
| | gem. CA × contractjaren (beste 25, max 5 jaar) | save: contracteinde |
| | PA − CA (beste 30 op PA; lager = beter) | save |
| | persoonlijkheid (gemiddelde van 8 kenmerken; aantal Model Citizens) | save: verborgen waarden |
| | stafkwaliteit (1-20) en stafkwaliteit × contractjaren | FM: Club › Staff › All Staff (5 weergaven) |
| Toekomst | gem. PA beste 30; beste 20 Nederlanders | save |
| Tevredenheid | spelers *Very Close* met de manager | FM: profiel › Personal › Relationship |
| | ongelukkige spelers (alles behalve Delighted … Slightly Happy) | FM: Squad › Dynamics › Happiness |
| Financiën | transferbudget en loonruimte (beschikbaar) | FM: Club › Finances › Recruitment Budgets |
| Club | trainingscategorieën op 5 sterren, gem. sterren | FM: Staff › Coach Assignments, rij *Lead Coach Rating* (mod 0.9 `/sterren`) |
| | jeugdwerving + jeugdopleiding + 2× trainingsfaciliteiten | FM: Club › Facilities (labels → 1-20) |
| | stadioncapaciteit | FM: Club › Facilities |

Alle 22 punten worden gemeten: 13 uit save/archief, 9 via FM. Een volledige meting duurt ±4 minuten in FM
(relaties ±6 s per speler) plus ±40 s voor de save. Er wordt alleen gekeken en genavigeerd.

**Stafkwaliteit.** FM26 toont stafattributen als woorden. De volgorde is geijkt op Adaptability, die ook in de save
staat (e+21): Unsuited (3) < Reasonable (5) < Competent (7-9) < Average (≈11) < Good (13-14) < Very Good (15) <
Outstanding (≈17,5) < Elite (≈19,5). Per staflid telt het gemiddelde van de attributen voor zijn functie:
- coach: Att, Def, Pos, TCo, Tec, Fit, Set, Yng;
- keeperstrainer: GK;
- scout: JCA, JPA;
- fysio: Phy;
- sportwetenschapper: SpS;
- HoYD: Yng, JPA, Mgm, Det.

De manager en de voorzitter tellen niet mee. Een echte staf-CA staat niet op het scherm; dit is de beste
benadering.

**Trainingssterren.** De mod geeft half-sterren (0-10); *Lead Coach Rating* is de rating per categorie
(Att Tact, Att Tech, Def Tact, Def Tech, Poss Tact, Poss Tech, Glk, Fit, SPC).

## Scores
**Niveau (0-100)** per metriek op een vaste schaal (`SCHAAL` in benchmark.py), bijvoorbeeld:
- winstpercentage 40 → 90;
- CA beste 15 120 → 180;
- PA beste 30 140 → 185;
- PA − CA 50 → 10;
- staf 6 → 16;
- trainingssterren 2 → 5;
- stadion 15.000 → 55.000;
- doelsaldo en opnieuw spelen per wedstrijd.

Per categorie het gemiddelde. **Totaal** = gewogen gemiddelde:

| Categorie | Gewicht |
|---|---|
| prestatie | 20% |
| ontwikkeling | 30% |
| toekomst | 15% |
| tevredenheid | 20% |
| financiën | 5% |
| club | 10% |

Ontwikkeling en tevredenheid wegen zwaarder sinds Richards wens van 21 okt (eerst 25/25/20/10/10/10).

*Dekking* zegt welk deel van het gewicht gemeten is (zonder FM-meting 70%).

**Vooruitgang** = aandeel van de gemeten punten dat verbeterde ten opzichte van de vorige meting.

## Wat er in de save is gevonden (21 okt)
- **Positiebeheersing**: 15 bytes op CA+24 in het spelerrecord. Volgorde GK, SW, DL, DC, DR, DM, ML, MC, MR,
  AML, AMC, AMR, ST, WBL, WBR; schaal 1-20. Een waarde van ≥ 15 betekent dat de positie in het profiel staat.
  Geijkt op 28 profielen, 28 raak. Staat nu ook in `clubmodel.uit_save` (`posities`).
- **Tevredenheid**: geen byte, u16 of float in het speler- of persoonsrecord loopt mee met het label
  (Delighted/Very Happy/Happy/Slightly Happy, 28 profielen van AutoFM4).
- **Salaris**: ook niet in de contractblokken (formaten.md).
- **Staf**: de personen zijn wel te vinden. Assistent Oğuzhan Friesen staat bijvoorbeeld direct na het
  managerrecord, met de persoonlijkheid op e+21. Het blok met staf-attributen is nog niet geijkt.
- **Clubrecord**: "AFC Ajax" staat op twee plekken. Bij de eerste staan na de naam veel u32-bedragen, vermoedelijk
  financiën en statistieken. Zonder bekende waarden is dat niet te duiden.
- **Stadions**: naamloze records met coördinaten (float) en capaciteit (u32, twee keer). De later aangemaakte
  stadions hebben wel een naam ("Abe Lenstra Stadium" 40.000).

## Oordeel en leerpunten
- Per metriek: verschil en oordeel *beter*, *slechter* of *=*. Bij gemiddelden telt een verschil van ≤ 0,5 als
  gelijk; bij tellingen telt elk verschil. PA − CA en "opnieuw gespeeld": lager is beter.
- Leerpunten zijn vaste regels: elke verslechtering leidt tot een aanpassing, bijvoorbeeld:
  - zwakste positie → werving richt zich daar eerst op;
  - korte contracten in de kern → verlengronde eerder of vaker;
  - Nederlandse kern zwakker → Nederlanders voorrang geven;
  - PA beste 30 omlaag → meer jong talent halen of houden;
  - CA omlaag en PA − CA omhoog → speeltijd van de talenten en de training nalopen;
  - trainingscategorie onder 5 sterren → coach werven met het bijbehorende attribuut;
  - ongelukkige spelers of spelers zonder band met de manager → bij naam;
  - goede staf met aflopend contract → verlengen.

## Resultaten carrière "Autonoom test" (gemeten 21 okt)

| Niveau (0-100) | jul 2026 (AutoFM4, Richard) | dec 2026 (bot) | mrt 2027 (bot) |
|---|---|---|---|
| prestatie (halfjaar ervoor) | 80 | 83 | 95 (dec → mrt: 17/17 gewonnen) |
| ontwikkeling | 55 | 56 | 59 |
| toekomst | 73 | 72 | 72 |
| tevredenheid | — | 72 | 84 |
| financiën | — | 70 | 67 |
| club | — | 40 | 41 |
| **totaal** | 69 (dekking 70%) | **67** | **72** |

In juli is alleen de save gemeten (dekking 70%). Over de gedeelde categorieën ging het totaal van 69 naar 70.

| Punt | dec 2026 | mrt 2027 |
|---|---|---|
| CA beste 15 | 162,0 | 162,7 |
| CA beste 10 Nederlanders | 165,5 | 166,4 |
| CA × contractjaren | 423 | 456 |
| PA − CA | 32,5 | 31,1 |
| stafkwaliteit | 10,2 | 10,7 |
| zeer close met manager | 14 | 16 |
| ongelukkig | 3 | 2 |
| loonruimte (€K p/w) | 110 | 100 |
| transferruimte (€M) | 40,1 | 40,1 |
| trainingssterren gemiddeld | 3,28 | 3,39 |
| faciliteiten | 74 | 74 |
| stadion | 25.723 | 25.723 |

Duidelijkste zwaktes zijn club (41) en ontwikkeling (59).
- **Training:** geen enkele categorie op 5 sterren. Att Tech heeft 1,5★, Def Tact 2,5★, Glk en SPC 3★.
- **Staf:** 9 van de 18 coachplekken en 10 van de 15 recruitmentplekken zijn vacant.
- **Stadion:** De Meer heeft maar 25.723 plaatsen (bestuursverzoek "Expand Stadium" loopt).
- **Rechtsback:** de zwakste positie (Reiziger, 154).
- **Toekomst:** de PA van de beste 30 staat stil.

## Aanpassingen na de vergelijking Richard–bot (26 okt)

Richard deed in vier weken veel dat de benchmark nauwelijks zag: Nedvěd kopen, 8 stafleden aannemen, en de
selectie opschonen van 100 naar 73 spelers. Na overleg zijn deze punten toegevoegd of aangepast:

| Punt | Wat | Bron | Schaal |
|---|---|---|---|
| basis-11 | gem. CA van de beste elf in Richards 4-2-3-1 (per slot de beste natuurlijke speler) | save | 150 → 185 |
| diepte | gem. CA van de tweede elf (zelfde slots, zonder de basis-11) | save | 120 → 170 |
| selectiebalans | aantal overtollige spelers: ≥ 18 jaar en noch in de beste 30 op CA, noch in de beste 30 op PA (lager = beter, categorie management) | save | 40 → 5 |
| stafbezetting | bezette plekken / beschikbare plekken voor coaches, recruitment en medisch (categorie club) | FM: Club › Staff › Staff | 40% → 100% |
| stafkwaliteit | alleen als alle vijf weergaven van de stafllijst gelezen zijn; de weergavekeuze is gerepareerd | FM | |

Niet aangepast, bewust: oefenduels tellen mee bij prestatie, aanwinsten zijn een telling, en vergelijkingen
hoeven niet op dezelfde speldatum.

**27 okt:**
- Prestatie scoort alleen nog op **simulaties per wedstrijd tot winst of gelijk** (pogingen_pw, 2,0 → 0 en
  1,0 → 100). Zo hangt de score niet af van het aantal gespeelde wedstrijden. Bron: het archief van de bot; voor
  een zelf gespeelde save komt het uit de uitslagen (winst of gelijk = 1, een geaccepteerde nederlaag = 2).
  Winstpercentage, doelsaldo en "opnieuw gespeeld" blijven zichtbaar maar tellen niet mee.
- Toekomst: **PA-verandering** van de beste 30 en van de beste 20 Nederlanders ten opzichte van de vorige meting
  (−2 → 0, +3 → 100).

## Strenger en met een plan (22 okt)

Richard: "ik verwacht iedere keer een verhoging; de benchmark is te positief als er alleen op CA en prestatie
stappen worden gezet". Daarom zijn er drie aanpassingen.

**1. Categorie management (15%).** De weging is nu prestatie 15, ontwikkeling 25, toekomst 15,
tevredenheid 15, financiën 5, club 10 en management 15. Management bestaat uit drie metrieken:

| Metriek | Wat het meet | Schaal |
|---|---|---|
| meerwaarde | gem. CA beste 15 min de verwachte CA bij alleen natuurlijke groei | −2 → 0, +4 → 100 |
| aanwinsten | nieuwe spelers met CA ≥ nr. 15 of PA ≥ gem. beste 30 van de vorige meting | 0 → 0, 3 → 100 |
| plan_gehaald | % van de doelen uit het vorige plan dat gehaald is | 0 → 100 |

**Natuurlijke groei** is geijkt op Ajax van juli tot december 2026 (68 spelers, 155 dagen). De groei is een deel
van het gat tussen PA en CA:

| Leeftijd | Deel van het gat (per 155 dagen) |
|---|---|
| ≤ 17 | 19,5% |
| 18-19 | 7,4% |
| 20-21 | 6,8% |
| 22-24 | 7,9% |
| 25-28 | 2,4% |
| 29+ | vaste daling van 1,5 CA |

**2. Plan na elke benchmark** (`autofm/mod/plan.py`). Bij elke meting maakt de bot doelen met concrete getallen
voor de volgende meting. Elk doel vraagt meer dan natuurlijke groei, bijvoorbeeld:
- ≥ 2 kwaliteitsaanwinsten;
- meerwaarde ≥ +1;
- zwakste posities +3 CA;
- PA beste 30 +1;
- één Model Citizen erbij;
- trainingssterren +0,3;
- stafkwaliteit +0,5;
- zeer close +2;
- één ongelukkige speler minder.

Per doel staan de acties en de routine die ze uitvoert. Het plan wordt op vier plekken bewaard:
- `data/benchmark/plan-<datum>.md`;
- de tabel `plannen` in het archief;
- de pagina (Archief › Benchmark, inclusief "vorig plan: x% gehaald");
- `data/benchmark/acties.json` (die lezen werving, praise en staf).

De regie maakt het plan na de meting direct na het laden; in de chat geef ik het terug.

**3. Toetsing.** De volgende meting toetst het vorige plan (✅/❌ per doel). Dat percentage telt mee in
management.

**Eerste meting met de nieuwe regels** (alleen save; dec 2026 → 15 feb 2027, tak "Autonoom 2027"):
- ontwikkeling 57 → 61;
- maar meerwaarde +0,3 en 0 aanwinsten, dus management 19;
- totaal 59 (dekking 70%).

Dat klopt met wat Richard zag: geen transfers in januari. De oorzaak was dat het geheugen van de routines uit
de oude tak kandidaten en biedingen blokkeerde. Dit is opgelost met `autofm/mod/tijdlijn.py`: bij elke sessie
vervalt alles met een datum na de speldatum.

## Actieplan om de scores te verhogen (21 okt)

De benchmark schrijft bij elke meting met FM-punten `data/benchmark/acties.json`; de routines lezen dat.

| # | Score | Actie | Routine | Stand |
|---|---|---|---|---|
| 1 | club: training (0/9 op 5★, gem. 3,4) | assistent laat de coaches verdelen (Coach Assignments) | `staf.verdelen` | ✅ gedaan: Att Tech 1,5 → 3,5★, gem. 3,39 → 3,5 |
| 2 | club + ontwikkeling: staf | maandelijks coachvacatures (5 van 11 open) vullen met clubloze coaches: minimaal "Very Good" in het attribuut van de zwakste categorie, Determination ≥ Average, geen slechte persoonlijkheid, loon ≤ €12K | `staf.staf_ronde` | ✅ gebouwd; aanbod aan Éder Aleixo (Att Outstanding) en Tonny Bruins Slot (TCo Very Good) |
| 3 | ontwikkeling: rechtsback zwakste positie (154) | werving geeft voorrang aan kandidaten die natuurlijk zijn op de zwakste/ontbrekende posities (+8 op de score) | `transfers.kandidaten` | ✅ |
| 4 | tevredenheid: 5 spelers met alleen "Acquaintance" | praise bij een trainingsrating > 7,0 (anders > 8,0) | `routines.praise` | ✅ |
| 5 | tevredenheid: Hasselbaink (wil speeltijd), Reuser | verhuur voor speeltijd (affiliate FC Volendam); reden in het profiel lezen | fase B | open |
| 6 | ontwikkeling: PA − CA 31, Model Citizens 3 | talenten zonder minuten verhuren; Model Citizens zwaarder in de werving; jeugdlichting | fase B / werving | open |
| 7 | ontwikkeling: CA × contract | verlengronde (bestaat); goede staf met aflopend contract verlengen (Talsma 2028) | `contract.verleng_ronde` + staf | staf open |
| 8 | club: stadion 25.723 | bestuursverzoek "Expand Stadium" loopt sinds juni 2026; volgen | — | wachten |
| 9 | staf, ook buiten coaches | daarna scouts, analisten, sportwetenschapper; clubgebonden coaches benaderen (compensatie) | `staf` uitbreiden | open |

## Genie Scout en de datalaag (21 okt)

- **Hoe Genie Scout werkt.** Genie Scout 26 leest **niet** de save. In de eigen tekst staat: *"FM Genie Scout reads data
  directly from memory, and no longer uses your save game files. You need to have Football Manager running."*
  Een 64-bit proxy doet `OpenProcess`/`ReadProcessMemory` op fm.exe, met vaste geheugenoffsets per FM-versie.
- **Waar de gegevens zitten.** Volgens de IL2CPP-dump zitten de spelgegevens in de native engine
  (`fm_Data/Plugins/x86_64/game_plugin.dll`). De C#-kant heeft alleen handles (`PersonReference`, `ClubReference`,
  `StadiumReference`, … met `m_index` + tabeltype) en een bindingsboom (`SI.Bindable.Bindings` / `BindingSubsystem`).
  Daarmee vraagt de UI waarden op bij de engine (`GameInteropSubsystem.OpenChannel`).
- **Onze route is beter dan geheugen lezen.** De mod draait ín FM en kan dezelfde bindingen gebruiken:
  `BindingUtils.Request(bindings, TypedValue.Create(personRef), "<eigenschap>", callback)`. Dan zijn er geen
  geheugenoffsets nodig en blijft het werken na een patch. Eigenschapsnamen in de stringtabel zijn onder meer:
  - staf: `NonPlayerCurrentAbility`, `NonPlayerPotentialAbility`, `DebugCurrentAbility`, `CoachingAttributes`,
    `WorkingWithYoungsters`;
  - spelers: `OverallHappinessLevel`, `HappinessPlayingTime`, `RelationshipWithHuman`, `DebugHappinessScore`;
  - club: `FinanceTotalsTransferBudget`, `FinanceTotalsWageBudget`, `TrainingFacilityRating`, `YouthFacilityRating`.
- **Plan (mod 0.10).** De mod moet zelf gebouwd en geïnstalleerd worden terwijl FM dicht is:
  1. `/eigenschappen`: alle property-namen dumpen (`PropertyIdentifierSet.Instance`);
  2. `/data?type=person&index=…&p=…` voor de personen op het huidige scherm (de `PersonReference` haal je uit de
     binding van een stafrij of profiel);
  3. daarmee de staf-CA en numerieke attributen, de tevredenheid als getal en de relatiewaarde in de benchmark.

  Dit vervangt het woord → 1-20-schatten. Het kan ook de save-ontcijfering voor CA/PA overbodig maken voor alles
  wat in FM geladen is.

## Aanpassingen 29 okt 2026 (na vergelijking Richard ↔ bot v2)

- **Verhuurde spelers tellen mee.** Een speler met een contract bij een Ajax-team (contractblok `ff ff ff ff <u32 team>`)
  hoort bij de selectie, ook als hij elders speelt (`clubmodel.eigendom`). Hij telt mee voor PA en aanwinsten, niet
  voor de basis-11 en de tweede elf. Aanleiding: Sagnol en Gallas (teruggehuurd) vielen bij Richard weg.
- **Basis-11 als optimale verdeling** (hoogste totale CA, `scipy.optimize.linear_sum_assignment`) in plaats van slot voor
  slot: Overmars staat nu linksvoor, niet rechtsvoor met Cocu links.
- **Staf-PA** (`staf_pa`, toekomst): gemiddelde PA van coaches en assistent uit de save; schaal 140 → 0, 170 → 100.
- Uitkomst (zelfde start 30 juni en plan 2027-05-29): Richard 70, bot v1 59, bot v2 50.
