"""Offline tests of the harness with toy fixtures (no API key). Run:  python -m pytest -q  (or python tests/test_end_to_end.py)"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["PARTB_RULES"] = str(HERE / "fixtures" / "rules_test.yaml")
os.environ["PARTB_PROMPTS"] = str(HERE / "fixtures" / "prompts")
sys.path.insert(0, str(HERE.parent))

from llm.client import MockClient  # noqa: E402
from pipeline.runner import extract_json, run_prompt  # noqa: E402
from registry.registry import PromptRegistry  # noqa: E402

GOLD = HERE / "fixtures" / "golden_test.jsonl"
CASES = [json.loads(l) for l in open(GOLD)]


def test_registry_versions():
    reg = PromptRegistry()
    assert reg.versions("sentiment_classifier") == ["1.0.0", "1.1.0"]
    assert reg.get("sentiment_classifier").version == "1.1.0"
    msgs = reg.get("review_extractor").render(CASES[0]["input"], "qwen")
    assert "hygiene_safety" in msgs[-1]["content"] and '"review_id"' in msgs[-1]["content"]
    assert reg.get("review_extractor").params("gpt_oss")["reasoning_effort"] == "low"


def test_golden_fixture_valid():
    from tools.check_golden import check
    assert check(GOLD) is False   # only 7 cases: must complain about < 20, but no schema problems
    reg = PromptRegistry()
    for c in CASES:
        e = reg.get(c["prompt_id"])
        inp = e.input_model.model_validate(c["input"]).model_dump(mode="json")
        e.output_model.model_validate(c["expected"], context={"input": inp})


def test_repair_path_and_rule_violation():
    reg = PromptRegistry()
    c = next(x for x in CASES if x["case_id"] == "V1")
    mock = MockClient(bad_first=True); mock.expected = c["expected"]
    r = run_prompt(reg.get("escalation_validator"), mock, "qwen", c["input"])
    assert not r.valid_first_pass and r.valid_final and r.repairs == 1
    bad = dict(c["expected"], level="P3")           # R2 needs P2 or more urgent -> business-rule violation
    mock = MockClient(); mock.expected = bad
    r = run_prompt(reg.get("escalation_validator"), mock, "qwen", c["input"])
    assert not r.valid_final and r.rule_violations >= 1, r.errors


def test_evidence_must_be_quoted():
    reg = PromptRegistry()
    c = CASES[0]
    mock = MockClient(); mock.expected = {**c["expected"], "mentions": [{"aspect": "delivery", "evidence": "it came very late"}]}
    r = run_prompt(reg.get("review_extractor"), mock, "qwen", c["input"], max_repairs=0)
    assert not r.valid_final and "word-for-word" in r.errors[0]


def test_extract_json():
    assert extract_json('Sure!\n```json\n{"a": "x \\" }", "b": {"c": 1}}\n```') == {"a": 'x " }', "b": {"c": 1}}


def test_evaluate_mock_and_compare(tmp_path=None):
    import evaluate
    out = evaluate.main(["--golden", str(GOLD), "--mock", "--run-name", "test_mock"])
    summary = (out / "summary.csv").read_text()
    assert "schema_valid_first_pass" in summary and "1.0" in summary
    out2 = evaluate.main(["--golden", str(GOLD), "--mock", "--run-name", "test_compare",
                          "--compare", "sentiment_classifier=1.0.0,1.1.0", "--models", "qwen,gpt_oss"])
    rows = [json.loads(l) for l in open(out2 / "per_case.jsonl")]
    assert {r["version"] for r in rows} == {"1.0.0", "1.1.0"}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
