"""Tool registry. Everything here is only reachable through policy.gate.Gate.call."""
from __future__ import annotations

from typing import Any, Callable

from .sim import SimState
from .store import Cmdb, CaseStore, TiCache, load_events_jsonl, parse_t


def build_toolbox(store: CaseStore, sim: SimState, cmdb: Cmdb, ti: TiCache) -> dict[str, Callable[..., Any]]:
    def pinned(source: str):
        def q(**kw):
            kw.pop("source", None)
            return store.query(source=source, **kw)
        return q

    def cmdb_lookup(entity: str = "", **kw):
        return cmdb.lookup(entity or kw.get("host") or kw.get("user") or "")

    def key_state(key: str = "", access_key_id: str = "", **_):
        return sim.key_state(key or access_key_id)

    return {
        "siem.query": store.query,
        "siem.aggregate": store.aggregate,
        "siem.request_source": store.request_source,
        "edr.query": pinned("edr"),
        "edr.host_state": lambda host="", **_: sim.host_state(host),
        "idp.query": pinned("idp"),
        "idp.user_state": lambda user="", **_: sim.user_state(user),
        "cloud.query": pinned("cloud"),
        "cloud.key_state": key_state,
        "cmdb.lookup": cmdb_lookup,
        "ti.lookup": lambda indicator="", **_: ti.lookup(indicator),
        "response.open_ticket": sim.open_ticket,
        "response.notify": sim.notify,
        "response.monitor": sim.monitor,
        "response.revoke_sessions": sim.revoke_sessions,
        "response.isolate_host": sim.isolate_host,
        "response.rotate_key": sim.rotate_key,
        "response.disable_account": sim.disable_account,
    }


__all__ = ["build_toolbox", "SimState", "CaseStore", "Cmdb", "TiCache", "load_events_jsonl", "parse_t"]
