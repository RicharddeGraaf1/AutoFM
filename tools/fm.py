"""Kleine FM-bediening voor handwerk tijdens een run (regie eerst pauzeren!).

    python tools/fm.py <cmd> [arg] ...
    t (alle tekst), k (knoppen), v (voorste laag), m (open menu), klik X (knop), muis X (muisklik op tekst),
    hmuis X (idem, eerst horizontaal: submenu's), rmuis X (rechtsklik), xy X Y, waar X, shot naam, slaap s

Screenshots gaan naar logs/shots/ (niet in git). Verwijder ze als er privé-inhoud op staat."""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from autofm.mod.client import Mod, fm_voor  # noqa: E402
from autofm.mod import routines  # noqa: E402

SLEUTEL = "02da62d8"
SHOTS = ROOT / "logs" / "shots"
m = Mod(SLEUTEL); a = sys.argv[1:]; i = 0
while i < len(a):
    c = a[i]; i += 1
    if c == "t": print(m.tekst())
    elif c == "k": print(m.knoppen())
    elif c == "v": vk, vt = m.voorste_laag(); print("K", vk); print("T", vt)
    elif c == "m": print("MENU", routines._menu(m))
    elif c == "klik": print("klik", a[i], m.klik(a[i])); i += 1; time.sleep(2)
    elif c == "muis": fm_voor(); print("muis", a[i], m.klik_muis(a[i])); i += 1; time.sleep(2)
    elif c == "hmuis": fm_voor(); print("hmuis", a[i], m.klik_muis(a[i], haaks=True)); i += 1; time.sleep(2)
    elif c == "rmuis": fm_voor(); print("rmuis", a[i], m.klik_muis(a[i], "right")); i += 1; time.sleep(2)
    elif c == "xy": fm_voor(); print("xy", m.klik_xy(int(a[i]), int(a[i + 1]))); i += 2; time.sleep(2)
    elif c == "waar": print("waar", a[i], m._vraag("/waar", t=a[i])); i += 1
    elif c == "shot":
        import pyautogui
        SHOTS.mkdir(parents=True, exist_ok=True); fm_voor(); time.sleep(0.5)
        p = SHOTS / f"{a[i]}.png"; pyautogui.screenshot(str(p)); print("shot", p); i += 1
    elif c == "slaap": time.sleep(float(a[i])); i += 1
