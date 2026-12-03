# PS 06 "Sentinel" traceability

**Count: 22 requirements. 18 Running, 4 Simulated, 0 Planned-only.** (Dec 2026, Round-1 MVP, commit of this file.)

## Source of the requirement text (read this first)
The official PS 06 problem-statement text is **not stored anywhere in this repo**. The 22 requirement labels below are copied verbatim, in order, from the "PS 06 coverage grid" line of `PLAN.md` (slide 3 section, line 135):

> ingest, dynamic plan, triage, log analysis, identity/context, threat intel, summarise, response coordination, correlate, timeline, affected entities, facts vs hypotheses, request evidence, severity per policy, proportionate actions, verify execution, audit, RBAC, approval, immutable logs, safe failure, defensive only.

Those are our own breakdown of the PS, cross-checked against `PLAN.md` Appendix A ("PS 06 traceability"). Before submission, someone should compare them to the organisers' PS 06 PDF; if the PDF has a requirement we have no row for, add it here and change the deck chip.

## Status definitions
- **Running**: the code exists in this repo and executed in the recorded Kesar run (`backend/replays/kesar-latest.*`) or is covered by a test in `backend/tests/`.
- **Simulated**: the PRAHARI logic is real, but what it acts on or queries is a simulation we built (fixtures / in-memory state). It would need a real integration to be production.
- **Planned**: not built. (None at present.)

Paths are relative to `backend/` unless they start with `prahari-ui/`.

| # | PS 06 requirement (verbatim, PLAN.md:135) | Implemented by | Status | Honest note |
|---|---|---|---|---|
| 1 | ingest | `prahari/graph.py` `Engine.n_ingest`; `prahari/schemas.py` `Alert`/`Event`; `prahari/run.py` `load_case` | Running | Ingests an alert JSON plus a JSONL event window. No live SIEM webhook (not built). |
| 2 | dynamic plan | `Engine.n_plan`, `_maybe_replan` (max 3 re-plans, `policy/severity.yaml` limits); `agents/planner.py` | Running | Plan version changes when coverage gaps or Challenger objections appear. |
| 3 | triage | `Engine.n_triage`; `agents/triage.py` `TriageAgent`, `InjectionScreener` | Running | |
| 4 | log analysis | `agents/analysts.py` `LogAnalystAgent`; `tools/store.py` `CaseStore.query/aggregate`; `Engine.n_dispatch` | Running | Queries a JSONL log store, not a production SIEM. |
| 5 | identity/context | `agents/analysts.py` `IdentityAgent`; `context.py`; `tools/store.py` `Cmdb`; `data/scenarios/kesar/cmdb.yaml` | Simulated | IdP and CMDB are fixtures generated from `data/canon.yaml`. |
| 6 | threat intel | `agents/analysts.py` `ThreatIntelAgent`; `tools/store.py` `TiCache` ("simulated TI (cached fixture)") | Simulated | Cached fixture scores, no live TI feed. |
| 7 | summarise | `Engine.n_report`; `agents/reporter.py` `ReporterAgent`; `compliance/certin.py`, `compliance/dpdp.py` (every sentence must cite a FACT) | Running | CERT-In/DPDP output is a draft with TO-FILL fields, not a filing. |
| 8 | response coordination | `agents/responder.py` `ResponderAgent`; `Engine.n_propose`, `n_gate` | Running | Proposal and gating are real; execution is simulated (see 15). |
| 9 | correlate | `Engine.n_dispatch`, `_pivot`, `_entities_seen`, `_overlap` | Running | |
| 10 | timeline | `prahari-ui/index.html` Timeline tab and ATT&CK kill-chain strip, built from the emitted event stream (`prahari/events.py`) | Running | There is no standalone "timeline reconstruction" backend node; the timeline is the ordered, timestamped event/finding stream. |
| 11 | affected entities | `Engine._entities_seen`; findings' entity fields; CERT-In block "5. Affected systems" (`compliance/certin.py`) | Running | |
| 12 | facts vs hypotheses | `evidence/validator.py` `validate_facts` (uncited FACT is demoted to HYPOTHESIS, over-claim guard); `Engine.n_validate`, `n_challenge`; `agents/challenger.py` | Running | Tests: `tests/test_engine_units.py::test_validator_demotes_missing_and_uncited`, `test_overclaim_guard_*`. |
| 13 | request evidence | `Engine.n_request_evidence`; `tools/store.py` `request_source`; `siem.request_source` in `policy/rbac.yaml` | Running | Requests are served from the same simulated store. |
| 14 | severity per policy | `policy/severity.yaml`; `Engine.n_severity`, `_rubric` (deterministic, FACT-only) | Running | |
| 15 | proportionate actions | `policy/blast_radius.yaml`; `Engine._decorate`, `n_propose`; `policy/gate.py` `blast_for`; `tools/sim.py` (`isolate_host`, `rotate_key`, ...) | Simulated | Blast-radius and proportionality logic is real; the actions change an in-memory `SimState`, not a real EDR/IdP. |
| 16 | verify execution | `Engine.n_verify`; `tools/sim.py` `host_state/user_state/key_state` | Simulated | Verifier re-queries the simulated state; failure loops back (`test_verify_failure_loops_back`). |
| 17 | audit | `audit/chain.py` `AuditChain`; `events.py` `Emitter.audit`; `tools/verify_chain.py` | Running | Every emitted event is a chain entry. Kesar chain: 195 entries, 18 signed checkpoints, verified. |
| 18 | RBAC | `policy/rbac.yaml`; `policy/gate.py` `tool_allowed`, `Gate.call` | Running | Test: `test_gate_allow_and_deny_rbac`; recorded run contains a labelled `gate_deny` self-test. |
| 19 | approval | `policy/gate.py` `ApprovalBroker` (tokens); `policy/approval.py` `QueueApprover`; `server.py` `/ws` approval round-trip; UI approval card | Running | Disruptive calls without a token are refused (`test_disruptive_needs_token`). The recorded Kesar run used the auto-policy approver (`--approval auto`); the replay UI applies the recorded decisions. A live human click works only via the `/ws` server. It is a Python approval broker, not LangGraph `interrupt()`. |
| 20 | immutable logs | `audit/chain.py` (SHA-256 hash chain), `audit/signer_client.py` + `signer/signer.py` (Ed25519 checkpoints; agents never hold the key) | Running | Tamper-evident, not immutable storage. Tests: `tests/test_audit.py` (50 mutations detected, forged/truncated checkpoint cases). |
| 21 | safe failure | `Engine.n_safe_fail`; `SafeFail`; budgets in `policy/severity.yaml`; approval timeout means no action plus escalation | Running | Tests: `test_llm_error_goes_to_safe_fail`, `test_llm_budget_safe_fail`, `test_approval_timeout_means_no_action_and_escalation`. |
| 22 | defensive only | Tool registry `tools/__init__.py` `build_toolbox` and `policy/rbac.yaml` allowlists contain only read/query tools and `response.*` containment tools | Running | Defensive by construction (no offensive tool exists to call). There is no separate written scope statement in code and no dedicated test; add one if a judge asks. |

## Totals
Running: 1, 2, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 17, 18, 19, 20, 21, 22 = **18**.
Simulated: 5, 6, 15, 16 = **4**.
Planned: none.

Not counted as requirements, and not built: live SIEM/EDR/cloud connectors, MCP servers, LangGraph `interrupt()`, DuckDB, Ollama Foundation-Sec model (all on the finale roadmap, see deck slide 6).
