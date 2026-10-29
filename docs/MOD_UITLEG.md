# AutoFM via de mod: hoe het werkt

Stand 21 oktober 2026 (FM26 26.3.2, mod FMAfstand 0.9). Opvolger van de schermroute (OCR + muis) uit
AutoFM 2026. Richting en besluiten: `docs/AUTONOOM_PLAN.md`; onderzoek: `docs/RESEARCH_FM26.md`;
eigenschappen (PPM's): `docs/PPM_PLAN.md`.

## In één zin
Een kleine plugin **in** FM (de mod) laat zien wat er op het scherm staat en drukt knoppen in; een
Python-**regie** buiten het spel speelt door tot een datum en voert vaste **routines** uit (wedstrijden,
rotatie, biedingen, contracten, werving, praise, scouting, jeugd). Alleen bij schermen zonder regel
beslist een **lokaal taalmodel** volgens `config/llm_instructies.md`.

```
 telefoon / Telegram ──► regie (afstand.py, poort 8766) ──► speel-lus (speel.py) ──► mod (in FM, 8765) ──► FM
                              │  archief (sqlite)  ◄── logboek ──┘   │  routines.py / contract.py / transfers.py
                              └─ clubmodel uit de save (clubmodel.py) └──► lokaal model (Ollama, qwen2.5 7b)
```

## 1. De mod — FMAfstand (`D:\FootballManager\mod\FMAfstand`)
BepInEx-plugin in FM's C#-laag; beslist niets, kan alleen kijken en doen (alleen met sleutel).

| Kijken | Doen |
|---|---|
| `/staat`: hoekknop-toestand, speldatum, **klok** (staat die stil → FM hangt) | `/knop`: hoekknop |
| `/knoppen`, `/tekst`, `/knoppen2`, `/tekst2` (met laag) | `/klik?t=…` (opmaaktags worden genegeerd; `t=#naam` op elementnaam, bv. `#BackButton`) |
| `/lijst?rij=…&t=lees` | `/lijst?rij=…&t=max|min|volgende|vorige|open|<i>` |
| `/waar?t=…`: positie (ook naam midden in een zin; alleen echt in beeld); `/sterren`: sterrenwaarden (0.9) | `/kies?t=<naam>`: tabelrij selecteren (`SetListSelection`) |
| `/boom?t=orde:boven`: elementstructuur | `/rechts?t=…`: contextmenu (tabelnamen; links in tekst → muis) |

Wat de mod niet kan, gaat met de **echte muis/toetsenbord** (contextmenu's, Quick Pick-pijltje, zoekbalk,
selectievakjes): `client.klik_muis/klik_xy` — **alleen als FM aantoonbaar vooraan staat** (`fm_voor`), anders
gebeurt er niets (op 20 okt belandde getypte tekst in een ander programma). Tekst typen gaat zonder accenten
(pyautogui typt geen é/ä).

## 2. De speel-lus (`autofm/mod/speel.py`)
Elke 1,5 s, in deze volgorde (de eerste regel die past, wordt uitgevoerd):

1. **FM hangt** (mod-klok staat 2 min stil) → terug naar de regie → FM hard stoppen, opnieuw starten, laatste save laden.
2. **Uitslag na de wedstrijddag** (opnieuw spelen aan): opslaan, uitslag uit de save; bij verlies de save van
   vóór de wedstrijd terugzetten en opnieuw (max 5); tegenstander/competitie uit het blok *Fixture Schedule*.
3. **Transferstop** (instelling, staat nu uit), **einddatum** → opslaan, stoppen.
4. Vaste schermregels: onbeschikbare speler → *Ok* + opnieuw rotatie; IR-keten (*Instant Result* → *Confirm* →
   *Yes*, ook als de vraagtekst onleesbaar is); teambonussen → *Normal* + *Confirm*; persconferenties
   **blijvend gedelegeerd** aan de assistent; selectie (interland) → assistent kiest, **onbeschikbaren eruit**,
   *Confirm*; trainingssessie-kiezer → *Cancel*; contractscherm → contractroutine; *Finalise Promises* /
   *Negotiate Contract* → door.
5. **Biedingen op eigen spelers** (*View All Offers* / *Review Transfer Offer*) → `routines.biedingen_afwijzen`:
   per speler in Transfer Activity (status *Offer Made* / *N Offers*; lopende deals overslaan) afwijzen;
   **verkooplijst** → accepteren vanaf 90% van het minimum; **verkoopbelofte** → accepteren.
6. **Scouting Finished** → speler 4 wedstrijden in de scoutingpool.
7. **Rotatie vóór elke wedstrijd** (`routines.rotatie`, Quick Pick-pijltje → submenu): topduels (CL, Super Cup,
   Intercontinental, PSV, Feyenoord, interlands) beste elf; competitie *Pick Rotated Squad › More Rotation*;
   beker *Full Rotation*; oefenwedstrijden *Youth Prospects*. Daarna opslaan + kopie (opnieuw-spelen) en IR.
8. **Koopronde** in een transferperiode (eens per 7 dagen) — `transfers.ronde` (Nederlandse talenten).
9. **NeedAction** → eerst de hoekknop, dan het model (verboden: beloften, *target*, intrekken, uitstellen,
   vakantie, afsluiten, ontslag, live kijken; kalender/training niet aanraken). Formulier met *Confirm* waar
   het model alleen opties kiest → *Confirm*.
10. **Maandelijks, op een rustig moment**:
    - **verlengronde** (`contract.verleng_ronde`): CA ≥ 150 of PA ≥ 160 met < 3 seizoenen contract → eerst de
      zaakwaarnemer (*Discuss New Contract With Agent* → *very keen* → akkoord), dan onderhandelen;
      vanaf 30 jaar max 3 jaar;
    - **meting** eerste team (gem. CA/PA, basis-11) + **wervingsronde** (`transfers.werf_ronde`): kandidaten
      uit de save (hoge PA ≥ teamgemiddelde, goede persoonlijkheid, Nederlanders, clubloze spelers), **altijd
      eerst de zaakwaarnemer**; clubloos → contract met hun vraag; anders bod (max 35% budget, loon ≤ €25K, PA ≥
      182 ≤ €35K). Elke kandidaat hoogstens eens per 90 dagen;
    - **verkoopopvolging** (elke 14 dagen) — zaakwaarnemer naar marktinteresse, club uitnodigen;
    - **praise** (trainingsrating > 8.0, per speler eens per 30 dagen);
    - **youth intake** (vanaf 26 maart dagelijks tot er kandidaten zijn): contract bij PA > 110 of Model Citizen,
      anders aanbod intrekken (naamcontrole in menu én bevestiging).
11. Anders: hoekknop.

Geheugen: `logs/mod_routines.json` (praise, scouting, verkooplijst, beloften, maandmarkers),
`logs/mod_transfers.json` (biedingen, werving). Logboek: `logs/mod_beslissingen.jsonl`.

## 3. Contracten (`autofm/mod/contract.py`)
Ons bod: looptijd maximaal (vanaf 30 jaar max 3), salaris 2 stappen onder de vraag (clubloze gewilde spelers:
de vraag zelf, anders kiezen ze een andere club — Bergkamp ging zo naar Real Madrid), geen release clause met
minimumbedrag; tegenbod accepteren zonder minimumclausule (max 3 rondes). Verlengen altijd eerst via de
zaakwaarnemer (FM waarschuwt anders dat speler en zaakwaarnemer ontevreden worden).

## 4. Clubmodel en archief
- `python -m autofm.mod.clubmodel --sleutel … --save "<naam>" --alleen-save` → alle spelers uit de save zonder
  FM (CA/PA, alle attributen incl. verborgen, persoonlijkheidswaarden + afgeleid label, contracteinde,
  nationaliteit, team). Offsets: fm-database-skill `formaten.md`. Salaris/interlands/tevredenheid alleen via
  de profielroute in FM.
- Archief per carrière: `data/archief/<carrière>.sqlite` (uitslagen, besluiten, metingen, snapshots en
  **benchmarks** bij begin/eind van elke sessie). Carrière = instelling `carriere` of de savenaam zonder volgnummer.
- **Benchmark** (`autofm/mod/benchmark.py` + `fmmeting.py`, `docs/BENCHMARK.md`): 22 punten in 6 categorieën,
  niveauscore 0-100 per categorie en totaal, vergelijking met een halfjaar eerder en leerpunten. Direct na het
  laden van een save meet de regie de FM-kant (staf, sterren, faciliteiten, budget, tevredenheid, relaties; ±4 min),
  de rest uit de save. Pagina: Archief › Benchmark.

## 5. Bediening — telefoonpagina en Telegram
`python -m autofm.mod.afstand --sleutel <sleutel>` → `http://<pc-ip>:8766/?k=<sleutel>`. Start de regie vanuit
bash mét `PYTHONIOENCODING=utf-8` (anders breekt `print` op emoji).
- Doorspelen (1 week … tot transferperiode, datum); instellingen in `config/regie.json`: save, opnieuw spelen,
  opslaan, FM afsluiten na afloop, transferstop, **Telegram-meldingen** (nu uit), carrière.
- FM dicht → de regie start FM via Steam en laadt de save; twee FM-processen tegelijk → de regie weigert.
- Archief-kaart met seizoenskiezer (uitslagen, besluiten, seizoensverslag).
- Telegram: `/stand`, `/speel`, `/stop`, `/afsluiten`, `/meldingen aan|uit`, `/link`.
- Stoppen: Stop-knop, `/stop`, of `curl -X POST "http://127.0.0.1:8766/stop?k=<sleutel>"`.

## 6. Beheer
- Na een FM-patch: dump opnieuw (Il2CppDumper → `D:\FootballManager\mod\dump`), mod bouwen
  (`dotnet build -c Release` in `mod\FMAfstand`; geen `.cs`-backups in die map laten staan) en naar
  `BepInEx\plugins` kopiëren (kan alleen als FM dicht is).
- Mod uit: `FMAfstand.dll` uit `BepInEx\plugins`; BepInEx weg: zie `mod\bepinex\VERWIJDEREN_OM_TERUG_TE_DRAAIEN.txt`.
- Testen altijd op een **eigen kopie** van een save ("Autonoom …"), nooit op Richards saves.
