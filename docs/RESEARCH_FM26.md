# RESEARCH_FM26 — webonderzoek voor de AutoFM-bot

*Onderzocht op 2026-10-20. Actuele FM26-versie: patch 26.3.x. FM-Arena test op 26.3.0, en de laatste officiële data-update was 26.3.0 van 30-03-2026 ([fmscout](https://www.fmscout.com/a-fm26-update-26.3.0.html)).*

**Hoe betrouwbaar is elke bewering? Kijk naar het label erachter:**

| Label | Betekenis |
|---|---|
| **[FM26]** | De bron gaat specifiek over FM26 en is betrouwbaar: SI/footballmanager.com, FM-Arena-tests, ervaren testers. |
| **[FM26-zwak]** | De bron noemt FM26, maar het is een commerciële of SEO-site zonder bewijs (footballgpt.co, fm26tactics.com, fmultimate.com). Sommige van die pagina's gebruiken zelfs FM24-rolnamen (Mezzala, Segundo Volante, duties) die in FM26 niet meer bestaan. Behandel dit als een hint, niet als feit. |
| **[OUD]** | De bron gaat over FM24 of eerder. **Dit kan verouderd zijn.** |
| **[eigen kennis]** | Geen bron gevonden. Dit is mijn eigen kennis en is niet geverifieerd. |

Context: Ajax in een historische database van 94/95, met de manager tegelijk als bondscoach van Nederland. Stijl: 4-2-3-1, balbezit, hoog druk zetten, jeugd ontwikkelen.

---

## Wat de bot moet doen (samenvatting, 15 punten)

1. **Tactiek.** Speel 4-2-3-1 **met 2 DM's**. Aanvallend 4-2-3-1 (3-2-5 in balbezit), verdedigend 4-4-1-1 of 4-4-2. Kies **High Press** als Line of Engagement, **Trigger Press More Often** en **Counter-Press**. Zet de verdedigingslinie **niet** op "Much Higher", maar op Standard of lager. De FM26-meta is hoge druk met een diepe lijn. Zie §1.
2. **Mentaliteit.** Thuis en tegen zwakkere teams: Positive. Tegen gelijkwaardige teams: Balanced. Tegen sterkere teams of bij een voorsprong: Cautious. Lagere mentaliteiten werken in FM26 beter dan in FM24. Zie §1.2.
3. **Selectie en scouting.** Weeg **Pace en Acceleration** het zwaarst, daarna Work Rate, Jumping Reach en Agility, en daarna Finishing, Dribbling en Concentration. Work Rate onder 6 is een harde rem. Zie §1.2.
4. **Spelersinstructies.** Geef iedereen **Tackle Harder**; dat staat in vrijwel alle toptactieken. Vleugelaanvallers krijgen Stay Wider, backs Sit Narrower en Cross From Byline. Zie §1.3.
5. **Training (team).** Gebruik ZaZ' schema "General" het hele seizoen (Physical x2, Attacking x2, Resistance), of "Growth" en "Rebalance" in een verhouding van 3:1. Zet op de dag na een wedstrijd **3x Rest** voor super-rest. Zie §2.
6. **Training (individueel).** Stel voor iedere speler een IP-rol, een OOP-rol en een additional focus in. Zet de additional focus op **Quickness**, en voor keepers op Agility of Reactions. Kies de intensiteit Automatic: Double bij volle conditie, geen veld- of gymtraining daaronder. Zie §2.
7. **Standaardsituaties.** Laad ZaZ' "Set Pieces 2.0" (FM-Arena). Lukt dat niet, gebruik dan een routine met nadruk op de eerste paal: beste kopper op Attack Near Post, één speler op de keeper, één speler buiten de 16 en twee spelers achter. Zie §3.
8. **Rotatie.** Controleer vóór elke wedstrijd in het Medical Centre de Risk Assessment en de Match Load. Wissel spelers met "heavy" match load of een hoog risico. Gebruik opgeslagen opstellingen (Quick Pick → Manage Team Line-up). Controleer Quick Pick-resultaten altijd, want er zijn bugs waarbij jeugd- of B-spelers en vermoeide spelers worden gekozen. Zie §4.
9. **Jeugd 15-17.** Laat deze spelers vooral trainen: fysieke focus, positiegroep in plaats van een specifieke rol. **Jeugd 18-21** heeft speelminuten nodig: 10-20+ invalbeurten in het eerste elftal, of een huurperiode met minimaal "Regular Starter" en een **recall clause**. Zie §6.
10. **Mentoring.** Gebruik groepjes van 1 mentor op 2-3 jongeren. De mentor heeft de persoonlijkheid Model Citizen, Model Professional, Professional of Resolute, staat hoog in de hiërarchie en speelt zelf. Het venster van 18-20 jaar heeft het meeste effect. Zie §8.
11. **Head of Youth Development.** Kies er een met hoge **Professionalism (≥17)** en een goede persoonlijkheid, en met een voorkeursformatie die bij 4-2-3-1 past. Professionalism van de HoYD is het duidelijkst gemeten effect op jeugdlichtingen. Zie §6 en §8.
12. **Staf.** Wijs elke coach aan **één** trainingscategorie toe. FM26 heeft 11 categorieën, dus streef naar 11 of meer coaches met een werklast van Light of Average. Zie §10.
13. **Tevredenheid.** Controleer wekelijks Squad → Dynamics → Happiness. Beloof nooit meer speeltijd dan je kunt waarmaken: bij aankoop van niet-basisspelers kies je "Squad Player" of "Impact Sub". Houd de aanvoerder en de leiders tevreden en zet Team Bonding en Community Outreach in het schema. Zie §9.
14. **Transfers en contracten.** Open op dag 1 Recruitment → Clauses en verzilver doorverkoop- of buy-out-clausules. Vraag de agent eerst om een inschatting voordat je een bod doet. Verleng contracten van sleutelspelers ruim vóór de grens van 12 maanden. Let op lage release clauses die agenten afdwingen. Zie §7.
15. **Naturalisatie.** Je kunt een speler niet dwingen voor een land te kiezen. Houd buitenlandse talenten **ononderbroken in Nederland**, want een verhuur naar het buitenland of een transfer zet de verblijfsklok terug. Gebruik "Ask to Represent Nation" en de National Pool met "include undeclared players". Competitieve senior-interlands voor een ander land maken een speler definitief ongeschikt. Zie §5.

---

## 1. Tactiek: de FM26-meta en een 4-2-3-1 voor Ajax

### 1.1 Cijfers uit FM-Arena-tests [FM26]

FM-Arena rekent elke test om naar een seizoen van 38 wedstrijden, dus maximaal 114 punten. De precisie is ±0,5 punt bij 10.800 wedstrijden, ±1,8 punt bij 2.700 wedstrijden en ±3,6 punt bij 1.350 wedstrijden ([Hall of Fame 26.3.0](https://fm-arena.com/table/fm26-hall-of-fame/)).

| Tactiek (patch) | Ptn/38 | DS | Opmerking | Bron |
|---|---|---|---|---|
| ZaZ – Autumn 4.5 (26.3.0) | **84,5** | +53 | Nr. 1 in de Hall of Fame, 10.800 wedstrijden | [HoF](https://fm-arena.com/table/fm26-hall-of-fame/), [thread](https://fm-arena.com/thread/19850-zaz-autumn-4-5/) |
| ZaZ – Autumn 5.21 (26.3.0) | 84,2 | +53 | 2.700 wedstrijden | [thread](https://fm-arena.com/thread/20018-zaz-autumn-5-21/) |
| ZaZ – Autumn 5.57 ST (26.3.0) | 81,7 | +43 | Zonder spits; nr. 1 in de "Plug & Play"-tabel | [P&P](https://fm-arena.com/table/fm26-the-best-plug-and-play-tactics/), [thread](https://fm-arena.com/thread/20646-zaz-autumn-5-57-st/) |
| Beste 4-2-3-1: "4231 fwxm newveggie v2" (26.3.0) | **75,9** | +36 | Rang 10 in de P&P-tabel | [thread](https://fm-arena.com/thread/17930-4231-fwxm-newveggie-v2/) |
| "HIGHWAY STAR 26.3 4231 P109" (26.3.0) | 75,9 | +37 | Rang 11 in de P&P-tabel | [P&P](https://fm-arena.com/table/fm26-the-best-plug-and-play-tactics/) |
| "4231 fwxm FallenAI 2DM v1" (26.0.6) | 78,6 | +41 | Rang ~48 op patch 26.0.6 | [tabel 26.0.6](https://fm-arena.com/table/31-patch-26-0-6/) |

**Conclusie.** De absolute top bestaat uit varianten met drie of vijf verdedigers, varianten zonder spits, en 4-2-4-achtige formaties. **De beste 4-2-3-1 scoort ongeveer 6-9 punten per seizoen minder dan de top.** Voor Ajax is dat een acceptabele prijs om de eigen stijl te behouden. "Plug & Play" betekent volgens FM-Arena dat de tactiek met vrijwel elk team werkt zonder dat je de selectie hoeft om te bouwen ([P&P](https://fm-arena.com/table/fm26-the-best-plug-and-play-tactics/)).

### 1.2 Wat de match-engine beloont

- **Hoge druk met een diepe linie is de meta [FM26].** ZaZ schrijft dat het gat tussen achterlinie en voorlinie ontstaat door een diepe linie gecombineerd met High Press, Trigger Press More Often en Counter-Press. Volgens hem zijn lange ballen in deze engine zeer effectief, dus blijft de achterlinie diep. Een hogere linie maakt je kwetsbaar voor lange ballen. Minder druk kost juist efficiëntie in de omschakeling ([ZaZ Autumn 5.21](https://fm-arena.com/thread/20018-zaz-autumn-5-21/)). Tester zzt noemt een hoge pressinglinie met een "much lower" verdedigingslinie het sterkst. Hij raadt aan rollen te kiezen die de kanalen in lopen ("Channel = goals": CHM, CHF, IF en IWB), minstens 2 DM's te gebruiken, de aanvallers hoog te laten staan en dribbelen aan te moedigen ([zzt4330](https://fm-arena.com/thread/16209-zzt4330/)).
- **2 DM's zijn sterker dan 1 [FM26, bèta-ervaring]** ([meta-thread](https://fm-arena.com/thread/15941-fm26-what-s-the-best-meta-tactic-right-now/)).
- **Lagere mentaliteiten zoals Cautious werken dit jaar goed**, anders dan in FM24. Ook een middenblok is speelbaar [FM26, bèta, anekdotisch] ([meta-thread](https://fm-arena.com/thread/15941-fm26-what-s-the-best-meta-tactic-right-now/)). Gerrard, de maker van de HIGHWAY STAR-tactiek, adviseert Balanced tegen sterkere tegenstanders ([HIGHWAY STAR thread](https://fm-arena.com/thread/14891-highway-star-4231-p107-fc/page-2/)).
- **Attributen [FM26, maar getest met geïmporteerde FM24-saves].** Acceleration verhogen naar 18 gaf +31,6% winstpercentage, verlagen naar 1 gaf −45,9%. Finishing en Long Shots zijn ongeveer 2-3x zo belangrijk als in FM24, en Composure ongeveer 2x. Work Rate moet minimaal 6 zijn. De rangorde van de tester:
  1. Pace en Acceleration
  2. Work Rate, Jumping Reach en Agility
  3. Finishing, Dribbling en Concentration
  4. Anticipation, Composure, Long Shots en Determination

  Bron: [harvestgreen22](https://fm-arena.com/thread/15933-i-tested-the-attributes-of-fm26-and-some-other-things/).
- **Positiebeheersing: de bronnen spreken elkaar tegen.** Harvestgreen22 zag een DS van −13 toen hij de RM/LM-beheersing van vleugelspelers verlaagde ([bron](https://fm-arena.com/thread/15933-i-tested-the-attributes-of-fm26-and-some-other-things/)). ZaZ stelt daarentegen dat **alleen de beheersing in balbezit (IP) telt**, en dat het effect van OOP-beheersing binnen de foutmarge valt ([ZaZ 5.57](https://fm-arena.com/thread/20646-zaz-autumn-5-57-st/)). Advies voor de bot: kies spelers op hun IP-positie.
- **Traits helpen meestal niet.** Bewegingstraits zoals naar binnen snijden kunnen wel [FM26] ([Gerrard](https://fm-arena.com/thread/14891-highway-star-4231-p107-fc/page-2/)).
- **Duties (Defend/Support/Attack) bestaan niet meer.** Elke veldspeler heeft in FM26 een IP-rol en een OOP-rol [FM26] ([FMScout rollen](https://www.fmscout.com/a-football-manager-2026-player-roles.html), [SI-forum](https://community.sports-interactive.com/forums/topic/599421-my-journey-to-making-the-4-2-3-1-work-in-fm26/)). Het rollenartikel van FMScout is gebaseerd op een uitgelekt bestand van vóór de release. Controleer de exacte namen in het spel.

### 1.3 Concreet 4-2-3-1-voorstel voor Ajax (synthese, niet als geheel getest)

Basis: de officiële SI-uitwerking van Carricks 4-2-3-1. Daarin wordt de 4-2-3-1 in balbezit een 3-2-5 of 3-2-2-3, en zakt het team zonder bal naar een 4-4-2 of 4-4-1-1 middenblok, of een 5-3-2 tegen topploegen ([footballmanager.com, Carrick](https://www.footballmanager.com/the-dugout/recreating-michael-carricks-tactics-fm26)) [FM26]. Daarbovenop staan de meta-inzichten uit §1.2.

**Rollen.** De rolnamen komen uit de FM26-rollenlijst van [FMScout](https://www.fmscout.com/a-football-manager-2026-player-roles.html) [FM26].

| Positie | IP-rol | OOP-rol | Toelichting |
|---|---|---|---|
| GK | Ball-Playing GK | Sweeper Keeper | Opbouw van achteruit. |
| RB | Inverted Full-Back | Full-Back / Pressing Full-Back | Schuift in naar het middenveld, zodat er een 3-2-5 ontstaat. |
| RCB | Ball-Playing CB | Centre-Back | Instructie Pass Shorter, zoals bij ZaZ. |
| LCB | Centre-Back (of Wide CB) | Covering CB | Dekt de ruimte achter de linie bij een diepe lijn. |
| LB | Full-Back / Wing-Back | Pressing Full-Back | Houdt de breedte vast. De Advanced Wing-Back wordt "OP" genoemd [FM26-zwak] ([fm26tactics](https://www.fm26tactics.com/meta)), en ZaZ gebruikt de AWB ook. |
| DM-L | Deep-Lying Playmaker | Screening DM | |
| DM-R | Box-to-Box Playmaker | Pressing DM | newveggie v2 zette één DM om naar BBM ([thread](https://fm-arena.com/thread/17930-4231-fwxm-newveggie-v2/)). |
| AML | Inside Forward | Tracking Winger | Instructie Stay Wider, zoals bij ZaZ. |
| AMC | Attacking Midfielder / Advanced Playmaker | Tracking AM | Of laat hem doorschuiven naast de spits om de DM van de tegenstander te storen (Carrick). |
| AMR | Inside Forward / Winger | Tracking Winger | |
| ST | Channel Forward / Centre Forward | Centre Forward | Blijft hoog staan als aanspeelpunt ([rest attack](https://www.footballmanager.com/the-dugout/mastering-your-rest-attack-fm26)). |

**Team-instructies.** De namen volgen de FM26-indeling van [FMScout TI-gids](https://www.fmscout.com/a-fm26-team-instructions-guide.html) [FM26].

| Groep | Instructie | Waarde | Bron / reden |
|---|---|---|---|
| IP Overview | Passing Directness | Shorter (balbezit). Bij een vastlopende opbouw: Standard. | FMScout TI-gids; Carrick gebruikt Standard of More Direct. |
| | Tempo | Standard; Higher als de tegenstander wankelt | Carrick: Higher. Gebruik Lower alleen voor puur balbezit (FMScout). |
| | Attacking Transition | Counter | Carrick en [rest attack](https://www.footballmanager.com/the-dugout/mastering-your-rest-attack-fm26) |
| | Attacking Width | Narrower / Standard | Carrick |
| | Creative Freedom | More Expressive | Carrick |
| IP Buildup | Build-Up Strategy | Play Through Press. Gebruik dit niet als de CB's slecht passen. | FMScout TI-gids |
| | Goal Kicks | Short / naar de CB's | Carrick |
| IP Progression | Progress Through | Both Flanks | Carrick |
| | Dribbling | More | zzt: dribbelen is in FM26 sterker dan in FM24. |
| IP Final Third | Crossing Style | Low Crosses | Carrick |
| | Patience | Standard. **Niet** "Work Ball Into Box" als standaard. | [fm26tactics meta](https://www.fm26tactics.com/meta) [FM26-zwak]: balbezit zonder diepgang is inefficiënt. |
| OOP Overview | Line of Engagement | **High Press** | FMScout TI-gids, ZaZ, zzt |
| | Defensive Line | **Standard of Lower**, niet Much Higher | ZaZ 5.21 en zzt (meta). Carrick: Standard of Lower. |
| | Defensive Line Behaviour | Neutral | ZaZ 4.5 |
| | Trigger Press | More Often | Carrick, FMScout |
| | Defensive Transition | Counter-Press | FMScout, Carrick, ZaZ |
| | Tackling | Get Stuck In | Carrick |
| OOP High Press | Pressing Trap | Outside | Carrick ("Trap Outside") |
| | Short GK Distribution | Prevent (Yes) | FMScout TI-gids |

- **Mentaliteit:** Positive als standaard. Schakel naar Balanced of Attacking afhankelijk van de tegenstander ([Carrick](https://www.footballmanager.com/the-dugout/recreating-michael-carricks-tactics-fm26), [SI-forum](https://community.sports-interactive.com/forums/topic/599948-building-control-without-forcing-possession-my-first-fm26-approach/)) [FM26]. Uit tegen sterkere teams: Cautious of Balanced (§1.2).
- **Spelersinstructies, afgeleid uit de toptactieken op FM-Arena** [FM26]:
  - Iedereen Tackle Harder.
  - GK en BCB: Pass Shorter.
  - Backs: Sit Narrower, Cross From Byline en Shoot Less Often.
  - Vleugelaanvallers: Stay Wider.
  - Vleugelaanvallers, BCB en spits: Trigger Press More Often.

  Bronnen: [ZaZ 4.5](https://fm-arena.com/thread/19850-zaz-autumn-4-5/), [newveggie](https://fm-arena.com/thread/17930-4231-fwxm-newveggie-v2/), [FallenAI](https://fm-arena.com/thread/16235-4231-fwxm-fallenai-2dm-v1/).
- **Fysieke eisen.** Voor hoge druk is een Work Rate en Stamina van ongeveer 14 of meer nodig in de hele ploeg. Roteer daarnaast veel ([FMScout TI-gids](https://www.fmscout.com/a-fm26-team-instructions-guide.html)) [FM26]. ZaZ hanteert lagere minima (6) maar weegt Pace en Acceleration veel zwaarder ([ZaZ 5.57](https://fm-arena.com/thread/20646-zaz-autumn-5-57-st/)).
- **Varianten.** ZaZ levert zijn tactieken in drie smaken: normaal, "Solid" (tegen sterkere teams) en "Light" (spaart spelers bij een ruime voorsprong). De bot kan die indeling kopiëren door drie tactiekslots aan te houden ([ZaZ 5.57](https://fm-arena.com/thread/20646-zaz-autumn-5-57-st/)).

> **Wegen.** Wil je liever punten dan stijl? Download dan de tactiek ZaZ Autumn 4.5 of 5.21 van FM-Arena. Die levert ongeveer 84 punten per 38 wedstrijden, tegen ongeveer 76 voor de beste 4-2-3-1. De instellingen staan alleen in screenshots en in het .fmf-bestand.

---

## 2. Training

### 2.1 Wat is nieuw in FM26
- **Individuele training per speler** bestaat nu uit een focus voor de IP-rol, een focus voor de OOP-rol en een **additional focus** [FM26] ([footballmanager.com jeugdtips](https://www.footballmanager.com/the-dugout/top-tips-youth-development-fm26)).
- **De trainingsmechaniek is nauwelijks veranderd.** ZaZ vergeleek de spelbestanden van FM24 en FM26 en vond ze "essentially identical" [FM26] ([harvestgreen22](https://fm-arena.com/thread/15933-i-tested-the-attributes-of-fm26-and-some-other-things/), [ZaZ](https://fm-arena.com/thread/18274-optimal-training-schedules/)).
- **Algemene training van jeugdteams** was bij de release niet te bewerken. Sinds Update 3 (bèta, 20-11-2025) kan dat wel, via de staff responsibilities, en kan elk team een eigen wedstrijddag hebben [FM26] ([coffeehousefm](https://coffeehousefm.com/fmrensieblog/fm26-my-training-regime)).
- **Nieuw [FM26]** ([Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/)):
  - Training Intensity per conditieniveau (Squad → Training → Training Intensity).
  - Een Risk Assessment in het Medical Centre.
  - Rehab-focussen voor terugkerende geblesseerden.

### 2.2 Schema's van ZaZ (FM-Arena) [FM26, test oorspronkelijk in FM24]
Bronnen: [Optimal Training Schedules](https://fm-arena.com/thread/18274-optimal-training-schedules/), [ZaZ 4.5](https://fm-arena.com/thread/19850-zaz-autumn-4-5/), [ZaZ 5.57](https://fm-arena.com/thread/20646-zaz-autumn-5-57-st/).

| Schema | Inhoud | Gebruik |
|---|---|---|
| Growth | Physical x5 + Attacking x5 bij 1 wedstrijd per week; Physical x2 + Attacking x2 bij 2 wedstrijden per week | 3 van de 4 weken |
| Rebalance | Resistance | Ongeveer 1x per maand |
| General | Physical x2, Attacking x2, Resistance | Eenvoudig alternatief voor het hele seizoen ("General – 1 Match" en "General – 2 Matches") |
| Jeugdteams | Alleen Rebalance (Resistance x1) | |

- **Intensiteit:** Automatic, met Double bij volle conditie. Geen veld- of gymtraining zolang een speler niet op volle conditie is.
- **Rust:** zet op de dag na elke wedstrijd **alle drie de sessies op Rest**; dat activeert super-rest. Een reisdag in dat blok breekt de super-rest. Zet op lege dagen 1 Recovery-sessie om de wedstrijdscherpte te behouden.
- **Individuele focus:** Quickness voor veldspelers, Agility of Reactions voor keepers.
- **Kanttekening:** de CA-winst wordt in de thread niet duidelijk gedefinieerd. Gebruikers melden wisselende resultaten, en in FM22 verloren spelers van 26+ CA met dit schema.

### 2.3 Alternatief: een "klassieke" week [FM26, communitygidsen]
Uit [coffeehousefm](https://coffeehousefm.com/fmrensieblog/fm26-my-training-regime), [JonasMorais/FMScout](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html) en [Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/). Het voorbeeld gaat uit van een wedstrijd op zondag.

| Dag | Sessies |
|---|---|
| Ma (na de wedstrijd) | Match Review, Recovery en 1 algemene sessie voor wie niet speelde. Na een zondagwedstrijd moet je Match Review handmatig toevoegen. |
| Di | Om de week Attacking of Defending, eventueel Tactical |
| Wo | Zwaarste dag: Physical (afwisselend Endurance, Resistance en Quickness), daarna Recovery |
| Do | Match Practice (cohesie en tactische vertrouwdheid), Set Pieces, Recovery |
| Vr | Technische sessies en keeperstraining |
| Za (voor de wedstrijd) | **Match Tactics** als laatste sessie, plus Set Pieces. Match Focus wordt automatisch toegevoegd. |

Verdere vuistregels:
- Wissel attack-weken en defence-weken af.
- Houd de intensiteit op Medium of lager en laat de piek 2 dagen na de wedstrijd vallen ([JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html)).
- Bewaar drie aparte schema's: voorbereiding, 1 wedstrijd per week en 2 wedstrijden per week ([fm26tactics](https://www.fm26tactics.com/guides/training-schedule-guide) [FM26-zwak]).
- Spelers van 32+ zet de bot op Normal-intensiteit ([coffeehousefm](https://coffeehousefm.com/fmrensieblog/fm26-my-training-regime)).
- **Voorbereiding:** 1 oefenwedstrijd per week op zaterdag, waarin de basis 45-60 minuten speelt en daarna het tweede elftal. Eerst veel fysiek, later meer tactiek, plus Team Bonding ([JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html)).
- **Officieel advies [FM26]:** een zware voorbereiding, lichtere training in drukke periodes, en Team Bonding en Community Outreach voor de moraal ([first 10 things](https://www.footballmanager.com/the-dugout/first-10-things-do-fm26), [run-in](https://www.footballmanager.com/the-dugout/mastering-end-season-run-fm26)). Om te leren omschakelen raadt SI de sessies "Technical – Transition Press" en "Defending – Defending Engaged" aan ([rest attack](https://www.footballmanager.com/the-dugout/mastering-your-rest-attack-fm26)).

### 2.4 Individuele training en jongeren [FM26]
- **15-17 jaar:** fysiek eerst, focus per positiegroep (verdediger, middenvelder of aanvaller) in plaats van een rol. Controleer elke paar maanden ([SI jeugdtips](https://www.footballmanager.com/the-dugout/top-tips-youth-development-fm26)).
- **18-21 jaar:** technische zwaktes wegwerken, een voorkeursrol kiezen, en huur overwegen. **21+:** wissel mentale en technische focus af en denk aan traits (zelfde bron).
- **Trainingsbeoordeling:** prijs spelers met een week- of maandscore van 7,5-7,6 of hoger, bekritiseer bij 6,4-6,5 of lager. Doe dit maandelijks en niet te vaak ([Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/), [JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html)).
- **Geblesseerden:** zet de individuele focus op een Rehab-variant, zoals "General Rehab" ([Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/)).
- **Dubbel trainen voorkomen:** laat een speler die bij een lager team speelt niet tegelijk bij het eerste elftal trainen, want dan verliest hij trainingstijd ([JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html)).

---

## 3. Standaardsituaties

### 3.1 Beste geteste optie: ZaZ – Set Pieces 2.0 [FM26]
- **Download:** de bestanden "ZaZ – Set Pieces.fmf" (november 2025) en "Set Pieces 2.0.fmf" (8 juni 2026) staan in [deze FM-Arena-thread](https://fm-arena.com/find-comment/52357/). Er zijn aanvallende en verdedigende routines voor corners, deep free kicks, shooting range, wide en ingooien. Ingooien staan op "Retain Possession" en "Work Into Box".
- **Gemeld resultaat (middenmoter- en degradatieteams):**
  - 10-15 goals per seizoen uit corners en 5-6 uit indirecte vrije trappen.
  - Standaardsituaties leveren ongeveer 20% van alle goals op.
  - Versie 2.0 (gebruiker Yarema): ongeveer 15 cornergoals voor en 2 tegen.
- **Kanttekeningen:**
  - Met meer cornergoals kreeg het team ook meer tegengoals uit counters.
  - Bij één gebruiker gaf het spel een waarschuwing dat corners kwetsbaar maakten voor counters, nadat de vaste vrije-trapnemer was vertrokken.
- **Installatie:** gebruik "load all" ([Gerrard](https://fm-arena.com/thread/15941-fm26-what-s-the-best-meta-tactic-right-now/)).

### 3.2 Eigen routines, als je niet laadt [FM26-zwak: geen meetgegevens]
Bronnen: [fmultimate](https://fmultimate.com/fm26-set-pieces-guide/), [fm26tactics](https://www.fm26tactics.com/blog/best-set-piece-tactics-fm26), [FRVR](https://frvr.com/blog/how-to-quickly-master-set-pieces-in-fm26-to-completely-crush-your-competition/), [Ingenuity](https://ingenuityfantasy.com/feature-articles/the-best-fm26-corner-tactic-the-complete-guides/).

**Aanvallende corner (eerste paal).** Nemer: Corners 14+, Crossing 14+, Technique 13+. Inswinger, gericht op de eerste paal.

| Taak | Speler | Eis |
|---|---|---|
| Attack Near Post | Beste kopper (meestal een CB) | Jumping Reach 15-16+, Heading 15+ |
| Attack Far Post | Tweede kopper | Jumping Reach 14+ |
| Mark/Challenge Keeper | Sterke, agressieve speler | |
| Lurk Outside Area | Speler met een goed afstandsschot | Long Shots 14+ |
| Stay Back (2x) | Rest-defence | Snel (Pace 14+) |
| Go Forward (1x) | Voor de tweede bal | |

- **Varianten:** als de tegenstander de eerste paal sterk verdedigt, schakel dan naar de tweede paal (floated). Een korte corner helpt om het balbezit te houden en past bij een technisch team ([Parisian, FMScout](https://www.fmscout.com/c-fm26-set-pieces.html?id=13454)).
- **Kies één routine.** Anders rouleert het spel tussen meerdere routines ([Ingenuity](https://ingenuityfantasy.com/feature-articles/the-best-fm26-corner-tactic-the-complete-guides/)).

**Verdedigende corner:**
- Een mengvorm: 2 spelers zonaal in de zestien, 2-3 spelers op man op de grootste koppers, en een speler op de eerste paal met Jumping Reach 14+.
- 1 speler aan de rand van de zestien.
- 1-2 spelers blijven voorin; een snelle speler daar houdt de verdedigers van de tegenstander terug.
- Zet geen kleine vleugelspeler op een CB van 1,90 m of langer.

**Vrije trappen:**
- Direct alleen als de nemer Free Kicks 15-16+ en Technique 14+ heeft; anders indirect.
- Brede vrije trappen behandel je als een mini-corner richting de tweede paal.
- Diepe centrale vrije trappen speel je kort en houd je in de ploeg.

**Penalty's:** Composure plus Penalty Taking 16+.

**Training:** Match Preparation → Attacking Set Pieces de dag vóór de wedstrijd. Evalueer na 10-15 wedstrijden de cornergoals en de xG uit standaardsituaties.

---

## 4. Selectie, rotatie en conditie

### 4.1 Quick Pick-opties in FM26 [FM26]
De volledige officiële lijst is niet gevonden. Uit bugmeldingen en gidsen komen deze namen:

| Optie | Wat het doet (voor zover bekend) | Bron |
|---|---|---|
| **Pick Best XI** | De assistent kiest de sterkste elf | [SI-bug r41704](https://community.sports-interactive.com/bugtracker/1644_football-manager-26-bugs-tracker/user-interface/2172_match-day-tactics-ui-issues/quick-pick-pick-without-restriction-only-selects-from-main-team-and-not-from-second-team-if-ticked-on-the-filter-r41704/) |
| **Pick Entire Team** | Elf spelers plus de bank | idem |
| **Pick Without Restriction** | Kiest zonder filterbeperkingen | idem |
| **More Rotation** (een rotatieoptie) | Roteert vermoeide spelers eruit | [SI-bug r36161](https://community.sports-interactive.com/bugtracker/1644_football-manager-26-bugs-tracker/user-interface/2166_advanced-access-betas-ui-issues/2076_squad-ui-issues/quick-pick-rotation-ignores-squad-selection-filters-on-squad-page-r36161/) |
| **Manage Team Line-up** | Opstellingen opslaan en laden ("Use Selection …"); te vinden via het pijltje naast Quick Pick | [Steam](https://steamcommunity.com/app/3551340/discussions/0/670600125430645875/), [Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/) |

- Opties met de namen "Rotated Team" of "Youth/Prospects" zijn **niet** gevonden. Dat waren mogelijk namen uit eerdere versies of uit de vraagstelling. **De bot moet de dropdown in het spel uitlezen.**
- Bij de release ontbraken de Quick Pick-instellingen en opgeslagen selecties. Die zijn later teruggekomen ([SI-bug r36237](https://community.sports-interactive.com/bugtracker/1644_football-manager-26-bugs-tracker/user-interface/2166_advanced-access-betas-ui-issues/2078_match-day-tactics-ui-issues/quick-pick-settings-not-available-r36237/), [Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/)).
- **Bekende bugs.** Quick Pick en de rotatieopties negeren het squad-filter en trekken B- of jeugdspelers in de selectie. Ook worden niet-fitte spelers gekozen ([r36161](https://community.sports-interactive.com/bugtracker/1644_football-manager-26-bugs-tracker/user-interface/2166_advanced-access-betas-ui-issues/2076_squad-ui-issues/quick-pick-rotation-ignores-squad-selection-filters-on-squad-page-r36161/), [r39404](https://community.sports-interactive.com/bugtracker/1644_football-manager-26-bugs-tracker/user-interface/2172_match-day-tactics-ui-issues/quick-pick-includes-players-not-in-first-team-r39404/)). Of dit inmiddels is opgelost, is onbekend. **De bot moet de uitkomst altijd valideren op selectie en conditie.**

### 4.2 Rotatieaanpak [FM26]
- **Drie opgeslagen opstellingen:** First Team, 2nd Team en Wonderkids XI. Gebruik het filter om B- en jeugdteams mee te nemen ([Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/)).
- **Medical Centre:**
  - Bekijk de Risk Assessment (Very High of High risico eerst) en de **Match Load**: het aantal wedstrijden in de laatste 14 dagen en de afgelegde afstand. Match load is de grootste factor voor blessures en vermoeidheid. Vergelijk hem met de training load.
  - Roteer spelers die als "heavy" gemarkeerd zijn.
  - Bronnen: [sortitoutsi rotatiegids](https://sortitoutsi.net/content/74657/fm26-guide-mastering-squad-rotation), [SI-forum](https://community.sports-interactive.com/forums/topic/594593-football-manager26-injuries/), [SI run-in](https://www.footballmanager.com/the-dugout/mastering-end-season-run-fm26).
- **Vermoeidheid kost prestatie in de engine,** ook als je dat niet op het profiel ziet. Geef basisspelers na een wedstrijd 1 rustdag (Training → Rest Player → 1 Day). Gebruik een lagere intensiteit voor blessuregevoelige spelers, spelers met lage Natural Fitness en oudere sleutelspelers ([Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/)).
- **Drukke periodes:** wissel sleutelspelers rond minuut 60-70 en roteer meer in minder belangrijke wedstrijden ([sortitoutsi congestie](https://sortitoutsi.net/content/76493/fm26-guide-how-to-handle-fixture-congestion)). Bij 2-3 dagen tussen wedstrijden komen blessures ook bij volledige rotatie voor ([SI-forum](https://community.sports-interactive.com/forums/topic/594593-football-manager26-injuries/)). Er is discussie over relatief veel trainingsblessures in FM26 ([Operation Sports](https://www.operationsports.com/fm26-players-report-massive-injury-clusters-is-training-too-punishing-this-year/)).
- **Hoge druk vraagt 3-4 wissels per wedstrijd** [FM26-zwak] ([fm26tactics](https://www.fm26tactics.com/meta)).

---

## 5. Naturalisatie en interlandgerechtigdheid

**Let op: hier is weinig officiële FM26-informatie over.** SI documenteert de regels niet openbaar. Wat volgt komt uit gidsen, mods en oudere bronnen.

### 5.1 Regels zoals de community ze beschrijft
| Regel | Inhoud | Bron |
|---|---|---|
| Routes | Een speler mag voor een land uitkomen via geboorte, een ouder of grootouder die daar geboren is, of **5 jaar ononderbroken verblijf na zijn 18e** | [FM Dossier](https://fmdossier.dev/guides/eligibility-and-nation-building) [FM26-zwak]; komt overeen met de FIFA-regel ([Wikipedia](https://en.wikipedia.org/wiki/FIFA_eligibility_rules)) |
| Verblijfsklok | **Een verhuur naar het buitenland of een transfer naar het buitenland zet de klok op nul** | [FM Dossier](https://fmdossier.dev/guides/eligibility-and-nation-building) |
| Nederland | **5 jaar** om de nationaliteit te krijgen (spelerstabel; data grotendeels uit FM10) | [maestroben 2017](https://maestroben.wordpress.com/2017/02/09/fm-naturalisation/) [OUD] |
| Senior-interlands | Een **competitieve** senior-interland (kwalificatie, EK/WK, Nations League) bindt de speler definitief. Alleen vriendschappelijke interlands binden niet. | [FM Dossier](https://fmdossier.dev/guides/eligibility-and-nation-building) |
| Jeugdinterlands | Competitieve jeugdinterlands blokkeren een overstap, tenzij de speler al gerechtigd was voor het tweede land toen hij die interlands speelde. Later verkregen gerechtigdheid opent de deur niet. | [FM Dossier](https://fmdossier.dev/guides/eligibility-and-nation-building) |
| Nationaliteit ≠ gerechtigd | Het spel kan een teller voor gerechtigdheid tonen terwijl de nationaliteit nog niet bruikbaar is | [SI-forum](https://community.sports-interactive.com/forums/topic/550472-nationality-and-eligibility/) [OUD/onbekende versie] |
| Wil van de speler | Ook na naturalisatie kan een speler weigeren. Ambitieuze spelers kiezen liever een groter voetballand. "You cannot force declaration." | [FM Dossier](https://fmdossier.dev/guides/eligibility-and-nation-building), [maestroben](https://maestroben.wordpress.com/2017/02/09/fm-naturalisation/) |
| Hoofdnationaliteit | Wanneer een speler een oproep accepteert, wordt het nieuwe land zijn hoofdnationaliteit | [FMRTE-forum](https://www.fmrte.com/forums/topic/11026-dual-nationality/) [OUD] |
| Jeugdselectie elders | Een speler die in een U21-selectie van een ander land zit, kun je pas oproepen als hij daaruit vertrokken is | [FM Base](https://fm-base.co.uk/threads/player-dual-nationality-why-cant-he-be-called-up-to-second-nationality-team.98453/) [OUD] |

- **De echte FIFA-regel sinds 2020.** Een speler mag eenmalig wisselen als hij maximaal 3 competitieve senior-interlands speelde vóór zijn 21e en niet op een eindtoernooi uitkwam [eigen kennis]. **Of FM26 deze uitzondering modelleert, is niet gevonden.** De community beschrijft juist dat één competitieve interland bindt.
- **In het echte Nederland** is naturalisatie mogelijk na 5 jaar verblijf, waarbij je in principe afstand doet van je oude nationaliteit ([SAnews over Mokotjo](https://www.sanews.gov.za/node/34271)). Het is onbekend of FM dat afstand doen modelleert.
- **Database van 94/95.** De regels per land staan in de database: in de editor bij Nation → "Years to gain nationality" [eigen kennis]. Controleer de waarde voor Nederland in de eigen .fmf. Een gebruiker meldde dat het verlagen van deze waarde in de editor in de praktijk niet hielp ([FMScout 2012](https://www.fmscout.com/q-2913-Second-Nationality.html)) [OUD].
- **Mods** zoals de "One Year Rule" ([fmdatatweaks](https://fmdatatweaks.com/fm26-one-year-rule-dual-nationality/)) laten zien dat het spel de termijn uit data haalt.

### 5.2 Wat de manager en bondscoach actief kan doen [FM26, officieel]
Bron: [Tips for International Management in FM26](https://www.footballmanager.com/the-dugout/tips-international-management-fm26).
- **Scouting Focus met "include undeclared players"** vindt dubbel-gerechtigde spelers die nog wachten op een groter land.
- **Rechtsklik op een speler → "Ask to Represent Nation".** Dat is geen garantie dat hij ja zegt ([footballgpt](https://footballgpt.co/fm/fm26-dual-nationals) [FM26-zwak]).
- **National Pool** (navigatiebalk): bevat de database van gerechtigde spelers, de shortlist, Player Discovery (met de verwachting van de speler voor de volgende selectie) en Squad Planner. Je kunt spelers toevoegen voordat ze een oproep hebben geaccepteerd.
- **Voorlopige selecties** (bij het WK 2026 maximaal 55 spelers, terug naar 26) helpen om spelers te bekijken zonder ze vast te leggen. Vriendschappelijke interlands binden niet ([FM Dossier](https://fmdossier.dev/guides/eligibility-and-nation-building)).
- **Wat de bot als clubmanager moet doen:**
  - Houd buitenlandse talenten die Nederlander kunnen worden 5 jaar onafgebroken in Nederland. Verhuur ze **niet naar het buitenland**; verhuur aan een Nederlandse club zou de klok niet moeten resetten [eigen afleiding].
  - Roep Nederland-gerechtigde jongeren vroeg op in competitieve Nederlandse jeugd- en seniorwedstrijden, zodat een ander land ze niet vastlegt.
- **Waar zie je dat een speler gerechtigd wordt?** Er is geen officiële FM26-bron gevonden. Footballgpt noemt een nieuw tabblad **"Eligibility"** op het spelersprofiel ([footballgpt](https://footballgpt.co/fm/fm26-dual-nationals) [FM26-zwak, niet geverifieerd]). In oudere FM-versies stond in de persoonlijke gegevens van de speler een regel als "kan over X jaar de Nederlandse nationaliteit krijgen" [eigen kennis, niet geverifieerd].

---

## 6. Jeugdontwikkeling en jeugdlichtingen

### 6.1 Wat het meest helpt [FM26]
| Factor | Advies | Bron |
|---|---|---|
| Leeftijd 15-17 | Vooral **training**, nog geen minuten in het eerste elftal nodig, fysieke focus | [SI jeugdtips](https://www.footballmanager.com/the-dugout/top-tips-youth-development-fm26), [JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html) |
| Leeftijd 18+ | **Wedstrijden.** "Minutes and rating are both important at this stage" | [SI jeugdtips](https://www.footballmanager.com/the-dugout/top-tips-youth-development-fm26) |
| Speeltijd in het eerste elftal | Rotatie- en bekerminuten, continentale jeugdtoernooien. Streef naar **10-20+ invalbeurten** per seizoen. Ook ongeveer 15 minuten per wedstrijd helpt een speler die klaar is. | SI; [Operation Sports](https://www.operationsports.com/football-manager-26-how-to-develop-young-players/); [fm26tactics](https://www.fm26tactics.com/guides/youth-development-guide) [FM26-zwak] |
| Verhuur | Vanaf 18 jaar, naar een competitieve competitie of een affiliate. Kies een club met goede faciliteiten. Eis speeltijd van minimaal "Regular Starter" en een **recall clause**. Roep terug als hij niet of op de verkeerde positie speelt. | SI; [JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html); [Operation Sports](https://www.operationsports.com/football-manager-26-how-to-develop-young-players/) |
| Huurclubs vinden | FM26 heeft de nieuwe TransferRoom-functie "Opportunities" om passende verhuur te vinden | [SI jeugdtips](https://www.footballmanager.com/the-dugout/top-tips-youth-development-fm26) |
| Teamstructuur | U18/U19 voor 15-17 jaar, Reserves/U21-23 voor 18-21 jaar. Haal een speler alleen naar het eerste elftal als hij ook speelt. Houd 15-22 spelers per jeugdteam en maximaal 2 per positie. | [JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html) |
| Persoonlijkheid | Professionalism is de sterkste aanjager (zie §8) | [FM Dossier](https://fmdossier.dev/guides/personality-and-development) |
| Stagnatie | Staat een speler ongeveer 2 maanden stil, pas dan de intensiteit, de trainingsgroep of de minuten aan. Controleer maandelijks de Development Hub. | [Operation Sports](https://www.operationsports.com/football-manager-26-how-to-develop-young-players/) |
| Leeftijd 21 | Bepaal: doorbreken of verkopen. Een jonge speler is vaak meer waard dan zijn niveau rechtvaardigt. Gebruik de Squad Planner. | [SI jeugdtips](https://www.footballmanager.com/the-dugout/top-tips-youth-development-fm26) |

### 6.2 Jeugdlichting (youth intake)
- **Vaste factoren:** Youth Rating en Game Importance van het land. **Wel te beïnvloeden** via het bestuur: **Youth Facilities** en **Junior Coaching** (die bepalen CA en PA tot de intakedag) en **Youth Recruitment** (het bereik van de jeugdscouting) [FM26] ([SI youth intakes](https://www.footballmanager.com/the-dugout/developing-and-maximising-your-youth-intakes-fm26)).
- **HoYD-formatie:** de voorkeursformatie van de HoYD bepaalt welke posities in de lichting zitten. Een fan van 4-3-3 levert meer vleugelspelers op. **Kies een HoYD met een voorkeur voor 4-2-3-1** (zelfde bron).
- **HoYD-persoonlijkheid:** elke nieuwe jeugdspeler kan trekken van de persoonlijkheid van de HoYD erven. Model Citizen, Perfectionist, Model Professional en Professional zijn de gewenste typen (zelfde bron).
- **Test met 800 nieuwe jeugdspelers** ([Operation Sports over een Reddit-test](https://www.operationsports.com/does-a-head-of-youth-development-actually-matter-in-fm26-one-player-analyzed-800-newgens/)) [FM26]:
  - Professionalism van de HoYD is het duidelijkste effect.
  - HoYD-Professionalism van 10 naar 15 gaf meer dan 4 punten hoger gemiddelde in de lichting.
  - Een HoYD met Professionalism onder 16 leverde nooit een jeugdspeler met Professionalism boven 15. Bij 17-18 was het maximum 16-17, en bij 20 was het maximum 18.
  - Technische en fysieke attributen en CA/PA liggen al vroeg vast. Herladen vlak voor de intake verandert die niet; Professionalism, Ambition, Pressure, Loyalty, Sportsmanship en Determination worden wel laat bepaald.
- **Lichtingen van andere clubs:** zoek via World → regio → Transfers → Youth Intake. Nodig de beste jeugdspelers gratis uit voor een stage, of benader ze vóór ze een profcontract tekenen ([fm26tactics](https://www.fm26tactics.com/guides/youth-development-guide)) [FM26-zwak].

---

## 7. Transfers en contracten: wat in FM26 anders is

| Onderwerp | Wat nieuw of anders is | Bron |
|---|---|---|
| Recruitment-hub | Scouting en transfers zitten samen in één hub. Een Recruitment Objectives-tegel toont wat bestuur en fans verwachten; een Contracts-tegel markeert spelers met **minder dan 12 maanden** contract. | [SI TransferRoom](https://www.footballmanager.com/fm26/features/powered-transferroom-fm26s-recruitment-revamp) [FM26] |
| TransferRoom Requirements | Plaats een advertentie met positie, IP- en OOP-rol, speeltijd, transfertype en leeftijd. Clubs bieden dan spelers aan; de DoF adviseert. | idem |
| Pitch Opportunities | Bied overtollige spelers aan op de advertenties van andere clubs; volg dat via het tabblad Pitch Activity. **Let op:** een speler aanbieden via TransferRoom laat hem merken dat je wilt verkopen. | idem; [Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/) |
| Scouting | Recruitment Focus en zoekopdrachten werken op IP- en OOP-rollen. Scoutrapporten tonen of een speler in je formaties past. | [SI TransferRoom](https://www.footballmanager.com/fm26/features/powered-transferroom-fm26s-recruitment-revamp) |
| Clausules | Nieuw: clausules voor individuele prijzen. Vaker huur met een toekomstige transfersom en terugkoopclausules. | idem |
| Clausules verzilveren | Open op dag 1 Recruitment → Clauses en verkoop doorverkoop- of buy-out-clausules voor direct geld | [first 10 things](https://www.footballmanager.com/the-dugout/first-10-things-do-fm26), [Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/) |
| Release clauses | Spelers en agenten eisen in FM26 vaak release clauses **onder** de marktwaarde, rond het bedrag van de transfersom. Je kunt die dan niet opschroeven, waardoor de doorverkoopwaarde verdwijnt. Tip: vraag de agent de clausules te schrappen. | [Steam](https://steamcommunity.com/app/3551340/discussions/0/846243771540600148/) [FM26, anekdotisch] |
| Agent | Vraag de agent eerst naar de verwachte salaris- en transfersom voordat je een bod doet | [sortitoutsi kopen](https://sortitoutsi.net/content/76697/fm26-guide-buying-players) [FM26] |
| Speeltijdbelofte | Stel bij aankoop een realistische status in. Wie geen vaste basisspeler wordt, krijgt "Squad Player" of "Impact Sub". | [Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/) |
| Winterstop | Koop niet in paniek. Zoek spelers met een aflopend contract (pre-contract in de laatste 6 maanden), loan-to-buy-opties, en clubs die in de problemen zitten. Release clauses voor degradatie of het mislopen van promotie zijn in de winter niet actief. | [SI mid-season](https://www.footballmanager.com/the-dugout/10-tips-successful-mid-season-transfer-window-fm26) |
| Contracten | Verleng sleutelspelers lang. Vertel spelers zonder toekomst vroeg dat ze kunnen vertrekken. | [SI run-in](https://www.footballmanager.com/the-dugout/mastering-end-season-run-fm26) |

Er is geen bron gevonden die concreet beschrijft hoe het onderhandelen met agenten in FM26 anders werkt dan in FM24.

---

## 8. Persoonlijkheid

### 8.1 Drempelwaarden (verborgen attributen, 1-20) [OUD]
De tabel komt uit [FMScout](https://www.fmscout.com/a-guide-to-player-personalities-football-manager.html), bijgewerkt in 2022, zonder versievermelding. FM26 heeft dezelfde set verborgen attributen: Ambition, Controversy, Loyalty, Pressure, Professionalism, Sportsmanship en Temperament, plus het zichtbare attribuut Determination ([FM Dossier](https://fmdossier.dev/guides/personality-and-development)). **Er zijn geen FM26-specifieke drempels gevonden.**

| Persoonlijkheid | Ambition | Determination | Loyalty | Pressure | Professionalism | Sportsmanship | Temperament |
|---|---|---|---|---|---|---|---|
| **Model Citizen** | 12-20 | 14-20 | 15-20 | 14-20 | 15-20 | 15-20 | 15-20 |
| **Model Professional** | – | – | – | – | **20** | – | 10-20 |
| **Perfectionist** | 14-20 | 14-20 | – | – | 14-20 | – | 1-9 |
| **Resolute** | 5-20 | 15-17 | – | 1-16 | 15-20 | 12-20 | – |
| Professional | – | – | – | – | 18-20 | – | 10-20 |
| Fairly Professional | – | 1-14 | – | – | 15-20 | – | – |
| Driven | 12-20 | 17-20 | – | – | – | – | – |
| Determined | 1-11 | 17-20 | – | – | – | – | – |
| Iron Willed | – | 15-17 | – | 20 | – | 5-20 | – |
| Ambitious | 16-20 | 1-17 | 1-10 | – | – | – | – |
| Spirited | – | 1-17 | – | 15-20 | 11-17 | 1-14 | 10-20 |

- Controversy staat in deze tabel bij geen van de goede typen ([FMScout](https://www.fmscout.com/a-guide-to-player-personalities-football-manager.html)).
- Slechte typen zijn bijvoorbeeld Slack (Professionalism tot 1), Casual (Professionalism 2-4) en Spineless (Pressure 1) ([FM Dossier](https://fmdossier.dev/guides/personality-and-development)).
- **Effect op ontwikkeling** ([FM Dossier](https://fmdossier.dev/guides/personality-and-development), dat een FM Stats-test uit 2022 aanhaalt) [OUD]:
  - Professionalism werkt lineair: 20 gaf ongeveer 46 punten groei in 3 seizoenen.
  - Maximale Ambition gaf ongeveer 26 punten, maximale Determination ongeveer 22.
  - Boven 10 nemen de extra effecten van Ambition en Determination af. Houd daarom een ondergrens van 8-10 aan.

### 8.2 Model citizens vinden
- Het persoonlijkheidslabel staat op het profiel. Scouting maakt de verborgen waarden zichtbaar ([FM Dossier](https://fmdossier.dev/guides/personality-and-development)) [FM26-zwak].
- **Mediastijl als controle:** "Evasive" garandeert Professionalism en Pressure van minimaal 15; "Reserved" garandeert Professionalism van minimaal 15 (zelfde bron).
- **Bij scouting:** geef voorrang aan Driven, Model Citizen, Professional en Resolute. Unambitious en Casual zijn waarschuwingssignalen ([Operation Sports](https://www.operationsports.com/football-manager-26-how-to-develop-young-players/)) [FM26].
- **Bij de jeugdlichting:** de persoonlijkheid van de HoYD werkt door in de lichting. Kies dus een HoYD die zelf Model Citizen of Professional is en Professionalism van 17 of meer heeft (§6.2).

### 8.3 Mentoring [gemengd: FM26-zwak en OUD]
- **Hoe het werkt:** de verborgen waarden van de jongere (Determination, Professionalism, Ambition) schuiven geleidelijk richting die van de mentor. Dat gaat **niet altijd de goede kant op**: een slechte mentor verlaagt de Professionalism. Mentoring verhoogt de attributen niet direct, maar versnelt de groei indirect ([FM Dossier](https://fmdossier.dev/guides/personality-and-development), [fmultimate](https://fmultimate.com/fm26-mentoring-guide/)).
- **Invloed per speler:** het spel toont per speler hoeveel invloed hij uitoefent of ondergaat (significant, average, low of none). Spelers hoger in de hiërarchie zijn sterkere mentoren. Een test met 1 mentor op 10 jongeren gaf vrijwel geen effect. Advies: **1 mentor op 2 jongeren, maximaal 3**. Ook willekeurige traits en andere attributen kunnen meekomen, wat een risico is. Jongeren die al Resolute of Model Citizen zijn, winnen er weinig bij ([FM-Arena mentoring-thread, 2024](https://fm-arena.com/thread/13314-ideal-mentoring-setup/)) [OUD, waarschijnlijk FM24].
- **De mentor:** Determination 14+, hoge Professionalism, de status Squad Leader of "highly influential", leeftijd 28-33, en bij voorkeur iemand die speelt. Jongeren van **18-20** zijn het gevoeligst, van 21+ veel minder. Evalueer elke ongeveer 6 maanden ([fmultimate](https://fmultimate.com/fm26-mentoring-guide/)) [FM26-zwak]. Mentees zijn doorgaans jonger dan 24 ([FM Dossier](https://fmdossier.dev/guides/personality-and-development)).
- **Spelers met een negatieve invloed:** houd spelers met lage Determination of de persoonlijkheid Unambitious weg uit groepen met jongeren. Wissel de groepen elke paar maanden ([Operation Sports](https://www.operationsports.com/football-manager-26-how-to-develop-young-players/)) [FM26].
- **Selectieopbouw:** neem 3 mentoren in het eerste elftal op, één per linie ([JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html)) [FM26].

---

## 9. Spelers tevreden houden

[FM26]-bronnen: [SI run-in](https://www.footballmanager.com/the-dugout/mastering-end-season-run-fm26), [Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/), [SI Mobile-handleiding over Dynamics](https://community.sports-interactive.com/sigames-manual/football-manager-mobile-2026/your-team-r5248/).

| Thema | Wat de bot doet |
|---|---|
| Monitoren | Ga wekelijks naar **Squad → Dynamics → Happiness**, sorteer op stemming en open elke speler met de status Content, Slightly Happy of Unhappy om zijn redenen te lezen ([Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/)). |
| Oorzaken | Speeltijd ten opzichte van de **Agreed Playing Time**: een groot verschil maakt een speler boos. Verder gebroken beloftes, contract, transferwens, resultaten, verkeerde teambesprekingen en te zware training ([Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/), [footballgpt](https://footballgpt.co/fm/fm-morale) [FM26-zwak]). |
| Speeltijd aanpassen | Via het Actions-menu van de speler → Agreed Playing Time. Bespreek het **vroeg** en verlaag of verhoog zijn status naar wat je echt geeft. |
| Beloftes | Beloof alleen wat je kunt waarmaken. Elke belangrijke speler moet een realistische route hebben naar de minuten die je hem beloofde ([Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/)). **Bug:** de voorbereidingsbelofte "speel jongeren" kan senioren ontevreden maken, ook als je hem nakomt ([SI-bug r42168](https://community.sports-interactive.com/bugtracker/1644_football-manager-26-bugs-tracker/1884_player-staff-interactions-happiness-appointments-team-meetings/players-become-unhappy-promise-to-play-youngsters-not-keptwhen-it-was-r42168/)). **Doe die belofte dus niet.** |
| Hiërarchie | Houd de aanvoerder en de team leaders tevreden, want hun onvrede verspreidt zich snel. Zet invloedrijke spelers **niet** op de transferlijst ([SI run-in](https://www.footballmanager.com/the-dugout/mastering-end-season-run-fm26), [Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/)). |
| Sociale groepen | De Dynamics-pagina toont een Core Group, Secondary Groups en Other Groups. Nieuwe spelers zitten vaak in die laatste twee. Let op dissidente facties vóór je transfers doet ([SI Mobile](https://community.sports-interactive.com/sigames-manual/football-manager-mobile-2026/your-team-r5248/), [SI FM23-handleiding](https://community.sports-interactive.com/sigames-manual/football-manager-2023/your-squad-team-report-and-dynamics-r4727/) [OUD]). Veel aankopen kort na elkaar verlagen de cohesie ([Passion4FM](https://www.passion4fm.com/master-football-manager-26-proven-hints-tips-to-elevate-your-game/)). |
| Positieve interacties | Prijs een speler bij een gemiddeld cijfer van ongeveer 7,5 of hoger en bij goed gedrag, maar doe het niet te vaak. Prijs ook in de media. Houd teambesprekingen over de doelen, vooral vóór de slotfase van het seizoen. |
| Training | Team Bonding (cohesie, teamwork en tevredenheid) en Community Outreach in het schema. Neem coaches met hoge Motivation en Mental Coaching ([SI run-in](https://www.footballmanager.com/the-dugout/mastering-end-season-run-fm26)). |
| Hardnekkige onvrede | Is het probleem opgelost maar blijft de speler ontevreden? Wacht een paar dagen, controleer de redenen opnieuw en voer het gesprek nog eens. Prijs hem eventueel of bied een nieuw contract aan ([Steam](https://steamcommunity.com/app/3551340/discussions/0/561409322576264613/)) [anekdotisch]. |
| Ontevreden reservespeler | Prijs zijn professionaliteit, stel een verhuur voor, of verkoop hem als hij zijn rol niet accepteert ([footballgpt](https://footballgpt.co/fm/fm-morale)) [FM26-zwak]. |

---

## 10. Staf

### 10.1 Trainingscategorieën in FM26 [FM26]
Volgens [FMScout FM26 best coaches](https://www.fmscout.com/a-football-manager-2026-best-coaches.html) zijn er 11 categorieën:
- **Defending:** Tactical en Technical
- **Possession:** Tactical en Technical
- **Attacking:** Tactical en Technical
- **Goalkeeping:** Shot Stopping, en Handling & Distribution
- **Fitness:** Strength en Quickness
- **Set Pieces**

Een coach krijgt alleen volle sterren als hij aan **één categorie tegelijk** is toegewezen. Voor keepers zijn dus 2 coaches nodig, en voor fitness ook 2 (zelfde bron).

**Staf-attributen worden in FM26 als woorden getoond in plaats van getallen** ([Passion4FM best coaches](https://www.passion4fm.com/football-manager-best-coaches/)). De vertaling naar getallen:

| Woord | Waarde |
|---|---|
| Elite | 20 |
| Outstanding | 18-19 |
| Very Good | 15-17 |
| Good | 12-14 |
| Average | 10-11 |
| Competent | 7-9 |
| Reasonable | 4-6 |
| Unsuited | 1-3 |

Dit is belangrijk voor de OCR van de bot.

### 10.2 Welke attributen tellen per categorie
**De FM26-formule is niet openbaar.** Rekentools zoals [fm-tools](https://fm-tools.vercel.app/coaches) gebruiken formules uit eerdere versies, en volgens die tool zijn de formules in FM22 veranderd.

Koppeling van attributen aan categorieën ([Passion4FM](https://www.passion4fm.com/find-best-coaches-in-football-manager/) [OUD/onduidelijke versie], [Passion4FM FM26](https://www.passion4fm.com/football-manager-best-coaches/)):

| Categorie | Hoofdattribuut | Tweede attribuut | Plus |
|---|---|---|---|
| Defending – Tactical | Defending | Tactical | DDM |
| Defending – Technical | Defending | Technical | DDM |
| Attacking – Tactical | Attacking | Tactical | DDM |
| Attacking – Technical | Attacking | Technical | DDM |
| Possession – Tactical | Mental | Tactical | DDM |
| Possession – Technical | Mental | Technical | DDM |
| Fitness (Strength / Quickness) | Fitness | – | DDM (Passion4FM adviseert Fitness van minimaal 17) |
| Goalkeeping | GK Shot Stopping, of GK Handling + GK Distribution | – | DDM |
| Set Pieces | Set Pieces (plus Tactical en Technical, volgens [FMWorkbench](https://www.fmworkbench.com/)) | – | – |

**DDM** staat voor Determination + Level of Discipline + Motivating. In FM26-termen zijn dat Determination, Authority en Motivation ([Passion4FM FM26](https://www.passion4fm.com/football-manager-best-coaches/)).

- **Oude formule** ([Steam/SI-forum](https://steamcommunity.com/app/624090/discussions/0/1489992080504916010/), [FMScout FM14](https://www.fmscout.com/a-staff-attributes-and-training-ratings-explained.html)) [OUD]:
  - Score = hoofdattribuut × 6 + tweede attribuut × 3 + (D + D + M) × 2. Het maximum is 300.
  - Voor Fitness: Fitness × 9 + DDM × 2.
  - Sterren = score/60 + 0,5. **5 sterren vraagt een score van ongeveer 270 of meer**, bijvoorbeeld hoofdattribuut 19, tweede attribuut 16 en DDM-som 54 (alle drie ongeveer 18).
- **Praktisch voor de bot:** zoek coaches met een hoofdattribuut van Outstanding of Elite, een tweede attribuut van Very Good, en Determination, Authority en Motivation op Very Good of hoger. Controleer daarna de getoonde sterren in het spel. Die sterren zijn leidend.

### 10.3 Aantal coaches en werklast
- **Werklast:** houd die per coach op **Light of Average**; Heavy verlaagt de kwaliteit van de sessies ([JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html)) [FM26]. In de voorbereiding kan de staf overbelast raken; wijs dan tijdelijk anders toe (zelfde bron).
- **Aantal:** minimaal 5 coaches (1 keeper, 1 fitness, 3 algemeen) en idealiter één hoofdcoach per categorie. Vul alle plekken die het bestuur toestaat en vraag in een bestuursvergadering om meer ([Passion4FM](https://www.passion4fm.com/find-best-coaches-in-football-manager/)) [OUD]. Met 11 categorieën in FM26 kom je op **11 coaches of meer** voor volle sterren overal.
- **Twee coaches per categorie** halveert de werklast ([Passion4FM](https://www.passion4fm.com/find-best-coaches-in-football-manager/)). Een "overall" coach kan meerdere categorieën lichter maken ([Passion4FM FM26](https://www.passion4fm.com/football-manager-best-coaches/)).

### 10.4 Overige staf
| Rol | Belangrijkste attributen | Bron |
|---|---|---|
| Scout | Judging Player Ability en Judging Player Potential, ≥15 op topniveau | [FMScout](https://www.fmscout.com/a-staff-attributes-and-training-ratings-explained.html) [OUD] |
| Physio | Physiotherapy; neem minimaal 3 goede physios | idem [OUD] |
| Sports Scientist | Sports Science [eigen kennis]. Taak: blessurepreventie en conditiebeheer | [JonasMorais](https://www.fmscout.com/a-fm26-training-guide-and-schedules-by-jonasmorais.html) [FM26] |
| Head of Youth Development | **Persoonlijkheid en Professionalism (≥17)**, een voorkeursformatie van 4-2-3-1, Working with Youngsters en Determination. JPA en JPP zijn omstreden. | §6.2; [SI-forum](https://community.sports-interactive.com/forums/topic/572255-head-of-youth-development-attributes/); [FMProjects](https://fmprojects.substack.com/p/youth-intake?open=false) |
| Assistant Manager | Man Management, Working with Youngsters en Tactical Knowledge (voor het advies vóór de wedstrijd) | [FMScout](https://www.fmscout.com/a-staff-attributes-and-training-ratings-explained.html) [OUD] |
| Director of Football | DDM en de beoordelingsattributen JPA en JPP | idem [OUD] |
| Set Piece Coach | Set Pieces. In FM26 kun je ook als bondscoach een set-piece-coach aanstellen. | [SI international](https://www.footballmanager.com/the-dugout/tips-international-management-fm26) [FM26] |

**Persoonlijkheid van stafleden.** Stafleden hebben ook verborgen persoonlijkheidswaarden; dat blijkt uit de HoYD-test in §6.2. Een staflid met de persoonlijkheid Model Citizen of Professional en hoge Determination is vooral bij de HoYD van belang, omdat die persoonlijkheid op de jeugdlichting overgaat. Bij coaches telt Determination mee in de sterren via DDM. Voor andere rollen is geen bron gevonden die een effect van de persoonlijkheid aantoont.

---

## 11. Waar weinig betrouwbare FM26-informatie over is

- **Instellingen van de toptactieken:** die staan bij FM-Arena alleen in screenshots en .fmf-bestanden. Als tekst zijn alleen de spelersinstructies en de testcijfers beschikbaar. Er bestaat geen FM-Arena-test van een 4-2-3-1 die specifiek op balbezit is gericht.
- **Quick Pick:** er is geen officiële, volledige lijst van opties gevonden. Uitlezen in het spel is nodig.
- **Naturalisatie:** de interne FM26-regels zijn niet gedocumenteerd. Het is onbekend of FM de FIFA-uitzondering van 2020 modelleert, en of er een "Eligibility"-tabblad bestaat.
- **Drempels voor persoonlijkheden:** de bekende tabel komt uit 2022. Er zijn geen FM26-specifieke drempels gevonden.
- **Formules voor coachsterren:** niet openbaar voor FM26. Alleen oude formules (6/3/2 + DDM) zijn beschikbaar.
- **Mentoring in FM26:** alleen commerciële gidsen en een FM-Arena-thread uit de FM24-periode.
- **Onderhandelen met agenten:** geen concrete beschrijving van verschillen met FM24.
- **Veel FM26-"gidsen"** (footballgpt.co, fm26tactics.com, fmultimate.com) gebruiken FM24-terminologie, zoals duties, Mezzala, "Get Stuck In" als losse knop en "Counter-Press: Always". Ze zijn waarschijnlijk deels automatisch gegenereerd en zijn hier alleen als zwak bewijs gebruikt.
- **Bronnen die niet te lezen waren:** de SI-forums gaven vaak een 403-fout, sortitoutsi deels ook. Een paar draden daar, zoals "My Journey to making the 4-2-3-1 Work in FM26", zijn dus niet inhoudelijk gelezen.
