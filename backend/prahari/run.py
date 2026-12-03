"""CLI + programmatic entry: python -m prahari.run <scenario|alert.json> [--provider gemini|replay] [--emit replays/<run>.jsonl]

    run_case(case, ...) -> result dict   (used by eval/run_eval.py and the server)
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from .audit import AuditChain, SignerClient
from .config import BACKEND_DIR, Config, load_config
from .events import Emitter
from .graph import CaseInput, Engine, Options
from .llm import LLM
from .policy import AutoApprover, QueueApprover, RejectAll, TimeoutApprover, load_policy
from .schemas import Alert, Event
from .tools import CaseStore, Cmdb, TiCache, load_events_jsonl

SCENARIOS = BACKEND_DIR / "data" / "scenarios"


def _flat_context(ctx: dict) -> tuple[dict, dict]:
    """eval alert 'context' -> (cmdb overlay incl. reference records, raw context for prompts)."""
    over = dict(ctx.get("cmdb") or {})
    for k, v in ctx.items():
        if k != "cmdb":
            over[k] = v
    return over, ctx


def load_case(arg: str) -> CaseInput:
    """`kesar` (a dir under data/scenarios), a scenario dir path, or an alert JSON (eval format {alert,context,ti,events})."""
    p = Path(arg)
    sdir = SCENARIOS / arg if (SCENARIOS / arg).is_dir() else (p if p.is_dir() else None)
    if sdir is not None:
        truth = yaml.safe_load((sdir / "truth.yaml").read_text("utf-8")) if (sdir / "truth.yaml").exists() else {}
        alert_d = (json.loads((sdir / "alert.json").read_text("utf-8")) if (sdir / "alert.json").exists() else truth.get("alert"))
        if not alert_d:
            raise SystemExit(f"{sdir}: no alert.json and no alert in truth.yaml")
        alert = Alert.model_validate(alert_d)   # only the alert is read from truth.yaml; labels are never used by the engine
        events = load_events_jsonl(sdir / "events.jsonl")
        supp = load_events_jsonl(sdir / "gap_fill.jsonl") if (sdir / "gap_fill.jsonl").exists() else []
        cmdb_d = yaml.safe_load((sdir / "cmdb.yaml").read_text("utf-8")) if (sdir / "cmdb.yaml").exists() else {}
        ti_d = json.loads((sdir / "ti_cache.json").read_text("utf-8")) if (sdir / "ti_cache.json").exists() else {}
        store = CaseStore(events, supp, (alert.window_start, alert.window_end))
        return CaseInput(alert, store, Cmdb(scenario_cmdb=cmdb_d), TiCache(cache=ti_d), {}, sdir.name)
    if not p.exists():
        raise SystemExit(f"not a scenario or file: {arg}")
    d = json.loads(p.read_text("utf-8"))
    alert = Alert.model_validate(d["alert"] if "alert" in d else {k: v for k, v in d.items() if k in Alert.model_fields})
    if "events" in d:
        events = [Event.model_validate(e) for e in d["events"]]
    elif d.get("events_path"):
        events = load_events_jsonl((p.parent / d["events_path"]))
    else:
        raise SystemExit("alert JSON needs 'events' or 'events_path'")
    over, ctx = _flat_context(d.get("context") or {})
    return CaseInput(alert, CaseStore(events, [], (alert.window_start, alert.window_end)), Cmdb(scenario_cmdb=over),
                     TiCache(cache=d.get("ti") or {}), ctx, d.get("scenario") or alert.alert_id)


def make_approver(kind: str, policy: dict):
    return {"auto": lambda: AutoApprover(policy), "none": RejectAll, "timeout": TimeoutApprover}[kind]()


def run_case(case: CaseInput, llm: Any, *, replay_path: str | Path | None = None, chain_path: str | Path | None = None,
             approver: Any = None, approval: str = "auto", signer: Any = None, options: Options | None = None,
             cfg: Config | None = None, listeners: list | None = None, sim: Any = None, run_id: str = "") -> dict[str, Any]:
    policy = load_policy()
    chain = AuditChain(chain_path, signer=signer, checkpoint_every=10) if chain_path else None
    em = Emitter(replay_path, chain)
    for fn in listeners or []:
        em.listeners.append(fn)
    pem = ""
    try:
        pem = (BACKEND_DIR / "signer" / "pubkey.pem").read_text() if signer else ""
    except OSError:
        pass
    em.meta(run_id=run_id or case.scenario, model=getattr(getattr(llm, "cfg", None), "model", "?"),
            date=datetime.now().isoformat(timespec="seconds"), case_id=case.alert.alert_id, detected_at=case.alert.time,
            pubkey_pem=pem, provider=getattr(getattr(llm, "cfg", None), "provider", "?"))
    eng = Engine(case, llm, em, approver or make_approver(approval, policy), policy, options, sim=sim,
                 model_challenger=(cfg.model_challenger if cfg and cfg.model_challenger != cfg.model else None))
    try:
        res = eng.run()
    finally:
        em.close()
    res["replay"] = str(replay_path) if replay_path else None
    res["chain"] = str(chain_path) if chain_path else None
    res["audit_entries"] = em._last_seq + 1
    return res


def _fmt_summary(r: dict[str, Any]) -> str:
    c, l, t = r["counts"], r["llm"], r["timing"]
    lines = [
        f"verdict        {r['verdict']} {r['severity']} (conf {r['confidence']})   failed={r['failed'] or '-'}",
        f"facts          final {c['facts_final']} | raw {c['facts_raw']} (valid raw {c['facts_valid_raw']}, raw citation validity {c['citation_validity_raw']}, "
        f"raw hallucinated-cite rate {c['hallucinated_citation_rate_raw']}) | post-validator validity {c['citation_validity_post']}",
        f"demotions      validator {c['validator_demotions']} | challenger {c['challenger_demotions']} | verdict changes {c['challenger_verdict_changes']}",
        f"hypotheses     {c['hypotheses_final']}",
        f"re-plans       {c['replans']}   evidence requests {c['evidence_requests']} (released {c['evidence_events_released']} events)",
        f"policy gate    allow {c['tool_calls_allowed']} | deny {c['rbac_denies']} (self-test {c['rbac_denies_selftest']}; by rule {c['denies_by_rule']})",
        f"injection      flagged events {c['injection_flagged_events']}",
        f"actions        {c['actions']} proposed | auto {c['actions_auto']} | approved {c['approved']} | rejected {c['rejected']} | timeouts {c['approval_timeouts']} | "
        f"containment verified {c['containment_verified']} | disruptive without token {c['disruptive_without_token']}",
        f"timing         total {t['total_ms'] / 1000:.1f}s | time to verdict {(t['time_to_verdict_ms'] or 0) / 1000:.1f}s",
        f"llm            {l['calls']} calls ({l['cached']} cached, {l['parse_retries']} parse retries) | tokens in {l['prompt_tokens']} out {l['completion_tokens']} | "
        f"latency total {l['latency_ms_total'] / 1000:.1f}s p50 {l['latency_ms_p50']}ms max {l['latency_ms_max']}ms | models {l['models']}",
        f"audit chain    {r['audit_entries']} entries, verify {'OK' if r['chain_ok'] else r['chain_ok']}",
        f"replay         {r['replay']}   chain {r['chain']}",
        "path           " + " > ".join(r["trace"]),
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m prahari.run")
    ap.add_argument("case", help="scenario name (data/scenarios/<name>) or alert.json")
    ap.add_argument("--provider", choices=["gemini", "replay"], default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--emit", default=None, help="replay JSONL path (default replays/<run>.jsonl)")
    ap.add_argument("--approval", choices=["auto", "none", "timeout"], default="auto",
                    help="auto: eval/demo policy; none: reject all; timeout: simulate no human answer")
    ap.add_argument("--no-signer", action="store_true", help="skip signed checkpoints (default: signer process on)")
    ap.add_argument("--no-selftest", action="store_true")
    ap.add_argument("--no-compliance", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config()
    over = {k: v for k, v in (("provider", a.provider), ("model", a.model)) if v}
    if over:
        cfg = dataclasses.replace(cfg, **over)
    case = load_case(a.case)
    run_id = f"{case.scenario}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    replay = Path(a.emit) if a.emit else BACKEND_DIR / "replays" / f"{run_id}.jsonl"
    chain = replay.with_suffix(".chain.jsonl")
    for p in (chain, Path(str(chain) + ".lock")):
        if p.exists():
            p.unlink()
    signer = proc = None
    if not a.no_signer:
        import tempfile
        sock = str(Path(tempfile.mkdtemp()) / "signer.sock")
        proc = SignerClient.spawn(sock)
        signer = SignerClient(sock)
    opts = Options(rbac_selftest=not a.no_selftest, compliance=not a.no_compliance)
    t0 = time.monotonic()
    llm = LLM(cfg)
    try:
        res = run_case(case, llm, replay_path=replay, chain_path=chain, approval=a.approval, signer=signer, options=opts, cfg=cfg, run_id=run_id)
    finally:
        if proc:
            proc.terminate()
    res["run_id"] = run_id
    res["wall_s"] = round(time.monotonic() - t0, 1)
    res["provider"] = cfg.provider
    res["date"] = datetime.now().isoformat(timespec="seconds")
    out = replay.with_suffix(".result.json")
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), "utf-8")
    print(f"run {run_id} ({cfg.provider}, {cfg.model})")
    print(_fmt_summary(res))
    print(f"result         {out}")
    return 0 if not res["failed"] else 2


if __name__ == "__main__":
    sys.exit(main())
