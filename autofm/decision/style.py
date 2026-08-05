"""Regelmotor op basis van het stijlprofiel.

Deterministische beslissingen die geen LLM nodig hebben. De grijze gevallen
gaan naar decision/llm.py, altijd begrensd door de guardrails uit het profiel.

Wat hier zit, spiegelt config/stijlprofiel.yaml 1-op-1:
  * mentaliteit per scoreverloop
  * extra aanvaller pas vanaf een minuut, en alleen bij achter/gelijk
  * blessure = altijd direct wisselen
  * conditie-gedreven wissels met minuut-/aantal-grenzen
  * wie je inbrengt (talent vs. beste speler) hangt van de stand af
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MatchState:
    minute: int
    score_diff: int                          # eigen doelpunten - tegen
    tired_players: list[str] = field(default_factory=list)    # onder conditiedrempel
    injured_players: list[str] = field(default_factory=list)  # net geblesseerd
    subs_made: int = 0


def desired_mentality(style: dict, st: MatchState) -> str:
    m = style["mentaliteit"]
    if st.score_diff < 0 and st.minute >= 75:
        return m["laatste_15_min_achterstand"]
    if st.score_diff < 0:
        return m["bij_achterstand"]
    if st.score_diff > 0:
        return m["bij_voorsprong"]
    return m["default"]


def should_bring_extra_attacker(style: dict, st: MatchState) -> bool:
    """Extra spits / omschakeling naar de alternatieve formatie?

    Alleen vanaf de ingestelde minuut, en alleen als we niet voor staan.
    """
    m = style["mentaliteit"]
    if st.minute < m["extra_aanvaller_vanaf_minuut"]:
        return False
    if m["extra_aanvaller_alleen_als"] == "achter_of_gelijk":
        return st.score_diff <= 0
    return True


def forced_substitutions(style: dict, st: MatchState) -> list[str]:
    """Wissels die los van alle drempels altijd moeten: blessures."""
    if style["wissels"].get("blessure_direct", True):
        return list(st.injured_players)
    return []


def substitution_candidates(style: dict, st: MatchState) -> list[str]:
    """Conditie-gedreven kandidaten (exclusief blessures, die zijn 'forced').

    Respecteert max wissels, minimum-minuut en de nooit-wisselen-lijst.
    """
    w = style["wissels"]
    if st.subs_made >= w["max_per_wedstrijd"] or st.minute < w["niet_voor_minuut"]:
        return []
    nooit = set(w.get("nooit_wisselen", []))
    return [p for p in st.tired_players if p not in nooit]


def replacement_policy(style: dict, st: MatchState) -> str:
    """Wie breng je in: 'talenten_minuten_geven' of 'beste_spelers'?

    Hangt af van de stand (talentenbeleid in het profiel).
    """
    tb = style["wissels"]["talentenbeleid"]
    if st.score_diff > 0:
        return tb["bij_voorsprong"]
    if st.score_diff < 0:
        return tb["bij_achterstand"]
    return tb["bij_gelijk"]
