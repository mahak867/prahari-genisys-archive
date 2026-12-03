"""FastAPI server: /ws runs a live investigation and streams the emission contract; approval round-trip with timeout.

  uvicorn prahari.server:app --port 8000          (env PRAHARI_AUTO_APPROVE=1 or /ws?auto_approve=1 -> eval/demo auto policy)
Client -> server: {action:'run', task:<scenario name|alert.json path>} | {action:'approval', decisions:[{id,approved}]}
                  | {action:'replay', file:'replays/x.jsonl', speed:1}
Server -> client: the events of events.py (agent/handoff/finding/.../approval/approval_result/action/verify/rbac/meta/audit/report).
No human decision within 120 s => no action is taken and the case is escalated (graph.n_gate).
"""
from __future__ import annotations

import asyncio
import json
import os
import threading
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from .audit import SignerClient
from .config import BACKEND_DIR, load_config
from .graph import Options
from .llm import LLM
from .policy import AutoApprover, QueueApprover, load_policy
from .run import SCENARIOS, load_case, run_case

app = FastAPI(title="PRAHARI")
APPROVAL_TIMEOUT_S = float(os.environ.get("PRAHARI_APPROVAL_TIMEOUT_S", "120"))


@app.get("/health")
def health() -> dict:
    return {"ok": True, "scenarios": sorted(p.name for p in SCENARIOS.iterdir() if p.is_dir())}


def _resolve(task: str) -> str:
    t = (task or "").strip()
    if (SCENARIOS / t).is_dir() or Path(t).exists():
        return t
    return "kesar"


@app.websocket("/ws")
async def ws(sock: WebSocket) -> None:
    await sock.accept()
    auto = sock.query_params.get("auto_approve") == "1" or os.environ.get("PRAHARI_AUTO_APPROVE") == "1"
    loop = asyncio.get_running_loop()
    out: asyncio.Queue = asyncio.Queue()
    approver = AutoApprover(load_policy()) if auto else QueueApprover()
    worker: threading.Thread | None = None

    def push(ev: dict) -> None:
        loop.call_soon_threadsafe(out.put_nowait, ev)

    async def pump() -> None:
        while True:
            ev = await out.get()
            if ev is None:
                return
            await sock.send_json(ev)

    pump_task = asyncio.create_task(pump())

    def work(task: str) -> None:
        try:
            cfg = load_config()
            case = load_case(_resolve(task))
            run_id = f"{case.scenario}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            replay = BACKEND_DIR / "replays" / f"{run_id}.jsonl"
            signer = None
            try:
                import tempfile
                sp = str(Path(tempfile.mkdtemp()) / "s.sock")
                SignerClient.spawn(sp)
                signer = SignerClient(sp)
            except Exception:
                signer = None
            run_case(case, LLM(cfg), replay_path=replay, chain_path=replay.with_suffix(".chain.jsonl"), approver=approver,
                     signer=signer, options=Options(approval_timeout_s=APPROVAL_TIMEOUT_S), cfg=cfg, listeners=[push], run_id=run_id)
        except Exception as e:  # noqa: BLE001
            push({"agent": "System", "state": "error", "msg": f"run failed: {type(e).__name__}: {e}"})

    try:
        while True:
            msg = json.loads(await sock.receive_text())
            act = msg.get("action")
            if act == "run" and (worker is None or not worker.is_alive()):
                worker = threading.Thread(target=work, args=(msg.get("task", ""),), daemon=True)
                worker.start()
            elif act == "approval" and isinstance(approver, QueueApprover):
                approver.submit(msg.get("decisions", []))
            elif act == "replay":
                asyncio.create_task(_replay(sock, msg))
    except WebSocketDisconnect:
        pass
    finally:
        out.put_nowait(None)
        await pump_task


async def _replay(sock: WebSocket, msg: dict) -> None:
    f = (BACKEND_DIR / str(msg.get("file", ""))).resolve()
    if BACKEND_DIR / "replays" not in f.parents or not f.exists():
        await sock.send_json({"agent": "System", "state": "error", "msg": "replay file not found"})
        return
    speed = max(0.25, float(msg.get("speed", 1)))
    last = 0
    for line in f.read_text("utf-8").splitlines():
        rec = json.loads(line)
        await asyncio.sleep(max(0, rec["t_ms"] - last) / 1000 / speed)
        last = rec["t_ms"]
        await sock.send_json(rec["event"])
