"""Environment-driven configuration. Never put API keys here: the sandbox proxy injects the real key."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _env(name: str, default: str) -> str:
    v = os.environ.get(name)
    return v if v else default


@dataclass(frozen=True)
class Config:
    provider: str = field(default_factory=lambda: _env("PROVIDER", "gemini").lower())   # gemini | replay
    model: str = field(default_factory=lambda: _env("MODEL", "gemini-3.5-flash-lite"))
    model_challenger: str = field(default_factory=lambda: _env("MODEL_CHALLENGER", "gemini-3.5-flash-lite"))
    model_fallback: str = field(default_factory=lambda: _env("MODEL_FALLBACK", "gemini-3.5-flash"))
    strict_model: bool = field(default_factory=lambda: _env("EVAL_STRICT_MODEL", "0").lower() in ("1", "true", "yes"))
    seed: int = field(default_factory=lambda: int(_env("SEED", "1337")))
    base_url: str = field(default_factory=lambda: _env(
        "LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"))
    # "dummy" on purpose: the egress proxy swaps in the real credential.
    api_key: str = field(default_factory=lambda: _env("LLM_API_KEY", "dummy"))
    cache_dir: Path = field(default_factory=lambda: Path(_env("LLM_CACHE_DIR", str(BACKEND_DIR / ".cache" / "llm"))))
    max_retries: int = field(default_factory=lambda: int(_env("LLM_MAX_RETRIES", "5")))
    timeout_s: float = field(default_factory=lambda: float(_env("LLM_TIMEOUT_S", "90")))
    data_dir: Path = BACKEND_DIR / "data"

    def __post_init__(self) -> None:
        if self.provider not in ("gemini", "replay"):
            raise ValueError(f"PROVIDER must be gemini|replay, got {self.provider!r}")


def load_config() -> Config:
    return Config()
