"""Approval round-trip back-ends. decide() returns {action_id: Decision}; approved=None means TIMEOUT (=> no action + escalate)."""
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any, Callable

from .gate import auto_approve_decision


@dataclass
class Decision:
    approved: bool | None        # None = timed out
    reason: str = ""
    by: str = ""


class AutoApprover:
    """Eval/demo policy: approve reversible low-blast actions, reject HIGH-criticality ones like the CFO account."""
    def __init__(self, policy: dict, name: str = "auto-policy"):
        self.policy, self.name = policy, name

    def decide(self, actions: list[dict[str, Any]], timeout_s: float) -> dict[str, Decision]:
        out = {}
        for a in actions:
            ok, why = auto_approve_decision(self.policy, a)
            out[a["id"]] = Decision(ok, why, self.name)
        return out


class RejectAll:
    def decide(self, actions, timeout_s):
        return {a["id"]: Decision(False, "approval=none: everything held for a human", "none") for a in actions}


class TimeoutApprover:
    """Simulates an analyst who never answers."""
    def decide(self, actions, timeout_s):
        return {a["id"]: Decision(None, f"no human decision within {timeout_s:.0f}s", "") for a in actions}


class ScriptedApprover:
    def __init__(self, answers: dict[str, bool], by: str = "priya.k"):
        self.answers, self.by = answers, by

    def decide(self, actions, timeout_s):
        return {a["id"]: Decision(self.answers.get(a["id"], False), "scripted", self.by) for a in actions}


class QueueApprover:
    """Human round-trip: engine thread blocks until submit() delivers decisions or the timeout elapses."""
    def __init__(self, on_request: Callable[[list[dict[str, Any]]], None] | None = None, by: str = "priya.k"):
        self._ev = threading.Event()
        self._decisions: list[dict[str, Any]] = []
        self.by = by
        self.on_request = on_request

    def submit(self, decisions: list[dict[str, Any]]) -> None:
        self._decisions = decisions
        self._ev.set()

    def decide(self, actions, timeout_s):
        self._ev.clear()
        if self.on_request:
            self.on_request(actions)
        if not self._ev.wait(timeout_s):
            return {a["id"]: Decision(None, f"no human decision within {timeout_s:.0f}s", "") for a in actions}
        by_id = {d.get("id"): d for d in self._decisions}
        by_label = {d.get("label"): d for d in self._decisions}
        out = {}
        for a in actions:
            d = by_id.get(a["id"]) or by_label.get(a.get("label"))
            out[a["id"]] = Decision(bool(d.get("approved")), "human decision", self.by) if d else Decision(False, "not decided", self.by)
        return out
