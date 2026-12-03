"""Deterministic reading of TRUSTED case context (change tickets, HR travel, scheduled jobs, notes).

Code, not an LLM: it checks whether a trusted record covers the alert's entities AND time, and whether the context itself
declares missing telemetry. The result is shown to the Planner/Challenger as code-computed reference (like TI scores),
so a benign explanation backed by a ticket can be cited without a log line, and a missing-telemetry statement cannot be ignored.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Iterable

_WIN = re.compile(r"(?:(\d{4}-\d{2}-\d{2})\s+)?(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})")
_TEL_GAP = re.compile(
    r"(telemetry|heartbeat|agent|forwarders?|collector|logging|logs?|edr|sensor)\b[^.;\n]{0,60}"
    r"\b(missing|lost|down|offline|not report\w*|has not reported|outage|stopped|silent|unavailable)\b"
    r"|\b(outage|went offline|has not reported|no telemetry)\b", re.I)


def _strs(v: Any) -> Iterable[str]:
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strs(x)
    elif isinstance(v, (list, tuple)):
        for x in v:
            yield from _strs(x)


def _t(s: str) -> datetime | None:
    try:
        return datetime.fromisoformat(s)
    except (ValueError, TypeError):
        return None


def _in_window(when: datetime | None, window: str) -> bool | None:
    """True/False when the window text is parseable (`[YYYY-MM-DD ]HH:MM-HH:MM`, optionally `daily`), None when not."""
    if when is not None and re.search(r"business\s+hours|working\s+hours", window or "", re.I):
        return when.weekday() < 5 and 9 * 60 <= when.hour * 60 + when.minute <= 18 * 60      # generic office-hours reading
    m = _WIN.search(window or "")
    if not m or when is None:
        return None
    date, h0, m0, h1, m1 = m.groups()
    a, b = int(h0) * 60 + int(m0), int(h1) * 60 + int(m1)
    cur = when.hour * 60 + when.minute
    if date and not re.search(r"daily", window, re.I) and when.strftime("%Y-%m-%d") != date:
        return False
    return a <= cur <= b


def context_matches(context: dict, alert: dict, events: list | None = None) -> list[dict[str, Any]]:
    """Trusted records that cover the alert: [{kind, id, summary, entity_match, time_match, statement}]."""
    ents = alert.get("entities") or {}
    names = {x.lower() for k in ("user", "ip", "host") for x in ents.get(k, [])}
    for e in events or []:
        names |= {x.lower() for x in (getattr(e, "actor", ""), getattr(e, "src_ip", ""), getattr(e, "host", "")) if x}
    when = _t(alert.get("time", ""))
    out: list[dict[str, Any]] = []
    for key in ("change_tickets", "backup_jobs", "scheduled_jobs", "maintenance"):
        for rec in context.get(key) or []:
            if not isinstance(rec, dict):
                continue
            em = sorted({s for s in _strs(rec) if s.lower() in names})
            win = str(rec.get("window") or rec.get("time") or "")
            if rec.get("time") and not rec.get("window"):
                m = re.match(r"(\d{1,2}):(\d{2})", win)
                tm = None
                if m and when is not None:
                    tm = abs((when.hour * 60 + when.minute) - (int(m.group(1)) * 60 + int(m.group(2)))) <= 90
            else:
                tm = _in_window(when, win)
            if not em:
                continue
            rid = str(rec.get("id") or rec.get("job") or key)
            ok = f"within its window '{win}'" if tm else (f"OUTSIDE its window '{win}'" if tm is False else f"not comparable to its window '{win}' (not parseable)")
            out.append({"kind": key, "id": rid, "summary": rec.get("summary") or rec.get("job") or "", "entity_match": em,
                        "time_match": tm, "statement": f"Trusted record {rid} ({rec.get('summary') or key}) names {', '.join(em)}; alert time {alert.get('time')} is {ok}."})
    for rec in context.get("hr_travel") or []:
        if not isinstance(rec, dict) or str(rec.get("user", "")).lower() not in names:
            continue
        d = when.strftime("%Y-%m-%d") if when else ""
        tm = (rec.get("from_date", "") <= d <= rec.get("to_date", "")) if d and rec.get("from_date") and rec.get("to_date") else None
        out.append({"kind": "hr_travel", "id": str(rec.get("ticket", "hr_travel")), "summary": f"approved travel to {rec.get('destination', '?')}",
                    "entity_match": [rec["user"]], "time_match": tm,
                    "statement": f"HR travel record {rec.get('ticket')}: {rec['user']} travelling to {rec.get('destination')} {rec.get('from_date')}..{rec.get('to_date')}; alert date {d} is {'within' if tm else 'OUTSIDE' if tm is False else 'of unknown relation to'} that period."})
    return out


def telemetry_gaps(context: dict, alert: dict) -> list[str]:
    """Statements in trusted notes / the alert title that declare telemetry missing (agent offline, forwarder outage...)."""
    texts = [t for t in _strs(context.get("notes") or [])] + [str(alert.get("title", ""))]
    return [t for t in texts if _TEL_GAP.search(t)]
