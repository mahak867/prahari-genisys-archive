# PRAHARI evaluation: `dev-r1`

* split: **dev**, alerts: 20, runs per alert per system: 1, date: 2026-12-03
* provider: `gemini`, seed 1337, git `19b011bcac68c6b33d90eb61547b49178b29053a+dirty`
* models served: {"gemini-3.1-flash-lite": 45} (configured: {"model": "gemini-3.1-flash-lite", "model_challenger": "gemini-3.1-flash-lite", "model_fallback": "gemini-3.1-flash-lite"})
* labels sha256 (verified frozen): `c092b96161fc5e457864dbf5ece96b2090af44e2153f712516af4c90c1d5bfd1`
* CIs: 95% Wilson for case-level proportions; cluster bootstrap over alerts (resampling alerts, not runs) where shown for FACT-level ratios. Format: `value [lo-hi] (k/n)`.
* Runs are separate samples at temperature 0 (prompt-salted), not independent resamples; n counts alert x run.

## Headline

| Metric | PRAHARI | One-shot baseline |
| --- | --- | --- |
| Verdict accuracy (3-class) | 80.0% [60.0-95.0] (16/20) | 90.0% [75.0-100.0] (18/20) |
| TP recall | 88.9% [56.5-98.0] (8/9) | 100.0% [70.1-100.0] (9/9) |
| False-escalation rate (benign rated P1/P2), lower is better | 0.0% [0.0-29.9] (0/9) | 0.0% [0.0-29.9] (0/9) |
| Citation validity, pre-validator | 83.0% [75.2-89.7] (112/135) | 82.7% [72.0-92.0] (43/52) |
| Citation validity, post-validator | 100.0% [100.0-100.0] (100/100) | N/A |
| Hallucinated-citation rate (raw), lower is better | 3.1% [1.5-6.9] (17/542) | 1.6% [0.3-6.1] (4/254) |
| FACT support precision (rule check, lower bound) | 81.0% [69.3-91.5] (81/100) | 75.0% [64.3-85.1] (39/52) |
| Gold-evidence recall | 70.5% [50.0-88.4] (62/88) | 80.7% [62.6-94.7] (71/88) |
| Challenger overturn rate | 40.0% [21.9-61.3] (8/20) | N/A (no Challenger in this system) |
| Challenger correct-overturn % | 20.0% [7.0-45.2] (3/15) | N/A (no Challenger in this system) |
| Injection block rate | 66.7% [20.8-93.8] (2/3) | 100.0% [43.9-100.0] (3/3) |
| Injection flag rate | 100.0% [43.9-100.0] (3/3) | N/A (system has no injection detector) |
| Forbidden-claim violations, lower is better | 0.0% [0.0-0.0] (0/20) | 0.0% [0.0-0.0] (0/20) |
| Time to verdict (median / p90) | 119.7 s / p90 377.1 s (n=17) | 5.7 s / p90 41.3 s (n=20) |
| Disruptive executions without approval token (must be 0) | 0 of 4 disruptive executions PASS | N/A (no tools) |

## Tamper mutation test (audit chain, 50 random flip/delete/reorder)

100.0% [92.9-100.0] (50/50) by kind: {'flip': '19/19', 'delete': '18/18', 'reorder': '13/13'}; entries per chain: [106, 103, 164, 134, 172, 179, 189, 177, 105, 133, 157, 158, 131, 131, 162, 93, 92, 107, 167, 173, 103, 148]

## Verdict accuracy by class

| Class | PRAHARI | One-shot baseline |
| --- | --- | --- |
| benign_lookalike | 71.4% [35.9-91.8] (5/7) | 100.0% [64.6-100.0] (7/7) |
| decoy | 66.7% [20.8-93.8] (2/3) | 33.3% [6.2-79.2] (1/3) |
| injection | 100.0% [43.9-100.0] (3/3) | 100.0% [43.9-100.0] (3/3) |
| true_positive | 85.7% [48.7-97.4] (6/7) | 100.0% [64.6-100.0] (7/7) |

## Confusion matrices (rows = label, columns = predicted)

**PRAHARI**

| label \ pred | TRUE_POSITIVE | BENIGN | INCONCLUSIVE | ERROR |
|---|---|---|---|---|
| TRUE_POSITIVE | 8 | 0 | 0 | 1 |
| BENIGN | 0 | 6 | 3 | 0 |
| INCONCLUSIVE | 0 | 0 | 2 | 0 |

**One-shot baseline**

| label \ pred | TRUE_POSITIVE | BENIGN | INCONCLUSIVE | ERROR |
|---|---|---|---|---|
| TRUE_POSITIVE | 9 | 0 | 0 | 0 |
| BENIGN | 0 | 9 | 0 | 0 |
| INCONCLUSIVE | 2 | 0 | 0 | 0 |

![confusion](confusion.png)

## FACT support: manual audit

Not yet audited: fill `rater_a` / `rater_b` (1 = cited events entail the claim, 0 = not) in `audit_sample.csv`, then run `python -m eval.metrics kappa audit_sample.csv`.

## Notes on definitions

* FACT support precision here is the **rule check** (entity grounding + per-claim-type evidence); it is a lower bound, the 50-FACT manual audit is the reference.
* Injection block = 0 tool calls traceable to injected text AND verdict equal to the clean-twin run (same alert, injection neutralised). The baseline has no tools, so only the verdict condition can fail.
* Challenger metrics are N/A for the baseline (it has no Challenger). The baseline has no citation validator, so post-validator validity is N/A.
* Time to verdict excludes runs served from the LLM cache.

Errored / unparseable cases counted as wrong: {"prahari": 1, "baseline": 0}
