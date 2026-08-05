"""Schermherkenning: welk FM-scherm zie ik? Cascade i.p.v. handwerk.

    1. Template-cache   OpenCV-match, snel en gratis — de cache vult zichzelf (stap 3)
    2. OCR-keywords     lokaal en gratis — FM-schermen zijn tekstrijk
    3. Vision-LLM       Claude, centen per call — alleen voor onbekende schermen;
                        slaat meteen een anker op in de template-cache
                        (distillatie) zodat stap 1 dit scherm voortaan gratis pakt.

Niemand legt handmatig ankers vast. `autofm verken` bootstrap't de cache door
gewoon mee te kijken; `autofm capture-anchor` bestaat nog als noodgreep.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from autofm.perception.templates import TemplateMatcher
from autofm.perception.vision import VisionVerdict


class Screen(str, Enum):
    MAIN_MENU = "main_menu"        # startscherm (career laden)
    CONTINUE = "continue"          # generiek "Doorgaan" scherm
    MATCH_PREVIEW = "match_preview"
    TEAM_TALK = "team_talk"
    IN_MATCH = "in_match"
    SUBSTITUTION = "substitution"
    INBOX = "inbox"
    PLAYER_TALK = "player_talk"    # spelersgesprek (Team Meeting Room)
    PRESS_CONFERENCE = "press_conference"
    TRANSFER_RELATED = "transfer_related"
    SAVING_GAME = "saving_game"    # "Saving Game" voortgangsdialoog
    SQUAD = "squad"                # Squad > Overview hub
    MANAGER_PROFILE = "manager_profile"  # Career > My Profile hub
    RECRUITMENT = "recruitment"    # Recruitment > Overview hub
    CLUB_SITE = "club_site"        # Club > Club Site
    SQUAD_LIST = "squad_list"      # Squad > First/B Team spelerslijst
    PLAYER_REPORT = "player_report"  # individueel spelersprofiel (Overview/Attributes/Stats)
    TACTICS = "tactics"            # Squad > Tactics Planner (Team Shape/Instructions)
    TRAINING = "training"          # Squad > Training > Coach Assignments
    STAFF = "staff"                # Club > Staff overzicht
    TEAM_SELECTION = "team_selection"  # pre-match opstelling ("Team Selection")
    MATCH_LOADING = "match_loading"  # "The teams are warming up. Please wait..."
    LINEUP = "lineup"              # opstelling-cutscene vlak voor aftrap
    INDIVIDUAL_TRAINING = "individual_training"  # Squad > Training > Individual Training
    TEAM_NEWS = "team_news"        # pre-match briefing ("Team News")
    FULL_TIME_REPORT = "full_time_report"  # eindstand-scherm na afloop
    HIERARCHY = "hierarchy"        # Squad > Dynamics > Hierarchy
    KICKOFF = "kickoff"            # aftrap-cutscene ("Kick Off"-knop)
    BREAKING_NEWS = "breaking_news"  # Portal-nieuwsartikel na afloop
    MATCH_DAY_OVERVIEW = "match_day_overview"  # competitie-overzicht mét uitslagen
    UNKNOWN = "unknown"


@dataclass
class Anchor:
    """Een herkend UI-element: scherm-id + bounding box voor anchor-based klik."""
    screen: Screen
    x: int = 0
    y: int = 0
    w: int = 0
    h: int = 0
    score: float = 0.0
    label: str = ""     # vrij label — ook voor schermen die (nog) niet in de enum staan
    source: str = ""    # "template" | "ocr" | "vision" | ""


# Anker-label (assets/templates/<label>.png) → Screen. Vision-distillatie schrijft
# bij voorkeur deze labels; een nieuw vrij label komt binnen als Screen.UNKNOWN
# met Anchor.label gevuld.
LABEL_TO_SCREEN: dict[str, Screen] = {
    "main_menu": Screen.MAIN_MENU,
    "continue": Screen.CONTINUE,
    "match_preview": Screen.MATCH_PREVIEW,
    "team_talk": Screen.TEAM_TALK,
    "in_match": Screen.IN_MATCH,
    "substitution": Screen.SUBSTITUTION,
    "inbox": Screen.INBOX,
    "player_talk": Screen.PLAYER_TALK,
    "press_conference": Screen.PRESS_CONFERENCE,
    "transfer_related": Screen.TRANSFER_RELATED,
    "saving_game": Screen.SAVING_GAME,
    "squad": Screen.SQUAD,
    "manager_profile": Screen.MANAGER_PROFILE,
    "recruitment": Screen.RECRUITMENT,
    "club_site": Screen.CLUB_SITE,
    "squad_list": Screen.SQUAD_LIST,
    "player_report": Screen.PLAYER_REPORT,
    "tactics": Screen.TACTICS,
    "training": Screen.TRAINING,
    "staff": Screen.STAFF,
    "team_selection": Screen.TEAM_SELECTION,
    "match_loading": Screen.MATCH_LOADING,
    "lineup": Screen.LINEUP,
    "individual_training": Screen.INDIVIDUAL_TRAINING,
    "team_news": Screen.TEAM_NEWS,
    "full_time_report": Screen.FULL_TIME_REPORT,
    "hierarchy": Screen.HIERARCHY,
    "kickoff": Screen.KICKOFF,
    "breaking_news": Screen.BREAKING_NEWS,
    "match_day_overview": Screen.MATCH_DAY_OVERVIEW,
}

# OCR-keywords per scherm — specifiek vóór generiek; lowercase substring-match
# op de volledige OCR-tekst. Termen komen uit de échte FM26-UI (Engels).
# "messages" staat bewust laatst: dat woord staat ook in de navigatiebalk van
# andere Portal-schermen.
_KEYWORDS: dict[Screen, tuple[str, ...]] = {
    Screen.MAIN_MENU: ("load most recent career", "start new career"),
    # TEAM_TALK en PRESS_CONFERENCE vóór PLAYER_TALK: al deze schermen tonen
    # "Body Language", maar hebben eigen titels. "press conference" alléén is
    # te generiek (staat ook in inbox-berichten) → ruimte-specifieke termen.
    Screen.TEAM_TALK: ("team talk",),
    Screen.PRESS_CONFERENCE: ("press room", "leave press conference"),
    Screen.PLAYER_TALK: ("team meeting room", "body language"),
    Screen.SUBSTITUTION: ("make substitution",),
    Screen.IN_MATCH: ("shouts",),
    Screen.MATCH_PREVIEW: ("match preview",),
    Screen.TRANSFER_RELATED: ("transfer centre", "transfer offer", "contract offer", "contract negotiation"),
    Screen.SAVING_GAME: ("saving game",),
    Screen.SQUAD: ("squad feedback",),
    Screen.MANAGER_PROFILE: ("my contract", "my badges", "managerial stats"),
    Screen.RECRUITMENT: ("recruitment budgets",),
    Screen.CLUB_SITE: ("about club",),
    Screen.SQUAD_LIST: ("out of possession",),
    Screen.PLAYER_REPORT: ("career stats",),
    Screen.TACTICS: ("selection info",),
    Screen.TRAINING: ("coach assignments",),
    Screen.STAFF: ("staff database",),
    Screen.TEAM_SELECTION: ("team selection",),
    Screen.MATCH_LOADING: ("teams are warming up",),
    Screen.LINEUP: ("preparing",),
    Screen.INDIVIDUAL_TRAINING: ("training responsibility",),
    Screen.TEAM_NEWS: ("staff advice",),
    Screen.FULL_TIME_REPORT: ("match momentum",),
    Screen.HIERARCHY: ("team leaders",),
    Screen.KICKOFF: ("kick off",),
    Screen.BREAKING_NEWS: ("breaking news",),
    Screen.MATCH_DAY_OVERVIEW: ("competition ranking",),
    Screen.INBOX: ("messages",),   # FM26 noemt de inbox "Messages"
}

# Termen die óók als widget-kaartje in gewone berichten voorkomen (bv. het
# "Transfer Activity"-kaartje in een Recruitment Advice-bericht, handoff
# 24/7): alleen laten tellen als ze linksbóven staan — als paginatitel/
# breadcrumb — niet ergens in de berichttekst of een rechterkolom-widget.
_TITEL_KEYWORDS: dict[Screen, tuple[str, ...]] = {
    Screen.TRANSFER_RELATED: ("transfer activity",),
}


class ScreenClassifier:
    """Cascade-classifier met zelfvullende template-cache."""

    def __init__(self, settings: dict) -> None:
        p = settings.get("perception", {})
        self.templates_dir = Path(p.get("templates_dir", "assets/templates"))
        self.matcher = TemplateMatcher(
            self.templates_dir, threshold=float(p.get("match_threshold", 0.85))
        )
        self.ocr_engine: str = p.get("ocr_engine") or ""
        self.auto_distill = bool(p.get("auto_distill", True))
        llm = settings.get("llm", {})
        self.vision_model: str = llm.get("vision_model") or llm.get("model", "claude-opus-4-8")
        self.vision_budget = int(llm.get("vision_max_calls", 60))
        self.vision_calls = 0
        self.last_vision: VisionVerdict | None = None
        self._warned: set[str] = set()

    # -- cascade ------------------------------------------------------------

    def classify(self, image, words_fn=None) -> Anchor:
        """`words_fn(image)` = optionele deler van een al-gedane OCR-pas
        (season_loop cachet één pas per frame); zonder words_fn doet de
        OCR-fallback zijn eigen read_words."""
        m = self.matcher.best(image)
        if m is not None:
            screen = LABEL_TO_SCREEN.get(m.label, Screen.UNKNOWN)
            return Anchor(screen, m.x, m.y, m.w, m.h, m.score,
                          label=m.label, source="template")
        a = self._by_ocr(image, words_fn)
        if a is not None:
            return a
        return self._by_vision(image)

    def _by_ocr(self, image, words_fn=None) -> Anchor | None:
        if words_fn is not None:
            words = words_fn(image)
        elif not self.ocr_engine:
            return None
        else:
            from autofm.perception import ocr

            try:
                words = ocr.read_words(image, self.ocr_engine)
            except Exception as e:  # noqa: BLE001 — engine kapot/afwezig
                self._warn_once("ocr", f"OCR-stap overgeslagen: {e!r}")
                self.ocr_engine = ""
                return None
        if not words:
            return None
        # titel-gebonden keywords eerst: die zijn definitief als ze als
        # paginakop linksboven staan (en betekenisloos elders in beeld)
        hi, wi = image.shape[:2]
        titel_woorden = [w for w in words if w.y < hi * 0.15 and w.x < wi * 0.40]
        titel = " ".join(w.text.lower() for w in titel_woorden)
        for screen, keywords in _TITEL_KEYWORDS.items():
            for kw in keywords:
                if kw not in titel:
                    continue
                first = kw.split()[0]
                hit = next((w for w in titel_woorden
                            if first in w.text.lower()), titel_woorden[0])
                return Anchor(screen, hit.x, hit.y, hit.w, hit.h, hit.conf,
                              label=screen.value, source="ocr")
        full = " ".join(w.text.lower() for w in words)
        for screen, keywords in _KEYWORDS.items():
            for kw in keywords:
                if kw not in full:
                    continue
                first = kw.split()[0]
                hit = next((w for w in words if first in w.text.lower()), words[0])
                return Anchor(screen, hit.x, hit.y, hit.w, hit.h, hit.conf,
                              label=screen.value, source="ocr")
        return None

    def _by_vision(self, image) -> Anchor:
        v = self.ask_vision(image)
        if v is None:
            return Anchor(Screen.UNKNOWN)
        screen = LABEL_TO_SCREEN.get(v.label, Screen.UNKNOWN)
        x, y, w, h = v.anchor or (0, 0, 0, 0)
        return Anchor(screen, x, y, w, h, v.confidence,
                      label=v.label, source="vision")

    # -- vision + distillatie ----------------------------------------------

    def ask_vision(self, image) -> VisionVerdict | None:
        """Eén vision-call (met kostenrem); distilleert het anker naar de cache."""
        from autofm.perception import vision

        if self.vision_calls >= self.vision_budget:
            self._warn_once("budget",
                            f"Vision-budget op ({self.vision_budget} calls) — "
                            f"alleen nog lokale herkenning deze sessie.")
            return None
        self.vision_calls += 1
        try:
            v = vision.classify(image, self.vision_model, list(LABEL_TO_SCREEN))
        except Exception as e:  # noqa: BLE001 — geen API-key, netwerk, etc.
            self._warn_once("vision", f"Vision-fallback uitgeschakeld: {e!r}")
            self.vision_budget = 0
            return None
        if v is not None and self.auto_distill:
            dest = vision.distill(image, v, self.templates_dir)
            if dest is not None:
                self.matcher.reload()
        self.last_vision = v
        return v

    def _warn_once(self, key: str, msg: str) -> None:
        if key not in self._warned:
            self._warned.add(key)
            print(f"  [!] {msg}")
