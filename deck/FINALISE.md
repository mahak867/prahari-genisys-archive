# Deck finalisation (interim dev-r1 deck submitted 3 Dec; test numbers swap in on 7 Dec)

The deck is built by `deck/src/build.js`. It contains no metric: every number is read from a `deck_numbers.json`.
Dev-split numbers either stamp a red "DRAFT — dev numbers" watermark (default) or, with `DECK_INTERIM=1`, a small honest footer on the metric slides (1, 5, 7, 9): "Development set, n=20 alerts (also used for tuning) · held-out 40-alert test results published in repo · run dev-r1".

## Today's render command (interim, dev-r1, 3 Dec)

Paths are resolved against the repo root, so this runs from anywhere:

```bash
cd /home/user/genisys
DECK_NUMBERS=backend/results/dev-r1/deck_numbers.json \
DECK_INTERIM=1 \
DEMO_URL=https://prahari-soc.vercel.app \
VERIFY_OUT=deck/verify_out.txt \
bash deck/src/r.sh
```

## 7 Dec swap command (held-out test numbers, no DECK_INTERIM)

Needs `backend/results/test-r1/deck_numbers.json` and `metrics.json` (confusion matrices) beside it, with `split: "test"`.

```bash
cd /home/user/genisys
DECK_NUMBERS=backend/results/test-r1/deck_numbers.json \
DEMO_URL=https://prahari-soc.vercel.app \
VERIFY_OUT=deck/verify_out.txt \
bash deck/src/r.sh
```

Then: `pdftotext deck/*.pdf - | grep -ci "development set"` must print 0, and re-read slides 1, 5, 7, 9 (title "labelled dev alerts" on slide 9, "dev-set median" on slide 5, "dev runs used ..." caveat and slide 8 wording come from the build script: edit `build.js` to say "test" where needed, and re-check the baseline-wins box, which is generated from the numbers).

## Options

- `DECK_NUMBERS`: path to `deck_numbers.json` (repo-relative or absolute). Default: `backend/results/dev-r0/deck_numbers.json`.
- `DEMO_URL`: the QR target. Unset (or containing `example.com`/`PLACEHOLDER`) = placeholder QR and red "PLACEHOLDER URL" labels. Today: https://prahari-soc.vercel.app (QR decoded from the PDF equals exactly that string).
- `VERIFY_OUT`: real output of `verify_chain.py`, shown on slide 8. Regenerate after any re-recording: `cd backend && .venv/bin/python tools/verify_chain.py replays/kesar-latest.chain.jsonl signer/pubkey.pem > ../deck/verify_out.txt`.
- `r.sh` writes `deck/ZeroTrustIssues_PRAHARI_PS06_GENISYS27.{pptx,pdf}` and PNG previews in `/tmp/prahari-deck-png/`. Look at every PNG.
- Slide 9 draws the confusion matrices natively from `metrics.json` beside the numbers file.
- Screenshots: `prahari-ui/screens/r2-*.png` (2880 px wide, Playwright, deviceScaleFactor 2, from the Kesar replay run kesar-20261203-112423 served from `site/` on port 8765): `r2-warroom-investigating` (slides 1, 10), `r2-challenger-proof` (slide 10; F6 demoted by the Challenger, proof drawer open), `r2-approval-gate` (slides 8, 10), `r2-verify-chain-intact` (slide 10), `r2-tamper-detected` (slide 10). The approval modal in the replay is on screen for under two seconds: poll for `#appr` visible at 60 ms.
- The Kesar recording used gemini-3.5-flash; the dev-r1 numbers used gemini-3.1-flash-lite. Both are stated on the slides. In the recording, A4 and A5 were approved by auto-policy and nothing was rejected (slides 5, 7, 10 say so).

## Final-submission gate (all must be true)

1. `split` in the numbers file is not `dev` (no watermark and no interim footer in the PDF).
2. `provisional` is false (otherwise the run footer says PROVISIONAL).
3. QR scans to the live replay URL and no slide says PLACEHOLDER.
4. Re-read slide 9 text: the "Where the baseline wins" box is generated from the numbers (it appears only for metrics where the baseline is ahead). If the final numbers change who wins, check the title, notes and slide 3 comparison wording still hold.
5. Slide 5 rows are now written from the real Kesar recording (kesar-20261203-112423). If the replay is re-recorded, re-derive the rows (times, F/H ids, Challenger demotion, approvals, verifier ids).
6. Slide 10 thumbnails are real-replay screenshots; re-shoot them after any re-recording.

## Checklist: every number / fact on the slides and its source

### From deck_numbers.json (changes with the final run)
| Slide | Item | JSON field |
|---|---|---|
| 1, 5 | Median alert-to-verdict time (title proposition, slide 5 title) | `systems.prahari.time_median_s` |
| 1, 5, 7, 9 | Run footer: run id, split, model(s), date, n alerts, PROVISIONAL | `run_id`, `split`, `models_served` keys, `date`, `systems.prahari.n_alerts`, `provisional` |
| 7 | Disruptive actions without approval | `systems.prahari.disruptive_without_approval` |
| 7, 9 | Tamper detection | `tamper_detection_rate` |
| 7, 9 | Citation validity raw / validated | `citation_validity_pre_validator`, `citation_validity_post_validator` |
| 7, 9 | Injection block / flag | `injection_block_rate`, `injection_flag_rate` |
| 9 | Verdict accuracy, TP recall, false-escalation (both systems) | `verdict_accuracy`, `tp_recall`, `false_escalation_rate` |
| 9 | Hallucinated citations raw, fact-support precision, gold-evidence recall | `hallucinated_citation_rate_raw`, `fact_support_precision_rule`, `gold_evidence_recall` |
| 9 | Challenger overturn / correct overturn | `challenger_overturn_rate`, `challenger_correct_overturn` |
| 9 | Time median / p90, both systems; "baseline wins" box | `time_median_s`, `time_p90_s` |
| 9 | Confusion matrices | `confusion.png` beside the numbers file |
| 6 | Gemini model name | `models_served` keys |

### Fixed facts (not in the numbers file)
| Slide | Fact | Source |
|---|---|---|
| 2 | CERT-In: report within 6 hours (Directions, Apr 2022) | `research/compliance-facts.md` FINAL V4 (secondary sources; wording kept to "Directions (Apr 2022), 6 hours"; Annexure I list deliberately not quoted) |
| 2 | "over 29.44 lakh" incidents, CERT-In 2025 | FINAL V5 (PIB, 23 Jan 2026); the 2024 figure is dropped |
| 2 | DPDP Rules 6 and 7 bite from 13 May 2027 | FINAL V2 (Rule 1(4), Gazette 13 Nov 2025) |
| 2 | Board: detailed report within 72 h | FINAL R7 (Rule 7(2)(b)) |
| 2 | Penalty ceilings up to ₹250 cr (safeguards), ₹200 cr (unreported breach) | FINAL V3 (DPDP Act Schedule); shown as ceilings |
| 2 | Rule 6(1)(c) quote | FINAL R6, verbatim |
| 2, 9 | (removed) "~70 min per alert" | REMOVED from the deck: the primary page (thehackernews.com, Sept 2025) could not be fetched from this environment (host blocked), so the quote could not be verified. Search snippets attribute it to a vendor-sponsored survey. Re-add only with the URL and verbatim quote in `research/compliance-facts.md` |
| 3 | "18/22 requirements running, 4 simulated" chip | `docs/ps06_traceability.md` (counts: 18 Running, 4 Simulated, 0 Planned). Update the chip if the table changes. The 22 requirement labels are our breakdown from PLAN.md:135; compare with the organisers' PS 06 text |
| 3 | Comparison table rows | UPGRADES section 2 comparison block; peers only on what they publish |
| 5 | Identifiers, times (m:ss offsets), F1-F13, H1-H3, A1-A5, 174-min cloud gap, 3 VPN events, 10.8 min to verdict, E-13 | `site/replays/kesar-latest.jsonl` (run kesar-20261203-112423) |
| 5 | ATT&CK IDs T1110.003, T1621, T1078, T1021.001, T1003.001, T1530 | UPGRADES section 2 slide 5 |
| 8 | Prior repos (evidencetrail, traceproof, setu-builders, truststream, APEX MIT) | PLAN.md section 3 slide 8, v1 deck |
| 10 | Pricing ₹14,999/month, ₹2,499 per client (labelled indicative) | PLAN.md section 3 slide 10 |
| 10 | Acknowledgements | v1 deck, plus "Gemini (Google)" per UPGRADES |
| 1 | Team line and roles | `TEAM.md` title-slide line; role captions as in v1 |

### Not placed (no number available yet)
- Slide 5 title wanted "CERT-In draft at +Y min": the numbers file has no report-latency field, so the slide says only that drafts land inside the 6-hour window. Add a field and a line if you want it.
- Slide 7: injection n=10 and "citations auto-demoted (count)" are not in the numbers file, so the tiles show rates and raw-to-validated validity instead.
- Slide 9: finale targets are from PLAN.md section 3 and labelled as targets. Targets without a number there are left blank.

## Static demo site (hosting)
`tools/build_site.sh` rebuilds `site/` (index.html + `replays/` with the Kesar replay, chain and public key) from `backend/replays/kesar-latest.*`. `site/index.html` opens in REPLAY mode on that run with in-browser chain verification (Audit tab, Verify chain). Run it after every re-recording, commit `site/`, and point `DEMO_URL` at where it is hosted. Local test: `python3 -m http.server -d site 8000`.

## Hosted demo (live)
- DEMO_URL=https://prahari-soc.vercel.app (Vercel project prahari-soc, root dir `site/`, auto-deploys on every push to main).
- Production domain is public (Standard protection: only preview/deployment URLs need Vercel login). Check once from a phone that isn't logged in to Vercel before submitting.
- After re-recording Kesar: `bash tools/build_site.sh`, commit site/, push → redeploys automatically.
