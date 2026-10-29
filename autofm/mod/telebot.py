"""Telegram-commando's voor de regie (naast de telefoonpagina; zelfde Regie-object).

    /stand        datum, wat hij doet, laatste uitslagen
    /speel        knoppen: 1 week / 2 weken / 1 maand / tot transferperiode (of /speel 2026-03-01)
    /stop         stopt na de huidige stap
    /afsluiten    FM afsluiten na afloop aan/uit (knoppen)
    /link         link naar de pagina (thuis-wifi)

Alleen berichten uit de chat in config/settings.yaml worden uitgevoerd; de rest wordt genegeerd.
"""
import datetime
import socket
import threading
import time

DUUR = [("1 week", "7"), ("2 weken", "14"), ("1 maand", "30"), ("Tot transferperiode", "transfer")]
COMMANDO = [("stand", "Waar staat hij?"), ("speel", "Doorspelen"), ("stop", "Stoppen"),
            ("afsluiten", "FM afsluiten na afloop aan/uit"), ("meldingen", "Meldingen aan/uit"),
            ("link", "Link naar de pagina")]
MAAND = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]


def pc_ip() -> str:
    """IP van de pc in het thuisnetwerk (er wordt niets verstuurd; UDP-connect kiest alleen de route)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def datum_nl(iso: str) -> str:
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {MAAND[d.month - 1]} {d.year}"


class Bot:
    def __init__(self, tg, regie, poort: int, sleutel: str):
        self.tg, self.regie, self.poort, self.sleutel = tg, regie, poort, sleutel
        self.offset = 0

    # -- versturen -------------------------------------------------------------
    def stuur(self, tekst: str, knoppen=None):
        p = {"chat_id": self.tg.chat_id, "text": tekst}
        if knoppen:
            p["reply_markup"] = {"inline_keyboard": [[{"text": t, "callback_data": d}] for t, d in knoppen]}
        try:
            self.tg._call("sendMessage", p)
        except Exception as e:
            print(f"  [!] Telegram: {e!r}")

    # -- commando's ------------------------------------------------------------
    def stand(self) -> str:
        s = self.regie.status()
        kop = datum_nl(s["datum"]) if s["datum"] else ("Geen spel geladen" if s["aan"] else "FM is dicht")
        regels = [f"📅 {kop}", f"⚙️ {'speelt door' + (' tot ' + datum_nl(s['tot']) if s['tot'] else '') if s['loopt'] else (s['melding'] or s['toestand'])}"]
        if s["uitslagen"]:
            regels.append("")
            regels += [f"{u['r']}  {u['club']} {u['voor']}-{u['tegen']}  ({u['datum']})"
                       + (f"  na {u['pogingen']} pogingen" if u["pogingen"] > 1 else "") for u in s["uitslagen"][:5]]
        i = s["instellingen"]
        regels += ["", f"Opnieuw bij verlies: {'aan' if i['opnieuw'] else 'uit'} · "
                       f"FM afsluiten na afloop: {'aan' if i['afsluiten'] else 'uit'}"]
        return "\n".join(regels)

    def speel(self, duur: str):
        if self.regie.loopt():
            return self.stuur("Hij speelt al. /stand voor de stand, /stop om te stoppen.")
        uitleg = {d: t.lower() for t, d in DUUR}.get(duur, f"tot {duur}")
        self.regie.start(duur)
        dicht = "" if self.regie.mod.bereikbaar() else " FM is dicht: die wordt eerst gestart (paar minuten)."
        self.stuur(f"▶ Doorspelen: {uitleg}.{dicht}")

    def verwerk(self, tekst: str):
        from autofm.mod.afstand import bewaar_instellingen, instellingen
        cmd, _, arg = tekst.strip().partition(" ")
        cmd = cmd.lstrip("/").split("@")[0].lower()
        arg = arg.strip()
        if cmd in ("start", "help"):
            self.stuur("AutoFM — commando's:\n" + "\n".join(f"/{c} — {u}" for c, u in COMMANDO))
        elif cmd == "stand":
            self.stuur(self.stand())
        elif cmd == "speel":
            if arg:
                try:
                    datetime.date.fromisoformat(arg)
                except ValueError:
                    return self.stuur("Datum als JJJJ-MM-DD, bv. /speel 2026-03-01")
                return self.speel(arg)
            self.stuur("Hoe ver doorspelen?", [(t, "speel:" + d) for t, d in DUUR])
        elif cmd == "stop":
            if self.regie.loopt():
                self.regie.stop.set()
                self.stuur("⏹ Stopt na de huidige stap.")
            else:
                self.stuur("Hij speelt nu niet.")
        elif cmd == "afsluiten":
            if arg in ("aan", "uit"):
                bewaar_instellingen(afsluiten=arg == "aan")
                return self.stuur(f"FM afsluiten na afloop: {arg}.")
            nu = instellingen()["afsluiten"]
            self.stuur(f"FM afsluiten na afloop staat {'aan' if nu else 'uit'}.",
                       [("Zet aan" if not nu else "Zet uit", "afsluiten:" + ("aan" if not nu else "uit"))])
        elif cmd == "meldingen":
            nu = instellingen().get("telegram", True)
            nieuw = (arg == "aan") if arg in ("aan", "uit") else not nu
            bewaar_instellingen(telegram=nieuw)
            self.stuur(f"Meldingen {'aan' if nieuw else 'uit'} (commando's blijven werken).")
        elif cmd == "link":
            self.stuur(f"http://{pc_ip()}:{self.poort}/?k={self.sleutel}\n(werkt op de thuis-wifi)")
        else:
            self.stuur("Onbekend commando. /help")

    def knop(self, data: str):
        soort, _, waarde = data.partition(":")
        if soort == "speel":
            self.speel(waarde)
        elif soort == "afsluiten":
            self.verwerk(f"/afsluiten {waarde}")

    # -- lus -------------------------------------------------------------------
    def lus(self):
        try:
            self.tg._call("setMyCommands", {"commands": [{"command": c, "description": u} for c, u in COMMANDO]})
            oud = self.tg._call("getUpdates", {"offset": -1, "timeout": 0})
            self.offset = oud[-1]["update_id"] + 1 if oud else 0      # oude berichten niet uitvoeren
        except Exception as e:
            print(f"  [!] Telegram-commando's niet gestart: {e!r}")
        while True:
            try:
                for u in self.tg._call("getUpdates", {"offset": self.offset, "timeout": 25,
                                                      "allowed_updates": ["message", "callback_query"]},
                                       http_timeout=40):
                    self.offset = u["update_id"] + 1
                    if "callback_query" in u:
                        cq = u["callback_query"]
                        if str(cq.get("message", {}).get("chat", {}).get("id")) != self.tg.chat_id:
                            continue
                        self.tg._call("answerCallbackQuery", {"callback_query_id": cq["id"]})
                        self.knop(cq.get("data", ""))
                    elif "message" in u:
                        m = u["message"]
                        if str(m.get("chat", {}).get("id")) == self.tg.chat_id and m.get("text", "").startswith("/"):
                            self.verwerk(m["text"])
            except Exception as e:
                print(f"  [!] Telegram-lus: {e!r}")
                time.sleep(10)


def start(tg, regie, poort: int, sleutel: str):
    if tg is None:
        print("Telegram niet ingesteld: alleen de pagina.")
        return None
    t = threading.Thread(target=Bot(tg, regie, poort, sleutel).lus, daemon=True)
    t.start()
    return t
