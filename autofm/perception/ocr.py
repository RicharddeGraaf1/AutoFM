"""OCR: tekst lezen uit captures (schermclassificatie, datum, score, namen).

Engine komt uit settings `perception.ocr_engine`: "rapid" (aanrader — PP-OCR-
modellen via ONNX, stabiel op Windows), "paddle" of "tesseract". Leeg of niet
geïnstalleerd → aanroepers slaan de OCR-stap gewoon over; de cascade valt dan
door naar de vision-fallback.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

_engines: dict[str, object] = {}


@dataclass
class Word:
    text: str
    x: int
    y: int
    w: int
    h: int
    conf: float


def _get(engine: str):
    if engine in _engines:
        return _engines[engine]
    if engine == "rapid":
        from rapidocr_onnxruntime import RapidOCR

        inst = RapidOCR()
    elif engine == "paddle":
        from paddleocr import PaddleOCR

        # 3.x en 2.x accepteren verschillende argumenten; probeer van nieuw naar kaal.
        for kwargs in (
            {"lang": "en", "use_doc_orientation_classify": False,
             "use_doc_unwarping": False, "use_textline_orientation": False},  # 3.x
            {"lang": "en", "show_log": False},                                # 2.x
            {"lang": "en"},
        ):
            try:
                inst = PaddleOCR(**kwargs)
                break
            except (TypeError, ValueError):
                continue
        else:
            raise RuntimeError("PaddleOCR kon met geen enkele argumentenset starten.")
    elif engine == "tesseract":
        import pytesseract

        inst = pytesseract
    else:
        raise ValueError(f"Onbekende OCR-engine: {engine!r}")
    _engines[engine] = inst
    return inst


def read_words(image, engine: str) -> list[Word]:
    """Alle herkende woorden met bounding box. Gooit bij ontbrekende engine."""
    if engine == "rapid":
        return _rapid_words(image)
    if engine == "paddle":
        return _paddle_words(image)
    if engine == "tesseract":
        return _tesseract_words(image)
    raise ValueError(f"Onbekende OCR-engine: {engine!r}")


def _rapid_words(image) -> list[Word]:
    inst = _get("rapid")
    result, _elapse = inst(image)
    words: list[Word] = []
    for box, text, score in result or []:
        xs = [float(p[0]) for p in box]
        ys = [float(p[1]) for p in box]
        words.append(Word(str(text), int(min(xs)), int(min(ys)),
                          int(max(xs) - min(xs)), int(max(ys) - min(ys)),
                          float(score)))
    return words


def _paddle_words(image) -> list[Word]:
    ocr = _get("paddle")
    words: list[Word] = []

    if hasattr(ocr, "predict"):  # paddleocr >= 3.x
        for res in ocr.predict(image) or []:
            try:
                rows = zip(res["rec_texts"], res["rec_polys"], res["rec_scores"])
            except (KeyError, TypeError):
                continue
            for text, poly, score in rows:
                xs = [float(p[0]) for p in poly]
                ys = [float(p[1]) for p in poly]
                words.append(Word(str(text), int(min(xs)), int(min(ys)),
                                  int(max(xs) - min(xs)), int(max(ys) - min(ys)),
                                  float(score)))
        return words

    result = ocr.ocr(image)
    # paddleocr 2.x: [[ [box, (text, conf)], ... ]] — soms zonder buitenste laag.
    pages = result or []
    if pages and pages[0] and isinstance(pages[0], list) and len(pages[0]) and \
            isinstance(pages[0][0], list) and len(pages[0][0]) == 2:
        pages = pages[0]
    for item in pages or []:
        try:
            box, (text, conf) = item
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            words.append(Word(str(text), int(min(xs)), int(min(ys)),
                              int(max(xs) - min(xs)), int(max(ys) - min(ys)),
                              float(conf)))
        except (TypeError, ValueError):
            continue
    return words


def _tesseract_words(image) -> list[Word]:
    pytesseract = _get("tesseract")
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    words: list[Word] = []
    for i, text in enumerate(data["text"]):
        text = text.strip()
        if not text:
            continue
        conf = float(data["conf"][i])
        if conf < 0:
            continue
        words.append(Word(text, int(data["left"][i]), int(data["top"][i]),
                          int(data["width"][i]), int(data["height"][i]),
                          conf / 100.0))
    return words


def read_text(image, region: tuple[int, int, int, int], engine: str) -> str:
    """OCR één schermregio (x, y, w, h) naar een string."""
    x, y, w, h = region
    crop = image[y:y + h, x:x + w]
    return " ".join(w_.text for w_ in read_words(crop, engine))


_MAANDEN = {m: i for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"), start=1)}
# "September 14th 2024" — het formaat van het Game Date-veld in FM's
# laadbrowser. OCR eet spaties, dus alles optioneel gescheiden.
_LANGE_DATUM = re.compile(
    r"([A-Za-z]{3,9})\s*(\d{1,2})\s*(?:st|nd|rd|th)?\s*,?\s*(\d{4})",
    re.IGNORECASE)


def lees_lange_datum(tekst: str) -> date | None:
    """'September 14th 2024' → date(2024, 9, 14); None als het niet past."""
    m = _LANGE_DATUM.search(tekst)
    if m is None:
        return None
    maand = _MAANDEN.get(m.group(1).lower())
    if maand is None:
        return None
    try:
        return date(int(m.group(3)), maand, int(m.group(2)))
    except ValueError:
        return None


def read_game_date(image, engine: str = "rapid", words=None) -> date | None:
    """Lees de in-game datum uit de bovenbalk (naast Continue): "2024-8-9".

    Cruciaal voor de transferraam-guard (Fase 3). OCR draait op het volle
    beeld (kleine crops mangelt RapidOCR); we filteren op de bovenste ~12%
    en pakken het eerste jjjj-m-d-patroon. None = geen datum zichtbaar
    (bv. tijdens een wedstrijd of cutscene) — aanroeper gebruikt dan de
    laatst bekende datum. `words` = al-gelezen OCR-tokens van ditzelfde
    beeld (performance: RapidOCR is traag, één pas per frame volstaat).
    """

    h = image.shape[0]
    if words is None:
        try:
            words = read_words(image, engine)
        except Exception:  # noqa: BLE001
            return None
    patroon = re.compile(r"\b(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})\b")
    for w in words:
        if w.y > h * 0.12:
            continue
        m = patroon.search(w.text)
        if m:
            jaar, maand, dag = (int(g) for g in m.groups())
            try:
                return date(jaar, maand, dag)
            except ValueError:
                continue
    return None
