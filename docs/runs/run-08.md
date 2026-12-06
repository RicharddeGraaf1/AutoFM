# Run 8 — februari tot mei 2031: trainingsschema's, intake, Oranje-kern

## Opdracht
> "je mag verder op de laatste save, overigens wil ik ook dat je training schedules inricht, er zitten nu custom
> schedules bij van ZaaZ 1.2, die zijn goed, de naam van de schedule geeft al aan hoe en wat (obv welke wedstrijden
> er zijn) de game is nu voorbij de transfer window, ik wil dat je een aparte save file maakt en stopt in mei. Vergeet
> niet de goede spelers uit de youth intake te pakken, en die mag je een paar keer save scummen voor model citizens
> of hoge PA." — Richard, 6 dec 2026. Aanvulling: "Nunes is gehuurd, kopen lukte niet overigens."

- **Basis-save:** `Claude - AjaxNL - 7a2` (2031-02-01) — van Richard, niet aangeraakt
- **Kopieën:** `Claude - AjaxNL - 8 - start`, `Claude - AjaxNL - 8` (+ `… 8 - voor wedstrijd`); geheugen `logs/mod_*.8-start.json`
- **regie.json:** carriere `FM27 Claude 8`; routines praise, biedingen, coaches, verlengen, afstoten, scouten, shortlist, jeugd, talenten, oranje, schema (`kopen` uit); ook_gelijk 5; duur tot 2031-05-01
- **Nieuw vooraf:** routine `schema` (training27.schema_ronde), Oranje-kern (routines §3b), Bogers in TALENTEN_27

## Verloop
| Datum (spel) | Gebeurtenis | Actie |
|---|---|---|
| 02-01 | Eerste schemaronde: 15 weken feb–mei gezet | – |
| 02-15 | Schema week 24-02 mislukt: kalender scrolt in de huidige maand naar vandaag | `_rij_y0` meet vanaf een zichtbaar daglabel; opnieuw → goed |
| 03-15 | Schema's 7-04 en 14-04 → Wed-Sat (wedstrijd erbij) | – |
| 03-17 | Oranje-kern: "geen oproepoptie" — selectie vol (26/26), Call Up zit in submenu National Team | `_oranje_plaats`: laagste CA buiten de kern eruit; Strooker, Felida, Albertus opgeroepen (Brobbey, Poku, Post eruit) |
| 03-20 | Registratie interlands: "Ask Assistant to Pick" kiest opnieuw 26 → kern deels weg | **Niet opgelost** (zie open punten) |
| 03-26 | Run stilgevallen: PyAutoGUI-noodstop (muis via hoek rechtsboven naar tweede scherm) | Herstart met POST /start |
| 03-28 | Jeugdintake, 5 pogingen | Cleonise "niet in beeld" → schuifbalk-fix, handmatig getekend |
| 04-22 | Schema's 28-04 en 05-05 → Wed-Sat | – |
| 05-01 | Einddatum; opgeslagen, FM afgesloten | – |

## Uitslagen
20/20 gewonnen (18 club, 2 interlands). Opnieuw gespeeld: 4 mrt 2-1 (4 pogingen), 23 mrt 3-0 (3), 31 mrt NL–Türkiye
4-0 (2), 20 apr 4-1 (4; 0-0 en 2-2 binnen 5 pogingen overgedaan), 29 apr 5-2 (2). Oranje–Türkiye 28 mrt 4-1.

## Jeugdintake
28 mrt, 5 pogingen, 0 Model Citizens (namen en PA identiek per poging). Getekend: Jafar Gravenberch (PA 171),
Aaron Kuiper (164, Elite), Gezim Salihi (139), Bayron Cleonise (134; na fix). Alle 16 kandidaten zitten daarna in de U19.

## Transfers en contracten
- Dortmund €33,5M voor Torrents: afgewezen. Sölvason verhuurd aan FC Volendam (stond op de transferlijst).
- Geen bod ≥ €70M; geen verlengingen in deze periode. Nunes blijft gehuurd van Roma (kopen uit).
- 31 mrt koos het model "Ask Director of Football to Sign Recommended Players"; geen nieuwe spelers gezien.

## Oranje
Kern (PA): Strooker 182, Felida 180, Albertus 179, Van de Ven 175, Bogers 175. Opgeroepen op 17 mrt; bij de registratie
op 20 mrt koos de assistent opnieuw: Strooker, Felida en Albertus vielen weer af, Brobbey en Poku zaten er weer in.

## Spelerontwikkeling
Februari → mei 2031 (PA ≥ 150, alleen eigen spelers; huurlingen/verhuurden apart gemarkeerd):

| Speler | Lft | Team | PA | CA begin | CA eind | Δ |
|---|---|---|---|---|---|---|
| Wagner Leôncio | 20 | Ajax | 200 | 157 | 159 | +2 |
| Márcio Henrique Nunes (huur) | 18 | Ajax | 198 | 161 | 165 | +4 |
| Orlando Accorsini | 18 | Ajax | 194 | 126 | 131 | +5 |
| Franz Schütze | 20 | Ajax | 187 | 133 | 135 | +2 |
| Srđan Ožegović | 19 | Ajax | 185 | 126 | 129 | +3 |
| Malcom De Diego | 19 | Ajax | 180 | 155 | 160 | +5 |
| Irdjoailly Felida | 20 | Ajax | 180 | 135 | 139 | +4 |
| Ryan Fernandez | 19 | verhuurd | 180 | 95 | 100 | +5 |
| Sorandley Albertus | 19 | Ajax | 179 | 143 | 145 | +2 |
| Sebastián Obeso | 20 | Ajax | 176 | 142 | 144 | +2 |
| Marty Bogers | 19 | Ajax | 175 | 144 | 151 | +7 |
| Leo Burić | 18 | Ajax | 175 | 134 | 139 | +5 |
| Jordan Cornelis | 19 | Ajax | 174 | 148 | 153 | +5 |
| Carlos Enrique Yeh | 19 | Ajax | 173 | 142 | 145 | +3 |
| Jafar Gravenberch | 16 | Ajax U19 | 171 | – | 82 | nieuw |
| Antonio Arena | 22 | Ajax | 168 | 162 | 167 | +5 |
| Belal Ateya | 23 | Ajax | 165 | 140 | 144 | +4 |
| Aaron Kuiper | 15 | Ajax U19 | 164 | – | 85 | nieuw |
| Jorthy Mokio | 23 | Ajax | 163 | 157 | 157 | 0 |
| Laciné Megnan | 21 | Ajax | 160 | 160 | 160 | 0 |
| Aymen Amaaouch | 21 | Ajax | 160 | 154 | 154 | 0 |
| Dies Janse | 25 | Ajax | 159 | 157 | 159 | +2 |
| Adnan Dadić | 18 | verhuurd | 157 | 114 | 118 | +4 |
| Billy-Paul Mavudia | 22 | Jong Ajax | 156 | 99 | 99 | 0 |
| Robert Braber | 20 | Ajax | 155 | 123 | 123 | 0 |
| Denzel Darko | 21 | Jong Ajax | 153 | 116 | 116 | 0 |
| Mohamed Abdalla | 21 | verhuurd | 151 | 128 | 128 | 0 |
| Emre Ünüvar | 23 | verhuurd | 150 | 112 | 112 | 0 |

Duiding: Bogers (+7) groeit het snelst; Leôncio (PA 200) maar +2 in drie maanden. Mokio, Amaaouch, Mavudia en Darko
staan stil; Braber was geblesseerd.

## Problemen en fixes
| Probleem | Oorzaak | Fix (bestand) | Getest? |
|---|---|---|---|
| Schema-week niet gezet | Kalender scrolt naar vandaag | `_rij_y0` meet vanaf zichtbaar daglabel (training27.py) | ja |
| Oranje "geen oproepoptie" | Selectie vol; optie in submenu National Team | `_oranje_plaats` + submenu (routines.py §3b) | ja |
| Oranje-kern weg na registratie | "Ask Assistant to Pick" kiest opnieuw | – | nee, juni 2031 |
| Run stil om 13:25 | PyAutoGUI-noodstop door muis in de hoek | herstart; geen codefix | – |
| Cleonise geen contract | Kandidaat onder de vouw; muiswiel scrolt niet in FM27 | `_kandidaat27_in_beeld` sleept de schuifbalk (routines.py) | handmatig ja, in run nee |

## Controle tegen de opdracht
- [x] Verder vanaf de laatste save, aparte save, gestopt in mei (1 mei 2031)
- [x] Trainingsschema's ingericht met de ZaZ 1.2-schema's, wekelijks bijgehouden (alleen eerste elftal)
- [x] Goede spelers uit de intake getekend (PA ≥ 130), 5 keer gescumd — geen Model Citizen gevonden
- [ ] Oranje vaste kern: wel opgeroepen, maar niet in de geregistreerde selectie

## Open punten voor de volgende run
- Oranje-registratie: bij "Ask Assistant to Pick" de kern weer aanzetten of zonder assistent indienen (live uitzoeken, juni 2031).
- Schema's voor Jong Ajax/U19 (B Teams- en U18_U19-schema's bestaan) — Richard vragen.
- Nunes: weer bieden vóór de zomer? — Richard vragen.
- Ateya's Yearly Wage Rise nooit gecontroleerd.
