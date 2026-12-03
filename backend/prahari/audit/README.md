# PRAHARI audit chain: hash rule (Python and browser identical)

Each line of `chain.jsonl` is one entry:
`{seq, ts, actor, kind, payload, prev_hash, hash}`.

## Rule
```
hash = hex( SHA-256( utf8( prev_hash + canonical_json(entry without "hash") ) ) )
```
- `prev_hash` is the 64-char lowercase hex string of the previous entry's hash (ASCII, prepended as text, not raw bytes). Genesis: 64 zeros. `seq` starts at 0 and increments by 1.
- `canonical_json`: object keys sorted (by code point) at every depth, separators `,` and `:` with no whitespace, UTF-8, non-ASCII emitted raw (Python `ensure_ascii=False`; JS `JSON.stringify` does this natively).
- Payloads may contain strings, integers, booleans, null, arrays, objects. **No floats** (`AuditChain.append` rejects them; 1.0 vs 1 differs between JS and Python). Sorting differs between Python and JS only for astral characters (above U+FFFF) in keys; keep keys ASCII.
- Checkpoint entries (`kind: "checkpoint"`) have payload `{covers_seq, covers_hash, alg: "Ed25519", signature: base64}`. The signature is Ed25519 over `canonical_json({"hash": covers_hash, "seq": covers_seq})` (UTF-8). Made by the separate signer process; verify with the SPKI PEM public key (`signer/pubkey.pem`). In the browser: `crypto.subtle.importKey('spki', der, {name:'Ed25519'}, false, ['verify'])`.

## Worked example
Input entry (without `hash`):
```json
{"seq":1,"ts":"2026-12-03T10:15:30.123Z","actor":"planner","kind":"decision","payload":{"msg":"isolate FIN-WS-07 — é","facts":["F1","F2"],"n":3,"ok":true,"x":null},"prev_hash":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}
```
Canonical string hashed (after the `prev_hash` text prefix):
```
{"actor":"planner","kind":"decision","payload":{"facts":["F1","F2"],"msg":"isolate FIN-WS-07 — é","n":3,"ok":true,"x":null},"prev_hash":"aaaa…aaaa","seq":1,"ts":"2026-12-03T10:15:30.123Z"}
```
Result: **`edc6f967b2798bd6874a292a346e156dd59bdabce287e8de1fd35e6545281eae`**
(Python `compute_hash` and the JS below both produce it; verified with node 22.)

## JS (browser, crypto.subtle)
```js
const canonical = v => Array.isArray(v) ? '[' + v.map(canonical).join(',') + ']'
  : (v && typeof v === 'object') ? '{' + Object.keys(v).sort().map(k => JSON.stringify(k) + ':' + canonical(v[k])).join(',') + '}'
  : JSON.stringify(v);
async function entryHash(e) {
  const { hash, ...body } = e;
  const data = new TextEncoder().encode(e.prev_hash + canonical(body));
  const d = await crypto.subtle.digest('SHA-256', data);
  return [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, '0')).join('');
}
```

## Components
- `chain.py` AuditChain (file-locked, fsynced append); `signer_client.py` talks to the signer's Unix socket only.
- `backend/signer/signer.py` separate process; key at `signer/.keys/ed25519` (0600), public key exported to `signer/pubkey.pem`.
- `backend/tools/verify_chain.py chain.jsonl pubkey.pem` prints `OK: N entries, M signed checkpoints verified` or `TAMPERED at seq K: reason` (exit 1); warns when entries after the last checkpoint are unsigned (tail truncation undetectable beyond that).
- Usage: `SignerClient.spawn()` then `AuditChain(path, signer=SignerClient(), checkpoint_every=10)`; call `chain.checkpoint()` at run end.
