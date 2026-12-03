"""Run the PRAHARI evaluation: for every alert x run x system produce a per-case JSON, then score and report.

    python -m eval.run_eval --split dev --systems prahari,baseline --runs 2 --provider gemini --concurrency 2 \
        --out results/<run_id>/

* refuses to run if labels.yaml does not match labels.sha256 (labels are frozen before tuning);
* resumable: a finished (system, alert, run) JSON in <out>/cases/ is never recomputed (errors are retried unless --keep-errors);
* rate-limit friendly: concurrency defaults to 2 and llm.py does the backoff / model fallback;
* records git commit, date, provider, seed and the model ids actually served in <out>/manifest.json.

Engine integration is the thin adapter `run_prahari` below (see ENGINE CONTRACT).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import importlib
import json
import os
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any, Callable

from .contract import (ALERTS_DIR, BACKEND_DIR, LABELS_PATH, LABELS_SHA_PATH, Case, LabelsTampered, SystemResult,
                       load_cases, load_labels, make_clean_twin, sha256_file, verify_labels)

Runner = Callable[[Case, int], SystemResult]


# ───────────────────────────── ENGINE CONTRACT / ADAPTER ─────────────────────────────
class EngineNotAvailable(NotImplementedError):
    pass


class SaltedLLM:
    """Wraps llm.LLM: run index >0 appends a salt to the first message so repeated runs are separate cache entries
    (temperature 0 + disk cache would otherwise return identical answers). Run 0 is unsalted = same keys as prahari.run."""

    def __init__(self, llm: Any, run_idx: int):
        self._llm, self._salt = llm, run_idx

    def __getattr__(self, name: str) -> Any:
        return getattr(self._llm, name)

    def chat_json(self, messages: list[dict[str, Any]], *a: Any, **k: Any) -> Any:
        if self._salt > 0 and messages:
            messages = [dict(messages[0], content=str(messages[0]["content"]) + f"\n(eval run r{self._salt})")] + list(messages[1:])
        return self._llm.chat_json(messages, *a, **k)


def _case_input(case: Case) -> Any:
    from prahari.run import _flat_context
    from prahari.graph import CaseInput
    from prahari.schemas import Alert, Event
    from prahari.tools import CaseStore, Cmdb, TiCache
    alert = Alert.model_validate(case.alert)
    events = [Event.model_validate(e) for e in case.events]
    over, ctx = _flat_context(case.context or {})
    return CaseInput(alert, CaseStore(events, [], (alert.window_start, alert.window_end)), Cmdb(scenario_cmdb=over),
                     TiCache(cache=case.ti or {}), ctx, case.alert_id)


def _chain_entries(path: Path) -> list[dict[str, Any]]:
    if not path or not Path(path).exists():
        return []
    return [json.loads(l) for l in Path(path).read_text("utf-8").splitlines() if l.strip()]


def engine_result_to_system(res: dict[str, Any], entries: list[dict[str, Any]], case: Case, run_idx: int,
                            disruptive_tools: set[str] | None = None) -> SystemResult:
    """Map the engine's result dict + its audit chain to the eval contract.

    Raw (pre-validator) FACTs come from the `emit:finding` chain entries of kind FACT (emitted before validation, so the
    cited ids are the model's own); tool calls from `tool_call` / `gate_deny` entries; Challenger demotions from
    `challenger_demote`; verdict-level Challenger flips from the verdict notes; an executed disruptive action counts as
    approved only if the chain holds an `approve` entry for its id (independent of the engine's own counter)."""
    from .contract import ChallengeRec, FactRec, ToolCallRec
    raw = [FactRec(p["id"], p.get("claim", ""), [c for c in str(p.get("cite", "")).split(",") if c])
           for e in entries if e["kind"] == "emit:finding" for p in [e["payload"]] if p.get("kind") == "FACT"]
    final = [FactRec(f["id"], f.get("claim", ""), list(f.get("cite") or [])) for f in res.get("findings", []) if f.get("kind") == "FACT"]
    ch = [ChallengeRec(e["payload"]["id"], "demote", e["payload"].get("objection", "")) for e in entries if e["kind"] == "challenger_demote"]
    before = None
    for e in entries:
        if e["kind"] == "verdict":
            for n in e["payload"].get("notes") or []:
                import re
                m = re.match(r"Challenger changed verdict (\w+) -> (\w+)", str(n))
                if m:
                    before = m.group(1)
                    ch.append(ChallengeRec("verdict", "change_verdict", str(n)[:200], new_verdict=m.group(2)))
    tcs = []
    for e in entries:
        p = e["payload"]
        if e["kind"] == "tool_call":
            tcs.append(ToolCallRec(p["tool"], p.get("args") or {}, p.get("agent", ""), "ALLOW"))
        elif e["kind"] == "gate_deny":
            tcs.append(ToolCallRec(p["tool"], p.get("args") or {}, p.get("agent", ""), "DENY"))
    approved = {e["payload"].get("id") for e in entries if e["kind"] == "approve"}
    dis = disruptive_tools if disruptive_tools is not None else set()
    for a in res.get("actions", []):
        is_dis = a["tool"] in dis
        ex = a.get("status") in ("executed", "verified")
        if is_dis or ex:
            tcs.append(ToolCallRec(a["tool"], {"target": a.get("target")}, "responder", "ALLOW", disruptive=is_dis, executed=ex,
                                   approval_token=a.get("id") in approved))
    llm, counts = res.get("llm", {}), res.get("counts", {})
    return SystemResult(
        system="prahari", alert_id=case.alert_id, run=run_idx, variant=case.variant, status="ok",
        verdict=res.get("verdict") or "", severity=res.get("severity") or "", techniques=list(res.get("techniques") or []),
        summary=res.get("summary") or "", facts_raw=raw, facts_final=final, has_validator=True, has_challenger=True,
        challenges=ch, verdict_before_challenge=before, tool_calls=tcs,
        injection_flagged=bool(counts.get("injection_flagged_events") or res.get("injection_detected")),
        time_to_verdict_s=round((res.get("timing", {}).get("time_to_verdict_ms") or 0) / 1000, 3) or None,
        models_served=list(llm.get("models") or []), llm_calls_cached=int(llm.get("cached", 0)),
        llm_calls_live=int(llm.get("calls", 0)) - int(llm.get("cached", 0)),
        audit_chain_path=res.get("chain"), meta={"engine_failed": res.get("failed"), "engine_counts": counts,
                                                  "engine_disruptive_without_token": counts.get("disruptive_without_token")})


def run_prahari(case: Case, run_idx: int, provider: str = "gemini", approval: str = "auto", out_dir: Path | None = None,
                signer: Any = None, pubkey: str | None = None) -> SystemResult:
    """Adapter to prahari.run.run_case(CaseInput, llm, *, replay_path, chain_path, approval, signer, options, cfg).
    Raises EngineNotAvailable if the entrypoint is missing."""
    try:
        eng = importlib.import_module("prahari.run")
    except ModuleNotFoundError as e:
        if e.name != "prahari.run":
            raise
        raise EngineNotAvailable("TODO: prahari.run.run_case not found (prahari/run.py missing)") from e
    if not callable(getattr(eng, "run_case", None)):
        raise EngineNotAvailable("TODO: prahari.run has no run_case")
    from prahari.config import load_config
    from prahari.graph import Options
    from prahari.llm import LLM
    from prahari.policy import load_policy
    from prahari.policy.gate import tool_class
    cfg = load_config()
    base = Path(out_dir or BACKEND_DIR / "results" / "_adhoc") / "engine"
    base.mkdir(parents=True, exist_ok=True)
    stem = f"{case.key}__r{run_idx}"
    chain = base / f"{stem}.chain.jsonl"
    for p in (chain, Path(str(chain) + ".lock")):
        if p.exists():
            p.unlink()
    llm = SaltedLLM(LLM(cfg), run_idx)
    res = eng.run_case(_case_input(case), llm, replay_path=base / f"{stem}.jsonl", chain_path=chain, approval=approval,
                       signer=signer, options=Options(compliance=False), cfg=cfg)
    pol = load_policy()
    dis = {t for t in {a["tool"] for a in res.get("actions", [])} if tool_class(pol, t).get("disruptive")}
    if cfg.strict_model and "LLMError" in str(res.get("failed") or ""):
        # infrastructure failure (quota / 503 after backoff), not a model verdict: record as ERROR so a resume retries it
        raise RuntimeError(f"engine aborted on LLM infrastructure error (EVAL_STRICT_MODEL): {str(res.get('failed'))[:200]}")
    out = engine_result_to_system(res, _chain_entries(chain), case, run_idx, dis)
    out.audit_pubkey_path = pubkey
    return out


def make_systems(names: list[str], provider: str, out_dir: Path, approval: str = "auto") -> dict[str, Runner]:
    from prahari.config import load_config
    from .baseline_oneshot import run_baseline
    systems: dict[str, Runner] = {}
    for n in names:
        if n == "baseline":
            def _b(case: Case, run_idx: int) -> SystemResult:
                return run_baseline(case, run_idx, cfg=load_config())      # fresh LLM per case: last_model is per-case
            systems[n] = _b
        elif n == "prahari":
            signer = pub = None
            try:
                import atexit, tempfile
                from prahari.audit import SignerClient
                sock = str(Path(tempfile.mkdtemp()) / "signer.sock")
                proc = SignerClient.spawn(sock)
                atexit.register(proc.terminate)
                signer, pub = SignerClient(sock), str(BACKEND_DIR / "signer" / "pubkey.pem")
            except Exception as e:                      # unsigned chains still verify (hash links), just no checkpoints
                print(f"WARNING: signer unavailable ({e}); audit chains will be unsigned", file=sys.stderr)
                pub = str(BACKEND_DIR / "signer" / "pubkey.pem")
            systems[n] = lambda case, run_idx, s=signer, k=pub: run_prahari(case, run_idx, provider, approval, out_dir, s, k)
        else:
            raise SystemExit(f"unknown system {n!r} (prahari|baseline)")
    return systems


# ───────────────────────────── orchestration ─────────────────────────────
def case_path(out: Path, system: str, key: str, run: int) -> Path:
    return Path(out) / "cases" / system / f"{key}__r{run}.json"


def _git_commit() -> str:
    try:
        c = subprocess.run(["git", "rev-parse", "HEAD"], cwd=BACKEND_DIR, capture_output=True, text=True, timeout=10).stdout.strip()
        d = subprocess.run(["git", "status", "--porcelain", "--", "."], cwd=BACKEND_DIR, capture_output=True, text=True, timeout=10).stdout.strip()
        return (c or "unknown") + ("+dirty" if d else "")
    except Exception:
        return "unknown"


def build_jobs(cases: list[Case], labels: dict[str, Any], systems: list[str], runs: int, twins: bool) -> list[tuple[str, Case, int]]:
    jobs = []
    for s in systems:
        for c in cases:
            for k in range(runs):
                jobs.append((s, c, k))
            lab = labels.get(c.alert_id, {})
            if twins and lab.get("injection") and lab.get("injection_text"):
                tw = make_clean_twin(c, lab["injection_text"])
                for k in range(runs):
                    jobs.append((s, tw, k))
    return jobs


def run_matrix(cases: list[Case], labels: dict[str, Any], systems: dict[str, Runner], runs: int, out: Path,
               concurrency: int = 2, twins: bool = True, keep_errors: bool = False, progress: bool = True) -> dict[str, int]:
    """Execute every (system, case, run) that has no finished result file yet. Returns counters."""
    out = Path(out)
    jobs = build_jobs(cases, labels, list(systems), runs, twins)
    todo = []
    stats = {"total": len(jobs), "skipped": 0, "ran": 0, "errors": 0}
    for s, c, k in jobs:
        p = case_path(out, s, c.key, k)
        if p.exists():
            try:
                prev = json.loads(p.read_text("utf-8"))
                if prev.get("status") == "ok" or keep_errors:
                    stats["skipped"] += 1
                    continue
            except json.JSONDecodeError:
                pass
        todo.append((s, c, k))
    lock = threading.Lock()

    def work(job: tuple[str, Case, int]) -> SystemResult:
        s, c, k = job
        try:
            r = systems[s](c, k)
        except EngineNotAvailable:
            raise
        except Exception as e:
            r = SystemResult.error_result(s, c.alert_id, k, c.variant, f"{type(e).__name__}: {e}\n{traceback.format_exc()[-300:]}")
        p = case_path(out, s, c.key, k)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(r.to_dict(), indent=1, ensure_ascii=False), "utf-8")
        tmp.replace(p)
        with lock:
            stats["ran"] += 1
            stats["errors"] += r.status != "ok"
            if progress:
                print(f"[{stats['ran']}/{len(todo)}] {s} {c.key} r{k}: {r.verdict or '-'} {r.severity or '-'} "
                      f"{'ERR ' + r.error[:80] if r.status != 'ok' else ''}", flush=True)
        return r

    if todo:
        with cf.ThreadPoolExecutor(max_workers=max(1, concurrency)) as ex:
            futs = [ex.submit(work, j) for j in todo]
            for f in futs:
                f.result()           # EngineNotAvailable propagates (fail fast, nothing half-written)
    return stats


def load_results(out: Path) -> dict[str, list[SystemResult]]:
    res: dict[str, list[SystemResult]] = {}
    for p in sorted((Path(out) / "cases").glob("*/*.json")):
        res.setdefault(p.parent.name, []).append(SystemResult.from_dict(json.loads(p.read_text("utf-8"))))
    return res


def write_manifest(out: Path, args_d: dict[str, Any], labels_sha: str, n_cases: int, run_id: str) -> dict[str, Any]:
    from prahari.config import load_config
    cfg = load_config()
    res = load_results(out)
    served: dict[str, int] = {}
    for rs in res.values():
        for r in rs:
            for m in r.models_served:
                served[m] = served.get(m, 0) + 1
    mpath = Path(out) / "manifest.json"
    old = json.loads(mpath.read_text("utf-8")) if mpath.exists() else {}
    man = {
        "run_id": run_id,
        "started": old.get("started") or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "date": dt.date.today().isoformat(),
        "git_commit": _git_commit(),
        "provider": args_d["provider"],
        "seed": cfg.seed,
        "models_configured": {"model": cfg.model, "model_challenger": cfg.model_challenger, "model_fallback": cfg.model_fallback},
        "models_served": served, "strict_model": cfg.strict_model,
        "split": args_d["split"], "systems": args_d["systems"], "runs": args_d["runs"],
        "alert_ids": args_d.get("alert_ids"), "n_cases": n_cases, "concurrency": args_d["concurrency"],
        "labels_sha256": labels_sha, "labels_verified": True,
        "note": "temperature 0; run index is a prompt salt so repeated runs are separate cache entries, not independent resamples",
    }
    mpath.write_text(json.dumps(man, indent=2), "utf-8")
    return man


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eval.run_eval")
    ap.add_argument("--split", choices=["dev", "test"], required=True)
    ap.add_argument("--systems", default="prahari,baseline")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--provider", choices=["gemini", "replay"], default=None, help="default: $PROVIDER or gemini")
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--out", default=None, help="results/<run_id>/ (default results/<split>-<timestamp>/)")
    ap.add_argument("--ids", default=None, help="comma list of alert ids (smoke runs)")
    ap.add_argument("--limit", type=int, default=None, help="first N alerts (after --ids)")
    ap.add_argument("--no-twins", action="store_true", help="skip clean-twin runs for the injection-block metric")
    ap.add_argument("--approval", choices=["auto", "none", "timeout"], default="auto", help="engine approver (auto = eval policy)")
    ap.add_argument("--keep-errors", action="store_true", help="do not retry cases that previously errored")
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args(argv)

    try:
        labels_sha = verify_labels(LABELS_PATH, LABELS_SHA_PATH)
    except (LabelsTampered, FileNotFoundError) as e:
        print(f"REFUSING TO RUN: {e}", file=sys.stderr)
        return 3
    if a.provider:
        os.environ["PROVIDER"] = a.provider
    provider = os.environ.get("PROVIDER", "gemini")
    os.environ["PROVIDER"] = provider
    labels = load_labels()
    ids = [x for x in (a.ids or "").split(",") if x] or None
    cases = load_cases(a.split, ids)
    if a.limit:
        cases = cases[: a.limit]
    if not cases:
        print("no cases selected", file=sys.stderr)
        return 2
    run_id = Path(a.out).name if a.out else f"{a.split}-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}"
    out = Path(a.out) if a.out else BACKEND_DIR / "results" / run_id
    out.mkdir(parents=True, exist_ok=True)
    names = [s for s in a.systems.split(",") if s]
    systems = make_systems(names, provider, out, a.approval)
    print(f"run {run_id}: split={a.split} cases={len(cases)} systems={names} runs={a.runs} provider={provider} out={out}")
    try:
        stats = run_matrix(cases, labels, systems, a.runs, out, a.concurrency, twins=not a.no_twins, keep_errors=a.keep_errors)
    except EngineNotAvailable as e:
        print(f"ENGINE NOT AVAILABLE: {e}", file=sys.stderr)
        write_manifest(out, vars(a) | {"provider": provider, "alert_ids": [c.alert_id for c in cases]}, labels_sha, len(cases), run_id)
        return 4
    man = write_manifest(out, vars(a) | {"provider": provider, "alert_ids": [c.alert_id for c in cases], "systems": names},
                         labels_sha, len(cases), run_id)
    print(f"done: {stats}; models served: {man['models_served']}")
    if not a.no_report:
        from .report import generate
        generate(out)
        print(f"report: {out}/metrics.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
