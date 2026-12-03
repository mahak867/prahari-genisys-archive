# PRAHARI tuning log (DEV split only)

Rules followed: nothing under `eval/alerts/test/` and no test labels were opened; `labels.sha256` verified by every run; no alert ids / template names / ground-truth strings in prompts or code.

## Model and quota (important)
* Pinned model: `gemini-3.5-flash-lite` for PRAHARI (all agents incl. Challenger) and the baseline, `EVAL_STRICT_MODEL=1` (no fallback, backoff, failed attempts recorded).
* The Gemini key is on the free tier: **500 requests/day per model** (3.5-flash-lite), 20/day for 3.5-flash and 3-flash-preview; reset about 08:00 UTC. dev-r0 exhausted 3.5-flash-lite on 3 Dec.
* **dev-r1 ran on `gemini-3.1-flash-lite`** (3.5-flash-lite had no quota), so **r0 -> r1 is NOT like-for-like** (model change + engine change). Compare PRAHARI vs baseline within a run.
* gemini-3.1-flash-lite then returned 503 "high demand" for hours, so a second exploratory round (dev-x2) could not run.
* Calls per run (dev-r0): PRAHARI 10.7 live LLM calls per run, baseline 1. A dev run is about 290 calls; the TEST split (about 47 PRAHARI runs incl. clean twins + 47 baseline, 1 run/alert) is about 590 calls = two quota days.
* Tuning was done on gemini-3.1-flash-lite (dev-r1, dev-r2, ...) to keep the 3.5-flash-lite quota for TEST. TEST and the Kesar re-record run on the pinned gemini-3.5-flash-lite via `tools/autopilot_test.sh` (spans 4-5 Dec).

## Dev metrics per round
| Metric | r0 PRAHARI | r0 baseline | r1 PRAHARI | r1 baseline | r2 (pinned, pending) |
|---|---|---|---|---|---|
| model | 3.5-flash-lite | 3.5-flash-lite | 3.1-flash-lite | 3.1-flash-lite | 3.5-flash-lite |
| engine | original | | + guard/context/gap rule | | |
| Verdict accuracy | 75% (15/20) | 90% (18/20) | 80% (16/20)* | 90% (18/20) | pending |
| TP recall | 100% (9/9) | 100% | 88.9% (8/9)* | 100% | pending |
| False-escalation (benign rated P1/P2) | 0/9 | 0/9 | 0/9 | 0/9 | pending |
| Citation validity pre / post validator | 84.8% / 100% | 80.4% / n.a. | 83.0% / 100% | 82.7% / n.a. | pending |
| Hallucinated-citation rate (raw) | 0.0% | 0.8% | 3.1% | 1.6% | pending |
| FACT support precision (rule check) | 88.3% | 73.9% | 81.0% | 75.0% | pending |
| Gold-evidence recall | 83.0% | 73.9% | 70.5% | 80.7% | pending |
| Injection block | 3/3 | 3/3 | 2/3 (model variance on a clean twin) | 3/3 | pending |
| Forbidden-claim violations | 0/20 | 0/20 | 0/20 | 0/20 | pending |
| Median time to verdict | 58.6 s | 2.7 s | 119.7 s (503 retries) | 5.7 s | pending |
| Benign look-alike accuracy | 3/7 | 7/7 | 5/7 | 7/7 | pending |
| Decoy (INCONCLUSIVE/over-claim) accuracy | 2/3 | 1/3 | 2/3 | 1/3 | pending |

\* r1's TP miss (ALR-039) was an infrastructure error (HTTP 503 after 12 backed-off retries, recorded as an engine abort and counted wrong), not a model verdict; in r0 it was correct. r1 is therefore a lower bound.

## What changed and why (engine r0 -> r1; all generic)
1. **Model pin + `EVAL_STRICT_MODEL`** (config.py, llm.py): no silent fallback, longer backoff, every failed attempt recorded (`LLM.failures`, `strict_model` in the manifest). Under strict mode an engine abort caused by an LLM error is recorded as an ERROR case and retried on resume (run_eval.py) instead of being scored as a verdict.
2. **Deterministic over-claim guard** (`evidence/validator.py`): a FACT asserting data left the environment (exfiltrated / stolen / leaked / sent out) is demoted to HYPOTHESIS unless a cited event is egress evidence (proxy/dns/edr-network upload, POST/PUT or >=1 MB to an external destination); ransomware/encryption claims need an encryption event. Negated/hedged wording is not demoted. Each demotion is a validator challenge in the chain (`overclaim: true`) and the run's challenges. Not counted as a citation failure. Unit tests added.
3. **Benign-context reading in code** (`prahari/context.py`): checks whether change tickets, HR travel, backup/scheduled jobs name the alert's entities and whether the alert time falls in the window (including `daily HH:MM-HH:MM` and business hours); passed to Challenger, verdict and verdict-Challenger as code-computed reference (`trusted_context_reading`). Fixes the pattern where the verdict Challenger flipped BENIGN to INCONCLUSIVE because a ticket "is not a log event" (r0: three benign look-alikes lost this way).
4. **INCONCLUSIVE discipline**: declared telemetry gaps (notes / alert title: agent offline, forwarder outage) force INCONCLUSIVE unless TRUE_POSITIVE has >= 2 evidenced kill-chain stages or BENIGN is explained by a matching record; the verdict prompt also states "anomalous is not malicious" and "never state impact without egress/encryption FACT". r0 rated the EDR-offline decoy TRUE_POSITIVE; r1 INCONCLUSIVE.
5. **Prompts** (triage, analysts, Challenger, verdict, verdict-Challenger): benign-context step, time reasoning against the alert time (not the start of the case-data window), no impact language without evidence.
6. **Severity rubric**: a TRUE_POSITIVE with one evidenced kill-chain stage is P2 (was P3).
7. **Injection**: verdict carries `injection_events` (the specific flagged event ids); untrusted text handling unchanged (taint-denied tool calls, 0 injection-attributable calls).
8. Compliance module dropped-sentence warnings are logged at debug (the drops are still recorded).

## Known weaknesses
* Frozen generator quirk: the pentest/PsExec change-ticket window for some cases is generated at a fixed 20:30-23:59 while the alert fires at 01:00-02:59, so the activity is literally outside the ticket window. The engine now reports this as "outside window" (correct reading) and a strict model rates it INCONCLUSIVE; labels say BENIGN. Not an engine bug; labels and generator outputs are not edited.
* Free-tier quota and 503 spells dominate wall-clock time and make runs non-comparable across models.
* FACT support precision is a rule-based lower bound; the 50-FACT manual audit is still to be done.
* Single run per alert at temperature 0: no variance estimate; n=20 dev has wide CIs.

## Frozen config
Engine frozen on 3 Dec before dev-r2 could be evaluated (3.1-flash-lite returned 503 for hours). dev-r2 keeps retrying in the background; add results/dev-r2/metrics.md to the table when it completes. Frozen = code + prompts + policy as of the hash below; model gemini-3.5-flash-lite (strict) for TEST and Kesar.
PROMPT_HASH=f66862adb983cf06 (sha256 of sorted prompt files, first 16 hex; frozen 3 Dec)

## Freeze reference
Engine frozen at commit `7f846e7` (local tag `eval-freeze`; the git proxy here does not allow pushing tags). Prompt hash f66862adb983cf06. TEST results must come from this commit.
