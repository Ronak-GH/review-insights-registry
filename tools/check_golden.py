"""Check the golden set before running models.

    python tools/check_golden.py

Every case: known prompt, input valid against the prompt's input schema, expected output valid against
its output schema (including business rules), allowed tags, provenance written. Prints counts per prompt.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pydantic import ValidationError  # noqa: E402

from registry.registry import PromptRegistry  # noqa: E402

ALLOWED_TAGS = {"normal", "edge", "adversarial"}


def check(path: Path = ROOT / "data" / "golden_set.jsonl") -> bool:
    reg = PromptRegistry()
    cases = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    problems, per_prompt, tags = [], Counter(), Counter()
    seen = set()
    for c in cases:
        cid = c.get("case_id", "?")
        if cid in seen:
            problems.append(f"{cid}: duplicate case_id")
        seen.add(cid)
        try:
            e = reg.get(c["prompt_id"])
        except KeyError as err:
            problems.append(f"{cid}: {err}")
            continue
        per_prompt[c["prompt_id"]] += 1
        for t in c.get("tags", []):
            tags[t] += 1
            if t not in ALLOWED_TAGS:
                problems.append(f"{cid}: tag '{t}' not in {sorted(ALLOWED_TAGS)}")
        if len(c.get("provenance", "")) < 15:
            problems.append(f"{cid}: write how the expected answer was decided (provenance)")
        try:
            inp = e.input_model.model_validate(c["input"]).model_dump(mode="json")
        except ValidationError as err:
            problems.append(f"{cid}: input invalid -> {err.errors()[0]['msg']} at {err.errors()[0]['loc']}")
            continue
        try:
            e.output_model.model_validate(c["expected"], context={"input": inp})
        except ValidationError as err:
            problems.append(f"{cid}: expected output invalid -> {err.errors()[0]['msg']}")
    print(f"Cases: {len(cases)} | per prompt: {dict(per_prompt)} | tags: {dict(tags)}")
    hard = tags["edge"] + tags["adversarial"]
    if len(cases) < 20:
        problems.append(f"need at least 20 cases, have {len(cases)}")
    if hard < 4:
        problems.append(f"need at least 4 edge/adversarial cases, have {hard}")
    for pid in reg.ids():
        if per_prompt[pid] == 0:
            problems.append(f"no cases for prompt {pid}")
    print("OK - golden set is valid" if not problems else "Problems:\n- " + "\n- ".join(problems))
    return not problems


if __name__ == "__main__":
    sys.exit(0 if check(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "golden_set.jsonl") else 1)
