#!/usr/bin/env node
// Hash parity test: runs the browser's own canonical()/entryHash() (extracted from index.html) against
// the worked example in backend/prahari/audit/README.md, the pure-JS SHA-256 fallback, and the sample chain + signatures.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(here, '..', 'index.html'), 'utf8');
const blk = html.match(/\/\*HASH-BEGIN\*\/([\s\S]*?)\/\*HASH-END\*\//)[1];
const { canonical, sha256, sha256js, entryHash } = new Function(blk + '; return {canonical, sha256, sha256js, entryHash};')();

const EXPECT = 'edc6f967b2798bd6874a292a346e156dd59bdabce287e8de1fd35e6545281eae';   // documented in the audit README
const example = {"seq":1,"ts":"2026-12-03T10:15:30.123Z","actor":"planner","kind":"decision","payload":{"msg":"isolate FIN-WS-07 — é","facts":["F1","F2"],"n":3,"ok":true,"x":null},"prev_hash":"a".repeat(64)};
assert.equal(await entryHash(example), EXPECT);
assert.equal(await entryHash({ ...example, hash: 'whatever', type: 'audit', _ui: 1 }), EXPECT, 'hash/type/_ keys are not part of the entry');
assert.equal(canonical({ b: 1, a: [true, null, { z: 1, y: 'é' }] }), '{"a":[true,null,{"y":"é","z":1}],"b":1}');
for (const s of ['', 'abc', 'x'.repeat(200), 'é — ✓']) assert.equal(sha256js(s), crypto.createHash('sha256').update(s, 'utf8').digest('hex'), 'fallback sha256 for ' + JSON.stringify(s));
console.log('ok  README worked example ->', EXPECT);

// the sample replay: recompute every chain entry the way the browser does and verify signed checkpoints
const f = path.join(here, '..', 'replays', 'sample.jsonl');
if (fs.existsSync(f)) {
  const lines = fs.readFileSync(f, 'utf8').trim().split('\n').map(JSON.parse);
  const entries = lines.map(l => l.event).filter(e => e.type === 'audit');
  const meta = lines.map(l => l.event).find(e => e.type === 'meta');
  const pub = crypto.createPublicKey(meta.pubkey_pem);
  let prev = '0'.repeat(64), cps = 0;
  for (const e of entries) {
    assert.equal(e.prev_hash, prev, 'link #' + e.seq);
    assert.equal(await entryHash(e), e.hash, 'hash of #' + e.seq);
    if (e.kind === 'checkpoint') { const p = e.payload; cps++;
      assert.ok(crypto.verify(null, Buffer.from(canonical({ seq: p.covers_seq, hash: p.covers_hash })), pub, Buffer.from(p.signature, 'base64')), 'signature #' + e.seq); }
    prev = e.hash;
  }
  console.log(`ok  sample.jsonl: ${entries.length} entries, ${cps} signed checkpoints verified`);
}
