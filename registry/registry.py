"""Prompt Registry: versioned prompt files + templating + per-model variants.

Usage:
    from registry.registry import PromptRegistry
    reg = PromptRegistry()                                   # loads prompts/**/*.yaml
    p = reg.get("sentiment_classifier")                      # latest version
    p = reg.get("sentiment_classifier", version="1.0.0")     # a pinned version
    messages = p.render({"review_id": "R1", ...}, model="qwen")
    params = p.params("gpt_oss")
"""
import importlib
import json
from datetime import date
import os
from functools import cached_property
from pathlib import Path
from typing import Literal, Optional

import yaml
from jinja2 import Environment, StrictUndefined
from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parent.parent
PROMPTS_DIR = Path(os.environ.get("PARTB_PROMPTS", ROOT / "prompts"))
_jinja = Environment(undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)


def semver_key(v: str):
    return tuple(int(x) for x in v.split("."))


def count_tokens(text: str) -> int:
    """Token count with the cl100k tokenizer (falls back to ~4 characters per token if tiktoken is missing)."""
    try:
        import tiktoken
        return len(tiktoken.get_encoding("cl100k_base").encode(text))
    except Exception:
        return max(1, len(text) // 4)


def load_class(path: str):
    module, name = path.rsplit(".", 1)
    return getattr(importlib.import_module(module), name)


class EvalSpec(BaseModel):
    metric: Literal["extraction", "classification", "validation", "generation"]
    label_fields: list[str] = Field(default_factory=list)   # accuracy + macro-F1
    set_fields: list[str] = Field(default_factory=list)     # set F1, e.g. "mentions.aspect"
    exact_fields: list[str] = Field(default_factory=list)   # exact match
    text_field: Optional[str] = None                        # ROUGE-L


class PromptEntry(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]+$")
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    owner: str
    created_at: date = Field(description="date the version was created, YYYY-MM-DD")
    task_type: Literal["extraction", "classification", "validation", "generation"]
    description: str = Field(min_length=10)
    input_schema: str
    output_schema: str
    default_params: dict = Field(default_factory=lambda: {"temperature": 0.0, "max_tokens": 800})
    eval: EvalSpec
    system: str = ""
    template: str
    few_shots: list[dict] = Field(default_factory=list)
    model_variants: dict[str, dict] = Field(default_factory=dict)
    changelog: list[str] = Field(min_length=1)

    @field_validator("template")
    @classmethod
    def must_have_output_schema(cls, v):
        if "output_json_schema" not in v:
            raise ValueError("template must include {{ output_json_schema }} so the model sees the exact output format")
        return v

    # ---- runtime helpers ----
    @cached_property
    def input_model(self):
        return load_class(self.input_schema)

    @cached_property
    def output_model(self):
        return load_class(self.output_schema)

    def output_json_schema(self) -> str:
        return json.dumps(self.output_model.model_json_schema(), indent=1)

    def render(self, data: dict, model: Optional[str] = None) -> list[dict]:
        from schemas.common import RULES
        ctx = {**data, "input": data, "rules": RULES, "few_shots": self.few_shots,
               "input_json": json.dumps(data, ensure_ascii=False, indent=1),
               "output_json_schema": self.output_json_schema(), "model": model}
        msgs = []
        if self.system.strip():
            msgs.append({"role": "system", "content": _jinja.from_string(self.system).render(**ctx).strip()})
        msgs.append({"role": "user", "content": _jinja.from_string(self.template).render(**ctx).strip()})
        return msgs

    def params(self, model: Optional[str] = None) -> dict:
        p = dict(self.default_params)
        p.update(self.model_variants.get(model or "", {}))
        return p

    def authored_tokens(self) -> int:
        """Tokens a person wrote: system + template + few-shot examples (the injected JSON schema is not counted)."""
        shots = json.dumps(self.few_shots, ensure_ascii=False) if self.few_shots else ""
        return count_tokens(self.system + "\n" + self.template + "\n" + shots)


class PromptRegistry:
    def __init__(self, prompts_dir: Path = PROMPTS_DIR):
        self.entries: dict[str, dict[str, PromptEntry]] = {}
        for path in sorted(Path(prompts_dir).glob("**/*.yaml")):
            if path.name.startswith("_") or path.name.upper().startswith("TEMPLATE"):
                continue
            with open(path, encoding="utf-8") as f:
                e = PromptEntry.model_validate(yaml.safe_load(f))
            if e.version in self.entries.get(e.id, {}):
                raise ValueError(f"duplicate {e.id} {e.version} in {path}")
            self.entries.setdefault(e.id, {})[e.version] = e

    def ids(self) -> list[str]:
        return sorted(self.entries)

    def versions(self, prompt_id: str) -> list[str]:
        return sorted(self.entries[prompt_id], key=semver_key)

    def get(self, prompt_id: str, version: str = "latest") -> PromptEntry:
        if prompt_id not in self.entries:
            raise KeyError(f"unknown prompt '{prompt_id}'; known: {self.ids()}")
        if version == "latest":
            version = self.versions(prompt_id)[-1]
        return self.entries[prompt_id][version]

    def token_report(self) -> list[dict]:
        rows = []
        for pid in self.ids():
            for v in self.versions(pid):
                e = self.entries[pid][v]
                rows.append({"prompt_id": pid, "version": v, "task_type": e.task_type,
                             "authored_tokens": e.authored_tokens(), "few_shots": len(e.few_shots)})
        return rows
