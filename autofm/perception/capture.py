"""Schermcapture van het FM-venster."""
from __future__ import annotations

from typing import Any


def grab(region: dict[str, int] | None = None) -> Any:
    """Pak een screenshot (BGR numpy array) van region of volledig scherm.

    region = {"top", "left", "width", "height"} of None voor primair scherm.
    """
    import cv2
    import numpy as np
    from mss import mss

    with mss() as sct:
        mon = region or sct.monitors[1]
        shot = sct.grab(mon)
        return cv2.cvtColor(np.array(shot), cv2.COLOR_BGRA2BGR)


def window_region(title_substring: str) -> dict[str, int] | None:
    """Vind het zichtbare venster waarvan de titel title_substring bevat (Win32).

    Retourneert {"top", "left", "width", "height"} voor grab(), of None.
    Cruciaal: zo kijken (en straks klikken) we alléén binnen FM, nooit per
    ongeluk naar/op een ander programma.
    """
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    found: dict[str, int] = {}

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _enum(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if not n:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if title_substring.lower() in buf.value.lower():
            r = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            if r.right > r.left and r.bottom > r.top:
                found.update({"top": r.top, "left": r.left,
                              "width": r.right - r.left, "height": r.bottom - r.top})
                return False  # stop met zoeken
        return True

    user32.EnumWindows(_enum, 0)
    return found or None


def foreground_title() -> str:
    """Titel van het venster dat nu de voorgrond (focus) heeft."""
    import ctypes

    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value
