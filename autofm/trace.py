"""Beslis-tracer voor de seizoenslus (fase 1 van docs/TRACER_PLAN.md).

Waarom: tot nu toe legde de lus alleen screenshots vast, geen beslissingen.
Elke root-cause-analyse was daardoor forensiek achteraf — "de knop stond er
wel, waarom klikte hij niet?" is uit een los beeld niet te beantwoorden.
Deze tracer schrijft per verwerkte tick één JSONL-regel met alles wat de
beslissing bepaalde: classificatie, welke pre-checks vuurden, de gekozen
tak, zoekscores (**inclusief missers**), klikpunten, of het scherm reageerde
en de relevante lus-tellers.

Ontwerpregels:
- **Geen eigen waarneming.** De tracer doet geen OCR en geen matching; hij
  serialiseert alleen wat de lus toch al berekend heeft. Kosten ≈ een dict
  vullen + één regel schrijven.
- **Nooit een crash-oorzaak.** Elke methode vangt zijn eigen fouten; bij de
  eerste fout degradeert de tracer naar no-op met één waarschuwing. Een
  kapotte tracer mag nooit een run stilleggen.
- **Frames spaarzaam.** Niet elke tick een JPEG (een run van uren zou
  honderden MB's kosten): alleen bij meldingen, flowstappen, effectloze
  kliks en schermwisselingen, met een harde bovengrens per run. Gemeten op
  echte FM-frames: ~190 KB per JPEG, dus de standaardcap van 250 komt op
  ±45 MB per run. Meldingen tellen niet mee in die cap — juist die frames
  zijn het bewijsmateriaal waar de handoffs om vragen.
"""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

import cv2

# Frames die zonder meer bewaard blijven, ook boven de bovengrens: bij een
# melding wil je áltijd het beeld erbij (dat is precies het bewijsmateriaal
# waar de handoffs om vragen).
_ALTIJD = ("meld",)


class Tracer:
    """Schrijft per tick één record naar logs/trace/<runid>/trace.jsonl."""

    def __init__(self, basis_dir: str | Path, aan: bool = True,
                 max_frames: int = 250, jpeg_kwaliteit: int = 65) -> None:
        self.aan = bool(aan)
        self.max_frames = max_frames
        self.kwaliteit = jpeg_kwaliteit
        self.runid = "r" + datetime.now().strftime("%Y%m%d_%H%M%S")
        self.dir = Path(basis_dir) / self.runid
        self._rec: dict = {}
        self._img = None
        self._img_reden = ""
        self._frames = 0
        self._overgeslagen = 0
        self._redenen: dict[str, int] = {}
        self._tick = 0
        self._kapot = False
        self._vorige_klik = None
        if not self.aan:
            return
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            self._pad = self.dir / "trace.jsonl"
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    # ── interne hulp ────────────────────────────────────────────────────
    def _defect(self, e: Exception) -> None:
        """Eén waarschuwing, daarna stil uitschakelen."""
        if not self._kapot:
            self._kapot = True
            self.aan = False
            try:
                print(f"    (tracer uitgeschakeld na fout: {e!r})")
            except Exception:  # noqa: BLE001
                pass

    def _schrijf(self, rec: dict) -> None:
        with open(self._pad, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")

    # ── run-niveau ──────────────────────────────────────────────────────
    def start(self, meta: dict) -> None:
        """Eerste regel van het bestand: waar draaide deze run op."""
        if not self.aan:
            return
        try:
            self._schrijf({"soort": "run", "runid": self.runid,
                           "t": datetime.now().isoformat(timespec="seconds"),
                           **meta})
        except Exception as e:  # noqa: BLE001
            self._defect(e)
            return
        # console-output apart: een console die geen UTF-8 aankan (cp1252 op
        # Windows) mag de tracer niet uitschakelen — daarom ASCII én een
        # eigen vangnet rond de print.
        try:
            print(f"    tracer actief -> {self._pad}")
        except Exception:  # noqa: BLE001
            pass

    def overgeslagen(self, reden: str = "zelfde beeld") -> None:
        """Tick zonder verwerking; telt mee in het volgende record.

        De reden hoort erbij (handoff 24/8, meetpunt B): stond de bot te
        wachten op vensterfocus, of was hij simpelweg traag? Zonder dit
        onderscheid is een gat tussen twee tijdstempels niet te duiden — en
        juist "wat deed hij die 8 minuten" is de vraag die een trace hoort
        te beantwoorden.
        """
        self._overgeslagen += 1
        self._redenen[reden] = self._redenen.get(reden, 0) + 1

    # ── tick-niveau ─────────────────────────────────────────────────────
    def begin(self, frame_px=None, schaal: float = 1.0) -> None:
        """Nieuwe tick; sluit een eventueel nog open record impliciet af.

        Bewust impliciet: de hoofdlus verlaat een tick via een tiental
        `continue`-paden. Zou elk pad zelf `eind()` moeten aanroepen, dan
        was één vergeten pad genoeg om records te verliezen — precies het
        soort stille gat dat deze tracer moet uitbannen."""
        if not self.aan:
            return
        try:
            if self._rec:
                self.eind()
            self._tick += 1
            self._rec = {"tick": self._tick,
                         "t": datetime.now().isoformat(timespec="milliseconds"),
                         "zoek": [], "acties": [], "prechecks": {}}
            if self._overgeslagen:
                self._rec["overgeslagen"] = self._overgeslagen
                self._rec["overgeslagen_reden"] = dict(self._redenen)
                self._overgeslagen = 0
                self._redenen = {}
            if frame_px is not None:
                self._rec["frame"] = {"px": list(frame_px),
                                      "schaal": round(float(schaal), 4)}
            self._img = None
            self._img_reden = ""
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    def beeld(self, img) -> None:
        """Het (genormaliseerde) frame van deze tick, voor als het bewaard moet."""
        self._img = img

    def classificatie(self, anchor, gewisseld: bool = False) -> None:
        if not self.aan:
            return
        try:
            self._rec["classificatie"] = {
                "label": getattr(anchor, "label", None)
                or getattr(getattr(anchor, "screen", None), "value", None),
                "bron": getattr(anchor, "source", None),
                "score": round(float(getattr(anchor, "score", 0) or 0), 3),
                "gewisseld": bool(gewisseld)}
            if gewisseld:
                self._img_reden = self._img_reden or "schermwissel"
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    def precheck(self, naam: str, waarde) -> None:
        if not self.aan:
            return
        try:
            self._rec.setdefault("prechecks", {})[naam] = waarde
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    def tak(self, naam: str, reden: str = "") -> None:
        if not self.aan:
            return
        try:
            self._rec["tak"] = naam
            if reden:
                self._rec["reden"] = reden
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    def zoek(self, doel: str, match, drempel=None, box: str = "") -> None:
        """Zoekactie die de beslissing bepaalde — mét misser.

        `raak` moet de dréempel weerspiegelen, niet "is er een beste match".
        De waarnemingslaag geeft ook bij een misser het beste kandidaat-
        gebied door (dát is juist het bewijsmateriaal: "de knop stond er,
        score net te laag"), dus zonder deze vergelijking stond er tot
        23/8 `raak: true` bij een score van 0.0 — en zou de replay elk
        gemist target groen kleuren.
        """
        if not self.aan:
            return
        try:
            raak = match is not None and (drempel is None
                                          or match.score >= drempel)
            r = {"doel": doel, "raak": raak}
            if match is not None:
                r["score"] = round(float(match.score), 3)
                r["xy"] = [int(match.x), int(match.y)]
                r["wh"] = [int(match.w), int(match.h)]
            if drempel is not None:
                r["drempel"] = float(drempel)
            if box:
                r["box"] = box
            self._rec.setdefault("zoek", []).append(r)
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    def actie(self, soort: str, **kv) -> None:
        if not self.aan:
            return
        try:
            self._rec.setdefault("acties", []).append({"soort": soort, **kv})
            if soort in ("flowstap", "toets"):
                self._img_reden = self._img_reden or soort
            if soort == "klik":
                # exact dezelfde klik als de vorige tick = iets werkt niet
                # (tracer-run 23/8: 2x dezelfde scouting-klik zonder frame,
                # waardoor de oorzaak alleen via een rekensom te vinden was)
                vinger = (kv.get("wat"), tuple(kv.get("xy_norm") or ()))
                if vinger == self._vorige_klik and vinger[1]:
                    self._img_reden = "herhaalde klik"
                self._vorige_klik = vinger
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    def effect(self, veranderd: bool) -> None:
        if not self.aan:
            return
        try:
            self._rec["effect"] = {"veranderd": bool(veranderd)}
            if not veranderd:
                self._img_reden = "geen effect"  # dode klik: beeld bewaren
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    def meld(self, tekst: str, shot: str | None = None) -> None:
        """Meldingen zijn een lijst: in één tick kunnen er meerdere vallen
        (bv. "FM heeft weer focus" gevolgd door een inhoudelijke melding).
        Eén veld zou de eerste stil overschrijven — precies het soort
        informatieverlies dat deze tracer moet voorkomen."""
        if not self.aan:
            return
        try:
            self._rec.setdefault("meld", []).append(
                {"tekst": tekst, "shot": shot})
            self._img_reden = "meld"
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    def staat(self, **kv) -> None:
        if not self.aan:
            return
        try:
            self._rec["staat"] = {k: v for k, v in kv.items()}
        except Exception as e:  # noqa: BLE001
            self._defect(e)

    def eind(self) -> None:
        """Record wegschrijven; frame alleen als deze tick iets betekende."""
        if not self.aan or not self._rec:
            return
        try:
            if "tick" not in self._rec:
                # ontstaan buiten een tick (bv. de "run gestart"-melding vóór
                # de eerste frame-verwerking): als los record markeren, zodat
                # elke regel óf een tick óf een soort heeft en consumenten
                # nooit hoeven te raden.
                self._rec["soort"] = "los"
            reden = self._img_reden
            mag = reden in _ALTIJD or self._frames < self.max_frames
            if reden and mag and self._img is not None:
                naam = f"f{self._tick:06d}.jpg"
                cv2.imwrite(str(self.dir / naam), self._img,
                            [int(cv2.IMWRITE_JPEG_QUALITY), self.kwaliteit])
                self._frames += 1
                self._rec.setdefault("frame", {})["jpg"] = naam
                self._rec["frame"]["reden"] = reden
            self._schrijf(self._rec)
        except Exception as e:  # noqa: BLE001
            self._defect(e)
        finally:
            self._rec = {}
            self._img = None

    def afsluiten(self, samenvatting: str = "") -> None:
        if not self.aan:
            return
        try:
            self._schrijf({"soort": "einde", "ticks": self._tick,
                           "frames": self._frames,
                           "t": datetime.now().isoformat(timespec="seconds"),
                           "samenvatting": samenvatting})
        except Exception as e:  # noqa: BLE001
            self._defect(e)


def maak_tracer(settings: dict) -> Tracer:
    """Tracer op basis van settings; standaard aan, uit via `trace.aan: false`.

    Schrijft naast de screenshot-map (logs/screens → logs/trace), zodat de
    traces meeverhuizen als dat pad ooit buiten de workspace komt.
    """
    veiligheid = settings.get("safety", {})
    shots = Path(veiligheid.get("screenshot_log_dir", "logs/screens"))
    cfg = settings.get("trace", {}) or {}
    return Tracer(shots.parent / "trace",
                  aan=bool(cfg.get("aan", True)),
                  max_frames=int(cfg.get("max_frames", 250)),
                  jpeg_kwaliteit=int(cfg.get("jpeg_kwaliteit", 65)))
