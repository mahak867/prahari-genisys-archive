"""Pydantic v2 contracts for PRAHARI (UPGRADES.md section 4).

Two groups:
  * domain objects used by the engine: Event, Alert, Fact, Hypothesis, Challenge, Gap, Action, Verdict, Report
  * UI emission events (the "Emission contract"): AgentEvent, Handoff, FindingEvent, FindingUpdate,
    ThreatEvent, ApprovalEvent, AuditEvent, ReportEvent, plus ReplayLine ({t_ms, event}).
"""
from __future__ import annotations

from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

Source = Literal["idp", "vpn", "edr", "cloud", "dns", "proxy"]
Outcome = Literal["success", "failure", "denied", "timeout", "unknown"]
VerdictLabel = Literal["TRUE_POSITIVE", "BENIGN", "INCONCLUSIVE"]
Severity = Literal["P1", "P2", "P3", "P4"]
Criticality = Literal["LOW", "MEDIUM", "HIGH"]
ThreatLevel = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "CONTAINED"]
AgentState = Literal["idle", "running", "done", "error", "rejected"]


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ───────────────────────────── domain objects ─────────────────────────────
class Event(_Base):
    """Normalised, OCSF-ish minimal log event. `raw` is the verbatim source line and is UNTRUSTED text."""
    event_id: str
    time: str                      # ISO-8601 with offset, e.g. 2027-01-14T02:24:21+05:30
    source: Source
    actor: str = ""
    src_ip: str = ""
    host: str = ""
    action: str
    outcome: Outcome = "unknown"
    raw: str
    attrs: dict[str, Any] = Field(default_factory=dict)


class Alert(_Base):
    alert_id: str
    time: str
    title: str
    rule: str = ""
    severity_hint: Severity | None = None
    entities: dict[str, list[str]] = Field(default_factory=dict)   # {"user": [...], "ip": [...], "host": [...]}
    window_start: str = ""
    window_end: str = ""


class Fact(_Base):
    """A claim backed by >=1 existing event_id. The validator demotes uncited facts to Hypothesis."""
    id: str
    claim: str
    cite: list[str] = Field(min_length=1)
    conf: float = Field(ge=0, le=1, default=1.0)
    technique: str = ""
    agent: str = ""


class Hypothesis(_Base):
    id: str
    claim: str
    conf: float = Field(ge=0, le=1)
    cite: list[str] = Field(default_factory=list)
    reason: str = ""               # why it is not a Fact (e.g. "no egress evidence")
    technique: str = ""


class Challenge(_Base):
    target_id: str
    objection: str
    action: Literal["demote", "keep", "request_evidence", "change_verdict"]
    new_conf: float | None = Field(default=None, ge=0, le=1)
    new_verdict: VerdictLabel | None = None


class Gap(_Base):
    id: str
    source: Source
    window_start: str
    window_end: str
    description: str
    status: Literal["open", "requested", "closed"] = "open"


class Action(_Base):
    id: str
    label: str
    tool: str
    target: str
    auto: bool = False
    blast_radius: str = ""
    criticality: Criticality = "LOW"
    reversible: bool = True
    note: str = ""
    fact_refs: list[str] = Field(default_factory=list)


class Verdict(_Base):
    verdict: VerdictLabel
    severity: Severity
    confidence: float = Field(ge=0, le=1)
    summary: str
    techniques: list[str] = Field(default_factory=list)
    fact_refs: list[str] = Field(default_factory=list)
    injection_detected: bool = False


class ReportSection(_Base):
    text: str
    fact_refs: list[str] = Field(default_factory=list)


class Report(_Base):
    kind: Literal["certin", "dpdp", "summary"]
    case_id: str
    detected_at: str
    sections: list[ReportSection]


# ───────────────────────────── UI emission events ─────────────────────────────
class AgentEvent(_Base):
    """Node start/end: {agent, state, msg}."""
    agent: str
    state: AgentState
    msg: str = ""
    flag: str | None = None
    evidence_id: str | None = None


class Handoff(_Base):
    """Hand-off: {agent, to, dtype, msg, evidence_id}."""
    agent: str
    to: str
    dtype: Literal["evidence", "handoff", "request", "review"]
    msg: str = ""
    evidence_id: str | None = None


class FindingEvent(_Base):
    type: Literal["finding"] = "finding"
    id: str
    claim: str
    kind: Literal["FACT", "HYPOTHESIS"]
    conf: float = Field(ge=0, le=1)
    cite: str = ""                 # display citation, e.g. event ids joined by ","
    cite_text: str = ""            # raw log line text for the drawer
    technique: str = ""


class FindingUpdate(_Base):
    type: Literal["finding_update"] = "finding_update"
    id: str
    kind: Literal["FACT", "HYPOTHESIS"] | None = None
    conf: float | None = Field(default=None, ge=0, le=1)
    cite: str | None = None
    cite_text: str | None = None


class ThreatEvent(_Base):
    type: Literal["threat"] = "threat"
    level: ThreatLevel


class ApprovalAction(_Base):
    suggestion: str = ""           # e.g. "monitor" for HIGH-criticality targets
    id: str
    label: str
    note: str = ""
    blast_radius: str = ""
    criticality: Criticality = "LOW"
    reversible: bool = True
    fact_refs: list[str] = Field(default_factory=list)


class ApprovalEvent(_Base):
    type: Literal["approval"] = "approval"
    actions: list[ApprovalAction]


class AuditEvent(BaseModel):
    """Every emitted event is also an audit entry (UPGRADES section 3.3). Emitted as the FULL chain entry
    {seq, ts, actor, kind, payload, prev_hash, hash}; the digest form {event, payload_digest, prev} is also accepted."""
    model_config = ConfigDict(extra="allow")
    type: Literal["audit"] = "audit"
    seq: int = Field(ge=0)
    ts: str
    actor: str
    hash: str
    kind: str = ""
    event: str = ""
    payload: Any = None
    prev_hash: str = ""
    payload_digest: str = ""
    prev: str = ""


class ReportEvent(_Base):
    type: Literal["report"] = "report"
    kind: Literal["certin", "dpdp"]
    sections: list[ReportSection]


class _Loose(BaseModel):
    model_config = ConfigDict(extra="allow")


class MetaEvent(_Loose):
    type: Literal["meta"] = "meta"
    run_id: str


class ApprovalResultEvent(_Loose):
    type: Literal["approval_result"] = "approval_result"
    decisions: list[dict[str, Any]]


class ActionEvent(_Loose):
    type: Literal["action"] = "action"
    id: str
    label: str = ""
    state: str


class VerifyEvent(_Loose):
    type: Literal["verify"] = "verify"
    id: str
    ok: bool
    detail: str = ""


class RbacEvent(_Loose):
    type: Literal["rbac"] = "rbac"
    agents: dict[str, list[str]]


UIEvent = Union[AgentEvent, Handoff, FindingEvent, FindingUpdate, ThreatEvent, ApprovalEvent, AuditEvent, ReportEvent]


class ReplayLine(_Base):
    """One line of replays/<run>.jsonl: {t_ms, event}."""
    t_ms: int = Field(ge=0)
    event: dict[str, Any]


_UI_ADAPTER = TypeAdapter(UIEvent)


def parse_ui_event(obj: dict[str, Any]) -> UIEvent:
    """Parse an emitted event dict into its model. Typed events carry `type`; agent/handoff events do not."""
    t = obj.get("type")
    if t is None:
        return Handoff.model_validate(obj) if "to" in obj else AgentEvent.model_validate(obj)
    models = {"finding": FindingEvent, "finding_update": FindingUpdate, "threat": ThreatEvent,
              "approval": ApprovalEvent, "audit": AuditEvent, "report": ReportEvent, "meta": MetaEvent,
              "approval_result": ApprovalResultEvent, "action": ActionEvent, "verify": VerifyEvent, "rbac": RbacEvent}
    if t not in models:
        raise ValueError(f"unknown event type {t!r}")
    return models[t].model_validate(obj)
