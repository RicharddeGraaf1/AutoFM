# Fable-handoff — bouwpunten uit de meespeel-/validatiesessies

Dit bestand is de overdracht van Sonnet (meespeelsessies) naar Fable
(architectuur-/bouwsessies). Kopieer de relevante sectie(s) als prompt naar
Fable, of laat Fable dit bestand direct lezen. Verwijder een sectie zodra
Fable 'm heeft opgepakt (of verplaats naar het "Afgehandeld"-kopje onderaan).

---

## 0. PRIORITY — schaalnormalisatie is hoogte-only; bij een smaller venster zakt `sim_ja` door de drempel en "komt Instant Result niet op gang" (2026-08-24)

Trace: `logs/trace/r20260824_203149`, **tick 7**. Bewijsscreenshot:
`logs/screens/20260824_203331_szn_meld.png`.

Melding was `✋ Instant Result komt niet op gang (2 pogingen zonder echte
start)`. Richard keek mee en zag wat de bot niet zag: er stond **gewoon een
extra tussendialoog** open. Het screenshot bevestigt het — de bekende
scherpte-waarschuwing:

> **Team Selection** — "Max Huiberts is lacking in match sharpness and may
> struggle to see out the match. **Proceed with simulate match?**" [Yes] [No]

Dus precies het venster waar `sim_ja` voor bestaat. De trace laat zien
waarom hij 'm niet pakte — `sim_ja` scoorde **0.675** tegen drempel 0.80, zes
polls achter elkaar, terwijl `instant_result` al die tijd op 0.90 bleef staan
(= Team Selection nog in beeld) → "dialoog geklikt maar Team Selection staat
er nog na 12s".

**Wortel: het venster is smaller geworden en de normalisatie vangt dat niet.**
Uit de trace-frames (`frame.px` / `frame.schaal`):

| run | frame na normalisatie | schaal |
|---|---|---|
| r20260824_181533 (ronde 4) | **1936**×1048 | 1.00 |
| r20260824_202336 (ronde 5) | **1851**×1048 | 1.0458 |
| r20260824_203149 (ronde 6) | **1851**×1048 | 1.0458 |

`grab()` normaliseert op **hoogte** naar `REF_HOOGTE` 1048. Dat lukt — de
hoogte klopt in beide gevallen — maar de **breedte** komt op 1851 uit in
plaats van de 1936 waarop alle targets gemaakt zijn. De aspectverhouding is
dus veranderd, en dan zakt élk target een stukje:

| target | ronde 4 (1936 br.) | ronde 6 (1851 br.) | drempel |
|---|---|---|---|
| `instant_result` | 1.00 | 0.90 | 0.80 |
| `quick_pick` | 1.00 | 0.909 | 0.90 |
| `confirm` | 1.00 | 0.899 | 0.80 |
| `sim_ja` | 0.969 | **0.675** | 0.80 |

De daling is systematisch (~0.10 over de hele linie), geen toeval. De drie
grote targets houden het net vol boven hun drempel; `sim_ja` is klein en
weinig onderscheidend en valt er als enige doorheen. `quick_pick` staat met
0.909 tegen drempel 0.90 trouwens ook op het randje.

Dit is dezelfde faalfamilie als de 1936×1096-kwestie van 22/8 (zie
MEESPEELSESSIE.md: "bij een venster van 1936×1096 zakten confirm/quick_pick/
instant_result onder de drempel — dát was de wortel van de 'onderling
duel'-meldingen bij gewone wedstrijden en van de niet-startende Instant
Result"). De toen gebouwde fix normaliseert alleen de hoogte en dekt dus
alléén het geval waarin de aspectverhouding gelijk blijft. Zodra de breedte
meebeweegt — zoals nu — is het probleem terug, met exact hetzelfde symptoom
en dezelfde misleidende melding.

Richtingen (aan de bouwsessie): normaliseren op beide assen naar de
referentie-afmeting, of de targets multi-schaal matchen, of per target de
drempel relateren aan de gemeten afwijking van de referentiebreedte. Wat de
keuze ook wordt: de melding "Instant Result komt niet op gang" is hier
misleidend — als `instant_result` zichtbaar blijft én er staat een
onherkende modale dialoog overheen, is "ik zie een dialoog die ik niet ken"
de eerlijkere tekst, en meteen bruikbaarder voor de handoff.

**Directe workaround voor Richard**: het FM-venster weer op de breedte
zetten waarop de targets gemaakt zijn (genormaliseerd 1936×1048). De
runbook-regel "houd de venstergrootte stabiel" blijkt dus niet alleen een
performancetip maar een correctheidsvereiste.

---

## 0. OPEN — de fallback-uitslagroute laat geen enkel spoor na in de trace (2026-08-24)

Trace: `logs/trace/r20260824_205001`, **tick 31**.

Op t31 werd de uitslag van wedstrijd #2 gelezen — de console zegt
`⚽ uitslag gelezen: PEC Z... 2-3 Ajax (oké)` — maar het trace-record van
diezelfde tick vermeldt er niets over:

- `"tak": "overig"`, `"reden": "restgroep: hoek-knop drukken"`
- `"prechecks": {}` — leeg, terwijl het schema `uitslag_scan` voorziet
- `acties`: alleen de hoek-klik; **geen flowstap** voor het uitslag-lezen
- alleen indirect zichtbaar in `staat`: `wedstrijd_net_gestart` van true naar
  false en `scum_scans` op 1

Ter vergelijking: de **fixture-route** logt wél netjes
(`flowstap uitslag/fixture` met `resultaat`, `score`, `club`, `slecht` — zie
r20260824_181533 t16). De **naam-/tegel-route** die hier vuurde doet dat niet.

Waarom dat uitmaakt: precies dit is het pad dat op 24/8 een verkeerd oordeel
gaf. Bij een goede uitslag geeft de route `False` terug en valt de tick door
naar de restgroep, dus in de replay lijkt het alsof er niets gebeurde. Zou
deze route morgen een onterecht "verlies" produceren en een herlaad starten,
dan staat er in de trace geen score, geen gelezen regel en geen club — de
reconstructie is dan weer forensiek op screenshots, wat de tracer nu juist
moest wegnemen. Voorstel: dezelfde `flowstap uitslag/<route>` (naam, tegel)
en `prechecks.uitslag_scan` invullen op elke uitgang van `beoordeel_uitslag`,
óók bij "oké → doorklikken" en bij "niets gevonden".

Bijvangst uit dezelfde ronde, ter informatie: het venster stond op
**1813×1048** genormaliseerd (schaal 1.0677), dus nóg verder van de
referentie 1936 dan ronde 6. De marges zijn navenant krap — `confirm` piekte
op **0.828** (drempel 0.80) en `quick_pick` op **0.931** (drempel 0.90). De
eerste IR-poging faalde dan ook (`beste confirm 0.43, sim_ja 0.51`); de nieuw
toegevoegde retry ving 'm op en wedstrijd #1 startte alsnog. De retry werkt
dus, maar hij maskeert wel hoe dun de marge is geworden.

---

## 0. VRAAG — mag de hoek-knop "Confirm Transfer" geklikt worden? (2026-08-24)

Trace: `logs/trace/r20260824_205925`, **t52-t54**. Screenshot:
`logs/screens/20260824_210718_szn_meld.png`.

Het gedrag was hier **goed**, dit is een vraag vooraf, geen bug. Wat er
gebeurde:

- **t52**: hoek-knop met label `confirm transfer` → default-allow dispatch
  klikt 'm (`door (hoek_confirm transfer)`, effect: scherm veranderde). Op dit
  scherm navigeerde dat alleen naar het bericht.
- **t53**: `prechecks: {"response_required": true}`, tak `response_required`,
  reden "rode keuzebalk zonder bekende voorkeur" → `✋ Response Required-balk
  zonder bekende voorkeursoptie — kies jij even?` en verder **niets
  aangeraakt**.
- **t54**: nog steeds gepauzeerd, geen kliks.

Het bericht was "Ali Tuna set to sign for Alanyaspor" (uitgaande transfer bij
FC Twente) met de knoppen **Accept / Delay Transfer / Cancel / Delegate
'Finalising player sales for FC Twente' to Rob Boudrie**. Geen daarvan staat
in `response_required.voorkeur` (`send to specialist`, `leave to physio`,
`decline`), dus de balk viel terecht door naar de pauze. Daarmee bleef de
guardrail `nooit_handelen_buiten_transferraam` netjes overeind — precies zoals
bedoeld.

De vraag zit in t52. `BLOKKEER_LABELS` is `("attend", "instant result",
"kick off", "start")`; **"confirm transfer" staat er niet bij**. Hier deed de
klik niets ergs, maar het label noemt letterlijk een commiterende
transferactie — het enige wat de guardrails onvoorwaardelijk verbieden. Als
die hoek-knop op een ánder scherm wél direct bevestigt in plaats van
navigeert, dan doet de bot een transfer buiten het raam om, en dat zou pas
achteraf opvallen.

Twee dingen aan de bouwsessie: (1) uitzoeken of "Confirm Transfer" ooit
direct commit i.p.v. navigeert; (2) zo ja (of bij twijfel) het label op de
blacklist zetten — de kosten zijn nihil (de RR-balk eronder handelt het toch
al af of pauzeert), het risico van niet-blokkeren is een onomkeerbare
transfer.

Los daarvan een beslissing voor Richard, niet voor de bouwsessie: moet dit
berichttype überhaupt automatisch afgehandeld worden? Er zit een
**Delegate**-knop bij die precies in de delegatie-first-koers past, maar
"transfers doet de bot niet" is een harde afspraak. Zolang daar geen
uitspraak over ligt, is de huidige pauze het juiste gedrag.

---

## 1. OPEN — traagheidsdip van ~30 min in de validatierun, daarna weer normaal (2026-08-24)

**Bijgesteld na ronde 5** — mijn eerste formulering ("tick duurt 24-32 s")
suggereerde een staande eigenschap. Dat is het niet: het was een venster van
ongeveer een half uur. Alle traces naast elkaar:

| run | tijd | ticks | s/tick | som `overgeslagen` |
|---|---|---|---|---|
| r20260823_192742 | 23/8 19:27 | 71 | 6.8 | 1 |
| r20260823_193944 | 23/8 19:39 | 55 | 7.8 | 3 |
| r20260823_195601 | 23/8 19:56 | 57 | 10.7 | 80 |
| r20260824_174921 | 24/8 17:49 | 15 | **31.7** | 0 |
| r20260824_175823 | 24/8 17:58 | 21 | **23.8** | 0 |
| r20260824_180656 | 24/8 18:06 | 21 | **24.0** | 0 |
| r20260824_181533 | 24/8 18:15 | 17 | **26.9** | 0 |
| r20260824_202336 | 24/8 20:23 | 55 | 8.8 | 1 |

De vier rondes tussen 17:49 en 18:15 liggen 3-4× boven de normaalwaarde;
ronde 5 (20:23) zit er weer netjes op, met dezelfde code. `overgeslagen` is
in dat venster 0, dus het ging niet op aan frame-diff-skips — de tijd zat
binnen de tick. Uitschieter r1 t1 = 183 s is de praise-flow met 4 spelers,
verklaarbaar.

Oorzaak niet vastgesteld. Omdat het zichzelf herstelde zonder codewijziging
is machinebelasting buiten AutoFM net zo goed een kandidaat als iets in de
lus — met één run per conditie valt dat niet te scheiden. Geen dringend
actiepunt dus; wel de tabel bewaren als ijkpunt. Komt de dip terug, dan is
sinds Afgehandeld 51 (wachtpaden tellen mee mét reden) in één replay te zien
of het wachten of rekenen is.

---

## 1. Capture pakt soms een ander venster (2026-07-25)

Live gezien in de seizoenslus: één hoek-klik heette
`hoek_leefomgeving.py_extrawetgevi` — duidelijk geen FM-tekst, maar tekst uit
een ander venster van Richard (een Python-bestand van een ander project).
Klikte door zonder schade (positie klopte toevallig niet met iets
gevaarlijks), maar had fout kunnen gaan.

Oorzaak (bevestigd door Richard: "was per ongeluk een ander venster"):
`autofm/perception/capture.py::window_region()` vindt alleen de
schermcoördinaten van het FM-venster (Win32 `EnumWindows`/`GetWindowRect`).
`grab()` doet daarna een kale coördinaat-screenshot via `mss` op die
rechthoek — puur pixels op een schermlocatie, niet gekoppeld aan het
FM-vensterhandle zelf. Als een ander venster op dat moment zichtbaar over
diezelfde coördinaten ligt (bv. Richard sleept/plaatst een ander venster
overlappend met FM), vangt `grab()` gewoon wat daar op dat moment staat.
De comment in `window_region()` ("zo kijken we alléén binnen FM") klopt dus
niet meer zodra er overlap is.

Richards voorstel (eerste voorkeur, simpel): alleen classificeren/handelen
als FM daadwerkelijk het **voorgrondvenster** is — niet alleen "ergens
zichtbaar op het scherm" (wat `window_region()` nu checkt), maar actief
gefocust (`capture.foreground_title()` bestaat al en wordt nu alleen vlak
vóór een klik gebruikt via `klik_indien_voor()`/`fm_voor()`, niet vóór de
classificatie/OCR-stap zelf). Voorstel: die check naar vóór de
`clf.classify(img)`-aanroep in de hoofdlus trekken (net als `regio is None`
nu al een `continue` triggert), zodat een overlappend ander venster nooit
eens geclassificeerd/erop gereageerd wordt.

Alternatief (grondiger, meer werk): i.p.v. een coördinaat-screenshot een
**vensterspecifieke capture** doen (Win32 `PrintWindow` of BitBlt op het
FM-vensterhandle rechtstreeks) — dan maakt overlap door andere vensters
sowieso niet meer uit, ook niet als FM toevallig niet de voorgrond heeft.
Ingrijpender wijziging in `capture.py`; alleen de moeite waard als de
simpele voorgrond-gate in de praktijk niet genoeg blijkt.

---

## Capture compleet: periodiek prijzen (rating > 8.0) op Individual Training (2026-07-25)

Volledige klikflow gevangen via `autofm grab-session` (Richard, F9), getest
op **zowel Ajax als FC Twente** (inclusief uitgeleende Ajax-talenten die bij
Twente meetrainen — die rijen hebben een extra "Ajax"-labeltje + klein
icoontje in de spelerslijst, zie `grab_18.png`). Screenshots:
`assets/screens_raw/grab_11.png` t/m `grab_21.png`.

Flow:
1. **grab_11 / grab_18**: `Squad > Training > Individual Training`. De lijst
   staat (in beide gevallen) al gesorteerd op **Rating aflopend** — geen
   extra sorteerstap nodig, gewoon van boven naar beneden lezen tot de
   rating ≤ 8.0 is.
2. **grab_12**: klik op een speler-rij (links) om 'm te selecteren
   (highlight paars) — rechts verschijnt zijn profiel.
3. Rechtsonder in de rechterkolom (los paneel, apart van het middenscherm)
   staat de knop **"Praise Training/Development"** (en ernaast "Criticise
   Training/Development" — niet gebruiken).
4. **grab_13 / grab_19**: klik erop → opent een **Quick Chat**-modal
   (breadcrumb `Squad > Individual Training > Quick Chat`) met 1-2
   gegroepeerde categorieën antwoordopties (bv. "Training Level":
   "You've done really well in training recently, keep going!" / "I think
   you're developing really well right now, keep it up!"; soms ook "New
   Role" als de speler recent een rol leerde). Kies een optie.
5. **grab_14/15 / grab_20/21**: speler reageert positief (Happiness/
   Relationship-cijfers gaan omhoog, Body Language → Very Happy/Encouraged),
   modal toont nu een **"End Chat"**-knop (kruisje) om te sluiten en verder
   te gaan naar de volgende speler.

Randgeval om met Richard te bespreken: **grab_18** toont Zlatan Ibrahimović
op precies **8.00** — is de regel ">8.0" strikt (Ibrahimović dus NIET
prijzen) of bedoelde Richard "≥8.0"? Navragen voor implementatie.

Nodig om te bouwen: net als bij de scouting-flow (zie boven) een
meerstaps-interactie (rij selecteren → knop in aparte rechterkolom → modal
met keuze-opties → sluiten), maar dit keer geen contextmenu — gewone clicks.
Herbruikbaar patroon met `kies_team_talk`/`kies_persco_optie` voor de
optie-keuze binnen de Quick Chat-modal zodra die openstaat.

---

## 1. Capture compleet: "Scouting Finished" → speler terug de pool in voor 4 wedstrijden (2026-07-25)

Volledige klikflow gevangen via `autofm grab-session` (Richard, F9 op elk
stap-moment). Screenshots: `assets/screens_raw/grab_04.png` t/m `grab_07.png`
(01-03 zijn het "Scouting Finished"-bericht zelf, ongewijzigd, zie ook
`logs/screens/*inbox*` voor bekende voorbeelden van dat berichttype).

Flow:
1. **grab_04**: **rechtsklik** op de spelersnaam ("Andrés Iniesta") — dat is
   een hyperlink in de berichttekst zelf (`I have now finished scouting
   [Andrés Iniesta].`) — opent het contextmenu op die positie. Bevestigd
   door Richard: het moet echt een **rechtsklik** zijn — een **linkerklik**
   op diezelfde link navigeert i.p.v. dat naar het spelersprofiel (dus
   `Actor` moet hier expliciet right-click ondersteunen/gebruiken, niet de
   gebruikelijke left-click).
2. **grab_05/06/07**: in dat contextmenu: `Report` (submenu) →
   `Assign to Scouting Pool` (submenu) → **`For 4 Matches`** (dit is exact
   Richards regel uit MEESPEELSESSIE.md: "speler dan nog 4 wedstrijden
   scouten"). grab_06/07 tonen "For 4 Matches" al gehighlight (paars) —
   dat was het daadwerkelijke klikdoel.

Het contextmenu heeft ook bovenliggende directe opties (`Scout Player (Any
Scout - For 1 Week)`, `Fully Scout (Any Scout - Until Extensive
Knowledge)`), maar de gevraagde regel loopt via de geneste
`Report → Assign to Scouting Pool → For 4 Matches`-route, niet via die
snelkoppelingen.

Nodig om te bouwen: dit is een **geneste contextmenu-interactie**
(rechtsklik/klik op linktekst → 3 niveaus submenu → uiteindelijke klik),
dus zwaarder dan de bestaande `_vind_optie`/`_groepeer_rijen`-patronen die
uitgaan van platte, gelijktijdig zichtbare tekstregels. Nieuwe
perceptie-/actie-logica nodig: (a) de spelersnaam-link in een
"Scouting Finished"-bericht lokaliseren (OCR + regel "I have now finished
scouting <naam>" oid, of gewoon de enige onderstreepte/highlighted tekst in
de berichttekst), (b) er klikken, (c) de menu-cascade stap voor stap
volgen (elk submenu verschijnt na hover/klik op het vorige, met een korte
render-delay — zie de tijdstempels tussen de grabs voor een indicatie van
hoeveel tijd FM nodig heeft per stap).

---

</details>

## Niet doen (geldt voor alle punten)

- Geen `--stuur`/drag-automatisering activeren — advies-only totdat Richard
  het los goedkeurt.
- Geen wijzigingen aan de team-talk-logica (gefixt 2026-07-21: volledige
  uitdrukkingen zoals "i'm pleased" i.p.v. kale woorden).

---

## Afgehandeld

52. **"Instant Result komt niet op gang" was een rasterisatie-probleem, geen
    schaalprobleem** — gefixt 2026-08-24 (Fable), handoff-punt 0. De
    waarneming klopte precies (sim_ja 0.675 bij drempel 0.80, zes polls
    lang, terwijl er gewoon een scherpte-dialoog openstond), **de
    diagnose niet** — en dat is belangrijk, want de voorgestelde richting
    (normaliseren op béíde assen) zou het erger hebben gemaakt.
    Wat er werkelijk speelt: het venster was niet smaller maar **hoger**
    (1936x1096). `frame.px` toont 1851x1048 omdat dat het *genormaliseerde*
    beeld is — FM schaalt zijn UI met de hoogte, dus bij 1096 px rendert
    hij 4,58% groter en blijft er in logische eenheden 1851 px breedte over.
    De aspectverhouding is dus niet kapot; hem naar 1936 terugrekken zou elk
    element 4,6% horizontaal uitrekken en álle scores verlagen.
    Nagemeten wat het wél is: (a) herbemonstering kost maar **0,03**
    (grab_43 op- en afgeschaald: 1.000 → 0.974), dus dat verklaart 0,675
    niet; (b) de knop is in beide frames **even groot** (57x30) en heeft
    dezelfde kleur (hue 134, sat 183, val 223); (c) het verschilbeeld laat
    zien dat alle afwijking in de **letters** zit: het woord "Yes" is ~4%
    kleiner gerasterd. Vectorvormen schalen continu mee, lettergroottes
    springen in hele punten — dus na normalisatie klopt de doos en de tekst
    niet. Daarom raakt dit vooral kleine, tekstrijke targets: `sim_ja`
    (57x30, bijna alleen tekst) valt door de drempel, terwijl
    `instant_result` (152x32, meer doos dan tekst) op 0,90 blijft.
    Fix langs de bestaande weg: **`assets/targets/sim_ja__2.png`** gecropt
    uit het bewijsframe. Score nu **1.00 op béíde venstermaten**, en 0 valse
    treffers op 60 willekeurige frames. Let op: het `__2`-mechanisme is
    hiermee weer een *schaalvariant*-mechanisme — dat is precies waar het
    voor bedoeld is.
    **Melding rechtgezet**: "Instant Result komt niet op gang" → "Instant
    Result geklikt maar Team Selection blijft staan — waarschijnlijk een
    dialoog die ik niet herken". Het meegestuurde screenshot is nu dat van
    de dialoog zelf (voorheen het tick-frame), en de console logt de beste
    confirm-/sim_ja-score — zodat de volgende handoff meteen het knopbeeld
    én het getal heeft.
    **Nog open, klein**: `quick_pick` haalde 0.908 tegen drempel 0.90 — dat
    is te krap. Er is geen schone bron voor een variant (het enige
    1096-PNG-frame is gedimd door de modal, en JPEG-traceframes wil ik niet
    in de targetset). Vraag aan de meespeelsessie: maak bij een volgende
    ronde op dat vensterformaat een `grab-session`-opname van Team Selection
    zonder dialoog, dan komt er een `quick_pick__2` bij. Tot die tijd vangt
    de OCR-fallback (`vind_zin "quick pick"`) het op.
    **Richards workaround blijft de beste eerste maatregel**: venster op
    1936x1048 houden. De runbook-regel "houd de venstergrootte stabiel" is
    inderdaad een correctheidsvereiste, niet alleen een performancetip.

48. **Fixture-route las de wedstrijd van andere clubs — nu gekoppeld aan
    eigen navigatie** — gefixt 2026-08-24 (Fable), handoff-punt 0. De route
    rustte op "een fixture-lijst is per definitie van de eigen club". Die
    aanname is op een willekeurig scherm **aantoonbaar onwaar**, en het gat
    bleek breder dan het gemelde geval. Losgelaten op 48 frames gaf de route
    veertien oordelen, waarvan zeker vier onzin: `2-2 gelijk` uit een
    nieuwsartikel over Feyenoord, `0-1 verlies` uit de zin "Arsenal's defeat
    at the hands of Ajax was a...", `verlies 9-1` op een competitieoverzicht,
    en de gemelde Crvena 0-2 R.Madrid.
    Vier zeven ingebouwd, elk op meting: (a) **clubpoort** — een oordeel
    telt alleen als `actieve_club()` het eigen logo vindt (eigen schermen
    73/75, `breaking_news` 0/9); (b) **monochromie** — een resultaatbol is
    één kleur (hue-spreiding 0-4), een clubwapen niet (Crvena 178, Arsenal
    177), dus eis spreiding ≤ 12 en pixelgrens 600 → 250 (echte bollen
    87-183); (c) **twee clubs per regel** = speelrondelijst, geen eigen
    wedstrijd; (d) **"Fixture"-kop** boven de regel, anders is het geen lijst
    maar een verhaal. Resultaat: 13 van de 14 oordelen weg.
    **Het één dat overbleef was het beslissende bewijs**: een "Fixture
    Schedule"-widget in een *opposition report* — met eigen clublogo
    linksboven, keurige kop, één club per regel en een nette bol, maar het
    is de lijst van de tégenstander, met bollen vanuit diens perspectief.
    Uit pixels valt niet af te leiden wiens lijst je leest. Daarom draait de
    fixture-route sinds nu **alleen op een scherm dat de lus zelf heeft
    opgezocht** (`fixture_nav`, het cluboverzicht) in plaats van
    schermonafhankelijk. Dat is een gedragskeuze: de route is daarmee een
    tweede-lijns route geworden i.p.v. de primaire, en de tegel-scan doet
    weer het eerste werk. Richard mag dat terugdraaien; het staat hier zodat
    de afweging expliciet is — een gemiste scum is herstelbaar, een
    teruggedraaide overwinning niet.

49. **Twee constanten bestonden niet: `_SCUM_TEKST` én `SCUM_MAX_SCANS`**
    — gefixt 2026-08-24 (Fable), handoff-punt 2. Beide regressies uit de
    verbouwing van 23/8: gebruikt in de code, nergens gedefinieerd. Alleen
    bereikbaar in een run mét wedstrijd, dus `py_compile` en drie
    validatierondes waren groen en de vierde klapte om. `SCUM_MAX_SCANS`
    (=12) zat in `beoordeel_uitslag` en zou bij de eerstvolgende tegel-scan
    net zo hard gecrasht zijn — die stond nog niet in de handoff.
    `_SCUM_TEKST` dekt nu alle vijf statussen die de code schrijft
    (`nee/ja/bezig/mislukt/n.v.t.`, nagemeten). **Systematisch afgedekt** met
    `tools/naamcheck.py`: een `symtable`-check die in milliseconden elke
    naam vindt die nergens bestaat — schoon over 29 bestanden, negatief
    getest op een bewust kapot bestand. Draai 'm vóór een run.

50. **`fm_menu` matchte op de achtergrondfoto** — gefixt 2026-08-24
    (Fable), handoff-punt 1. Het 24x24-tandwiel had als enige klikbare
    target géén positie-box. Gemeten over 120 frames (1048 én 1096 px): het
    echte tandwiel zit altijd in de topbalk met score ≥ 0,945; de valse
    treffer zat op 0,81 in de studiofoto achter een breaking_news-paneel.
    Nieuw `BOX_FM_MENU` (topbalk) plus drempel 0,90; op het probleemframe
    zakt de score daarmee van 0,81 naar **0,459**. Let op voor de volgende
    ronde: op dat scherm is er hélemaal geen tandwiel, dus de herlaadflow
    kan er sowieso niet starten — als de fixture-route daar ooit terecht
    "verlies" zegt, moet de lus eerst wegnavigeren. Niet gebouwd, want dat
    is een aparte beslissing.

51. **Wachten op vensterfocus is niet langer onzichtbaar** — gefixt
    2026-08-24 (Fable), meetpunt B. `tracer.overgeslagen()` neemt nu een
    reden aan en telt per reden; de twee wachtpaden ("geen venster", "geen
    voorgrond") roepen 'm aan. In de replay staat er voortaan bv.
    `overgeslagen: 47 tick(s) (47x geen voorgrond)`, zodat "hij wachtte op
    mij" niet meer op "hij was traag" lijkt. Meetpunt A (24-32 s per tick)
    blijft open: dat is een OCR-meetronde, niet een fix.

47. **Fase 3: de logica staat nu op het scherm** — gebouwd 2026-08-23
    (Fable, `docs/TRACER_PLAN.md`). Nieuw `autofm/uitleg.py` met twee
    commando's. `autofm wat <screenshot.png> [--staat staat.json]` draait
    `FrameAnalyse` + `beslis()` op één beeld en schrijft een overlay naar
    `logs/uitleg/`: elk gezocht target met zijn score (groen ≥ drempel,
    róód eronder — inclusief *waarom* het niet meetelde), een kruis op het
    klikpunt en een tekstbalk met scherm, tak, reden en de echte
    schermcoördinaten. `--staat` speelt elke situatie na (bv.
    `{"wedstrijd_net_gestart": true}`). `autofm replay <trace-map>
    [--herbereken]` maakt van een echte run één `replay.html`: alle ticks
    doorbladerbaar (pijltjes/j/k, `n` = volgende tick met beeld), per tick
    het frame met dezelfde kaders en klikkruis als CSS-lagen uit de
    trace-data, plus acties, effect, meldingen en de staat-delta.
    **Geverifieerd**: klikpunt handmatig gecontroleerd op drie frames
    (Instant Result, de hoek-knop op een 1096px-frame — schaal 1,046, klik
    (1647,54) → (1722,56) op het scherm — en de Response Required-balk); in
    alle drie binnen de knop. Alle vier de bestaande traces renderen zonder
    fout, ook op een samengestelde run van 285 ticks (372 KB HTML, geen
    externe verwijzingen). Geen browser in deze sessie, dus de render-logica
    is uitgevoerd tegen een DOM-stub in node — visueel in een browser is
    niet getoetst.
    **Drie fouten die dit gereedschap meteen zelf opleverde**: (a) `raak` in
    de trace stond op "is er een beste match" i.p.v. "haalt de drempel",
    dus `raak: true` bij score 0.0 — de replay kleurde elk gemist target
    groen; gefixt in trace.py, oude traces worden bij het inlezen alsnog
    juist gezet (216 regels in één run). (b) `laatste_praise` ontbrak in de
    staat-snapshot, waardoor een herberekening ten onrechte een
    praise-ronde zag; toegevoegd. (c) Traces van vóór de meld-lijst-fix
    hebben `meld` als losse dict — de replay crashte daarop; nu
    gelijkgetrokken bij het inlezen.
    **Belangrijke beperking van `--herbereken`**: frames worden als JPEG
    bewaard en OCR is gevoelig voor compressie-artefacten (24 van ~125
    tokens verschilden al tussen twee JPEG-kwaliteiten). Een
    OCR-geclassificeerd scherm kan daardoor anders uitkomen dan tijdens de
    run — het verschil zit dan in het beeld, niet in de code. Daarom
    vergelijkt de tool de classificatie apart en meldt hij expliciet hoeveel
    ticks een andere tak hebben **bij gelijke classificatie**; alleen dat is
    een echt signaal. Scherper terugkijken kan via `trace.jpeg_kwaliteit`.
    De `raak`-fix is nagemeten met de replay-harness: 0 verschillen in
    scherm, tak, acties en meldingen, alleen `raak` klapt om (18 van 26
    ticks) — het gedrag van de lus is dus niet geraakt.
    `logs/replay_fase3.jsonl` is de actuele basislijn voor volgende
    refactors. Volgende: fase 4 (gecureerde gevallensuite + corpus-diff).

46. **Fase 2 van de tracer: waarneming én beslissing uit de closure**
    — gebouwd 2026-08-23 (Fable, volgens `docs/TRACER_PLAN.md`). `run_season`
    was één functie van ~1500 regels; wie wilde weten waarom er ergens
    geklikt werd, moest live meekijken, en elk validatiescript bouwde de
    logica na — en valideerde dus een kopie in plaats van de code die
    's avonds draait. Nu: **`autofm/perception/frame.py`** (`FrameAnalyse`:
    schaalnormalisatie, OCR-caches, `zoek`/`voortgang`/`vind_zin`,
    classificatie, plus de box-constanten en `REF_HOOGTE` als enige bron) en
    **`autofm/orchestrator/beslis.py`** (`beslis(analyse, staat, cfg)` →
    `Besluit(tak, actie, doel, reden, ...)`: modaal-vangnet → selectiepopup
    → uitslag-scan → Response Required → praise → persco → dispatch). De
    uitvoering — kliks, sleeps, flows, tellers, meldingen — blijft in
    `run_season`. Drie takken blijven bewust inline (`actie="tak_inline"`):
    de uitslag-scan (navigeert zelf), de INBOX-tak (persistente
    scouting-sets, valt intern door) en het Full-Time Report (lezen en
    herladen in één keten) — hun *trigger* zit wél in `beslis()`.
    **Bewijsmiddel**: `tools/replay_harness.py` draait 17 gecureerde frames
    deterministisch door de échte lus zonder FM, `tools/trace_diff.py`
    vergelijkt twee traces op classificatie, tak, kliks, zoekuitkomsten en
    meldingen. Resultaat over 26 ticks: het enige verschil is dat de
    restgroep nu ook een tak logt (`tak: None → "overig"`, 8 ticks) —
    identieke kliks, scores en meldingen.
    **Twee fouten die de diff ving en zonder dat vangnet stil waren
    gebleven**: (1) na de 1,2s bedenktijd van een onbekend scherm werkte de
    oude lus verder met de *oude* classificatie en het *nieuwe* beeld, dus
    het IR-vangnet werd daar niet opnieuw gewogen — een volledige
    herbeslissing had een net verschenen Instant Result-knop een wedstrijd
    kunnen laten starten waar de lus eerst gewoon doorklikte (zichtbaar als
    één extra `instant_result`-zoekactie; opgelost met `fase="restgroep"`);
    (2) bij een doorvallende uitslag-scan begon de tweede beslissing weer
    bovenaan, wat hetzelfde frame nog eens op modal en selectiepopup
    doorzocht — in deze replay start geen wedstrijd, dus de diff bleef
    daar groen: **een groene diff bewijst niets over paden die niet
    gedraaid zijn** (opgelost met `vanaf="uitslag_scan"`). `beslis()` doet
    aantoonbaar geen I/O (AST-check: alleen `FrameAnalyse`-methodes en
    built-ins). Afwijkingen t.o.v. het plan: TRACER_PLAN.md §9 punt 6-10.
    Volgende: één live-validatierun, daarna fase 3 (visuele replay).

45. **Uitslag komt nu uit de fixture-lijst i.p.v. van willekeurige schermen**
    — gebouwd 2026-08-23 (Fable, Richards voorstel). De oude route raapte
    uitslagen van elk scherm en moest clubnamen matchen; dat brak telkens
    opnieuw (afgekapte namen "FC Tw...", nieuwsproza met "Ajax" erin,
    ranglijstkolommen). De fixture-lijst is per definitie van de eigen club,
    dus naam-matching is overbodig, en FM zet er een gekleurde bol bij die
    exact de save-scum-vraag beantwoordt. Gemeten op echte frames: winst
    hue 57-65 (gevulde bol), gelijk 11-13 (halve bol), verlies 176-178 (hol
    rondje); een gehighlighte rij geeft hue ~130 met ~2640 px en wordt op
    dat pixelaantal afgevangen. Score en kleur controleren elkaar (X==Y moet
    "gelijk" zijn, anders geen besluit). Nieuw: `lees_laatste_fixture()` in
    uitslag.py — 5/5 correct op de testframes, inclusief de 1-1 die de oude
    route 12 scans lang miste. De oude scan blijft als vangnet; vindt die
    na 2 pogingen niets, dan navigeert de lus zelf naar Overview.
    **Meetfout onderweg gecorrigeerd**: een eerste sweep meldde 20% "geen
    bol". Dat was mijn crop, niet het signaal — bij een gelijkspel leest de
    OCR de halve bol mee ín het token ('00-0', '01-1'), buiten een crop die
    alleen links kijkt. Met de juiste regio: 37/37 bollen gevonden.
44. **Actieve club via het clublogo** — gebouwd 2026-08-23 (Fable): nodig
    voor het per-club gelijkspelbeleid. Tekst bleek onbruikbaar: de
    manager-dropdown kapt af, en bij "Richard de ..." (Ajax) verdwijnt de
    clubnaam volledig uit de kopbalk terwijl "dd(fctw..." (Twente) er net in
    past. Nieuwe targets `club_ajax` / `club_fctwente`, gezocht in
    BOX_CLUBLOGO: 1.00 op de eigen club, ≤0.43 op de andere. Geen match →
    None, en dan telt een gelijkspel niet als slecht (liever geen herlaad
    dan de verkeerde).
43. **Fase 1 van de beslis-tracer gebouwd** — 2026-08-23 (Fable, volgens
    `docs/TRACER_PLAN.md`): nieuw `autofm/trace.py` schrijft per verwerkte
    tick één JSONL-regel naar `logs/trace/<runid>/` met classificatie,
    pre-checks, gekozen tak, **alle zoekscores inclusief missers**, kliks
    (genormaliseerd én echt schermpunt), effect-verificatie, flowstappen en
    de beslissingsrelevante tellers; frames als JPEG bij melding/flowstap/
    dode klik/schermwissel (cap 250, ~45 MB per run, instelbaar via
    `trace:` in settings). 43 instrumentatiepunten in season_loop.py,
    gedrag van de lus ongewijzigd. Gemeten: 3,1 ms overhead per tick, een
    kapotte tracer degradeert naar no-op zonder de run te raken. De
    IR-keten (Quick Pick → Ctrl+S → Instant Result → Confirm → verificatie-
    polls → start) staat nu compleet in de trace — precies wat bij het
    Ajax-PSV-incident (#42) ontbrak. Afwijkingen t.o.v. het plan staan in
    TRACER_PLAN.md §9. Volgende: fase 2 (besliskern uit de closure).
42. **Ajax-PSV: Instant Result "komt niet op gang" ontleed + verificatie
    verlengd** — 2026-08-23 (Fable): de vier frames zijn doorgemeten en
    weerleggen de disabled-knop-lezing: op het 16:04-meldshot staat de
    IR-knop op template-score **1.00** (niet grijs/disabled; alle frames
    1936×1048, schaal uitgesloten), en het 16:17-meldshot toont de
    **Confirm-dialoog nog open met Confirm op 1.00**. De keten liep dus,
    maar strandde tussen Confirm-klik en echte start. Twee resterende
    hypotheses: (a) de start-verificatie van 2s is te kort — FM kan na
    Confirm seconden doorrekenen terwijl Team Selection nog zichtbaar is,
    waardoor een échte start als valse telt; (b) de Confirm-klik landde
    niet (voorgrond/timing). Quick-win gebouwd die beide afdekt: de
    verificatie kijkt nu tot **12s** (checks per 2s), en een dialoog die
    dan nog openstaat wordt alsnog geklikt ("Confirm/Yes (retry)"). Welke
    hypothese waar is kan uit vier losse screenshots niet bewezen worden —
    dat is precies de aanleiding voor het beslis-tracer-plan (zie
    dashboard/gesprek 23/8); de gevraagde grab-session-capture blijft
    welkom als het zich nogmaals voordoet.
41. **De herlaadflow strandde omdat er géén save geselecteerd was** —
    gefixt 2026-08-22 (Fable, het "extra bugje" uit hetzelfde punt): het
    `szn_scum_load`-screenshot toont het bewijs — alle radio-buttons leeg,
    rechterpaneel "Select a save to display information", en de Load-knop
    dus **disabled**. Gemeten: het `laad_load`-target scoort 0.766 op de
    grijze knop (net onder de drempel → "Load-knop niet gevonden") en 0.984
    zodra er een rij geselecteerd is. De aanname uit de capture van 25/7
    ("bovenste rij staat al voorgeselecteerd") gaat dus niet altijd op.
    Nieuw: de flow klikt eerst zelf de bovenste rij aan (gevonden via de
    "Name"-kolomkop, gevalideerd op zowel de nieuwe browser als grab_48),
    ververst het beeld, en doet dán pas de Game Date-verificatie en de
    Load-klik. Meteen ook de reden dat die datumcheck niets zei: het
    detailpaneel is leeg zolang er niets geselecteerd is.
38. **Nieuwsproza werd als uitslag gelezen → onterecht herladen** — gefixt
    2026-08-22 (Fable, prioriteitspunt): `Ajax had their midfield to thank
    on a cold and 0-3 Litmanen` haalde de scum-beslissing omdat de koppeling
    alleen eiste dat de tekst naast een score de clubnaam *als substring*
    bevatte. De tegel-scan van eerder die dag maakte zo'n toevalstreffer
    waarschijnlijker (die leest ook nieuwswidgets). Twee zeven in
    `_koppel_uitslagen()`: `_is_clubcel()` (cel ≤28 tekens én ≤4 woorden —
    een tabelcel is kort, een zin niet) en `_dekt()` (de clubnaam moet ≥45%
    van de cel beslaan: "Valencia<badge>" 0.89 ✓, "Ajax had their midfield…"
    0.13 ✗). Gevalideerd: de echte uitslag (Valencia 1-0 Ajax op
    breaking_news) wordt onveranderd gevonden, de prozaframes uit dezelfde
    run leveren niets meer op.
39. **"savescum: ja" terwijl het herladen mislukte** — gefixt 2026-08-22
    (Fable): het log hield alleen bij of scum *getriggerd* was. Nu drie
    statussen — `nee` / `ja` / `geprobeerd, MISLUKT` — die pas na afloop van
    `herlaad_flow()` worden vastgelegd. (Verschijnt ooit "onduidelijk
    afgebroken", dan is de poging halverwege gestopt; dat hoort niet te
    kunnen en is dus een bug-signaal.)
40. **Mislukte herlaad werd stilzwijgend verlaten** — gefixt 2026-08-22
    (Fable, tweede helft van hetzelfde punt): `scum_handwerk` ging uit bij
    het eerstvolgende bekende scherm, en omdat de laadbrowser gewoon als
    bekend scherm classificeert, klikte het modaal-vangnet die meteen weg en
    liep de lus door alsof er niets gebeurd was. Nu blijft de lus écht
    stilstaan met één ✋-melding, tot de **in-game datum terugspringt**
    (= save teruggezet, "↩️ ik pak de draad weer op") of tot 15 minuten
    verstreken zijn (⌛-melding, dan gaat hij verder) — zodat een nachtrun
    nooit permanent stilvalt.
36. **Wortel van drie "mysteries": het FM-venster heeft twee groottes** —
    gefixt 2026-08-22 (Fable, Richards melding "hij claimt onderling duel,
    maar dat is onzin"). Richards venster is meestal 1936×1048 maar soms
    1936×**1096** (33 van 1141 gelogde frames, o.a. de hele avondsessie van
    27/7 en die van 22/8) — en tijdens de live-check zelfs 1936×**1119**:
    FM staat als vrij gepositioneerd venster op Richards tweede monitor,
    dus de hoogte is gewoon variabel; er is geen tweede vaste maat om op
    te ankeren. FM schaalt dan zijn **hele UI** mee, en alle
    targets/templates zijn op 1048 gemaakt — dus zakken de scores door de
    drempel: `confirm` 0.70, `quick_pick` 0.62, `instant_result` 0.55.
    Gevolg vanavond: de Instant Result-dialoog werd nooit bevestigd → de
    wedstrijd startte niet → het IR-vangnet vuurde → en dat vangnet deelde
    zijn tak met de duel-detectie, dus kwam er "✋ Onderling duel" bij
    Ajax–Valencia. Fix: `grab()` in season_loop normaliseert elk frame
    uniform naar `REF_HOOGTE` (1048) vóór matching/OCR; `klik()`/
    `rechtsklik()` rekenen posities met `beeld_schaal` terug naar echte
    schermcoördinaten (geverifieerd: 0-1px afwijking). Alle 18 grab-plekken
    lopen nu via die wrapper. Resultaat op 1096-frames: confirm 0.70→**0.90**,
    quick_pick 0.62→**0.91**, instant_result 0.55→**0.90**; 1048-frames
    onveranderd (norm is dan een no-op). **Live gevalideerd** op het
    draaiende venster van 1119 — een maat die niet gebruikt is om te tunen:
    ruw classificeerde dat als `tactics` met instant_result 0.50, na
    normalisatie als `team_selection` via template met instant_result 0.96
    en quick_pick 0.93. Let op: bij dat venster valt de Windows-taakbalk
    binnen de capture (onderste ~4%) omdat het venster onder de schermrand
    uitsteekt — onschadelijk voor de targets, maar de Response-Required-
    balkcheck kijkt naar de onderste 20%, dus dat is beter te vermijden.
    **Rectificatie bij punt 33**: `instant_result__2` was géén "disabled
    knop"-variant maar simpelweg de 1096-schaal — verwijderd. `sel_ok` was
    óók uit een 1096-frame gecropt en is opnieuw op referentieschaal
    gemaakt (1.00 op het bronframe). En de root cause bij punt 32 (RR-check
    draaide niet omdat het blessurebericht als `team_selection`
    classificeerde) blijkt dezelfde oorzaak te hebben: genormaliseerd
    classificeert dat frame gewoon als `inbox`. De schermonafhankelijke
    checks blijven als vangnet staan.
37. **"Onderling duel" werd gemeld bij een gewone mislukte IR** — gefixt
    2026-08-22 (Fable): de tak was `if duel or "ir_onbeschikbaar" in
    gemeld:` en gebruikte in beide gevallen de duel-tekst. Nu gescheiden:
    een echt duel meldt duel, `ir_onbeschikbaar` wacht stil (het IR-vangnet
    heeft zijn eigen melding al gedaan). Plus: staat FM níet op de
    voorgrond wanneer de IR-dialoog niet geklikt kon worden, dan telt dat
    niet meer als mislukte poging — dezelfde verwarring als bug 23/7 ("wel
    doel, geen voorgrond" ≠ "mislukt"), nu ook voor dit pad.
34. **Save-scum sloeg een verloren wedstrijd over** — gefixt 2026-08-22
    (Fable, Richards melding "we verloren maar hij doet geen save scum"):
    Valencia 1-0 Ajax (UCL). Drie oorzaken tegelijk, alle drie geadresseerd:
    (a) de uitslag stond op een **`breaking_news`**-scherm — dat had geen
    uitslag-tak, dus de lus klikte gewoon door. De beoordeling draait nu
    **schermonafhankelijk** (`beoordeel_uitslag()`, vóór de dispatch,
    alleen zolang `wedstrijd_net_gestart`); de MATCH_DAY_OVERVIEW-tak klikt
    alleen nog door. (b) **Full-frame OCR verloor de score**: gemeten op
    datzelfde frame vond één pas 4 van de 6 scores — juist de Ajax-regel
    niet; een 2×2-tegelscan vindt alle 6. Nieuw `lees_woorden_tegels()` in
    uitslag.py, als fallback wanneer de gewone pas niets oplevert (dit
    verklaart vermoedelijk óók de eerdere onverklaarde "uitslag #N niet
    gelezen"-regels). (c) het `match_day_overview` erna was de **Eredivisie**-
    pagina, waar een UCL-uitslag niet op staat. Kosten begrensd: tegelscan
    hooguit 1×/4s en max 12 schermen per wedstrijd, daarna een directe
    🧐-melding ("uitslag op geen enkel scherm gevonden") i.p.v. stil door.
    Tegenstander-filter uit de wedstrijdkop geeft de juiste uitslag
    voorrang zonder ooit te blokkeren. Gevalideerd: 30 schermen gescand →
    exact 1 uitslag (het juiste scherm), besluit = HERLADEN.
35. **Herlaad verifieert nu wélke save hij terugzet** — gebouwd 2026-08-22
    (Fable, het openstaande risico uit de architectuurronde): de flow
    klikte "Load" op de voorgeselecteerde bovenste rij zónder te
    controleren wat dat was — het enige onomkeerbare pad in het systeem.
    De laadbrowser toont rechts **"Game Date"** van de geselecteerde save;
    die wordt nu vergeleken met de in-game datum die bij de pre-match
    Ctrl+S is vastgelegd. Verschil > 2 dagen → 🛑 niets laden + melding +
    Esc. Niet leesbaar → doorgaan zoals voorheen (geen nieuwe blokkade).
    Nieuwe `ocr.lees_lange_datum()` ("September 14th 2024" → date).
33. **Selectiepopup (ongeldige speler) + disabled Instant Result** — gefixt
    2026-07-27 (Fable): het ✋-screenshot toont de hele keten — "Dunga
    cannot be registered for this match" (UCL-registratie) hield de
    Instant Result-knop **disabled** (grijze stijl → template faalde op
    0.55), waardoor het scherm als `tactics` classificeerde, "Go To Match"
    níet geblokkeerd werd en de klik daarop de popup opriep die vervolgens
    alles blokkeerde. Vier lagen gebouwd: (a) popup-handler
    (schermonafhankelijk): Ok-target (1.00 pos, ≤0.39 neg) + OCR-check
    "cannot be registered"/"ineligible" → Ok wegklikken → Quick Pick
    (Richards eigen fix); 3× terugkerend → ✋ en stoppen, reset per nieuwe
    in-game dag; (b) `instant_result__2`-target voor de disabled stijl
    (1.00 op beide bug-frames) zodat de wedstrijddag-flow — die met Quick
    Pick begint — gewoon aanslaat; (c) IR-zichtbaar dwingt nu de
    wedstrijddag-flow af óók bij misclassificatie (tactics door "Selection
    Info"-collision); (d) op tactics-geclassificeerde schermen is "Go To
    Match" voortaan altijd geblokkeerd (op echte hub-schermen heet de
    hoek-knop nooit zo). De dode-klik-melding uit #31 heeft dit hele
    bewijs geleverd — het vangnet-ontwerp werkt.
32. **Response Required-check losgekoppeld van `Screen.INBOX`** — gefixt
    2026-07-27 (Fable, Sonnets root cause + optie 1 gevolgd): het geopende
    Živković-bericht classificeerde als TEAM_SELECTION (sidebar-item "Team
    Selection Advice: AZ" misleidde de OCR-classifier) waardoor de RR-check
    in de INBOX-tak nooit draaide. Nieuw: `response_afhandeling()` draait
    nu schermonafhankelijk vóór de dispatch — zonder extra OCR-kosten: de
    volledige pas draait alleen als die er voor het frame tóch al ligt
    (bron=ocr) óf als de goedkope hoek-OCR "Address Injury"/"Response
    Required" in de banner ziet (hoek-OCR heeft nu een eigen cache en wordt
    door hoek_advance hergebruikt). De INBOX-tak houdt dezelfde helper als
    vangnet. Gevalideerd op het bug-screenshot: hoek-trigger ✓, balk ✓,
    keuze = "Leave To Physio" (1300,1028), "Give Injection" genegeerd.
31. **Dode hoek-kliks ("Address Injury") + modals die alles blokkeren** —
    gefixt 2026-07-27 (Fable, prioriteitspunt): forensiek op de szn_-shots
    leverde de waarschijnlijke wortel — bij de herstart van 19:49 stond de
    **FM Menu-modal open** bovenop Team Selection en een modal blokkeert
    álle kliks op wat eronder ligt; de lus klikte 19 minuten hoek-knoppen
    zonder enig effect (zelfde ziektebeeld als de "Address Injury"-lus).
    Ook gezien (20:28-29): de Processing-popup verschijnt op schermen die
    níet als inbox classificeren, waar de bestaande popup-handler nooit
    draaide. Twee lagen gebouwd: (a) **schermonafhankelijk modaal-vangnet**
    vóór de dispatch — ×-template in de (verbrede) BOX_POPUP + OCR-
    bevestiging ("processing"/"fm menu"/"quit game and exit") → × klikken;
    7/7 offline testgevallen correct (FM Menu-× 0.97, Processing-× 1.00,
    schone schermen afgewezen); (b) **dode-klik-detectie**: elke doorklik
    verifieert nu of het scherm echt reageerde — 3× hetzelfde label zonder
    effect → één ✋-melding mét screenshot ("popup/dialoog blokkeert de
    klik?"), teller reset bij schermwisseling. Mocht "Address Injury" tóch
    een eigen oorzaak hebben (Sonnets sidebar-onderaan-hypothese), dan
    levert die ✋-melding de volgende keer exact het bewijs-screenshot.
30. **"Wedstrijd gestart" telt alleen nog échte starts** — gefixt 2026-07-27
    (Fable, prioriteitspunt "14 starts, 0 gespeeld"): na de Confirm/Yes-
    kliks volgt nu een voortgangs-verificatie — staat Team Selection er 2s
    later nog (IR-knop zichtbaar én zo geclassificeerd), dan telt het níet
    als start en valt de poging in het bestaande ✋-vangnet (2 mislukte
    pogingen → "speel deze wedstrijd zelf; ik wacht" + stoppen met
    proberen). Een vastzittende wedstrijddag kan dus nog hooguit 2 pogingen
    kosten i.p.v. een hele ronde. Het vangnet reset bij een nieuwe in-game
    dag zodat latere wedstrijddagen niet geblokkeerd blijven.
29. **Samenvatting verzwijgt geen uitslagen meer** — gefixt 2026-07-27
    (Fable): (a) ⚠️-fallbackregel in de eindsamenvatting zodra er meer
    wedstrijden gestart dan uitslagen gelezen zijn ("check de save even");
    (b) start er een nieuwe wedstrijd terwijl het resultaatscherm van de
    vorige nooit gelezen is, dan komt er expliciet "uitslag wedstrijd #N
    niet gelezen" in het ⚽-blok. De diepere waarom-vraag (resultaatscherm
    gemist tussen twee starts, mogelijk i.c.m. de watchdog-prev-reset)
    blijft observeerbaar via deze regels — bij herhaling graag het
    szn_*-screenshotspoor van dat moment in de handoff.
28. **Praise-geheugen per speler, persistent** — gebouwd 2026-07-27 (Fable,
    Richards verzoek): `logs/laatste_praise.json` heet nu
    `{ronde, spelers{sleutel: datum}}` (oud formaat migreert automatisch).
    `praise_interval_dagen` (30) geldt per speler; nieuwe
    `ronde_interval_dagen` (7) bepaalt hoe vaak de kijk-ronde draait.
    Spelers zonder Praise-knop (FM's eigen afkoeling) worden ook als
    "geprezen" genoteerd zodat ze dit interval niet opnieuw geprobeerd
    worden — de vijf zinloze pogingen per run zijn daarmee weg. Drempel 7.9
    (Sonnets config-tweak) staat. Migratie + roundtrip getest.
27. **Generieke Response Required-keuzemodule** — gebouwd 2026-07-27
    (Fable, Sonnets architectuur-voorstel): één handler voor de rode
    knoppenbalk onderaan berichten (trigger: "Response Required" in de
    onderste 20% — de gelijknamige hoek-banner navigeert alleen en blijft
    default-allow). Stijlprofiel `response_required.voorkeur`: specialist →
    physio → decline; nooit-lijst met injection/discuss/resolve
    issue/promise. Dekt blessures (specialist>physio, nooit injecties),
    contractverzoeken (Decline) én — vooruitlopend — Personal Issues
    (decline); onbekende knopsets → één ✋-melding en wachten. Keuzes komen
    als 🧭-sectie in de eindsamenvatting. Gevalideerd op beide screenshots:
    blessure → physio-knop, Aimar → Decline-knop.
26. **Onderling duel legt de lus niet meer stil** — gefixt 2026-07-27
    (Fable, prioriteitspunt): (a) duel-detectie vóór alles — de kop op Team
    Selection toont de tegenstander; is dat een eigen club (compact
    gematcht, OCR eet spaties: "FCTwente") → ✋ "speel zelf" en niets
    aanraken (4/4 testgevallen correct); (b) IR-mislukt-vangnet: 2×
    Instant Result geklikt zonder bevestigingsdialoog → ✋ melden en
    stoppen met proberen i.p.v. blind herhalen.
25. **Watchdog tegen stille bevriezing** — gebouwd 2026-07-27 (Fable, de
    59-minuten-stilte): een bevroren frame wordt na 5 min tóch opnieuw
    beoordeeld (frame-diff-skip wordt doorbroken) zodat ✋/❓/in_match-
    meldpaden kunnen vuren, met één ⏰-melding; ook de venster-kwijt-lus
    meldt na 10 min. Totale stilte is daarmee structureel onmogelijk.
24. **Praise-interval persistent** — gefixt 2026-07-27 (Fable):
    `logs/laatste_praise.json` bewaart de in-game datum van de laatste
    ronde; het 30-dagen-interval houdt nu stand over proces-herstarts, dus
    geen zinloze afkoelperiode-pogingen meer bij elke run. Het losse
    "Response Required-hoeklabel"-observatiepunt is met punt 27 beantwoord
    (banner navigeert alleen; de balk-handler kiest).
23. **Onmogelijke uitslagen geweerd** — gefixt 2026-07-26 (Fable,
    prioriteitspunt "Roda JC 20-45 Ajax"): sanity-bound in
    `lees_uitslagen()` én `lees_uitslag()` — scores boven de 9 per kant
    (ranglijst-/statistiek-kolommen die als score parsen) worden afgewezen
    vóór de club-koppeling. Beide parser-suites her-gevalideerd: echte
    uitslagen onveranderd correct.
22. **Wortel van de drie eeuwig-strandende scouting-spelers gevonden** —
    gefixt 2026-07-26 (Fable): het szn_meld-screenshot van Kasapoğlu toont
    het bewijs — er loopt al een scouting-opdracht: het contextmenu zegt
    grijs "Scouting In Progress" en het Report-submenu heeft "Cancel
    Assignment" i.p.v. "Assign to Scouting Pool". `scout_flow()` herkent
    beide signalen nu als "al bezig → klaar" (esc, persistent afvinken).
    Plus Sonnets vangnet: `scout_klaar.json` heeft nu ook een persistente
    faalteller — na 3 gestrande runs geeft de lus een speler op met één
    directe melding i.p.v. eeuwig te blijven proberen (oud lijst-formaat
    wordt automatisch gemigreerd).
21. **Scout-sleutels persistent op schijf** — gebouwd 2026-07-25 (Fable,
    Sonnets sterke aanbeveling gevolgd): `logs/scout_klaar.json` onthoudt
    succesvol toegewezen spelers (incl. de al-in-pool-uitkomst) over
    proces-herstarts heen — een verwerkt sidebar-item kan dus nooit meer een
    rechtsklik-poging triggeren, ongeacht wat het contextmenu toont. De hele
    klasse hertoewijzings-faalwijzen (Kasapoglu/Huckerby/Kaya) vervalt
    daarmee in één keer, plus de bijbehorende verspilde tijd. Veilig i.c.m.
    save-scum: de pre-match save is altijd van ná de inbox-verwerking; alleen
    bij handmatig een véél oudere save laden het JSON-bestand weggooien.
    Richards aanvulling in het runbook: Messages-lijst op de "New"-tab
    zetten zodat oude items sowieso uit de sidebar verdwijnen. Bijvangst-punt
    ook gedaan: `ScreenClassifier.classify()` accepteert nu een `words_fn` en
    deelt de gecachte OCR-pas van season_loop — géén eigen dubbele pas meer
    bij de OCR-fallback. De poll-interval is bewust ongemoeid gelaten.
20. **Blacklist context-gebonden gemaakt (Go To Match-deadlock)** — gefixt
    2026-07-25 (Fable, prioriteitspunt): de blanket-substring `"go to"` liet
    de lus vóór élke wedstrijd oneindig vastlopen op "Go To Match Sun
    14:30". Architectuurkeuze: `BLOKKEER_LABELS` bevat alleen nog
    context-onafhankelijk commiterende acties (`attend`, `instant result`,
    `kick off`, `start`); nieuw `BLOKKEER_OP_TEAM_SELECTION` (`go to
    match`, `match day`) geldt alléén in de TEAM_SELECTION-branch — dáár
    zou de knop de live wedstrijd starten, op hub-schermen is het gewoon
    "spring naar wedstrijddag" en landt hij op team_selection waar de
    Quick Pick + Instant Result-flow het overneemt (door Richard live
    geverifieerd). `voortgang()`/`hoek_advance()` kregen een
    `extra_blokkeer`-parameter. Matrix geverifieerd: News Site → klik,
    Attend → blok (overal — persco heeft eigen flow), Go To Match →
    klik op hub / blok op Team Selection.
19. **Eén OCR-pas per frame** — gebouwd 2026-07-25 (Fable, Sonnets
    performance-analyse klopte): nieuwe `lees_woorden()`-cache op
    array-identiteit in season_loop.py; `hoek_advance`, `vind_zin`,
    `lees_ratings`, de persco-check, de INBOX-branch én
    `read_game_date` (nieuwe optionele `words`-parameter in ocr.py) delen
    nu één RapidOCR-pas per verse capture i.p.v. 2-4 losse passes.
    Puur performance, geen gedragswijziging. Alleen de OCR-fallback ín
    `ScreenClassifier.classify()` heeft nog een eigen pas (zeldzaam:
    alleen als geen enkel template scoort). Bijvangst: `meld(..., shot=)`
    logt het screenshot nu óók lokaal (`szn_meld_*`) — meldingen waren
    alleen via Telegram terug te vinden.
18. **Scouting-flow herkent al-toegewezen spelers** — gefixt 2026-07-25
    (Fable, Pepe Reina-geval): de afgehandeld-lijst is per proces (bewust —
    schijf-persistentie zou na een save-scum-herlaad juist fout zitten,
    want dan is de toewijzing teruggedraaid). In plaats daarvan leest de
    flow de waarheid uit het spel zelf: strandt de stap "assign to scouting
    pool" terwijl het menu wél "scouting pool" noemt (bv. "Remove from
    Scouting Pool"), dan geldt de speler als al-toegewezen — Esc, ✔-melding,
    klaar, geen strandmelding. De eenmalige praise-nav-hik is genoteerd,
    geen actie (en wordt door de OCR-cache hierboven ook nog eens zeldzamer).
17. **Scouting-items worden nu zelf opengeklikt** — gefixt 2026-07-25
    (Fable): gelezen "Scouting Finished"-items komen nooit meer vanzelf
    open, dus de flow werkte alleen "bij toeval". Nieuw: sidebar-titels
    ("Scouting Finished - <naam>", regex spatie-tolerant — OCR leverde
    letterlijk 'ScoutingFinished-XabiAlonso') worden herkend en het
    lijst-item wordt eerst opengeklikt (max 3 pogingen per speler); de
    volgende tick ziet dan de berichttekst en draait de rechtsklik-flow.
    Sleutels genormaliseerd (spaties weg, lowercase) zodat sidebar-naam en
    berichttekst-naam als dezelfde speler tellen. Geverifieerd op het
    bug-screenshot: beide items (Xabi Alonso, Xavi) gedetecteerd als
    open-kandidaat. Rectificatie-punt over de praise-knop verwerkt: geen
    codewijziging nodig (afkoelperiode, interval al door Sonnet op 30);
    de rij-samenvoeg-bug was al gefixt als punt 15.
16. **Save-scum leest nu het Match Day-overzicht** — gefixt 2026-07-25
    (Fable, prioriteitspunt): bevestigd dat Full-Time Report in de Instant
    Result-flow nooit verschijnt. Nieuw: scherm-anker + enum
    `MATCH_DAY_OVERVIEW` (template "Competition Ranking (League)", 1.00 op
    het bug-screenshot, ≤0.51 op andere schermen; OCR-keyword "competition
    ranking" als fallback), parser `lees_uitslagen()` op volledige
    clubnamen — leest beide clubs in één keer, alleen één-token-scores
    zodat Pld/Pts-kolommen van de ranglijst geen spookuitslagen geven —
    en een eigen dispatch-branch. Beoordeling alleen vlak na een zelf
    gestarte wedstrijd (`wedstrijd_net_gestart`), anders zou een oude
    uitslag dagen later opnieuw een herlaad triggeren. FULL_TIME_REPORT-pad
    blijft bestaan voor handmatig gespeelde wedstrijden. Geverifieerd op het
    live bug-screenshot: FC Twente 2-5 → VERLIES → herlaad; Ajax 5-0 →
    winst.
15. **Praise-rijen smolten samen** — gefixt 2026-07-25 (Fable): naam-tokens
    worden nu per stuk aan hun díchtstbijzijnde rating-rij toegewezen
    i.p.v. via y-nabijheid verzameld (spookspeler "Andyvan der... Franck
    Ribery" gereproduceerd op grab_18 en weg na de fix — Ribéry heeft weer
    een eigen rij). Plus: één misser breekt de ronde niet meer af — speler
    overslaan, pas stoppen bij twee missers op rij.
14. **Voorgrond-gate vóór classificatie** — gebouwd 2026-07-25 (Fable,
    Richards eerste-voorkeur-voorstel): FM niet het actieve venster → niet
    capturen, niet classificeren, niet klikken (één 🪟-melding, retry zodra
    focus terug is). Een overlappend ander venster kan dus nooit meer
    geclassificeerd of aangeklikt worden. De PrintWindow-variant blijft
    achter de hand als dit in de praktijk te streng blijkt.
13. **Herlaadflow volledig automatisch** — gebouwd 2026-07-25 (Fable) uit
    grab_45-48: targets `fm_menu` (tandwiel), `load_game`, `laad_nee` (No op
    de eerst-opslaan-dialoog), `laad_load`. Bovenste voorgeselecteerde save =
    altijd onze Ctrl+S-pre-match-save (meest recent). No-dialoog is optioneel
    in de flow (kan door FM overgeslagen worden). Elke gestrande stap meldt +
    screenshot. Gedeelde-save-gevolg met Richard besproken: geaccepteerd —
    één herlaad-trigger zet beide clubs terug ("twee wedstrijden moeten goed
    gaan"). Bijvangst: sharpness-dialoog ("Proceed with simulate match?" →
    Yes, target `sim_ja`) zit nu in de IR-dialogenreeks; de match
    plan-dropdown blijft bewust op de default staan (gedocumenteerd als
    mogelijke latere stijlprofiel-optie).
12. **Scouting-flow gebouwd** — 2026-07-25 (Fable) uit grab_04-07:
    `Actor.right_click_anchor`, naam-extractie via regex "finished scouting
    <naam>" met tekenpositie-schatting binnen de OCR-regel (RapidOCR geeft
    regels, geen woorden), menu-cascade Report → Assign to Scouting Pool →
    For 4 Matches via OCR beperkt tot het gedilateerde diff-masker van wat
    er ná de rechtsklik verscheen ("Report" staat ook elders). Trigger: één
    keer per spelersnaam per run. Alle klikposities offline geverifieerd op
    de grabs.
11. **Praise-flow gebouwd** — 2026-07-25 (Fable) uit grab_11-21: periodieke
    ronde in de seizoenslus op in-game datum (stijlprofiel
    `individuele_training.praise_interval_dagen`, default 14; drempel 8.0
    **strikt** — 8.00 zoals Ibrahimović wordt níet geprezen, conform
    Richards "meer dan een 8"). Navigatie Squad → Training → Individual
    Training via OCR-segment-klik (nav-regels zijn één OCR-token; klik op
    tekenpositie-segment), ratings+namen-parser (11/11 resp. 4/4 rijen boven
    drempel correct op beide clubs incl. huurlingen-labels), per speler:
    rij → Praise Training/Development → Quick Chat-optie (keep going/keep it
    up/really well/well done) → End Chat of Esc. Max 12 spelers per ronde
    als OCR-ruis-vangnet; elke gestrande stap meldt + screenshot en slaat de
    ronde over.
10. **Dispatch omgedraaid: hoek-knop op élk scherm** — gebouwd 2026-07-24
    (Fable, besluit Richard): `SAFE_CONTINUE` is verwijderd uit
    season_loop.py. Nieuwe structuur: eigen flows (TEAM_SELECTION-wedstrijddag,
    INBOX-regels, FULL_TIME_REPORT-scum) en `MELD_EN_WACHT` (✋) blijven; álle
    overige schermen — Staff, Recruitment, Squad-subtabs, Individual
    Training, UNKNOWN, wat dan ook — vallen in één default-branch die de
    hoek-knop drukt. "Geen branch matcht → stilte" bestaat niet meer; geen
    leesbaar hoek-doel → stil blijven proberen, en pas na 30s aanhoudend
    niets één ❓-melding. UNKNOWN houdt zijn 1.2s-bedenktijd tegen
    overgangsframes. De twee overgebleven actieve inbox-flows (scouting-pool
    +4 wedstrijden; periodiek praisen > 8.0 op Individual Training) staan als
    capture-opdracht in MEESPEELSESSIE.md.
7. **Hoek-knop naar default-allow** — besloten (Richard) + gebouwd 2026-07-24
   (Fable): `hoek_advance()` klikt nu elke leesbare hoek-labeltekst
   (whitelist weg), tenzij het label op de werkwoord-blacklist staat
   (`attend`, `go to`, `instant result`, `match day`, `kick off`, `start` —
   Sonnets compromis als tweede vangnet naast de schermtype-gate).
   Datum/tijd/badge-tokens in de hoek tellen niet als label; zonder leesbaar
   label wordt niet geklikt. Geverifieerd op 6 hoek-gevallen: News
   Site/Continue/FT-report klikken, Attend en Go To Match blokkeren; nieuw
   zichtbaar randgeval: "Squad Numbers"-hoekknop wordt nu ook gevolgd
   (bewust — assistent kan rugnummers toewijzen; scherm erachter heeft nog
   geen eigen afhandeling, letten op in de validatierun).
8. **"Transfer Activity"-widget-collision** — gefixt 2026-07-24 (Fable):
   keyword verhuisd naar nieuw `_TITEL_KEYWORDS`-mechanisme in screens.py —
   telt alleen nog als de tekst linksboven staat (paginatitel/breadcrumb,
   y<15%, x<40%), niet als widget-kaartje in een berichttekst. Gewone
   berichten met dat kaartje classificeren weer als INBOX en klikken door.
9. **Per-team save-scum bij gelijkspel** — gebouwd 2026-07-24 (Fable):
   `scum_bij_gelijkspel: true/false` per team-entry in settings
   `game.teams` (Ajax true, Twente false); FULL_TIME_REPORT-branch bepaalt
   `onze_code` en behandelt gelijkspel als slecht alleen voor teams in die
   set. Het dode veld `trigger_details.gelijkspel_als_favoriet` is
   vervallen (comment in stijlprofiel verwijst naar de per-team-instelling).

6. **"Wel doel, niet voorgrond" ≠ "geen doel"** — gefixt 2026-07-23 (Fable):
   de bevestigde hypothese uit de handoff klopte. Elk klikpunt in
   season_loop.py gebruikte `knop is not None and fm_voor()`, waardoor een
   gevonden doel bij VS-Code-in-voorgrond in dezelfde tak viel als "niets
   gevonden", permanent werd vastgezet in `gemeld`, en de frame-diff-check
   elke herkansing blokkeerde. Nieuw: helper `klik_indien_voor()` — klikt
   alleen bij FM-voorgrond, wist anders `prev` zodat de volgende tick opnieuw
   probeert (retry tot FM terug is), en meldt één keer "🪟 FM niet het actieve
   venster". Alle zes klik-sites omgezet; ook de "geen doel"-paden op INBOX/
   SAFE_CONTINUE wissen nu `prev` (blijven proberen i.p.v. één kans), de
   inbox_vast-melding kreeg de gevraagde OCR-debug-dump, en het UNKNOWN-
   recheck-pad dat een inmiddels herkend stilstaand scherm nooit meer
   dispatchte is meegefixt. Beide repro-screenshots geverifieerd: detectie
   vindt offline News Site (hoek-OCR) resp. Continue (template 1.00).

1. **Kernspelers-depth-chart** — gebouwd 2026-07-21 (Fable):
   `decision/kernspelers.py` (als_slots begrijpt het positie→lijst-van-ketens-
   schema, slot-keuze via de uitgaande speler, familie-match, bank-check),
   bank-parser in `perception/conditie.py::lees_rijen`, integratie in het
   wisseladvies. Bestand hernoemd naar `config/kernspelers-ajax.yaml`
   (multi-team, zie settings `game.teams`).
2. **Persco-opties kiezen** — gebouwd 2026-07-21 (Fable):
   `kies_persco_optie` in match_autopilot.py, per-tick verse OCR conform het
   TEAM_TALK-patroon, rechterpaneel-filter, vermijd-woorden hard uit
   (scheids/beloften), keywords instelbaar in stijlprofiel. Live validatie in
   bijrijder-modus staat nog open, maar delegatie-first (Send Assistant)
   maakt dit pad secundair.
3. **Dynamische team_code** — afgedekt 2026-07-22 (Fable): settings
   `game.teams` (Ajax AJX + FC Twente TWE, elk eigen kernspelers-bestand);
   `bepaal_team()` herkent per wedstrijd het actieve team uit de
   scorebalk-codes, ook op het tactiekscherm; onderling duel → actieve team
   blijft. Manager-naam-detectie is niet meer nodig zolang beide clubs
   geconfigureerd staan.
5. **Hoek-knop met wisselend label** — gefixt 2026-07-24 (Fable): de
   positie-gebaseerde aanpak uit de brief. `voortgang()` in season_loop.py:
   eerst het snelle continue-template (drempel 0.90), anders OCR van de
   rechterbovenhoek met whitelist (continue/news site/messages → klikken) en
   blacklist (attend/go to match/instant result → nooit, die hebben eigen
   flows). Plus de gevraagde nooit-stil-vastlopen-melding op INBOX zonder
   enig doel. Dispatch geverifieerd op de vier relevante screenshots incl.
   het bug-geval (News Site → klik) en Attend (→ geblokkeerd).
4. **Processing-popup blokkeert seizoenslus** — gefixt 2026-07-24 (Fable):
   target `assets/targets/sluit_popup.png` (×-kruisje), popup-check vóór de
   continue-check in de INBOX-branch, meld-fallback als het kruisje niet
   gevonden wordt. Bijvangst: de "Messages"-knop matchte op 0.86 met het
   continue-template → continue-drempel naar 0.90 (`zoek_continue`), echte
   knoppen scoren 1.00. Dispatch geverifieerd op het bug-screenshot.
