from __future__ import annotations

from .base import Agent, jdump
from .models import ChallengerOut, VerdictReviewOut


class ChallengerAgent(Agent):
    name = "challenger"
    prompt_names = ("challenger",)
    out_model = ChallengerOut

    def run(self, alert: dict, findings: list[dict], cited_text: str, gaps: list[dict], working_verdict: str, reference: list[dict] | None = None) -> ChallengerOut:
        user = ("ALERT\n" + jdump(alert) + f"\n\nWORKING VERDICT (triage hypothesis): {working_verdict}\n\nFINDINGS (FACT and HYPOTHESIS)\n" +
                jdump(findings) + "\n\nOPEN GAPS\n" + jdump(gaps) + "\n\nTRUSTED REFERENCE RESULTS (code-computed: TI cache, CMDB, aggregates, IdP state)\n" +
                jdump(reference or []) + "\n\nCITED EVENTS\n" + cited_text)
        return self.call(user)


class VerdictChallenger(Agent):
    name = "challenger"
    prompt_names = ("challenger_verdict",)
    out_model = VerdictReviewOut

    def run(self, verdict: dict, facts: list[dict], hypotheses: list[dict], cited_text: str) -> VerdictReviewOut:
        user = ("PROPOSED VERDICT\n" + jdump(verdict) + "\n\nSURVIVING FACTS\n" + jdump(facts) + "\n\nUNPROVEN HYPOTHESES\n" +
                jdump(hypotheses) + "\n\nCITED EVENTS\n" + cited_text)
        return self.call(user)
