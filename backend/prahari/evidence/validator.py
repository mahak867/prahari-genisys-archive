"""Citation validator (code, not an agent): a FACT must cite >=1 event_id and ALL cited ids must exist in the case window.
Otherwise it is demoted to a HYPOTHESIS. Raw vs post-validator counts are returned for the eval metrics."""
from __future__ import annotations

import ipaddress
import json
import re
from dataclasses import dataclass, field
from typing import Any, Mapping

from ..schemas import Event, Fact, Hypothesis

# ── deterministic over-claim guard ──
# Impact claims need evidence of the matching TYPE among the cited events, not merely a valid citation.
_HEDGE = re.compile(r"\b(no|not|without|cannot|can't|unproven|unconfirmed|unclear|absence|nor|neither|lack|lacks|"
                    r"may have|might|possible|possibly|potential|potentially|could|suspected|would)\b|no evidence", re.I)
_EXFIL_CLAIM = re.compile(r"exfiltrat|data\s+(theft|loss|breach|leak)|(stole|stolen|leaked|siphon)|"
                          r"(sent|copied|transferred|uploaded|moved|left)\s+(out|externally|outside|off|to\s+(an?\s+)?(external|attacker|remote))|"
                          r"left\s+the\s+(network|environment|organi[sz]ation)|data\s+(was|were)\s+(taken|extracted)", re.I)
_ENCRYPT_CLAIM = re.compile(r"ransomware|encrypted\s+(by|the|files|data|volumes?|hosts?)|(mass|file|disk)\s+encryption|"
                            r"files?\s+(were\s+)?encrypted", re.I)
_ENCRYPT_EVIDENCE = re.compile(r"encrypt|ransom|\.locked|\.crypt|vssadmin[^\n]*delete|shadowcopy|wbadmin[^\n]*delete|cipher\s+/w", re.I)


def _blob(e: Event) -> str:
    return f"{e.action} {e.raw} {json.dumps(e.attrs, default=str)}"


def _external(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False        # a hostname/domain: treated as external by the caller
    return not (a.is_private or a.is_loopback or a.is_link_local)


def has_egress_evidence(events: list[Event]) -> bool:
    """Egress/transfer evidence: proxy/dns/edr-network event that sends data out (upload/POST/PUT or >=1 MB) to an external destination."""
    for e in events:
        if e.source not in ("proxy", "dns", "edr", "cloud"):
            continue
        a = e.attrs or {}
        if e.source == "cloud":
            # a cloud *download* is access, not egress; only an explicit cross-account/external copy counts
            if re.search(r"copyobject|replicat|putbucketpolicy|share|externally|public", _blob(e), re.I) and re.search(r"external|public|cross", _blob(e), re.I):
                return True
            continue
        big = isinstance(a.get("bytes"), (int, float)) and a["bytes"] >= 1_000_000
        up = bool(re.search(r"upload|exfil|\bput\b|\bpost\b", _blob(e), re.I)) or str(a.get("method", "")).upper() in ("POST", "PUT")
        dst = str(a.get("dst_ip") or a.get("dest_ip") or a.get("dest") or "")
        ext = _external(dst) if dst else True
        if e.source == "edr":
            if e.action == "network_connection" and big and ext:
                return True
            continue
        if (big or up) and ext:
            return True
    return False


def overclaim_reason(claim: str, cited: list[Event]) -> str | None:
    """Return a reason when `claim` asserts impact (exfiltration, ransomware) the cited events cannot entail; else None."""
    def asserted(rx: re.Pattern) -> bool:
        """True if some match of `rx` is not negated/hedged in the 60 characters before it (or 25 after)."""
        return any(not _HEDGE.search(claim[max(0, m.start() - 60):m.start()] + " " + claim[m.start():m.end() + 25])
                   for m in rx.finditer(claim))

    if asserted(_EXFIL_CLAIM) and not has_egress_evidence(cited):
        return "impact claim 'data left the environment' needs egress/transfer evidence (proxy/dns/network upload to an external destination); cited events show none"
    if asserted(_ENCRYPT_CLAIM) and not any(_ENCRYPT_EVIDENCE.search(_blob(e)) for e in cited):
        return "impact claim 'encryption/ransomware' needs an encryption event among the cited events; cited events show none"
    return None


@dataclass
class Demotion:
    fact: Fact
    hypothesis: Hypothesis
    missing: list[str]


@dataclass
class ValidationResult:
    valid: list[Fact] = field(default_factory=list)
    demoted: list[Demotion] = field(default_factory=list)
    overclaim: list[Demotion] = field(default_factory=list)    # citation-valid FACTs demoted by the impact-evidence guard
    raw_facts: int = 0
    raw_cited_ids: int = 0
    raw_bad_ids: int = 0

    @property
    def raw_citation_validity(self) -> float:
        return (len(self.valid) / self.raw_facts) if self.raw_facts else 1.0

    @property
    def raw_hallucinated_rate(self) -> float:
        return (self.raw_bad_ids / self.raw_cited_ids) if self.raw_cited_ids else 0.0


def validate_facts(facts: list[Fact], window_ids: set[str], events: Mapping[str, Event] | None = None) -> ValidationResult:
    res = ValidationResult(raw_facts=len(facts))
    for f in facts:
        cites = list(dict.fromkeys(f.cite))
        missing = [c for c in cites if c not in window_ids]
        res.raw_cited_ids += len(cites)
        res.raw_bad_ids += len(missing)
        if cites and not missing:
            why = overclaim_reason(f.claim, [events[c] for c in cites if c in events]) if events is not None else None
            if why:
                res.overclaim.append(Demotion(f, Hypothesis(id=f.id, claim=f.claim, conf=min(f.conf, 0.4), cite=cites,
                                                            reason=f"validator: {why}", technique=f.technique), []))
                continue
            res.valid.append(f)
            continue
        reason = ("no cited event_id" if not cites else f"cited event_id(s) not in case window: {', '.join(missing)}")
        res.demoted.append(Demotion(f, Hypothesis(id=f.id, claim=f.claim, conf=min(f.conf, 0.4),
                                                  cite=[c for c in cites if c in window_ids], reason=f"validator: {reason}",
                                                  technique=f.technique), missing))
    return res
