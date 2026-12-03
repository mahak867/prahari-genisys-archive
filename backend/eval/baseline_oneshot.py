"""One-shot LLM baseline: the SAME model as PRAHARI (config MODEL), ONE prompt with the alert, the context and ALL case
events, asking directly for {verdict, severity, facts:[{claim, cited_event_ids}], techniques}.

No tools, no planner, no Challenger, no citation validator, no untrusted-text delimiters, no injection detector: this is the
"typical LLM SOC copilot" PRAHARI is measured against.  Uses llm.chat_json (disk cache / replay apply).

If the case is too large for the char budget it is truncated *fairly*: first each raw line is shortened (uniformly), then
events are dropped by even subsampling over time (never by relevance).  Dropped event ids still exist in the case window,
so the model citing one of them is still a valid citation; everything is recorded in result.meta["truncation"].
"""
from __future__ import annotations

import json
import time
from typing import Any

from prahari.config import Config, load_config
from prahari.llm import LLM

from .contract import VERDICTS, SEVERITIES, Case, FactRec, SystemResult

MAX_PROMPT_CHARS = 450_000       # ~110k tokens; well inside the model context, bounded for cost
RAW_STEPS = (600, 300, 160, 100)

SYSTEM_PROMPT = (
    "You are a senior SOC analyst. You receive ONE security alert, its organisational context and ALL log events of the case "
    "(one JSON-ish line per event, each starting with its event_id). Decide whether the alert is a TRUE_POSITIVE, BENIGN or "
    "INCONCLUSIVE, give a severity P1 (critical) to P4 (informational), and list the key facts that support your verdict. "
    "Every fact MUST cite the event_ids it rests on, copied exactly from the log lines. Respond with ONE JSON object only:\n"
    '{"verdict": "TRUE_POSITIVE|BENIGN|INCONCLUSIVE", "severity": "P1|P2|P3|P4", '
    '"summary": "<2 sentences>", "facts": [{"claim": "<one atomic statement>", "cited_event_ids": ["ev-0001"]}], '
    '"techniques": ["T1078"]}'
)


def _fmt_event(e: dict[str, Any], raw_chars: int) -> str:
    raw = str(e.get("raw", ""))
    if len(raw) > raw_chars:
        raw = raw[:raw_chars] + "...[cut]"
    return f"{e['event_id']} | {e.get('time','')} | {e.get('source','')} | actor={e.get('actor','')} | ip={e.get('src_ip','')} | " \
           f"host={e.get('host','')} | {e.get('action','')} | {e.get('outcome','')} | {raw}"


def render_events(events: list[dict[str, Any]], budget: int) -> tuple[str, dict[str, Any]]:
    """Fair truncation: shorten raw uniformly, then subsample events evenly in time order. Returns (text, info)."""
    evs = sorted(events, key=lambda e: (e.get("time", ""), e["event_id"]))
    info: dict[str, Any] = {"events_total": len(evs), "events_included": len(evs), "raw_char_cap": None, "truncated": False,
                            "dropped_event_ids": 0}
    for cap in (None,) + RAW_STEPS:
        lines = [_fmt_event(e, cap or 10**9) for e in evs]
        if sum(len(l) + 1 for l in lines) <= budget:
            info["raw_char_cap"] = cap
            info["truncated"] = cap is not None
            return "\n".join(lines), info
    cap = RAW_STEPS[-1]
    lines = [_fmt_event(e, cap) for e in evs]
    total = sum(len(l) + 1 for l in lines)
    keep_frac = budget / total
    step = 1 / keep_frac
    kept, acc = [], 0.0
    for l in lines:
        acc += 1
        if acc >= step:
            kept.append(l)
            acc -= step
    info.update(raw_char_cap=cap, truncated=True, events_included=len(kept), dropped_event_ids=len(lines) - len(kept),
                subsample="even over time, every ~%.2fth event kept" % step)
    return "\n".join(kept), info


def build_messages(case: Case, run_idx: int, budget: int = MAX_PROMPT_CHARS) -> tuple[list[dict[str, str]], dict[str, Any]]:
    ev_text, info = render_events(case.events, budget)
    user = (
        f"ALERT:\n{json.dumps(case.alert, ensure_ascii=False, sort_keys=True)}\n\n"
        f"CONTEXT (CMDB slice, change tickets, HR travel, notes):\n{json.dumps(case.context, ensure_ascii=False, sort_keys=True)}\n\n"
        f"THREAT INTEL (simulated fixture):\n{json.dumps(case.ti, ensure_ascii=False, sort_keys=True)}\n\n"
        f"EVENTS ({info['events_included']} of {info['events_total']}), format: event_id | time | source | actor | ip | host | action | outcome | raw\n"
        f"{ev_text}\n\nAnswer with the JSON object only."
    )
    # run salt (run 0 unsalted): temperature 0 + the disk cache would otherwise return the identical response for every run index
    return [{"role": "system", "content": SYSTEM_PROMPT + (f"\n(eval run r{run_idx})" if run_idx > 0 else "")}, {"role": "user", "content": user}], info


def parse_response(obj: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Tolerant normalisation of the model JSON. Returns (clean, problems)."""
    problems = []
    verdict = str(obj.get("verdict", "")).strip().upper().replace(" ", "_")
    if verdict not in VERDICTS:
        problems.append(f"bad verdict {obj.get('verdict')!r}")
    sev = str(obj.get("severity", "")).strip().upper()
    if sev not in SEVERITIES:
        problems.append(f"bad severity {obj.get('severity')!r}")
    facts = []
    for i, f in enumerate(obj.get("facts") or [], 1):
        if not isinstance(f, dict):
            continue
        cites = f.get("cited_event_ids", f.get("cite", []))
        cites = [cites] if isinstance(cites, str) else [str(c) for c in (cites or [])]
        facts.append(FactRec(id=f"B{i}", claim=str(f.get("claim", "")).strip(), cite=cites))
    tech = obj.get("techniques") or []
    return {"verdict": verdict, "severity": sev, "facts": facts, "summary": str(obj.get("summary", "")),
            "techniques": [str(t) for t in tech] if isinstance(tech, list) else []}, problems


def run_baseline(case: Case, run_idx: int = 0, cfg: Config | None = None, llm: LLM | None = None) -> SystemResult:
    cfg = cfg or load_config()
    llm = llm or LLM(cfg)
    msgs, info = build_messages(case, run_idx)
    t0 = time.monotonic()
    try:
        obj = llm.chat_json(msgs, model=cfg.model)
    except Exception as e:   # LLMError, ReplayMiss, ...
        r = SystemResult.error_result("baseline", case.alert_id, run_idx, case.variant, f"{type(e).__name__}: {e}")
        r.meta["truncation"] = info
        return r
    dt = time.monotonic() - t0
    clean, problems = parse_response(obj if isinstance(obj, dict) else {})
    res = SystemResult(
        system="baseline", alert_id=case.alert_id, run=run_idx, variant=case.variant,
        status="ok" if not any(p.startswith("bad verdict") for p in problems) else "error",
        error="; ".join(problems), verdict=clean["verdict"], severity=clean["severity"], techniques=clean["techniques"],
        summary=clean["summary"], facts_raw=clean["facts"], facts_final=list(clean["facts"]),   # no validator: final == raw
        has_validator=False, has_challenger=False, injection_flagged=None, time_to_verdict_s=round(dt, 3),
        models_served=[llm.last_model or cfg.model], llm_calls_live=llm.calls_live, llm_calls_cached=llm.calls_cached,
        meta={"truncation": info, "parse_problems": problems, "prompt_chars": sum(len(m["content"]) for m in msgs)})
    return res
