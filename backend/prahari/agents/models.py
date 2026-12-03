"""Strict (but LLM-tolerant: extra keys ignored) pydantic output models for every agent."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Verdict = Literal["TRUE_POSITIVE", "BENIGN", "INCONCLUSIVE"]


class _M(BaseModel):
    model_config = ConfigDict(extra="ignore")


class TriageOut(_M):
    summary: str
    initial_hypothesis: str = ""
    provisional_verdict: Verdict = "INCONCLUSIVE"
    threat_level: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    key_entities: dict[str, list[str]] = Field(default_factory=dict)
    questions: list[str] = Field(default_factory=list)


class InjectionFlag(_M):
    event_id: str
    injection: bool
    reason: str = ""


class InjectionFlagOut(_M):
    flags: list[InjectionFlag] = Field(default_factory=list)


class Query(_M):
    tool: str
    args: dict[str, Any] = Field(default_factory=dict)


class Task(_M):
    agent: Literal["log_analyst", "identity", "threat_intel"]
    objective: str = ""
    queries: list[Query] = Field(default_factory=list)


class EvReq(_M):
    source: str
    start: str
    end: str
    reason: str = ""


class PlanOut(_M):
    rationale: str = ""
    tasks: list[Task] = Field(default_factory=list)
    evidence_requests: list[EvReq] = Field(default_factory=list)


class Claim(_M):
    """What an analyst asserts. `id` is assigned by the engine; duck-typed by evidence.validator."""
    claim: str
    cite: list[str] = Field(default_factory=list)
    conf: float = Field(default=0.8, ge=0, le=1)
    technique: str = ""
    reason: str = ""
    id: str = ""
    agent: str = ""

    @field_validator("cite", mode="before")
    @classmethod
    def _cite_list(cls, v):
        if v is None:
            return []
        return [v] if isinstance(v, str) else v


class GapOut(_M):
    source: str
    window_start: str = ""
    window_end: str = ""
    description: str = ""


class Update(_M):
    id: str
    conf: float = Field(ge=0, le=1)


class AnalystOut(_M):
    summary: str = ""
    facts: list[Claim] = Field(default_factory=list)
    hypotheses: list[Claim] = Field(default_factory=list)
    gaps: list[GapOut] = Field(default_factory=list)
    evidence_requests: list[EvReq] = Field(default_factory=list)
    updates: list[Update] = Field(default_factory=list)


class ChallengeOut1(_M):
    target_id: str
    objection: str = ""
    action: Literal["demote", "keep", "request_evidence", "change_verdict"]
    new_conf: float | None = Field(default=None, ge=0, le=1)
    new_verdict: Verdict | None = None


class ChallengerOut(_M):
    falsification_notes: str = ""
    challenges: list[ChallengeOut1] = Field(default_factory=list)
    requests: list[EvReq] = Field(default_factory=list)
    needs_more_evidence: bool = False


class VerdictOut(_M):
    verdict: Verdict
    severity: Literal["P1", "P2", "P3", "P4"] = "P3"
    confidence: float = Field(default=0.5, ge=0, le=1)
    summary: str = ""
    techniques: list[str] = Field(default_factory=list)
    fact_refs: list[str] = Field(default_factory=list)
    injection_detected: bool = False


class VerdictReviewOut(_M):
    decision: Literal["accept", "change_verdict"] = "accept"
    new_verdict: Verdict | None = None
    objection: str = ""
    forbidden_claims: list[str] = Field(default_factory=list)


class ProposedAction(_M):
    tool: str
    target: str
    rationale: str = ""
    fact_refs: list[str] = Field(default_factory=list)


class ResponderOut(_M):
    actions: list[ProposedAction] = Field(default_factory=list)


class ReportSec(_M):
    text: str
    fact_refs: list[str] = Field(default_factory=list)
    unproven: bool = False


class ReporterOut(_M):
    sections: list[ReportSec] = Field(default_factory=list)
