# PRAHARI SOC War Room (UI)

Single-file UI (`index.html`) re-themed from the APEX "Society Office" dashboard. UI derived from APEX (MIT) — mahak867/ai-dev-engine.

## What changed vs APEX
- Branding: title, top bar, wall sign "PRAHARI SOC".
- 9 dev agents -> Triage, Planner, LogAnalyst, Identity, ThreatIntel, Challenger, Responder, Verifier + human Analyst (approval desk). Same character renderer; name maps (STAGE_OF, REPLY, idle chatter) updated.
- Zones: TRIAGE + PLANNING, INVESTIGATION FLOOR, APPROVAL DESK, EVIDENCE + MEMORY, THREAT INTEL (was LOUNGE), AUDIT VAULT (geometry unchanged). Whiteboard "INCIDENT", pipeline board TRIAGE/INVEST/CHALLENGE/APPROVE/VERIFY, "QUALITY" screen -> THREAT LEVEL (LOW -> HIGH -> CONTAINED).
- Evidence hand-offs show labels (E-01..E-06) on the carried document.
- Overlay text scales up when the canvas is shown smaller (split layout).
- Split layout (58/42, stacked under 900px): Incident Timeline, Findings (FACT/HYPOTHESIS, Challenger flips a row), Audit Chain (SHA-256 via crypto.subtle, pure-JS fallback; Verify / Tamper (demo); red flash + banner, static under prefers-reduced-motion).
- Human-approval card (modal); demo auto-resolves after ~4 s (approve, approve, reject) unless you click.
- Offline scripted demo (~90 s) via the same handleMsg path; "Replay demo" button. Removed: sandbox panel, usage card, API-key controls.

## Polish + side-panel pass
- Room labels now nudge away from agent tags/bodies and each other (eased, drawn under the tags); LOUNGE renamed THREAT INTEL.
- HTML mirrors of the unreadable wall boards: pipeline stepper (done ticked, current highlighted) and a colour-coded threat badge (LOW / ELEVATED / HIGH / CONTAINED) above the canvas; wall boards kept.
- Idle chatter is SOC-only; after containment it switches to on-topic lines ("chain intact", "watching egress", "IOC cached").
- Tamper state: ~40% red tint pulsing twice then settling (static under prefers-reduced-motion), red glow/border on the canvas and panel, Audit Vault floor/lights turn red, broken entry badged TAMPERED, later entries "unverifiable", top banner.
- Agent roster strip under the canvas (shirt-colour dot, status/last action, tool-permission count; counts are illustrative); canvas column and side panel bottoms align; the panel scrolls internally.
- Clock and all numerals in IBM Plex Mono (Pixelify only for brand/section titles). Footer: "Built by Team Zero Trust Issues - GENISYS '27".
- Side panel redesigned: incident header (INC-2041, severity pill, Investigating -> Awaiting approval -> Contained, MTTI timer, stat tiles) and tabs Timeline / Findings / Actions / Audit. Timeline rail with agent-coloured icon nodes and relative + absolute times; finding cards with citation chips, confidence bars and an animated Challenger downgrade; per-action state stepper (CFO account shown Rejected: disproportionate); audit entries drawn as a linked chain with short hash chips, Verify chain / Tamper (demo) and an "N/N entries verified" / "broken at #4" status line.

## Run
- Open `index.html` directly, or `index.html?demo=1`. With no reachable backend it auto-plays the demo.
- With a backend: WebSocket `/ws` (same URL logic as APEX).

## Event schema (WebSocket JSON)
- `{agent, state, msg, to?, evidence_id?, dtype?, flag?}` — state: running|done|error|rejected; `to` makes it a hand-off; `agent:"System"` with running/done starts/ends the run. The original APEX `{type:'agent_event', status, dialogue}` still works.
- `{type:'approval', actions:[{label, note?}]}` — shows the card; decisions are sent back as `{action:'approval', decisions:[{id,label,approved}]}`.
- `{type:'audit', agent, event, payload:{msg}}` — appended to the client-side hash chain.
- Also: `{type:'threat', level}`, `{type:'finding', id, claim, kind, conf, cite}`, `{type:'finding_update', id, kind, conf, cite}`.
