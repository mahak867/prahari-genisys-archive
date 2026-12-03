from __future__ import annotations

import json

from ..guard import untrusted
from ..schemas import Alert, Event
from .base import Agent, jdump
from .models import InjectionFlagOut, TriageOut


class TriageAgent(Agent):
    name = "triage"
    prompt_names = ("triage",)
    out_model = TriageOut

    def run(self, alert: Alert, enrich: dict) -> TriageOut:
        user = ("ALERT\n" + jdump(alert.model_dump()) + "\n\nENRICHMENT (CMDB + simulated TI)\n" + jdump(enrich))
        return self.call(user)


class InjectionScreener(Agent):
    """LLM half of guard/injection.py: flags free-text field values that try to instruct an AI."""
    name = "triage"
    prompt_names = ("injection_flag",)
    out_model = InjectionFlagOut

    def run(self, candidates: list[dict[str, str]]) -> InjectionFlagOut:
        blocks = "\n".join(untrusted.wrap(f"{c['event_id']}", c["text"]) for c in candidates)
        return self.call("Free-text values to screen (one <untrusted> block per item, id = event_id):\n" + blocks)
