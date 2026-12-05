# WACRM map for an external security agent

Clone (read-only): `/home/user/arnasdon/wacrm`. Paths below are relative to that root.
Method: static reading of docs, migrations, and route/lib code. Nothing was run.
Migration numbering has gaps (no 050, no 056), so check `list_migrations` on the live DB.

## 1. Architecture and running it
- Stack: Next.js App Router (`src/app`), Supabase (Postgres + RLS + Auth + Storage), Meta WhatsApp Cloud API, Vitest. Optional AI providers in `src/lib/ai/providers/`.
- Run: `docker-compose.yml` (service `app`, port `${HOST_PORT:-3000}`, `env_file: .env.local`), `Dockerfile`, `docs/docker.md`.
- Env vars (`.env.local.example`):
  - `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`
  - `SUPABASE_SERVICE_ROLE_KEY` (server only, bypasses RLS)
  - `ENCRYPTION_KEY` (AES-256-GCM, `src/lib/whatsapp/encryption.ts`)
  - `META_APP_SECRET` (webhook HMAC; comma-separated for several apps, `docs/multi-waba.md`)
  - `NEXT_PUBLIC_SITE_URL`, `NEXT_PUBLIC_APP_LOCALE`, `ALLOWED_INVITE_HOSTS`
  - `AUTOMATION_CRON_SECRET` (header `x-cron-secret` for `api/automations/cron` and `api/flows/cron`)
  - `META_APP_ID`, `WHATSAPP_TEMPLATES_DRY_RUN`, `AI_*`
- Migrations: `supabase/migrations/001..060`. Webhooks need `028`. Config in `supabase/config.toml`.
- WhatsApp setup:
  1. Copy `.env.local.example` to `.env.local` and fill in Supabase and Meta values (`README.md` ~L113).
  2. Create the Meta app and WhatsApp product. Collect phone_number_id, WABA id, and a permanent token.
  3. Set `META_APP_SECRET`. Multi-WABA: `docs/multi-waba.md`.
  4. In the dashboard, Settings > WhatsApp, save the config (`src/components/settings/whatsapp-config.tsx`, `src/app/api/whatsapp/config/route.ts`, admin+). The token is stored encrypted (`config/route.ts:402`).
  5. In Meta, set the callback to `https://<site>/api/whatsapp/webhook` with the verify token. The GET handshake is at `whatsapp/webhook/route.ts:161`.
  6. Troubleshooting: `docs/whatsapp-connection-troubleshooting.md` (not read in full).

## 2. Data model
Tables and where they come from:
| Table | Migration | Holds | Personal data |
|---|---|---|---|
| `profiles` | 001, 017 | user_id, full_name, email, account_id, account_role | yes (name, email) |
| `accounts` | 017 | name, owner_user_id (unique, one account per owner) | no |
| `account_invitations` | 017 | token_hash, role (never owner), created_by_user_id, label, expires_at, accepted_at, accepted_by_user_id | low |
| `api_keys` | 026 | account_id, created_by, name, key_prefix, key_hash (SHA-256), scopes[], last_used_at, expires_at, revoked_at | no |
| `webhook_endpoints` | 028 | url, events[], encrypted secret, is_active, failure_count, created_by | no |
| `contacts` | 001, 017, 040 | phone, name, email, company, avatar_url, wa_user_id | yes |
| `contact_custom_values`, `contact_notes`, `tags`, `contact_tags` | 001, 017 | custom fields, notes, tags | yes |
| `conversations` | 001, 017 | contact_id, status open/pending/closed, assignee | yes (linked) |
| `messages` | 001, 023, 042, 060 | sender_type customer/agent/bot, sender_id, content_text, media_url, template_name, message_id (wamid), status | yes (bodies, media) |
| `broadcasts` | 001, 017 | user_id (audit user), name, template, status draft/scheduled/sending/sent/failed, counts | low |
| `broadcast_recipients` | 001, 003, 004 | broadcast_id, contact_id (nullable after 004), status, sent_at, delivered_at, read_at, error_message | linked |
| `automations`, `automation_steps`, `automation_logs`, `automation_pending_executions` | 006, 017, 045, 051 | rules and run logs | linked |
| `flows`, `flow_nodes`, `flow_runs`, `flow_run_events` | 010, 017, 052 | flow builder and runs. `flow_run_events` is an append-only event log (`010:216`) | linked |
| `whatsapp_config` | 001, 013, 015, 017 | phone_number_id, access_token (encrypted), verify_token (encrypted), user_id | secret |
| `deals`, `pipelines`, `pipeline_stages` | 001, 002, 017 | sales pipeline | linked |
| `message_templates` | 001, 014, 057 | Meta templates | no |
| `notifications` | 027 | assignment notices | low |
| `member_presence` | 024 | user_id, status, last_seen_at | low |
| `ai_configs`, `ai_knowledge_*`, `ai_usage_log` | 029, 030, 033 | AI settings (key stored encrypted), knowledge chunks, usage | knowledge may hold customer data |
| `quick_replies`, `message_reactions`, `pending_message_statuses` | 009, 035, 054 | misc | low |

- There is no audit table. `grep -i audit` hits only comments (`017:34`, `026:12`, `028:13`).
- The dashboard activity feed is a derived read model, not a log: `src/lib/dashboard/queries.ts:13-35` reads messages, contacts, deals, broadcasts, and automation_logs. Deleted rows disappear from it.

## 3. Auth and roles
- Login: `src/app/(auth)/login/page.tsx:61` (`signInWithPassword`). Signup and reset use Supabase email links that land on `src/app/auth/callback/route.ts` (see `docs/auth-emails.md`).
- Sessions: `src/middleware.ts:26` refreshes the cookie session with `getUser()`. Global sign-out is `src/components/settings/sessions-card.tsx:38` (`signOut({scope:'global'})`), self-service only. No MFA/TOTP enrollment was found in the repo.
- Roles: owner > admin > agent > viewer (`src/lib/auth/roles.ts`; `canManageMembers` and `canEditSettings` = admin+). Server guards: `src/lib/auth/account.ts:109` (`getCurrentAccount`), `:185` (`requireRole`).
- RLS: `is_account_member(account_id, min_role)` (`017:136`) applies to nearly all tables.
  - `contacts_select`: any member, including viewer (`017:386`).
  - contacts, conversations, messages, deals, broadcasts, automations: write and delete need agent+ (`017:386-470`, `messages_modify` `:514`).
  - api_keys, webhook_endpoints, whatsapp_config, tags: admin+ (`026:68-83`, `017:424`).
- Invites (link-based, no email sent): `POST /api/account/invitations` (admin, `src/app/api/account/invitations/route.ts:170`) inserts `account_invitations`. Redeem: `POST /api/invitations/[token]/redeem` calls RPC `redeem_invitation` (`019:125`), which moves the user's profile to the inviting account. Peek: `GET /api/invitations/[token]/peek`.
- Role change: `PATCH /api/account/members/[userId]` calls RPC `set_member_role` (`018:37`; owner/admin only; not self; same account). Removal: `DELETE` calls `remove_account_member` (`018:127`).
- Ownership transfer: `POST /api/account/transfer-ownership` (owner only) calls RPC `transfer_account_ownership` (`018:217`). The old owner becomes admin, the new owner becomes owner, and `accounts.owner_user_id` changes.
- Self-escalation guard: a trigger, `enforce_profile_privilege_columns` (`034`), blocks direct edits to account_role and account_id on profiles.

## 4. Public REST API `/api/v1`
- Auth: `Authorization: Bearer wacrm_live_...`. `src/lib/auth/api-context.ts` `requireApiKey`. The key is hashed and looked up (`src/lib/api-keys/store.ts:35`). `last_used_at` is updated on each use (`store.ts:86`, one value only). Rate limit is 120/min per key, in memory (`src/lib/rate-limit.ts:174`). Queries use the service-role client, filtered by `accountId`.
- Scopes (`src/lib/api-keys/scopes.ts`): `messages:send`, `messages:read`, `contacts:read`, `contacts:write`, `conversations:read`, `broadcasts:send`, `webhooks:manage`. There is no read-only broadcast scope.
- Endpoints (scope in brackets):
  - `GET /me` (none): `v1/me/route.ts`
  - `GET, POST /contacts` [contacts:read / contacts:write]: `v1/contacts/route.ts:33,97`
  - `GET, PATCH /contacts/{id}`: `v1/contacts/[id]/route.ts`. No DELETE.
  - `GET /conversations` [conversations:read], `GET /conversations/{id}`
  - `GET /conversations/{id}/messages` [messages:read]
  - `POST /messages` [messages:send]: `v1/messages/route.ts:49`. Find-or-create contact and conversation by E.164 number.
  - `POST /broadcasts` [broadcasts:send]: `v1/broadcasts/route.ts:46`. Max 1000 recipients, template only, fan-out via `after()`.
  - `GET /broadcasts/{id}` [broadcasts:send]: `v1/broadcasts/[id]/route.ts:20`. Reading status requires the send scope.
  - `GET, POST /webhooks` and `GET, PATCH, DELETE /webhooks/{id}` [webhooks:manage]: `v1/webhooks/...`
- Key lifecycle is cookie-session only, not API-key:
  - Create: `POST /api/account/api-keys` (`src/app/api/account/api-keys/route.ts:74`, admin+). Plaintext shown once. Only the hash is stored.
  - List: `GET /api/account/api-keys` (`:48`, any member sees the roster).
  - Revoke: `DELETE /api/account/api-keys/[id]` (`api-keys/[id]/route.ts:27`, admin+). Soft revoke: sets `revoked_at`.

## 5. Webhooks, automations, broadcasts
- Inbound WhatsApp: `POST /api/whatsapp/webhook` (`src/app/api/whatsapp/webhook/route.ts:243`). HMAC check on `x-hub-signature-256` against `META_APP_SECRET` (`:251-258`, `src/lib/whatsapp/webhook-signature.ts`). Writes contacts, conversations, messages. Status updates go through `src/lib/whatsapp/message-status-sync.ts`.
- Outbound user webhooks: `src/lib/webhooks/deliver.ts` (`dispatchWebhookEvent` `:46`). Signing in `sign.ts` (`t=...,v1=HMAC-SHA256`). SSRF guard in `ssrf.ts`. Events in `events.ts`: `message.received`, `message.status_updated`, `conversation.created`.
  - Delivery is single-attempt, with no retry queue and no delivery log table. `record_webhook_failure` (`deliver.ts:151`) disables the endpoint after repeated failures.
- Broadcasts from the dashboard:
  - Wizard: `src/app/(dashboard)/broadcasts/new/page.tsx` and `src/components/broadcasts/step1..4`. Audience types in `src/lib/broadcast-audience.ts`: `all`, `tags`, `custom_field`, `csv`.
  - The browser drives batches: `src/hooks/use-broadcast-sending.ts:497` calls `POST /api/whatsapp/broadcast` (agent+, `src/app/api/whatsapp/broadcast/route.ts:64,78`).
  - Resume: `POST /api/whatsapp/broadcast/[id]/resume` (agent+).
  - Core: `src/lib/whatsapp/broadcast-core.ts` (`createBroadcast` `:88`, `deliverBroadcast` `:266`, `finalizeBroadcastStatus` `:334`). Delivery lease in `broadcast-delivery-lease.ts`.
- Broadcasts from the API: `POST /api/v1/broadcasts` calls the same `createBroadcast`, with the audit user from `resolveAuditUserId` (`src/lib/api/v1/contacts.ts:73-93`). That is `whatsapp_config.user_id`, falling back to `accounts.owner_user_id`. Records created by a key therefore look like the owner's.
- Free text is only possible for single recipients, via `POST /api/v1/messages` or the inbox (`POST /api/whatsapp/send`, agent+). Broadcasts are template-only.
- Pause or cancel: none. Only resume exists. No API DELETE for broadcasts. The agent+ role can delete directly through PostgREST (`broadcasts_delete`, `017:452`).
- Automations: trigger types in `src/lib/automations/trigger-meta.ts` (`new_message_received`, `keyword_match`, `new_contact_created`, `tag_added`, ...). Engine: `src/lib/automations/engine.ts`, sends via `meta-send.ts`. Runs at `POST /api/automations/engine` and `GET /api/automations/cron` (`x-cron-secret`). Authoring is agent+. Mass tag changes can therefore trigger sends.
- Flows: `src/lib/flows/engine.ts`. Routes `api/flows`, `api/flows/[id]/activate` (POST, agent+), `api/flows/cron`.
- AI auto-reply can send without a human: `src/lib/ai/auto-reply.ts`, `api/ai/autoreply/[conversationId]`.

## 6. MCP server (`mcp-server/src/tools/`)
- Always on, reads (`read.ts`): `whoami` (:19), `list_contacts` (:31), `get_contact` (:54), `list_conversations` (:67), `get_conversation` (:84), `list_messages` (:97), `get_broadcast` (:115).
- Opt-in with `WACRM_ENABLE_WRITES` (`write.ts`): `send_message` (:28), `create_contact` (:61), `update_contact` (:79).
- Opt-in with `WACRM_ENABLE_BROADCASTS` (`broadcast.ts:19`): `send_broadcast`. Requires the writes flag too (`config.ts:50-54`).
- It is a thin wrapper over `/api/v1` using `WACRM_API_KEY` (`mcp-server/src/client.ts`). It adds no separate auth boundary, and the key sits in the assistant's client config.

## 7. Existing logging and telemetry
Recorded:
- `created_at` and `updated_at` on most tables.
- `api_keys`: `created_by`, `created_at`, `last_used_at` (latest value only), `revoked_at` (kept after revoke), `expires_at`.
- `account_invitations`: `created_by_user_id`, `created_at`, `accepted_at`, `accepted_by_user_id`, `label`. Rows persist after acceptance but are deletable by admins (`017:641`).
- `webhook_endpoints`: `created_by`, `failure_count`, `is_active`.
- `broadcast_recipients`: `sent_at`, `delivered_at`, `read_at`, `replied_at`, `error_message` (`001:321`).
- `messages.sender_type` and `sender_id`. Dashboard sends set `sender_id` (`src/app/api/whatsapp/send/route.ts:172`). API sends do not (`src/app/api/v1/messages/route.ts:118-137` passes no senderId; `src/lib/whatsapp/send-message.ts:485`).
- `automation_logs` (`006:87`), `flow_run_events` (`010:216`), `ai_usage_log` (`033:58`), `member_presence.last_seen_at` (`024`).
- Platform side (not in the repo): Supabase Auth sign-in and session records (`auth.*`, verify on your plan), PostgREST and gateway logs (the Supabase `query_logs` tool), and Vercel or container logs. The app code only does `console.error`.

NOT recorded (gaps):
- No app-level audit or activity table. Nothing records: login or failed login (no IP or user agent stored), global sign-out, password change, role changes (`set_member_role` updates in place), member removal, ownership transfer (overwrites `accounts.owner_user_id`), invitation redemption source, webhook registration as an event (only `created_by`), and per-request API key use (only `last_used_at`).
- No read logging: `GET /api/v1/contacts`, conversation reads, and PostgREST SELECTs leave no row. CSV uploads for broadcasts leave no copy.
- Hard deletes with no tombstone: contacts (`017:389`), conversations (`017:417`), messages (`017:514`), broadcasts (`017:452`), and webhooks (`DELETE /api/v1/webhooks/{id}`).
- Attribution is misleading:
  - API-created contacts and broadcasts carry the owner's user_id (see section 5).
  - API-sent messages have `sender_type` agent and `sender_id` NULL, the same shape as an unattributed send.
- Meta side: no code path deletes messages on Meta. The only delete call is `deleteMessageTemplate` (`src/lib/whatsapp/meta-api.ts:802`). WhatsApp keeps its own message history.
- `notifications` covers only conversation-assignment events (`027`).

## 8. Attack-scenario trace (owner email or WhatsApp taken over)
| Step | Endpoint or table | Trace left in app | Gap |
|---|---|---|---|
| 1. Takeover via password reset or login | `/login` (`login/page.tsx:61`), `/auth/callback` | Supabase auth records (platform) | No MFA in repo, no IP or user agent in app |
| 2. Optional: sign the owner out everywhere | `sessions-card.tsx:38` (self only) | Supabase auth only | No app record |
| 3. Create an invite for an admin-role link | `POST /api/account/invitations` (admin) to `account_invitations` | Row with role, `created_by_user_id`, `label` | Nothing alerts; visible only via `GET /api/account/invitations` |
| 4. Redeem it, or promote an existing member | `POST /api/invitations/[token]/redeem` (`redeem_invitation` `019:125`), or `PATCH /api/account/members/[userId]` (`set_member_role` `018:37`) | `profiles.account_role` and `account_id` changed in place. `accepted_at` set on the invite | No role history |
| 5. Create an API key with chosen scopes | `POST /api/account/api-keys` (admin), `api_keys` | Row with name, scopes, `created_by`, `created_at` | No notification; plaintext never stored |
| 6. Export contacts | `GET /api/v1/contacts?limit=100` cursor loop (`contacts:read`), or PostgREST `GET /rest/v1/contacts` with a user JWT (any member), and `GET /api/v1/conversations/{id}/messages` for bodies | `api_keys.last_used_at` only | No per-request row; rate capped at 120/min per key |
| 7. Broadcast a fake-payment-link template to all | `POST /api/v1/broadcasts` (`broadcasts:send`, up to 1000 per call), or `POST /api/whatsapp/broadcast` (agent+, audience `all`). Template must be Meta-approved | `broadcasts` row (name chosen by attacker, `user_id` = owner), `broadcast_recipients` per contact, `messages` rows (`sender_id` NULL for API) | Status webhooks do not cover broadcast-only sends (`docs/public-api.md`); no pause endpoint |
| 8. Alternative exfiltration channel | `POST /api/v1/webhooks` (`webhooks:manage`) with `events: ["message.received"]` to an attacker URL | `webhook_endpoints` row (url, `created_by`) | No delivery log; `failure_count` only |
| 9. Delete evidence | PostgREST DELETE on `messages`, `conversations`, `contacts`, `broadcasts` (agent+), `DELETE /api/v1/webhooks/{id}`, admin delete of `account_invitations` rows | Surviving: `broadcast_recipients` rows (`contact_id` nulled by `004`, statuses kept), broadcast aggregate counts if the broadcast row survives, `api_keys` row (`revoked_at`), platform logs, WhatsApp-side history | Messages, contacts, and conversations leave no tombstone |

Summary: no app code path raises an alert on any of steps 1-9. Usable signals are DB rows (`api_keys.created_at`, `account_invitations`, `broadcasts` and `webhook_endpoints` inserts, and `profiles` role values with no history), plus Supabase platform logs.

## 9. Integration options for an external security agent
- Read-only API key (minimal): `contacts:read`, `conversations:read`, `messages:read`. Poll with keyset cursors (`limit` up to 100). Do not give it `broadcasts:send` just to read broadcast status, and do not give it `webhooks:manage`, because that scope can also write.
- Webhook subscriptions: needs a `webhooks:manage` key, which is write-capable. Events are `message.received`, `conversation.created`, and `message.status_updated`. Delivery is best-effort and not retried, so reconcile with reads. Signature verification is documented in `docs/public-api.md`.
- DB access: a dedicated read-only Postgres role (not the service role, which bypasses RLS) with SELECT on `api_keys`, `account_invitations`, `profiles`, `accounts`, `broadcasts`, `broadcast_recipients`, `webhook_endpoints`, `automation_logs`, `flow_run_events`, `member_presence`, and metadata columns of `messages` and `contacts`. Exclude `whatsapp_config` secret columns and the `ai_*` secret columns. Do not give the monitor `ENCRYPTION_KEY`.
- Supabase platform: Auth logs and `query_logs` for sign-in and gateway events.
- Containment, by what exists:
  - Disable an outbound webhook: `PATCH /api/v1/webhooks/{id}` with `is_active: false` (`webhooks:manage`). Works with an API key.
  - Revoke an API key: `DELETE /api/account/api-keys/{id}` needs an admin cookie session. No key-authenticated route exists. Alternative: set `api_keys.revoked_at` through the DB (effective on the next request, `api-context.ts`).
  - Remove a member: `DELETE /api/account/members/{userId}` (admin cookie session, `remove_account_member`).
  - Pause automations or flows: `PATCH /api/automations/{id}` (agent+) or `POST /api/flows/{id}/activate` (agent+). The exact effect was not verified.
  - Pause broadcasts: no pause or cancel route exists. Not verified whether `deliverBroadcast` re-reads status between batches. The fallback is disconnecting the WhatsApp config, `DELETE /api/whatsapp/config` (admin, `whatsapp/config/route.ts:589`), which is drastic.
  - Revoke sessions: Supabase Auth admin API with the service role (platform, not in repo).
- Net: an API key cannot contain itself. Containment needs a human admin session, or service-role or DB access for the monitor.
