"""LLM client: PROVIDER=gemini|replay.

* gemini: OpenAI-compatible endpoint, temperature 0, JSON mode, retry/backoff, fallback model on 429/503/"high demand".
* replay: serves ONLY from the on-disk cache (deterministic re-run of the whole graph); a miss raises ReplayMiss.
* Cache key: sha256(model + canonical messages). Responses are written on every live call (record -> replay).
"""
from __future__ import annotations

import hashlib
import json
import random
import time
from pathlib import Path
from typing import Any

import httpx

from .config import Config, load_config

RETRYABLE = {429, 500, 502, 503, 504}
OVERLOAD_MARKERS = ("high demand", "overloaded", "unavailable", "quota", "rate limit", "resource_exhausted")


class LLMError(RuntimeError):
    pass


class ReplayMiss(LLMError):
    pass


def cache_key(model: str, messages: list[dict[str, Any]]) -> str:
    blob = json.dumps({"model": model, "messages": messages}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _strip_fence(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else t[3:]
        t = t.rsplit("```", 1)[0]
    return t.strip()


class LLM:
    def __init__(self, cfg: Config | None = None, client: httpx.Client | None = None, sleep=time.sleep):
        self.cfg = cfg or load_config()
        self._client = client
        self._sleep = sleep
        self.calls_live = 0
        self.calls_cached = 0
        self.last_model: str | None = None
        self.failures: list[dict] = []          # every failed attempt, for the eval manifest
        self.last_usage: dict | None = None     # OpenAI-style usage of the last live call (None when cached)

    # ── cache ──
    def _path(self, key: str) -> Path:
        return self.cfg.cache_dir / key[:2] / f"{key}.json"

    def _read(self, key: str) -> dict | None:
        p = self._path(key)
        try:
            return json.loads(p.read_text("utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return None

    def _write(self, key: str, rec: dict) -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=1), "utf-8")
        tmp.replace(p)

    # ── public API ──
    def chat_json(self, messages: list[dict[str, Any]], model: str | None = None) -> dict[str, Any]:
        """Return the parsed JSON object the model produced for `messages`."""
        model = model or self.cfg.model
        key = cache_key(model, messages)
        hit = self._read(key)
        if hit is not None:
            self.calls_cached += 1
            self.last_model = hit.get("served_model", model)
            self.last_usage = hit.get("usage")
            return hit["json"]
        if self.cfg.provider == "replay":
            raise ReplayMiss(f"PROVIDER=replay and no cached response for key {key[:12]} (model {model})")
        parsed, served = self._call_live(messages, model)
        self.calls_live += 1
        self.last_model = served
        self._write(key, {"model": model, "served_model": served, "messages": messages, "json": parsed,
                          "usage": self.last_usage})
        return parsed

    def _record_failure(self, model: str, attempt: int, err: str) -> None:
        self.failures.append({"model": model, "attempt": attempt, "error": err[:300]})
        if len(self.failures) > 500:
            del self.failures[:100]

    # ── live ──
    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.cfg.timeout_s)
        return self._client

    def _post(self, model: str, messages: list[dict[str, Any]]) -> httpx.Response:
        body = {"model": model, "messages": messages, "temperature": 0,
                "response_format": {"type": "json_object"}}
        return self._http().post(self.cfg.base_url, json=body, headers={
            "Authorization": f"Bearer {self.cfg.api_key}", "Content-Type": "application/json"})

    @staticmethod
    def _overloaded(r: httpx.Response) -> bool:
        return r.status_code in (429, 503) or any(m in r.text.lower() for m in OVERLOAD_MARKERS)

    def _call_live(self, messages: list[dict[str, Any]], model: str) -> tuple[dict[str, Any], str]:
        strict = self.cfg.strict_model
        models = [model] + ([self.cfg.model_fallback] if (self.cfg.model_fallback != model and not strict) else [])
        # EVAL_STRICT_MODEL: never switch model; back off (longer, more attempts) and record every failure.
        attempts = max(self.cfg.max_retries, 12) if strict else self.cfg.max_retries
        last_err = "no attempt"
        for mi, m in enumerate(models):
            for attempt in range(attempts):
                try:
                    r = self._post(m, messages)
                except httpx.TransportError as e:
                    last_err = f"{type(e).__name__}: {e}"
                    self._record_failure(m, attempt, last_err)
                    self._sleep(min(2 ** attempt, 20 if not strict else 60) + random.random())
                    continue
                if r.status_code == 200:
                    try:
                        self.last_usage = r.json().get("usage")
                        content = r.json()["choices"][0]["message"]["content"]
                        return json.loads(_strip_fence(content)), m
                    except (KeyError, IndexError, ValueError, TypeError) as e:
                        last_err = f"bad JSON from {m}: {e}"
                        self._record_failure(m, attempt, last_err)
                        continue   # temp 0 may still vary; retry immediately once per attempt
                last_err = f"HTTP {r.status_code} from {m}: {r.text[:200]}"
                self._record_failure(m, attempt, last_err)
                if r.status_code in RETRYABLE or self._overloaded(r):
                    # first overload on the primary: switch model right away if a fallback exists
                    if not strict and self._overloaded(r) and mi + 1 < len(models) and attempt >= 1:
                        break
                    self._sleep(min(2 ** attempt, 20 if not strict else 60) + random.random())
                    continue
                raise LLMError(last_err)   # 4xx other than 429: not retryable
        raise LLMError(f"all attempts failed: {last_err}")
