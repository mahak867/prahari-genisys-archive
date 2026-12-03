"""Citation validator (code, not an agent): a FACT must cite >=1 event_id and ALL cited ids must exist in the case window.
Otherwise it is demoted to a HYPOTHESIS. Raw vs post-validator counts are returned for the eval metrics."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..schemas import Fact, Hypothesis


@dataclass
class Demotion:
    fact: Fact
    hypothesis: Hypothesis
    missing: list[str]


@dataclass
class ValidationResult:
    valid: list[Fact] = field(default_factory=list)
    demoted: list[Demotion] = field(default_factory=list)
    raw_facts: int = 0
    raw_cited_ids: int = 0
    raw_bad_ids: int = 0

    @property
    def raw_citation_validity(self) -> float:
        return (len(self.valid) / self.raw_facts) if self.raw_facts else 1.0

    @property
    def raw_hallucinated_rate(self) -> float:
        return (self.raw_bad_ids / self.raw_cited_ids) if self.raw_cited_ids else 0.0


def validate_facts(facts: list[Fact], window_ids: set[str]) -> ValidationResult:
    res = ValidationResult(raw_facts=len(facts))
    for f in facts:
        cites = list(dict.fromkeys(f.cite))
        missing = [c for c in cites if c not in window_ids]
        res.raw_cited_ids += len(cites)
        res.raw_bad_ids += len(missing)
        if cites and not missing:
            res.valid.append(f)
            continue
        reason = ("no cited event_id" if not cites else f"cited event_id(s) not in case window: {', '.join(missing)}")
        res.demoted.append(Demotion(f, Hypothesis(id=f.id, claim=f.claim, conf=min(f.conf, 0.4),
                                                  cite=[c for c in cites if c in window_ids], reason=f"validator: {reason}",
                                                  technique=f.technique), missing))
    return res
