#!/usr/bin/env python3
"""Standalone PRAHARI audit-chain verifier (stdlib + cryptography).

usage: verify_chain.py chain.jsonl pubkey.pem
"""
import base64
import hashlib
import json
import sys

GENESIS = "0" * 64


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def entry_hash(e):
    body = {k: v for k, v in e.items() if k != "hash"}
    return hashlib.sha256((e["prev_hash"] + canon(body)).encode("utf-8")).hexdigest()


def verify(chain_path, pub_path):
    """Returns (ok, bad_seq, reason, n_entries, n_checkpoints, warnings)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.exceptions import InvalidSignature
    with open(pub_path, "rb") as f:
        pub = serialization.load_pem_public_key(f.read())
    prev, i, ncp, last_cp_idx = GENESIS, 0, 0, -1
    hashes = []
    with open(chain_path, "rb") as f:
        for raw in f:
            raw = raw.rstrip(b"\n")
            try:
                e = json.loads(raw.decode("utf-8"))
                assert isinstance(e, dict)
            except Exception:
                return False, i, "unparseable entry", i, ncp, []
            if e.get("seq") != i:
                return False, i, f"seq discontinuity (found {e.get('seq')!r}, expected {i})", i, ncp, []
            if e.get("prev_hash") != prev:
                return False, i, "prev_hash does not link to previous entry", i, ncp, []
            try:
                h = entry_hash(e)
            except Exception:
                return False, i, "malformed entry", i, ncp, []
            if e.get("hash") != h:
                return False, i, "hash mismatch (entry content altered)", i, ncp, []
            if e.get("kind") == "checkpoint":
                p = e.get("payload") or {}
                cs, ch = p.get("covers_seq"), p.get("covers_hash")
                if not isinstance(cs, int) or isinstance(cs, bool) or not (0 <= cs < i) or hashes[cs] != ch:
                    return False, i, "checkpoint does not match the chain it covers", i, ncp, []
                try:
                    sig = base64.b64decode(p.get("signature", ""), validate=True)
                    pub.verify(sig, canon({"seq": cs, "hash": ch}).encode("utf-8"))
                except (InvalidSignature, ValueError, TypeError):
                    return False, i, "forged checkpoint (invalid Ed25519 signature)", i, ncp, []
                ncp += 1
                last_cp_idx = i
            hashes.append(h)
            prev = h
            i += 1
    warns = []
    if i == 0:
        warns.append("chain is empty")
    elif ncp == 0:
        warns.append("no signed checkpoints: chain integrity is not anchored to the signer")
    elif last_cp_idx != i - 1:
        warns.append(f"{i - 1 - last_cp_idx} entries after the last checkpoint (seq {last_cp_idx}) are "
                     "unsigned; truncation of the tail cannot be ruled out")
    return True, None, "ok", i, ncp, warns


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    ok, seq, reason, n, ncp, warns = verify(argv[1], argv[2])
    if not ok:
        print(f"TAMPERED at seq {seq}: {reason}")
        return 1
    for w in warns:
        print(f"WARNING: {w}")
    print(f"OK: {n} entries, {ncp} signed checkpoints verified")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
