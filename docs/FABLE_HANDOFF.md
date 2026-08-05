# Fable-handoff — bouwpunten uit de meespeel-/validatiesessies

Dit bestand is de overdracht van Sonnet (meespeelsessies) naar Fable
(architectuur-/bouwsessies). Kopieer de relevante sectie(s) als prompt naar
Fable, of laat Fable dit bestand direct lezen. Verwijder een sectie zodra
Fable 'm heeft opgepakt (of verplaats naar het "Afgehandeld"-kopje onderaan).

---

*(geen openstaande punten)*

---


<!-- verwerkt 2026-07-25, zie Afgehandeld 11-14 -->
<details><summary>Verwerkte captures (25/7, ingeklapt ter referentie)</summary>

## 1. Capture compleet: save-scum-herlaadflow, + twee nieuwe Instant Result-dialogen (2026-07-25)

Volledige flow gevangen via `autofm grab-session` (Richard, F9), op een echte
nederlaag (FC Twente 1-3 PSV) én een gelijkspel (Ajax 1-1 N.E.C. Nijmegen) in
dezelfde ronde. Screenshots: `assets/screens_raw/grab_22.png` t/m `grab_48.png`.

### A. Herlaadflow (dit is waar MEESPEELSESSIE.md om vroeg)

1. **grab_45**: klik op het **tandwiel/Settings-icoontje** in de topbalk
   (naast de Search-balk, links van "Bookmarks") → opent de **FM Menu**-modal
   (breadcrumb `Overview > Fixtures > FM Menu`).
2. Klik **"Load Game"**-knop (onderaan de modal).
3. **grab_46**: er verschijnt eerst een **"Load Game — Do you want to save
   the game before you load another game?"**-dialoog met Yes/No/Cancel. Klik
   **"No"** (Yes zou de huidige — verloren/mislukte — staat overschrijven,
   precies wat we niet willen bij save-scum).
4. **grab_47/48**: daarna een bestandsbrowser (`FM26`-tab actief, bron
   "Local"). De lijst is gesorteerd op laatst-opgeslagen; de **bovenste,
   al geselecteerde radio-button** is exact de pre-match save die de
   seizoenslus vlak vóór Instant Result met Ctrl+S maakte (klopt met de
   timing: dat is altijd de meest recente save op het moment van herladen,
   dus geen aparte "juiste save aanklikken"-logica nodig — gewoon altijd de
   voorgeselecteerde bovenste rij nemen). Klik **"Load"** (rechtsonder,
   paars).

Let op — **gedeelde save bij dubbel-management**: dit is één savebestand
voor beide carrières (Ajax + FC Twente). Een herlaad getriggerd door het
verlies van één club (Twente) zet **ook** de andere club (Ajax, die dat
weekend gelijkspeelde) terug naar pre-match — ook al was dat resultaat op
zich "geaccepteerd" volgens diens eigen `scum_bij_gelijkspel`-instelling.
Met andere woorden: zodra één van de twee clubs een herlaad-trigger raakt,
gaat de hele save terug, inclusief de wedstrijd van de andere club. Bespreek
met Richard of dat geaccepteerd gedrag is of dat de twee wedstrijden ergens
ontkoppeld moeten worden (waarschijnlijk niet praktisch gezien het één save
is, maar wel goed om expliciet te benoemen i.p.v. stilzwijgend te laten
gebeuren).

### B. Twee nieuwe dialogen die de huidige Instant-Result-code niet kent

1. **Match plan-dropdown** (grab_31/32/33, grab_41/42): de bestaande
   "Are you sure you want to leave this match to your staff?"-dialoog heeft
   een dropdown die nu standaard op **"Do not use match plan"** staat, met
   als alternatieven: Play For The Draw, Settle For A Draw, Play For The
   Win, Go For A Big Win, Smash And Grab, Leave It Late, Pressure Cooker,
   Strangle The Game. De huidige code klikt altijd direct op "Confirm" met
   de default — negeert deze dropdown volledig. Mogelijk relevant voor een
   toekomstige stijlprofiel-instelling (bv. "Go For A Big Win" als Richard
   gunstige uitslagen wil forceren), maar nu even alleen documenteren, geen
   aanname over gewenst gedrag doen.
2. **Spelersscherpte-waarschuwing** (grab_34/43): soms verschijnt vóór de
   simulatie een extra dialoog: **"Team Selection — [Speler] is lacking in
   match sharpness and may struggle to see out the match. Proceed with
   simulate match?"** met Yes/No-knoppen (dus een ANDERE knoptekst dan de
   generieke "Confirm" van de Instant-Result-dialoog). Gebeurde 2x, telkens
   bij een net via Quick Pick geroteerde speler. De huidige
   `zoek(img2, "confirm")`-check in `match_autopilot.py`/season_loop.py
   vindt dit venster niet (ander label) — de wedstrijd start dan dus niet en
   de lus loopt vast op dit scherm tot iemand handmatig "Yes" klikt. Nodig:
   een target voor deze "Yes"-knop (of een generieke `zoek(img, "yes")`
   OCR-fallback) tussen de Instant-Result-klik en de eigenlijke
   wedstrijdstart.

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
