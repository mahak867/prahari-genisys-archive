from __future__ import annotations

from .base import Agent, jdump
from .models import ReporterOut


class ReporterAgent(Agent):
    name = "reporter"
    prompt_names = ("reporter",)
    out_model = ReporterOut

    def run(self, ctx: dict) -> ReporterOut:
        return self.call("CASE OUTCOME\n" + jdump(ctx))
