"""Emitter: every UI event goes to listeners (WebSocket), replays/<run>.jsonl ({t_ms, event}) AND the audit chain.

Every audit-chain entry is itself emitted as a {type:'audit'} event, so the replay carries the full chain
(seq contiguous) and the UI can verify it. Audit events are not audited again (they are the audit).
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Any, Callable

from .audit import AuditChain, canonical_json
from .schemas import parse_ui_event


def nofloat(v: Any) -> Any:
    """Audit payloads reject floats (JS/Python disagree): store them as strings."""
    if isinstance(v, float):
        return f"{v:.4g}"
    if isinstance(v, dict):
        return {str(k): nofloat(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, set)):
        return [nofloat(x) for x in v]
    if v is None or isinstance(v, (str, int, bool)):
        return v
    return str(v)


class Emitter:
    def __init__(self, replay_path: str | Path | None = None, chain: AuditChain | None = None,
                 clock: Callable[[], float] = time.monotonic):
        self.replay_path = Path(replay_path) if replay_path else None
        self.chain = chain
        self._clock = clock
        self._t0 = clock()
        self._lock = threading.RLock()
        self.listeners: list[Callable[[dict], None]] = []
        self.history: list[dict[str, Any]] = []        # {t_ms, event}
        self._fh = None
        self._last_seq = -1
        if self.replay_path:
            self.replay_path.parent.mkdir(parents=True, exist_ok=True)
            self._fh = open(self.replay_path, "w", encoding="utf-8")

    def t_ms(self) -> int:
        return int((self._clock() - self._t0) * 1000)

    def _write(self, event: dict[str, Any]) -> None:
        line = {"t_ms": self.t_ms(), "event": event}
        self.history.append(line)
        if self._fh:
            self._fh.write(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n")
            self._fh.flush()
        for fn in list(self.listeners):
            try:
                fn(event)
            except Exception:
                pass

    # ── audit ──
    def audit(self, actor: str, kind: str, payload: Any = None) -> dict | None:
        with self._lock:
            if self.chain is None:
                return None
            entry = self.chain.append(actor, kind, nofloat(payload if payload is not None else {}))
            self._sync(entry)
            return entry

    def _sync(self, upto: dict | None = None) -> None:
        """Emit every chain entry not yet emitted (covers signer checkpoints the chain appends itself)."""
        if upto is not None and upto["seq"] == self._last_seq + 1:
            self._emit_audit(upto)
            return
        for e in self.chain.entries():
            if e["seq"] > self._last_seq:
                self._emit_audit(e)

    def _emit_audit(self, entry: dict) -> None:
        self._last_seq = entry["seq"]
        digest = hashlib.sha256(canonical_json(entry["payload"]).encode("utf-8")).hexdigest()
        # full chain entry (UI recomputes the hash from it exactly like verify_chain.py; `type` is excluded there)
        self._write({"type": "audit", **entry})

    def meta(self, **kw: Any) -> None:
        """First replay line: {type:'meta', run_id, model, date, pubkey_pem, ...}. Not audited (precedes the chain)."""
        with self._lock:
            self._write({"type": "meta", **kw})

    # ── emit ──
    def emit(self, event: dict[str, Any], actor: str | None = None, audit: bool = True) -> None:
        """Validate against the UI contract, write to replay/listeners, and append the same payload to the audit chain."""
        parse_ui_event(event)            # raises on contract violation: tests rely on it
        with self._lock:
            self._write(event)
            if audit and self.chain is not None:
                kind = event.get("type") or ("handoff" if "to" in event else "agent")
                self.audit(actor or event.get("agent") or "system", f"emit:{kind}", event)

    def checkpoint(self) -> None:
        with self._lock:
            if self.chain is not None and self.chain.signer is not None:
                self.chain.checkpoint()
                self._sync()

    def close(self) -> None:
        if self._fh:
            self._fh.close()
            self._fh = None
