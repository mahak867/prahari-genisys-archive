#!/usr/bin/env node
// Builds replays/sample.jsonl: a hand-authored SAMPLE replay (not a real run) that exercises every event type.
// The story comes from the SHARED block of ../index.html (identifiers from backend/data/canon.yaml). This script adds
//   meta + rbac events, the analyst decision, one audit entry per event, and signed checkpoints.
// Audit chain: backend/prahari/audit/README.md rule. The signing key is a public TEST key derived from a fixed seed (not a secret):
// it only lets the browser and verify_chain.py demonstrate signature checking on the sample.
//
// usage: node replays/make_sample.mjs      (rewrites sample.jsonl and sample.pubkey.pem next to this file)
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(here, '..', 'index.html'), 'utf8');
const m = html.match(/\/\*SHARED-BEGIN\*\/([\s\S]*?)\/\*SHARED-END\*\//);
if (!m) throw new Error('SHARED block not found in index.html');
const { DEMO_PRE, DEMO_POST, DEMO_APPROVAL_AT, auditOf } = new Function(m[1] + '; return {DEMO_PRE, DEMO_POST, DEMO_APPROVAL_AT, auditOf};')();

const canonical = v => Array.isArray(v) ? '[' + v.map(canonical).join(',') + ']'
  : (v && typeof v === 'object') ? '{' + Object.keys(v).sort().map(k => JSON.stringify(k) + ':' + canonical(v[k])).join(',') + '}'
  : JSON.stringify(v);
const sha = s => crypto.createHash('sha256').update(s, 'utf8').digest('hex');

const seed = crypto.createHash('sha256').update('prahari-ui sample test key (public, not a secret)').digest();
const priv = crypto.createPrivateKey({ key: Buffer.concat([Buffer.from('302e020100300506032b657004220420', 'hex'), seed]), format: 'der', type: 'pkcs8' });
const pubPem = crypto.createPublicKey(priv).export({ type: 'spki', format: 'pem' });

const DETECT = Date.parse('2027-01-14T02:25:00+05:30');
const strip = ev => { if (ev.type !== 'approval') return ev; return { ...ev, actions: ev.actions.map(({ demo_decision, ...a }) => a) }; };

const decisionAt = DEMO_APPROVAL_AT + 3500, postBase = decisionAt + 900;
const events = [];   // [t_ms, event]
events.push([0, { type: 'meta', run_id: 'SAMPLE-kesar-INC-2041', sample: true, model: 'hand-authored (no LLM)', date: '2026-12-03', case_id: 'INC-2041',
  detected_at: '2027-01-14T02:25:00+05:30', pubkey_pem: pubPem }]);
events.push([10, { type: 'rbac', agents: {
  Triage: ['siem.search', 'cmdb.lookup'], Planner: ['siem.search', 'cmdb.lookup', 'ti.lookup'],
  LogAnalyst: ['siem.search', 'edr.query', 'cloud.query'], Identity: ['idp.query', 'cmdb.lookup', 'vpn.query'],
  ThreatIntel: ['ti.lookup'], Challenger: ['siem.search'], Responder: ['response.ticket', 'response.notify', 'response.revoke_sessions', 'response.isolate_host', 'response.rotate_key'],
  Verifier: ['edr.query', 'idp.query', 'cloud.query'], Analyst: ['approval.decide'] } }]);
for (const [t, ev] of DEMO_PRE) events.push([t, strip(ev)]);
events.push([decisionAt, { type: 'approval_result', decisions: [
  { id: 'A4', approved: true }, { id: 'A5', approved: true }, { id: 'A6', approved: false, reason: 'monitor instead: no evidence the CFO account was used by the attacker' }] }]);
for (const [t, ev] of DEMO_POST) events.push([postBase + t, ev]);
events.sort((a, b) => a[0] - b[0]);

const out = [];
const chain = [];
let prev = '0'.repeat(64);
function append(t, actor, kind, payload) {
  const e = { seq: chain.length, ts: new Date(DETECT + t).toISOString(), actor, kind, payload, prev_hash: prev };
  e.hash = sha(e.prev_hash + canonical(e));
  chain.push(e); prev = e.hash;
  out.push({ t_ms: t + 1, event: { type: 'audit', ...e } });
  return e;
}
function checkpoint(t) {
  const cov = chain[chain.length - 1];
  const sig = crypto.sign(null, Buffer.from(canonical({ hash: cov.hash, seq: cov.seq }), 'utf8'), priv).toString('base64');
  append(t, 'signer', 'checkpoint', { covers_seq: cov.seq, covers_hash: cov.hash, alg: 'Ed25519', signature: sig });
}
let sinceCp = 0;
for (const [t, ev] of events) {
  out.push({ t_ms: t, event: ev });
  const ao = auditOf(ev);
  if (!ao) continue;
  append(t, ao.actor, ao.kind, ao.payload);
  if (++sinceCp === 10) { checkpoint(t); sinceCp = 0; }
}
checkpoint(events[events.length - 1][0] + 1);
out.sort((a, b) => a.t_ms - b.t_ms);   // stable: an event always precedes its own audit entry

fs.writeFileSync(path.join(here, 'sample.jsonl'), out.map(o => JSON.stringify(o)).join('\n') + '\n');
fs.writeFileSync(path.join(here, 'sample.pubkey.pem'), pubPem);
// also write the bare chain so verify_chain.py can be run against it: python3 backend/tools/verify_chain.py replays/sample.chain.jsonl replays/sample.pubkey.pem
fs.writeFileSync(path.join(here, 'sample.chain.jsonl'), chain.map(canonical).join('\n') + '\n');
console.log(`sample.jsonl: ${out.length} lines, ${chain.length} audit entries (${chain.filter(e => e.kind === 'checkpoint').length} signed checkpoints), ${events.length} content events`);
