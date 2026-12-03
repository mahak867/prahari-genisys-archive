"""PRAHARI compliance drafts: CERT-In incident report + DPDP breach intimation. Every sentence carries a [F#] fact_ref."""
from .case import CaseContext
from .certin import generate_certin
from .clock import Clock, certin_clock, dpdp_clock
from .common import DISCLAIMER, Draft, check_text, llm_phraser
from .dpdp import generate_dpdp

__all__ = ["CaseContext", "generate_certin", "generate_dpdp", "Clock", "certin_clock", "dpdp_clock", "Draft",
           "check_text", "llm_phraser", "DISCLAIMER"]


def export(draft: Draft, out_dir) -> tuple:
    """Write <case>_<kind>.md and .json; returns (md_path, json_path)."""
    import json
    from pathlib import Path
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    md, js = d / f"{draft.case_id}_{draft.kind}.md", d / f"{draft.case_id}_{draft.kind}.json"
    md.write_text(draft.markdown(), encoding="utf-8")
    js.write_text(json.dumps(draft.to_json(), indent=2, ensure_ascii=False), encoding="utf-8")
    return md, js
