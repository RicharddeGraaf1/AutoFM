"""Fase 1 hulpmiddelen: zelf-bootstrap (verken), classificatie testen, noodgrepen."""
from __future__ import annotations

import os
from pathlib import Path

from autofm import notify, safety
from autofm.config import load_settings
from autofm.perception import capture, screens
from autofm.perception.screens import ScreenClassifier


def verken(stuur: bool = False, interval: float = 1.5,
           duur_s: float | None = None) -> int:
    """Zelf-bootstrap van de schermherkenning — jij legt niets handmatig vast.

    Passief (default): klik zelf gewoon door FM heen; bij elke schermwissel
    classificeert de cascade en legt de vision-fallback automatisch ankers vast
    in de template-cache.

    --stuur: de bot klikt zelf veilige voortgangsknoppen (Continue/OK/Back) die
    de vision-laag aanwijst. Alleen op een wegwerp-save; er wordt vooraf een
    backup gemaakt en F12 stopt alles direct.
    """
    import time

    import cv2

    settings = load_settings()
    s = settings["safety"]

    kill = safety.KillSwitch(s.get("kill_switch_hotkey", "f12"))
    kill.arm()

    actor = None
    if stuur:
        dest = safety.backup_save(
            s["save_dir"], s["backup_dir"], s.get("save_glob", "*.fm"), s.get("ignore_saves")
        )
        print(f"Backup vooraf: {dest}" if dest else "LET OP: geen save gevonden om te backuppen.")
        from autofm.action.input import Actor

        actor = Actor(kill)

    titel = settings.get("game", {}).get("window_title", "Football Manager")
    clf = ScreenClassifier(settings)
    print(f"Verkenner actief ({'stuur' if stuur else 'passief'}) — "
          f"{len(clf.matcher.labels)} anker(s) in cache, "
          f"vision-budget {clf.vision_budget} calls.")
    print(f"  Ga naar FM{' en kijk mee' if stuur else ' en klik door de schermen heen'}. "
          f"'{kill.hotkey}' = stoppen.")

    import time as _time
    deadline = (_time.monotonic() + duur_s) if duur_s else None
    prev = None
    vorig_label = None
    seen: dict[str, int] = {}
    fm_weg_gemeld = False
    try:
        while deadline is None or _time.monotonic() < deadline:
            kill.check()
            regio = capture.window_region(titel)
            if regio is None or regio["width"] < 400 or regio["height"] < 300:
                # niet gevonden óf geminimaliseerd (Windows geeft dan een miniatuur)
                if not fm_weg_gemeld:
                    print(f"  [!] Geen (zichtbaar) venster met '{titel}' — ik wacht tot FM er is.")
                    fm_weg_gemeld = True
                time.sleep(interval)
                continue
            fm_weg_gemeld = False
            img = capture.grab(regio)
            if prev is not None and prev.shape == img.shape \
                    and cv2.absdiff(img, prev).mean() < 2.0:
                time.sleep(interval)
                continue  # zelfde scherm — geen nieuwe classificatie nodig
            prev = img

            a = clf.classify(img)
            name = a.label or a.screen.value
            if name == vorig_label:
                # zelfde scherm, alleen animatie (bv. menu-achtergrond) — niet loggen
                time.sleep(interval)
                continue
            vorig_label = name
            seen[name] = seen.get(name, 0) + 1
            safety.log_screenshot(img, s["screenshot_log_dir"], label=f"verken_{name}")
            print(f"  {a.screen.value:<18} bron={a.source or '—':<8} "
                  f"score={a.score:.2f}  label={a.label}")

            if stuur and actor is not None:
                v = clf.last_vision if a.source == "vision" else clf.ask_vision(img)
                if v is not None and v.next_click is not None:
                    if titel.lower() not in capture.foreground_title().lower():
                        print("    -> klik overgeslagen: FM heeft niet de voorgrond.")
                    else:
                        # anchor is regio-relatief; klik in schermcoördinaten
                        x, y, w, h = v.next_click
                        print(f"    -> klik '{v.next_click_label or '?'}' @ ({x},{y})")
                        actor.click_anchor(screens.Anchor(
                            a.screen, regio["left"] + x, regio["top"] + y, w, h, 1.0))
            time.sleep(interval)
    except KeyboardInterrupt:
        pass  # kill-switch of Ctrl+C

    samenvatting = (", ".join(f"{k}×{v}" for k, v in sorted(seen.items())) or "niets")
    print(f"\nVerkenner gestopt. Gezien: {samenvatting}")
    print(f"Ankers in cache: {', '.join(clf.matcher.labels) or 'geen'}  "
          f"(vision-calls gebruikt: {clf.vision_calls})")
    notifier = notify.from_settings(settings)
    if notifier is not None:
        notifier.melden(f"🔍 Verkenner klaar — gezien: {samenvatting}. "
                        f"Ankers in cache: {len(clf.matcher.labels)}.")
    return 0


def distill_log(png_pad: str, zin: str, label: str) -> int:
    """Distilleer een template uit een gelogd screenshot via OCR-lokalisatie.

    Zoekt `zin` (bv. "load most recent career") in het screenshot, cropt de
    tekst met wat marge en slaat hem op als assets/templates/<label>.png.
    Zo kan Claude (of jijzelf) zonder vision-API ankers vastleggen uit
    logs/screens/. Bij meerdere treffers wint de grootste letterhoogte
    (kop boven navbalk-tekst).

    Bestaat het label al maar dekt geen enkel variant-anker dit screenshot,
    dan wordt automatisch <label>__2.png (etc.) bijgeschreven. Dekt een
    bestaand anker het al wél, dan gebeurt er niets.
    """
    import cv2

    settings = load_settings()
    p = settings.get("perception", {})
    engine = p.get("ocr_engine") or "rapid"
    templates_dir = Path(p.get("templates_dir", "assets/templates"))
    templates_dir.mkdir(parents=True, exist_ok=True)

    img = cv2.imread(png_pad)
    if img is None:
        print(f"Kan {png_pad} niet lezen.")
        return 1
    from autofm.perception import ocr

    words = ocr.read_words(img, engine)
    tokens = zin.lower().split()
    beste = None
    for i in range(len(words) - len(tokens) + 1):
        greep = words[i:i + len(tokens)]
        if " ".join(w.text.lower().strip() for w in greep) != zin.lower():
            continue
        box = (min(w.x for w in greep), min(w.y for w in greep),
               max(w.x + w.w for w in greep), max(w.y + w.h for w in greep))
        if beste is None or (box[3] - box[1]) > (beste[3] - beste[1]):
            beste = box
    if beste is None:  # fallback: één OCR-woord dat de hele zin bevat
        for w in words:
            if zin.lower() in w.text.lower():
                box = (w.x, w.y, w.x + w.w, w.y + w.h)
                if beste is None or (box[3] - box[1]) > (beste[3] - beste[1]):
                    beste = box
    if beste is None:
        print(f"'{zin}' niet gevonden in {png_pad}.")
        return 1

    from autofm.perception.templates import TemplateMatcher, next_variant_path

    matcher = TemplateMatcher(templates_dir,
                              threshold=float(p.get("match_threshold", 0.85)))
    bestaand = matcher.match_one(img, label)
    if bestaand is not None and bestaand.score >= matcher.threshold:
        print(f"Al gedekt: bestaand anker '{label}' matcht dit screenshot "
              f"(score {bestaand.score:.3f}) — niets bijgeschreven.")
        return 0

    pad_px = 6
    ih, iw = img.shape[:2]
    x1, y1 = max(0, beste[0] - pad_px), max(0, beste[1] - pad_px)
    x2, y2 = min(iw, beste[2] + pad_px), min(ih, beste[3] + pad_px)
    dest = next_variant_path(templates_dir, label)
    cv2.imwrite(str(dest), img[y1:y2, x1:x2])
    print(f"Anker '{label}' gedistilleerd: {dest}  ({x2-x1}x{y2-y1} @ {x1},{y1})")
    if label not in screens.LABEL_TO_SCREEN:
        print(f"LET OP: '{label}' staat niet in LABEL_TO_SCREEN (screens.py).")
    return 0


def notify_setup() -> int:
    """Eenmalig: koppel je Telegram-account (chat_id achterhalen)."""
    token = os.environ.get(notify._TOKEN_ENV, "")
    if not token:
        print(f"Zet eerst je bot-token in de omgeving: {notify._TOKEN_ENV}")
        print("  (bot maken: Telegram → @BotFather → /newbot → token kopiëren)")
        return 1
    try:
        naam = notify.bot_username(token)
    except Exception as e:  # noqa: BLE001
        print(f"Token werkt niet: {e!r}")
        return 1
    print(f"Bot gevonden: @{naam}")
    print(f"Open https://t.me/{naam} en stuur de bot een berichtje (bv. 'hoi').")
    print("Ik wacht maximaal 2 minuten...")
    hit = notify.discover_chat_id(token)
    if hit is None:
        print("Geen bericht gezien — probeer het opnieuw.")
        return 1
    chat_id, wie = hit
    print(f"\nGelukt — bericht van {wie}. Zet dit in config/settings.yaml:")
    print(f"\nnotify:\n  kanaal: \"telegram\"\n  telegram:\n    chat_id: \"{chat_id}\"")
    print("\nTest daarna met: autofm notify-test")
    return 0


def notify_test() -> int:
    """Stuur een testmelding + testvraag met knoppen; bewijst de round-trip."""
    notifier = notify.from_settings(load_settings())
    if notifier is None:
        print("Telegram niet geconfigureerd — draai eerst `autofm notify-setup` "
              "en vul settings.yaml aan.")
        return 1
    ok = notifier.melden("✅ Testmelding van AutoFM.")
    print(f"melden(): {'ok' if ok else 'MISLUKT'}")
    keuze = notifier.vraag("Testvraag: werkt dit?", ["Ja", "Nee"],
                           timeout_s=120, default="(geen antwoord)")
    print(f"vraag():  antwoord = {keuze}")
    return 0 if ok else 1


def classify_now() -> int:
    """Pak het huidige FM-scherm en print wat de cascade ervan vindt."""
    settings = load_settings()
    titel = settings.get("game", {}).get("window_title", "Football Manager")
    regio = capture.window_region(titel)
    if regio is None:
        print(f"Geen venster met '{titel}' gevonden — volledige scherm gepakt.")
    clf = ScreenClassifier(settings)
    a = clf.classify(capture.grab(regio))
    print(f"Scherm: {a.screen.value}  bron={a.source or '—'}  score={a.score:.3f}  "
          f"label={a.label}  box=({a.x},{a.y},{a.w},{a.h})")
    print(f"(ankers in cache: {', '.join(clf.matcher.labels) or 'geen'})")
    return 0


def capture_anchor(label: str) -> int:
    """NOODGREEP: leg handmatig een anker vast (normaal doet `verken` dit zelf).

    Open FM op het scherm dat je wilt herkennen, draai dit, sleep een uniek,
    stabiel stukje (een label/knop die alleen op dít scherm staat), ENTER = ok.
    """
    import cv2

    templates_dir = Path(load_settings().get("perception", {})
                         .get("templates_dir", "assets/templates"))
    templates_dir.mkdir(parents=True, exist_ok=True)

    img = capture.grab()
    win = "AutoFM: sleep een uniek anker, ENTER=ok, c=annuleer"
    roi = cv2.selectROI(win, img, showCrosshair=False)
    cv2.destroyAllWindows()
    x, y, w, h = (int(v) for v in roi)
    if w == 0 or h == 0:
        print("Geannuleerd — niets geselecteerd.")
        return 1

    dest = templates_dir / f"{label}.png"
    cv2.imwrite(str(dest), img[y:y + h, x:x + w])
    print(f"Anker '{label}' opgeslagen: {dest}  ({w}x{h} @ {x},{y})")
    if label not in screens.LABEL_TO_SCREEN:
        print(f"LET OP: '{label}' staat niet in LABEL_TO_SCREEN (screens.py) — "
              f"voeg toe om het aan een Screen te koppelen.")
    return 0


def grab_session(label: str = "") -> int:
    """Screenshot-sessie: blijf in FM, F9 = schermafdruk, F12 = stop.

    Slaat screenshots op in assets/screens_raw/ — alleen het FM-venster
    (zelfde coördinaten als de rest van de pipeline, dus direct bruikbaar om
    targets uit te distilleren). Met --label worden het
    grab_<label>_NN.png-bestanden, zodat een flow (scouting/praise/herlaad)
    als serie herkenbaar blijft.
    """
    import threading
    import time

    import cv2
    import keyboard

    from autofm.config import load_settings

    titel = load_settings().get("game", {}).get("window_title", "Football Manager")
    out = Path("assets/screens_raw")
    out.mkdir(parents=True, exist_ok=True)
    naam = f"grab_{label}" if label else "grab"
    start = len(list(out.glob(f"{naam}_*.png")))
    n = {"i": start}
    stop = threading.Event()

    def shoot() -> None:
        regio = capture.window_region(titel)
        beeld = capture.grab(regio) if regio is not None else capture.grab()
        n["i"] += 1
        dest = out / f"{naam}_{n['i']:02d}.png"
        cv2.imwrite(str(dest), beeld)
        bron = "FM-venster" if regio is not None else "heel scherm (FM niet gevonden!)"
        print(f"  opgeslagen: {dest.name} ({bron})")

    keyboard.add_hotkey("f9", shoot)
    keyboard.add_hotkey("f12", stop.set)
    print("Screenshot-sessie actief. Ga naar FM.")
    print("  F9  = maak een schermafdruk van het huidige scherm")
    print("  F12 = stoppen")
    while not stop.is_set():
        time.sleep(0.2)
    print(f"Klaar — {n['i'] - start} nieuwe screenshots in {out}")
    return 0
