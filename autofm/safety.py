"""Fase 0 — Veiligheidsharnas.

Elke automatische actie loopt door dit harnas:
  * kill-switch hotkey check (stop direct)
  * save-backup vóór acties
  * screenshot-log per stap

Doel: je kunt altijd herstellen en achteraf debuggen.
"""
from __future__ import annotations

import shutil
import threading
from datetime import datetime
from pathlib import Path
from typing import Any


class KillSwitch:
    """Globale stop-vlag, geactiveerd door een hotkey (bv. F12)."""

    def __init__(self, hotkey: str = "f12") -> None:
        self.hotkey = hotkey
        self._stop = threading.Event()

    def arm(self) -> None:
        import keyboard  # lazy: alleen nodig bij echt draaien

        keyboard.add_hotkey(self.hotkey, self._stop.set)

    @property
    def stopped(self) -> bool:
        return self._stop.is_set()

    def check(self) -> None:
        if self._stop.is_set():
            raise KeyboardInterrupt("Kill-switch ingedrukt — bot gestopt.")


def _timestamp() -> str:
    # Bewust hier en niet globaal: tijdstempel per aanroep.
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def newest_save(
    save_dir: str | Path,
    pattern: str = "*.fm",
    ignore: list[str] | None = None,
) -> Path | None:
    """De meest recent gewijzigde career-save, FM's eigen backups overslaand."""
    ignore = set(ignore or [])
    saves = [
        p for p in Path(save_dir).glob(pattern)
        if p.name not in ignore
    ]
    if not saves:
        return None
    return max(saves, key=lambda p: p.stat().st_mtime)


def backup_save(
    save_dir: str | Path,
    backup_dir: str | Path,
    pattern: str = "*.fm",
    ignore: list[str] | None = None,
) -> Path | None:
    """Kopieer de nieuwste career-save naar de backupmap. Retourneert het pad."""
    newest = newest_save(save_dir, pattern, ignore)
    if newest is None:
        return None
    backup_dir = Path(backup_dir)
    backup_dir.mkdir(parents=True, exist_ok=True)
    dest = backup_dir / f"{newest.stem}_{_timestamp()}{newest.suffix}"
    shutil.copy2(newest, dest)
    return dest


def log_screenshot(image: Any, log_dir: str | Path, label: str = "") -> Path:
    """Sla een screenshot op met tijdstempel + label voor latere debug."""
    import cv2  # lazy

    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    name = f"{_timestamp()}_{label}".rstrip("_") + ".png"
    dest = log_dir / name
    cv2.imwrite(str(dest), image)
    return dest
