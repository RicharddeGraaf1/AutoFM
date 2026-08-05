# Stijlprofiel — invulgids

Het bestand [config/stijlprofiel.yaml](../config/stijlprofiel.yaml) is waar jouw
voetbalstijl in parameters staat. De beslissingslaag gebruikt het op twee manieren:

1. **Regelmotor** leest de harde waarden (drempels, formaties, mentaliteit per
   scoreverloop) en handelt deterministisch.
2. **LLM-oordeel** krijgt `filosofie` + de rest als context voor grijze
   beslissingen, begrensd door `guardrails`.

## Hoe in te vullen

Begin grof en verfijn na elke testwedstrijd. De waardevolste velden eerst:

- `filosofie` — schrijf 3-5 zinnen alsof je een assistent uitlegt hoe jij speelt.
- `formatie.default` + `mentaliteit.*` — je standaard en je reflex bij voor/achterstand.
- `wissels.*` — wanneer grijp je in? Dit voorkomt domme/late wissels.

## Later: stijl-leren (Fase 5)

In plaats van alles handmatig invullen, kunnen we jouw eigen potjes loggen
(gamestaat + jouw keuze) en daaruit de drempels kalibreren. Het profiel blijft
de leesbare "bron van waarheid"; leren stelt alleen de getallen bij.

## Guardrails zijn heilig

`guardrails` worden **nooit** door de LLM overschreven. De belangrijkste:
`nooit_handelen_buiten_transferraam` — de bot doet geen transfers, punt. Bij het
naderen van een raam stopt hij en seint hij jou.
