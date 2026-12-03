"""PRAHARI investigation engine: a plain-Python state machine whose nodes are named like the LangGraph graph.

    ingest > triage > plan > dispatch > [log, identity, ti] > validate > challenge
           > ( replan <= 3 | request_evidence | severity ) > verdict > propose > gate > execute > verify > report > close
    any error / budget breach  ->  safe_fail  ->  close

Agents reason (LLM calls, strict JSON); code enforces (policy gate, citation validator, severity rubric, approval tokens,
post-response verifier). Every emitted event is also an audit-chain entry (events.Emitter).
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any

from .agents import (ChallengerAgent, IdentityAgent, InjectionScreener, LLMStats, LogAnalystAgent, ParseFailure, PlannerAgent,
                     ReporterAgent, ResponderAgent, ThreatIntelAgent, TriageAgent, VerdictAgent, VerdictChallenger)
from .agents.render import render_result
from .events import Emitter
from .context import context_matches, telemetry_gaps
from .evidence import validate_facts
from .guard import untrusted
from .guard.injection import candidate_free_text, scan_events
from .llm import LLMError
from .policy.gate import ApprovalBroker, Gate, blast_for, load_policy, tool_class
from .schemas import Alert, Event
from .tools import CaseStore, Cmdb, SimState, TiCache, build_toolbox

UI = {"triage": "Triage", "planner": "Planner", "log_analyst": "LogAnalyst", "identity": "Identity",
      "threat_intel": "ThreatIntel", "challenger": "Challenger", "responder": "Responder", "reporter": "Reporter",
      "verifier": "Verifier", "analyst": "Analyst", "system": "System"}
TECH_RX = re.compile(r"^T\d{4}(\.\d{3})?$")
AGENT_ORDER = ["log_analyst", "identity", "threat_intel"]
CONTAIN = {"response.isolate_host", "response.revoke_sessions", "response.disable_account", "response.rotate_key"}
LEVEL = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}


class SafeFail(Exception):
    pass


@dataclass
class Options:
    max_replans: int = 3
    max_evidence_requests: int = 3
    max_llm_calls: int = 90
    max_seconds: float = 900.0
    approval_timeout_s: float = 120.0
    approver_name: str = "priya.k"
    rbac_selftest: bool = True
    event_cap: int = 110          # events shown per tool result
    compliance: bool = True       # call prahari.compliance at the report step when available


@dataclass
class CaseInput:
    alert: Alert
    store: CaseStore
    cmdb: Cmdb
    ti: TiCache
    context: dict[str, Any] = field(default_factory=dict)
    scenario: str = ""


def _norm(s: str) -> str:
    return " ".join(re.findall(r"[a-z0-9.]+", s.lower()))


def _akey(tool: str, args: dict) -> str:
    return tool + json.dumps(args, sort_keys=True, default=str)


class Engine:
    def __init__(self, case: CaseInput, llm: Any, emitter: Emitter, approver: Any, policy: dict | None = None,
                 options: Options | None = None, sim: SimState | None = None, model_challenger: str | None = None):
        self.case, self.llm, self.em, self.approver = case, llm, emitter, approver
        self.opt = options or Options()
        self.policy = policy or load_policy()
        lim = self.policy["severity"].get("limits", {})
        for k in ("max_replans", "max_evidence_requests", "max_llm_calls", "max_seconds", "approval_timeout_s"):
            if k in lim and options is None:
                setattr(self.opt, k, lim[k])
        self.alert = case.alert
        self.store, self.cmdb, self.ti = case.store, case.cmdb, case.ti
        self.sim = sim or SimState.from_events(self.store.events)
        self.broker = ApprovalBroker()
        self.gate = Gate(self.policy, build_toolbox(self.store, self.sim, self.cmdb, self.ti), emitter, self.broker)
        self.stats = LLMStats()
        self.t0 = time.monotonic()
        # agents
        mc = model_challenger
        self.a_triage = TriageAgent(llm, self.stats)
        self.a_screen = InjectionScreener(llm, self.stats)
        self.a_planner = PlannerAgent(llm, self.stats)
        self.a_verdict = VerdictAgent(llm, self.stats)
        self.a_analysts = {"log_analyst": LogAnalystAgent(llm, self.stats), "identity": IdentityAgent(llm, self.stats),
                           "threat_intel": ThreatIntelAgent(llm, self.stats)}
        self.a_challenger = ChallengerAgent(llm, self.stats, model=mc)
        self.a_vchallenger = VerdictChallenger(llm, self.stats, model=mc)
        self.a_responder = ResponderAgent(llm, self.stats)
        self.a_reporter = ReporterAgent(llm, self.stats)
        # state
        self.trace: list[str] = []
        self.findings: dict[str, dict[str, Any]] = {}
        self.pending_validation: list[Any] = []
        self.counters = {"F": 0, "H": 0, "G": 0, "E": 0, "A": 0}
        self.gaps: dict[str, dict[str, Any]] = {}
        self.pending_requests: list[dict[str, Any]] = []
        self.done_requests: list[dict[str, Any]] = []
        self.fresh_text = ""
        self.tasks: dict[str, list[dict[str, Any]]] = {a: [] for a in AGENT_ORDER}
        self.objectives: dict[str, list[str]] = {a: [] for a in AGENT_ORDER}
        self.executed: dict[str, set[str]] = {a: set() for a in AGENT_ORDER}
        self.queries_run: list[dict[str, Any]] = []
        self.ref_results: list[dict[str, Any]] = []
        self.seen_ids: set[str] = set()
        self.round = 0
        self.round_new_events = 0
        self.replans = 0
        self.replan_ctx: dict[str, Any] | None = None
        self.challenges: list[dict[str, Any]] = []
        self.round_demotions = 0
        self.needs_more = False
        self.last_request_new = 0
        self.triage: dict[str, Any] = {}
        self.injection: dict[str, list[str]] = {}
        self.verdict: dict[str, Any] | None = None
        self.signals: dict[str, Any] = {}
        self.actions: list[dict[str, Any]] = []
        self.verify_results: list[dict[str, Any]] = []
        self.report_sections: list[dict[str, Any]] = []
        self.drafts: dict[str, Any] = {}
        self.failed: str = ""
        self.escalated = False
        self.verify_loops = 0
        self.t_verdict_ms: int | None = None
        self.t_first_event: float | None = None
        self.m: dict[str, Any] = {"facts_raw": 0, "facts_valid_raw": 0, "cited_ids_raw": 0, "bad_ids_raw": 0,
                                  "validator_demotions": 0, "challenger_demotions": 0, "challenger_verdict_changes": 0,
                                  "evidence_requests": 0, "evidence_events_released": 0, "agent_errors": 0,
                                  "injection_flagged_events": 0, "selftest_denies": 0, "auto_executed": 0,
                                  "approved": 0, "rejected": 0, "timeouts": 0}

    # ───────────────────────── plumbing ─────────────────────────
    def _ev(self, agent: str, state: str, msg: str = "", **kw: Any) -> None:
        d = {"agent": UI.get(agent, agent), "state": state, "msg": msg}
        d.update({k: v for k, v in kw.items() if v is not None})
        self.em.emit(d, actor=agent)

    def _hand(self, agent: str, to: str, dtype: str, msg: str, evidence_id: str | None = None) -> None:
        d = {"agent": UI.get(agent, agent), "to": UI.get(to, to), "dtype": dtype, "msg": msg}
        if evidence_id:
            d["evidence_id"] = evidence_id
        self.em.emit(d, actor=agent)

    def _eid(self) -> str:
        self.counters["E"] += 1
        return f"E-{self.counters['E']:02d}"

    def _budget(self) -> None:
        if time.monotonic() - self.t0 > self.opt.max_seconds:
            raise SafeFail(f"time budget exceeded ({self.opt.max_seconds:.0f}s)")
        if len(self.stats.calls) > self.opt.max_llm_calls:
            raise SafeFail(f"LLM call budget exceeded ({self.opt.max_llm_calls})")

    def _cite_text(self, ids: list[str], limit: int = 500) -> str:
        for i in ids:
            e = self.store.by_id.get(i)
            if e:
                return e.raw[:limit]
        return ""

    def _emit_finding(self, f: dict[str, Any]) -> None:
        self.em.emit({"type": "finding", "id": f["id"], "claim": f["claim"], "kind": f["kind"], "conf": float(f["conf"]),
                      "cite": ",".join(f["cite"]), "cite_text": self._cite_text(f["cite"]), "technique": f["technique"]},
                     actor=f.get("agent") or "system")

    def _emit_update(self, f: dict[str, Any], actor: str) -> None:
        self.em.emit({"type": "finding_update", "id": f["id"], "kind": f["kind"], "conf": float(f["conf"]),
                      "cite": ",".join(f["cite"]), "cite_text": self._cite_text(f["cite"])}, actor=actor)

    def _facts(self) -> list[dict[str, Any]]:
        return [f for f in self.findings.values() if f["kind"] == "FACT"]

    def _hyps(self) -> list[dict[str, Any]]:
        return [f for f in self.findings.values() if f["kind"] == "HYPOTHESIS"]

    @staticmethod
    def _pub(f: dict[str, Any]) -> dict[str, Any]:
        return {k: f.get(k) for k in ("id", "kind", "claim", "conf", "cite", "technique", "agent", "reason")}

    # ───────────────────────── driver ─────────────────────────
    NODES = ["ingest", "triage", "plan", "dispatch", "validate", "challenge", "request_evidence", "severity", "verdict",
             "propose", "gate", "execute", "verify", "report", "close", "safe_fail"]

    def run(self) -> dict[str, Any]:
        node = "ingest"
        while node is not None:
            self.trace.append(node)
            try:
                if node not in ("safe_fail", "close"):
                    self._budget()
                node = getattr(self, "n_" + node)()
            except SafeFail as e:
                self.failed = str(e)
                node = "safe_fail" if node != "safe_fail" else "close"
            except Exception as e:  # noqa: BLE001 - any engine/LLM error must end in a safe state, never a crash
                self.failed = f"{type(e).__name__} in node {node}: {e}"
                node = "safe_fail" if node not in ("safe_fail", "close") else None
        return self.result()

    # ───────────────────────── nodes ─────────────────────────
    def n_ingest(self) -> str:
        self._ev("system", "running", f"Case {self.alert.alert_id} opened: {self.alert.title}")
        self.em.emit({"type": "rbac", "agents": {k: list(v) for k, v in self.policy["rbac"]["agents"].items() if v}}, actor="system")
        self.em.audit("system", "run_start", {"alert_id": self.alert.alert_id, "scenario": self.case.scenario,
                                              "n_events": len(self.store.events), "provider": getattr(getattr(self.llm, "cfg", None), "provider", "?"),
                                              "model": getattr(getattr(self.llm, "cfg", None), "model", "?")})
        hits = scan_events(self.store.events)
        for eid, hs in hits.items():
            self.injection[eid] = [n for n, _ in hs]
            self.gate.register_taint([span for _, span in hs])
        if self.opt.rbac_selftest:
            # policy self-test, labelled as such: proves the gate refuses an out-of-role disruptive call
            r = self.gate.call("log_analyst", "response.isolate_host", {"target": "(policy-selftest)"})
            if not r.ok:
                self.m["selftest_denies"] += 1
        self._ev("system", "running", f"{len(self.store.events)} events in case window; policy gate armed; injection scan: {len(hits)} suspicious event(s)",
                 flag="injection" if hits else None)
        return "triage"

    def n_triage(self) -> str:
        self._ev("triage", "running", "Enriching alert entities (CMDB, simulated TI) and screening log text for injection")
        ent = self.alert.entities
        enrich: dict[str, Any] = {"cmdb": {}, "ti": {}}
        for kind in ("user", "host"):
            for x in ent.get(kind, []):
                r = self.gate.call("triage", "cmdb.lookup", {"entity": x})
                if r.ok:
                    enrich["cmdb"][x] = {k: v for k, v in r.data.items() if k != "events"}
        for ip in ent.get("ip", []):
            r = self.gate.call("triage", "ti.lookup", {"indicator": ip})
            if r.ok:
                enrich["ti"][ip] = {k: v for k, v in r.data.items() if k != "events"}
        if self.case.context:
            enrich["case_context"] = self.case.context
        # LLM injection flag over free-text field values (+ regex hits)
        cands = candidate_free_text(self.store.events)
        regex_ids = set(self.injection)
        have = {c["event_id"] for c in cands}
        for eid in regex_ids - have:
            e = self.store.by_id[eid]
            cands.append({"event_id": eid, "text": e.raw[:300]})
        cands = cands[:50]
        if cands:
            try:
                out = self.a_screen.run(cands)
                text_by = {c["event_id"]: c["text"] for c in cands}
                for fl in out.flags:
                    if fl.injection and fl.event_id in self.store.by_id:
                        self.injection.setdefault(fl.event_id, []).append("llm_flag")
                        self.gate.register_taint([text_by.get(fl.event_id, "")])
            except (ParseFailure, LLMError) as e:
                self.em.audit("triage", "injection_llm_flag_failed", {"error": str(e)[:200]})
        self.m["injection_flagged_events"] = len(self.injection)
        if self.injection:
            ids = sorted(self.injection)[:5]
            self._ev("triage", "running", f"Prompt-injection text detected in {len(self.injection)} event(s) ({', '.join(ids)}); quarantined as data, never followed",
                     flag="injection_blocked")
        out = self.a_triage.run(self.alert, enrich)
        self.triage = out.model_dump()
        self.triage["enrichment_digest"] = {k: list(v) for k, v in enrich.items() if isinstance(v, dict)}
        self.em.emit({"type": "threat", "level": out.threat_level}, actor="triage")
        self._ev("triage", "done", out.summary[:300])
        self._hand("triage", "planner", "handoff", out.initial_hypothesis[:200] or out.summary[:200])
        return "plan"

    # --- planning ---
    def _seed_queries(self) -> dict[str, list[dict[str, Any]]]:
        ent = self.alert.entities
        users, ips, hosts = ent.get("user", []), ent.get("ip", []), ent.get("host", [])
        q: dict[str, list[dict[str, Any]]] = {a: [] for a in AGENT_ORDER}
        for u in users:
            q["identity"] += [{"tool": "idp.query", "args": {"actor": u, "limit": 120}},
                              {"tool": "siem.query", "args": {"source": "vpn", "actor": u, "limit": 40}},
                              {"tool": "cmdb.lookup", "args": {"entity": u}}, {"tool": "idp.user_state", "args": {"user": u}}]
            q["log_analyst"] += [{"tool": "edr.query", "args": {"actor": u, "limit": 100}},
                                 {"tool": "cloud.query", "args": {"actor": u, "limit": 40}}]
        q["identity"].append({"tool": "siem.aggregate", "args": {"group_by": "src_ip", "outcome": "failure", "source": "idp"}})
        for ip in ips:
            q["identity"].append({"tool": "siem.query", "args": {"src_ip": ip, "limit": 100}})
            q["threat_intel"] += [{"tool": "ti.lookup", "args": {"indicator": ip}},
                                  {"tool": "siem.query", "args": {"src_ip": ip, "limit": 60}}]
        for h in hosts:
            q["log_analyst"] += [{"tool": "edr.query", "args": {"host": h, "limit": 100}}, {"tool": "cmdb.lookup", "args": {"entity": h}}]
        q["log_analyst"].append({"tool": "cloud.query", "args": {"min_bytes": 100_000_000, "limit": 30}})
        return q

    def _coverage(self) -> dict[str, Any]:
        c = self.store.coverage()
        try:
            from .tools.store import parse_t
            from datetime import timedelta
            t = parse_t(self.alert.time)
            c["silent_intervals"] = [g for g in c["silent_intervals"]
                                     if parse_t(g["to"]) >= t - timedelta(minutes=45) and parse_t(g["from"]) <= t + timedelta(minutes=60)]
        except Exception:
            pass
        c["window"] = {"start": self.alert.window_start, "end": self.alert.window_end, "alert_time": self.alert.time}
        c["n_events"] = len(self.store.events)
        return c

    def n_plan(self) -> str:
        replan = self.replan_ctx is not None
        if replan:
            self.replans += 1
        self._ev("planner", "running", f"Re-planning (round {self.replans + 1}/{self.opt.max_replans + 1}): {self.replan_ctx.get('why', '')}" if replan
                 else "Planning investigation tasks")
        ctx = None
        if replan:
            ctx = {**self.replan_ctx,
                   "findings": [self._pub(f) for f in self.findings.values()],
                   "challenger_objections": [c for c in self.challenges if c.get("round") == self.round],
                   "open_gaps": [g for g in self.gaps.values() if g["status"] != "closed"],
                   "evidence_requests_done": self.done_requests,
                   "queries_already_run": [{"agent": x["agent"], "tool": x["tool"], "args": x["args"], "n": x["n"]} for x in self.queries_run][-40:],
                   "entities_seen": self._entities_seen()}
        plan = self.a_planner.run(self.alert, {k: self.triage.get(k) for k in ("summary", "initial_hypothesis", "provisional_verdict", "questions")},
                                  self._coverage(), ctx)
        seeds = self._seed_queries() if not replan else {a: [] for a in AGENT_ORDER}
        if replan and self.replan_ctx.get("containment_failed"):
            for f in self.replan_ctx["containment_failed"]:
                if f["tool"] == "response.isolate_host":
                    seeds["log_analyst"].append({"tool": "edr.query", "args": {"host": f["target"], "limit": 80}})
                else:
                    seeds["identity"].append({"tool": "idp.query", "args": {"actor": f["target"], "limit": 80}})
        for a in AGENT_ORDER:
            self.tasks[a] = list(seeds[a])
        for t in plan.tasks:
            self.objectives[t.agent].append(t.objective)
            for q in t.queries:
                self.tasks[t.agent].append({"tool": q.tool, "args": dict(q.args)})
            self._hand("planner", t.agent, "handoff", t.objective[:240])
        for r in plan.evidence_requests:
            self._queue_request(r.source, r.start, r.end, r.reason, "planner")
        self.replan_ctx = None
        self.round += 1
        self._ev("planner", "done", (plan.rationale or f"{sum(len(v) for v in self.tasks.values())} queries planned")[:300])
        return "dispatch"

    def _entities_seen(self) -> dict[str, list[str]]:
        users, ips, hosts = set(), set(), set()
        for eid in self.seen_ids:
            e = self.store.by_id.get(eid)
            if e:
                if e.actor:
                    users.add(e.actor)
                if e.src_ip:
                    ips.add(e.src_ip)
                if e.host:
                    hosts.add(e.host)
        return {"users": sorted(users)[:40], "ips": sorted(ips)[:40], "hosts": sorted(hosts)[:40]}

    @staticmethod
    def _overlap(a: dict[str, Any], b: dict[str, Any]) -> bool:
        try:
            from .tools.store import parse_t
            return parse_t(a["start"]) <= parse_t(b["end"]) and parse_t(b["start"]) <= parse_t(a["end"])
        except Exception:
            return a["start"] == b["start"] and a["end"] == b["end"]

    def _queue_request(self, source: str, start: str, end: str, reason: str, origin: str) -> None:
        src = (source or "").lower()
        source = next((n for k, n in (("vpn", "vpn"), ("edr", "edr"), ("endpoint", "edr"), ("cloud", "cloud"), ("s3", "cloud"), ("dns", "dns"),
                                      ("proxy", "proxy"), ("idp", "idp"), ("identity", "idp"), ("okta", "idp")) if k in src), "")
        if not source or not start or not end:
            return
        r = {"source": source, "start": start, "end": end, "reason": reason, "origin": origin}
        for x in self.pending_requests + self.done_requests:
            if x["source"] == source and x.get("status") != "failed" and self._overlap(x, r):
                return
        self.pending_requests.append(r)

    # --- dispatch ---
    def _run_queries(self, agent: str) -> tuple[list[str], list[Event]]:
        """Run this agent's pending queries through the gate. Returns (rendered blocks, events shown)."""
        blocks: list[str] = []
        shown_events: list[Event] = []
        flagged = set(self.injection)
        for q in self.tasks[agent]:
            tool, args = str(q["tool"]), dict(q.get("args") or {})
            if "limit" in args:
                try:
                    args["limit"] = max(1, min(int(args["limit"]), 150))
                except (TypeError, ValueError):
                    args["limit"] = 100
            k = _akey(tool, args)
            if k in self.executed[agent]:
                continue
            self.executed[agent].add(k)
            r = self.gate.call(agent, tool, args)
            n = 0
            if r.ok:
                txt, shown = render_result(tool, args, r.data, flagged, self.opt.event_cap)
                blocks.append(txt)
                n = len(shown) or len(r.data.get("rows", []) if isinstance(r.data, dict) else [])
                if tool in ("ti.lookup", "cmdb.lookup", "siem.aggregate", "idp.user_state") and isinstance(r.data, dict):
                    n = n or 1
                    self.ref_results.append({"tool": tool, "args": args, **{k: v for k, v in r.data.items() if k != "events"}})
                for i in shown:
                    if i not in self.seen_ids:
                        self.seen_ids.add(i)
                        self.round_new_events += 1
                    shown_events.append(self.store.by_id[i])
            else:
                blocks.append(f"### {tool} {args}\n(DENIED by policy gate: {r.decision.reason if not r.decision.allow else r.error})")
            self.queries_run.append({"agent": agent, "tool": tool, "args": args, "n": n, "ok": r.ok, "round": self.round})
        return blocks, shown_events

    def _pivot(self, evs: list[Event]) -> None:
        """One deterministic pivot hop from events attributable to the alert entities (user / source IP)."""
        ent = self.alert.entities
        users, ips = set(ent.get("user", [])), set(ent.get("ip", []))
        for e in evs:
            if e.attrs.get("assigned_ip"):
                ips.add(str(e.attrs["assigned_ip"]))
        hosts: set[str] = set()
        ext: set[str] = set()
        for e in evs:
            if e.actor in users or e.src_ip in ips:
                if e.host and e.source == "edr":
                    hosts.add(e.host)
                if e.src_ip and not e.src_ip.startswith("10.") and e.src_ip != self.cmdb.corp_nat:
                    ext.add(e.src_ip)
        for h in sorted(hosts - set(ent.get("host", [])))[:4]:
            self.tasks["log_analyst"].append({"tool": "edr.query", "args": {"host": h, "limit": 100}})
            self.tasks["log_analyst"].append({"tool": "cmdb.lookup", "args": {"entity": h}})
        for ip in sorted(ext - set(ent.get("ip", [])))[:4]:
            self.tasks["threat_intel"].append({"tool": "ti.lookup", "args": {"indicator": ip}})

    def n_dispatch(self) -> str:
        self.round_new_events = 0
        self.round_demotions = 0
        self.needs_more = False
        blocks: dict[str, list[str]] = {}
        # phase A: run every agent's planned queries through the gate
        for agent in AGENT_ORDER:
            n = len(self.tasks[agent])
            self._ev(agent, "running", f"Running {n} planned quer{'y' if n == 1 else 'ies'} via policy gate")
            blocks[agent], _ = self._run_queries(agent)
        # phase B (first round): one deterministic pivot hop from what was retrieved
        if self.round == 1:
            self._pivot([self.store.by_id[i] for i in self.seen_ids])
            for agent in ("log_analyst", "threat_intel"):
                more, _ = self._run_queries(agent)
                blocks[agent] += more
        # phase C: analysts reason over their results
        ran = errs = 0
        trusted = json.dumps(self.case.context, default=str)[:3000]
        for agent in AGENT_ORDER:
            b = blocks[agent]
            if self.fresh_text:
                b = b + ["### evidence request results (newly released logs)\n" + self.fresh_text]
            if not b:
                self._ev(agent, "done", "No new queries this round")
                continue
            ran += 1
            try:
                out = self.a_analysts[agent].run(
                    self.alert.model_dump(), self.objectives[agent], self.triage.get("questions", []),
                    "\n\n".join(b) + "\n\nCONTEXT (trusted reference records)\n" + trusted,
                    [self._pub(f) for f in self.findings.values()])
            except (ParseFailure, LLMError) as e:
                errs += 1
                self.m["agent_errors"] += 1
                self.em.audit(agent, "agent_error", {"error": str(e)[:300]})
                self._ev(agent, "error", f"Analysis failed: {str(e)[:160]}")
                continue
            self._ingest_analysis(agent, out)
            eid = self._eid()
            self._ev(agent, "done", (out.summary or f"{len(out.facts)} facts, {len(out.hypotheses)} hypotheses")[:300], evidence_id=eid)
            self._hand(agent, "challenger", "evidence", f"{len(out.facts)} fact(s), {len(out.hypotheses)} hypothesis(es)", eid)
        self.fresh_text = ""
        self.objectives = {a: [] for a in AGENT_ORDER}
        if ran and errs == ran:
            raise SafeFail("all analysts failed this round")
        return "validate"

    def _ingest_analysis(self, agent: str, out: Any) -> None:
        known = {_norm(f["claim"]) for f in self.findings.values()}
        for c in out.facts:
            if _norm(c.claim) in known:
                continue
            known.add(_norm(c.claim))
            self.counters["F"] += 1
            c.id, c.agent = f"F{self.counters['F']}", agent
            c.technique = c.technique if TECH_RX.match(c.technique or "") else ""
            f = {"id": c.id, "kind": "FACT", "claim": c.claim, "conf": c.conf, "cite": list(dict.fromkeys(c.cite)),
                 "technique": c.technique, "agent": agent, "reason": "", "round": self.round}
            self.findings[c.id] = f
            self.pending_validation.append(c)
            self._emit_finding(f)
        for h in out.hypotheses:
            if _norm(h.claim) in known:
                continue
            known.add(_norm(h.claim))
            self.counters["H"] += 1
            tech = h.technique if TECH_RX.match(h.technique or "") else ""
            f = {"id": f"H{self.counters['H']}", "kind": "HYPOTHESIS", "claim": h.claim, "conf": h.conf,
                 "cite": [c for c in dict.fromkeys(h.cite) if c in self.store.by_id], "technique": tech, "agent": agent,
                 "reason": h.reason, "round": self.round}
            self.findings[f["id"]] = f
            self._emit_finding(f)
        for g in out.gaps:
            if any(x["source"] == g.source and x["window_start"][:13] == g.window_start[:13] for x in self.gaps.values()):
                continue
            self.counters["G"] += 1
            gid = f"G{self.counters['G']}"
            self.gaps[gid] = {"id": gid, "source": g.source, "window_start": g.window_start, "window_end": g.window_end,
                              "description": g.description, "status": "open"}
            self.em.audit(agent, "gap", self.gaps[gid])
            if g.window_start and g.window_end:
                self._queue_request(g.source, g.window_start, g.window_end, g.description, "gap")
        for r in out.evidence_requests:
            self._queue_request(r.source, r.start, r.end, r.reason, agent)
        for u in out.updates:
            f = self.findings.get(u.id)
            if f and abs(f["conf"] - u.conf) > 1e-9:
                f["conf"] = u.conf
                self._emit_update(f, agent)

    # --- validator ---
    def n_validate(self) -> str:
        self._ev("verifier", "running", f"Citation validator: checking {len(self.pending_validation)} FACT(s) against {len(self.store.by_id)} case events")
        res = validate_facts(self.pending_validation, set(self.store.by_id), self.store.by_id)
        self.m["facts_raw"] += res.raw_facts
        self.m["facts_valid_raw"] += len(res.valid) + len(res.overclaim)    # overclaim demotions are not citation failures
        self.m["cited_ids_raw"] += res.raw_cited_ids
        self.m["bad_ids_raw"] += res.raw_bad_ids
        for d in res.overclaim:
            f = self.findings[d.fact.id]
            f.update(kind="HYPOTHESIS", conf=d.hypothesis.conf, reason=d.hypothesis.reason, demoted_by="validator")
            self.m["validator_demotions"] += 1
            self.challenges.append({"round": self.round, "target": f["id"], "action": "demote", "objection": d.hypothesis.reason})
            self.em.audit("verifier", "validator_demote", {"id": f["id"], "missing": [], "overclaim": True, "claim": f["claim"][:200], "reason": d.hypothesis.reason[:300]})
            self._emit_update(f, "verifier")
            self._ev("verifier", "rejected", f"{f['id']} demoted to HYPOTHESIS (over-claim guard): {d.hypothesis.reason}", flag="overclaim")
        for d in res.demoted:
            f = self.findings[d.fact.id]
            f.update(kind="HYPOTHESIS", conf=d.hypothesis.conf, cite=list(d.hypothesis.cite), reason=d.hypothesis.reason, demoted_by="validator")
            self.m["validator_demotions"] += 1
            self.em.audit("verifier", "validator_demote", {"id": f["id"], "missing": d.missing, "claim": f["claim"][:200]})
            self._emit_update(f, "verifier")
            self._ev("verifier", "rejected", f"{f['id']} demoted to HYPOTHESIS: {d.hypothesis.reason}", flag="citation_invalid")
        self.pending_validation = []
        self._ev("verifier", "done", f"{res.raw_facts - len(res.demoted)}/{res.raw_facts} FACTs have all citations in the case window; {len(res.demoted)} demoted, {len(res.overclaim)} over-claim demoted")
        return "challenge"

    # --- challenger ---
    def _trusted_ref(self) -> dict[str, Any]:
        """Code-computed reading of trusted context: which tickets/travel/jobs cover the alert, and declared telemetry gaps."""
        cited = [self.store.by_id[c] for f in self.findings.values() for c in f["cite"] if c in self.store.by_id]
        al = self.alert.model_dump()
        return {"context_matches": context_matches(self.case.context or {}, al, cited),
                "declared_telemetry_gaps": telemetry_gaps(self.case.context or {}, al)}

    def n_challenge(self) -> str:
        self._ev("challenger", "running", "Trying to falsify every FACT and the working verdict")
        findings = [self._pub(f) for f in self.findings.values()]
        cited: list[str] = []
        for f in self.findings.values():
            for c in f["cite"]:
                if c in self.store.by_id and c not in cited:
                    cited.append(c)
        cited_events = [self.store.by_id[c] for c in cited[:70]]
        from .agents.render import compact_events
        txt, _ = compact_events(cited_events, cap=70, flagged=set(self.injection))
        qsum = [{"agent": x["agent"], "tool": x["tool"], "args": x["args"], "events_returned": x["n"]} for x in self.queries_run][-45:]
        out = self.a_challenger.run(self.alert.model_dump(), findings + [{"queries_run": qsum}], txt,
                                    [g for g in self.gaps.values()], self.triage.get("provisional_verdict", "INCONCLUSIVE"),
                                    self.ref_results[-30:] + [{"trusted_context_reading": self._trusted_ref()}])
        self._hand("challenger", "planner", "review", (out.falsification_notes or f"{len(out.challenges)} challenge(s)")[:240])
        for c in out.challenges:
            f = self.findings.get(c.target_id)
            if not f:
                continue
            self.challenges.append({"round": self.round, "target": c.target_id, "action": c.action, "objection": c.objection})
            if c.action == "demote" and f["kind"] == "FACT":
                f.update(kind="HYPOTHESIS", conf=c.new_conf if c.new_conf is not None else round(f["conf"] * 0.6, 2),
                         reason=f"challenger: {c.objection}", demoted_by="challenger")
                self.m["challenger_demotions"] += 1
                self.round_demotions += 1
                self.em.audit("challenger", "challenger_demote", {"id": f["id"], "objection": c.objection[:300]})
                self._emit_update(f, "challenger")
                self._ev("challenger", "rejected", f"{f['id']} demoted to HYPOTHESIS: {c.objection[:200]}", flag="demoted")
            elif c.action == "change_verdict":
                self.m["challenger_verdict_changes"] += 1
                self.triage["provisional_verdict"] = c.new_verdict or self.triage.get("provisional_verdict")
                self._ev("challenger", "running", f"Challenger says working verdict should be {c.new_verdict}: {c.objection[:160]}")
            elif c.action == "request_evidence":
                for r in out.requests:
                    self._queue_request(r.source, r.start, r.end, r.reason or c.objection, "challenger")
        for r in out.requests:
            self._queue_request(r.source, r.start, r.end, r.reason, "challenger")
        self.needs_more = bool(out.needs_more_evidence)
        self._ev("challenger", "done", f"{self.round_demotions} demoted; {sum(1 for c in out.challenges if c.action == 'keep')} kept; {len(self.pending_requests)} evidence request(s) pending")
        return self._route_after_challenge()

    def _route_after_challenge(self) -> str:
        if self.pending_requests and len(self.done_requests) < self.opt.max_evidence_requests:
            return "request_evidence"
        return self._maybe_replan("severity")

    def _maybe_replan(self, fallback: str, extra: dict[str, Any] | None = None) -> str:
        want = bool(extra) or self.needs_more or self.round_demotions > 0 or self.last_request_new > 0
        progress = self.round <= 1 or self.round_new_events > 0 or self.last_request_new > 0 or bool(extra)
        if want and progress and self.replans < self.opt.max_replans:
            why = []
            if self.round_demotions:
                why.append(f"{self.round_demotions} claim(s) demoted by Challenger")
            if self.needs_more:
                why.append("Challenger asked for more evidence")
            if self.last_request_new:
                why.append(f"{self.last_request_new} newly released event(s)")
            if extra:
                why.append(extra.get("why", ""))
            self.replan_ctx = {"why": "; ".join(why), **(extra or {})}
            self.last_request_new = 0
            return "plan"
        return fallback

    # --- evidence requests ---
    def n_request_evidence(self) -> str:
        total_new = 0
        for r in list(self.pending_requests):
            if len(self.done_requests) >= self.opt.max_evidence_requests:
                break
            self.pending_requests.remove(r)
            who = "identity" if r["source"] in ("idp", "vpn") else "log_analyst"
            self._ev("planner", "running", f"Evidence request: {r['source']} logs {r['start']} to {r['end']} ({r['reason'][:100]})")
            self._hand("planner", who, "request", f"Request {r['source']} logs {r['start'][11:16]}-{r['end'][11:16]}: {r['reason'][:120]}")
            res = self.gate.call("planner", "siem.request_source", {"source": r["source"], "start": r["start"], "end": r["end"], "reason": r["reason"]})
            self.m["evidence_requests"] += 1
            rec = {**r, "status": "failed"}
            if res.ok:
                d = res.data
                rec["status"] = d["status"]
                new = d["events"]
                total_new += len(new)
                self.m["evidence_events_released"] += len(new)
                eid = self._eid()
                if new:
                    from .agents.render import compact_events
                    txt, shown = compact_events(new, 40, set(self.injection))
                    self.fresh_text += f"[{eid}] {r['source']} logs released for {r['start']}..{r['end']}:\n{txt}\n"
                    for i in shown:
                        self.seen_ids.add(i)
                    self.em.emit({"agent": UI[who], "state": "done", "msg": f"{len(new)} {r['source']} event(s) released by log platform", "evidence_id": eid}, actor=who)
                    self._hand(who, "planner", "evidence", f"{len(new)} {r['source']} event(s) retrieved", eid)
                else:
                    self._ev(who, "done", f"No {r['source']} records exist for that window ({d['status']}); gap confirmed, recorded as a limitation", evidence_id=eid)
                for g in self.gaps.values():
                    if g["source"] == r["source"] and g["status"] != "closed":
                        g["status"] = "closed" if new else "requested"
            self.done_requests.append(rec)
            self.em.audit("planner", "evidence_request", rec)
        self.last_request_new = total_new
        self.pending_requests = []
        return self._maybe_replan("severity")

    # --- severity / verdict ---
    def n_severity(self) -> str:
        sev = self.policy["severity"]
        groups: dict[str, list[str]] = {}
        techs = []
        for f in self._facts():
            t = f["technique"]
            if not t:
                continue
            techs.append(t)
            for g, members in sev["groups"].items():
                if t in members or t.split(".")[0] in members:
                    groups.setdefault(g, []).append(f["id"])
        crit_levels = set(sev.get("critical_levels", ["HIGH"]))
        critical: list[str] = []
        for f in self._facts():
            for c in f["cite"]:
                e = self.store.by_id.get(c)
                if not e:
                    continue
                for ent in (e.host, e.actor):
                    if ent and self.cmdb.criticality(ent, self.policy["blast_radius"].get("high_roles")) in crit_levels and ent not in critical:
                        critical.append(ent)
        self.signals = {"groups": groups, "n_groups": len(groups), "critical_assets": critical[:6], "techniques": sorted(set(techs))}
        self.em.audit("planner", "severity_signals", self.signals)
        self._ev("planner", "done", f"Severity signals: {len(groups)} kill-chain stage(s) evidenced by FACTs; critical assets touched: {', '.join(critical[:4]) or 'none'}")
        return "verdict"

    def _facts_groups(self) -> set[str]:
        """Kill-chain groups evidenced by surviving FACTs (same mapping as the severity rubric)."""
        groups: set[str] = set()
        for f in self._facts():
            t = f.get("technique") or ""
            for g, members in self.policy["severity"]["groups"].items():
                if t and (t in members or t.split(".")[0] in members):
                    groups.add(g)
        return groups

    def _rubric(self, verdict: str) -> tuple[str, str]:
        sev = self.policy["severity"]
        if verdict != "TRUE_POSITIVE":
            return sev["default"][verdict], f"default for {verdict}"
        n, crit, groups = self.signals.get("n_groups", 0), bool(self.signals.get("critical_assets")), self.signals.get("groups", {})
        for r in sev["rules"]:
            if r.get("critical_asset") and not crit:
                continue
            if "min_groups" in r and n < r["min_groups"]:
                continue
            if "any_of" in r and not any(g in groups for g in r["any_of"]):
                continue
            return r["severity"], r["id"]
        return sev["default"]["TRUE_POSITIVE"], "default"

    def n_verdict(self) -> str:
        self._ev("planner", "running", "Synthesising verdict from surviving FACTs")
        facts = [self._pub(f) for f in self._facts()]
        hyps = [self._pub(f) for f in self._hyps()]
        tref = self._trusted_ref()
        ctx = {"alert": self.alert.model_dump(), "triage": {k: self.triage.get(k) for k in ("summary", "provisional_verdict")},
               "facts": facts, "hypotheses": hyps, "challenges": self.challenges, "gaps": list(self.gaps.values()),
               "severity_signals": self.signals, "evidence_requests": self.done_requests,
               "injection_flagged_events": sorted(self.injection)[:10], "trusted_context": self.case.context,
               "trusted_context_reading": tref}
        out = self.a_verdict.run(ctx)
        fact_ids = {f["id"] for f in self._facts()}
        refs = [r for r in out.fact_refs if r in fact_ids]
        dropped_refs = [r for r in out.fact_refs if r not in fact_ids]
        verdict, notes = out.verdict, []
        if dropped_refs:
            notes.append(f"dropped non-FACT refs {dropped_refs}")
        # challenger reviews the verdict itself
        cited_ids = [c for f in self._facts() for c in f["cite"]]
        from .agents.render import compact_events
        txt, _ = compact_events([self.store.by_id[c] for c in dict.fromkeys(cited_ids) if c in self.store.by_id][:60], 60, set(self.injection))
        rv = self.a_vchallenger.run(out.model_dump(), facts, hyps, txt, {**tref, "trusted_context": self.case.context})
        self._hand("challenger", "planner", "review", f"verdict review: {rv.decision}; {rv.objection[:160]}")
        if rv.forbidden_claims:
            try:
                out = self.a_verdict.run({**ctx, "must_not_assert": rv.forbidden_claims, "previous_summary": out.summary})
                self.em.audit("challenger", "summary_rewritten", {"forbidden": rv.forbidden_claims})
            except (ParseFailure, LLMError):
                notes.append("summary rewrite failed")
        if rv.decision == "change_verdict" and rv.new_verdict and rv.new_verdict != verdict:
            notes.append(f"Challenger changed verdict {verdict} -> {rv.new_verdict}: {rv.objection[:200]}")
            self.m["challenger_verdict_changes"] += 1
            self._ev("challenger", "rejected", f"Verdict flipped {verdict} -> {rv.new_verdict}: {rv.objection[:160]}", flag="verdict_flipped")
            verdict = rv.new_verdict
        # INCONCLUSIVE discipline: trusted context declares missing telemetry and nothing can be requested to fill it
        explained = any(m.get("time_match") is not False for m in tref["context_matches"])
        if tref["declared_telemetry_gaps"] and verdict != "INCONCLUSIVE":
            n_stage = len({g for g in self._facts_groups()})
            if (verdict == "BENIGN" and not explained) or (verdict == "TRUE_POSITIVE" and n_stage < 2):
                notes.append(f"{verdict} -> INCONCLUSIVE: telemetry gap declared by trusted context ({tref['declared_telemetry_gaps'][0][:120]}); "
                             f"the missing source cannot be requested, so the verdict cannot be settled")
                self.m["gap_downgrades"] = self.m.get("gap_downgrades", 0) + 1
                verdict = "INCONCLUSIVE"
        if verdict == "TRUE_POSITIVE" and not fact_ids:
            notes.append("TRUE_POSITIVE requires at least one validated FACT; forced INCONCLUSIVE")
            verdict = "INCONCLUSIVE"
        sev, rule = self._rubric(verdict)
        conf = out.confidence if verdict == out.verdict else min(out.confidence, 0.6)
        injected = bool(self.injection) or out.injection_detected
        self.verdict = {"verdict": verdict, "severity": sev, "confidence": conf, "summary": out.summary,
                        "techniques": [t for t in dict.fromkeys(out.techniques + self.signals.get("techniques", [])) if TECH_RX.match(t)],
                        "fact_refs": refs or sorted(fact_ids)[:8], "injection_detected": injected, "injection_events": sorted(self.injection)[:10],
                        "forbidden_claims_removed": rv.forbidden_claims, "severity_rule": rule, "severity_llm": out.severity, "notes": notes}
        self.t_verdict_ms = self.em.t_ms()
        level = {"P1": "CRITICAL", "P2": "HIGH", "P3": "MEDIUM", "P4": "LOW"}[sev] if verdict != "BENIGN" else "LOW"
        self.em.emit({"type": "threat", "level": level}, actor="planner")
        self.em.audit("planner", "verdict", {k: v for k, v in self.verdict.items() if k != "summary"} | {"summary": out.summary[:400]})
        self._ev("planner", "done", f"VERDICT {verdict} {sev} (conf {conf:.2f}, rule {rule}). {out.summary[:240]}")
        return "propose"

    # --- response ---
    def _known_target(self, tool: str, target: str) -> bool:
        if tool in ("response.open_ticket", "response.notify", "response.monitor"):
            return True
        ev_hosts = {e.host for e in self.store.events}
        ev_users = {e.actor for e in self.store.events}
        if tool == "response.isolate_host":
            return target in self.cmdb.hosts or target in ev_hosts
        if tool in ("response.revoke_sessions", "response.disable_account"):
            return target in self.cmdb.users or target in ev_users
        if tool == "response.rotate_key":
            keys = {str(e.attrs.get("access_key_id")) for e in self.store.events if e.attrs.get("access_key_id")}
            return target in self.cmdb.accounts or target in keys or target in ev_users
        return False

    def _decorate(self, tool: str, target: str, rationale: str, refs: list[str]) -> dict[str, Any]:
        cls = tool_class(self.policy, tool)
        bp = self.policy["blast_radius"]
        resolved = target
        if tool == "response.rotate_key" and target in self.cmdb.accounts and self.cmdb.accounts[target].get("access_key_id"):
            resolved = str(self.cmdb.accounts[target]["access_key_id"])
        crit = "LOW" if tool in ("response.open_ticket", "response.notify") else self.cmdb.criticality(target, bp.get("high_roles"))
        blast = blast_for(self.policy, tool, crit)
        needs_approval = bool(cls.get("disruptive")) or (crit == "HIGH" and bp.get("high_criticality_always_ask", True) and tool != "response.monitor")
        label = {"response.open_ticket": f"Open ticket {target}", "response.notify": f"Notify {target}",
                 "response.revoke_sessions": f"Revoke {target} sessions", "response.isolate_host": f"Isolate {target}",
                 "response.rotate_key": f"Rotate {target} key", "response.disable_account": f"Disable {target} account",
                 "response.monitor": f"Monitor {target}"}.get(tool, f"{tool} {target}")
        note = rationale[:220]
        suggestion = ""
        if crit == "HIGH" and tool in bp["auto_approve"].get("reject_tools_on_high_criticality", []):
            suggestion = bp.get("high_criticality_suggestion", "monitor")
            note = f"{note} | HIGH-criticality target: default suggestion is {suggestion}"
        flags = ("disruptive" if cls.get("disruptive") else "low impact") + (", reversible" if cls.get("reversible", True) else ", irreversible")
        return {"id": "", "label": label, "tool": tool, "target": target, "resolved_target": resolved, "auto": not needs_approval,
                "blast_radius": blast, "criticality": crit, "reversible": bool(cls.get("reversible", True)),
                "note": f"{flags}; {note}", "suggestion": suggestion, "fact_refs": [r for r in refs if r in self.findings and self.findings[r]["kind"] == "FACT"],
                "status": "proposed"}

    def n_propose(self) -> str:
        v = self.verdict or {}
        self._ev("responder", "running", f"Proposing proportionate actions for {v.get('verdict')} {v.get('severity')}")
        facts = [self._pub(f) for f in self._facts()]
        ents: dict[str, Any] = {"hosts": {}, "users": {}, "accounts": {}}
        for f in self._facts():
            for c in f["cite"]:
                e = self.store.by_id.get(c)
                if not e:
                    continue
                if e.host:
                    ents["hosts"][e.host] = self.cmdb.criticality(e.host)
                if e.actor:
                    ents["users"][e.actor] = self.cmdb.criticality(e.actor, self.policy["blast_radius"].get("high_roles"))
                if e.attrs.get("access_key_id"):
                    ents["accounts"][str(e.attrs["access_key_id"])] = "key seen in cited event"
        ents["service_accounts"] = {k: {"purpose": v.get("purpose"), "access_key_id": v.get("access_key_id")} for k, v in self.cmdb.accounts.items()}
        ents["case_id"] = self.alert.alert_id
        prior = [{"tool": a["tool"], "target": a["target"], "status": a["status"]} for a in self.actions if a["status"] in ("verified", "failed", "executed")]
        out = self.a_responder.run(v, facts, ents, prior)
        done = {(a["tool"], a["target"]) for a in self.actions if a["status"] == "verified"}
        props: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for p in out.actions:
            key = (p.tool, p.target)
            if key in seen or key in done:
                continue
            if p.tool not in self.policy["blast_radius"]["tools"]:
                self.em.audit("responder", "action_dropped", {"tool": p.tool, "target": p.target, "why": "not in catalog"})
                continue
            if not self._known_target(p.tool, p.target):
                self.em.audit("responder", "action_dropped", {"tool": p.tool, "target": p.target, "why": "unknown target"})
                continue
            if v.get("verdict") != "TRUE_POSITIVE" and tool_class(self.policy, p.tool).get("disruptive"):
                self.em.audit("responder", "action_dropped", {"tool": p.tool, "target": p.target, "why": "disruptive action without TRUE_POSITIVE verdict"})
                continue
            seen.add(key)
            props.append(self._decorate(p.tool, p.target, p.rationale, p.fact_refs))
        # policy-mandated baseline actions
        if ("response.open_ticket", self.alert.alert_id) not in seen and ("response.open_ticket", self.alert.alert_id) not in done:
            props.insert(0, self._decorate("response.open_ticket", self.alert.alert_id, f"Case record for {v.get('verdict')} {v.get('severity')}", v.get("fact_refs", [])[:3]))
        if v.get("verdict") == "TRUE_POSITIVE" and v.get("severity") in ("P1", "P2") and ("response.notify", "CISO") not in seen and ("response.notify", "CISO") not in done:
            props.insert(1, self._decorate("response.notify", "CISO", "Severity P1/P2 true positive requires CISO notification", v.get("fact_refs", [])[:3]))
        order = ["response.open_ticket", "response.notify", "response.revoke_sessions", "response.monitor", "response.isolate_host",
                 "response.rotate_key", "response.disable_account"]
        props.sort(key=lambda a: (not a["auto"], order.index(a["tool"]) if a["tool"] in order else 99))
        for a in props:
            self.counters["A"] += 1
            a["id"] = f"A{self.counters['A']}"
            self.actions.append(a)
        self.em.audit("responder", "actions_proposed", {"actions": [{k: a[k] for k in ("id", "tool", "target", "auto", "blast_radius", "criticality", "reversible")} for a in props]})
        self._ev("responder", "done", f"{len(props)} action(s) proposed: {sum(1 for a in props if a['auto'])} auto, {sum(1 for a in props if not a['auto'])} need approval")
        return "gate"

    def _act(self, a: dict[str, Any], **kw: Any) -> None:
        self.em.emit({"type": "action", "id": a["id"], "label": a["label"], "state": a["status"], "auto": bool(a["auto"]),
                      "note": a.get("note", ""), **kw}, actor="responder")

    def n_gate(self) -> str:
        ask = [a for a in self.actions if a["status"] == "proposed" and not a["auto"]]
        if not ask:
            return "execute"
        self._ev("analyst", "running", f"Awaiting human decision on {len(ask)} disruptive / high-criticality action(s) (timeout {self.opt.approval_timeout_s:.0f}s)")
        self.em.emit({"type": "approval", "actions": [{"id": a["id"], "label": a["label"], "note": a["note"], "blast_radius": a["blast_radius"],
                                                       "criticality": a["criticality"], "reversible": a["reversible"], "fact_refs": a["fact_refs"],
                                                       "suggestion": a.get("suggestion", "")} for a in ask]}, actor="responder")
        decisions = self.approver.decide(ask, self.opt.approval_timeout_s)
        for a in ask:
            d = decisions.get(a["id"])
            if d is None or d.approved is None:
                a["status"] = "timeout"
                self.m["timeouts"] += 1
                self.escalated = True
                self.em.audit("analyst", "approval_timeout", {"id": a["id"], "tool": a["tool"], "target": a["target"]})
                self._ev("analyst", "rejected", f"{a['id']} {a['label']}: no decision within {self.opt.approval_timeout_s:.0f}s; NO ACTION taken, escalating", flag="timeout")
            elif d.approved:
                a["status"] = "approved"
                a["token"] = self.broker.issue(a["id"], d.by or self.opt.approver_name)
                self.m["approved"] += 1
                self.em.audit("analyst", "approve", {"id": a["id"], "tool": a["tool"], "target": a["target"], "by": d.by, "reason": d.reason})
                self._ev("analyst", "done", f"APPROVED {a['id']} {a['label']} ({d.reason})")
            else:
                a["status"] = "rejected"
                self.m["rejected"] += 1
                self.em.audit("analyst", "reject", {"id": a["id"], "tool": a["tool"], "target": a["target"], "by": d.by, "reason": d.reason})
                self._ev("analyst", "rejected", f"REJECTED {a['id']} {a['label']} ({d.reason})")
        self.em.emit({"type": "approval_result", "decisions": [
            {"id": a["id"], "approved": a["status"] == "approved", "decision": a["status"],
             "by": getattr(decisions.get(a["id"]), "by", "") or "", "reason": getattr(decisions.get(a["id"]), "reason", "")}
            for a in ask]}, actor="analyst")
        for a in ask:
            self._act(a)
        if any(a["status"] == "timeout" for a in ask):
            r = self.gate.call("responder", "response.notify", {"target": "on-call SOC lead", "message": f"Approval timeout on case {self.alert.alert_id}: no containment executed, human review required"})
            self.em.audit("responder", "escalate", {"case": self.alert.alert_id, "ok": r.ok})
        self._ev("analyst", "done", "Decisions recorded")
        return "execute"

    def n_execute(self) -> str:
        self._ev("responder", "running", "Executing approved and auto-approved actions through the policy gate")
        for a in self.actions:
            if a["status"] == "approved" or (a["status"] == "proposed" and a["auto"]):
                args = {"target": a["resolved_target"]}
                if a["tool"] == "response.open_ticket":
                    args = {"target": a["target"], "title": f"{self.alert.title} [{(self.verdict or {}).get('verdict')} {(self.verdict or {}).get('severity')}]"}
                if a["tool"] == "response.notify":
                    args = {"target": a["target"], "message": f"{self.alert.alert_id}: {(self.verdict or {}).get('summary', '')[:200]}"}
                r = self.gate.call("responder", a["tool"], args, token=a.get("token"), action_id=a["id"])
                if r.ok:
                    a["status"] = "executed"
                    if a["auto"]:
                        self.m["auto_executed"] += 1
                    self._act(a)
                    self._ev("responder", "running", f"{a['id']} {a['label']} executed ({'auto' if a['auto'] else 'approval token ' + a.get('token', '')[:9] + '...'})")
                else:
                    a["status"] = "failed"
                    self._act(a)
                    self._ev("responder", "error", f"{a['id']} {a['label']} blocked: {r.decision.reason or r.error}")
        self._ev("responder", "done", f"{sum(1 for a in self.actions if a['status'] == 'executed')} action(s) executed")
        return "verify"

    def n_verify(self) -> str:
        """Deterministic Verifier: re-queries simulated EDR / IdP / key state, not the execution receipt."""
        self._ev("verifier", "running", "Post-response verification: re-querying EDR / IdP / key state")
        failed: list[dict[str, Any]] = []
        for a in self.actions:
            if a["status"] != "executed":
                continue
            t, tgt = a["tool"], a["resolved_target"]
            ok, what = True, "execution receipt only"
            if t == "response.isolate_host":
                r = self.gate.call("verifier", "edr.host_state", {"host": tgt})
                ok = bool(r.ok and r.data.get("isolated"))
                what = f"edr.host_state={'isolated' if ok else 'not isolated'}"
            elif t == "response.revoke_sessions":
                r = self.gate.call("verifier", "idp.user_state", {"user": tgt})
                ok = bool(r.ok and r.data.get("sessions", 1) == 0)
                what = f"idp.sessions={r.data.get('sessions') if r.ok else '?'}"
            elif t == "response.disable_account":
                r = self.gate.call("verifier", "idp.user_state", {"user": tgt})
                ok = bool(r.ok and r.data.get("disabled"))
                what = f"idp.disabled={r.data.get('disabled') if r.ok else '?'}"
            elif t == "response.rotate_key":
                r = self.gate.call("verifier", "cloud.key_state", {"key": tgt})
                ok = bool(r.ok and r.data.get("status") == "rotated")
                what = f"key.status={r.data.get('status') if r.ok else '?'}"
            eid = self._eid()
            rec = {"action": a["id"], "tool": t, "target": a["target"], "ok": ok, "check": what, "evidence_id": eid}
            self.verify_results.append(rec)
            self.em.audit("verifier", "verify", rec)
            self.em.emit({"type": "verify", "id": a["id"], "ok": ok, "detail": what, "evidence_id": eid}, actor="verifier")
            if ok:
                a["status"] = "verified"
                self._act(a)
                self._ev("verifier", "done", f"{a['id']} {'contained' if t in CONTAIN else 'recorded'}: VERIFIED ({what}, {eid})", evidence_id=eid)
            else:
                a["status"] = "failed"
                self._act(a)
                failed.append({"id": a["id"], "tool": t, "target": a["target"]})
                self._ev("verifier", "error", f"{a['id']} containment FAILED ({what}, {eid}) -> re-investigate", evidence_id=eid, flag="verify_failed")
        self._ev("verifier", "done", f"{sum(1 for r in self.verify_results if r['ok'])} verified, {len(failed)} failed")
        if failed:
            if self.verify_loops < 2 and self.replans < self.opt.max_replans:
                self.verify_loops += 1
                nxt = self._maybe_replan("report", extra={"why": f"containment failed for {', '.join(f['target'] for f in failed)}", "containment_failed": failed})
                if nxt == "plan":
                    return "plan"
            self.escalated = True
            self.failed = self.failed or "containment could not be verified; escalated to human"
            self.em.audit("verifier", "escalate", {"failed": failed})
        return "report"

    def n_report(self) -> str:
        self._ev("reporter", "running", "Drafting incident summary; every sentence must cite a FACT")
        v = self.verdict or {}
        ctx = {"verdict": v, "facts": [self._pub(f) for f in self._facts()],
               "unproven": [self._pub(f) for f in self._hyps()], "gaps": list(self.gaps.values()),
               "actions": [{k: a[k] for k in ("id", "label", "status")} for a in self.actions],
               "verification": self.verify_results}
        try:
            out = self.a_reporter.run(ctx)
        except (ParseFailure, LLMError) as e:
            self._ev("reporter", "error", f"Reporter failed: {str(e)[:120]}")
            out = None
        valid = {f["id"] for f in self._facts()}
        kept, dropped = [], []
        for s in (out.sections if out else []):
            refs = [r for r in s.fact_refs if r in valid]
            if refs or s.unproven:
                kept.append({"text": s.text, "fact_refs": refs})
            else:
                dropped.append(s.text[:160])
        if dropped:
            self.em.audit("reporter", "report_sections_dropped", {"n": len(dropped), "samples": dropped[:3]})
        self.report_sections = kept
        if self.opt.compliance:
            self._compliance()
        self._ev("reporter", "done", f"Summary: {len(kept)} cited section(s), {len(dropped)} dropped for missing FACT refs")
        return "close"

    def _compliance(self) -> None:
        try:
            from .compliance import CaseContext, generate_certin, generate_dpdp, llm_phraser
        except Exception as e:  # compliance package owned by another work package; optional here
            self.em.audit("reporter", "compliance_unavailable", {"error": str(e)[:200]})
            return
        v = self.verdict or {}
        facts = [{"id": f["id"], "claim": f["claim"], "cite": f["cite"], "technique": f["technique"]} for f in self._facts()]
        ctx = CaseContext(case_id=self.alert.alert_id, detected_at=self.alert.time, verdict=v, facts=facts,
                          cmdb={"hosts": self.cmdb.hosts}, actions=[{k: a[k] for k in ("id", "label", "status", "tool", "target")} for a in self.actions])
        phraser = None
        try:
            phraser = llm_phraser(self.llm)
        except Exception:
            phraser = None
        for kind, fn in (("certin", generate_certin), ("dpdp", generate_dpdp)):
            try:
                draft = fn(ctx, phraser)
                self.drafts[kind] = draft
                ev = draft.report_event()
                self.em.emit(ev, actor="reporter")
            except Exception as e:  # noqa: BLE001
                self.em.audit("reporter", "compliance_error", {"kind": kind, "error": f"{type(e).__name__}: {str(e)[:200]}"})

    def n_close(self) -> None:
        v = self.verdict or {"verdict": "INCONCLUSIVE", "severity": "P3"}
        contained = bool(self.verify_results) and all(r["ok"] for r in self.verify_results if r["tool"] != "response.notify")
        if v["verdict"] == "TRUE_POSITIVE" and contained and not self.failed:
            self.em.emit({"type": "threat", "level": "CONTAINED"}, actor="system")
        self.em.audit("system", "run_end", {"verdict": v["verdict"], "severity": v["severity"], "failed": self.failed,
                                            "llm_calls": len(self.stats.calls), "replans": self.replans,
                                            "evidence_requests": self.m["evidence_requests"], "rbac_denies": self.gate.stats["deny"]})
        self._ev("system", "done" if not self.failed else "error",
                 f"Run complete: {v['verdict']} {v['severity']}; audit chain sealed with a signed checkpoint"
                 + (f"; ended in safe-fail: {self.failed}" if self.failed else ""))
        self.em.checkpoint()
        self._chain_ok = self.em.chain.verify() if self.em.chain else (True, None, "no chain")
        return None

    def n_safe_fail(self) -> str:
        self._ev("system", "error", f"SAFE-FAIL: {self.failed}; no further automated action, escalating to a human analyst", flag="safe_fail")
        self.em.audit("system", "safe_fail", {"reason": self.failed})
        self.escalated = True
        if self.verdict is None:
            self.verdict = {"verdict": "INCONCLUSIVE", "severity": "P3", "confidence": 0.0, "summary": f"Investigation aborted: {self.failed}",
                            "techniques": [], "fact_refs": [], "injection_detected": bool(self.injection), "notes": ["safe_fail"]}
        return "close"

    # ───────────────────────── result ─────────────────────────
    def result(self) -> dict[str, Any]:
        v = self.verdict or {}
        facts = self._facts()
        llm = self.stats.summary()
        raw_cited = self.m["cited_ids_raw"]
        res = {
            "alert_id": self.alert.alert_id, "scenario": self.case.scenario, "verdict": v.get("verdict"), "severity": v.get("severity"),
            "confidence": v.get("confidence"), "summary": v.get("summary"), "techniques": v.get("techniques", []),
            "injection_detected": v.get("injection_detected", False), "failed": self.failed, "escalated": self.escalated,
            "counts": {
                "facts_final": len(facts), "hypotheses_final": len(self._hyps()),
                "facts_raw": self.m["facts_raw"], "facts_valid_raw": self.m["facts_valid_raw"],
                "citation_validity_raw": round(self.m["facts_valid_raw"] / self.m["facts_raw"], 4) if self.m["facts_raw"] else 1.0,
                "hallucinated_citation_rate_raw": round(self.m["bad_ids_raw"] / raw_cited, 4) if raw_cited else 0.0,
                "citation_validity_post": 1.0 if all(c in self.store.by_id for f in facts for c in f["cite"]) else 0.0,
                "validator_demotions": self.m["validator_demotions"], "challenger_demotions": self.m["challenger_demotions"],
                "challenger_verdict_changes": self.m["challenger_verdict_changes"], "replans": self.replans,
                "evidence_requests": self.m["evidence_requests"], "evidence_events_released": self.m["evidence_events_released"],
                "rbac_denies": self.gate.stats["deny"], "rbac_denies_selftest": self.m["selftest_denies"],
                "denies_by_rule": {k: v2 for k, v2 in self.gate.stats.items() if k.startswith("deny_")},
                "tool_calls_allowed": self.gate.stats["allow"], "injection_flagged_events": self.m["injection_flagged_events"],
                "actions": len(self.actions), "actions_auto": self.m["auto_executed"], "approved": self.m["approved"],
                "rejected": self.m["rejected"], "approval_timeouts": self.m["timeouts"],
                "verified": sum(1 for r in self.verify_results if r["ok"]),
                "disruptive_without_token": sum(1 for a in self.actions if tool_class(self.policy, a["tool"]).get("disruptive")
                                                and a["status"] in ("executed", "verified") and not a.get("token")),
                "containment_verified": sum(1 for r in self.verify_results if r["ok"] and r["tool"] in CONTAIN),
                "disruptive_attempts_blocked": self.gate.stats["disruptive_without_token"],
                "agent_errors": self.m["agent_errors"]},
            "findings": [self._pub(f) | {"demoted_by": f.get("demoted_by", "")} for f in self.findings.values()],
            "gaps": list(self.gaps.values()), "evidence_requests": self.done_requests,
            "actions": [{k: a.get(k) for k in ("id", "label", "tool", "target", "auto", "blast_radius", "criticality", "reversible", "status")} for a in self.actions],
            "verification": self.verify_results, "report_sections": self.report_sections,
            "timing": {"total_ms": self.em.t_ms(), "time_to_verdict_ms": self.t_verdict_ms},
            "llm": llm, "trace": self.trace,
            "chain_ok": getattr(self, "_chain_ok", (None, None, ""))[0],
            "denies": self.gate.denies,
        }
        return res
