"""Fase 3 van docs/TRACER_PLAN.md — de logica zichtbaar op de schermen.

Richards vraag (23/8) was letterlijk: "maak de exacte logica van de code
visueel t.o.v. de schermen, om zo te kijken waar de problemen zitten".
Fase 1 legde de beslissingen vast, fase 2 maakte ze offline herhaalbaar;
hier worden ze zichtbaar.

Twee ingangen:

- `autofm wat <screenshot.png>` — draait `FrameAnalyse` + `beslis()` op één
  beeld en tekent een overlay: elk gezocht target met zijn score (groen op
  of boven de drempel, rood eronder), een kruis op het klikpunt en een
  tekstbalk met classificatie, tak en reden. Dit is dezelfde code die de
  lus draait, geen nabouw.
- `autofm replay <logs/trace/rXXXX>` — bouwt uit een echte run één
  `replay.html`: alle ticks doorbladerbaar, per tick het frame met dezelfde
  overlay, de acties, het effect en de staat-delta. De overlay komt uit de
  trace-data, niet uit een herberekening — je ziet dus wat er tóén gebeurde.
  Met `--herbereken` draait `beslis()` opnieuw over de bewaarde frames en
  toont het verschil ("wat zou hij nú doen"), het vangnet na een fix.
"""
from __future__ import annotations

import argparse
import html
import json
import unicodedata
from datetime import date
from pathlib import Path

import cv2

from autofm.config import load_settings, load_style
from autofm.orchestrator.beslis import BeslisCfg, Besluit, LusStaat, beslis
from autofm.perception.frame import FrameAnalyse
from autofm.perception.screens import ScreenClassifier
from autofm.perception.templates import TemplateMatcher

# Takken die hun beslissing niet zonder handelen kunnen nemen en daarom in
# de lus zijn blijven staan (plan §5.2). Die tonen we eerlijk als zodanig
# in plaats van te doen alsof de overlay het hele verhaal vertelt.
_INLINE_UITLEG = {
    "uitslag_scan": "inline: de uitslag-scan navigeert zelf (niet gesimuleerd)",
    "inbox": "inline: scouting-afhandeling met persistente sets "
             "(niet gesimuleerd)",
    "full_time_report": "inline: uitslag lezen + herladen in één keten "
                        "(niet gesimuleerd)",
    "overig_onbekend": "inline: 1,2s bedenktijd, daarna opnieuw kijken",
}

GROEN = (60, 200, 60)
ROOD = (60, 60, 235)
GEEL = (0, 215, 255)
GRIJS = (150, 150, 150)


def _ascii(t: str) -> str:
    """cv2.putText kan alleen ASCII — vandaar deze vouw.

    Zonder dit verschijnen '?'-blokjes precies in de redenen en meldingen
    die de overlay leesbaar moeten maken.
    """
    vervang = {"→": "->", "←": "<-", "×": "x", "—": "-", "–": "-",
               "’": "'", "“": '"', "”": '"', "≥": ">=", "≤": "<=",
               "✋": "[!]", "⚡": "[!]", "🛑": "[stop]", "📉": "[-]",
               "⚽": "[bal]", "🔁": "[herlaad]", "🧐": "[?]", "🤔": "[?]",
               "❓": "[?]", "⏳": "[wacht]", "🪟": "[venster]", "🏋️": "[gym]"}
    for k, v in vervang.items():
        t = t.replace(k, v)
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()


def _bouwstenen():
    """targets/classifier/engine zoals de lus ze opbouwt."""
    settings = load_settings()
    style = load_style()
    engine = settings.get("perception", {}).get("ocr_engine") or "rapid"
    return (settings, style, TemplateMatcher("assets/targets", threshold=0.80),
            ScreenClassifier(settings), engine)


def _staat_uit_json(pad: str | None) -> LusStaat:
    """Neutrale staat, of een naspeelbare situatie uit een JSON-bestand.

    Zelfde veldnamen als het `staat`-blok in de trace, zodat je een
    incident letterlijk kunt naspelen: `{"wedstrijd_net_gestart": true}`
    zet de uitslag-scan aan, `{"gemeld": ["ir_onbeschikbaar"]}` laat zien
    waarom de lus op een wedstrijddag stil bleef.
    """
    if not pad:
        return LusStaat()
    ruw = json.loads(Path(pad).read_text(encoding="utf-8"))
    velden = {}
    for k, v in ruw.items():
        if k not in LusStaat.__dataclass_fields__:
            continue
        if k == "gemeld":
            v = frozenset(v or ())
        elif k in ("laatste_datum", "laatste_praise") and isinstance(v, str):
            v = date.fromisoformat(v)
        velden[k] = v
    return LusStaat(**velden)


# ── overlay tekenen ──────────────────────────────────────────────────────
def teken_overlay(img, zoekacties, regels, klikpunt=None):
    """Frame + kaders om gezochte targets + kruis op het klikpunt.

    `zoekacties` is een lijst dicts met doel/raak/score/drempel/xy/wh —
    exact het formaat dat de tracer wegschrijft, zodat replay en `wat`
    dezelfde tekenroutine delen.
    """
    doek = img.copy()
    for z in zoekacties:
        if not z.get("xy"):
            continue                      # niets gevonden om te tekenen
        x, y = z["xy"]
        w, h = z.get("wh", (40, 20))
        raak = bool(z.get("raak"))
        kleur = GROEN if raak else ROOD
        cv2.rectangle(doek, (x, y), (x + w, y + h), kleur, 2)
        score = z.get("score")
        eis = z.get("drempel")
        label = _ascii(z["doel"])
        if score is not None:
            label += f" {score:.2f}"
            if not raak and eis is not None:
                label += f" <{eis:.2f}"   # waarom hij niet meetelde
        _tekst_met_kader(doek, label, (x, max(14, y - 6)), kleur)

    if klikpunt is not None:
        kx, ky = klikpunt
        cv2.drawMarker(doek, (kx, ky), GEEL, cv2.MARKER_CROSS, 34, 3)
        cv2.circle(doek, (kx, ky), 16, GEEL, 2)

    band = 26 * len(regels) + 16
    uit = cv2.copyMakeBorder(doek, 0, band, 0, 0, cv2.BORDER_CONSTANT,
                             value=(24, 24, 24))
    y = doek.shape[0] + 24
    for i, r in enumerate(regels):
        cv2.putText(uit, _ascii(r), (16, y), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (235, 235, 235) if i == 0 else (190, 190, 190), 1,
                    cv2.LINE_AA)
        y += 26
    return uit


def _tekst_met_kader(doek, tekst, punt, kleur) -> None:
    """Labels leesbaar houden ook op een lichte UI-achtergrond."""
    (tw, th), _ = cv2.getTextSize(tekst, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
    x, y = punt
    cv2.rectangle(doek, (x, y - th - 4), (x + tw + 6, y + 3), (20, 20, 20), -1)
    cv2.putText(doek, tekst, (x + 3, y - 2), cv2.FONT_HERSHEY_SIMPLEX,
                0.45, kleur, 1, cv2.LINE_AA)


def _klikpunt(b: Besluit):
    if b.doel is None:
        return None
    return (int(b.doel.x + b.doel.w // 2), int(b.doel.y + b.doel.h // 2))


def _besluit_regels(fa: FrameAnalyse, b: Besluit) -> list[str]:
    a = fa.anchor()
    regels = [f"scherm: {fa.label}  (bron={a.source or '-'}, "
              f"score={float(a.score or 0):.2f})"]
    if fa.schaal != 1.0:
        echt_h = round(fa.hoogte * fa.schaal)
        echt_b = round(fa.breedte * fa.schaal)
        regels[0] += f"   schaal {fa.schaal:.3f} (echt {echt_b}x{echt_h})"
    regels.append(f"tak: {b.tak}   actie: {b.actie}"
                  + (f"   flow: {b.flow}" if b.flow else ""))
    regels.append(f"reden: {b.reden or '-'}")
    if b.tak in _INLINE_UITLEG:
        regels.append(_INLINE_UITLEG[b.tak])
    elif b.actie == "tak_inline":
        regels.append(f"inline: meerstaps-flow '{b.flow or b.tak}' "
                      f"(hier alleen de trigger, niet de hele keten)")
    p = _klikpunt(b)
    if p is not None:
        echt = (round(p[0] * fa.schaal), round(p[1] * fa.schaal))
        regels.append(f"klik: {b.wat or b.doel.label} @ {p} genormaliseerd"
                      + (f" -> {echt} op het scherm" if fa.schaal != 1.0
                         else ""))
    if b.meld_tekst:
        regels.append(f"melding ({b.meld_sleutel}): {b.meld_tekst[:90]}")
    return regels


def _zoek_dicts(rauw) -> list[dict]:
    """(doel, match, drempel, box) uit de callback → trace-formaat."""
    uit = []
    for doel, m, eis, box in rauw:
        d = {"doel": doel, "raak": m is not None and m.score >= eis,
             "box": box}
        if m is not None:
            d.update(score=round(float(m.score), 3),
                     xy=[int(m.x), int(m.y)], wh=[int(m.w), int(m.h)])
        if eis is not None:
            d["drempel"] = float(eis)
        uit.append(d)
    return uit


# ── autofm wat ───────────────────────────────────────────────────────────
def wat(png: str, staat_pad: str | None = None, uit_pad: str | None = None) -> int:
    """Wat zou de lus op dit beeld doen, en waarom?"""
    img = cv2.imread(png)
    if img is None:
        print(f"Kan {png} niet lezen.")
        return 2
    settings, style, targets, clf, engine = _bouwstenen()
    rauw: list = []
    fa = FrameAnalyse(img, targets, clf, engine,
                      op_zoek=lambda d, m, e, b: rauw.append((d, m, e, b)))
    b = beslis(fa, _staat_uit_json(staat_pad), BeslisCfg.uit(settings, style))

    regels = _besluit_regels(fa, b)
    for r in regels:
        print(r)
    zoek = _zoek_dicts(rauw)
    if zoek:
        print("zoekacties:")
        for z in zoek:
            merk = "+" if z["raak"] else "-"
            print(f"  {merk} {z['doel']:<18} score="
                  f"{z.get('score', float('nan')):.3f}"
                  f"  drempel={z.get('drempel', 0):.2f}"
                  f"  {z.get('box') or 'volledig frame'}")

    # bewust niet naast het bronbestand: `logs/screens/` is template-
    # materiaal voor de matching en hoort schoon te blijven.
    doel = (Path(uit_pad) if uit_pad
            else Path("logs/uitleg") / (Path(png).stem + "_overlay.png"))
    doel.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(doel), teken_overlay(fa.img, zoek, regels, _klikpunt(b)))
    print(f"overlay: {doel}")
    return 0


# ── autofm replay ────────────────────────────────────────────────────────
def _lees_trace(map_: Path) -> tuple[dict, list[dict], dict]:
    meta, ticks, einde = {}, [], {}
    for regel in (map_ / "trace.jsonl").read_text(encoding="utf-8").splitlines():
        if not regel.strip():
            continue
        r = json.loads(regel)
        if r.get("soort") == "run":
            meta = r
        elif r.get("soort") == "einde":
            einde = r
        elif "tick" in r:
            # traces van vóór 23/8 hebben `meld` als losse dict i.p.v. een
            # lijst (één melding per tick kon toen de vorige overschrijven).
            # Hier gelijktrekken, anders struikelt elke consument erover.
            if isinstance(r.get("meld"), dict):
                r["meld"] = [r["meld"]]
            ticks.append(r)
    return meta, ticks, einde


def _herstel_raak(ticks: list[dict]) -> int:
    """Oude traces: `raak` stond er ook bij een score onder de drempel.

    Gefixt in trace.py op 23/8, maar de runs van daarvóór liggen er nog —
    en juist die wil je terugkijken. Score en drempel staan in het record,
    dus het is alsnog exact te herleiden; anders zou de replay elk gemist
    target groen tonen.
    """
    hersteld = 0
    for t in ticks:
        for z in t.get("zoek", []):
            if "score" in z and "drempel" in z:
                juist = z["score"] >= z["drempel"]
                if juist != z.get("raak"):
                    z["raak"] = juist
                    hersteld += 1
    return hersteld


def _staat_delta(ticks: list[dict]) -> None:
    """Per tick alleen de veranderde tellers bijschrijven.

    Een volledige staat-dump per tick is onleesbaar; wat je wilt zien is
    het moment waaróp een teller omsloeg (ir_mislukt 0 -> 1 is het begin
    van een probleem).
    """
    vorige: dict = {}
    for t in ticks:
        st = t.get("staat") or {}
        t["_delta"] = {k: v for k, v in st.items() if vorige.get(k) != v}
        vorige = st


def replay(map_pad: str, herbereken: bool = False) -> int:
    map_ = Path(map_pad)
    if not (map_ / "trace.jsonl").exists():
        print(f"Geen trace.jsonl in {map_}")
        return 2
    meta, ticks, einde = _lees_trace(map_)
    hersteld = _herstel_raak(ticks)
    if hersteld:
        print(f"  ({hersteld} zoekregels bijgesteld: 'raak' stond in oude "
              f"traces ook bij een score onder de drempel)")
    _staat_delta(ticks)

    if herbereken:
        _herbereken(map_, ticks)

    data = json.dumps({"meta": meta, "ticks": ticks, "einde": einde},
                      ensure_ascii=False, default=str)
    # '</script>' in de data zou de tag vroegtijdig sluiten; '<' escapen is
    # geldig JSON én geldige JS.
    data = data.replace("<", "\\u003c")
    doel = map_ / "replay.html"
    doel.write_text(_HTML.replace("__DATA__", data)
                    .replace("__RUNID__", html.escape(str(meta.get("runid", map_.name)))),
                    encoding="utf-8")
    met_beeld = sum(1 for t in ticks if (t.get("frame") or {}).get("jpg"))
    print(f"replay: {doel}  ({len(ticks)} ticks, {met_beeld} met beeld)")
    return 0


def _herbereken(map_: Path, ticks: list[dict]) -> None:
    """`beslis()` opnieuw over de bewaarde frames — wat zou hij nú doen?

    Het vangnet na een fix: verandert er een tak op een frame waar dat niet
    de bedoeling was, dan zie je dat hier vóór de volgende nachtrun.

    **Lees de uitkomst met beleid.** De frames worden als JPEG bewaard, en
    OCR is gevoelig voor compressie-artefacten: op een tekstrijk scherm
    verschilden 24 van de ~125 tokens al tussen twee JPEG-kwaliteiten
    (gemeten 23/8). Een OCR-geclassificeerd scherm kan daardoor ánders
    uitkomen dan tijdens de run, en dan verschilt de tak door het beeld en
    niet door de code. Daarom wordt de classificatie apart vergeleken: pas
    een andere tak bij een *gelijke* classificatie is een echt signaal.
    Wie dit scherper wil: `trace.jpeg_kwaliteit` omhoog in settings.yaml.
    """
    settings, style, targets, clf, engine = _bouwstenen()
    cfg = BeslisCfg.uit(settings, style)
    gedaan = anders_tak = anders_scherm = 0
    for t in ticks:
        naam = (t.get("frame") or {}).get("jpg")
        if not naam or not (map_ / naam).exists():
            continue
        img = cv2.imread(str(map_ / naam))
        if img is None:
            continue
        staat = _staat_uit_dict(t.get("staat") or {})
        fa = FrameAnalyse(img, targets, clf, engine)
        b = beslis(fa, staat, cfg)
        toen_scherm = (t.get("classificatie") or {}).get("label")
        scherm_anders = fa.label != toen_scherm
        t["_nu"] = {"tak": b.tak, "actie": b.actie, "reden": b.reden,
                    "scherm": fa.label, "scherm_anders": scherm_anders,
                    "anders": b.tak != t.get("tak")}
        gedaan += 1
        anders_tak += t["_nu"]["anders"]
        anders_scherm += scherm_anders
        print(f"  herberekend: {gedaan} frame(s)", end="\r")
    if gedaan:
        echt = sum(1 for t in ticks if t.get("_nu")
                   and t["_nu"]["anders"] and not t["_nu"]["scherm_anders"])
        print(f"  herberekend: {gedaan} frame(s); {anders_tak} andere tak, "
              f"waarvan {anders_scherm} met een andere classificatie van het "
              f"bewaarde JPEG-frame.")
        print(f"  -> {echt} tick(s) met een andere tak bij gelijke "
              f"classificatie (dát is het signaal).")


def _staat_uit_dict(st: dict) -> LusStaat:
    velden = {}
    for k, v in st.items():
        if k not in LusStaat.__dataclass_fields__:
            continue
        if k == "gemeld":
            v = frozenset(v or ())
        elif k in ("laatste_datum", "laatste_praise") and isinstance(v, str):
            try:
                v = date.fromisoformat(v)
            except ValueError:
                continue
        velden[k] = v
    return LusStaat(**velden)


# De HTML is bewust één bestand zonder externe verwijzingen (geen netwerk):
# de frames staan als losse JPEG's naast replay.html in dezelfde map, dus
# relatieve verwijzingen werken offline én houden het bestand klein — 250
# frames base64 erin zou tientallen MB's kosten.
_HTML = """<!doctype html>
<html lang="nl"><head><meta charset="utf-8">
<title>AutoFM replay __RUNID__</title>
<style>
 :root { color-scheme: dark; }
 body { margin:0; font:13px/1.5 Consolas,monospace; background:#151515;
        color:#ddd; display:flex; height:100vh; overflow:hidden; }
 #lijst { width:340px; overflow-y:auto; border-right:1px solid #333; }
 #lijst div.t { padding:5px 9px; border-bottom:1px solid #232323;
                cursor:pointer; white-space:nowrap; overflow:hidden;
                text-overflow:ellipsis; }
 #lijst div.t:hover { background:#1e1e1e; }
 #lijst div.t.aan { background:#2b3a2b; }
 #lijst div.t.beeld { border-left:3px solid #4a4; }
 #lijst div.t.melding { border-left:3px solid #da3; }
 #detail { flex:1; overflow-y:auto; padding:14px 18px; }
 h1 { font-size:15px; margin:0 0 8px; }
 .nr { color:#888; }
 .tak { color:#8c8; }
 .meld { color:#eb6; }
 .anders { color:#f77; font-weight:bold; }
 table { border-collapse:collapse; margin:8px 0; }
 td,th { padding:2px 10px 2px 0; text-align:left; vertical-align:top; }
 th { color:#888; font-weight:normal; }
 .beeldhouder { position:relative; display:inline-block; max-width:100%; }
 .beeldhouder img { max-width:100%; display:block; }
 .kader { position:absolute; border:2px solid #4a4; box-sizing:border-box; }
 .kader.mis { border-color:#c44; }
 .kader span { position:absolute; top:-17px; left:0; background:#000c;
               font-size:10px; padding:0 3px; white-space:nowrap; }
 .kruis { position:absolute; width:26px; height:26px; margin:-13px 0 0 -13px;
          border:2px solid #fc0; border-radius:50%; }
 .kruis::before,.kruis::after { content:''; position:absolute; background:#fc0; }
 .kruis::before { left:11px; top:-9px; width:2px; height:40px; }
 .kruis::after { top:11px; left:-9px; height:2px; width:40px; }
 .leeg { color:#666; }
 kbd { background:#333; border-radius:3px; padding:1px 5px; }
</style></head><body>
<div id="lijst"></div><div id="detail"></div>
<script>
const D = __DATA__;
const lijst = document.getElementById('lijst');
const detail = document.getElementById('detail');
let actief = 0;

function acties(t) {
  return (t.acties || []).map(a => a.soort + (a.wat ? ':' + a.wat :
         (a.stap ? ':' + a.stap : ''))).join(', ');
}
D.ticks.forEach((t, i) => {
  const d = document.createElement('div');
  d.className = 't' + ((t.frame && t.frame.jpg) ? ' beeld' : '')
              + (t.meld ? ' melding' : '');
  const c = t.classificatie || {};
  d.innerHTML = '<span class="nr">' + String(t.tick).padStart(4, '0') + '</span> '
    + (c.label || '?') + ' <span class="tak">' + (t.tak || '-') + '</span>';
  d.onclick = () => toon(i);
  lijst.appendChild(d);
});

function rij(k, v) { return '<tr><th>' + k + '</th><td>' + v + '</td></tr>'; }

function toon(i) {
  actief = i;
  [...lijst.children].forEach((e, j) => e.classList.toggle('aan', j === i));
  lijst.children[i].scrollIntoView({block: 'nearest'});
  const t = D.ticks[i], c = t.classificatie || {}, f = t.frame || {};
  let h = '<h1>tick ' + t.tick + ' &middot; ' + (c.label || '?')
        + ' <span class="nr">(' + (c.bron || '-') + ', ' + (c.score || 0) + ')</span></h1>';
  h += '<table>';
  h += rij('tak', '<span class="tak">' + (t.tak || '-') + '</span>');
  if (t.reden) h += rij('reden', t.reden);
  if (t._nu) h += rij('nu', (t._nu.anders ? '<span class="anders">' + t._nu.tak
        + ' &ne; ' + (t.tak || '-') + '</span>' : t._nu.tak + ' (gelijk)')
        + ' &mdash; ' + t._nu.reden
        + (t._nu.scherm_anders ? '<br><span class="meld">let op: het bewaarde '
           + 'JPEG-frame classificeert nu als ' + t._nu.scherm + ' i.p.v. '
           + ((t.classificatie || {}).label || '?') + ' &mdash; het verschil '
           + 'zit dan in het beeld, niet in de code</span>' : ''));
  if (t.prechecks && Object.keys(t.prechecks).length)
    h += rij('prechecks', JSON.stringify(t.prechecks));
  if (t.acties && t.acties.length)
    h += rij('acties', t.acties.map(a => JSON.stringify(a)).join('<br>'));
  if (t.effect) h += rij('effect', t.effect.veranderd ? 'scherm veranderde'
        : '<span class="meld">geen effect (dode klik)</span>');
  if (t.meld) h += rij('melding', [].concat(t.meld).map(m =>
        '<span class="meld">' + m.tekst + '</span>').join('<br>'));
  if (t.overgeslagen) h += rij('overgeslagen', t.overgeslagen + ' tick(s) '
        + (t.overgeslagen_reden ? '(' + Object.entries(t.overgeslagen_reden)
             .map(([r, n]) => n + 'x ' + r).join(', ') + ')' : ''));
  if (t._delta && Object.keys(t._delta).length)
    h += rij('staat &Delta;', JSON.stringify(t._delta));
  h += '</table>';

  if (f.jpg) {
    const bx = (t.zoek || []).filter(z => z.xy).map(z => {
      const [x, y] = z.xy, [w, hh] = z.wh || [40, 20];
      const pw = f.px ? f.px[0] : 1936, ph = f.px ? f.px[1] : 1048;
      return '<div class="kader' + (z.raak ? '' : ' mis') + '" style="left:'
        + (100 * x / pw) + '%;top:' + (100 * y / ph) + '%;width:'
        + (100 * w / pw) + '%;height:' + (100 * hh / ph) + '%"><span>'
        + z.doel + ' ' + (z.score !== undefined ? z.score : '') + '</span></div>';
    }).join('');
    const klik = (t.acties || []).filter(a => a.xy_norm).map(a => {
      const pw = f.px ? f.px[0] : 1936, ph = f.px ? f.px[1] : 1048;
      return '<div class="kruis" style="left:' + (100 * a.xy_norm[0] / pw)
        + '%;top:' + (100 * a.xy_norm[1] / ph) + '%"></div>';
    }).join('');
    h += '<div class="beeldhouder"><img src="' + f.jpg + '">' + bx + klik + '</div>';
    h += '<p class="nr">beeld bewaard omdat: ' + (f.reden || '?') + '</p>';
  } else {
    h += '<p class="leeg">geen frame bewaard voor deze tick '
       + '(alleen bij melding, flowstap, dode klik of schermwissel)</p>';
    if (t.zoek && t.zoek.length) h += '<table><tr><th>doel</th><th>score</th>'
       + '<th>raak</th></tr>' + t.zoek.map(z => '<tr><td>' + z.doel + '</td><td>'
       + (z.score !== undefined ? z.score : '-') + '</td><td>'
       + (z.raak ? 'ja' : 'nee') + '</td></tr>').join('') + '</table>';
  }
  detail.innerHTML = h;
}

document.onkeydown = e => {
  if (e.key === 'ArrowDown' || e.key === 'j') { toon(Math.min(actief + 1, D.ticks.length - 1)); e.preventDefault(); }
  if (e.key === 'ArrowUp' || e.key === 'k') { toon(Math.max(actief - 1, 0)); e.preventDefault(); }
  if (e.key === 'n') {   // volgende tick met beeld
    for (let i = actief + 1; i < D.ticks.length; i++)
      if (D.ticks[i].frame && D.ticks[i].frame.jpg) { toon(i); break; }
  }
};
if (D.ticks.length) toon(0);
</script></body></html>
"""


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="autofm uitleg")
    sub = p.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("wat")
    w.add_argument("png")
    w.add_argument("--staat")
    r = sub.add_parser("replay")
    r.add_argument("map")
    r.add_argument("--herbereken", action="store_true")
    a = p.parse_args(argv)
    if a.cmd == "wat":
        return wat(a.png, a.staat)
    return replay(a.map, a.herbereken)


if __name__ == "__main__":
    raise SystemExit(main())
