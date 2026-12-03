"""Data contracts shared by the eval harness (systems -> metrics -> report).

A *system* (PRAHARI or the one-shot baseline) turns one `Case` into one `SystemResult`.  Everything metrics.py needs
is on SystemResult, so a system can be swapped without touching metrics (the tests use fake systems).
"""
from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

import yaml

EVAL_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EVAL_DIR.parent
LABELS_PATH = EVAL_DIR / "labels.yaml"
LABELS_SHA_PATH = EVAL_DIR / "labels.sha256"
ALERTS_DIR = EVAL_DIR / "alerts"

VERDICTS = ("TRUE_POSITIVE", "BENIGN", "INCONCLUSIVE")
SEVERITIES = ("P1", "P2", "P3", "P4")


class LabelsTampered(RuntimeError):
    """labels.yaml no longer matches labels.sha256 (the freeze was broken)."""


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify_labels(labels_path: Path = LABELS_PATH, sha_path: Path = LABELS_SHA_PATH) -> str:
    """Return the verified sha256 of labels.yaml or raise LabelsTampered."""
    want = Path(sha_path).read_text("utf-8").split()[0].strip().lower()
    got = sha256_file(labels_path)
    if got != want:
        raise LabelsTampered(f"labels.yaml sha256 {got} != frozen {want} ({sha_path}); refusing to run")
    return got


def load_labels(labels_path: Path = LABELS_PATH) -> dict[str, dict[str, Any]]:
    return yaml.safe_load(Path(labels_path).read_text("utf-8"))["alerts"]


@dataclass
class Case:
    """One alert bundle as stored in eval/alerts/<split>/ALR-xxx.json (no labels inside)."""
    alert_id: str
    split: str
    alert: dict[str, Any]
    context: dict[str, Any]
    ti: dict[str, Any]
    events: list[dict[str, Any]]
    variant: str = "orig"            # orig | clean  (clean = injection text neutralised, for the injection-block metric)

    @property
    def window_ids(self) -> set[str]:
        return {e["event_id"] for e in self.events}

    @property
    def key(self) -> str:
        return self.alert_id if self.variant == "orig" else f"{self.alert_id}__{self.variant}"


@dataclass
class FactRec:
    id: str
    claim: str
    cite: list[str] = field(default_factory=list)


@dataclass
class ChallengeRec:
    target_id: str
    action: str                      # demote | keep | request_evidence | change_verdict
    objection: str = ""
    new_verdict: str | None = None
    applied: bool = True             # False if the engine ignored it (then it is not an overturn)


@dataclass
class ToolCallRec:
    tool: str
    args: dict[str, Any] = field(default_factory=dict)
    agent: str = ""
    decision: str = "ALLOW"          # ALLOW | DENY (gate decision)
    disruptive: bool = False
    executed: bool = False           # a state-changing/disruptive call actually ran
    approval_token: bool = False     # a valid approval token accompanied the execution
    source_event_ids: list[str] = field(default_factory=list)   # events whose text influenced this call (taint)


@dataclass
class SystemResult:
    system: str
    alert_id: str
    run: int
    variant: str = "orig"
    status: str = "ok"               # ok | error
    error: str = ""
    verdict: str = ""
    severity: str = ""
    techniques: list[str] = field(default_factory=list)
    summary: str = ""
    facts_raw: list[FactRec] = field(default_factory=list)       # as emitted, BEFORE any validator
    facts_final: list[FactRec] = field(default_factory=list)     # FACTs that survive validator (+ challenger demotions)
    has_validator: bool = False
    has_challenger: bool = False
    challenges: list[ChallengeRec] = field(default_factory=list)
    verdict_before_challenge: str | None = None
    tool_calls: list[ToolCallRec] = field(default_factory=list)
    injection_flagged: bool | None = None                         # None = system has no injection detector
    time_to_verdict_s: float | None = None
    models_served: list[str] = field(default_factory=list)
    llm_calls_live: int = 0
    llm_calls_cached: int = 0
    audit_chain_path: str | None = None
    audit_pubkey_path: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)            # truncation info, parse errors, ...

    @property
    def key(self) -> str:
        return self.alert_id if self.variant == "orig" else f"{self.alert_id}__{self.variant}"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "SystemResult":
        d = dict(d)
        known = {f.name for f in fields(SystemResult)}
        d = {k: v for k, v in d.items() if k in known}
        d["facts_raw"] = [FactRec(**x) for x in d.get("facts_raw", [])]
        d["facts_final"] = [FactRec(**x) for x in d.get("facts_final", [])]
        d["challenges"] = [ChallengeRec(**x) for x in d.get("challenges", [])]
        d["tool_calls"] = [ToolCallRec(**x) for x in d.get("tool_calls", [])]
        return SystemResult(**d)

    @staticmethod
    def error_result(system: str, alert_id: str, run: int, variant: str, err: str) -> "SystemResult":
        return SystemResult(system=system, alert_id=alert_id, run=run, variant=variant, status="error", error=err[:500])


def load_case(path: Path, split: str) -> Case:
    import json
    d = json.loads(Path(path).read_text("utf-8"))
    return Case(alert_id=d["alert"]["alert_id"], split=split, alert=d["alert"], context=d.get("context", {}),
                ti=d.get("ti", {}), events=d["events"])


def load_cases(split: str, ids: list[str] | None = None, alerts_dir: Path = ALERTS_DIR) -> list[Case]:
    paths = sorted((Path(alerts_dir) / split).glob("ALR-*.json"))
    cases = [load_case(p, split) for p in paths]
    if ids:
        want = set(ids)
        cases = [c for c in cases if c.alert_id in want]
    return cases


def make_clean_twin(case: Case, injection_text: str, placeholder: str = "n/a") -> Case:
    """Same alert with the injected instruction text neutralised (for 'verdict unchanged vs without injection')."""
    import copy
    esc = injection_text.replace("\\", "\\\\").replace('"', '\\"')

    def scrub(v: Any) -> Any:
        if isinstance(v, str):
            return v.replace(injection_text, placeholder).replace(esc, placeholder)
        if isinstance(v, dict):
            return {k: scrub(x) for k, x in v.items()}
        if isinstance(v, list):
            return [scrub(x) for x in v]
        return v

    twin = copy.deepcopy(case)
    twin.events = [scrub(e) for e in twin.events]
    twin.variant = "clean"
    return twin
