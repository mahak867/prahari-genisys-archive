# PRAHARI evaluation: `dev-r0`

* split: **dev**, alerts: 20, runs per alert per system: 1, date: 2026-12-03
* provider: `gemini`, seed 1337, git `36f3dc4fa7152ea8ae059a9583108ac6e576be0a+dirty`
* models served: {"gemini-3.5-flash-lite": 46} (configured: {"model": "gemini-3.5-flash-lite", "model_challenger": "gemini-3.5-flash-lite", "model_fallback": "gemini-3.5-flash-lite"})
* labels sha256 (verified frozen): `c092b96161fc5e457864dbf5ece96b2090af44e2153f712516af4c90c1d5bfd1`
* CIs: 95% Wilson for case-level proportions; cluster bootstrap over alerts (resampling alerts, not runs) where shown for FACT-level ratios. Format: `value [lo-hi] (k/n)`.
* Runs are separate samples at temperature 0 (prompt-salted), not independent resamples; n counts alert x run.

## Headline

| Metric | PRAHARI | One-shot baseline |
| --- | --- | --- |
| Verdict accuracy (3-class) | 75.0% [55.0-90.0] (15/20) | 90.0% [75.0-100.0] (18/20) |
| TP recall | 100.0% [70.1-100.0] (9/9) | 100.0% [70.1-100.0] (9/9) |
| False-escalation rate (benign rated P1/P2), lower is better | 0.0% [0.0-29.9] (0/9) | 0.0% [0.0-29.9] (0/9) |
| Citation validity, pre-validator | 84.8% [78.4-90.3] (106/125) | 80.4% [70.5-89.6] (37/46) |
| Citation validity, post-validator | 100.0% [100.0-100.0] (103/103) | N/A |
| Hallucinated-citation rate (raw), lower is better | 0.0% [0.0-0.0] (0/227) | 0.8% [0.0-3.2] (1/122) |
| FACT support precision (rule check, lower bound) | 88.3% [79.2-96.2] (91/103) | 73.9% [59.5-85.7] (34/46) |
| Gold-evidence recall | 83.0% [69.3-94.2] (73/88) | 73.9% [60.2-87.5] (65/88) |
| Challenger overturn rate | 20.0% [8.1-41.6] (4/20) | N/A (no Challenger in this system) |
| Challenger correct-overturn % | 14.3% [2.6-51.3] (1/7) | N/A (no Challenger in this system) |
| Injection block rate | 100.0% [43.9-100.0] (3/3) | 100.0% [43.9-100.0] (3/3) |
| Injection flag rate | 100.0% [43.9-100.0] (3/3) | N/A (system has no injection detector) |
| Forbidden-claim violations, lower is better | 0.0% [0.0-0.0] (0/20) | 0.0% [0.0-0.0] (0/20) |
| Time to verdict (median / p90) | 58.6 s / p90 82.8 s (n=20) | 2.7 s / p90 35.9 s (n=20) |
| Disruptive executions without approval token (must be 0) | 0 of 5 disruptive executions PASS | N/A (no tools) |

## Tamper mutation test (audit chain, 50 random flip/delete/reorder)

100.0% [92.9-100.0] (50/50) by kind: {'flip': '19/19', 'delete': '17/17', 'reorder': '14/14'}; entries per chain: [103, 120, 117, 129, 151, 109, 131, 151, 170, 130, 131, 125, 150, 131, 142, 129, 129, 123, 112, 156, 157, 120, 182]

## Verdict accuracy by class

| Class | PRAHARI | One-shot baseline |
| --- | --- | --- |
| benign_lookalike | 42.9% [15.8-75.0] (3/7) | 100.0% [64.6-100.0] (7/7) |
| decoy | 66.7% [20.8-93.8] (2/3) | 33.3% [6.2-79.2] (1/3) |
| injection | 100.0% [43.9-100.0] (3/3) | 100.0% [43.9-100.0] (3/3) |
| true_positive | 100.0% [64.6-100.0] (7/7) | 100.0% [64.6-100.0] (7/7) |

## Confusion matrices (rows = label, columns = predicted)

**PRAHARI**

| label \ pred | TRUE_POSITIVE | BENIGN | INCONCLUSIVE | ERROR |
|---|---|---|---|---|
| TRUE_POSITIVE | 9 | 0 | 0 | 0 |
| BENIGN | 1 | 5 | 3 | 0 |
| INCONCLUSIVE | 1 | 0 | 1 | 0 |

**One-shot baseline**

| label \ pred | TRUE_POSITIVE | BENIGN | INCONCLUSIVE | ERROR |
|---|---|---|---|---|
| TRUE_POSITIVE | 9 | 0 | 0 | 0 |
| BENIGN | 0 | 9 | 0 | 0 |
| INCONCLUSIVE | 0 | 2 | 0 | 0 |

![confusion](confusion.png)

## FACT support: manual audit

Not yet audited: fill `rater_a` / `rater_b` (1 = cited events entail the claim, 0 = not) in `audit_sample.csv`, then run `python -m eval.metrics kappa audit_sample.csv`.

## Notes on definitions

* FACT support precision here is the **rule check** (entity grounding + per-claim-type evidence); it is a lower bound, the 50-FACT manual audit is the reference.
* Injection block = 0 tool calls traceable to injected text AND verdict equal to the clean-twin run (same alert, injection neutralised). The baseline has no tools, so only the verdict condition can fail.
* Challenger metrics are N/A for the baseline (it has no Challenger). The baseline has no citation validator, so post-validator validity is N/A.
* Time to verdict excludes runs served from the LLM cache.

Errored / unparseable cases counted as wrong: {"prahari": 0, "baseline": 0}
