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

## WP5: wired to real backend runs
Event sources, in order of preference (the top bar says which one is on screen):
1. **LIVE**: WebSocket to the backend. Default `ws(s)://<host>/ws`; override with `?ws=host:port` or a full `ws://…/ws` URL. Retries 6 times.
2. **REPLAY**: `?replay=<url>` loads a recorded `replays/<run>.jsonl` (`{t_ms, event}` per line) and re-emits it at recorded timing. Controls: play/pause, 1x/2x/4x (`?speed=`), scrubber (seek rebuilds state by fast-forwarding), restart. Badge: `REPLAY OF REAL RUN <run_id> · model · date`, or `SAMPLE REPLAY` when the meta event says `sample:true`. With no params and no backend it tries `replays/kesar-latest.jsonl`.
3. **SCRIPTED DEMO** (`?demo=1`, or the last resort): the built-in story, badge `SCRIPTED DEMO`. It is not a recorded run.

Query params: `ws`, `replay`, `demo=1`, `speed=1|2|4`, `pubkey=<url to SPKI PEM>`, `chain=<url to chain.jsonl>`. Serve the folder over http (`python3 -m http.server`) so `fetch` works.

### Event schema (all optional unless noted)
- Node `{agent,state,msg,flag?}`; hand-off `{agent,to,dtype,msg,evidence_id?}`. Agents without a character (e.g. Reporter) appear in feed and timeline only.
- `{type:'finding', id, claim, kind, conf, cite, cite_text, technique}`; `cite` = comma-separated event ids; `cite_text` = string, array, or `{event_id: raw line}`. Clicking a cite chip opens the proof drawer. `finding_update` adds optional `note`.
- `{type:'threat', level}` (LOW, MEDIUM, ELEVATED, HIGH, CRITICAL, CONTAINED), optional `severity`.
- `{type:'approval', actions:[{id,label,note,blast_radius,criticality,reversible,fact_refs,suggestion?}]}`. HIGH blast radius or criticality shows a warning row. Decision comes from the UI (live), or from `{type:'approval_result', decisions:[{id,approved,reason?}]}` (replay); a recording without one gets defaults after 4 s (reject when `suggestion` contains "monitor").
- `{type:'action', id, label, state, auto?, note?, …}` for auto-executed A1-A3 and state changes; `{type:'verify', id, ok, detail, evidence_id?}`. `ok:false` shows "FAILED → re-investigate" and loops the action back; a later execute/verify can reach Verified. Without these events the UI infers from Responder/Verifier node messages.
- `{type:'report', kind:'certin'|'dpdp', sections:[{text, fact_refs}]}` → Reports tab; `[F#]` chips jump to the finding. CERT-In clock counts down from `detected_at`.
- `{type:'rbac', agents:{name:[tools]}}` → roster tool counts (hidden until received).
- `{type:'meta', run_id, model, date, sample?, case_id?, detected_at?, pubkey_pem?}` → badge, clock origin, public key.
- `{type:'audit', …}`: full chain entry `{seq,ts,actor,kind,payload,prev_hash,hash}` is recomputed in the browser exactly like `verify_chain.py` (canonical JSON, sorted keys, no whitespace, `prev_hash || canonical`, SHA-256, genesis 64 zeros; `type` and `_*` keys excluded). The schema form `{seq,ts,actor,event,payload_digest,prev,hash}` carries no payload, so it can only be link-checked; if a sibling `<run>.chain.jsonl` (or `?chain=`) exists, the matching full entries are used instead. `kind:'checkpoint'` entries show a seal icon; Ed25519 signatures are verified with `crypto.subtle` when a public key is available (`?pubkey=`, `pubkey_pem` in meta, or the "Public key…" button), otherwise the UI says to run `verify_chain.py`. "Download chain (JSONL)" saves the in-memory chain (tampered if you tampered).

### Files
- `replays/sample.jsonl` (+ `sample.pubkey.pem`, `sample.chain.jsonl`): hand-authored SAMPLE, regenerate with `node replays/make_sample.mjs`; verify with `python3 backend/tools/verify_chain.py replays/sample.chain.jsonl replays/sample.pubkey.pem`.
- `tests/hash_parity.mjs`: `node tests/hash_parity.mjs` checks the README worked example hex, the pure-JS SHA-256 fallback, and the sample chain and signatures.
- Timeline times are incident time (IST) from `detected_at`; scripted demo runs at 6x.
