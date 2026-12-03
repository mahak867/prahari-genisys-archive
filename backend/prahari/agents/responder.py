from __future__ import annotations

from .base import Agent, jdump
from .models import ResponderOut


class ResponderAgent(Agent):
    name = "responder"
    prompt_names = ("responder",)
    out_model = ResponderOut

    def run(self, verdict: dict, facts: list[dict], entities: dict, prior_actions: list[dict] | None = None) -> ResponderOut:
        user = ("VERDICT\n" + jdump(verdict) + "\n\nFACTS\n" + jdump(facts) + "\n\nKNOWN ENTITIES (CMDB)\n" + jdump(entities))
        if prior_actions:
            user += "\n\nALREADY EXECUTED / VERIFIED (do not repeat unless verification failed)\n" + jdump(prior_actions)
        return self.call(user)
