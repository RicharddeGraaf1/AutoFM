"""Dunne client voor de FMAfstand-mod (D:\\FootballManager\\mod\\FMAfstand). Alleen stdlib."""
import datetime
import json
import os
import re
import urllib.parse
import urllib.request

# FM-versie: AUTOFM_FM=26 voor de bevroren FM26-opzet (git tag fm26), standaard 27
FM = os.environ.get("AUTOFM_FM", "27")
VENSTER = f"Football Manager {FM}"
STEAM_ID = {"26": "3551340", "27": "4530370"}.get(FM, "4530370")

TAG = re.compile(r"<[^>]+>")


def schoon(t: str) -> str:
    """Opmaaktags (<color=...>, <link>, <style>) uit FM-teksten halen."""
    return TAG.sub("", t or "").strip()


class Mod:
    def __init__(self, sleutel: str, adres: str = "http://127.0.0.1:8765"):
        self.adres, self.sleutel = adres.rstrip("/"), sleutel

    def _vraag(self, pad: str, post: bool = False, **arg):
        q = urllib.parse.urlencode({"k": self.sleutel, **arg})
        req = urllib.request.Request(f"{self.adres}{pad}?{q}", method="POST" if post else "GET")
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))

    def staat(self) -> dict:
        return self._vraag("/staat")

    def knoppen(self) -> list[str]:
        uit, gezien = [], set()
        r = self._vraag("/knoppen")
        for t in (r if isinstance(r, list) else []):
            t = schoon(t)
            if t and t not in gezien:
                gezien.add(t); uit.append(t)
        return uit

    def tekst(self) -> list[str]:
        r = self._vraag("/tekst")
        return [t for t in (schoon(x) for x in (r if isinstance(r, list) else [])) if t]

    def voorste_laag(self) -> tuple[list[str], list[str]]:
        """(knoppen, teksten) van het voorste venster: de hoogste laag met knoppen, onder de bovenbalk
        (laag 1). Laag 2 = gewone schermninhoud, laag 3+ = dialogen/wizards (gemeten in FM26)."""
        kn = self._vraag("/knoppen2")
        if not isinstance(kn, list) or not kn:          # time-out/fout van de mod: niets te zien
            return [], []
        laag = lambda x: (x["orde"], x["boven"])
        voor = max(laag(b) for b in kn)
        knoppen = list(dict.fromkeys(schoon(b["t"]) for b in kn if laag(b) == voor))
        teksten = [schoon(t["t"]) for t in self._vraag("/tekst2") if laag(t) == voor]
        return [k for k in knoppen if k], [t for t in teksten if t]

    def tekst_laag(self, anker: str) -> list[str]:
        """Teksten van alleen de laag waarin 'anker' staat (sluit open keuzelijsten/pop-ups uit)."""
        alle = self._vraag("/tekst2")
        if not isinstance(alle, list):
            return []
        lagen = {(x["orde"], x["boven"]) for x in alle if schoon(x["t"]) == anker}
        return [schoon(x["t"]) for x in alle if (x["orde"], x["boven"]) in lagen]

    def klik(self, tekst: str, wijze: str = "", rij: str = "") -> dict:
        """tekst of '#<elementnaam>'; rij = label van de regel (bv. '-' op regel 'Wage');
        wijze: '' (FM's gesimuleerde klik), 'submit' of 'clickable'."""
        return self._vraag("/klik", post=True, t=tekst, w=wijze, rij=rij)

    def _beeld(self):
        k = self._vraag("/knoppen2")
        return tuple((b["t"], b["orde"], b["boven"]) for b in k) if isinstance(k, list) else ()

    def klik_zeker(self, tekst: str, rij: str = "", wacht: float = 1.2) -> dict:
        """Klik; verandert het scherm niet, dan opnieuw als 'submit' (sommige dialoogknoppen, zoals
        'Pick via Squad Planner → Yes', reageren alleen daarop)."""
        import time
        voor = self._beeld()
        r = self.klik(tekst, rij=rij)
        if not r.get("ok"):
            return r
        time.sleep(wacht)
        if self._beeld() == voor:
            r = self.klik(tekst, wijze="submit", rij=rij)
            r["herhaald"] = "submit"
        return r

    def lijst(self, rij: str, actie: str = "lees") -> dict:
        """Keuzelijst op regel 'rij': lees | open | max | min | volgende | vorige | <index>."""
        return self._vraag("/lijst", post=actie != "lees", t=actie, rij=rij)

    def hoekknop(self) -> dict:
        return self._vraag("/knop", post=True)

    def klik_muis(self, tekst: str, knop: str = "left", haaks: bool = False) -> bool:
        """Klik met de muis op een zichtbare tekst (voor lijstrijen die geen knop zijn, bv. een save in
        Load Game; menu-items van een contextmenu). De mod geeft de positie in het venster (ook van een
        stuk tekst midden in een zin, zoals een naam-link); hier wordt die naar het scherm omgezet.
        knop='right' voor een rechtsklik. haaks=True: eerst horizontaal, dan verticaal bewegen (submenu's:
        schuin bewegen gaat over andere menuregels en klapt dan een ander submenu open)."""
        import ctypes, ctypes.wintypes as wt, time
        import pyautogui
        w = self._vraag("/waar", t=tekst)
        if not w.get("ok"):
            return False
        # tekst buiten beeld (weggescrolde lijstregel): niet klikken, anders raak je iets buiten FM
        if not (0 <= w["x"] < w["breed"] and 0 <= w["y"] < w["hoog"]):
            return False
        hwnd = ctypes.windll.user32.FindWindowW(None, VENSTER)
        if not hwnd:
            return False
        if not fm_voor(hwnd):                               # nooit klikken in een ander programma
            return False
        pt = wt.POINT(0, 0)                         # linksboven van het clientgebied op het scherm
        ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(pt))
        if haaks:
            pyautogui.moveTo(pt.x + w["x"], pyautogui.position()[1], duration=0.2); time.sleep(0.3)
        pyautogui.moveTo(pt.x + w["x"], pt.y + w["y"], duration=0.2); time.sleep(0.15)
        pyautogui.mouseDown(button=knop); time.sleep(0.1); pyautogui.mouseUp(button=knop)
        return True

    def klik_xy(self, x: int, y: int, alleen_bewegen: bool = False) -> bool:
        """Muis naar punt (x, y) in het FM-venster (client-pixels, zoals /waar ze geeft) en klikken."""
        import ctypes, ctypes.wintypes as wt, time
        import pyautogui
        hwnd = ctypes.windll.user32.FindWindowW(None, VENSTER)
        if not hwnd:
            return False
        if not fm_voor(hwnd):
            return False
        pt = wt.POINT(0, 0)
        ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(pt))
        pyautogui.moveTo(pt.x + x, pt.y + y, duration=0.2); time.sleep(0.15)
        if not alleen_bewegen:
            pyautogui.mouseDown(); time.sleep(0.1); pyautogui.mouseUp()
        return True

    def laad_save(self, naam: str) -> bool:
        """Vanuit het hoofdmenu: Load Game → save op naam kiezen → Load."""
        import time
        # FM27: hoofdmenuknop heet 'LOAD GAME'
        knop = next((k for k in self.knoppen() if k.lower() == "load game"), "Load Game")
        self.klik(knop); time.sleep(3)
        # 1 dec 2026: de klik viel soms vóór de lijst klaar was ('Select a save to display information.' bleef staan)
        for _ in range(4):
            if self.klik_muis(naam):
                time.sleep(1.5)
                if not any("Select a save" in t for t in self.voorste_laag()[1]):
                    return bool(self.klik("Load").get("ok"))
            time.sleep(3)
        return False

    def herlaad(self, naam: str, wacht: float = 300) -> bool:
        """In het spel: FM-menu → Load Game → save op naam → Load; wacht tot het spel weer klaar is."""
        import time
        self.fm_menu("Load Game"); time.sleep(2)
        vk, vt = self.voorste_laag()                 # eventueel: 'wil je eerst opslaan?' → niet opslaan
        for nee in ("Don't Save", "Do Not Save", "Continue Without Saving", "No"):
            if nee in vk and any("save" in t.lower() for t in vt):
                self.klik_zeker(nee); time.sleep(2)
                break
        oud = (self.staat() or {}).get("datum")
        # save kiezen via de lijst zelf (/kies); de muisklik op de naam selecteerde soms niets (21 okt)
        # 2 dec 2026: de klik viel soms vóór de lijst klaar was → een paar keer proberen tot de save gekozen is
        for _ in range(4):
            if self._vraag("/kies", post=True, t=naam).get("ok") or self.klik_muis(naam):
                time.sleep(1.5)
                if not any("Select a save" in t for t in self.voorste_laag()[1]):
                    break
            time.sleep(3)
        else:
            return False
        self.klik_zeker("Load")
        t0 = time.time()
        time.sleep(5)
        while time.time() - t0 < wacht:
            try:
                s = self.staat()
                if s.get("klaar") and s.get("datum") and (s["datum"] != oud or time.time() - t0 > 60):
                    return True
            except Exception:
                pass
            time.sleep(3)
        return False

    def bereikbaar(self) -> bool:
        try:
            self.staat()
            return True
        except Exception:
            return False

    def hoek_muis(self) -> bool:
        """Muisklik op de hoekknop (FM27: /knop deed bij sommige 'Action messages' niets, een echte klik wel)."""
        b = self._vraag("/boom", t="0:3")
        el = next((e for e in b if e.get("naam") == "continue-button"), None) if isinstance(b, list) else None
        if not el:
            return False
        w = self._vraag("/waar", t="Search")
        schaal = (w["breed"] if w.get("ok") else 1920) / max(e["w"] for e in b)
        return self.klik_xy(int((el["x"] + el["w"] / 2) * schaal), int((el["y"] + 20) * schaal))

    def fm_menu(self, item: str) -> bool:
        """FM-menu (opslaan/laden/afsluiten) openen en 'item' kiezen.
        FM26: knop #dashboard-hud-fm-button, items zijn knoppen. FM27: een keuzelijst (FMMenuDropdown, tandwiel
        rechtsboven) zonder tekst; openen met een muisklik op zijn plek, items zijn tekst (dus ook muis)."""
        import time
        if FM == "26":
            self.klik("#dashboard-hud-fm-button"); time.sleep(1.5)
            return bool(self.klik_zeker(item).get("ok"))
        lagen = self._vraag("/tekst2")
        lagen = sorted({(x["orde"], x["boven"]) for x in lagen}) if isinstance(lagen, list) else []
        for orde, laag in [(0, n) for n in range(1, 9)] + [l for l in lagen if l[0] != 0]:
            b = self._vraag("/boom", t=f"{orde:g}:{laag}")
            if not isinstance(b, list) or not b:
                continue
            el = next((e for e in b if e.get("naam") == "FMMenuDropdown"), None)
            if el:
                schaal = 1920 / max(e["w"] for e in b)          # UI-eenheden → clientpixels (venster 1920 breed)
                w = self._vraag("/waar", t="Search")             # echte schaal: breedte uit /waar
                if w.get("ok"):
                    schaal = w["breed"] / max(e["w"] for e in b)
                self.klik_xy(int((el["x"] + el["w"] / 2) * schaal), int((el["y"] + 16) * schaal))
                time.sleep(1.5)
                if self.klik_muis(item):
                    return True
                break
        # terugval (29 okt): in een laag met >2500 elementen (kalender) kapt /boom af; het tandwiel staat altijd
        # ±125 px rechts van de tekst 'Search' in de bovenbalk
        w = self._vraag("/waar", t="Search")
        if w.get("ok") and w["y"] < 80:
            self.klik_xy(w["x"] + 125, w["y"]); time.sleep(1.5)
            return self.klik_muis(item)
        return False

    def afsluiten(self, wacht: float = 180) -> bool:
        """FM-menu → Quit Game and Exit → 'Save Before You Quit?' → No: afsluiten slaat NOOIT op.
        Opslaan is een aparte stap (opslaan()) die alleen na een gecontroleerde uitslag gebeurt; zo kan een
        nederlaag nooit via het afsluiten in een save komen (Richard, 9 dec 2026). Wacht tot fm.exe weg is,
        anders hard stoppen (kan geen kwaad: er wordt toch niets opgeslagen)."""
        import subprocess, time
        self.fm_menu("Quit Game and Exit"); time.sleep(2)
        vk = self.voorste_laag()[0]
        nee = next((k for k in ("No", "Don't Save", "Do Not Save", "Quit Without Saving") if k in vk), None)
        if nee:
            self.klik_zeker(nee)
        t0 = time.time()
        while time.time() - t0 < wacht:
            time.sleep(3)
            if not fm_draait():
                return True
        subprocess.run(["powershell", "-NoProfile", "-Command", "Stop-Process -Name fm -Force -ErrorAction SilentlyContinue"])
        return False

    def opslaan(self, wacht: float = 120) -> bool:
        """Opslaan via het FM-menu (rechtsboven) → 'Save Game'; wacht tot FM klaar is met schrijven.
        (De Ctrl+S-handler direct aanroepen faalt: OnSaveGameInput wil een echt input-event.)
        Klaar = vlag 'Saving' gezien en weer weg, of (FM27, slaat zo snel op dat de vlag tussen twee metingen valt)
        een save-bestand dat ná de klik geschreven is. 29 okt: de save van vlak vóór de wedstrijd gold eerst ten
        onrechte als bewijs, waardoor de uitslag uit een oude save werd gelezen."""
        import pathlib
        import time
        games = pathlib.Path.home() / "Documents" / "Sports Interactive" / VENSTER / "games"

        def nieuw_bestand():
            return any(f.stat().st_mtime >= t_klik - 1 for f in games.glob("*.fm")
                       if "backup" not in f.stem and "voor wedstrijd" not in f.stem)

        t_klik = time.time()
        # vlak na een wedstrijd is FM nog bezig (schermen bouwen op): tot 4 pogingen, met Escape en wachten ertussen
        for poging in range(4):
            if self.fm_menu("Save Game"):
                break
            import pyautogui
            if fm_voor():
                pyautogui.press("esc")
            time.sleep(3 + 3 * poging)
        else:
            print(f"  [!] opslaan: FM-menu/Save Game niet gevonden; voorste laag {self.voorste_laag()[0][:8]}")
            return False
        t0, vlag = time.time(), False
        while time.time() - t0 < wacht:
            time.sleep(1)
            s = self.staat()
            bezig = s.get("knop") == "Saving" or "Saving" in s.get("vlaggen", [])
            vlag = vlag or bezig
            if (vlag and not bezig) or (not bezig and nieuw_bestand()):
                time.sleep(1.5)                       # schrijven afronden
                break
        if FM == "26" and "Save Game" in self.knoppen():          # menu nog open: dichtklikken
            self.klik("#dashboard-hud-fm-button")
        return vlag or nieuw_bestand()


def speeldatum(staat: dict):
    """'2025-7-14' uit /staat → date, of None."""
    try:
        j, m, d = (int(x) for x in staat.get("datum", "").split("-"))
        return datetime.date(j, m, d)
    except ValueError:
        return None


def fm_voor(hwnd=None) -> bool:
    """Zorg dat FM het voorste venster is en controleer dat; False = niet gelukt (dan niet klikken/typen).
    Windows staat focus stelen alleen toe na een toetsaanslag: eerst een losse Alt (doet niets in FM)."""
    import ctypes, time
    u = ctypes.windll.user32
    hwnd = hwnd or u.FindWindowW(None, VENSTER)
    if not hwnd:
        return False
    if u.GetForegroundWindow() == hwnd:
        return True
    for _ in range(3):
        u.keybd_event(0x12, 0, 0, 0); u.keybd_event(0x12, 0, 2, 0)      # Alt omlaag/omhoog
        if u.IsIconic(hwnd):
            u.ShowWindow(hwnd, 9)                                       # SW_RESTORE
        u.SetForegroundWindow(hwnd); time.sleep(0.4)
        if u.GetForegroundWindow() == hwnd:
            return True
    return False


def fm_aantal() -> int:
    """Aantal FM-processen (twee tegelijk = de mod kan in het verkeerde spel klikken)."""
    import subprocess
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "@(Get-Process fm -ErrorAction SilentlyContinue).Count"],
                       capture_output=True, text=True)
    try:
        return int(r.stdout.strip() or 0)
    except ValueError:
        return 0


def fm_draait() -> bool:
    import subprocess
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "if (Get-Process fm -ErrorAction SilentlyContinue) {'ja'}"],
                       capture_output=True, text=True)
    return "ja" in r.stdout


def fm_starten(mod: "Mod", save: str, wacht: float = 600) -> bool:
    """FM via Steam starten en 'save' laden (voor starten vanaf de telefoon als FM dicht is).
    Unity laadt alleen door met vensterfocus: het FM-venster wordt telkens naar voren gehaald."""
    import subprocess, time
    import pygetwindow as gw

    def voor():
        for x in gw.getAllWindows():
            if x.title.startswith("BepInEx"):
                x.minimize()
        w = [x for x in gw.getAllWindows() if x.title == VENSTER]
        if w:
            try:
                w[0].minimize(); time.sleep(0.4); w[0].restore(); time.sleep(0.4); w[0].maximize()
            except Exception:
                pass

    if not fm_draait():
        subprocess.run(["powershell", "-NoProfile", "-Command", "Start-Process 'steam://rungameid/" + STEAM_ID + "'"])
    t0 = time.time()
    while not mod.bereikbaar():
        if time.time() - t0 > wacht:
            return False
        time.sleep(3)
    for i in range(int(wacht / 3)):
        try:
            if any(k.lower() == "load game" for k in mod.knoppen()):
                break
            if mod.staat().get("datum"):
                return True                      # er is al een spel geladen
        except Exception:
            pass
        if i % 10 == 0:
            voor()
        time.sleep(3)
    voor(); time.sleep(1); fm_voor()                # 2 dec 2026: zonder focus weigert klik_muis de save in de lijst
    if not mod.laad_save(save):
        return False
    while time.time() - t0 < wacht:
        try:
            s = mod.staat()
            if s.get("klaar") and s.get("datum"):
                return True
        except Exception:
            pass
        time.sleep(3)
    return False
