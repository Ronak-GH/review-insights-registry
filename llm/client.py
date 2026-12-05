"""One client for all models (OpenAI-compatible APIs: Groq, Ollama, OpenRouter), plus a mock for offline tests."""
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
THINK_RE = re.compile(r"<think>.*?</think>", re.S | re.I)
DEFAULT_CONFIG = ROOT / "config" / "models.yaml"


@dataclass
class LLMResult:
    text: str
    in_tokens: int = 0
    out_tokens: int = 0
    latency_s: float = 0.0
    cost_usd: float = 0.0
    error: str = ""
    raw: dict = field(default_factory=dict)


def load_models_config(path: Path | str = DEFAULT_CONFIG) -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["_path"] = str(path)
    return cfg


class LLMClient:
    """Calls a model alias from the models config. Transport/rate-limit errors are retried here
    (they are NOT counted as repairs); a parameter the provider rejects is dropped and retried."""

    def __init__(self, config: dict | None = None):
        from dotenv import load_dotenv
        from openai import OpenAI
        load_dotenv(ROOT / ".env")
        self.cfg = config or load_models_config()
        self._OpenAI, self._clients = OpenAI, {}

    @property
    def clients(self):
        return self

    def __getitem__(self, name):
        """Create a provider client on first use, so a missing Groq key only matters if a Groq model is called."""
        if name not in self._clients:
            p = self.cfg["providers"][name]
            key_env = p.get("api_key_env") or ""
            key = os.environ.get(key_env) if key_env else "not-needed"
            if not key:
                raise RuntimeError(f"No API key for provider '{name}': set {key_env} in .env (see .env.example)")
            self._clients[name] = (self._OpenAI(base_url=p["base_url"], api_key=key, timeout=900), p.get("kind", name))
        return self._clients[name]

    def model_info(self, alias: str) -> dict:
        return self.cfg["models"][alias]

    def chat(self, alias: str, messages: list[dict], params: dict | None = None) -> LLMResult:
        info = self.model_info(alias)
        client, kind = self.clients[info["provider"]]
        params = dict(params or {})
        strip_think = params.pop("strip_think_tags", info.get("strip_think_tags", False))
        json_mode = params.pop("json_mode", True)
        effort = params.pop("reasoning_effort", None)
        kwargs = {"model": info["id"], "messages": messages,
                  "temperature": params.pop("temperature", 0.0),
                  "max_tokens": params.pop("max_tokens", 800), "seed": params.pop("seed", 42)}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        if effort and "gpt-oss" in info["id"]:
            kwargs["reasoning_effort"] = effort
        if kind == "openrouter":
            kwargs["extra_body"] = {"usage": {"include": True}}
        t0, last_err = time.perf_counter(), ""
        for attempt in range(6):
            try:
                r = client.chat.completions.create(**kwargs)
                text = (r.choices[0].message.content or "") if r.choices else ""
                if strip_think:
                    text = THINK_RE.sub("", text)
                u = r.usage
                n_in, n_out = (u.prompt_tokens or 0, u.completion_tokens or 0) if u else (0, 0)
                price = info.get("price_per_mtok", {})
                cost = n_in / 1e6 * price.get("input", 0) + n_out / 1e6 * price.get("output", 0)
                return LLMResult(text.strip(), n_in, n_out, time.perf_counter() - t0, cost)
            except Exception as e:  # noqa: BLE001 - provider errors vary
                last_err = f"{type(e).__name__}: {e}"[:400]
                dropped = False
                for opt in ("response_format", "reasoning_effort", "seed", "extra_body"):
                    if opt in kwargs and opt in last_err:
                        kwargs.pop(opt)                      # provider does not support this option
                        dropped = True
                if dropped:
                    continue
                if re.search(r"per day|TPD|RPD|daily", last_err, re.I):
                    break                                    # daily quota used up: waiting will not help today
                if "RateLimit" in last_err or "429" in last_err:
                    time.sleep(min(60, 10 * (attempt + 1)))  # free tiers: wait out the per-minute limit
                else:
                    time.sleep(2 ** attempt)
        return LLMResult("", latency_s=time.perf_counter() - t0, error=last_err)


class MockClient:
    """Offline stand-in used by tests and `--mock`: answers with the case's expected JSON (a 'perfect model').
    Set `bad_first=True` to return broken JSON on the first call, to exercise the repair path."""

    def __init__(self, config: dict | None = None, bad_first: bool = False):
        self.cfg = config or load_models_config()
        self.expected, self.bad_first, self.calls = None, bad_first, 0

    def model_info(self, alias: str) -> dict:
        return self.cfg["models"][alias]

    def chat(self, alias: str, messages: list[dict], params: dict | None = None) -> LLMResult:
        self.calls += 1
        n_in = sum(len(m["content"]) // 4 for m in messages)
        if self.bad_first and len(messages) <= 2:
            return LLMResult('{"oops": ', n_in, 3, 0.01)
        text = json.dumps(self.expected) if self.expected is not None else "{}"
        return LLMResult(text, n_in, len(text) // 4, 0.01)
