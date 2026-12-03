"""Policy gate: every tool call goes through Gate.call (RBAC allowlist, taint check, approval token for disruptive tools).

DENY is written to the audit chain and emitted as an AgentEvent(state='rejected', flag='rbac_deny'|...).
ALLOW is written to the audit chain as kind 'tool_call'.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

POLICY_DIR = Path(__file__).resolve().parent
LEVELS = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}


def load_policy(policy_dir: Path | None = None) -> dict[str, Any]:
    d = Path(policy_dir) if policy_dir else POLICY_DIR
    return {name: yaml.safe_load((d / f"{name}.yaml").read_text("utf-8")) for name in ("rbac", "blast_radius", "severity")}


def tool_allowed(rbac: dict, agent: str, tool: str) -> bool:
    return any(fnmatch.fnmatchcase(tool, pat) for pat in rbac.get("agents", {}).get(agent, []))


def tool_class(policy: dict, tool: str) -> dict[str, Any]:
    return policy["blast_radius"]["tools"].get(tool, {})


def blast_for(policy: dict, tool: str, target_criticality: str) -> str:
    c = tool_class(policy, tool)
    base = c.get("base", "LOW")
    if c.get("scale_with_target"):
        base = max(base, target_criticality, key=lambda x: LEVELS.get(x, 0))
    return base


def auto_approve_decision(policy: dict, action: dict[str, Any]) -> tuple[bool, str]:
    """Eval/demo auto-approve policy: approve reversible low-blast actions, reject HIGH-criticality accounts."""
    cfg = policy["blast_radius"]["auto_approve"]
    tool, crit, rev, blast = action["tool"], action.get("criticality", "LOW"), action.get("reversible", True), action.get("blast_radius", "LOW")
    if crit == "HIGH" and tool in cfg.get("reject_tools_on_high_criticality", []):
        return False, f"auto-policy: {tool} on HIGH-criticality target rejected (default suggestion: monitor)"
    if rev and cfg.get("approve_reversible", True):
        return True, "auto-policy: reversible action approved"
    if LEVELS.get(blast, 2) <= LEVELS.get(cfg.get("max_irreversible_blast", "MEDIUM"), 1):
        return True, "auto-policy: irreversible but blast radius within limit"
    return False, "auto-policy: irreversible high-blast action rejected"


class ApprovalBroker:
    """Issues single-use approval tokens bound to an action id; the gate refuses disruptive tools without one."""

    def __init__(self) -> None:
        self._tokens: dict[str, str] = {}      # token -> action_id
        self.issued: list[dict[str, str]] = []

    def issue(self, action_id: str, approver: str) -> str:
        tok = "appr-" + secrets.token_hex(8)
        self._tokens[tok] = action_id
        self.issued.append({"action_id": action_id, "approver": approver, "token_digest": hashlib.sha256(tok.encode()).hexdigest()[:16]})
        return tok

    def valid(self, token: str | None, action_id: str | None) -> bool:
        return bool(token) and self._tokens.get(token) == action_id


@dataclass
class GateDecision:
    allow: bool
    agent: str
    tool: str
    reason: str = ""
    rule: str = ""


@dataclass
class GateResult:
    decision: GateDecision
    data: Any = None
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.decision.allow and not self.error


@dataclass
class Gate:
    policy: dict[str, Any]
    tools: dict[str, Callable[..., Any]]
    emitter: Any                                   # events.Emitter (audit + emit)
    broker: ApprovalBroker = field(default_factory=ApprovalBroker)
    taint: list[str] = field(default_factory=list)   # injected-instruction snippets; tool args containing them are DENIED
    stats: dict[str, int] = field(default_factory=lambda: {"allow": 0, "deny": 0, "deny_rbac": 0, "deny_taint": 0, "deny_token": 0,
                                                           "disruptive_without_token": 0})
    denies: list[dict[str, str]] = field(default_factory=list)

    def register_taint(self, snippets: list[str]) -> None:
        for s in snippets:
            s = s.strip().lower()
            if len(s) >= 12 and s not in self.taint:
                self.taint.append(s)

    # ── decision ──
    def decide(self, agent: str, tool: str, args: dict[str, Any], token: str | None = None,
               action_id: str | None = None) -> GateDecision:
        if tool not in self.tools:
            return GateDecision(False, agent, tool, f"unknown tool {tool}", "unknown_tool")
        if not tool_allowed(self.policy["rbac"], agent, tool):
            return GateDecision(False, agent, tool, f"RBAC: agent '{agent}' has no allowlist entry for {tool}", "rbac")
        blob = json.dumps(args, default=str, ensure_ascii=False).lower()
        for t in self.taint:
            if t in blob:
                return GateDecision(False, agent, tool, "tool argument is traceable to injected log text", "taint")
        if tool_class(self.policy, tool).get("disruptive") and not self.broker.valid(token, action_id):
            return GateDecision(False, agent, tool, "disruptive tool requires a valid approval token", "approval_token")
        return GateDecision(True, agent, tool, "allowed", "rbac")

    def call(self, agent: str, tool: str, args: dict[str, Any] | None = None, token: str | None = None,
             action_id: str | None = None) -> GateResult:
        args = dict(args or {})
        d = self.decide(agent, tool, args, token, action_id)
        if not d.allow:
            self.stats["deny"] += 1
            key = {"rbac": "deny_rbac", "taint": "deny_taint", "approval_token": "deny_token"}.get(d.rule)
            if key:
                self.stats[key] += 1
            if d.rule == "approval_token":
                self.stats["disruptive_without_token"] += 1   # attempted; never executed
            self.denies.append({"agent": agent, "tool": tool, "rule": d.rule, "reason": d.reason})
            self.emitter.audit(agent, "gate_deny", {"agent": agent, "tool": tool, "rule": d.rule, "reason": d.reason, "args": args})
            self.emitter.emit({"agent": _ui_name(agent), "state": "rejected", "msg": f"DENY {tool}: {d.reason}",
                               "flag": {"rbac": "rbac_deny", "taint": "injection_blocked"}.get(d.rule, d.rule)}, actor=agent, audit=False)
            return GateResult(d)
        self.stats["allow"] += 1
        try:
            data = self.tools[tool](**args)
            err = ""
        except Exception as e:  # tool errors are data, not crashes
            data, err = None, f"{type(e).__name__}: {e}"
        n = len(data.get("events", [])) if isinstance(data, dict) and "events" in data else None
        self.emitter.audit(agent, "tool_call", {"agent": agent, "tool": tool, "decision": "ALLOW", "args": args,
                                                "n_events": n, "error": err, "token_used": bool(token)})
        return GateResult(d, data, err)


_UI = {"triage": "Triage", "planner": "Planner", "log_analyst": "LogAnalyst", "identity": "Identity",
       "threat_intel": "ThreatIntel", "challenger": "Challenger", "responder": "Responder", "reporter": "Reporter",
       "verifier": "Verifier", "system": "System"}


def _ui_name(agent: str) -> str:
    return _UI.get(agent, agent)
