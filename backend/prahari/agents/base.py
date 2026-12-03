"""Agent = prompt (prompts/*.md) + strict JSON parse with pydantic, one retry on parse failure. Records LLM stats."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from ..guard.untrusted import SYSTEM_RULE
from ..llm import LLMError, ReplayMiss

PROMPT_DIR = Path(__file__).resolve().parent / "prompts"


def load_prompt(*names: str) -> str:
    return "\n\n".join((PROMPT_DIR / f"{n}.md").read_text("utf-8").strip() for n in names)


@dataclass
class LLMStats:
    calls: list[dict[str, Any]] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        lat = sorted(c["latency_ms"] for c in self.calls)
        pt = sum(c["prompt_tokens"] for c in self.calls)
        ct = sum(c["completion_tokens"] for c in self.calls)
        by_agent: dict[str, int] = {}
        for c in self.calls:
            by_agent[c["agent"]] = by_agent.get(c["agent"], 0) + 1
        return {"calls": len(self.calls), "cached": sum(1 for c in self.calls if c["cached"]),
                "parse_retries": sum(1 for c in self.calls if c["retry"]),
                "prompt_tokens": pt, "completion_tokens": ct,
                "latency_ms_total": sum(lat), "latency_ms_p50": lat[len(lat) // 2] if lat else 0,
                "latency_ms_max": lat[-1] if lat else 0, "models": sorted({c["model"] for c in self.calls}),
                "calls_by_agent": by_agent}


class ParseFailure(RuntimeError):
    pass


class Agent:
    """Subclasses set name, prompt_names, out_model, and (optionally) model selection."""
    name = "agent"
    prompt_names: tuple[str, ...] = ()
    out_model: type[BaseModel] = BaseModel
    use_challenger_model = False

    def __init__(self, llm: Any, stats: LLMStats | None = None, model: str | None = None):
        self.llm = llm
        self.stats = stats or LLMStats()
        self.model = model
        self.system = SYSTEM_RULE + "\n\n" + load_prompt(*self.prompt_names)

    def call(self, user: str) -> BaseModel:
        messages: list[dict[str, Any]] = [{"role": "system", "content": self.system}, {"role": "user", "content": user}]
        retry = False
        last_err = ""
        for attempt in range(2):
            t0 = time.monotonic()
            live0 = getattr(self.llm, "calls_live", 0)
            try:
                raw = self.llm.chat_json(messages, self.model) if self.model else self.llm.chat_json(messages)
            except ReplayMiss:
                raise
            except LLMError as e:
                self._record(t0, live0, retry)
                raise
            self._record(t0, live0, retry)
            try:
                if not isinstance(raw, dict):
                    raise ValueError("top-level JSON must be an object")
                return self.out_model.model_validate(raw)
            except (ValidationError, ValueError) as e:
                last_err = str(e)[:600]
                retry = True
                messages = messages + [
                    {"role": "assistant", "content": json.dumps(raw, ensure_ascii=False)[:3000]},
                    {"role": "user", "content": "Your previous output failed validation: " + last_err +
                     "\nReturn ONLY a corrected JSON object that follows the schema in the instructions."}]
        raise ParseFailure(f"{self.name}: output failed validation twice: {last_err}")

    def _record(self, t0: float, live0: int, retry: bool) -> None:
        usage = getattr(self.llm, "last_usage", None) or {}
        live = getattr(self.llm, "calls_live", 0) > live0
        self.stats.calls.append({
            "agent": self.name, "model": getattr(self.llm, "last_model", None) or self.model or "?",
            "latency_ms": int((time.monotonic() - t0) * 1000), "cached": not live and hasattr(self.llm, "calls_live"),
            "prompt_tokens": int(usage.get("prompt_tokens", 0) or 0), "completion_tokens": int(usage.get("completion_tokens", 0) or 0),
            "retry": retry})


def jdump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1, default=str)
