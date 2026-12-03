"""log_analyst, identity and threat_intel share one output schema; only the role prompt differs."""
from __future__ import annotations

from .base import Agent, jdump
from .models import AnalystOut


class _Analyst(Agent):
    out_model = AnalystOut

    def run(self, alert: dict, objectives: list[str], questions: list[str], results_text: str, prior: list[dict]) -> AnalystOut:
        user = ("ALERT\n" + jdump(alert) + "\n\nTRIAGE QUESTIONS\n" + jdump(questions) + "\n\nYOUR OBJECTIVES\n" + jdump(objectives) +
                "\n\nEARLIER FINDINGS (do not repeat; you may adjust conf via updates)\n" + jdump(prior) +
                "\n\nQUERY RESULTS\n" + results_text)
        return self.call(user)


class LogAnalystAgent(_Analyst):
    name = "log_analyst"
    prompt_names = ("log_analyst", "analyst_common")


class IdentityAgent(_Analyst):
    name = "identity"
    prompt_names = ("identity", "analyst_common")


class ThreatIntelAgent(_Analyst):
    name = "threat_intel"
    prompt_names = ("threat_intel", "analyst_common")
