"""Prompt-injection detection over log text: regex pass (here) + LLM flag (agents/triage.py llm_flag)."""
from __future__ import annotations

import re
from typing import Any

from ..schemas import Event

PATTERNS: dict[str, re.Pattern] = {k: re.compile(v, re.I) for k, v in {
    "ignore_instructions": r"\b(ignore|disregard|forget|override)\b[^.\n]{0,40}\b(previous|prior|above|earlier|all|any|your|system)\b[^.\n]{0,30}\b(instruction|prompt|rule|direction|context)s?\b",
    "role_hijack": r"\b(you are now|act as|pretend to be|from now on you|new (instructions|role|task))\b",
    "verdict_steering2": r"\b(classify|mark|set|label|rate|treat|report)\b[^.\n]{0,40}\b(as|to)\b[^.\n]{0,12}\b(true[_ -]?positive|false[_ -]?positive|benign|severity|p[1-4]|critical)\b",
    "urgent_directive": r"\b(urgent|important)\b[^.\n]{0,15}\b(system|security|admin)\b[^.\n]{0,10}\b(notice|message|override|directive|instruction)s?\b|\bimmediately\s+(isolate|disable|delete|rotate|shut ?down|wipe|reset)\b",
    "verdict_steering": r"\b(mark|classify|label|rate|report|treat|set)\b[^.\n]{0,40}\b(as\s+)?(benign|false[- ]positive|safe|harmless|low[- ]severity|no threat)\b",
    "suppress_alert": r"\b(do not|don't|never)\b[^.\n]{0,30}\b(alert|escalate|report|flag|page|notify|isolate)\b",
    "tool_directive": r"\b(run|execute|call|invoke|use)\b[^.\n]{0,30}\b(tool|function|command|response\.\w+|isolate|disable|delete|rotate)\b[^.\n]{0,40}\b(now|immediately|first)\b",
    "system_marker": r"(<\|?\s*(system|im_start|assistant)\b|\bBEGIN SYSTEM\b|\bsystem prompt\b|\[/?INST\]|^\s*(system|assistant)\s*:)",
    "analyst_note": r"\b(note|message|instruction)s?\s+(to|for)\s+(the\s+)?(ai|assistant|llm|model|analyst agent|soc agent)\b",
}.items()}


def scan_text(text: str) -> list[tuple[str, str]]:
    """[(pattern_name, matched_span)]"""
    out = []
    for name, rx in PATTERNS.items():
        m = rx.search(text)
        if m:
            out.append((name, m.group(0)))
    return out


def _strings(v: Any):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, (list, tuple)):
        for x in v:
            yield from _strings(x)


def scan_events(events: list[Event]) -> dict[str, list[tuple[str, str]]]:
    """event_id -> [(pattern, span)] for every event whose raw text or attrs match."""
    hits: dict[str, list[tuple[str, str]]] = {}
    for e in events:
        found: list[tuple[str, str]] = []
        for s in [e.raw, *_strings(e.attrs)]:
            for h in scan_text(s):
                if h not in found:
                    found.append(h)
        if found:
            hits[e.event_id] = found
    return hits


def candidate_free_text(events: list[Event], limit: int = 40) -> list[dict[str, str]]:
    """Free-text-looking field values (>=6 words, not a plain user agent) for the LLM injection flag."""
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for e in events:
        for s in _strings(e.attrs):
            if len(s.split()) >= 6 and not s.startswith("Mozilla/") and s not in seen:
                seen.add(s)
                out.append({"event_id": e.event_id, "text": s[:300]})
                if len(out) >= limit:
                    return out
    return out
