"""LLM-oordeel voor grijze beslissingen (team-talk, persco, twijfel-wissels).

Het stijlprofiel (vooral `filosofie`) gaat als systeemprompt mee; guardrails
worden ná het antwoord hard afgedwongen — de LLM mag ze niet overschrijven.
"""
from __future__ import annotations


def judge(style: dict, situation: str, options: list[str]) -> str:
    """Kies de meest 'Richard' optie gegeven de situatie. STUB.

    Implementatie (Fase 4): anthropic-client, model uit settings, systeemprompt
    = style['filosofie'] + relevante velden; valideer dat het antwoord een van
    `options` is en geen guardrail breekt.
    """
    raise NotImplementedError("LLM-oordeel nog te implementeren (Fase 4).")
