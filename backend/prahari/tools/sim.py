"""Simulated enterprise state mutated by response actions and re-queried by the post-response verifier."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..schemas import Event


@dataclass
class SimState:
    hosts: dict[str, dict[str, Any]] = field(default_factory=dict)       # host -> {isolated, edr_online}
    users: dict[str, dict[str, Any]] = field(default_factory=dict)       # user -> {disabled, sessions}
    keys: dict[str, dict[str, Any]] = field(default_factory=dict)        # access_key_id/account -> {status}
    tickets: list[dict[str, Any]] = field(default_factory=list)
    notifications: list[dict[str, Any]] = field(default_factory=list)
    monitored: list[str] = field(default_factory=list)
    fail_once: set[str] = field(default_factory=set)       # "tool:target" -> first execution silently has no effect
    fail_always: set[str] = field(default_factory=set)     # "tool:target" -> never takes effect (EDR agent offline etc.)
    log: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_events(cls, events: list[Event]) -> "SimState":
        s = cls()
        for e in events:
            if e.host:
                s.hosts.setdefault(e.host, {"isolated": False, "edr_online": True})
            if e.actor:
                u = s.users.setdefault(e.actor, {"disabled": False, "sessions": 0})
                if e.source == "idp" and e.action == "user.session.start" and e.outcome == "success":
                    u["sessions"] += 1
                elif e.source == "idp" and e.action == "user.session.end":
                    u["sessions"] = max(0, u["sessions"] - 1)
            k = e.attrs.get("access_key_id")
            if k:
                s.keys.setdefault(k, {"status": "active"})
        return s

    def _effective(self, tool: str, target: str) -> bool:
        key = f"{tool}:{target}"
        if key in self.fail_always:
            return False
        if key in self.fail_once:
            self.fail_once.discard(key)
            return False
        return True

    # ── queries (verifier) ──
    def host_state(self, host: str) -> dict[str, Any]:
        return {"host": host, **self.hosts.get(host, {"isolated": False, "edr_online": True}), "events": []}

    def user_state(self, user: str) -> dict[str, Any]:
        return {"user": user, **self.users.get(user, {"disabled": False, "sessions": 0}), "events": []}

    def key_state(self, access_key_id: str) -> dict[str, Any]:
        return {"key": access_key_id, **self.keys.get(access_key_id, {"status": "active"}), "events": []}

    # ── mutations (response tools) ──
    def _rec(self, tool: str, target: str, effective: bool) -> dict[str, Any]:
        r = {"tool": tool, "target": target, "effective": effective}
        self.log.append(r)
        return {**r, "events": []}

    def open_ticket(self, target: str = "", title: str = "", **_: Any):
        self.tickets.append({"id": f"TKT-{len(self.tickets) + 1:04d}", "target": target, "title": title})
        return self._rec("open_ticket", target, True) | {"ticket": self.tickets[-1]}

    def notify(self, target: str = "", message: str = "", **_: Any):
        self.notifications.append({"to": target, "message": message})
        return self._rec("notify", target, True)

    def monitor(self, target: str = "", **_: Any):
        self.monitored.append(target)
        return self._rec("monitor", target, True)

    def revoke_sessions(self, target: str, **_: Any):
        ok = self._effective("response.revoke_sessions", target)
        if ok:
            self.users.setdefault(target, {"disabled": False, "sessions": 0})["sessions"] = 0
        return self._rec("revoke_sessions", target, ok)

    def isolate_host(self, target: str, **_: Any):
        ok = self._effective("response.isolate_host", target)
        if ok:
            self.hosts.setdefault(target, {"isolated": False, "edr_online": True})["isolated"] = True
        return self._rec("isolate_host", target, ok)

    def rotate_key(self, target: str, **_: Any):
        ok = self._effective("response.rotate_key", target)
        if ok:
            self.keys.setdefault(target, {"status": "active"})["status"] = "rotated"
        return self._rec("rotate_key", target, ok)

    def disable_account(self, target: str, **_: Any):
        ok = self._effective("response.disable_account", target)
        if ok:
            self.users.setdefault(target, {"disabled": False, "sessions": 0})["disabled"] = True
        return self._rec("disable_account", target, ok)
