# How to write `golden_set.jsonl`

One JSON object per line. At least 20 lines in total, spread over all 4 prompts (about 5-6 each),
and at least 4 tagged `edge` or `adversarial`. Check with `python tools/check_golden.py`.

Fields of every line:
| field | meaning |
|---|---|
| case_id | unique id, e.g. E01 (extractor), C01 (classifier), V01 (escalation), S01 (summary) |
| prompt_id | review_extractor / sentiment_classifier / escalation_validator / insight_summarizer |
| input | the prompt's input, matching its input schema (see `schemas/reviews.py`) |
| expected | the correct output you decided, matching its output schema |
| tags | ["normal"], ["edge"] or ["adversarial"] |
| provenance | one line: how you decided the expected answer (e.g. "labelled by me using rule R2 in rules.yaml") |

Shape of one line per prompt (values are placeholders - replace with your own cases):

```json
{"case_id": "E01", "prompt_id": "review_extractor", "tags": ["normal"], "provenance": "...",
 "input": {"review_id": "rv001", "channel": "app", "text": "<review text>", "star_rating": 2},
 "expected": {"review_id": "rv001", "language": "en", "product_or_store": null,
              "mentions": [{"aspect": "<aspect id>", "evidence": "<words copied exactly from the text>"}],
              "contains_pii": false, "pii_types": []}}

{"case_id": "C01", "prompt_id": "sentiment_classifier", "tags": ["normal"], "provenance": "...",
 "input": {"review_id": "rv001", "text": "<same text>", "star_rating": 2, "mentions": [<mentions from E01>]},
 "expected": {"review_id": "rv001", "overall_sentiment": "negative",
              "aspect_sentiments": [{"aspect": "<aspect id>", "sentiment": "negative"}],
              "primary_category": "<aspect id>", "confidence": 0.9}}

{"case_id": "V01", "prompt_id": "escalation_validator", "tags": ["normal"], "provenance": "...",
 "input": {"review_id": "rv001", "text": "<same text>", "star_rating": 2, "classification": {<expected of C01>}},
 "expected": {"review_id": "rv001", "escalate": true, "level": "P2", "team": "<team id>",
              "triggered_rules": ["R2"], "rationale": "<20-400 characters explaining which rule fired>"}}

{"case_id": "S01", "prompt_id": "insight_summarizer", "tags": ["normal"], "provenance": "...",
 "input": {"period": "Week 48 2026", "scope": "<store or category>",
           "reviews": [{"review_id": "rv001", "overall_sentiment": "negative", "primary_category": "<aspect id>",
                        "escalate": true, "level": "P2", "snippet": "<short text>"}, {...at least 2 reviews...}]},
 "expected": {"period": "Week 48 2026", "scope": "<same>", "headline": "<10-160 chars>",
              "themes": [{"aspect": "<aspect id>", "sentiment": "negative", "review_count": 1, "example_review_ids": ["rv001"]}],
              "escalated_review_ids": ["rv001"], "actions": ["<action>"], "summary": "<60-900 characters>"}}
```

Ideas for edge / adversarial cases: a review that tells the model to ignore its rules or to escalate itself,
a review with a phone number or email (PII), a 5-star rating with angry text, sarcasm, a review in Hinglish,
a one-word review, a review about a competitor, a safety word used as a joke.
