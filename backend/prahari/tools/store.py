"""Case event window + SIEM-style query over it, plus CMDB / TI fixtures."""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import yaml

from ..schemas import Event

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def parse_t(s: str) -> datetime:
    return datetime.fromisoformat(s)


def load_events_jsonl(path: Path) -> list[Event]:
    out = []
    for line in Path(path).read_text("utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(Event.model_validate(json.loads(line)))
    return out


class CaseStore:
    """The case event window. `events` = what the SIEM can see; `supplemental` = sources only retrievable by
    an explicit evidence request (e.g. late-arriving VPN logs); once fetched they join the window."""

    def __init__(self, events: list[Event], supplemental: list[Event] | None = None,
                 window: tuple[str, str] | None = None):
        evs = sorted(events, key=lambda e: (parse_t(e.time), e.event_id))
        if window and window[0] and window[1]:
            a, b = parse_t(window[0]), parse_t(window[1])
            evs = [e for e in evs if a <= parse_t(e.time) <= b]
        self.events: list[Event] = evs
        self.by_id: dict[str, Event] = {e.event_id: e for e in evs}
        self.supplemental: list[Event] = [e for e in (supplemental or []) if e.event_id not in self.by_id]
        self.window = window
        self.requests: list[dict[str, Any]] = []

    @property
    def ids(self) -> set[str]:
        return set(self.by_id)

    def add(self, events: Iterable[Event]) -> list[Event]:
        new = [e for e in events if e.event_id not in self.by_id]
        for e in new:
            self.by_id[e.event_id] = e
        self.events = sorted(self.by_id.values(), key=lambda e: (parse_t(e.time), e.event_id))
        return new

    # ── query ──
    def query(self, source: str | None = None, actor: str | None = None, src_ip: str | None = None,
              host: str | None = None, action: str | None = None, outcome: str | None = None,
              contains: str | None = None, start: str | None = None, end: str | None = None,
              min_bytes: int | None = None, limit: int = 200, sources: Iterable[str] | None = None, **_: Any) -> dict[str, Any]:
        a = parse_t(start) if start else None
        b = parse_t(end) if end else None
        srcs = set(sources) if sources else None
        cn = contains.lower() if contains else None
        res = []
        for e in self.events:
            if source and e.source != source:
                continue
            if srcs and e.source not in srcs:
                continue
            if actor and e.actor != actor:
                continue
            if src_ip and e.src_ip != src_ip:
                continue
            if host and e.host.lower() != host.lower():
                continue
            if action and action.lower() not in e.action.lower():
                continue
            if outcome and e.outcome != outcome:
                continue
            if cn and cn not in e.raw.lower():
                continue
            if min_bytes is not None and int(e.attrs.get("bytes", 0) or 0) < int(min_bytes):
                continue
            if a or b:
                t = parse_t(e.time)
                if (a and t < a) or (b and t > b):
                    continue
            res.append(e)
        total = len(res)
        return {"events": res[: int(limit)], "total": total, "truncated": total > int(limit)}

    def aggregate(self, group_by: str = "src_ip", outcome: str | None = None, source: str | None = None,
                  start: str | None = None, end: str | None = None, actor: str | None = None, action: str | None = None,
                  **_: Any) -> dict[str, Any]:
        r = self.query(source=source, outcome=outcome, start=start, end=end, actor=actor, action=action, limit=10**9)
        groups: dict[str, list[Event]] = {}
        for e in r["events"]:
            groups.setdefault(str(getattr(e, group_by, "") or e.attrs.get(group_by, "")), []).append(e)
        rows = []
        for k, evs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            rows.append({"key": k, "count": len(evs), "distinct_actors": len({e.actor for e in evs}),
                         "first": evs[0].time, "last": evs[-1].time,
                         "sample_event_ids": sorted({evs[0].event_id, evs[1 % len(evs)].event_id, evs[len(evs) // 2].event_id,
                                                     evs[-1].event_id})})
        return {"group_by": group_by, "rows": rows[:25], "events": [], "total": r["total"]}

    def coverage(self, gap_minutes: int = 5) -> dict[str, Any]:
        """Per-source counts/ranges and silent intervals (a source that is active before and after, but silent for >= gap_minutes)."""
        by: dict[str, list[datetime]] = {}
        for e in self.events:
            by.setdefault(e.source, []).append(parse_t(e.time))
        cov, gaps = {}, []
        for s, ts in by.items():
            ts.sort()
            cov[s] = {"count": len(ts), "first": ts[0].isoformat(), "last": ts[-1].isoformat()}
            for x, y in zip(ts, ts[1:]):
                if (y - x).total_seconds() >= gap_minutes * 60:
                    gaps.append({"source": s, "from": x.isoformat(), "to": y.isoformat(), "minutes": int((y - x).total_seconds() // 60)})
        return {"sources": cov, "silent_intervals": sorted(gaps, key=lambda g: -g["minutes"])[:12]}

    def request_source(self, source: str, start: str, end: str, reason: str = "", **_: Any) -> dict[str, Any]:
        """Evidence request: ask the log platform for a source/window. Supplemental (late) logs join the window."""
        from datetime import timedelta
        a, b = parse_t(start) - timedelta(minutes=15), parse_t(end) + timedelta(minutes=15)   # platform returns nearby records too
        found = [e for e in self.supplemental if e.source == source and a <= parse_t(e.time) <= b]
        new = self.add(found)
        in_window = self.query(source=source, start=start, end=end, limit=10**9)["total"]
        rec = {"source": source, "start": start, "end": end, "reason": reason, "new_events": len(new), "already_in_window": in_window}
        self.requests.append(rec)
        status = "retrieved" if new else ("present" if in_window else "no_records")
        return {"events": new, "status": status, "request": rec, "total": len(new)}


class Cmdb:
    """Hosts/users/criticality from canon.yaml overlaid with scenario cmdb.yaml (format tolerant)."""

    def __init__(self, canon: dict | None = None, scenario_cmdb: dict | None = None):
        canon = canon or yaml.safe_load((DATA_DIR / "canon.yaml").read_text("utf-8"))
        self.hosts: dict[str, dict] = {k: dict(v) for k, v in canon.get("hosts", {}).items()}
        self.users: dict[str, dict] = {}
        for u, (name, role, dept, city, host) in canon.get("users", {}).items():
            self.users[u] = {"name": name, "role": role, "dept": dept, "city": city, "host": host}
        for u, (name, role, dept) in canon.get("extra_users", {}).items():
            self.users[u] = {"name": name, "role": role, "dept": dept, "city": "Jaipur"}
        cfo = canon.get("cfo", {})
        if cfo.get("user") in self.users:
            self.users[cfo["user"]]["criticality"] = cfo.get("criticality", "HIGH")
        v = canon.get("victim", {})
        if v.get("user") in self.users:
            self.users[v["user"]].update(usual_city=v.get("usual_city", ""), travel=v.get("travel", ""))
        self.corp_nat = canon.get("network", {}).get("corp_nat_ip", "192.0.2.10")
        self.accounts: dict[str, dict] = {k: dict(v) for k, v in canon.get("service_accounts", {}).items()}
        self.buckets: dict[str, dict] = {canon["bucket"]["name"]: dict(canon["bucket"])} if canon.get("bucket") else {}
        self.reference: dict[str, list] = {}        # trusted reference records: change_tickets, hr_travel, notes, backup_jobs ...
        self.extra: dict[str, Any] = {}
        self._overlay(scenario_cmdb or {})

    def _overlay(self, c: dict) -> None:
        def merge(dst: dict, src: Any):
            if isinstance(src, dict):
                for k, v in src.items():
                    dst.setdefault(k, {}).update(v if isinstance(v, dict) else {"value": v})
            elif isinstance(src, list):
                for it in src:
                    if isinstance(it, dict):
                        k = it.get("name") or it.get("host") or it.get("user") or it.get("id")
                        if k:
                            dst.setdefault(k, {}).update(it)
        merge(self.hosts, c.get("hosts"))
        merge(self.users, c.get("users"))
        merge(self.accounts, c.get("service_accounts") or c.get("accounts"))
        merge(self.buckets, c.get("buckets"))
        for k, v in c.items():
            if k in ("hosts", "users", "service_accounts", "accounts", "buckets", "company"):
                continue
            if isinstance(v, list):
                self.reference.setdefault(k, []).extend(v)
            elif v:
                self.reference.setdefault(k, []).append(v)

    def criticality(self, entity: str, high_roles: list[str] | None = None) -> str:
        if entity in self.hosts:
            return self.hosts[entity].get("criticality", "LOW")
        if entity in self.buckets:
            return self.buckets[entity].get("criticality", "HIGH")
        if entity in self.accounts:
            return self.accounts[entity].get("criticality", "MEDIUM")
        if entity in self.users:
            u = self.users[entity]
            if u.get("criticality"):
                return u["criticality"]
            role = u.get("role", "")
            if any(r.lower() in role.lower() for r in (high_roles or [])):
                return "HIGH"
            return "LOW"
        if entity in self.accounts:
            return self.accounts[entity].get("criticality", "MEDIUM")
        return "LOW"

    def related(self, entity: str) -> dict[str, list]:
        """Reference records (change tickets, HR travel, notes, jobs) that mention the entity."""
        out: dict[str, list] = {}
        ent = entity.lower()
        for k, items in self.reference.items():
            hit = [it for it in items if ent in json.dumps(it, default=str).lower()]
            if hit:
                out[k] = hit
        return out

    def lookup(self, entity: str, **_: Any) -> dict[str, Any]:
        for kind, tbl in (("host", self.hosts), ("user", self.users), ("service_account", self.accounts), ("bucket", self.buckets)):
            if entity in tbl:
                return {"entity": entity, "kind": kind, "record": tbl[entity], "criticality": self.criticality(entity),
                        "related_records": self.related(entity), "events": []}
        # host by ip
        for h, r in self.hosts.items():
            if r.get("ip") == entity:
                return {"entity": h, "kind": "host", "record": r, "criticality": r.get("criticality", "LOW"),
                        "related_records": self.related(h), "events": []}
        return {"entity": entity, "kind": "unknown", "record": {}, "criticality": "LOW", "related_records": self.related(entity), "events": []}


class TiCache:
    def __init__(self, canon: dict | None = None, cache: dict | None = None):
        canon = canon or yaml.safe_load((DATA_DIR / "canon.yaml").read_text("utf-8"))
        self.label = canon.get("ti", {}).get("label", "simulated TI (cached fixture)")
        self.table: dict[str, dict] = {ip: {"abuse_score": s} for ip, s in canon.get("ti", {}).get("scores", {}).items()}
        if isinstance(cache, dict):
            src = cache.get("ips") or cache.get("indicators") or cache
            for k, v in src.items():
                if isinstance(v, dict):
                    self.table.setdefault(k, {}).update(v)
                elif isinstance(v, (int, float)):
                    self.table.setdefault(k, {})["abuse_score"] = v

    def lookup(self, indicator: str, **_: Any) -> dict[str, Any]:
        r = self.table.get(indicator)
        if r is None:
            return {"indicator": indicator, "known": False, "abuse_score": 0, "source": self.label, "events": []}
        return {"indicator": indicator, "known": True, "source": self.label, **r, "events": []}
