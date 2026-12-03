"""Render case material for prompts. Log text is always wrapped by guard.untrusted."""
from __future__ import annotations

from typing import Any

from ..guard.untrusted import wrap_event
from ..schemas import Event


def compact_events(events: list[Event], cap: int = 110, flagged: set[str] | None = None) -> tuple[str, list[str]]:
    """Collapse long runs of near-identical events (keep first 3 + last 2 of each group). Returns (text, shown_ids)."""
    flagged = flagged or set()
    groups: dict[tuple, list[Event]] = {}
    order: list[tuple] = []
    for e in events:
        k = (e.source, e.action, e.outcome, e.actor, e.src_ip, e.host)
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(e)
    keep: dict[str, str] = {}
    omitted_note: dict[str, str] = {}
    for k in order:
        g = groups[k]
        if len(g) > 6:
            show = g[:3] + g[-2:]
            note = f"[... {len(g) - 5} similar events omitted between {g[2].event_id} and {g[-2].event_id}: {k[0]} {k[1]} {k[2]} actor={k[3]} src={k[4]} host={k[5]}]"
            omitted_note[g[3].event_id] = note        # emitted just before the first kept tail event
        else:
            show = g
        for e in show:
            keep[e.event_id] = e.event_id
    lines, shown = [], []
    for e in events:
        if e.event_id in omitted_note:
            lines.append(omitted_note[e.event_id])
        if e.event_id in keep and len(shown) < cap:
            lines.append(wrap_event(e, e.event_id in flagged))
            shown.append(e.event_id)
    if len(shown) >= cap and len(keep) > cap:
        lines.append(f"[... {len(keep) - cap} more events not shown; narrow the filter to see them]")
    return "\n".join(lines), shown


def render_result(tool: str, args: dict[str, Any], data: Any, flagged: set[str] | None = None, cap: int = 110) -> tuple[str, list[str]]:
    """One tool result as a prompt block. Returns (text, event_ids shown)."""
    head = f"### {tool} {args}"
    if not isinstance(data, dict):
        return f"{head}\n(no data)", []
    parts = [head]
    if "rows" in data:
        parts.append("aggregate rows (cite sample_event_ids): " + str(data["rows"]))
    evs = data.get("events") or []
    shown: list[str] = []
    if evs:
        txt, shown = compact_events(evs, cap, flagged)
        parts.append(f"{len(evs)} event(s)" + (f" of {data.get('total')}" if data.get("total", len(evs)) != len(evs) else "") + ":")
        parts.append(txt)
    other = {k: v for k, v in data.items() if k not in ("events", "rows", "total", "truncated")}
    if other:
        parts.append("result: " + str(other))
    elif not evs and "rows" not in data:
        parts.append("(no matching events)")
    return "\n".join(parts), shown
