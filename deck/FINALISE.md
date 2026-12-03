# Deck finalisation (final numbers drop in on 6 Dec)

The deck is built by `deck/src/build.js`. It contains no metric: every number is read from a `deck_numbers.json`.
Slides never go out with `split: "dev"`: dev numbers stamp a red "DRAFT — dev numbers" watermark and tag on every slide.

## Re-render commands

One-time setup (already done in this checkout): `cd deck/src && npm install`

```bash
# 1. Test-split numbers + real demo URL (replace RUN with the final run directory name)
cd /home/user/genisys/deck/src
DECK_NUMBERS=/home/user/genisys/backend/results/RUN/deck_numbers.json \
DEMO_URL=https://mahak867.github.io/prahari/demo/ \
VERIFY_OUT=/home/user/genisys/deck/verify_out.txt \
./r.sh
```

- `DECK_NUMBERS`: path to the final `deck_numbers.json`. Default: `backend/results/dev-r0/deck_numbers.json` (dev draft).
- `DEMO_URL`: the QR target. Unset (or containing `example.com`/`PLACEHOLDER`) = QR points at a placeholder and the slides say "PLACEHOLDER URL" in red. The Pages URL above is the planned one (UPGRADES h); confirm it is live before submitting.
- `VERIFY_OUT` (optional): text file with the real output of `verify_chain.py`, shown on slide 8. `deck/verify_out.txt` is generated from the current Kesar replay (`OK: 195 entries, 18 signed checkpoints verified`). Regenerate it after any re-recording: `cd backend && .venv/bin/python tools/verify_chain.py replays/kesar-latest.chain.jsonl signer/pubkey.pem > ../deck/verify_out.txt`. Without it slide 8 says "(real output pasted at finalise)".
- `r.sh` writes `deck/ZeroTrustIssues_PRAHARI_PS06_GENISYS27.{pptx,pdf}` and PNG previews in `/tmp/prahari-deck-png/` (override with `PNG_DIR`). Look at every PNG.
- Slide 9 draws the two confusion matrices natively from `metrics.json` in the same directory as `deck_numbers.json` (`systems.*.confusion_matrix`); `confusion.png` there is only a fallback if `metrics.json` has no matrices.
- Screenshots come from `prahari-ui/screens/*.png` (hero.png slide 1, 03-approval slide 8, five thumbnails slide 10). Re-shoot from the final replay, overwrite the same filenames, re-render.

## Final-submission gate (all must be true)

1. `split` in the numbers file is not `dev` (no watermark in the PDF: `pdftotext deck/*.pdf - | grep -c "dev numbers"` must print 0).
2. `provisional` is false (otherwise the run footer says PROVISIONAL).
3. QR scans to the live replay URL and no slide says PLACEHOLDER.
4. Re-read slide 9 text: the "Where the baseline wins" box is generated from the numbers (it appears only for metrics where the baseline is ahead). If the final numbers change who wins, check the title, notes and slide 3 comparison wording still hold.
5. Slide 5 rows were written from the canon scenario (UPGRADES section 3). Compare with the final recorded replay (times, F/H ids, A4/A5 approved, A6 rejected, E-08) and edit the rows if the recording differs.
6. Slide 10 thumbnail 3 is the proof drawer; swap in a Challenger screenshot from the final replay if one exists and rename its caption.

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
| 5 | Story identifiers: INC-2041, r.mehta, 203.0.113.45, 198.51.100.23/.61, FIN-WS-07, svc-backup, kf-customer-kyc, a.iyer, priya.k, vpn-gw-01 | `backend/data/canon.yaml` |
| 5 | Times, 312 failures / 47 accounts, 6 MFA pushes, 2.3 GB, 03:30 backup, F1-F8, H1-H3, A1-A6, P1, confidence 0.9, E-08 | UPGRADES section 3 and PLAN.md section 3 slide 5 (scenario script) |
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
