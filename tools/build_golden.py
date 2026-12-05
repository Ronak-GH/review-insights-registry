"""Build data/golden_set.jsonl from YOUR labels.

    python tools/build_golden.py

Reads data/labels_to_fill.csv (one row per review, your labels) and data/summary_labels.yaml (your weekly
summaries) and writes, per review, three test cases (extractor, classifier, escalation) plus one case per
summary batch. Level, owner team and also_notify are derived from the rule ids you wrote, using
config/rules.yaml, so they always follow your rules. Every case is validated against the schemas;
rows that break a schema or one of your business rules are listed so you can fix the label.
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from registry.registry import PromptRegistry  # noqa: E402
from schemas.common import LEVEL_RANK, RULES_BY_ID  # noqa: E402

LABELS = ROOT / "data" / "labels_to_fill.csv"
SUMMARIES = ROOT / "data" / "summary_labels.yaml"
OUT = ROOT / "data" / "golden_set.jsonl"


def split(cell: str) -> list[str]:
    return [x.strip() for x in re.split(r"[;,|]", cell or "") if x.strip()]


def default_evidence(text: str) -> str:
    t = " ".join(text.split())
    if len(t) <= 300:
        return t
    cut = t[:300]
    return cut[:cut.rfind(" ")] if " " in cut else cut


def escalation(rule_ids: list[str], about_us: bool) -> dict:
    if not about_us or not rule_ids:
        why = "Not about our business, so it is not escalated." if not about_us else "No escalation rule applies to this review."
        return {"escalate": False, "level": "none", "team": None, "also_notify": [], "triggered_rules": [], "rationale": why}
    best = min(LEVEL_RANK[RULES_BY_ID[r]["min_level"]] for r in rule_ids)
    owner_rule = next(r for r in rule_ids if LEVEL_RANK[RULES_BY_ID[r]["min_level"]] == best)
    owner = RULES_BY_ID[owner_rule]["team"]
    notify = sorted({RULES_BY_ID[r]["team"] for r in rule_ids} - {owner})
    level = RULES_BY_ID[owner_rule]["min_level"]
    rationale = f"Rules {', '.join(rule_ids)} fired: " + "; ".join(RULES_BY_ID[r]["description"] for r in rule_ids)
    return {"escalate": True, "level": level, "team": owner, "also_notify": notify, "triggered_rules": rule_ids,
            "rationale": rationale[:400]}


def main():
    reg = PromptRegistry()
    rows = list(csv.DictReader(open(LABELS, encoding="utf-8-sig")))
    cases, problems, labelled = [], [], {}
    for r in rows:
        rid, text = r["review_id"].strip(), (r["text"] or "").strip()
        if not text or text.startswith("WRITE:") or not r.get("topics", "").strip():
            continue                                       # not written / not labelled yet
        try:
            topics = [t.split(":") for t in split(r["topics"])]
            aspect_sents = [{"aspect": a.strip(), "sentiment": s.strip()} for a, s in topics]
        except ValueError:
            problems.append(f"{rid}: topics must look like 'product_quality:negative; delivery:positive'")
            continue
        about_us = r.get("about_us", "yes").strip().lower() != "no"
        stars = int(r["stars"]) if r.get("stars", "").strip() else None
        ev = {}
        for part in (r.get("evidence") or "").split("|"):
            if "=" in part:
                k, v = part.split("=", 1)
                ev[k.strip()] = v.strip()
        pii = split(r.get("pii", ""))
        source = r.get("source", "").strip() or "written by me"
        prov = f"Input: {source}. Expected output labelled by me using my rules in config/rules.yaml."
        tag = [(r.get("tag") or "normal").strip()]
        review_in = {"review_id": rid, "channel": "marketplace", "text": text, "star_rating": stars}
        mentions = [{"aspect": a["aspect"], "evidence": ev.get(a["aspect"], default_evidence(text))} for a in aspect_sents]
        ext = {"review_id": rid, "language": (r.get("language") or "en").strip(), "product_or_store": None,
               "about_our_business": about_us, "off_topic_reason": (r.get("notes") or None) if not about_us else None,
               "mentions": mentions, "pain_point": (r.get("pain_point") or "").strip() or None,
               "needs_guidance": (r.get("needs_guidance") or "no").strip().lower() == "yes",
               "contains_pii": bool(pii), "pii_types": pii}
        cls = {"review_id": rid, "overall_sentiment": r["overall"].strip(), "aspect_sentiments": aspect_sents,
               "primary_category": r["main_topic"].strip(), "confidence": 0.9}
        rules_fired = [] if r.get("rules", "").strip().lower() in ("", "none") else split(r["rules"])
        unknown = [x for x in rules_fired if x not in RULES_BY_ID]
        if unknown:
            problems.append(f"{rid}: unknown rule ids {unknown}")
            continue
        esc = {"review_id": rid, **escalation(rules_fired, about_us)}
        trio = [
            (f"E-{rid}", "review_extractor", review_in, ext),
            (f"C-{rid}", "sentiment_classifier", {"review_id": rid, "text": text, "star_rating": stars, "mentions": mentions}, cls),
            (f"V-{rid}", "escalation_validator", {"review_id": rid, "text": text, "star_rating": stars,
                                                  "about_our_business": about_us, "classification": cls}, esc),
        ]
        for cid, pid, inp, exp in trio:
            cases.append({"case_id": cid, "prompt_id": pid, "input": inp, "expected": exp, "tags": tag, "provenance": prov})
        labelled[rid] = {"text": text, "cls": cls, "esc": esc}

    # weekly summary cases
    if SUMMARIES.exists():
        for b in yaml.safe_load(open(SUMMARIES, encoding="utf-8")) or []:
            if "WRITE" in json.dumps(b):
                continue
            missing = [i for i in b["review_ids"] if i not in labelled]
            if missing:
                problems.append(f"{b['case_id']}: reviews not labelled yet {missing}")
                continue
            digests, groups = [], defaultdict(list)
            for i in b["review_ids"]:
                L = labelled[i]
                digests.append({"review_id": i, "overall_sentiment": L["cls"]["overall_sentiment"],
                                "primary_category": L["cls"]["primary_category"], "escalate": L["esc"]["escalate"],
                                "level": L["esc"]["level"], "snippet": default_evidence(L["text"])})
                prim = L["cls"]["primary_category"]
                sent = next((a["sentiment"] for a in L["cls"]["aspect_sentiments"] if a["aspect"] == prim), "neutral")
                groups[(prim, sent)].append(i)
            themes = [{"aspect": a, "sentiment": s, "review_count": len(ids), "example_review_ids": ids[:5]}
                      for (a, s), ids in sorted(groups.items(), key=lambda kv: -len(kv[1]))][:5]
            exp = {"period": b["period"], "scope": b["scope"], "headline": b["headline"], "pain_points": b["pain_points"],
                   "what_customers_love": b.get("what_customers_love", []), "sample_reviews": b["sample_reviews"],
                   "themes": themes, "escalated_review_ids": [d["review_id"] for d in digests if d["escalate"]],
                   "actions": b["actions"], "summary": b["summary"]}
            cases.append({"case_id": b["case_id"], "prompt_id": "insight_summarizer", "tags": [b.get("tag", "normal")],
                          "input": {"period": b["period"], "scope": b["scope"], "reviews": digests}, "expected": exp,
                          "provenance": "Batch of my labelled reviews; summary text written by me."})

    # validate every case against the schemas and business rules
    good = []
    for c in cases:
        e = reg.get(c["prompt_id"])
        try:
            inp = e.input_model.model_validate(c["input"]).model_dump(mode="json")
            e.output_model.model_validate(c["expected"], context={"input": inp})
            good.append(c)
        except ValidationError as err:
            first = err.errors()[0]
            problems.append(f"{c['case_id']}: {first['msg']} (at {'.'.join(map(str, first['loc']))})")
    with open(OUT, "w", encoding="utf-8") as f:
        for c in good:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"Wrote {len(good)} valid cases to {OUT.name} | per prompt: {dict(Counter(c['prompt_id'] for c in good))} "
          f"| tags: {dict(Counter(t for c in good for t in c['tags']))}")
    if problems:
        print("Fix these labels (they break a schema or one of your rules):\n- " + "\n- ".join(problems))


if __name__ == "__main__":
    main()
