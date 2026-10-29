# Plan: spelerseigenschappen (PPM's / traits) gericht aanleren

Stand 20 okt 2026. Idee van Richard: wie (bijna) aan zijn plafond zit — CA dicht bij PA — groeit nauwelijks
nog in attributen; dan maak je hem effectiever met eigenschappen die passen bij zijn rol in onze tactiek.

Bronnen: Passion4FM, *Football Manager Player Traits – Complete Guide* (FM20–FM25, per positie en per trait
de sleutelattributen) — https://www.passion4fm.com/football-manager-player-traits/ ; de genoemde Reddit-post
(r/footballmanagergames, "Understanding Player Preferred Moves – in-depth") kon ik niet ophalen (Reddit
blokkeert); punten daaruit worden aangevuld zodra Richard de kern plakt.

## 1. Hoe het werkt (samengevat)
- Een trait is geen extra attribuut maar een **voorkeur in beslissingen**: hoe vaak de speler iets kiest.
  Hij werkt het best als hij past bij rol, taak en instructies; botst hij ermee, dan wordt hij minder
  uitgevoerd en kan hij het systeem verzwakken.
- Aanleren gaat via **individuele training** (FM26: Squad › Training › Individual Training → speler →
  *Traits Training*). De coach geeft aan of de speler geschikt is (attributen, posities, voorkeursvoet);
  minder geschikt = langer. Afleren van een tegengestelde trait kan een heel seizoen duren.
- Een geblesseerde speler leert niets (voortgang staat stil). Er is extra trainingsbelasting en soms
  wat onvrede.
- Sommige traits gaan alleen via **mentoring** (o.a. *Curls Ball*, *Dwells on Ball*, *Tries To Play Way Out
  Of Trouble*, en de persoonlijkheidstraits) — dat hoort bij de mentorgroepen van fase B.

## 2. Wie komt in aanmerking
- **CA ≥ PA − 5** (aan het plafond) of **27 jaar en ouder** (groei vlakt af). Talenten die nog groeien
  houden hun individuele focus op attributen (*Individual Training Focus*), niet op traits.
- Niet geblesseerd, en **één trait tegelijk** per speler.
- Hoogstens 4 à 5 goede traits per speler; nooit traits die met elkaar of met de rol botsen.

## 3. Welke traits — per rol in Richards tactiek
Tactiek: *Positive 4-2-3-1 DM AM Wide – Custom Gegenpress* (balbezit, hoge druk). Een trait wordt alleen
gekozen als de **sleutelattributen ≥ 13** zijn (en de voorkeursvoet klopt).

| Positie (rol in/uit balbezit) | Gewenst (volgorde = prioriteit) | Sleutelattributen |
|---|---|---|
| Keeper (BGK / SK) | *Uses Long Throws to Start Counter Attacks* | Throwing |
| Centrale verdediger (BCB / CB) | *Plays Short Simple Passes*, *Brings Ball Out Of Defence*, *Marks Opponents Tightly* | Passing+Teamwork+Composure; Dribbling+Anticipation; Marking+Anticipation |
| Back / wingback (WB / FB) | *Gets Forward Whenever Possible*, *Runs With Ball Down Left/Right* | Off the Ball+Decisions; Acceleration+Pace+Agility (sterke voet = flank) |
| Verdedigende middenvelder (DM / PDM) | *Dictates Tempo* (PDM), *Plays Short Simple Passes*, *Stays Back At All Times* (DM) | Teamwork+Passing+Vision; Positioning+Anticipation |
| Aanvallende middenvelder (SS / AM) | *Gets Into Opposition Area*, *Plays One-Twos*, *Tries Killer Balls Often*, *Places Shots* | Acceleration+Finishing; First Touch+Passing+Technique+Vision; Passing+Vision; Finishing+Technique |
| Vleugel (IF / IW, WMF) | *Cuts Inside From Left/Right* (tegenovergestelde voet sterk), *Places Shots*, *Plays One-Twos*, *Runs With Ball Often*, *Gets Into Opposition Area*, *Knocks Ball Past Opponent* (Richard 20 okt: places shots, one-twos en veel dribbelen) | Acceleration+Agility; Finishing+Technique; First Touch+Passing+Technique+Vision; Dribbling; Acceleration+Finishing; Acceleration+Agility+Pace |
| Spits (CFD) | *Plays One-Twos*, *Places Shots*, *Attempts First Time Shots*, *Moves Into Channels* | …; Finishing+Composure+Technique; Off the Ball+Flair+Vision |

**Afleren** (als de speler ze heeft en ze niet passen): *Shoots From Distance* bij Long Shots < 13,
*Tries Long Range Passes* bij verdedigers/DM (wij spelen kort), *Runs With Ball Often* bij CB/DM met
Dribbling < 13, *Tries Long Range Free Kicks* bij Free Kick Taking < 14, *Stays Back At All Times* bij
aanvallende rollen, *Gets Forward Whenever Possible* bij de DM, *Dives Into Tackles* (hoge druk kost dan
kaarten), *Argues With Officials*.

## 4. Hoe de bot het doet
1. **Gegevens**: de huidige traits per speler uit het profiel ("N traits" + namen; de profielroute leest
   ze al), CA/PA/attributen/voorkeursvoet uit de save (clubmodel), positie/rol uit de opstelling.
   Uitzoeken: waar traits in de save staan (dan is FM niet nodig om ze te lezen).
2. **Keuze**: per kandidaat de eerste gewenste trait uit de tabel die hij nog niet heeft en waarvoor hij de
   attributen heeft; is er een te af te leren trait, dan eerst afleren.
3. **Uitvoeren**: in de maandelijkse ronde op het Individual Training-scherm (daar zit de praise-ronde al):
   speler kiezen (`/kies`), regel *Traits Training* → keuzelijst op de gekozen trait (`/lijst`), controleren
   dat de tekst klopt. Loopt er al een trait-training, dan niets doen.
4. **Vastleggen**: besluit "training" in het archief (speler, trait, reden); de volgende maand nakijken of hij
   de trait heeft → afgerond, volgende trait.
5. **Test**: eerst op een wegwerpsave een half seizoen; meten hoeveel traits er bijkomen en of de spelers
   (vorm, gemiddelde beoordeling) beter worden.

## 5. Vragen voor Richard
- Interpretatie klopt: "dicht bij hun CA" = CA dicht bij PA (aan het plafond)?
- Wil je de kernpunten van de Reddit-post plakken (bv. CA-kosten, succeskans, invloed van Determination/
  Professionalism/coaches)? Dan scherp ik de regels aan.
