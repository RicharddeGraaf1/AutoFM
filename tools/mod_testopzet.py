"""Testopzet voor de mod: FM herstarten met de nieuwste FMAfstand.dll, de wegwerpsave laden.

    python tools/mod_testopzet.py [--save "test mod"] [--geen-build]
Laadt de save op naam: de mod geeft de positie van de naam in Load Game, de muis klikt daar.

"""
import argparse, json, shutil, subprocess, sys, time, urllib.request
import pygetwindow as gw
import pyautogui

DLL = r"D:\FootballManager\mod\FMAfstand\bin\Release\net6.0\FMAfstand.dll"
PLUGINS = r"D:\Program Files (x86)\Steam\steamapps\common\Football Manager 26\BepInEx\plugins"
U, K = "http://127.0.0.1:8765", "k=02da62d8"


def vraag(pad, post=False):
    try:
        req = urllib.request.Request(f"{U}{pad}{'&' if '?' in pad else '?'}{K}", method="POST" if post else "GET")
        return json.loads(urllib.request.urlopen(req, timeout=8).read())
    except Exception:
        return None


def voor():
    for x in gw.getAllWindows():
        if x.title.startswith("BepInEx") or "Genie Scout" in x.title:
            x.minimize()
    w = [x for x in gw.getAllWindows() if x.title == "Football Manager 26"]
    if w:
        w[0].minimize(); time.sleep(0.4); w[0].restore(); time.sleep(0.4); w[0].maximize()


def main():
    a = argparse.ArgumentParser(); a.add_argument("--geen-build", action="store_true")
    a.add_argument("--save", default="test mod"); x = a.parse_args()
    subprocess.run(["powershell", "-NoProfile", "-Command", "Stop-Process -Name fm -Force -ErrorAction SilentlyContinue"])
    time.sleep(5)
    shutil.copy(DLL, PLUGINS)
    subprocess.run(["powershell", "-NoProfile", "-Command", "Start-Process 'steam://rungameid/3551340'"])
    while vraag("/staat") is None:
        time.sleep(3)
    voor()
    for i in range(120):
        k = vraag("/knoppen")
        if k and "Load Game" in k:
            break
        if i % 10 == 9:
            voor()
        time.sleep(3)
    sys.path.insert(0, r"c:\GIT\AutoFM")
    from autofm.mod.client import Mod
    if not Mod("02da62d8").laad_save(x.save):
        raise SystemExit(f"save '{x.save}' niet gevonden in Load Game")
    while not (vraag("/staat") or {}).get("klaar"):
        time.sleep(3)
    time.sleep(4)
    print(vraag("/staat"))


if __name__ == "__main__":
    main()
