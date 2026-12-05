"""Run one prompt on one input with one model: render -> call -> parse -> validate -> (repair once)."""
import json
import re
from dataclasses import asdict, dataclass, field

from pydantic import ValidationError

from schemas.common import RULE_PREFIX

FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.I)


@dataclass
class RunResult:
    prompt_id: str
    version: str
    model: str
    output: dict | None = None
    valid_first_pass: bool = False
    valid_final: bool = False
    repairs: int = 0
    errors: list[str] = field(default_factory=list)
    rule_violations: int = 0
    in_tokens: int = 0
    out_tokens: int = 0
    latency_s: float = 0.0
    cost_usd: float = 0.0
    raw_text: str = ""
    provider_error: str = ""

    def to_dict(self):
        return asdict(self)


def extract_json(text: str) -> dict:
    """Take the first JSON object out of a model reply (handles code fences and chatter)."""
    t = FENCE_RE.sub("", text.strip())
    start = t.find("{")
    if start < 0:
        raise ValueError("no JSON object in the reply")
    depth, in_str, esc = 0, False, False
    for i, ch in enumerate(t[start:], start):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(t[start:i + 1])
    raise ValueError("JSON object is not closed")


def validate(text: str, out_model, context: dict):
    """Returns (parsed_dict, error_messages, rule_violation_count)."""
    try:
        obj = out_model.model_validate(extract_json(text), context=context)
        return obj.model_dump(mode="json"), [], 0
    except ValidationError as e:
        msgs = [f"{'.'.join(str(x) for x in err['loc']) or 'output'}: {err['msg']}" for err in e.errors()]
        return None, msgs, sum(RULE_PREFIX in m for m in msgs)
    except (ValueError, json.JSONDecodeError) as e:
        return None, [f"parse: {e}"], 0


def run_prompt(entry, client, model: str, input_data: dict, max_repairs: int = 1) -> RunResult:
    res = RunResult(entry.id, entry.version, model)
    inp = entry.input_model.model_validate(input_data).model_dump(mode="json")
    context = {"input": inp}
    messages = entry.render(inp, model)
    params = entry.params(model)
    for attempt in range(max_repairs + 1):
        r = client.chat(model, messages, params)
        res.in_tokens += r.in_tokens
        res.out_tokens += r.out_tokens
        res.latency_s += r.latency_s
        res.cost_usd += r.cost_usd
        res.raw_text = r.text
        if r.error:
            res.provider_error = r.error
            res.errors = [f"provider: {r.error}"]
            break
        parsed, errs, n_rules = validate(r.text, entry.output_model, context)
        if attempt == 0:
            res.valid_first_pass = parsed is not None
        res.errors, res.rule_violations = errs, n_rules
        if parsed is not None:
            res.output, res.valid_final = parsed, True
            break
        if attempt < max_repairs:
            res.repairs += 1
            messages = messages + [
                {"role": "assistant", "content": r.text},
                {"role": "user", "content": "Your reply did not pass validation:\n- " + "\n- ".join(errs[:8]) +
                 "\nReturn ONLY the corrected JSON object, matching the schema exactly."}]
    return res
