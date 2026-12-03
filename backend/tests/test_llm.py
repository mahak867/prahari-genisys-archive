import json
import os

import httpx
import pytest

from prahari.config import Config
from prahari.llm import LLM, LLMError, ReplayMiss, cache_key

MSG = [{"role": "user", "content": 'Return JSON {"ok": true}'}]


def ok(model_seen, body=None):
    def handler(req: httpx.Request) -> httpx.Response:
        payload = json.loads(req.content)
        model_seen.append(payload["model"])
        assert payload["temperature"] == 0 and payload["response_format"] == {"type": "json_object"}
        assert req.headers["authorization"] == "Bearer dummy"
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(body or {"ok": True})}}]})
    return handler


def make(tmp_path, handler, provider="gemini", strict=False):
    cfg = Config(provider=provider, cache_dir=tmp_path / "c", max_retries=3, model="gemini-3-flash-preview", model_fallback="gemini-3.5-flash-lite", strict_model=strict)
    return LLM(cfg, httpx.Client(transport=httpx.MockTransport(handler)), sleep=lambda s: None)


def test_cache_key_stable_and_model_sensitive():
    assert cache_key("m", MSG) == cache_key("m", json.loads(json.dumps(MSG)))
    assert cache_key("m", MSG) != cache_key("n", MSG)


def test_live_then_cache_then_replay(tmp_path):
    seen = []
    llm = make(tmp_path, ok(seen))
    assert llm.chat_json(MSG) == {"ok": True}
    assert llm.chat_json(MSG) == {"ok": True}
    assert len(seen) == 1 and llm.calls_live == 1 and llm.calls_cached == 1
    rep = make(tmp_path, lambda r: pytest.fail("network used in replay"), provider="replay")
    assert rep.chat_json(MSG) == {"ok": True}
    with pytest.raises(ReplayMiss):
        rep.chat_json([{"role": "user", "content": "other"}])


def test_fallback_model_on_high_demand(tmp_path):
    seen = []

    def handler(req):
        m = json.loads(req.content)["model"]
        seen.append(m)
        if m == "gemini-3-flash-preview":
            return httpx.Response(503, json={"error": {"message": "This model is currently experiencing high demand"}})
        return httpx.Response(200, json={"choices": [{"message": {"content": '```json\n{"ok": 1}\n```'}}]})

    llm = make(tmp_path, handler)
    assert llm.chat_json(MSG) == {"ok": 1}
    assert llm.last_model == "gemini-3.5-flash-lite"
    assert seen[0] == "gemini-3-flash-preview" and seen[-1] == "gemini-3.5-flash-lite"


def test_non_retryable_error_raises(tmp_path):
    llm = make(tmp_path, lambda r: httpx.Response(400, json={"error": {"message": "bad request"}}))
    with pytest.raises(LLMError):
        llm.chat_json(MSG)


def test_config_rejects_bad_provider():
    with pytest.raises(ValueError):
        Config(provider="openai")


@pytest.mark.integration
def test_live_gemini_returns_valid_json(tmp_path):
    if os.environ.get("PROVIDER", "gemini") == "replay":
        pytest.skip("PROVIDER=replay")
    llm = LLM(Config(provider="gemini", cache_dir=tmp_path / "live"))
    try:
        out = llm.chat_json([{"role": "user", "content": 'Reply with JSON {"ok": true, "n": 2}'}])
    except LLMError as e:  # rate limited / proxy down twice: report, do not hide
        try:
            out = LLM(Config(provider="gemini", cache_dir=tmp_path / "live2")).chat_json(
                [{"role": "user", "content": 'Reply with JSON {"ok": true, "n": 2}'}])
        except LLMError as e2:
            pytest.skip(f"Gemini unavailable after 2 tries: {e2}")
    assert isinstance(out, dict) and out.get("ok") is True


def test_strict_model_never_falls_back_and_records_failures(tmp_path):
    seen = []

    def handler(req):
        seen.append(json.loads(req.content)["model"])
        if len(seen) < 4:
            return httpx.Response(429, json={"error": {"message": "quota"}})
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok": 1}'}}]})

    llm = make(tmp_path, handler, strict=True)
    assert llm.chat_json(MSG) == {"ok": 1}
    assert set(seen) == {"gemini-3-flash-preview"} and len(seen) == 4
    assert len(llm.failures) == 3 and llm.last_model == "gemini-3-flash-preview"
