"""Fase 0 self-test — verifieer het veiligheidsharnas end-to-end.

Draait zonder dat FM open hoeft (screenshot pakt gewoon het bureaublad).
  autofm selftest            # eenmalige checklist
  autofm selftest --watch    # extra: wacht op de kill-switch (F12) tot stop
"""
from __future__ import annotations

import time

from autofm import safety
from autofm.config import load_settings


def _ok(b: bool) -> str:
    return "OK  " if b else "FAIL"


def run(watch: bool = False) -> int:
    s = load_settings()["safety"]
    fails = 0

    # 1. Save-map + nieuwste save vinden
    newest = safety.newest_save(
        s["save_dir"], s.get("save_glob", "*.fm"), s.get("ignore_saves")
    )
    print(f"[{_ok(newest is not None)}] save gevonden: {newest.name if newest else '— geen .fm'}")
    fails += newest is None

    # 2. Backup maken + verifiëren
    dest = safety.backup_save(
        s["save_dir"], s["backup_dir"], s.get("save_glob", "*.fm"), s.get("ignore_saves")
    )
    backup_ok = dest is not None and dest.exists() and dest.stat().st_size > 0
    same_size = backup_ok and newest is not None and dest.stat().st_size == newest.stat().st_size
    print(f"[{_ok(backup_ok and same_size)}] backup: {dest.name if dest else '—'}"
          f"{'' if same_size else '  (LET OP: grootte wijkt af)'}")
    fails += not (backup_ok and same_size)

    # 3. Screenshot capturen + loggen
    try:
        from autofm.perception import capture
        img = capture.grab()
        shot = safety.log_screenshot(img, s["screenshot_log_dir"], label="selftest")
        shot_ok = shot.exists() and shot.stat().st_size > 0
        print(f"[{_ok(shot_ok)}] screenshot: {shot}  ({img.shape[1]}x{img.shape[0]})")
        fails += not shot_ok
    except Exception as e:  # noqa: BLE001
        print(f"[FAIL] screenshot: {e!r}")
        fails += 1

    # 4. Kill-switch armen
    kill = safety.KillSwitch(s.get("kill_switch_hotkey", "f12"))
    try:
        kill.arm()
        print(f"[OK  ] kill-switch gewapend op '{kill.hotkey}'")
    except Exception as e:  # noqa: BLE001
        print(f"[FAIL] kill-switch armen: {e!r}")
        fails += 1
        watch = False

    print()
    print(f"Fase 0 self-test: {'ALLES OK' if fails == 0 else f'{fails} probleem(en)'}")

    if watch:
        print(f"\nDruk '{kill.hotkey}' om de kill-switch te testen (Ctrl+C om af te breken)...")
        try:
            while not kill.stopped:
                time.sleep(0.2)
            print("Kill-switch werkt — stop gedetecteerd.")
        except KeyboardInterrupt:
            print("Afgebroken.")

    return fails
