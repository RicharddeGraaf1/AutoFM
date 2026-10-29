"""CLI-entrypoint. Voorlopig vooral diagnostiek + Fase 0 dry-run."""
from __future__ import annotations

import argparse

from autofm import __version__


def main() -> None:
    p = argparse.ArgumentParser(prog="autofm", description="FM2026-bot in jouw stijl.")
    p.add_argument("--version", action="version", version=f"autofm {__version__}")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("check-config", help="Laad en valideer config + stijlprofiel.")
    sub.add_parser("backup", help="Maak nu een backup van de nieuwste save (Fase 0).")
    st = sub.add_parser("selftest", help="Fase 0 veiligheidsharnas end-to-end testen.")
    st.add_argument("--watch", action="store_true", help="Wacht op de kill-switch (F12).")
    vk = sub.add_parser("verken", help="Zelf-bootstrap: kijk mee, herken schermen en "
                                       "leg ankers automatisch vast (Fase 1).")
    vk.add_argument("--stuur", action="store_true",
                    help="Bot klikt zelf veilige voortgangsknoppen (wegwerp-save!).")
    vk.add_argument("--interval", type=float, default=1.5,
                    help="Seconden tussen schermchecks (default 1.5).")
    vk.add_argument("--duur", type=float, default=None,
                    help="Stop automatisch na N seconden (voor onbeheerde runs).")
    sz = sub.add_parser("seizoen", help="Delegatie-first seizoenslus: Instant Result, "
                                        "Send Assistant, Continue-lus, transferraam-guard.")
    sz.add_argument("--duur", type=float, default=None,
                    help="Stop automatisch na N seconden.")
    sz.add_argument("--interval", type=float, default=1.0,
                    help="Seconden tussen schermchecks (default 1).")
    ap = sub.add_parser("autopilot", help="Bijrijder-run: klik veilige voortgang, volg de "
                                          "wedstrijd, draag interactie over (begeleid!).")
    ap.add_argument("--duur", type=float, default=None,
                    help="Stop automatisch na N seconden.")
    ap.add_argument("--interval", type=float, default=2.0,
                    help="Seconden tussen schermchecks (default 2).")
    sub.add_parser("classify", help="Herken het huidige FM-scherm via de cascade (Fase 1).")
    di = sub.add_parser("distill", help="Anker distilleren uit een gelogd screenshot "
                                        "(OCR zoekt de tekst; geen vision-API nodig).")
    di.add_argument("png", help="Pad naar screenshot, bv. logs/screens/....png")
    di.add_argument("zin", help='Te zoeken UI-tekst, bv. "team talk".')
    di.add_argument("label", help="Template-label, bv. team_talk.")
    wa = sub.add_parser("wat", help="Wat zou de lus op dit screenshot doen? "
                                    "Console + overlay-PNG (fase 3).")
    wa.add_argument("png", help="Pad naar een screenshot, bv. logs/screens/....png")
    wa.add_argument("--staat", help="JSON met lus-tellers om een situatie na te "
                                    "spelen, bv. {\"wedstrijd_net_gestart\": true}.")
    rp = sub.add_parser("replay", help="Trace van een run omzetten naar een "
                                       "doorbladerbare replay.html (fase 3).")
    rp.add_argument("map", help="Map van de run, bv. logs/trace/r20260823_160000")
    rp.add_argument("--herbereken", action="store_true",
                    help="beslis() opnieuw over de bewaarde frames: wat zou hij nu doen?")
    sub.add_parser("notify-setup", help="Eenmalig: Telegram-bot koppelen (chat_id).")
    sub.add_parser("notify-test", help="Testmelding + testvraag via Telegram.")
    gs = sub.add_parser("grab-session", help="Screenshot-sessie: F9=afdruk, F12=stop.")
    gs.add_argument("--label", default="",
                    help="Serienaam, bv. scouting/praise/herlaad → grab_<label>_NN.png")
    ca = sub.add_parser("capture-anchor", help="Noodgreep: leg handmatig een anker vast.")
    ca.add_argument("label", help="Naam van het anker, bv. team_talk of in_match.")

    args = p.parse_args()

    if args.cmd == "check-config":
        from autofm.config import load_settings, load_style

        load_settings()
        load_style()
        print("OK — settings.yaml en stijlprofiel.yaml geladen.")
    elif args.cmd == "backup":
        from autofm.config import load_settings
        from autofm.safety import backup_save

        s = load_settings()["safety"]
        dest = backup_save(
            s["save_dir"], s["backup_dir"], s.get("save_glob", "*.fm"), s.get("ignore_saves")
        )
        print(f"Backup gemaakt: {dest}" if dest else "Geen .fm save gevonden.")
    elif args.cmd == "selftest":
        from autofm.selftest import run

        raise SystemExit(run(watch=args.watch))
    elif args.cmd == "verken":
        from autofm.tools import verken

        raise SystemExit(verken(stuur=args.stuur, interval=args.interval,
                                duur_s=args.duur))
    elif args.cmd == "seizoen":
        from autofm.orchestrator.season_loop import run_season

        raise SystemExit(run_season(duur_s=args.duur, interval=args.interval))
    elif args.cmd == "autopilot":
        from autofm.orchestrator.match_autopilot import play_match

        raise SystemExit(play_match(duur_s=args.duur, interval=args.interval))
    elif args.cmd == "distill":
        from autofm.tools import distill_log

        raise SystemExit(distill_log(args.png, args.zin, args.label))
    elif args.cmd == "wat":
        from autofm.uitleg import wat

        raise SystemExit(wat(args.png, args.staat))
    elif args.cmd == "replay":
        from autofm.uitleg import replay

        raise SystemExit(replay(args.map, args.herbereken))
    elif args.cmd == "notify-setup":
        from autofm.tools import notify_setup

        raise SystemExit(notify_setup())
    elif args.cmd == "notify-test":
        from autofm.tools import notify_test

        raise SystemExit(notify_test())
    elif args.cmd == "grab-session":
        from autofm.tools import grab_session

        raise SystemExit(grab_session(label=args.label))
    elif args.cmd == "capture-anchor":
        from autofm.tools import capture_anchor

        raise SystemExit(capture_anchor(args.label))
    elif args.cmd == "classify":
        from autofm.tools import classify_now

        raise SystemExit(classify_now())
    else:
        p.print_help()


if __name__ == "__main__":
    main()
