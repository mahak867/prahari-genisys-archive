from __future__ import annotations

from ..schemas import Alert
from .base import Agent, jdump
from .models import PlanOut, VerdictOut


class PlannerAgent(Agent):
    name = "planner"
    prompt_names = ("planner",)
    out_model = PlanOut

    def run(self, alert: Alert, triage: dict, coverage: dict, replan: dict | None = None) -> PlanOut:
        user = ("ALERT\n" + jdump(alert.model_dump()) + "\n\nTRIAGE\n" + jdump(triage) + "\n\nCASE COVERAGE\n" + jdump(coverage))
        if replan:
            user += "\n\nRE-PLAN CONTEXT (do not repeat earlier queries)\n" + jdump(replan)
        else:
            user += "\n\nThis is the initial plan."
        return self.call(user)


class VerdictAgent(Agent):
    name = "planner"
    prompt_names = ("verdict",)
    out_model = VerdictOut

    def run(self, ctx: dict) -> VerdictOut:
        return self.call("CASE STATE\n" + jdump(ctx))
