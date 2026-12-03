"""Shared draft machinery: fact normalisation, sentence/fact_ref checker, Draft model, rendering.

Contract: every narrative sentence in a draft ends up with >=1 VALID fact_ref like [F3]. Text from any source
(deterministic builder or an LLM phraser) passes through `check_text`, which drops sentences with no valid ref,
strips invalid refs, and logs every drop. Form fields (reporter contact, org name...) are not sentences; they are
either filled from case/CMDB metadata or an explicit "[TO FILL: ...]".
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable

from jinja2 import Environment, FileSystemLoader, StrictUndefined

log = logging.getLogger("prahari.compliance")

DISCLAIMER = "DRAFT - for human review; not legal advice."
REF_RE = re.compile(r"\[(F\d+)\]")
_REF_AFTER_STOP = re.compile(r"([.!?])\s*((?:\[F\d+\]\s*)+)")
_SPLIT = re.compile(r"(?<=[.!?])\s+")
TEMPLATES = Path(__file__).parent / "templates"


def to_fill(what: str) -> str:
    return f"[TO FILL: {what}]"


@dataclass(frozen=True)
class NFact:
    id: str
    claim: str
    cite: tuple[str, ...] = ()
    technique: str = ""


def _get(o: Any, k: str, default: Any = "") -> Any:
    return o.get(k, default) if isinstance(o, dict) else getattr(o, k, default)


def norm_facts(facts: Iterable[Any]) -> list[NFact]:
    """Accepts prahari.schemas.Fact objects or dicts {id, claim, cite, technique}."""
    return [NFact(str(_get(f, "id")), str(_get(f, "claim")), tuple(_get(f, "cite", ()) or ()),
                  str(_get(f, "technique", "") or "")) for f in facts]


@dataclass
class Sentence:
    text: str          # without trailing refs
    refs: list[str]

    def render(self) -> str:
        return f"{self.text} " + "".join(f"[{r}]" for r in self.refs) + "."


@dataclass
class Dropped:
    section: str
    text: str
    reason: str


@dataclass
class Field_:
    label: str
    value: str
    source: str = ""   # where the value came from (case metadata / CMDB / TO FILL)

    @property
    def missing(self) -> bool:
        return "[TO FILL" in self.value


@dataclass
class Block:
    key: str
    heading: str
    fields: list[Field_] = field(default_factory=list)
    sentences: list[Sentence] = field(default_factory=list)
    note: str = ""


def check_text(text: str, valid_ids: set[str], section: str, dropped: list[Dropped]) -> list[Sentence]:
    """Deterministic gate. Keeps a sentence only if it has >=1 ref that exists in valid_ids."""
    text = _REF_AFTER_STOP.sub(lambda m: " " + m.group(2).strip() + m.group(1) + " ", text.strip())
    out: list[Sentence] = []
    for raw in filter(None, (s.strip() for s in _SPLIT.split(text))):
        refs = REF_RE.findall(raw)
        good = list(dict.fromkeys(r for r in refs if r in valid_ids))
        bad = [r for r in dict.fromkeys(refs) if r not in valid_ids]
        body = REF_RE.sub("", raw).strip().rstrip(".!?").strip()
        body = re.sub(r"\s+", " ", body)
        if not body:
            continue
        if not good:
            reason = f"invalid fact_ref {bad}" if bad else "no fact_ref"
            dropped.append(Dropped(section, raw, reason))
            log.warning("compliance: dropped sentence in %s (%s): %s", section, reason, raw)
            continue
        if bad:
            dropped.append(Dropped(section, raw, f"invalid fact_ref {bad} stripped; kept {good}"))
            log.warning("compliance: stripped invalid refs %s in %s", bad, section)
        out.append(Sentence(body, good))
    return out


# phraser(section_key, facts, instruction) -> text containing [F#] refs. May be an LLM; output is always re-checked.
Phraser = Callable[[str, list[NFact], str], str]


def llm_phraser(llm: Any) -> Phraser:
    """Adapter for prahari.llm.LLM (uses its public chat_json)."""
    def _p(section: str, facts: list[NFact], instruction: str) -> str:
        msgs = [
            {"role": "system", "content": (
                "You draft regulator-facing incident report text. Use ONLY the facts supplied. Every sentence MUST end "
                "with the id(s) of the supporting fact(s) in the form [F3]. Do not add anything not in the facts. "
                'Return JSON {"sentences": ["...", ...]}.')},
            {"role": "user", "content": json.dumps({"section": section, "instruction": instruction,
                                                      "facts": [{"id": f.id, "claim": f.claim} for f in facts]})},
        ]
        return " ".join(llm.chat_json(msgs).get("sentences", []))
    return _p


@dataclass
class Draft:
    kind: str                    # certin | dpdp
    title: str
    case_id: str
    detected_at: str
    clocks: list[dict]
    banners: list[str]
    blocks: list[Block]
    dropped: list[Dropped]
    valid_ids: list[str]
    disclaimer: str = DISCLAIMER

    # ---- exports ----
    def markdown(self) -> str:
        tpl = Environment(loader=FileSystemLoader(str(TEMPLATES)), undefined=StrictUndefined, keep_trailing_newline=True,
                          trim_blocks=True, lstrip_blocks=True).get_template(
            "certin_incident.md" if self.kind == "certin" else "dpdp_breach.md")
        return tpl.render(d=self)

    def report_event(self) -> dict:
        """UI contract: {type:'report', kind, sections:[{text, fact_refs}]} (narrative sentences only)."""
        secs = [{"text": f"{b.heading}: {s.text}.", "fact_refs": s.refs} for b in self.blocks for s in b.sentences]
        return {"type": "report", "kind": self.kind, "sections": secs}

    def to_json(self) -> dict:
        return {
            "kind": self.kind, "title": self.title, "case_id": self.case_id, "detected_at": self.detected_at,
            "disclaimer": self.disclaimer, "clocks": self.clocks, "banners": self.banners,
            "blocks": [{"key": b.key, "heading": b.heading, "note": b.note,
                        "fields": [{"label": f.label, "value": f.value, "source": f.source, "to_fill": f.missing}
                                   for f in b.fields],
                        "sentences": [{"text": s.text, "fact_refs": s.refs} for s in b.sentences]} for b in self.blocks],
            "dropped": [{"section": d.section, "text": d.text, "reason": d.reason} for d in self.dropped],
            "report_event": self.report_event(),
        }

    def to_report(self):
        """prahari.schemas.Report (kind certin|dpdp) if schemas is importable."""
        from prahari.schemas import Report, ReportSection
        return Report(kind=self.kind, case_id=self.case_id, detected_at=self.detected_at,
                      sections=[ReportSection(text=s["text"], fact_refs=s["fact_refs"])
                                for s in self.report_event()["sections"]])

    def all_sentences(self) -> list[Sentence]:
        return [s for b in self.blocks for s in b.sentences]


def facts_mentioning(facts: list[NFact], *needles: str) -> list[NFact]:
    ns = [n.lower() for n in needles if n]
    return [f for f in facts if any(n in f.claim.lower() for n in ns)]


def build_section(key: str, heading: str, candidate_facts: list[NFact], valid_ids: set[str], dropped: list[Dropped],
                  phraser: Phraser | None, instruction: str, empty_fill: str) -> Block:
    """Narrative block: LLM phrasing if a phraser is given (checked), else one sentence per fact. Never empty:
    falls back to deterministic text, then to an explicit TO FILL note."""
    blk = Block(key, heading)
    sents: list[Sentence] = []
    if phraser and candidate_facts:
        try:
            sents = check_text(phraser(key, candidate_facts, instruction), valid_ids, key, dropped)
        except Exception as e:  # LLM failure must never break the compliance clock
            log.warning("compliance: phraser failed for %s: %s", key, e)
    if not sents:
        for f in candidate_facts:
            sents += check_text(f"{f.claim.rstrip('.')} [{f.id}].", valid_ids, key, dropped)
    blk.sentences = sents
    if not sents:
        blk.note = to_fill(empty_fill)
    return blk
