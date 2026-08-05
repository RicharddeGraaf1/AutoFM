"""Input-gateway. Elke klik/toets loopt hierdoor zodat het veiligheidsharnas
(kill-switch + logging) elke actie kan onderscheppen.
"""
from __future__ import annotations

from autofm.perception.screens import Anchor
from autofm.safety import KillSwitch


class Actor:
    def __init__(self, kill: KillSwitch) -> None:
        self.kill = kill

    def click_anchor(self, anchor: Anchor) -> None:
        """Klik op het midden van een herkend UI-anker (DirectInput)."""
        self.kill.check()
        import pydirectinput

        cx, cy = anchor.x + anchor.w // 2, anchor.y + anchor.h // 2
        pydirectinput.moveTo(cx, cy)
        pydirectinput.click()

    def right_click_anchor(self, anchor: Anchor) -> None:
        """Rechtsklik op het midden van een anker (contextmenu's, bv. de
        spelersnaam-link in een Scouting Finished-bericht)."""
        self.kill.check()
        import pydirectinput

        cx, cy = anchor.x + anchor.w // 2, anchor.y + anchor.h // 2
        pydirectinput.moveTo(cx, cy)
        pydirectinput.click(button="right")

    def press(self, key: str) -> None:
        self.kill.check()
        import pydirectinput

        pydirectinput.press(key)

    def combo(self, *keys: str) -> None:
        """Toetscombinatie, bv. combo('ctrl', 's') voor de pre-match save."""
        self.kill.check()
        import pydirectinput

        for k in keys[:-1]:
            pydirectinput.keyDown(k)
        try:
            pydirectinput.press(keys[-1])
        finally:
            for k in reversed(keys[:-1]):
                pydirectinput.keyUp(k)  # modifier nooit ingedrukt achterlaten

    def drag(self, van: Anchor, naar: Anchor, stappen: int = 12) -> None:
        """Sleep van het midden van `van` naar het midden van `naar`.

        Nodig voor FM26-wissels: spelers over elkaar heen slepen in het
        tactiekscherm. Games verwachten een geleidelijke beweging, dus we
        bewegen in stapjes in plaats van te teleporteren.
        """
        self.kill.check()
        import time

        import pydirectinput

        x1, y1 = van.x + van.w // 2, van.y + van.h // 2
        x2, y2 = naar.x + naar.w // 2, naar.y + naar.h // 2
        pydirectinput.moveTo(x1, y1)
        pydirectinput.mouseDown()
        try:
            for i in range(1, stappen + 1):
                self.kill.check()
                t = i / stappen
                pydirectinput.moveTo(int(x1 + (x2 - x1) * t),
                                     int(y1 + (y2 - y1) * t))
                time.sleep(0.02)
        finally:
            pydirectinput.mouseUp()  # muisknop nooit ingedrukt achterlaten
