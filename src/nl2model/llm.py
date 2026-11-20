"""Calls to the LLM providers, with optional JSON-schema output."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx
import yaml

TIMEOUT = httpx.Timeout(600.0, connect=30.0)


@dataclass
class Reply:
    text: str
    usage: dict
    seconds: float
    stop_reason: str | None
    raw: dict = field(repr=False, default_factory=dict)

    def json(self):
        return json.loads(self.text)


def load_env(path: Path | None) -> None:
    if not path or not Path(path).exists():
        return
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"'))


def load_models(path: Path) -> dict[str, dict]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _schema_for_provider(schema: dict) -> dict:
    return {k: v for k, v in schema.items() if k not in ("$schema", "title")}


def _openrouter(cfg: dict, system: str, messages: list[dict], schema: dict | None) -> tuple[dict, dict]:
    body = {
        "model": cfg["model"],
        "messages": [{"role": "system", "content": system}, *messages],
        "max_tokens": cfg.get("max_tokens", 16000),
        "usage": {"include": True},
    }
    if "temperature" in cfg:
        body["temperature"] = cfg["temperature"]
    if "reasoning_effort" in cfg:
        body["reasoning"] = {"effort": cfg["reasoning_effort"]}
    if "routing" in cfg:
        body["provider"] = cfg["routing"]
    if schema:
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "model", "strict": True, "schema": _schema_for_provider(schema)},
        }
    r = httpx.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"},
        json=body,
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError(f"OpenRouter: {data['error']}")
    choice = data["choices"][0]
    u = data.get("usage", {})
    usage = {
        "input": u.get("prompt_tokens"),
        "output": u.get("completion_tokens"),
        "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        "cache_read": (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
        "cost_usd": u.get("cost"),
        "provider": data.get("provider"),
    }
    return {"text": choice["message"].get("content") or "", "stop": choice.get("finish_reason"), "usage": usage}, data


def _anthropic(cfg: dict, system: str, messages: list[dict], schema: dict | None) -> tuple[dict, dict]:
    body = {
        "model": cfg["model"],
        "max_tokens": cfg.get("max_tokens", 16000),
        "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        "messages": messages,
    }
    output_config = {}
    if "effort" in cfg:
        output_config["effort"] = cfg["effort"]
    if schema:
        output_config["format"] = {"type": "json_schema", "schema": _schema_for_provider(schema)}
    if output_config:
        body["output_config"] = output_config
    r = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json=body,
        timeout=TIMEOUT,
    )
    if r.status_code >= 400:
        raise RuntimeError(f"Anthropic {r.status_code}: {r.text[:500]}")
    data = r.json()
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    u = data.get("usage", {})
    usage = {
        "input": u.get("input_tokens"),
        "output": u.get("output_tokens"),
        "cache_read": u.get("cache_read_input_tokens"),
        "cache_write": u.get("cache_creation_input_tokens"),
    }
    return {"text": text, "stop": data.get("stop_reason"), "usage": usage}, data


def _deepseek(cfg: dict, system: str, messages: list[dict], schema: dict | None) -> tuple[dict, dict]:
    # OpenAI-compatible; JSON mode only, the caller validates against the schema
    body = {
        "model": cfg["model"],
        "messages": ([{"role": "system", "content": system}] if system else []) + messages,
        "max_tokens": cfg.get("max_tokens", 16000),
    }
    if "temperature" in cfg:
        body["temperature"] = cfg["temperature"]
    if "thinking" in cfg:
        body["thinking"] = {"type": cfg["thinking"]}
    if "reasoning_effort" in cfg:
        body["reasoning_effort"] = cfg["reasoning_effort"]
    if schema:
        body["response_format"] = {"type": "json_object"}
    r = httpx.post(
        cfg.get("base_url", "https://api.deepseek.com/chat/completions"),
        headers={"Authorization": f"Bearer {os.environ[cfg.get('key_env', 'DEEPSEEK_API_KEY')]}"},
        json=body,
        timeout=TIMEOUT,
    )
    if r.status_code >= 400:
        raise RuntimeError(f"DeepSeek {r.status_code}: {r.text[:500]}")
    data = r.json()
    choice = data["choices"][0]
    u = data.get("usage", {})
    usage = {
        "input": u.get("prompt_tokens"),
        "output": u.get("completion_tokens"),
        "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        "cache_read": u.get("prompt_cache_hit_tokens"),
    }
    return {"text": choice["message"].get("content") or "", "stop": choice.get("finish_reason"), "usage": usage}, data


PROVIDERS = {"openrouter": _openrouter, "anthropic": _anthropic, "deepseek": _deepseek}


RETRY_WAIT = (30, 60, 120)  # seconds before each new attempt after a rate limit or overload


def _transient(exc: Exception) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in (429, 500, 502, 503, 529)
    if isinstance(exc, httpx.TransportError):
        return True
    return isinstance(exc, RuntimeError) and any(f" {c}:" in str(exc) for c in ("429", "500", "502", "503", "529"))


def complete(cfg: dict, system: str, messages: list[dict], schema: dict | None = None) -> Reply:
    # seconds count the successful attempt only; waits are logged in retries
    retries = []
    for wait in (*RETRY_WAIT, None):
        start = time.monotonic()
        try:
            result, raw = PROVIDERS[cfg["provider"]](cfg, system, messages, schema)
        except Exception as exc:
            if wait is None or not _transient(exc):
                raise
            retries.append({"error": str(exc)[:200], "wait": wait})
            time.sleep(wait)
            continue
        usage = result["usage"] | ({"retries": len(retries)} if retries else {})
        return Reply(result["text"], usage, round(time.monotonic() - start, 2), result["stop"], raw)
    raise AssertionError("unreachable")
