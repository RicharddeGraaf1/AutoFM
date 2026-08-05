"""Notificaties + keuzes via Telegram (stdlib-only, geen extra dependencies).

Twee functies richting Richard:
  * melden(tekst, screenshot=None)   — voortgang pushen (wedstrijd klaar,
    transferraam nadert, bot gepauzeerd), optioneel met screenshot.
  * vraag(tekst, opties, ...)        — keuze voorleggen als echte knoppen
    (inline keyboard); de gekozen optie komt als string terug.

Guardrail: geen antwoord binnen de timeout → veilige default. Een kapotte
verbinding of ontbrekende config mag de bot nooit laten crashen: melden()
faalt stil (met console-warning), vraag() valt terug op de default.

Setup (eenmalig): bot maken via @BotFather, token in env
AUTOFM_TELEGRAM_TOKEN, dan `autofm notify-setup` voor je chat_id.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
import uuid

_API = "https://api.telegram.org/bot{token}/{method}"
_TOKEN_ENV = "AUTOFM_TELEGRAM_TOKEN"


def from_settings(settings: dict) -> "TelegramNotifier | None":
    """Notifier uit settings, of None als het kanaal uit/onvolledig is."""
    n = settings.get("notify") or {}
    if (n.get("kanaal") or "") != "telegram":
        return None
    token = os.environ.get(_TOKEN_ENV, "")
    chat_id = str((n.get("telegram") or {}).get("chat_id") or "")
    if not token or not chat_id:
        print(f"  [!] Telegram staat aan maar {_TOKEN_ENV} of "
              f"notify.telegram.chat_id ontbreekt — meldingen uit.")
        return None
    return TelegramNotifier(token, chat_id,
                            timeout_s=int(n.get("vraag_timeout_s", 900)))


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str, timeout_s: int = 900) -> None:
        self.token = token
        self.chat_id = chat_id
        self.vraag_timeout_s = timeout_s
        self._offset = 0

    # -- publiek --------------------------------------------------------------

    def melden(self, tekst: str, screenshot=None) -> bool:
        """Push een voortgangsbericht; optioneel met screenshot (BGR-array)."""
        try:
            if screenshot is not None:
                self._send_photo(tekst, screenshot)
            else:
                self._call("sendMessage", {"chat_id": self.chat_id, "text": tekst})
            return True
        except Exception as e:  # noqa: BLE001 — melden mag de bot nooit breken
            print(f"  [!] Telegram-melding mislukt: {e!r}")
            return False

    def vraag(self, tekst: str, opties: list[str], timeout_s: int | None = None,
              default: str | None = None, kill=None) -> str | None:
        """Leg een keuze voor als knoppen; geen antwoord binnen timeout → default.

        `kill` (optionele KillSwitch) wordt tussen polls gecheckt zodat F12 ook
        tijdens het wachten werkt.
        """
        timeout_s = timeout_s or self.vraag_timeout_s
        try:
            return self._vraag(tekst, opties, timeout_s, default, kill)
        except KeyboardInterrupt:
            raise
        except Exception as e:  # noqa: BLE001 — guardrail: nooit blokkeren
            print(f"  [!] Telegram-vraag mislukt ({e!r}) — default: {default!r}")
            return default

    # -- intern ---------------------------------------------------------------

    def _vraag(self, tekst, opties, timeout_s, default, kill) -> str | None:
        keyboard = {"inline_keyboard":
                    [[{"text": o, "callback_data": str(i)}] for i, o in enumerate(opties)]}
        self._drain()  # oude (stale) knopdrukken tellen niet mee
        msg = self._call("sendMessage", {
            "chat_id": self.chat_id, "text": f"❓ {tekst}",
            "reply_markup": keyboard,
        })
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if kill is not None:
                kill.check()
            updates = self._call("getUpdates", {
                "offset": self._offset, "timeout": 10,
                "allowed_updates": ["callback_query"],
            }, http_timeout=25)
            for upd in updates:
                self._offset = upd["update_id"] + 1
                cq = upd.get("callback_query")
                if not cq or cq.get("message", {}).get("message_id") != msg["message_id"]:
                    continue
                try:
                    keuze = opties[int(cq["data"])]
                except (ValueError, IndexError):
                    continue
                self._call("answerCallbackQuery", {"callback_query_id": cq["id"]})
                self._edit(msg["message_id"], f"❓ {tekst}\n✅ Keuze: {keuze}")
                return keuze
        self._edit(msg["message_id"],
                   f"❓ {tekst}\n⏱ Geen antwoord — default: {default}")
        return default

    def _edit(self, message_id: int, tekst: str) -> None:
        self._call("editMessageText", {
            "chat_id": self.chat_id, "message_id": message_id, "text": tekst,
        })

    def _drain(self) -> None:
        """Zet de update-offset voorbij alles wat er al lag."""
        updates = self._call("getUpdates", {"offset": -1, "timeout": 0})
        if updates:
            self._offset = updates[-1]["update_id"] + 1

    def _send_photo(self, caption: str, image) -> None:
        import cv2

        ok, buf = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        if not ok:
            raise RuntimeError("JPEG-encode van screenshot mislukt.")
        content_type, body = _multipart(
            {"chat_id": self.chat_id, "caption": caption},
            "photo", "screenshot.jpg", buf.tobytes(), "image/jpeg",
        )
        self._call("sendPhoto", data=body, content_type=content_type)

    def _call(self, method: str, payload: dict | None = None, *,
              data: bytes | None = None, content_type: str | None = None,
              http_timeout: int = 35):
        if data is None:
            data = json.dumps(payload or {}).encode()
            content_type = "application/json"
        req = urllib.request.Request(
            _API.format(token=self.token, method=method),
            data=data, headers={"Content-Type": content_type},
        )
        try:
            with urllib.request.urlopen(req, timeout=http_timeout) as resp:
                out = json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:  # Telegram stopt de fout in de body
            raise RuntimeError(f"Telegram {method}: {e.read().decode()[:200]}") from e
        if not out.get("ok"):
            raise RuntimeError(f"Telegram {method}: {out}")
        return out.get("result")


def _multipart(fields: dict[str, str], file_field: str, filename: str,
               blob: bytes, file_type: str) -> tuple[str, bytes]:
    """Minimale multipart/form-data encoder (stdlib heeft er geen)."""
    boundary = "autofm" + uuid.uuid4().hex
    lines: list[str] = []
    for k, v in fields.items():
        lines += [f"--{boundary}",
                  f'Content-Disposition: form-data; name="{k}"', "", str(v)]
    lines += [f"--{boundary}",
              f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"',
              f"Content-Type: {file_type}", ""]
    head = ("\r\n".join(lines) + "\r\n").encode()
    tail = f"\r\n--{boundary}--\r\n".encode()
    return f"multipart/form-data; boundary={boundary}", head + blob + tail


# -- setup-hulpjes (CLI) ------------------------------------------------------

def discover_chat_id(token: str, wait_s: int = 120) -> tuple[str, str] | None:
    """Wacht tot de gebruiker de bot een bericht stuurt; geef (chat_id, naam)."""
    t = TelegramNotifier(token, chat_id="")
    deadline = time.monotonic() + wait_s
    offset = 0
    while time.monotonic() < deadline:
        for upd in t._call("getUpdates", {"offset": offset, "timeout": 10},
                           http_timeout=25):
            offset = upd["update_id"] + 1
            m = upd.get("message")
            if m and "chat" in m:
                chat = m["chat"]
                naam = chat.get("first_name") or chat.get("username") or "?"
                return str(chat["id"]), naam
    return None


def bot_username(token: str) -> str:
    t = TelegramNotifier(token, chat_id="")
    return t._call("getMe").get("username", "?")
