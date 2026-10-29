"""De primaire beslissing van de seizoenslus: welke tak, en waarom.

Fase 2b van docs/TRACER_PLAN.md. Tot nu toe zat deze volgorde — modaal-
vangnet → selectiepopup → uitslag-scan → Response Required → praise →
persco → dispatch — als een reeks `if ... continue`-blokken in het midden
van `run_season`, verweven met kliks, sleeps en tellers. Daardoor was de
vraag "waarom klikte hij dáár?" alleen live te beantwoorden.

Hier staat alleen het **kiezen**. Geen kliks, geen sleeps, geen capture,
geen Telegram, geen schijf: alles wat deze module weet komt uit een
`FrameAnalyse` (kijken) en een `LusStaat` (tellers). Daardoor is dezelfde
beslissing offline op een los screenshot te reproduceren — de voorwaarde
voor de visuele replay (fase 3) en de regressiesuite (fase 4).

Het **uitvoeren** blijft in `run_season`. Takken waarvan de beslissing niet
zonder handelen te nemen is (de uitslag-scan navigeert zelf, de inbox houdt
persistente scouting-sets bij, het Full-Time Report leest en herlaadt in
één adem) krijgen bewust `actie="tak_inline"`: eerlijk een gat in plaats van
een stille herschrijving.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from autofm.perception.frame import (BOX_IR, BOX_POPUP, BOX_SEL_OK,
                                     FrameAnalyse)
from autofm.perception.screens import Screen
from autofm.perception.templates import Match

# De hoek-knop rechtsboven is FM's "ga door"-knop; zijn label wisselt per
# context. Besluit Richard 2026-07-24: standaard klikken (default-allow),
# tenzij het label een commiterende actie noemt die een eigen flow heeft.
# De blacklist is CONTEXT-GEBONDEN (handoff 25/7): een blanket-"go to"
# blokkeerde óók "Go To Match Sun 14:30" op hub-schermen — dat is daar
# gewoon "spring naar wedstrijddag" en komt op team_selection uit (live
# geverifieerd door Richard), waarna de Instant Result-flow het overneemt.
# De lus liep daardoor vóór elke wedstrijd oneindig vast.
BLOKKEER_LABELS = ("attend", "instant result", "kick off", "start")
# Alleen op Team Selection zelf: dáár betekent "Go To Match" wél "start de
# live wedstrijd-ervaring" — precies wat delegatie-first niet wil.
BLOKKEER_OP_TEAM_SELECTION = ("go to match", "match day")

# Schermen die een menselijk oordeel vragen: melden en wachten, nooit zelf
# klikken. (Stond tot fase 2b in season_loop; hier omdat de dispatch hem
# nodig heeft — één bron.)
MELD_EN_WACHT = {
    Screen.PLAYER_TALK,
    Screen.TEAM_TALK,
    Screen.PRESS_CONFERENCE,   # hoort niet voor te komen: persco gaat via Send Assistant
    Screen.TRANSFER_RELATED,
    Screen.SUBSTITUTION,
    Screen.IN_MATCH,           # onverwacht in delegatie-modus
}

# Volgorde van de schermonafhankelijke pre-checks. Staat hier expliciet
# omdat `vanaf` erop hervat: de volgorde is de logica.
_PRECHECKS = ("modal", "sel_popup", "uitslag_scan", "response_required",
              "praise", "persco")


@dataclass(frozen=True)
class BeslisCfg:
    """Instellingen die de keuze beïnvloeden (één keer opgebouwd per run)."""
    rr_voorkeur: tuple[str, ...] = ()
    team_namen: tuple[str, ...] = ()
    scum_aan: bool = False
    praise_interval: int = 0
    praise_ronde_interval: int = 7

    @classmethod
    def uit(cls, settings: dict, style: dict) -> "BeslisCfg":
        """Uit settings.yaml + stijlprofiel.yaml — één bron.

        De lus én de offline uitleg (`autofm wat`) bouwen hun cfg hiermee:
        zouden ze elk zelf de yaml uitlezen, dan kan de uitleg straks een
        andere beslissing tonen dan de bot neemt, en dat is precies het
        soort stille afwijking dat deze verbouwing moet uitbannen.
        """
        teams = settings.get("game", {}).get("teams", []) or []
        scum = style.get("save_scum", {}) or {}
        it = style.get("individuele_training", {}) or {}
        rr = style.get("response_required", {}) or {}
        return cls(
            rr_voorkeur=tuple(str(k).lower() for k in rr.get("voorkeur", [])),
            team_namen=tuple(t.get("naam", "") for t in teams if t.get("naam")),
            scum_aan=bool(scum.get("toegestaan"))
            and bool(scum.get("trigger_details", {}).get("nederlaag", True)),
            praise_interval=int(it.get("praise_interval_dagen", 30)),
            praise_ronde_interval=int(it.get("ronde_interval_dagen", 7)))


@dataclass
class LusStaat:
    """Alléén de lus-variabelen die de keuze beïnvloeden.

    Bewust een kopie-snapshot en geen verwijzing naar de lus: zo kan een
    testgeval of de replay elke situatie naspelen ("wat had hij gedaan als
    `wedstrijd_net_gestart` aan stond?").
    """
    gemeld: frozenset[str] = frozenset()
    scum_handwerk: bool = False
    wedstrijd_net_gestart: bool = False
    sel_ok_pogingen: int = 0
    laatste_datum: date | None = None
    laatste_praise: date | None = None


@dataclass
class Besluit:
    """Wat er gaat gebeuren, in termen die zowel de lus als een overlay leest."""
    tak: str
    actie: str = "niets"      # klik | doorklik | flow | tak_inline | meld |
                              # wacht | niets
    doel: Match | None = None  # klikdoel in genormaliseerde frame-ruimte
    wat: str = ""             # label voor de klik (console + trace)
    flow: str | None = None   # meerstaps-flow die de uitvoering start
    reden: str = ""           # één leesbare zin — trace, console én overlay
    meld_sleutel: str = ""    # `gemeld`-sleutel: één keer melden, niet elke tick
    meld_tekst: str = ""
    shot: bool = False        # screenshot meelogen bij de melding
    data: dict = field(default_factory=dict)


def beslis(analyse: FrameAnalyse, staat: LusStaat, cfg: BeslisCfg,
           vanaf: str = "", fase: str = "prechecks") -> Besluit:
    """De volgorde van de lus, als één keuze.

    `vanaf` hervat ná die pre-check: de uitslag-scan is een "probeer"-tak
    die niets hoeft te doen, en dan liep de oude lus gewoon door naar de
    volgende check. Belangrijk dat het hervátten is en niet opnieuw
    beginnen: anders zou hetzelfde frame een tweede keer op modal en
    selectiepopup worden doorzocht — dubbele template-matches én dubbele
    regels in de trace, terwijl de uitkomst per definitie dezelfde is.

    `fase` bepaalt hoe ver terug de lus opnieuw beslist:
    - `"prechecks"` — alles (normale tick);
    - `"dispatch"`  — alleen de schermdispatch;
    - `"restgroep"` — alleen de hoek-knop-tail. Dat is geen finesse maar
      trouw aan het origineel: ná de bedenktijd van een onbekend scherm
      werkte de lus verder met de *oude* classificatie en het *nieuwe*
      beeld, dus het IR-vangnet werd daar niet opnieuw gewogen. Zou dat
      hier wél gebeuren, dan kon een net verschenen Instant Result-knop
      ineens een wedstrijd starten waar de oude lus gewoon doorklikte —
      precies het soort stille gedragswijziging dat deze verbouwing niet
      mag maken.
    """
    scherm = analyse.scherm
    rustig = not staat.scum_handwerk and scherm not in MELD_EN_WACHT

    if fase == "restgroep":
        return _restgroep(analyse, staat, scherm)

    if fase == "prechecks":
        doe = _PRECHECKS[_PRECHECKS.index(vanaf) + 1:] if vanaf else _PRECHECKS
        if rustig and "modal" in doe:
            b = _modal(analyse)
            if b is not None:
                return b
        if rustig and "sel_popup" in doe:
            b = _sel_popup(analyse, staat)
            if b is not None:
                return b
        if rustig and "uitslag_scan" in doe:
            if cfg.scum_aan and staat.wedstrijd_net_gestart:
                return Besluit("uitslag_scan", "tak_inline", flow="uitslag",
                               reden="wedstrijd wacht nog op een uitslag")
        if rustig and "response_required" in doe:
            b = _response_required(analyse, cfg)
            if b is not None:
                return b
        if rustig and "praise" in doe and _praise_beurt(staat, cfg, scherm):
            return Besluit("praise", "tak_inline", flow="praise",
                           reden="praise-ronde is aan de beurt")
        # let op: de persco-check kijkt bewust niet naar `scum_handwerk` —
        # zo stond het in de lus en zo blijft het (een openstaande persco
        # blokkeert anders het hele herlaad-moment).
        if scherm not in MELD_EN_WACHT and "persco" in doe:
            b = _persco(analyse)
            if b is not None:
                return b

    return _dispatch(analyse, staat, cfg, scherm)


# ── schermonafhankelijke pre-checks ──────────────────────────────────────
def _compact(analyse: FrameAnalyse) -> str:
    """Alle tekst aaneen, zonder spaties — RapidOCR eet spaties onvoorspelbaar
    op ('FCTwente', 'ScoutingFinished'), dus vergelijken we compact."""
    return "".join(w.text.lower() for w in analyse.woorden()).replace(" ", "")


def _modal(analyse: FrameAnalyse) -> Besluit | None:
    """Modaal-vangnet (27/7): een openstaande modal (Processing-popup, FM
    Menu) blokkeert álle kliks op wat eronder ligt — de lus bleef 19 min
    hoek-knoppen klikken achter een FM Menu-modal, en de Processing-popup
    verschijnt óók op schermen die niet als inbox classificeren.
    ×-template eerst (goedkoop), OCR-bevestiging alleen bij een treffer
    zodat een los ×-achtig element nooit zomaar een klik triggert."""
    kruis = analyse.zoek("sluit_popup", box=BOX_POPUP)
    if kruis is None:
        return None
    tekst = _compact(analyse)
    if not any(t in tekst for t in ("processing", "fmmenu", "quitgameandexit")):
        return None
    return Besluit("modal", "klik", kruis, "modal sluiten (×)",
                   reden="modale dialoog dekt het scherm af")


def _sel_popup(analyse: FrameAnalyse, staat: LusStaat) -> Besluit | None:
    """Selectiepopup "[speler] cannot be registered for this match" (handoff
    27/7, Dunga/UCL-registratie): blokkeert als elke modal alle kliks
    eronder. Richards handmatige fix geautomatiseerd: Ok wegklikken en met
    Quick Pick een geldige XI laten kiezen. Komt de popup 3× terug, dan lost
    Quick Pick het blijkbaar niet op → ✋ en stoppen met proberen (de teller
    reset per nieuwe in-game dag)."""
    okknop = analyse.zoek("sel_ok", box=BOX_SEL_OK)
    if okknop is None:
        return None
    tekst = _compact(analyse)
    if "cannotberegistered" not in tekst and "ineligible" not in tekst:
        return None
    if staat.sel_ok_pogingen + 1 > 3:
        return Besluit("sel_popup", "meld",
                       reden="Quick Pick lost de selectiepopup niet op",
                       meld_sleutel="sel_popup_vast", shot=True,
                       meld_tekst="✋ Selectiepopup (ongeldige speler) blijft "
                                  "terugkomen — Quick Pick lost het niet op; "
                                  "stel zelf even een geldige opstelling op, "
                                  "dan ga ik verder.")
    return Besluit("sel_popup", "flow", okknop, "selectiepopup Ok",
                   flow="sel_popup", reden="selectiepopup blokkeert kliks")


def _response_required(analyse: FrameAnalyse, cfg: BeslisCfg) -> Besluit | None:
    """Rode "Response Required"-balk onderaan een geopend bericht, school-
    voorbeeld van waarom deze module bestaat: de check zat in de INBOX-tak
    terwijl het geopende blessurebericht (Živković) als TEAM_SELECTION
    classificeerde — dus draaide hij nooit en bleef de lus "Address Injury"
    klikken (root cause 27/7). Hij hoort schermonafhankelijk.

    Kosten beperkt: de volle OCR-pas alleen als die er voor dit frame tóch
    al ligt, óf als de goedkope hoek-OCR een blessure-/RR-banner signaleert.
    De hoek-banner zelf telt niet als balk — die navigeert alleen, vandaar
    de onderrand-filter. Keuze: de eerste stijlprofiel-voorkeur die als knop
    aanwezig is (blessures → physio, nooit injecties)."""
    hoektekst = "".join(t.text.lower()
                        for t in analyse.hoek_woorden()).replace(" ", "")
    if not (analyse.heeft_woorden()
            or "addressinjury" in hoektekst
            or "responserequired" in hoektekst):
        return None
    h, w = analyse.hoogte, analyse.breedte
    onder = int(h * 0.80)
    balk = " ".join(t.text.lower() for t in analyse.woorden()
                    if t.y > onder).replace(" ", "")
    if "responserequired" not in balk:
        return None
    for keuze in cfg.rr_voorkeur:
        m = analyse.vind_zin(keuze, (0, onder, w, h))
        if m is not None:
            return Besluit("response_required", "klik", m,
                           f"Response Required → '{keuze}'",
                           reden=f"rode keuzebalk: voorkeur '{keuze}'",
                           data={"keuze": keuze})
    return Besluit("response_required", "meld",
                   reden="rode keuzebalk zonder bekende voorkeursoptie",
                   meld_sleutel="response_wacht", shot=True,
                   meld_tekst="✋ Response Required-balk zonder bekende "
                              "voorkeursoptie — kies jij even? "
                              "(screenshot gelogd)")


def _praise_beurt(staat: LusStaat, cfg: BeslisCfg, scherm) -> bool:
    """Periodieke praise-ronde: om de `ronde_interval_dagen` in-game naar
    Individual Training en iedereen boven de drempel prijzen."""
    return bool(cfg.praise_interval > 0 and scherm is Screen.INBOX
                and staat.laatste_datum is not None
                and (staat.laatste_praise is None
                     or (staat.laatste_datum - staat.laatste_praise).days
                     >= cfg.praise_ronde_interval))


def _persco(analyse: FrameAnalyse) -> Besluit | None:
    """Persco → Send Assistant. Schermonafhankelijk: het item kan als inbox
    óf als match_preview classificeren, door het preview-paneel ernaast."""
    sa = analyse.zoek("send_assistant")
    if sa is None:
        return None
    tekst = " ".join(w.text.lower() for w in analyse.woorden())
    if "press conference" not in tekst:
        return None
    return Besluit("persco", "klik", sa, "Send Assistant (persco)",
                   reden="persco-item met Send Assistant")


# ── dispatch ─────────────────────────────────────────────────────────────
def _dispatch(analyse: FrameAnalyse, staat: LusStaat, cfg: BeslisCfg,
              scherm) -> Besluit:
    # De Instant Result-knop zelf is het betrouwbaarste wedstrijddag-signaal
    # (handoff 27/7: het opstellingsscherm classificeerde als `tactics` —
    # "Selection Info"-collision — en de wedstrijddag-flow draaide dus niet).
    # Staat de knop in beeld, dan dwingt dat de flow af; schermen met een
    # eigen taak houden voorrang.
    ir_matchdag = (
        scherm not in (Screen.INBOX, Screen.MATCH_DAY_OVERVIEW,
                       Screen.FULL_TIME_REPORT)
        and scherm not in MELD_EN_WACHT
        and analyse.zoek("instant_result", box=BOX_IR) is not None)

    if scherm is Screen.TEAM_SELECTION or ir_matchdag:
        return _wedstrijddag(analyse, staat, cfg, ir_matchdag)
    if scherm is Screen.INBOX:
        # bewust inline: de scouting-afhandeling houdt persistente sets bij
        # en valt intern door naar de doorklik-logica (plan §5.2).
        return Besluit("inbox", "tak_inline", reden="inbox-afhandeling")
    if scherm is Screen.MATCH_DAY_OVERVIEW:
        knop = analyse.voortgang(blokkeer=BLOKKEER_LABELS)
        return Besluit("match_day_overview", "doorklik", knop,
                       reden="overzicht: doorklikken")
    if scherm in MELD_EN_WACHT:
        return Besluit("meld_en_wacht", "meld",
                       reden="dit scherm vraagt een menselijk oordeel")
    if scherm is Screen.FULL_TIME_REPORT:
        # bewust inline: uitslag lezen, wedstrijdlog bijwerken en herladen
        # zitten hier in één keten (plan §5.2).
        return Besluit("full_time_report", "tak_inline",
                       reden="full-time report: uitslag + eventueel herladen")

    # ── ALLE overige schermen (Richard 24/7): niets interpreteren, gewoon
    # de hoek-knop drukken tot we bij een wedstrijd zijn ──────────────────
    if scherm is Screen.UNKNOWN:
        # alleen een vers onbekend frame krijgt 1.2s bedenktijd, zodat we
        # niet op overgangsframes klikken (bug 21/7)
        return Besluit("overig_onbekend", "tak_inline",
                       reden="onbekend scherm: bedenktijd + herclassificatie")
    return _restgroep(analyse, staat, scherm)


def _restgroep(analyse: FrameAnalyse, staat: LusStaat, scherm) -> Besluit:
    """Schermen zonder eigen flow: de hoek-knop drukken (of niets doen)."""
    if staat.scum_handwerk:
        return Besluit("overig", "niets",
                       reden="Richard zit in de herlaad-menu's")
    # vangnet: IR-zichtbaar dispatcht hierboven al naar de wedstrijddag-flow,
    # maar een popup kan de IR-knop net onherkenbaar maken (27/7:
    # selectiepopup + tactics-classificatie → "Go To Match" werd bijna
    # geklikt, de popup blokkeerde 'm toevallig) → op tactics-achtige
    # schermen "Go To Match" áltijd blokkeren; op echte hub-schermen heet de
    # hoek-knop toch nooit zo
    extra = (BLOKKEER_OP_TEAM_SELECTION
             if scherm is Screen.TACTICS
             or analyse.zoek("instant_result", box=BOX_IR) is not None
             else ())
    knop = analyse.voortgang(extra, BLOKKEER_LABELS)
    return Besluit("overig", "doorklik", knop,
                   reden="restgroep: hoek-knop drukken",
                   data={"blokkeer": list(extra)})


def _wedstrijddag(analyse: FrameAnalyse, staat: LusStaat, cfg: BeslisCfg,
                  ir_matchdag: bool) -> Besluit:
    reden = "IR-knop zichtbaar" if ir_matchdag else "scherm = team_selection"
    ir = analyse.zoek("instant_result", box=BOX_IR)
    if ir is None:
        # geen wedstrijddag(-knop) → gewoon doorklikken, maar hiér nooit
        # "Go To Match": dat zou de live wedstrijd starten
        knop = analyse.voortgang(BLOKKEER_OP_TEAM_SELECTION, BLOKKEER_LABELS)
        return Besluit("wedstrijddag", "doorklik", knop,
                       reden=f"{reden}, geen IR-knop → doorklikken")

    # onderling Ajax-Twente-duel (prioriteit 26/7): FM biedt dan géén Instant
    # Result — de kop linksboven toont de tegenstander; is dat een eigen
    # club, dan zelf spelen. OCR eet spaties ("FCTwente") → compact
    # vergelijken.
    kop = "".join(t.text for t in analyse.woorden()
                  if t.y < analyse.hoogte * 0.12
                  and t.x < analyse.breedte * 0.5).lower().replace(" ", "")
    duel = any(n.lower().replace(" ", "") in kop for n in cfg.team_namen)
    data = {"kop": kop, "duel": duel}
    if duel:
        return Besluit("wedstrijddag", "meld", reden=f"{reden}, onderling duel",
                       meld_sleutel="duel_zelf", shot=True, data=data,
                       meld_tekst="✋ Onderling duel — Instant Result bestaat "
                                  "hier niet; deze wedstrijd speel je zelf. "
                                  "Ik wacht tot je klaar bent.")
    if "ir_onbeschikbaar" in staat.gemeld:
        # het IR-vangnet heeft al gemeld; hier alleen stil wachten. (Tot 22/8
        # kreeg dit geval ten onrechte de duel-tekst — "onderling duel"
        # terwijl het gewoon Ajax-Valencia was.)
        return Besluit("wedstrijddag", "wacht", data=data,
                       reden=f"{reden}, IR-vangnet heeft al gemeld")
    return Besluit("wedstrijddag", "tak_inline", ir, "Instant Result",
                   flow="ir", reden=reden, data=data)
