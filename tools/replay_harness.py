"""Deterministische replay: draait de seizoenslus op een vaste reeks frames
zonder FM, en schrijft de trace weg. Gebruikt als before/after-vangnet bij
refactors (fase 2 van docs/TRACER_PLAN.md): dezelfde frames moeten dezelfde
beslissingen opleveren.

Gebruik:  python tools/replay_harness.py <uitvoermap> [herhalingen_per_frame]
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

import cv2

# Frames die samen de takken van de lus raken. Elk frame komt uit een echt
# incident; de bron staat in docs/FABLE_HANDOFF.md § Afgehandeld.
FRAMES = [
    "logs/screens/20260823_161633_szn_team_selection.png",   # wedstrijddag, IR zichtbaar
    "logs/screens/20260727_214727_szn_meld.png",             # selectiepopup (Ok + Quick Pick)
    "logs/screens/20260727_194950_szn_team_selection.png",   # FM Menu-modal
    "logs/screens/20260727_202823_szn_team_selection.png",   # Processing-popup
    "logs/screens/20260727_211859_szn_team_selection.png",   # Response Required (physio)
    "logs/screens/20260822_203606_szn_breaking_news.png",    # breaking_news
    "logs/screens/20260822_213932_szn_match_day_overview.png",  # nieuwsproza (geen uitslag)
    "logs/screens/20260727_214317_szn_tactics.png",          # tactics-misclassificatie
    "logs/screens/20260823_160429_szn_meld.png",             # team_selection zonder start
    "logs/screens/20260822_203640_szn_inbox.png",            # gewone inbox
    # 23/8 uitgebreid voor fase 2b: de takken die de eerste tien niet raakten
    # (dispatch-restgroep, meld-en-wacht, onbekend-scherm-bedenktijd).
    "logs/screens/20260723_214947_szn_match_preview.png",    # persco-kandidaat
    "logs/screens/20260723_214724_szn_individual_training.png",  # overig
    "logs/screens/20260723_214715_szn_squad.png",            # overig
    "logs/screens/20260723_215214_szn_main_menu.png",        # overig
    "logs/screens/20260727_220310_szn_match_loading.png",    # overig
    "logs/screens/20260726_122549_szn_player_talk.png",      # meld-en-wacht
    "logs/screens/20260724_213517_szn_unknown.png",          # onbekend scherm
]


def main(uit: str, herhaal: int = 3) -> int:
    beelden = []
    for f in FRAMES:
        img = cv2.imread(f)
        if img is None:
            print(f"ONTBREEKT: {f}")
            return 2
        beelden.append(img)

    from autofm.perception import capture
    tmp = Path(tempfile.mkdtemp())
    teller = {"i": 0}
    totaal = len(beelden) * herhaal

    def nep_grab(regio):
        i = min(teller["i"] // herhaal, len(beelden) - 1)
        teller["i"] += 1
        if teller["i"] > totaal:
            raise KeyboardInterrupt
        return beelden[i].copy()

    capture.window_region = lambda t: {"top": 0, "left": 0,
                                       "width": 1936, "height": 1048}
    capture.grab = nep_grab
    capture.foreground_title = lambda: "Football Manager 26"

    class NepActor:                       # klikt niets, registreert alleen
        def __init__(self, kill): pass
        def click_anchor(self, a): pass
        def right_click_anchor(self, a): pass
        def press(self, k): pass
        def combo(self, *k): pass
        def drag(self, *a, **kw): pass

    import autofm.action.input as ai
    ai.Actor = NepActor

    class NepKill:
        hotkey = "f12"
        def arm(self): pass
        def check(self): pass

    import autofm.safety as safety
    safety.KillSwitch = lambda *a, **k: NepKill()
    safety.backup_save = lambda *a, **k: None
    echte_log = safety.log_screenshot
    safety.log_screenshot = lambda img, d, label="": echte_log(img, tmp / "s", label)

    import autofm.config as cfg
    import autofm.orchestrator.season_loop as sl
    echte_settings = cfg.load_settings

    def nep_settings():
        s = echte_settings()
        s["safety"]["screenshot_log_dir"] = str(tmp / "s")
        s["notify"] = {}
        s["trace"] = {"aan": True, "max_frames": 0}   # geen jpegs: alleen beslissingen
        return s

    cfg.load_settings = nep_settings
    sl.load_settings = nep_settings
    import autofm.notify as notify
    notify.from_settings = lambda s: None
    # herlaadflow niet uitvoeren in een replay (zou FM-menu's verwachten)
    sl_herlaad = getattr(sl, "_geen", None)

    try:
        sl.run_season(duur_s=300, interval=0.01)
    except KeyboardInterrupt:
        pass

    bron = next((tmp / "trace").glob("r*"))
    doel = Path(uit)
    doel.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(bron / "trace.jsonl", doel)
    n = sum(1 for _ in doel.open(encoding="utf-8"))
    print(f"trace weggeschreven: {doel} ({n} regels)")
    shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "logs/replay.jsonl",
                  int(sys.argv[2]) if len(sys.argv) > 2 else 3))
