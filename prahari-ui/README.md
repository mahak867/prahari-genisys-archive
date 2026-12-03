# PRAHARI SOC War Room (UI)

Single-file UI (`index.html`) re-themed from the APEX "Society Office" dashboard. UI derived from APEX (MIT) — mahak867/ai-dev-engine.

## What changed vs APEX
- Branding: title, top bar, wall sign "PRAHARI SOC".
- 9 dev agents -> Triage, Planner, LogAnalyst, Identity, ThreatIntel, Challenger, Responder, Verifier + human Analyst (approval desk). Same character renderer; name maps (STAGE_OF, REPLY, idle chatter) updated.
- Zones: TRIAGE + PLANNING, INVESTIGATION FLOOR, APPROVAL DESK, EVIDENCE + MEMORY, LOUNGE, AUDIT VAULT (geometry unchanged). Whiteboard "INCIDENT", pipeline board TRIAGE/INVEST/CHALLENGE/APPROVE/VERIFY, "QUALITY" screen -> THREAT LEVEL (LOW -> HIGH -> CONTAINED).
- Evidence hand-offs show labels (E-01..E-06) on the carried document.
- Overlay text scales up when the canvas is shown smaller (split layout).
- Split layout (58/42, stacked under 900px): Incident Timeline, Findings (FACT/HYPOTHESIS, Challenger flips a row), Audit Chain (SHA-256 via crypto.subtle, pure-JS fallback; Verify / Tamper (demo); red flash + banner, static under prefers-reduced-motion).
- Human-approval card (modal); demo auto-resolves after ~4 s (approve, approve, reject) unless you click.
- Offline scripted demo (~90 s) via the same handleMsg path; "Replay demo" button. Removed: sandbox panel, usage card, API-key controls.

## Run
- Open `index.html` directly, or `index.html?demo=1`. With no reachable backend it auto-plays the demo.
- With a backend: WebSocket `/ws` (same URL logic as APEX).

## Event schema (WebSocket JSON)
- `{agent, state, msg, to?, evidence_id?, dtype?, flag?}` — state: running|done|error|rejected; `to` makes it a hand-off; `agent:"System"` with running/done starts/ends the run. The original APEX `{type:'agent_event', status, dialogue}` still works.
- `{type:'approval', actions:[{label, note?}]}` — shows the card; decisions are sent back as `{action:'approval', decisions:[{id,label,approved}]}`.
- `{type:'audit', agent, event, payload:{msg}}` — appended to the client-side hash chain.
- Also: `{type:'threat', level}`, `{type:'finding', id, claim, kind, conf, cite}`, `{type:'finding_update', id, kind, conf, cite}`.
