#!/usr/bin/env bash
# Bewaakt een lopende run en stopt (exit) bij het eerste dat aandacht vraagt. Bedoeld om op de achtergrond te
# draaien; de uitvoer is de reden van stoppen.
#   bash tools/wacht_run.sh <startregel> [extra-patroon]
# startregel = eerste regel van logs/afstand.out die bij deze run hoort (wc -l + 1 vlak voor POST /start).
# Stopt bij: eind (🏁/💤), stop (✋), fouten, MISLUKT, groot bod, Oranje-problemen, jeugdintake (🌱),
# een gestorven speelthread, een stil log (> 40 min), of een regie die niet meer antwoordt.
cd "$(dirname "$0")/.." || exit 1
S=${1:?startregel}; EXTRA=${2:-}
L=logs/afstand.out; E=logs/afstand.err; E0=$(wc -c < $E)
PAT="✋|🏁|💤|Traceback|groot bod|MISLUKT|niet bevestigd|geen plaats|🌱"
[ -n "$EXTRA" ] && PAT="$PAT|$EXTRA"
while true; do
  sleep 30
  hit=$(tail -n +$S $L | grep -E "$PAT" | tail -5)
  if [ -n "$hit" ]; then echo "$hit"; exit 0; fi
  if [ $(wc -c < $E) -gt $E0 ] && tail -c +$E0 $E | grep -q "Exception in thread"; then echo "THREAD-FOUT"; tail -8 $E; exit 0; fi
  age=$(( $(date +%s) - $(stat -c %Y $L) )); if [ $age -gt 2400 ]; then echo "STIL $age s"; tail -5 $L; exit 0; fi
  st=$(curl -s "http://127.0.0.1:8766/status?k=02da62d8" | python -c "import sys,json;d=json.load(sys.stdin);print(d['loopt'],d['datum'])" 2>/dev/null)
  case "$st" in False*) echo "LOOPT NIET: $st"; tail -5 $L; exit 0;; "") echo "REGIE WEG"; exit 0;; esac
done
