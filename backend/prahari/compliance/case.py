"""Input bundle for the generators + lenient CMDB lookup."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .common import NFact, _get, norm_facts


@dataclass
class CaseContext:
    case_id: str
    detected_at: str                       # ISO-8601 with offset; naive = IST
    verdict: Any                           # prahari.schemas.Verdict or dict with verdict/severity/confidence/summary/techniques/fact_refs
    facts: list[Any]                       # prahari.schemas.Fact objects or dicts {id, claim, cite, technique}
    cmdb: dict = field(default_factory=dict)      # {hosts|assets: {name: {ip, os, criticality, owner, location}} | [..]}
    org: dict = field(default_factory=dict)       # {name, sector, address, ...}
    reporter: dict = field(default_factory=dict)  # {name, designation, email, phone}
    actions: list[Any] = field(default_factory=list)  # prahari.schemas.Action or dict
    occurred_at: str = ""                  # earliest malicious event time, if known
    now: str | None = None                 # override "current time" for clock display (tests/replay)

    def nfacts(self) -> list[NFact]:
        return norm_facts(self.facts)


def assets(cmdb: dict) -> dict[str, dict]:
    """Flatten a CMDB into {name: attrs}. Accepts {hosts:{..}}, {assets:[{name|host:..}]}, or a flat name->attrs map."""
    out: dict[str, dict] = {}
    for key in ("hosts", "assets", "servers", "workstations"):
        part = cmdb.get(key)
        if isinstance(part, dict):
            out.update({str(k): (v if isinstance(v, dict) else {}) for k, v in part.items()})
        elif isinstance(part, list):
            for a in part:
                n = _get(a, "name", "") or _get(a, "host", "") or _get(a, "id", "")
                if n:
                    out[str(n)] = a if isinstance(a, dict) else {}
    if not out:
        out = {str(k): v for k, v in cmdb.items() if isinstance(v, dict)}
    return out
