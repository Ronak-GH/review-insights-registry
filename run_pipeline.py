"""Run the full 4-prompt flow on a file of reviews (one JSON object per line, ReviewInput format).

    python run_pipeline.py data/sample_reviews.jsonl --model qwen --period "Week 48 2026" --scope "Store 101"

P1 extract -> P2 classify -> P3 escalate (per review), then P4 summarises the batch.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from llm.client import LLMClient, load_models_config  # noqa: E402
from pipeline.runner import run_prompt  # noqa: E402
from registry.registry import PromptRegistry  # noqa: E402


def run(reviews: list[dict], model: str, period: str, scope: str, client=None, reg=None) -> dict:
    reg = reg or PromptRegistry()
    client = client or LLMClient()
    digests, trace = [], []
    for rv in reviews:
        p1 = run_prompt(reg.get("review_extractor"), client, model, rv)
        if not p1.valid_final:
            trace.append({"review_id": rv["review_id"], "failed_at": "review_extractor", "errors": p1.errors})
            continue
        p2 = run_prompt(reg.get("sentiment_classifier"), client, model,
                        {**{k: rv.get(k) for k in ("review_id", "text", "star_rating")}, "mentions": p1.output["mentions"]})
        if not p2.valid_final:
            trace.append({"review_id": rv["review_id"], "failed_at": "sentiment_classifier", "errors": p2.errors})
            continue
        p3 = run_prompt(reg.get("escalation_validator"), client, model,
                        {**{k: rv.get(k) for k in ("review_id", "text", "star_rating")},
                         "about_our_business": p1.output["about_our_business"], "classification": p2.output})
        if not p3.valid_final:
            trace.append({"review_id": rv["review_id"], "failed_at": "escalation_validator", "errors": p3.errors})
            continue
        digests.append({"review_id": rv["review_id"], "overall_sentiment": p2.output["overall_sentiment"],
                        "primary_category": p2.output["primary_category"], "escalate": p3.output["escalate"],
                        "level": p3.output["level"], "snippet": rv["text"][:300]})
        trace.append({"review_id": rv["review_id"], "extraction": p1.output, "classification": p2.output,
                      "escalation": p3.output})
    summary = None
    if len(digests) >= 2:
        p4 = run_prompt(reg.get("insight_summarizer"), client, model, {"period": period, "scope": scope, "reviews": digests})
        summary = p4.output if p4.valid_final else {"failed": p4.errors}
    return {"per_review": trace, "summary": summary}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("reviews_file")
    ap.add_argument("--model", default="qwen")
    ap.add_argument("--period", default="this week")
    ap.add_argument("--scope", default="all stores")
    ap.add_argument("--models-config", default=str(ROOT / "config" / "models.yaml"))
    a = ap.parse_args()
    with open(a.reviews_file, encoding="utf-8") as f:
        reviews = [json.loads(l) for l in f if l.strip()]
    client = LLMClient(load_models_config(a.models_config))
    print(json.dumps(run(reviews, a.model, a.period, a.scope, client=client), indent=2, ensure_ascii=False))
