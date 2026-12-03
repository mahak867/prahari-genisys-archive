import json
import threading

import pytest
from fastapi.testclient import TestClient

import prahari.server as srv
from fakes import FakeLLM, fixture_case


def test_ws_run_with_auto_approve(monkeypatch, tmp_path):
    monkeypatch.setattr(srv, 'BACKEND_DIR', tmp_path)
    monkeypatch.setattr(srv, "load_case", lambda t: fixture_case())
    monkeypatch.setattr(srv, "LLM", lambda cfg: FakeLLM())
    monkeypatch.setattr(srv.SignerClient, "spawn", staticmethod(lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no signer in test"))))
    c = TestClient(srv.app)
    with c.websocket_connect("/ws?auto_approve=1") as w:
        w.send_text(json.dumps({"action": "run", "task": "fixture"}))
        seen = []
        while True:
            e = w.receive_json()
            seen.append(e)
            if e.get("agent") == "System" and e.get("state") in ("done", "error") and "Run complete" in e.get("msg", ""):
                break
    types = {e.get("type") for e in seen}
    assert {"meta", "approval", "approval_result", "audit", "verify"} <= types


def test_ws_human_approval_round_trip(monkeypatch, tmp_path):
    monkeypatch.setattr(srv, 'BACKEND_DIR', tmp_path)
    monkeypatch.setattr(srv, "load_case", lambda t: fixture_case())
    monkeypatch.setattr(srv, "LLM", lambda cfg: FakeLLM())
    monkeypatch.setattr(srv.SignerClient, "spawn", staticmethod(lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x"))))
    c = TestClient(srv.app)
    with c.websocket_connect("/ws") as w:
        w.send_text(json.dumps({"action": "run", "task": "fixture"}))
        while True:
            e = w.receive_json()
            if e.get("type") == "approval":
                ids = [a["id"] for a in e["actions"]]
                w.send_text(json.dumps({"action": "approval", "decisions": [{"id": i, "approved": i == ids[0]} for i in ids]}))
            if e.get("type") == "approval_result":
                res = e
                break
    assert [d["approved"] for d in res["decisions"]].count(True) == 1
