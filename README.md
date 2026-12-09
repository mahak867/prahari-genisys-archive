# PRAHARI: the AI SOC analyst that proves its work

Team **Zero Trust Issues** (Chennai Institute of Technology). Built for GENISYS '27 (E-Cell MNIT Jaipur), problem statement **PS 06 "Sentinel: An Agentic SOC Analyst"**, with a follow-on concept for Goa Buildathon '27.

This repository is the archive of that work. PRAHARI turns a security alert plus surrounding logs into a **cited verdict**: every claim is a FACT that points at raw log event ids (or a HYPOTHESIS with a confidence), a second "Challenger" agent tries to overturn the first answer, disruptive actions need a human approval token, and every step is written to a **hash-chained, Ed25519-checkpointed audit log** that can be re-verified offline.

| Member | Role |
|---|---|
| Mahak Fahad (Lead) | Agents & orchestration |
| Roshini R | Pitch & product |
| Kanish Karthikeyan | Security data & audit chain |
| Annika Meril Babu | Frontend & War Room UI |

All data in the repo is **synthetic** (the fictional "Kesar Fintech" incident INC-2041); see `backend/data/README.md`. Treat the results below as hackathon-prototype numbers from a small synthetic set, not as evidence of production performance.

## Repository layout

| Path | What it is |
|---|---|
| `backend/` | Python package `prahari` (engine, agents, policy, audit, compliance), the evaluation harness, tests, the signer process, recorded runs and results |
| `prahari-ui/` | "SOC War Room" single-file UI (`index.html`) that renders a live WebSocket run, a recorded replay, or a scripted demo; verifies the audit chain in the browser |
| `site/` | Static hosting bundle built by `tools/build_site.sh`: the UI defaulting to the recorded Kesar replay, plus `site/goa/` |
| `deck/` | Pitch decks (PPTX + PDF) and `deck/src/build.js`, which builds the PS 06 deck from a `deck_numbers.json` so no metric is typed by hand; see `deck/FINALISE.md` |
| `goa-demo/` | Static concept page, screenshots and a short concept video for the Goa Buildathon idea |
| `docs/ps06_traceability.md` | Mapping of 22 PS 06 requirements to code, marked Running / Simulated |
| `research/` | Rival scans, compliance notes (CERT-In, DPDP) and Goa Buildathon research |
| `PLAN.md`, `UPGRADES.md`, `TEAM.md` | Master plan, Round-1 upgrade decisions, team and roles |

## Backend (`backend/prahari`)

The investigation engine is a plain-Python state machine (`graph.py`) whose node names mirror a LangGraph graph (a LangGraph port was planned, not done):

`ingest > triage > plan > dispatch > [log, identity, threat-intel] > validate > challenge > (replan | request evidence | severity) > verdict > propose > gate > execute > verify > report > close`, with `safe_fail` on errors or budget breach.

- `agents/`: LLM agents with strict-JSON prompts (`agents/prompts/*.md`): Triage, Planner, LogAnalyst, Identity, ThreatIntel, Challenger, Responder, Reporter, plus an injection screener.
- `evidence/validator.py`: code (not the model) checks that each FACT cites only events in the case window and demotes over-claims to hypotheses.
- `guard/`: prompt-injection scanning and wrapping of untrusted log text.
- `policy/`: RBAC per agent (`rbac.yaml`), severity rubric, blast-radius rules, and `gate.py`, which only lets disruptive tools run with a valid approval token; no human decision within the timeout means no action.
- `audit/`: append-only hash chain (`chain.py`) with periodic Ed25519 checkpoints made by a separate signer process (`signer/signer.py`); the hash rule is documented in `audit/README.md`. `tools/verify_chain.py` verifies a chain offline.
- `compliance/`: templates and a clock for CERT-In incident reports and DPDP breach assessments, where each sentence carries FACT ids.
- `tools/`: simulated case store, CMDB and threat-intel cache that agents query (simulated, not real integrations).
- `llm.py`: Gemini via its OpenAI-compatible endpoint, with an on-disk response cache and a `replay` provider for offline runs.
- `server.py`: FastAPI app with `/health` and a `/ws` endpoint that streams a run and handles the approval round trip.
- `run.py`: CLI, `python -m prahari.run <scenario|alert.json> [--provider gemini|replay] [--emit replays/<run>.jsonl]`.

### Evaluation (`backend/eval`)

A synthetic labelled set of 60 alerts (dev 20 / test 40, labels frozen by hash) and a one-shot LLM baseline to compare against. `python -m eval.run_eval` produces per-run metrics (citation validity, hallucinated-citation rate, verdict accuracy, Challenger overturns, injection block rate, safety checks, audit-chain tamper test). See `backend/eval/README.md` for definitions and `backend/eval/TUNING.md` for tuning notes.

Results committed under `backend/results/`: `dev-r0`, `dev-r1`, a partial `dev-r2`, a `smoke-n3` smoke run, and a partial `test-r1` (case files only, no `metrics.json`, so no complete held-out result is committed). Per-run numbers and CIs are in each run's `metrics.md`; the dev split was also used for tuning, so its numbers are optimistic.

### Running it

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q -m "not integration"      # offline; the integration test needs a live Gemini key
```

Live runs need `LLM_API_KEY` (see `prahari/config.py`); recorded runs can be re-played with the `replay` provider.

## UI and recorded replay

`prahari-ui/index.html` has three event sources: LIVE (WebSocket to the backend), REPLAY (`?replay=<file.jsonl>` of a recorded run) and a built-in SCRIPTED DEMO (`?demo=1`, not a real run). To view the recorded Kesar run:

```bash
python3 -m http.server -d site     # then open http://localhost:8000/
```

`node prahari-ui/tests/hash_parity.mjs` checks that the browser hash/signature code matches the Python chain rule. Details and the event schema are in `prahari-ui/README.md`. Rebuild `site/` with `tools/build_site.sh`.

## Tests and CI

`.github/workflows/backend-tests.yml` runs the backend pytest suite (excluding the live-LLM integration test) on every push to `main` and on pull requests.

## Status and caveats

- Round-1 MVP; the deck deadlines and event logistics in `PLAN.md` / `deck/goa/SUBMISSION_CHECKLIST.md` are historical and some claims there are marked UNVERIFIED.
- Tools, CMDB, threat intel and response actions are simulations; nothing here touches real infrastructure.
- Deck QR/demo URLs point at a deployment that is not part of this repo.
- UI derived from APEX (MIT), `mahak867/ai-dev-engine`.
