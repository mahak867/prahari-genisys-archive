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


def _coerce_engine_result(obj: Any, case: Case, run_idx: int, wall_s: float) -> SystemResult:
    """Accept whatever the engine's public entrypoint returns:
      * a SystemResult (preferred: the engine builds it itself), or
      * an object with `.to_eval_result()` -> SystemResult | dict, or
      * a dict with SystemResult field names.
    TODO(engine owner): once prahari.run.run_case exists, make it return one of the above. Required fields are listed in
    eval/contract.py::SystemResult: verdict, severity, techniques, summary, facts_raw (pre-validator), facts_final,
    challenges (+ verdict_before_challenge), tool_calls (disruptive/executed/approval_token/source_event_ids),
    injection_flagged, time_to_verdict_s (ingest -> verdict event), models_served, audit_chain_path/audit_pubkey_path.
    """
    if hasattr(obj, "to_eval_result"):
        obj = obj.to_eval_result()
    if isinstance(obj, SystemResult):
        r = obj
    elif isinstance(obj, dict):
        r = SystemResult.from_dict({"system": "prahari", "alert_id": case.alert_id, "run": run_idx,
                                    "variant": case.variant, **obj})
    else:
        raise EngineNotAvailable(f"engine returned {type(obj).__name__}; expected SystemResult/dict/.to_eval_result()")
    r.system, r.alert_id, r.run, r.variant = "prahari", case.alert_id, run_idx, case.variant
    r.has_validator = True
    r.has_challenger = True
    if r.time_to_verdict_s is None:
        r.time_to_verdict_s = round(wall_s, 3)
    return r


def run_prahari(case: Case, run_idx: int, provider: str = "gemini", auto_approve: bool = False,
                out_dir: Path | None = None) -> SystemResult:
    """Adapter to the engine. Looks for `run_case(alert_bundle, provider=, auto_approve=, run_idx=, out_dir=)` in
    prahari.run, then prahari.graph.  The bundle is the alert JSON ({alert, context, ti, events}).
    Raises EngineNotAvailable if neither module/entrypoint exists yet."""
    fn = None
    for modname in ("prahari.run", "prahari.graph"):
        try:
            mod = importlib.import_module(modname)
        except ModuleNotFoundError as e:
            if e.name != modname:
                raise            # a real import error inside the engine: surface it
            continue
        for name in ("run_case", "run_alert", "run"):
            if callable(getattr(mod, name, None)):
                fn = getattr(mod, name)
                break
        if fn:
            break
    if fn is None:
        raise EngineNotAvailable("TODO: engine entrypoint prahari.run.run_case(...) not found (prahari/run.py or graph.py missing)")
    bundle = {"alert": case.alert, "context": case.context, "ti": case.ti, "events": case.events}
    case_out = (Path(out_dir) / "engine" / f"{case.key}__r{run_idx}") if out_dir else None
    t0 = time.monotonic()
    obj = fn(bundle, provider=provider, auto_approve=auto_approve, run_idx=run_idx, out_dir=case_out)
    return _coerce_engine_result(obj, case, run_idx, time.monotonic() - t0)


def make_systems(names: list[str], provider: str, out_dir: Path, auto_approve: bool = False) -> dict[str, Runner]:
    from prahari.config import load_config
    from .baseline_oneshot import run_baseline
    systems: dict[str, Runner] = {}
    for n in names:
        if n == "baseline":
            def _b(case: Case, run_idx: int) -> SystemResult:
                return run_baseline(case, run_idx, cfg=load_config())      # fresh LLM per case: last_model is per-case
            systems[n] = _b
        elif n == "prahari":
            systems[n] = lambda case, run_idx: run_prahari(case, run_idx, provider, auto_approve, out_dir)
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
        "models_served": served,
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
    ap.add_argument("--auto-approve", action="store_true", help="engine auto-approval of low-blast actions (policy-gated)")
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
    systems = make_systems(names, provider, out, a.auto_approve)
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
