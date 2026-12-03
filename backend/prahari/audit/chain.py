"""Append-only hash-chained JSONL audit log.

entry = {seq, ts, actor, kind, payload, prev_hash, hash}
hash  = SHA-256( prev_hash_ascii || canonical_json(entry without 'hash') )
See README.md for the exact rule (the browser recomputes it identically).
"""
from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import math
import os
import threading
from datetime import datetime, timezone
from typing import Any, Optional, Tuple

GENESIS_PREV = "0" * 64


def _check(v: Any, path: str = "payload") -> None:
    # Floats are rejected: JS and Python serialise them differently (1.0 vs 1).
    if isinstance(v, float):
        raise ValueError(f"floats not allowed in audit payload ({path}); use int or str")
    if isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str):
                raise ValueError(f"non-string key at {path}")
            _check(x, f"{path}.{k}")
    elif isinstance(v, (list, tuple)):
        for i, x in enumerate(v):
            _check(x, f"{path}[{i}]")
    elif v is not None and not isinstance(v, (str, int, bool)):
        raise ValueError(f"unsupported type {type(v).__name__} at {path}")


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hash(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "hash"}
    data = (entry["prev_hash"] + canonical_json(body)).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _now() -> str:
    n = datetime.now(timezone.utc)
    return n.strftime("%Y-%m-%dT%H:%M:%S.") + f"{n.microsecond // 1000:03d}Z"


class AuditChain:
    def __init__(self, path, signer=None, checkpoint_every: int = 10):
        self.path = str(path)
        self.signer = signer
        self.checkpoint_every = checkpoint_every
        self._tlock = threading.Lock()
        d = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(d, exist_ok=True)
        self._lockpath = self.path + ".lock"
        if not os.path.exists(self.path):
            open(self.path, "ab").close()

    # -- locking -------------------------------------------------------
    class _Lock:
        def __init__(self, outer):
            self.o = outer
        def __enter__(self):
            self.o._tlock.acquire()
            self.f = open(self.o._lockpath, "a")
            fcntl.flock(self.f, fcntl.LOCK_EX)
        def __exit__(self, *a):
            fcntl.flock(self.f, fcntl.LOCK_UN)
            self.f.close()
            self.o._tlock.release()

    def _tail(self) -> Optional[dict]:
        with open(self.path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            if size == 0:
                return None
            chunk = 4096
            data = b""
            pos = size
            while pos > 0:
                step = min(chunk, pos)
                pos -= step
                f.seek(pos)
                data = f.read(step) + data
                lines = data.rstrip(b"\n").split(b"\n")
                if len(lines) > 1 or pos == 0:
                    return json.loads(lines[-1].decode("utf-8"))
                chunk *= 2
        return None

    def _append_locked(self, actor: str, kind: str, payload: Any) -> dict:
        _check(payload)
        tail = self._tail()
        entry = {
            "seq": 0 if tail is None else tail["seq"] + 1,
            "ts": _now(),
            "actor": actor,
            "kind": kind,
            "payload": payload,
            "prev_hash": GENESIS_PREV if tail is None else tail["hash"],
        }
        entry["hash"] = compute_hash(entry)
        line = canonical_json(entry) + "\n"
        with open(self.path, "ab") as f:
            f.write(line.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        return entry

    def _checkpoint_locked(self) -> Optional[dict]:
        tail = self._tail()
        if tail is None or self.signer is None:
            return None
        sig = self.signer.sign(tail["seq"], tail["hash"])
        return self._append_locked("audit-signer", "checkpoint", {
            "covers_seq": tail["seq"],
            "covers_hash": tail["hash"],
            "alg": "Ed25519",
            "signature": base64.b64encode(sig).decode("ascii"),
        })

    # -- public API ----------------------------------------------------
    def append(self, actor: str, kind: str, payload: Any = None) -> dict:
        with self._Lock(self):
            entry = self._append_locked(actor, kind, {} if payload is None else payload)
            if self.signer is not None and kind != "checkpoint" and self.checkpoint_every:
                n = self._since_checkpoint()
                if n >= self.checkpoint_every:
                    self._checkpoint_locked()
            return entry

    def _since_checkpoint(self) -> int:
        n = 0
        for e in self.entries():
            n = 0 if e["kind"] == "checkpoint" else n + 1
        return n

    def checkpoint(self) -> Optional[dict]:
        """Force a signed checkpoint (call at run end)."""
        with self._Lock(self):
            return self._checkpoint_locked()

    def entries(self):
        with open(self.path, "rb") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line.decode("utf-8"))

    def head(self) -> Optional[dict]:
        with self._Lock(self):
            return self._tail()

    def verify(self) -> Tuple[bool, Optional[int], str]:
        """Hash-chain verification (signatures: use tools/verify_chain.py)."""
        prev = GENESIS_PREV
        i = 0
        with open(self.path, "rb") as f:
            for raw in f:
                raw = raw.rstrip(b"\n")
                try:
                    e = json.loads(raw.decode("utf-8"))
                except Exception:
                    return False, i, "unparseable entry"
                if not isinstance(e, dict) or e.get("seq") != i:
                    return False, i, "bad or out-of-order seq"
                if e.get("prev_hash") != prev:
                    return False, i, "prev_hash mismatch"
                try:
                    h = compute_hash(e)
                except Exception:
                    return False, i, "malformed entry"
                if e.get("hash") != h:
                    return False, i, "hash mismatch"
                prev = h
                i += 1
        return True, None, "ok"
