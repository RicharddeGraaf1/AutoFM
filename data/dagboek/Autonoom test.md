# Dagboek — Autonoom test

*Bijgewerkt 27-10-2026 07:28. Nieuwste maand bovenaan. Gemaakt uit het archief; uitleg bij de benchmark: docs/BENCHMARK.md.*

**Laatste benchmark (2027-08-30, Autonoom einde transferperiode): totaal 59** — prestatie 60 · ontwikkeling 63 · toekomst 75 · management 17 · tevredenheid 84 · financiën 76 · club 44

## augustus 2027

**Ajax:** 5 wedstrijden, 5W 0G 0V, doelsaldo +18

**Notities**
- 2027-08-30 · transfers: Einde transferperiode (save "Autonoom einde transferperiode"). Benchmark 59 (dekking 100%). Alleen Zambrotta (€1,4M, doorverhuurd aan Como) en Juninho (clubloos) kwamen binnen. Oorzaak: bij de laatste bevestiging van een transfer ("Confirmation – Offer made") klikte het taalmodel Cancel; zo sneuvelden Gallas (€5,5M), Riquelme (€15,25M), Bejarano (€0,75M) en de huurdeals van Lieder en Boldewijn. Nu een vaste regel: inkomend altijd bevestigen, uitgaand alleen bij verhuurlijst of verkoopbelofte. Samuel en Pirlo kwamen ook niet; reden nog onbekend.
- 2027-08-30 · taalmodel: Taalmodel van transferschermen gehaald. In het log stonden 18× Cancel op "Offer made" (eigen aankopen en huurdeals), plus Walk Away, Withdraw, Delay Transfer en Exit Talks. Nu: (1) vaste regels voor de laatste bevestiging (inkomend altijd bevestigen) en voor terughuurverzoeken (afwijzen: aanwinsten komen naar Ajax); (2) op transfer- en contractschermen krijgt het model geen afbrekende knoppen meer (Cancel, Reject, Withdraw, Walk Away, Exit Talks, Delay, Decline); (3) instructies: inkomende transfers gaan niet over onze kernspelers.
- 2027-08-30 · vergelijking: Vergelijking transferperiode vanaf 30 juni. Richard (28 juli, 3 wedstrijden): totaal 57, zonder prestatie 65. Bot (30 aug, 10 wedstrijden): totaal 61, zonder prestatie 61. Richard voor: Nedvěd gekocht (aanwinst, PA 184), CA×contract 534 vs 498, 0 ongelukkig, langere stafcontracten. Bot voor: prestatie (meer duels gespeeld), transferruimte. Details: data/benchmark/vergelijking-richard-bot.json.
- 2027-08-30 · vergelijking: Benchmark aangepast (Richard 26 okt): basis-11, diepte, selectiebalans (overtollig), stafbezetting; stafscore alleen met alle vijf weergaven. Nieuwe vergelijking: Richard 56, bot 59. Richard is beter op ontwikkeling (62-60), toekomst (76-75), tevredenheid (91-80), club (41-38) en management (40-29); de bot op prestatie (60-14, Richard 3 oefenduels) en financiën (76-72). Zonder prestatie: 64 tegen 59.
- 2027-08-30 · vergelijking: Benchmark aangepast (Richard 27 okt). Prestatie telt nu alleen het aantal simulaties per wedstrijd tot winst of gelijk; winstpercentage en doelsaldo staan er nog wel bij. Toekomst kreeg PA-verandering erbij (beste 30 en beste 20 Nederlanders, t.o.v. de vorige meting). Vergelijking: Richard 67, bot 58. Richard 1,0 simulatie per wedstrijd tegen 1,3 voor de bot; PA beste 30 +1,0 tegen 0.
- 2027-08-30 · leerpunten: Leerpunten uit de vergelijking met Richard (transferperiode vanaf 30 juni). (1) Richard kocht één speler die meteen in de basis staat (Nedvěd, 23 jr, CA 153/PA 184, op de zwakste plek van de basis: LV, Cocu 150). De bot zocht goedkope talenten voor de 'zwakste posities' volgens de beste speler per positie (RB, CV), terwijl de echte gaten in de basis LB (Bogarde 144) en LV (Cocu 150) zijn; €31M bleef liggen. (2) Richard dunde de selectie uit van 100 naar 73 (oudere reserves weg, jonge talenten verhuurd). De bot wees ruim 60 biedingen af, ook op overtollige spelers (Witzenhausen 8×) en op de enige ongelukkige speler (Hasselbaink, Devastated). (3) Richard nam 8 goedkope stafleden aan (€290–1.900 p/w, contract tot 2032), vooral jeugdtrainers (Yng Outstanding/Very Good), plus een Chief Scout en Recruitment Analyst, en verlengde Talsma tot 2032. De bot zocht alleen coaches met Very Good+ in een zwakke trainingscategorie en nam er in deze periode geen aan; Chief Scout en Recruitment Analyst bleven vacant. (4) Richard heeft geen spelers met een aflopend contract meer (Finidi George geregeld, Wijnhard weg); de bot gaf Nesta (PA 186) en Kanu maar 3 jaar.
- 2027-08-30 · aanpassing: Aangepast na Richards reactie op de leerpunten (27 okt). Staf: PA en Professionalism nu uit de save (stafrecord vóór het persoonsrecord; staf-CA correleert 0,82 met de attributen), eisen PA ≥ 160, Professionalism ≥ 13 en Determination ≥ Good; hoogste PA eerst; ook jeugdtrainers (Yng); attribuut minimaal Good; tot 3 aanbiedingen per ronde, contract zo lang mogelijk. Kopen: tot 6 biedingen per transferperiode en tot 4 wervingssuccessen per ronde in het raam; spelers die natuurlijk zijn op een van de twee zwakste plekken van de basis-11 en minstens 3 CA beter (PA ≥ 175, ≤ 27 jaar) gaan voor (+15). Verkopen: Nederlanders nooit; buitenlanders bij een bod ≥ 1,5× de marktwaarde (≥ 2,5× bij PA ≥ 180 en ≤ 23 jaar). Contracten: jonge spelers (≤ 25) met PA ≥ 175 en eigen aankopen 5 jaar; kort de zaakwaarnemer de looptijd in, dan nog één keer de maximale looptijd voorstellen. Nog te doen: onderhandelen met opslaan en opnieuw laden (eerst het tegenbodscherm ijken).

**Transfers**
- 2027-08-01 · Gianluca Zambrotta: bod uitgebracht (eisen club): €1.1M nu, €1.4M totaal (doorverkoop uitgesloten) — *19 jr, PA 178, Professionalism 15, Resolute*
- 2027-08-01 · Uğur Uzun: bod uitgebracht (eisen club): €0.7M nu, €1.0M totaal (doorverkoop uitgesloten) — *17 jr, PA 178, Professionalism 14, Driven*
- 2027-08-08 · Kayne Lieder: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*
- 2027-08-15 · Kayne Lieder: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*
- 2027-08-22 · Kayne Lieder: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*
- 2027-08-26 · Kayne Lieder: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*
- 2027-08-26 · Luciano Boldewijn: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*
- 2027-08-30 · Kayne Lieder: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*

**Contracten**
- 2027-08-01 · Nwankwo Kanu: akkoord na 2 ronde(s): ; 3 years (Aug 2027 - Jun 2030) €16.250 p/w — *CA 150 / PA 176, contract tot 2029-06-30*
- 2027-08-01 · Ronald de Boer: akkoord na 2 ronde(s): ; 4 years (Aug 2027 - Jun 2031) €22.500 p/w — *CA 164 / PA 173, contract tot 2029-06-30*
- 2027-08-01 · Andy van der Meyde: akkoord na 2 ronde(s): ; 3 years (Aug 2027 - Jun 2030) €1.500 p/w — *CA 123 / PA 169, contract tot 2029-06-30*
- 2027-08-01 · Gianluca Zambrotta: akkoord na 2 ronde(s): 

*Biedingen op eigen spelers afgewezen (38×): Alessandro Nesta, Bert Zwaagstra, Ellery Koopman, Ezra Huiberts, Fabio Jung, Hassan El Hannach, Jan-Arie Raspoort, Jimmy Floyd Hasselbaink, Loek Zwaagstra, Martijn Reuser, Matei Cracea, Mendel Witzenhausen, Mikey Larkin, Nikki Notenboom, Nordin Wooter, Sander Westerveld, Stefan Szczepaniak, Tyrese Nieuwendaal, Yves Comte.*

*Praise: 3× (Clarence Seedorf, Frank de Boer, Marc Overmars).*

### Benchmark 2027-08-30 (Autonoom einde transferperiode)

Totaal **59** (dekking 100%): prestatie 60 · ontwikkeling 63 · toekomst 75 · management 17 · tevredenheid 84 · financiën 76 · club 44
t.o.v. 2027-06-30: 72 → 59; vooruitgang: 15% van de punten beter.

- ⬇️ gewonnen wedstrijden (per wedstrijd 0.89 → 0.70): 25 → 7
- ⬇️ winstpercentage: 89.3 → 70.0
- ⬆️ doelsaldo (per wedstrijd 2.18 → 2.40): 61 → 24
- ⬇️ keer opnieuw gespeeld (savescum) (per wedstrijd 0.18 → 0.30): 5 → 3
- ⬆️ gem. CA × contractjaren (beste 25, max 5 jaar): 457.8 → 498.1

Leerpunten:
- Prestaties omlaag: rotatie minder ver laten gaan in competitieduels tegen sterke tegenstanders en de opstelling vóór topduels controleren.
- Vaker opnieuw gespeeld: kijken bij welke tegenstanders/competities het misging (archief).
- Zwakste positie: rechtsback (Michael Reiziger 157) → werving richt zich hier eerst op.
- Contracten: Finidi George (CA 159, tot None), Clyde Wijnhard (CA 138, tot 2028-06-30) → verlengronde eerder/vaker.
- Training niet op 5 sterren: Glk 3★ (coach met hoge GK), SPC 3★ (coach met hoge Set), Def Tact 3.5★ (coach met hoge TCo), Def Tech 3.5★ (coach met hoge Def) → stafwerving hierop richten.
- Ongelukkig: Jimmy Floyd Hasselbaink (Devastated) → oorzaak in het profiel (Happiness) aanpakken.
- Geen goede band met de manager: Jaap Stam (Acquaintance), Juninho Paulista (Acquaintance).
- Goede staf met aflopend contract: Jordi Talsma (Coach, tot 2028-6-30) → verlengen.

Vorig plan (2027-07-31): **14% gehaald** — beste rechtsback (CA) ❌, beste centrale verdediger (CA) ❌, gem. PA beste 30 ❌, gem. PA beste 20 Nederlanders ❌, Model Citizens ❌, CA × contractjaren (beste 25) ✅, winstpercentage ❌

**Plan tot de volgende meting** (doel totaal ≥ 62):

- beste rechtsback (CA): 157 → >= 160
- beste centrale verdediger (CA): 168 → >= 171
- kwaliteitsaanwinsten in de periode: 0 → >= 2
- CA beste 15 boven natuurlijke groei: 0.2 → >= 1.0
- gem. PA beste 30: 172.7 → >= 173.7
- gem. PA beste 20 Nederlanders: 174.7 → >= 175.7
- Model Citizens: 4 → >= 5
- CA × contractjaren (beste 25): 498.1 → >= 498.1
- gem. trainingssterren: 3.83 → >= 4.1
- stafkwaliteit (1-20): 11.1 → >= 11.6
- spelers zeer close met de manager: 19 → >= 21
- ongelukkige spelers: 1 → <= 0
- winstpercentage: 70.0 → >= 70.0

Acties:
1. Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de transferperiode; doel: aanwinsten met CA ≥ 148 of PA ≥ 173
2. rechtsback: speler werven die natuurlijk is op DR/WBR met CA ≥ 162 (nu Michael Reiziger, 157)
3. centrale verdediger: speler werven die natuurlijk is op DC met CA ≥ 173 (nu Frank Rijkaard, 168)
4. Talenten ≤ 21 jaar met PA ≥ 173 halen of houden; youth intake: PA > 110 en Model Citizens tekenen
5. Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge Professionalism
6. Verlengronde: Clyde Wijnhard (CA 138, tot 2028-06-30)
7. Stafronde: coaches 'Very Good'+ in Att, Def, Fit, GK, Pos, Set, TCo; daarna de assistent laten verdelen
8. Praise vanaf trainingsrating 7,0 voor: Jaap Stam, Juninho Paulista
9. Ongelukkige spelers: Jimmy Floyd Hasselbaink → reden lezen; speeltijd → rotatie of verhuur; anders verkopen
10. Rotatie zoals nu; topduels en interlands beste elf

## juli 2027

**Ajax:** 5 wedstrijden, 2W 3G 0V, doelsaldo +6; 3× opnieuw gespeeld

**Transfers**
- 2027-07-01 · Giovanni van Bronckhorst: te duur: club vraagt €159.0M nu / €159.0M totaal — *Nederlands talent: 21 jr, PA 175, Resolute*
- 2027-07-01 · Boudewijn Zenden: te duur: club vraagt €45.4M nu / €85.6M totaal — *Nederlands talent: 19 jr, PA 169, Resolute*
- 2027-07-03 · Kayne Lieder: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*
- 2027-07-10 · Sanyika Meinardi: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*
- 2027-07-25 · Kayne Lieder: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*

**Contracten**
- 2027-07-01 · Alessandro Nesta: akkoord na 2 ronde(s): ; 3 years (Jul 2027 - Jun 2030) €15.250 p/w — *CA 138 / PA 186, contract tot 2029-06-30*
- 2027-07-01 · Jari Litmanen: akkoord na 2 ronde(s): ; 5 years (Jul 2027 - Jun 2032) €29.000 p/w — *CA 179 / PA 180, contract tot 2029-06-30*
- 2027-07-01 · Sami Hyypiä: akkoord na 2 ronde(s): ; 5 years (Jul 2027 - Jun 2032) €16.000 p/w — *CA 147 / PA 178, contract tot 2029-06-30*

*Biedingen op eigen spelers afgewezen (16×): Alessandro Nesta, Ezra Huiberts, Fabio Jung, Fred Grim, Ibnu Triyono, Ilias Idrissi, Jaap Stam, Kevin Schuurman, Mendel Witzenhausen, Mikey Larkin, Sander Westerveld.*

*Praise: 3× (Frank Rijkaard, Martijn Reuser, Patrick Kluivert).*

### Benchmark 2027-07-31 (Autonoom einde transferperiode)

Totaal **61** (dekking 70%): prestatie 64 · ontwikkeling 66 · toekomst 75 · management 35
t.o.v. 2027-02-28: 59 → 61; vooruitgang: 50% van de punten beter.

- ⬇️ gewonnen wedstrijden (per wedstrijd 0.88 → 0.79): 30 → 22
- ⬇️ winstpercentage: 88.2 → 78.6
- ⬇️ doelsaldo (per wedstrijd 2.97 → 1.89): 101 → 53
- ⬇️ keer opnieuw gespeeld (savescum) (per wedstrijd 0.15 → 0.25): 5 → 7
- ⬆️ gem. CA van de beste speler per positie: 173.0 → 173.8
- ⬆️ gem. CA beste 15: 162.5 → 164.7
- ⬆️ gem. CA beste 10 Nederlanders: 166.1 → 167.5
- ⬆️ gem. CA × contractjaren (beste 25, max 5 jaar): 466.3 → 490.3
- ⬆️ gem. PA − CA (beste 30 op PA): 31.8 → 29.6
- ⬆️ Model Citizens in de club: 3 → 4
- ⬆️ gem. PA beste 30: 171.1 → 172.7

Leerpunten:
- Prestaties omlaag: rotatie minder ver laten gaan in competitieduels tegen sterke tegenstanders en de opstelling vóór topduels controleren.
- Vaker opnieuw gespeeld: kijken bij welke tegenstanders/competities het misging (archief).
- Zwakste positie: rechtsback (Michael Reiziger 156) → werving richt zich hier eerst op.
- Contracten: Finidi George (CA 159, tot None), Clyde Wijnhard (CA 138, tot 2028-06-30) → verlengronde eerder/vaker.

Vorig plan (2027-06-30): **14% gehaald** — beste rechtsback (CA) ❌, beste centrale verdediger (CA) ❌, gem. PA beste 30 ❌, gem. PA beste 20 Nederlanders ❌, Model Citizens ❌, CA × contractjaren (beste 25) ✅, winstpercentage ❌

**Plan tot de volgende meting** (doel totaal ≥ 64):

- beste rechtsback (CA): 156 → >= 159
- beste centrale verdediger (CA): 168 → >= 171
- kwaliteitsaanwinsten in de periode: 1 → >= 2
- CA beste 15 boven natuurlijke groei: 1.5 → >= 1.0
- gem. PA beste 30: 172.7 → >= 173.7
- gem. PA beste 20 Nederlanders: 174.7 → >= 175.7
- Model Citizens: 4 → >= 5
- CA × contractjaren (beste 25): 490.3 → >= 490.3
- winstpercentage: 78.6 → >= 78.6

Acties:
1. Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de transferperiode; doel: aanwinsten met CA ≥ 147 of PA ≥ 173
2. rechtsback: speler werven die natuurlijk is op DR/WBR met CA ≥ 161 (nu Michael Reiziger, 156)
3. centrale verdediger: speler werven die natuurlijk is op DC met CA ≥ 173 (nu Frank Rijkaard, 168)
4. Talenten ≤ 21 jaar met PA ≥ 173 halen of houden; youth intake: PA > 110 en Model Citizens tekenen
5. Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge Professionalism
6. Verlengronde: Clyde Wijnhard (CA 138, tot 2028-06-30)
7. Stafronde: coaches 'Very Good'+ in -; daarna de assistent laten verdelen
8. Rotatie zoals nu; topduels en interlands beste elf

## juni 2027

**Nederland:** 2 wedstrijden, 0W 2G 0V, doelsaldo +0; 1× opnieuw gespeeld

**Notities**
- 2027-06-08 · aanvoerder: Danny Blind vertrok; het model kwam niet uit de aanvoerderskeuze. Frank de Boer (Leadership 20, 26 jaar) is aanvoerder, Frank Rijkaard (33) vice. Vaste routine: de door FM meest geschikte speler uit het menu van de assistent.
- 2027-06-08 · beloften: Er stonden 4 beloften open: Boldewijn, Meinardi, Benyamin en Lieder (jeugdlichting) kregen bij hun contract "Find a suitable loan move". Dat ging via het scherm Finalise Promises, dat de routines automatisch accepteerden. Nakomen: alle vier op Available for loan; biedingen voor hen worden geaccepteerd. Het beloftescherm wordt voortaan vastgelegd (logs/beloften_scherm.jsonl) om het beloftevrij te maken; huurbeloften worden altijd direct ingepland.

**Transfers**
- 2027-06-01 · Juninho Paulista: contract aangeboden (akkoord na 2 ronde(s): ): 5 years (Jun 2027 - Jun 2032) €10.750 p/w — *23 jr, PA 174, Professionalism 18, Model Citizen*
- 2027-06-18 · Kayne Lieder: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*
- 2027-06-25 · Kayne Lieder: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*
- 2027-06-25 · Luciano Boldewijn: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*

*Biedingen op eigen spelers afgewezen (3×): Alessandro Nesta, Fred Grim.*

### Benchmark 2027-06-30 (Autonoom 2027 - 1 juli 2027)

Totaal **72** (dekking 55%): prestatie 80 · ontwikkeling 65 · toekomst 75

Vorig plan (2027-06-13): **29% gehaald** — beste rechtsback (CA) ❌, beste centrale verdediger (CA) ❌, gem. PA beste 30 ❌, gem. PA beste 20 Nederlanders ❌, Model Citizens ❌, CA × contractjaren (beste 25) ✅, winstpercentage ✅

**Plan tot de volgende meting** (doel totaal ≥ 66):

- beste rechtsback (CA): 156 → >= 159
- beste centrale verdediger (CA): 168 → >= 171
- kwaliteitsaanwinsten in de periode: 0 → >= 2
- gem. PA beste 30: 172.7 → >= 173.7
- gem. PA beste 20 Nederlanders: 174.7 → >= 175.7
- Model Citizens: 4 → >= 5
- CA × contractjaren (beste 25): 457.8 → >= 457.8
- winstpercentage: 89.3 → >= 85

Acties:
1. Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de transferperiode; doel: aanwinsten met CA ≥ 147 of PA ≥ 173
2. rechtsback: speler werven die natuurlijk is op DR/WBR met CA ≥ 161 (nu Michael Reiziger, 156)
3. centrale verdediger: speler werven die natuurlijk is op DC met CA ≥ 173 (nu Frank Rijkaard, 168)
4. Talenten ≤ 21 jaar met PA ≥ 173 halen of houden; youth intake: PA > 110 en Model Citizens tekenen
5. Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge Professionalism
6. Verlengronde: Clyde Wijnhard (CA 138, tot 2028-06-30)
7. Stafronde: coaches 'Very Good'+ in -; daarna de assistent laten verdelen
8. Rotatie zoals nu; topduels en interlands beste elf

### Benchmark 2027-06-13 (Autonoom 2027)

Totaal **66** (dekking 70%): prestatie 86 · ontwikkeling 64 · toekomst 74 · management 43
t.o.v. 2026-12-23: 63 → 66; vooruitgang: 69% van de punten beter.

- ⬆️ gewonnen wedstrijden (per wedstrijd 0.85 → 0.90): 28 → 28
- ⬆️ winstpercentage: 84.8 → 90.3
- ⬇️ doelsaldo (per wedstrijd 2.94 → 2.42): 97 → 75
- ⬆️ gem. CA van de beste speler per positie: 172.8 → 173.6
- ⬆️ gem. CA beste 15: 162.0 → 164.5
- ⬆️ gem. CA beste 10 Nederlanders: 165.5 → 167.2
- ⬆️ gem. CA × contractjaren (beste 25, max 5 jaar): 417.2 → 453.5
- ⬆️ gem. PA − CA (beste 30 op PA): 32.5 → 30.3
- ⬆️ Model Citizens in de club: 2 → 4
- ⬆️ gem. PA beste 30: 171.1 → 172.5

Leerpunten:
- Prestaties omlaag: rotatie minder ver laten gaan in competitieduels tegen sterke tegenstanders en de opstelling vóór topduels controleren.
- Zwakste positie: rechtsback (Michael Reiziger 156) → werving richt zich hier eerst op.
- Contracten: Finidi George (CA 159, tot 2027-06-30), Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30) → verlengronde eerder/vaker.

Vorig plan (2027-05-30): **43% gehaald** — beste rechtsback (CA) ❌, beste centrale verdediger (CA) ❌, gem. PA beste 30 ❌, gem. PA beste 20 Nederlanders ❌, Model Citizens ✅, CA × contractjaren (beste 25) ✅, winstpercentage ✅

**Plan tot de volgende meting** (doel totaal ≥ 69):

- beste rechtsback (CA): 156 → >= 159
- beste centrale verdediger (CA): 168 → >= 171
- kwaliteitsaanwinsten in de periode: 0 → >= 2
- gem. PA beste 30: 172.5 → >= 173.5
- gem. PA beste 20 Nederlanders: 174.7 → >= 175.7
- Model Citizens: 4 → >= 5
- CA × contractjaren (beste 25): 453.5 → >= 453.5
- winstpercentage: 90.3 → >= 85

Acties:
1. Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de transferperiode; doel: aanwinsten met CA ≥ 147 of PA ≥ 173
2. rechtsback: speler werven die natuurlijk is op DR/WBR met CA ≥ 161 (nu Michael Reiziger, 156)
3. centrale verdediger: speler werven die natuurlijk is op DC met CA ≥ 173 (nu Frank Rijkaard, 168)
4. Talenten ≤ 21 jaar met PA ≥ 173 halen of houden; youth intake: PA > 110 en Model Citizens tekenen
5. Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge Professionalism
6. Verlengronde: Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30)
7. Stafronde: coaches 'Very Good'+ in -; daarna de assistent laten verdelen
8. Rotatie zoals nu; topduels en interlands beste elf

## mei 2027

**Ajax:** 3 wedstrijden, 3W 0G 0V, doelsaldo +5

**Notities**
- 2027-05-01 · werving: Gallas (18, PA 176) en Trezeguet (18, PA 180) via de eisen van hun club: beide biedingen geaccepteerd. Gallas: contract rond (€5.750 p/w, 3 jaar). Trezeguet: contractonderhandeling liep vast, deal vervallen; wordt opnieuw geprobeerd.
- 2027-05-29 · doorverkoop: Richard: doorverkoopclausules altijd vóór de onderhandeling "Remove & Exclude" (liever €1-2M meer betalen). Ingebouwd: beide clausules (Percentage Of (Profit From) Next Sale) worden uitgesloten vóór "Suggest Terms". Eerste bod zo: Riquelme (17, PA 182, Model Citizen) €8M + €7,25M termijnen, zonder doorverkoop. Ook bod op Bejarano (16, PA 186) €0,75M.
- 2027-05-31 · seizoen: Ajax sloot het seizoen 2026/27 ongeslagen af. De eindseizoens-teambijeenkomst liet het model 30 stappen hangen; nu een vaste routine zonder beloften of doelen: onderwerp clubvisie, positieve antwoorden ("pleased with the progress … style of play"), afsluiten.

**Transfers**
- 2027-05-01 · William Gallas: bod uitgebracht (eisen club): €2.9M nu, €5.5M totaal — *18 jr, PA 176, Professionalism 14, Perfectionist*
- 2027-05-01 · David Trezeguet: bod uitgebracht (eisen club): €3.0M nu, €5.5M totaal — *18 jr, PA 180, Professionalism 13, Driven*
- 2027-05-29 · Dionisio Bejarano: bod uitgebracht: €0,75M (club vroeg niets extra) — *16 jr, PA 186*
- 2027-05-29 · Juan Román Riquelme: bod uitgebracht (eisen club): €8M nu, €15,25M totaal, doorverkoop uitgesloten — *17 jr, PA 182, Model Citizen*

**Contracten**
- 2027-05-01 · : akkoord na 2 ronde(s): 
- 2027-05-01 · : geen akkoord
- 2027-05-29 · Dionisio Bejarano: akkoord na 2 ronde(s): 
- 2027-05-29 · Juan Román Riquelme: akkoord na 2 ronde(s): 

*Praise: 12× (Alessandro Nesta, Clarence Seedorf, Clyde Wijnhard, Edwin van der Sar, Finidi George, Frank Rijkaard, Fred Grim, Marc Overmars, Michael Reiziger, Nwankwo Kanu, Patrick Kluivert, Sami Hyypiä).*

### Benchmark 2027-05-30 (Autonoom 2027)

Totaal **57** (dekking 70%): prestatie 79 · ontwikkeling 60 · toekomst 74 · management 14
t.o.v. 2026-12-23: 63 → 57; vooruitgang: 69% van de punten beter.

- ⬆️ gewonnen wedstrijden (per wedstrijd 0.85 → 0.89): 28 → 31
- ⬆️ winstpercentage: 84.8 → 88.6
- ⬇️ doelsaldo (per wedstrijd 2.94 → 2.29): 97 → 80
- ⬇️ keer opnieuw gespeeld (savescum) (per wedstrijd 0.15 → 0.20): 5 → 7
- ⬆️ gem. CA van de beste speler per positie: 172.8 → 173.6
- ⬆️ gem. CA beste 15: 162.0 → 163.5
- ⬆️ gem. CA beste 10 Nederlanders: 165.5 → 167.2
- ⬆️ gem. CA × contractjaren (beste 25, max 5 jaar): 417.2 → 432.2
- ⬆️ gem. PA − CA (beste 30 op PA): 32.5 → 31.6
- ⬆️ Model Citizens in de club: 2 → 3
- ⬆️ gem. PA beste 30: 171.1 → 171.7

Leerpunten:
- Prestaties omlaag: rotatie minder ver laten gaan in competitieduels tegen sterke tegenstanders en de opstelling vóór topduels controleren.
- Vaker opnieuw gespeeld: kijken bij welke tegenstanders/competities het misging (archief).
- Zwakste positie: rechtsback (Michael Reiziger 156) → werving richt zich hier eerst op.
- Contracten: Finidi George (CA 159, tot 2027-06-30), Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30) → verlengronde eerder/vaker.

Vorig plan (2027-05-29): **14% gehaald** — beste rechtsback (CA) ❌, beste centrale verdediger (CA) ❌, gem. PA beste 30 ❌, gem. PA beste 20 Nederlanders ❌, Model Citizens ❌, CA × contractjaren (beste 25) ❌, winstpercentage ✅

**Plan tot de volgende meting** (doel totaal ≥ 60):

- beste rechtsback (CA): 156 → >= 159
- beste centrale verdediger (CA): 168 → >= 171
- kwaliteitsaanwinsten in de periode: 0 → >= 2
- gem. PA beste 30: 171.7 → >= 172.7
- gem. PA beste 20 Nederlanders: 174.7 → >= 175.7
- Model Citizens: 3 → >= 4
- CA × contractjaren (beste 25): 432.2 → >= 432.2
- winstpercentage: 88.6 → >= 85

Acties:
1. Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de transferperiode; doel: aanwinsten met CA ≥ 146 of PA ≥ 172
2. rechtsback: speler werven die natuurlijk is op DR/WBR met CA ≥ 161 (nu Michael Reiziger, 156)
3. centrale verdediger: speler werven die natuurlijk is op DC met CA ≥ 173 (nu Frank Rijkaard, 168)
4. Talenten ≤ 21 jaar met PA ≥ 172 halen of houden; youth intake: PA > 110 en Model Citizens tekenen
5. Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge Professionalism
6. Verlengronde: Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30)
7. Stafronde: coaches 'Very Good'+ in -; daarna de assistent laten verdelen
8. Rotatie zoals nu; topduels en interlands beste elf

### Benchmark 2027-05-29 (Autonoom 2027)

Totaal **56** (dekking 100%): prestatie 77 · ontwikkeling 59 · toekomst 74 · management 14 · tevredenheid 59 · financiën 66 · club 44
t.o.v. 2026-12-23: 63 → 56; vooruitgang: 43% van de punten beter.

- ⬆️ winstpercentage: 84.8 → 85.7
- ⬇️ doelsaldo (per wedstrijd 2.94 → 2.26): 97 → 79
- ⬇️ keer opnieuw gespeeld (savescum) (per wedstrijd 0.15 → 0.20): 5 → 7
- ⬆️ gem. CA van de beste speler per positie: 172.8 → 173.6
- ⬆️ gem. CA beste 15: 162.0 → 163.5
- ⬆️ gem. CA beste 10 Nederlanders: 165.5 → 167.2
- ⬆️ gem. CA × contractjaren (beste 25, max 5 jaar): 417.2 → 432.7
- ⬆️ gem. PA − CA (beste 30 op PA): 32.5 → 31.6
- ⬆️ Model Citizens in de club: 2 → 3
- ⬆️ gem. CA staf: 10.5 → 11.1
- ⬇️ gem. CA × contractjaren staf: 34.9 → 32.2
- ⬆️ gem. PA beste 30: 171.1 → 171.7
- ⬆️ spelers zeer close met de manager: 14 → 15
- ⬇️ ruimte salarisbudget (€K p/w): 100.0 → 99.0

Leerpunten:
- Prestaties omlaag: rotatie minder ver laten gaan in competitieduels tegen sterke tegenstanders en de opstelling vóór topduels controleren.
- Vaker opnieuw gespeeld: kijken bij welke tegenstanders/competities het misging (archief).
- Zwakste positie: rechtsback (Michael Reiziger 156) → werving richt zich hier eerst op.
- Contracten: Finidi George (CA 159, tot 2027-06-30), Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30) → verlengronde eerder/vaker.
- Training niet op 5 sterren: Glk 3★ (coach met hoge GK), SPC 3★ (coach met hoge Set), Def Tact 3.5★ (coach met hoge TCo), Def Tech 3.5★ (coach met hoge Def) → stafwerving hierop richten.
- Ongelukkig: Jimmy Floyd Hasselbaink (Devastated), Martijn Reuser (Slightly Unhappy), Kiki Musampa (Slightly Unhappy) → oorzaak in het profiel (Happiness) aanpakken.
- Geen goede band met de manager: Jaap Stam (Own Player), Clyde Wijnhard (Acquaintance), Danny Blind (Acquaintance).
- Goede staf met aflopend contract: Jordi Talsma (Coach, tot 2028-6-30) → verlengen.

Vorig plan (2027-03-29): **14% gehaald** — beste rechtsback (CA) ❌, beste centrale verdediger (CA) ❌, gem. PA beste 30 ❌, gem. PA beste 20 Nederlanders ❌, Model Citizens ❌, CA × contractjaren (beste 25) ❌, winstpercentage ✅

**Plan tot de volgende meting** (doel totaal ≥ 59):

- beste rechtsback (CA): 156 → >= 159
- beste centrale verdediger (CA): 168 → >= 171
- kwaliteitsaanwinsten in de periode: 0 → >= 2
- gem. PA beste 30: 171.7 → >= 172.7
- gem. PA beste 20 Nederlanders: 174.7 → >= 175.7
- Model Citizens: 3 → >= 4
- CA × contractjaren (beste 25): 432.7 → >= 432.7
- gem. trainingssterren: 3.78 → >= 4.1
- stafkwaliteit (1-20): 11.1 → >= 11.6
- spelers zeer close met de manager: 15 → >= 17
- ongelukkige spelers: 3 → <= 2
- winstpercentage: 85.7 → >= 85

Acties:
1. Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de transferperiode; doel: aanwinsten met CA ≥ 146 of PA ≥ 172
2. rechtsback: speler werven die natuurlijk is op DR/WBR met CA ≥ 161 (nu Michael Reiziger, 156)
3. centrale verdediger: speler werven die natuurlijk is op DC met CA ≥ 173 (nu Frank Rijkaard, 168)
4. Talenten ≤ 21 jaar met PA ≥ 172 halen of houden; youth intake: PA > 110 en Model Citizens tekenen
5. Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge Professionalism
6. Verlengronde: Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30)
7. Stafronde: coaches 'Very Good'+ in Att, Def, Fit, GK, Pos, Set, TCo; daarna de assistent laten verdelen
8. Praise vanaf trainingsrating 7,0 voor: Jaap Stam, Clyde Wijnhard, Danny Blind
9. Ongelukkige spelers: Jimmy Floyd Hasselbaink, Martijn Reuser, Kiki Musampa → reden lezen; speeltijd → rotatie of verhuur; anders verkopen
10. Rotatie zoals nu; topduels en interlands beste elf

## april 2027

**Ajax:** 8 wedstrijden, 5W 3G 0V, doelsaldo +12; 2× opnieuw gespeeld

**Notities**
- 2027-04-01 · bieden: Biedingen gaan nu via "Suggest Terms": de verkopende club noemt zijn eisen, de bot accepteert binnen de grenzen (≤ 35% van het budget deze periode, ≤ 60% totaal). Het oude bod van FM was bij talenten de lage marktwaarde (€0,1-0,3M) en werd steeds afgewezen. Eerste bod zo: Andrea Pirlo (16, PA 186), €5,75M + termijnen (€11,1M totaal).

**Transfers**
- 2027-04-01 · Patrick Vieira: bod uitgebracht: €0.3M — *19 jr, PA 184, Professionalism 17, Perfectionist*
- 2027-04-01 · Willy Sagnol: bod uitgebracht: €0.1M — *19 jr, PA 176, Professionalism 15, Resolute*
- 2027-04-01 · Andrea Pirlo: bod uitgebracht (eisen club): €5.9M nu, €11.1M totaal (40% doorverkoop) — *16 jr, PA 186; plan: talent/PA beste 30*

*Praise: 12× (Alessandro Nesta, Clarence Seedorf, Clyde Wijnhard, Edgar Davids, Edwin van der Sar, Finidi George, Frank Rijkaard, Jari Litmanen, Patrick Kluivert, Roy Makaay, Sami Hyypiä, Sonny Silooy).*

## maart 2027

**Ajax:** 6 wedstrijden, 6W 0G 0V, doelsaldo +13; 1× opnieuw gespeeld
**Nederland:** 2 wedstrijden, 2W 0G 0V, doelsaldo +5

**Notities**
- 2027-03-02 · zoeken: Werving vond na Roberto Carlos niemand meer: het zoekvenster bleef open met de oude zoekterm en roepnamen (Raúl, Figo) werden niet gevonden. Opgelost: eerst op het invoerveld klikken, terugvallen op de eerste twee woorden van de volledige naam. Kandidaten die daardoor ten onrechte "geprobeerd" waren, zijn weer vrijgegeven.
- 2027-03-29 · crash: De datum waarop FM in de oude tak crashte (27→28 maart) is in deze tak zonder problemen voorbij. Oranje won de kwartfinale tegen Zwitserland (3-0 en 3-1).

**Transfers**
- 2027-03-04 · Gianluca Zambrotta: bod uitgebracht: €0.1M — *19 jr, PA 178, Professionalism 15, Resolute*
- 2027-03-04 · Uğur Uzun: bod uitgebracht: €0.2M — *16 jr, PA 178, Professionalism 14, Driven*

**Staf**
- 2027-03-02 · Éder Aleixo: aanbod gedaan: Assistant Manager, €2.800 p/w, 2 years (Mar 2027 - Jun 2029) (Att Outstanding; Driven, Determination Outstanding)

**Jeugdlichting**
- 2027-03-28 · Sanyika Meinardi: PA 137: contract aangeboden (akkoord na 2 ronde(s): )
- 2027-03-28 · Kayne Lieder: PA 137: contract aangeboden (akkoord na 2 ronde(s): )
- 2027-03-28 · Ricky Benyamin: PA 139: contract aangeboden (akkoord na 2 ronde(s): )
- 2027-03-28 · Luciano Boldewijn: PA 132: contract aangeboden (akkoord na 2 ronde(s): )
- 2027-03-28 · Fabio Seri: PA 62: geen aanbod (zo laten)
- 2027-03-28 · Murtadha Mohsen: PA 73: geen aanbod (zo laten)
- 2027-03-28 · Julian Bosschaart: PA 70: geen aanbod (zo laten)
- 2027-03-28 · Andy van der Meyde: PA 169: contract aangeboden (akkoord na 2 ronde(s): )
- 2027-03-28 · Finn Burger: PA 99: geen aanbod (zo laten)
- 2027-03-28 · Morris Moore: PA 88: geen aanbod (zo laten)
- 2027-03-28 · Laurens Hendrix: PA 97: geen aanbod (zo laten)
- 2027-03-28 · Ghillian Maria: PA 64: geen aanbod (zo laten)
- 2027-03-28 · Petar Bobinec: PA 93: geen aanbod (zo laten)
- 2027-03-28 · Gedion Jakoba: PA 97: geen aanbod (zo laten)
- 2027-03-28 · Slamet Kogoya: PA 67: geen aanbod (zo laten)
- 2027-03-28 · Djenairo Nibte: PA 51: geen aanbod (zo laten)
- 2027-03-28 · Fatih Güneş: PA 65: geen aanbod (zo laten)

*Praise: 1× (Fred Grim).*

### Benchmark 2027-03-29 (Autonoom 2027)

Totaal **58** (dekking 70%): prestatie 85 · ontwikkeling 60 · toekomst 74 · management 14
t.o.v. 2026-07-19: 67 → 58; vooruitgang: 75% van de punten beter.

- ⬆️ gewonnen wedstrijden (per wedstrijd 0.76 → 0.89): 22 → 31
- ⬆️ winstpercentage: 75.9 → 88.6
- ⬆️ doelsaldo (per wedstrijd 2.21 → 2.54): 64 → 89
- ⬆️ gem. CA van de beste speler per positie: 170.9 → 173.0
- ⬆️ gem. CA beste 15: 159.9 → 162.7
- ⬆️ gem. CA beste 10 Nederlanders: 163.1 → 166.2
- ⬆️ gem. CA × contractjaren (beste 25, max 5 jaar): 445.8 → 455.3
- ⬆️ gem. PA − CA (beste 30 op PA): 36.3 → 32.5
- ⬆️ Model Citizens in de club: 2 → 3

Leerpunten:
- Zwakste positie: rechtsback (Michael Reiziger 155) → werving richt zich hier eerst op.
- Contracten: Finidi George (CA 159, tot 2027-06-30), Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30) → verlengronde eerder/vaker.

Vorig plan (2027-02-28): **14% gehaald** — beste rechtsback (CA) ❌, beste centrale verdediger (CA) ❌, gem. PA beste 30 ❌, gem. PA beste 20 Nederlanders ❌, Model Citizens ❌, CA × contractjaren (beste 25) ❌, winstpercentage ✅

**Plan tot de volgende meting** (doel totaal ≥ 61):

- beste rechtsback (CA): 155 → >= 158
- beste centrale verdediger (CA): 168 → >= 171
- kwaliteitsaanwinsten in de periode: 0 → >= 2
- gem. PA beste 30: 171.7 → >= 172.7
- gem. PA beste 20 Nederlanders: 174.7 → >= 175.7
- Model Citizens: 3 → >= 4
- CA × contractjaren (beste 25): 455.3 → >= 455.3
- winstpercentage: 88.6 → >= 85

Acties:
1. Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de transferperiode; doel: aanwinsten met CA ≥ 145 of PA ≥ 172
2. rechtsback: speler werven die natuurlijk is op DR/WBR met CA ≥ 160 (nu Michael Reiziger, 155)
3. centrale verdediger: speler werven die natuurlijk is op DC met CA ≥ 173 (nu Frank Rijkaard, 168)
4. Talenten ≤ 21 jaar met PA ≥ 172 halen of houden; youth intake: PA > 110 en Model Citizens tekenen
5. Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge Professionalism
6. Verlengronde: Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30)
7. Stafronde: coaches 'Very Good'+ in -; daarna de assistent laten verdelen
8. Rotatie zoals nu; topduels en interlands beste elf

## februari 2027

**Ajax:** 5 wedstrijden, 5W 0G 0V, doelsaldo +17; 1× opnieuw gespeeld

**Notities**
- 2027-02-15 · benchmark: Benchmark strenger gemaakt op verzoek van Richard: categorie management (meerwaarde boven natuurlijke groei, kwaliteitsaanwinsten, gehaalde plandoelen). Na elke meting een plan met doelen en acties. In januari waren er geen transfers: het geheugen van de routines kwam nog uit de oude tak en blokkeerde kandidaten en biedingen. Opgelost (geheugen per tak).
- 2027-02-18 · werving: Walter Samuel (17, PA 179, Model Citizen) gekocht van Newell's: tegenbod van €10,25M (tot €11,75M) geaccepteerd, contract rond; Newell's huurt hem terug tot de zomer. Toptalenten als Ronaldo, Totti, Cannavaro, Henry, Shevchenko en Zanetti vielen af op salaris (€36-62K p/w; grens €25-35K).

**Transfers**
- 2027-02-15 · Walter Samuel: bod uitgebracht: €7.2M — *17 jr, PA 179, Professionalism 20, Model Citizen*
- 2027-02-15 · Juan Román Riquelme: bod uitgebracht: €0.3M — *17 jr, PA 182, Professionalism 15, Model Citizen*

**Contracten**
- 2027-02-18 · : akkoord na 2 ronde(s): 

**Staf**
- 2027-02-15 · Tonny Bruins Slot: aanbod gedaan: Assistant Manager, €8.250 p/w, 3 years (Feb 2027 - Jun 2030) (TCo Very Good; Professional, Determination Very Good)
- 2027-02-15 · Paul Hart: aanbod gedaan: Coach, €575 p/w, 2 years (Feb 2027 - Jun 2029) (Pos Very Good; Resolute, Determination Very Good)

*Praise: 12× (Clyde Wijnhard, Danny Blind, Edgar Davids, Edwin van der Sar, Finidi George, Frank de Boer, Jari Litmanen, Nwankwo Kanu, Patrick Kluivert, Ronald de Boer, Roy Makaay, Sami Hyypiä).*

### Benchmark 2027-02-28 (Autonoom 2027)

Totaal **59** (dekking 70%): prestatie 86 · ontwikkeling 61 · toekomst 72 · management 14
t.o.v. 2026-07-19: 67 → 59; vooruitgang: 75% van de punten beter.

- ⬆️ gewonnen wedstrijden (per wedstrijd 0.76 → 0.88): 22 → 30
- ⬆️ winstpercentage: 75.9 → 88.2
- ⬆️ doelsaldo (per wedstrijd 2.21 → 2.97): 64 → 101
- ⬆️ gem. CA van de beste speler per positie: 170.9 → 173.0
- ⬆️ gem. CA beste 15: 159.9 → 162.5
- ⬆️ gem. CA beste 10 Nederlanders: 163.1 → 166.1
- ⬆️ gem. CA × contractjaren (beste 25, max 5 jaar): 445.8 → 466.3
- ⬆️ gem. PA − CA (beste 30 op PA): 36.3 → 31.8
- ⬆️ Model Citizens in de club: 2 → 3

Leerpunten:
- Zwakste positie: rechtsback (Michael Reiziger 155) → werving richt zich hier eerst op.
- Contracten: Finidi George (CA 159, tot 2027-06-30), Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30) → verlengronde eerder/vaker.

Vorig plan (2027-02-15): **14% gehaald** — beste rechtsback (CA) ❌, beste centrale verdediger (CA) ❌, gem. PA beste 30 ❌, gem. PA beste 20 Nederlanders ❌, Model Citizens ❌, CA × contractjaren (beste 25) ❌, winstpercentage ✅

**Plan tot de volgende meting** (doel totaal ≥ 62):

- beste rechtsback (CA): 155 → >= 158
- beste centrale verdediger (CA): 168 → >= 171
- kwaliteitsaanwinsten in de periode: 0 → >= 2
- gem. PA beste 30: 171.1 → >= 172.1
- gem. PA beste 20 Nederlanders: 174.2 → >= 175.2
- Model Citizens: 3 → >= 4
- CA × contractjaren (beste 25): 466.3 → >= 466.3
- winstpercentage: 88.2 → >= 85

Acties:
1. Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de transferperiode; doel: aanwinsten met CA ≥ 144 of PA ≥ 171
2. rechtsback: speler werven die natuurlijk is op DR/WBR met CA ≥ 160 (nu Michael Reiziger, 155)
3. centrale verdediger: speler werven die natuurlijk is op DC met CA ≥ 173 (nu Frank Rijkaard, 168)
4. Talenten ≤ 21 jaar met PA ≥ 171 halen of houden; youth intake: PA > 110 en Model Citizens tekenen
5. Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge Professionalism
6. Verlengronde: Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30)
7. Stafronde: coaches 'Very Good'+ in -; daarna de assistent laten verdelen
8. Rotatie zoals nu; topduels en interlands beste elf

### Benchmark 2027-02-15 (Autonoom 2027)

Totaal **64** (dekking 85%): prestatie 84 · ontwikkeling 59 · toekomst 72 · tevredenheid 57 · financiën 67 · club 40
t.o.v. 2026-07-19: 67 → 64; vooruitgang: 75% van de punten beter.

- ⬆️ gewonnen wedstrijden (per wedstrijd 0.76 → 0.88): 22 → 29
- ⬆️ winstpercentage: 75.9 → 87.9
- ⬆️ doelsaldo (per wedstrijd 2.21 → 2.97): 64 → 98
- ⬆️ gem. CA van de beste speler per positie: 170.9 → 173.0
- ⬆️ gem. CA beste 15: 159.9 → 162.5
- ⬆️ gem. CA beste 10 Nederlanders: 163.1 → 166.1
- ⬆️ gem. CA × contractjaren (beste 25, max 5 jaar): 445.8 → 471.2
- ⬆️ gem. PA − CA (beste 30 op PA): 36.3 → 31.9
- ⬆️ Model Citizens in de club: 2 → 3

Leerpunten:
- Zwakste positie: rechtsback (Michael Reiziger 155) → werving richt zich hier eerst op.
- Contracten: Finidi George (CA 159, tot 2027-06-30), Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30) → verlengronde eerder/vaker.
- Training niet op 5 sterren: Glk 2.5★ (coach met hoge GK), Def Tact 3★ (coach met hoge TCo), Poss Tech 3★ (coach met hoge Pos), SPC 3★ (coach met hoge Set) → stafwerving hierop richten.
- Ongelukkig: Fred Grim (Unhappy), Jimmy Floyd Hasselbaink (Devastated), Martijn Reuser (Slightly Unhappy) → oorzaak in het profiel (Happiness) aanpakken.
- Geen goede band met de manager: Fred Grim (Acquaintance), Danny Blind (Acquaintance), Finidi George (Acquaintance), Kiki Musampa (Acquaintance), Jaap Stam (Distant), Clyde Wijnhard (Acquaintance).
- Goede staf met aflopend contract: Jordi Talsma (Coach, tot 2028-6-30) → verlengen.

**Plan tot de volgende meting** (doel totaal ≥ 67):

- beste rechtsback (CA): 155 → >= 158
- beste centrale verdediger (CA): 168 → >= 171
- kwaliteitsaanwinsten in de periode: 0 → >= 2
- gem. PA beste 30: 171.1 → >= 172.1
- gem. PA beste 20 Nederlanders: 174.2 → >= 175.2
- Model Citizens: 3 → >= 4
- CA × contractjaren (beste 25): 471.2 → >= 471.2
- gem. trainingssterren: 3.33 → >= 3.6
- stafkwaliteit (1-20): 10.7 → >= 11.2
- spelers zeer close met de manager: 14 → >= 16
- ongelukkige spelers: 3 → <= 2
- winstpercentage: 87.9 → >= 85

Acties:
1. Wervingsronde elke maand (2 kandidaten via de zaakwaarnemer) + koopronde in de transferperiode; doel: aanwinsten met CA ≥ 144 of PA ≥ 171
2. rechtsback: speler werven die natuurlijk is op DR/WBR met CA ≥ 160 (nu Michael Reiziger, 155)
3. centrale verdediger: speler werven die natuurlijk is op DC met CA ≥ 173 (nu Frank Rijkaard, 168)
4. Talenten ≤ 21 jaar met PA ≥ 171 halen of houden; youth intake: PA > 110 en Model Citizens tekenen
5. Werving: Model Citizens en Professionalism ≥ 15 zwaarder wegen; HoYD met hoge Professionalism
6. Verlengronde: Clyde Wijnhard (CA 138, tot 2028-06-30), Sonny Silooy (CA 132, tot 2027-06-30), Kiki Musampa (CA 123, tot 2028-06-30)
7. Stafronde: coaches 'Very Good'+ in Att, Def, Fit, GK, Pos, Set, TCo; daarna de assistent laten verdelen
8. Praise vanaf trainingsrating 7,0 voor: Fred Grim, Danny Blind, Finidi George, Kiki Musampa, Jaap Stam, Clyde Wijnhard
9. Ongelukkige spelers: Fred Grim, Jimmy Floyd Hasselbaink, Martijn Reuser → reden lezen; speeltijd → rotatie of verhuur; anders verkopen
10. Rotatie zoals nu; topduels en interlands beste elf

## januari 2027

**Ajax:** 6 wedstrijden, 6W 0G 0V, doelsaldo +15; 1× opnieuw gespeeld

**Notities**
- 2027-01-08 · biedingen: FM bleef staan op "Review Transfer Offer": de biedingenroutine draaide maar één keer per dag en die keer viel te vroeg. Nu maximaal twee keer per dag. Alle biedingen op eigen spelers (o.a. Notenboom, Grim, Comte) afgewezen volgens de regel.

*Biedingen op eigen spelers afgewezen (9×): Bert Zwaagstra, Fred Grim, George Boateng, Jan-Arie Raspoort, Loek Zwaagstra, Ruud Visser, Ruud van Nistelrooij, Yves Comte.*

*Praise: 2× (Danny Blind, Finidi George).*

## december 2026

**Ajax:** 7 wedstrijden, 6W 1G 0V, doelsaldo +19; 2× opnieuw gespeeld

**Notities**
- 2026-12-21 · tak: Nieuwe tak "Autonoom 2027", gestart vanaf "Autonoom januari". In de vorige tak crashte FM zelf ("Application Error") bij de overgang van 27 naar 28 maart 2027. Saves daarvan ("Autonoom 2028", "Autonoom vervolg", "Autonoom maart") niet meer gebruiken.

**Transfers**
- 2026-12-22 · William Gallas: bod uitgebracht: €0.7M — *18 jr, PA 176, Professionalism 14, Perfectionist*
- 2026-12-30 · Finidi George: geaccepteerd: verkoopbelofte — *verkooplijst/verkoopbelofte*

*Praise: 5× (Edwin van der Sar, Fred Grim, Patrick Kluivert, Roy Makaay, Sami Hyypiä).*

### Benchmark 2026-12-23 (Autonoom 2027)

Totaal **63** (dekking 100%): prestatie 84 · ontwikkeling 56 · toekomst 72 · tevredenheid 57 · financiën 67 · club 43
t.o.v. 2026-07-19: 67 → 63; vooruitgang: 58% van de punten beter.

- ⬆️ gewonnen wedstrijden (per wedstrijd 0.76 → 0.85): 22 → 28
- ⬆️ winstpercentage: 75.9 → 84.8
- ⬆️ doelsaldo (per wedstrijd 2.21 → 2.94): 64 → 97
- ⬆️ gem. CA van de beste speler per positie: 170.9 → 172.8
- ⬆️ gem. CA beste 15: 159.9 → 162.0
- ⬆️ gem. CA beste 10 Nederlanders: 163.1 → 165.5
- ⬇️ gem. CA × contractjaren (beste 25, max 5 jaar): 445.8 → 417.2
- ⬆️ gem. PA − CA (beste 30 op PA): 36.3 → 32.5

Leerpunten:
- Zwakste positie: rechtsback (Michael Reiziger 154) → werving richt zich hier eerst op.
- Contracten: Finidi George (CA 159, tot 2027-06-30), Nwankwo Kanu (CA 148, tot 2027-06-30), Sonny Silooy (CA 133, tot 2027-06-30) → verlengronde eerder/vaker.
- Training niet op 5 sterren: Glk 2.5★ (coach met hoge GK), Def Tact 3★ (coach met hoge TCo), SPC 3★ (coach met hoge Set), Att Tech 3.5★ (coach met hoge Att) → stafwerving hierop richten.
- Ongelukkig: Winston Bogarde (Devastated), Jimmy Floyd Hasselbaink (Very Unhappy), Finidi George (Slightly Unhappy) → oorzaak in het profiel (Happiness) aanpakken.
- Geen goede band met de manager: Jaap Stam (Distant), Kiki Musampa (Acquaintance), Clyde Wijnhard (Acquaintance), Danny Blind (Acquaintance), Finidi George (Acquaintance).
- Goede staf met aflopend contract: Jordi Talsma (Coach, tot 2028-6-30) → verlengen.

### Benchmark 2026-12-21 (Autonoom januari)

Totaal **68** (dekking 55%): prestatie 83 · ontwikkeling 57 · toekomst 72

## november 2026

**Ajax:** 6 wedstrijden, 4W 2G 0V, doelsaldo +17
**Nederland:** 2 wedstrijden, 2W 0G 0V, doelsaldo +3

**Contracten**
- 2026-11-24 · : akkoord na 2 ronde(s): 

*Praise: 2× (Jari Litmanen, Winston Bogarde).*

## oktober 2026

**Nederland:** 2 wedstrijden, 2W 0G 0V, doelsaldo +10
**Ajax:** 5 wedstrijden, 4W 1G 0V, doelsaldo +9; 1× opnieuw gespeeld

**Contracten**
- 2026-10-17 · Patrick Kluivert: 5 jaar tot 2031, €10,5K p/w (was €4,4K tot 2029) — *contractbelofte nakomen; kernspeler/talent (PA 181)*

*Praise: 9× (Alessandro Nesta, Clarence Seedorf, Edgar Davids, Edwin van der Sar, Frank de Boer, Marc Overmars, Michael Reiziger, Nwankwo Kanu, Patrick Kluivert).*

## september 2026

**Ajax:** 5 wedstrijden, 5W 0G 0V, doelsaldo +25
**Nederland:** 2 wedstrijden, 2W 0G 0V, doelsaldo +7

*Biedingen op eigen spelers afgewezen (2×): Danny Blind, Fred Grim.*

*Praise: 12× (Clarence Seedorf, Edgar Davids, Edwin van der Sar, Frank de Boer, Jari Litmanen, Jimmy Floyd Hasselbaink, Marc Overmars, Michael Reiziger, Nwankwo Kanu, Patrick Kluivert, Ronald de Boer, Sami Hyypiä).*

## augustus 2026

**Ajax:** 6 wedstrijden, 5W 1G 0V, doelsaldo +17; 2× opnieuw gespeeld

**Transfers**
- 2026-08-12 · Finidi George: bod geaccepteerd — *verkoopbelofte nakomen*

*Biedingen op eigen spelers afgewezen (12×): Anthony Tevreden, Bert Zwaagstra, Jan-Arie Raspoort, Loek Zwaagstra, Nikki Notenboom, Ruud Visser, Sonny Silooy, Tyrese Nieuwendaal, Yves Comte.*

*Praise: 7× (Clarence Seedorf, Clyde Wijnhard, Edgar Davids, Edwin van der Sar, Frank de Boer, Marc Overmars, Patrick Kluivert).*

## juli 2026

**Ajax:** 3 wedstrijden, 3W 0G 0V, doelsaldo +6

*Praise: 2× (Jari Litmanen, Nwankwo Kanu).*

### Benchmark 2026-07-19 (Richard - AjaxNL - AutoFM4)

Totaal **67** (dekking 65%): prestatie 80 · ontwikkeling 55 · toekomst 73
