# Goa Buildathon '27: final idea decision

Inputs: `A-organiser-winners.md` (organiser, 40 winning projects, winning patterns) and `B-problem-space.md` (24 pain sources, 30 GitHub repos, 5 options scored). Date: 5 Dec 2026.

## 1. The event (go, with conditions)
- **Real listing:** Unstop id 1789849, approved 3 Nov 2026. **9,558 registrations**, free entry, teams of 2–4.
- **Organiser:** student-led and independent. Startup Goa lists it; the only named person (Harsh Dhankhar) is UNVERIFIED.
- **Unconfirmed:** no earlier edition, no named judges, sponsors or venue. The ₹10L prize is only "targeted".
- **Credibility:** medium-low. The PPT costs nothing, so submit it. **Gate travel spending** on written answers from the organiser: legal entity, venue, judges, sponsors and whether the prize money is secured.
- **Site check (goabuilds.com, read 5 Dec):**
  - The terms page names the organiser **"GOBITSNBYTES FOUNDATION"**, branded "bits&bytes™". A web search found no trace of this entity.
  - The cap is **"300 BUILDERS ONLY"** against about 9.5k Unstop registrations, so Round 1 shortlists only a few percent.
  - The FAQ says applications are judged on "prior projects, GitHub commits, design portfolios": a strong public GitHub profile helps selection.
  - Prizes are "under final sponsor sign-off". Community partners are small student groups (HackShastra, DevSphere India, CodeHive…).
  - Venue: "North Goa Shoreline", but the coordinates given (15.2993 N, 74.1240 E) point inland in South Goa, and Unstop says South Goa. The terms are dated "January 2027", which is in the future.
  - These are sloppy signs for a first edition, not proof of a scam.
- **Hard rule:** all code is written during the 36 hours. A public repo is expected, and a single bulk commit is a red flag.

## 2. What wins here (evidence-backed patterns)
1. A **live closed loop** in the first minute: real input → agent acts → visible result.
2. **One number against a baseline** beats any adjective.
3. A **named victim** and one moment of use ("who opens this on Monday?").
4. **Honesty is rewarded:** state what is mocked, show "unable to verify" states, cite evidence.
5. Aim for **one** primary prize category. 86% of winners won exactly one prize.
6. Demo, Impact and UX are 55% of marks. A mid-depth build with an excellent demo beats a deep build with a weak demo.

## 3. Options scored (weighted out of 5: Tech 25, Idea 20, Impact 20, Demo 20, UX 15)
| Option | Score | Why it isn't the pick |
|---|---|---|
| PRAHARI as is (AI SOC for SMEs) | 3.70 | About 3,162 "AI SOC agent" repos. Abstract victim, dark dashboard demo |
| UPI/WhatsApp scam checker | 3.90 | Most saturated (500+ repos each); Truecaller shipped a free Scam Checker in Sep 2026 |
| Payment-proof + WhatsApp-takeover shield for shopkeepers | 3.95 | Low saturation but thin tech; better as a scene inside the hybrid |
| GST/DPDP compliance copilot | 3.00 | Dry demo, off the team's skills |
| **PRAHARI hybrid: phishing → takeover → proven investigation** | **4.30** | **Chosen** |

## 4. Final idea: **PRAHARI: "the security guard for small businesses that can't afford one"**
**Named victim (Goa-local and memorable):** *Maria, who runs a 6-room homestay in Benaulim.*
- Like most Goa homestays, she keeps guests' ID copies and C-Form records for foreign guests, so a breach exposes personal data.
- She uses **wacrm**, an open-source WhatsApp CRM (MIT), to message her guests. wacrm is the unmodified third-party system PRAHARI integrates with; we credit it and never copy its code.
- She gets a WhatsApp "Booking partner payout verification" link, and her email and booking account are taken over. The takeover now ends in her CRM: the attacker invites themself as admin or creates an API key, **exports the guest contacts, sends a scam payment-link broadcast to every guest, and deletes messages**.
- All data is synthetic, the brands are fictional, and the scene is labelled as such. Integration design: `WACRM_INTEGRATION.md`.

**The non-obvious insight:** existing AI security tools either *chat* about security or *act* on it. Nothing gives a small business owner (or the analyst helping them) an investigation **where every sentence is provable and the record can't be edited afterwards**. That proof is what a regulator (CERT-In, 6 hours) or an insurer asks for. Big SOC tools cost $36k–$50k+ a year (Prophet, Dropzone pricing). Maria pays nothing like that.

**Second insight (CRM angle):** small businesses run open-source WhatsApp CRMs with no audit trail (wacrm has no audit log, no MFA, hard deletes and no login, role or API-key history). PRAHARI investigates and becomes that trail: its hash-chained log is the audit record the CRM never had. It reads wacrm through a read-only API key, webhooks and a read-only DB role, and containment (revoke key, remove member, halt broadcast) is proposed to Maria and needs her tap.

**The product, as a closed loop:**
1. **Catch (live input):** Maria forwards a suspicious message (Telegram bot or web share target; WhatsApp Business API is too risky in 36 h). An agent rates it with *cited reasons* (lookalike domain, urgency pattern, new-sender signals) in plain Hindi, English or Konkani.
2. **Investigate:** if she already clicked, agents pull the account's sign-in and mailbox-rule logs (synthetic Google Workspace / booking-portal logs) and the wacrm events (new admin invite, API key created, contacts export, broadcast to all guests, deletions) and build a timeline. **Every claim links to the raw log line.**
3. **Challenge:** a Challenger agent attacks the findings live and downgrades one overclaim, for example "data stolen" becomes "data accessed, exfiltration unproven".
4. **Approve:** Maria gets a one-tap phone card: "Sign out all sessions + reset password?". Nothing disruptive runs without her tap, and the action is checked afterwards.
5. **Prove:** a hash-chained audit log. On stage a judge edits one line and the chain turns **red**.
6. **Report:** a CERT-In 6-hour incident draft and a plain-language note to guests, each sentence tagged with its evidence, labelled "draft for review".

**The one number (measured during the event, honestly):** on 20 labelled cases built at the event, PRAHARI makes **0 unsupported claims** against **X%** for a plain single-LLM answer, plus time-to-report in minutes against the 6-hour deadline. Report whatever the measurement shows; no accuracy claims beyond it.

**Fallback:** the synthetic-logs path stays. If wacrm plus a Meta test number is not working by hour 4, seed wacrm's DB with synthetic rows (no Meta API); if that also slips, replay mode over synthetic logs.

**Target categories:** Overall, with **Best AI & Agent Architecture** as the main side prize. Show the agent graph, model names, a reasoning trace and one handled failure. UX is covered by a mobile-first owner view plus the analyst War Room.

## 5. Why this beats the rubric
| Pillar | Weight | How we score |
|---|---|---|
| Tech | 25 | Multi-agent graph, citation validator, Challenger, policy gate, hash chain: clearly not "three APIs glued together" |
| Idea | 20 | The proof-carrying angle plus a Goa homestay victim; low overlap with the India rivals found (certin-sentinel, barbarika) |
| Impact | 20 | Real pain sources (I4C WhatsApp-takeover advisory June 2026; LocalCircles: 1 in 5 UPI families hit, 51% never complain); CERT-In 6 h applies to every business size |
| Demo | 20 | Live forward of a message → verdict in 15 s → takeover investigation → tap to approve → judge breaks the chain. Recorded backup video |
| UX | 15 | Two crafted surfaces: a phone card for Maria and the War Room for the analyst; Indian-language output |

## 6. Rules we follow (to avoid disqualification)
- Write no code before hour 0. Bring only the design, the demo script, the synthetic-scenario *spec* and the slides. Start a new public repo with timestamped commits.
- Open-source libraries and public models are allowed, and we list them. Credit prior art (e.g. AiSOC, Vigil) in the README.
- State openly that the team researched and prototyped the concept earlier, and that all event code is new.

## 7. 36-hour build plan (Round 1 "Implementation Plan" slide)
| Hours | Mahak (agents) | Kanish (data + chain) | Annika (UI) | Roshini (pitch) |
|---|---|---|---|---|
| 0–4 | Repo, deploy skeleton, LLM client | Synthetic homestay logs generator | Phone card + War Room shells | Demo script, judge Q&A list |
| 4–12 | Triage + investigator agents with citations | Hash chain + verifier | Live timeline, evidence drawer | Slides v1, the 20-case labelled set |
| 12–20 | Challenger + policy gate + approval | Message analyser (lookalike/urgency) | Approve-tap flow, red chain state | Mentor sync, prune scope |
| 20–28 | CERT-In draft, eval harness (20 cases) | Replay mode (stage fallback) | Polish, mobile, languages | Rehearse 3:00 ×5, record backup video |
| 28 | **Code freeze**, submit | | | |

## 8. Open risks
1. **Organiser credibility and travel:** decided by the organiser's written answers.
2. **9.5k registrations:** a big Round 1 field, so the PPT must lead with Maria and the proof moment.
3. **"Just Wazuh + an LLM?":** answer with the citation validator, the Challenger, the policy gate and the chain.
4. **A live LLM failure on stage:** the replay mode and the backup video cover it.
5. **Legal accuracy:** the DPDP breach rule starts 13 May 2027, so pitch "DPDP-ready"; the CERT-In 6 h rule applies today.
6. **Gaps in this research:** Reddit couldn't be read directly (network block), and repo READMEs weren't readable. The pain evidence comes from government, news and academic sources.
