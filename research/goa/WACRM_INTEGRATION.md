# PRAHARI x wacrm: integration design

Status: design only, no code. Written 5 Dec 2026, before hour 0.
Source of facts: `research/goa/WACRM_MAP.md` (static reading of the wacrm repo; nothing was run, so every claim here is "to verify at hour 0-4").

## 0. Rules of engagement (hackathon and licence)
- **wacrm** (github.com/ArnasDon/wacrm, MIT) is the **unmodified third-party victim system**. We run it as published, credit it in the README and on slide 6, and never copy any of its code, schema files or UI into our repo.
- Everything PRAHARI-side (collectors, detectors, agents, audit chain, UI) is written during the 36 hours in our new public repo.
- Our only touchpoints with wacrm are its public API, its outbound webhooks, and a read-only database role. We do not patch wacrm. The one exception is the human-gated containment path (section 5), which uses wacrm's own admin features or direct DB writes, both clearly labelled as operator actions.
- Demo data is synthetic. Maria, her homestay and all guests are fictional. Phone numbers use reserved or test ranges.

## 1. Why wacrm
Small businesses increasingly run open-source WhatsApp CRMs on a free Supabase tier, with no security team. wacrm is a realistic example: it holds guest phone numbers, names, emails and full conversation history, and it can send template broadcasts to everyone. It has **no audit log, no MFA, hard deletes, and no record of logins, role changes or API-key use** (WACRM_MAP sections 3, 7). That makes it a perfect, honest victim: PRAHARI's hash-chained log becomes the audit trail the CRM never had.

## 2. Attack scenario mapped to wacrm
Maria's homestay in Benaulim uses wacrm for guest WhatsApp (booking confirmations, check-in info). The owner account (an owner-role member) is taken over after the fake "booking partner payout verification" link. Then:

| # | Attacker step | wacrm endpoint / table | What wacrm records | Signal PRAHARI can read |
|---|---|---|---|---|
| 1 | Takeover: password reset or login with stolen credentials | `/login`, `/auth/callback`, Supabase Auth | Platform auth records only; no IP or user agent in-app | Supabase Auth logs (sign-in from new IP/device), if the plan exposes them |
| 2 | Attacker invites themself as admin, or promotes an existing member | `POST /api/account/invitations` -> `account_invitations`; redeem via `POST /api/invitations/[token]/redeem`; or `PATCH /api/account/members/[userId]` -> `profiles.account_role` | Invite row (role, `created_by_user_id`, `created_at`, `accepted_at`, `accepted_by_user_id`). Role changes overwrite in place, no history | New `account_invitations` row; new `profiles` row in the account; role value changed vs PRAHARI's last snapshot |
| 3 | Attacker creates an API key with chosen scopes | `POST /api/account/api-keys` -> `api_keys` | Row: name, `key_prefix`, `scopes`, `created_by`, `created_at`, `last_used_at` (latest only) | New `api_keys` row, especially with `contacts:read` + `broadcasts:send` and an unfamiliar creator |
| 4 | Export contacts (guest PII) | `GET /api/v1/contacts` cursor loop (`contacts:read`), `GET /api/v1/conversations/{id}/messages` for bodies; or PostgREST SELECT with a member JWT | Nothing per request; only `api_keys.last_used_at` moves | `last_used_at` jumps on a young key; paging pattern visible only in platform/gateway logs |
| 5 | Optional second channel: register an outbound webhook to an attacker URL | `POST /api/v1/webhooks` (`webhooks:manage`) -> `webhook_endpoints` | Row: url, events, `created_by`; only `failure_count` afterwards | New `webhook_endpoints` row with an unknown host and `message.received` |
| 6 | Template broadcast with a fake payment link to every guest | `POST /api/v1/broadcasts` (`broadcasts:send`, up to 1000 recipients) or dashboard `POST /api/whatsapp/broadcast` (audience `all`) | `broadcasts` row (attacker-chosen name, `user_id` = owner even for API sends), `broadcast_recipients` per guest, outbound `messages` rows | New `broadcasts` row, recipient count equal to the guest list, template never used before, created minutes after a new key or admin |
| 7 | Hard-delete evidence | PostgREST DELETE on `messages`, `conversations`, `contacts`, `broadcasts`; `DELETE /api/v1/webhooks/{id}`; admin delete of `account_invitations` | **Nothing**: no tombstones | Disappearing rows: count drops, ids vanish versus PRAHARI's own earlier snapshots |

Note: the Meta side keeps its own message history, so deletes inside wacrm do not erase what guests received. That is useful corroboration but is outside PRAHARI's access in the demo.

## 3. What PRAHARI reads (least privilege)
Principle: observe with the weakest credentials that work; never hold secrets that can decrypt or send.

**A. Read-only API key (created by Maria, one per account)**
- Scopes: `contacts:read`, `conversations:read`, `messages:read`. Nothing else.
- Used for: periodic snapshots of contact counts and ids, conversation ids, message metadata. Snapshots are what let us prove deletions later, since wacrm leaves no tombstones.
- Not granted: `broadcasts:send` (even though it is the only way to read broadcast status via API), `webhooks:manage` (write-capable), any send or write scope.

**B. Read-only Postgres role (dedicated, not the service role)**
- SELECT on: `api_keys`, `account_invitations`, `profiles`, `broadcasts`, `broadcast_recipients`, `webhook_endpoints`.
- Column exclusions: `api_keys.key_hash`, `webhook_endpoints` secret column, `account_invitations.token_hash`. Never `whatsapp_config`, never AI config secrets, never `ENCRYPTION_KEY`.
- Used for: the rows that carry the attack signals (steps 2, 3, 5, 6) and their timestamps. Polled every few seconds, with diffs against the previous poll.
- Verification at hour 0-4: confirm which RLS or grant setup lets a custom role read these tables (the app relies on RLS for members and the service role for the API), and that column-level grants work.

**C. Outbound webhook (optional, for liveness)**
- Events: `message.received`, `conversation.created`, `message.status_updated`. Delivery is single-attempt, so it is a hint only; reconciliation is by polling.
- Registering it needs `webhooks:manage` (write-capable), so it is done once by Maria in the dashboard, not by PRAHARI's monitoring key.

**D. Supabase platform logs (stretch)**
- Auth sign-in events and gateway request logs would give IP and request patterns for steps 1 and 4. Treated as a stretch input; the demo must work without them.

Everything PRAHARI ingests is normalised into evidence records with a stable id (the "L-xx" lines on slides) and appended to the hash chain at ingest time.

## 4. Detections per step
Each detection yields an evidence-cited finding that the investigator agent can quote; the Challenger tries to downgrade it; the policy gate decides what may be proposed.

| Step | Detection (deterministic rule first, agent reasoning on top) | Confidence note |
|---|---|---|
| 1 Takeover | New sign-in from a new device or geography, soon after the phishing report (needs platform logs; otherwise inferred from timing of later steps) | Weak alone; stated as "unable to verify" when platform logs are absent |
| 2 Admin invite / promotion | New `account_invitations` with role admin; accepted by a profile not seen before; or `account_role` value changed against the last snapshot | Strong, row-level |
| 3 API key | New `api_keys` row; flag scope combinations (`contacts:read` + `broadcasts:send`), unfamiliar `created_by`, creation within minutes of step 2 | Strong |
| 4 Contact export | Young key whose `last_used_at` is recent and whose own contact snapshot shows large reads; gateway logs if available | Medium. wacrm logs no reads, so "data accessed, export unproven" is the honest ceiling without platform logs. This is the Challenger's demo downgrade |
| 5 Exfil webhook | New `webhook_endpoints` row with an unseen host | Strong |
| 6 Scam broadcast | New `broadcasts` row with recipients equal to the whole guest list, new template, created right after steps 2-3; template body/link checked by the message analyser (lookalike domain, urgency, payment ask) | Strong on the fact of sending; the link verdict cites the analyser's reasons |
| 7 Deletion | Our snapshots show messages/contacts/conversations ids that no longer exist; surviving `broadcast_recipients` rows with null `contact_id` | Strong, because the proof comes from PRAHARI's own earlier snapshots, not from wacrm |

Cross-step correlation (the real value): invite or key created, then reads, then a broadcast, then deletions, within one short window and all attributable to one new principal.

Attribution caveat to surface in findings: API-created broadcasts carry the **owner's** `user_id`, and API-sent messages have a null `sender_id`. PRAHARI must not state "the owner did this"; it states "created via an API key `created_by` X at time T", which comes from the `api_keys` row.

## 5. Containment (always with Maria's tap)
Nothing runs without Maria's approval on the phone card; every proposal, approval and result is chained. Actions, ordered by how they can actually be performed:

| Action | How | Needs | Notes |
|---|---|---|---|
| Disable attacker webhook | `PATCH /api/v1/webhooks/{id}` with `is_active: false` | A `webhooks:manage` key, held only by the containment worker and used only after approval | The only containment wacrm exposes to an API key |
| Revoke the API key | Admin cookie session (`DELETE /api/account/api-keys/{id}`), or set `api_keys.revoked_at` through a write-capable DB credential | Operator/admin session or a separate write role | An API key cannot revoke itself or others. Revocation takes effect on the next request |
| Remove the attacker's member | Admin session (`DELETE /api/account/members/{userId}`), or DB function equivalent | Admin session or DB | Also revoke the invitation row |
| Halt a running broadcast | **No pause or cancel exists.** Options: let the operator disconnect the WhatsApp config (drastic), or, if the delivery loop re-reads status, flip the broadcast status via DB. To verify at hour 0-4 | DB write or admin | Be explicit on stage: this is a wacrm gap, and PRAHARI proposes it, Maria approves it |
| Sign out sessions / reset the owner password | Supabase Auth admin API (platform) | Service-role credential held outside PRAHARI's monitor | Same card as the existing demo ("Sign out all sessions + reset password?") |

Design consequences:
- Two credential tiers inside PRAHARI: a **monitor tier** (read-only, always on) and a **containment tier** (write-capable, only reachable through the policy gate after the owner's tap, never exposed to agents directly).
- If we cannot hold a write credential in the demo, the card shows "Operator action required" with the exact steps, and the chain records "proposed, approved, performed by operator". This is the honest fallback.
- After each action, a verification read confirms the effect (key shows `revoked_at`, member gone, webhook inactive). A failed verification is reported, not hidden.

## 6. Gaps PRAHARI fills
| wacrm gap (from WACRM_MAP) | What PRAHARI adds |
|---|---|
| No audit log table | A hash-chained, tamper-evident log of every observed change and every PRAHARI action |
| No MFA | Alert on takeover indicators; recommends MFA at the platform (Supabase) level; PRAHARI does not claim to provide MFA |
| Hard deletes, no tombstones | Snapshot diffing proves what existed and when it vanished |
| No login, role-change, or API-key audit | Row-diff events for invitations, roles, keys, webhooks, broadcasts, timestamped at observation |
| No read logging | Honest "unable to verify exfiltration" states; Challenger downgrades overclaims |
| Misleading attribution (API actions look like the owner's) | Findings attribute by `api_keys.created_by` and key id, with explicit caveats |
| No broadcast pause | Proposed containment with the limitation stated |

Limit to state openly: a monitor that polls cannot see what happens between polls or reads that leave no row. The chain is evidence of what PRAHARI saw, not of everything that happened. A DB-level trigger-based audit would be stronger, but that means modifying wacrm's schema, which our rules forbid.

## 7. Demo setup for the 36 hours
**Plan A: real wacrm.**
- Run wacrm unmodified with its own `docker-compose.yml` (service `app`, port 3000, env from `.env.local`), pointing at a free Supabase project with migrations 001-060 applied.
- Meta WhatsApp Cloud API **test number** (free, sends only to up to 5 pre-verified recipient numbers). Real sends reach only team phones; the "214 guests" are seeded rows, with at most a few real test recipients.
- Seed demo data (synthetic guests, a few conversations, one approved template) via wacrm's own API or the DB.
- Attack step execution: a small attacker script (our code, written at the event) calls wacrm's public endpoints exactly as a real attacker with an admin session would.
- Risks: Meta app review/business verification, template approval latency, webhook callback needing a public URL. Mitigate by starting Meta setup in hour 0-4 and keeping Plan B ready.

**Plan B (fallback, no Meta API): seeded DB.**
- Run wacrm against a Supabase/Postgres with the same schema, WhatsApp config absent or dry-run, and **insert rows directly** that look like each attack step: an admin invite, an API key row, contacts, a broadcast with 214 recipients, and deleted-message gaps (snapshots taken before, rows removed after).
- PRAHARI's collectors run against that DB unchanged, so the detection, investigation, challenge, approval and chain paths are all real. Only "the messages truly reached WhatsApp" is simulated, and the slide says so.
- Deciding rule: at hour 4, if the Meta test number is not sending, switch to Plan B and do not look back.

**Plan C (stage fallback):** the existing replay mode and backup video over synthetic logs.

Ownership: Kanish spins up wacrm (unmodified) and seeds data in hours 0-4; Mahak builds the collectors and agents; Annika renders the new event types in the War Room; Roshini scripts the 3:00 pitch around the scam broadcast.

## 8. Risks
1. **Disqualification optics.** Mitigation: unmodified clone, credited, MIT, only the API/DB boundary touched, new PRAHARI code only, and the judge-facing line "wacrm is the victim, not our product".
2. **Facts not verified.** The map is static reading. Hour 0-4 verification list: table/column names in a live schema, RLS grants for a custom read role, whether a broadcast loop re-reads status, `last_used_at` behaviour, migration gaps (no 050, 056).
3. **Meta friction** (test-number limits, template approval, public webhook URL). Plan B covers it.
4. **Read-role design.** Supabase roles and RLS can block a custom role; column-level grants must be tested. Fallback: a service-side view created outside wacrm's migrations, or a periodic export.
5. **Polling blind spots** (section 6). Stated openly; never claim exfiltration as proven.
6. **Credential handling.** The containment credential is the most dangerous object we hold. It lives only behind the policy gate, is never given to an LLM, and is absent from the demo if we cannot protect it.
7. **Scope creep.** A second integration target eats the 36 hours. The CRM scene must reuse the same agents and chain; only collectors and the scenario script are new.
8. **Overclaiming.** Do not say PRAHARI "secures wacrm" or "adds MFA". Say it investigates and provides the missing trail.
9. **Ethics.** The broadcast demo sends only to team-owned test numbers, with a clearly fake, non-resolving payment link and a fictional brand.
