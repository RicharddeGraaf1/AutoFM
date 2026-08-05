"""Vision-fallback: Claude kijkt mee als templates en OCR het scherm niet kennen.

Elke geslaagde vision-classificatie levert ook een anker-suggestie (klein, uniek,
statisch UI-element). Dat anker wordt als template gecachet ("distillatie"):
het volgende bezoek aan dit scherm is weer een gratis lokale match. Zo bouwt de
template-bibliotheek zichzelf op en herstelt hij zichzelf na een FM-patch —
niemand hoeft handmatig ankers vast te leggen.
"""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from pathlib import Path

# Claude schaalt afbeeldingen zelf terug tot ~1568px op de lange zijde; door
# vooraf zelf te schalen weten we de factor en kunnen we boxen terugrekenen.
_SEND_MAX_W = 1568


@dataclass
class VisionVerdict:
    label: str                                   # snake_case schermlabel
    confidence: float
    description: str
    anchor: tuple[int, int, int, int] | None     # (x, y, w, h) in schermcoördinaten
    next_click: tuple[int, int, int, int] | None
    next_click_label: str = ""


_PROMPT = """\
You are the screen-recognition layer of a bot that plays Football Manager 2026.
The attached screenshot ({w}x{h} px) shows the current FM screen. All
coordinates you return must be in that image's pixel space.

Known screen labels: {labels}.

Reply with ONLY a JSON object, no prose:
{{
  "label": "<one of the known labels, or a new short snake_case label for this screen type>",
  "confidence": <0.0-1.0>,
  "description": "<one short line: what screen is this>",
  "anchor": {{"x": .., "y": .., "w": .., "h": ..}} or null,
  "next_click": {{"x": .., "y": .., "w": .., "h": .., "label": "<button text>"}} or null
}}

anchor = the bounding box of one small, unique, STATIC UI element that
identifies this screen TYPE (a screen title, tab caption or fixed icon;
roughly 30-400 px wide). Never use dynamic text (player names, scores, dates).

next_click = only if a harmless forward/navigation button is visible
(Continue, OK, Confirm, Next, Back). Never propose clicks that take decisions
(contracts, transfers, promises, dismissals). Use null if unsure.
"""


def _encode(image) -> tuple[str, float, int, int]:
    """JPEG-base64 voor de API + schaalfactor om boxen terug te rekenen."""
    import cv2

    h, w = image.shape[:2]
    scale = 1.0
    send = image
    if w > _SEND_MAX_W:
        scale = _SEND_MAX_W / w
        send = cv2.resize(image, (_SEND_MAX_W, int(h * scale)))
    ok, buf = cv2.imencode(".jpg", send, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    if not ok:
        raise RuntimeError("JPEG-encode van capture mislukt.")
    b64 = base64.b64encode(buf.tobytes()).decode()
    return b64, scale, send.shape[1], send.shape[0]


def _parse_json(text: str) -> dict | None:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        d = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    return d if isinstance(d, dict) else None


def _box(d: dict, key: str, inv: float) -> tuple[int, int, int, int] | None:
    b = d.get(key)
    if not isinstance(b, dict):
        return None
    try:
        x, y, w, h = (int(round(float(b[k]) * inv)) for k in ("x", "y", "w", "h"))
    except (KeyError, TypeError, ValueError):
        return None
    return (x, y, w, h) if w > 0 and h > 0 else None


def classify(image, model: str, known_labels: list[str]) -> VisionVerdict | None:
    """Laat Claude het scherm benoemen + een anker en veilige klik aanwijzen."""
    import anthropic

    data, scale, sw, sh = _encode(image)
    prompt = _PROMPT.format(labels=", ".join(known_labels), w=sw, h=sh)
    client = anthropic.Anthropic()
    resp = client.messages.create(
        model=model,
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image",
                 "source": {"type": "base64", "media_type": "image/jpeg", "data": data}},
                {"type": "text", "text": prompt},
            ],
        }],
    )
    text = "".join(b.text for b in resp.content if b.type == "text")
    d = _parse_json(text)
    if not d or not d.get("label"):
        return None
    inv = 1.0 / scale
    nc = d.get("next_click")
    return VisionVerdict(
        label=str(d["label"]).strip().lower().replace(" ", "_"),
        confidence=float(d.get("confidence") or 0.0),
        description=str(d.get("description") or ""),
        anchor=_box(d, "anchor", inv),
        next_click=_box(d, "next_click", inv),
        next_click_label=str(nc.get("label", "")) if isinstance(nc, dict) else "",
    )


def distill(image, verdict: VisionVerdict, templates_dir: str | Path) -> Path | None:
    """Crop het aangewezen anker uit de originele capture en cache als template.

    Vision draait alleen als de lokale match faalde; bestaat het label al, dan
    is dit dus een nieuwe visuele variant → wordt als <label>__N.png
    bijgeschreven (bestaande ankers blijven staan).
    """
    import cv2

    from autofm.perception.templates import next_variant_path

    if verdict.anchor is None or not verdict.label:
        return None
    x, y, w, h = verdict.anchor
    ih, iw = image.shape[:2]
    x, y = max(0, x), max(0, y)
    w, h = min(w, iw - x), min(h, ih - y)
    if w < 16 or h < 8 or w > 800 or h > 300:
        return None  # te klein/groot om een betrouwbaar anker te zijn
    templates_dir = Path(templates_dir)
    templates_dir.mkdir(parents=True, exist_ok=True)
    dest = next_variant_path(templates_dir, verdict.label)
    cv2.imwrite(str(dest), image[y:y + h, x:x + w])
    return dest
