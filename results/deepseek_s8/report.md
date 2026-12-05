# Evaluation run deepseek_s8

Models config: /content/drive/MyDrive/partb/review-insights-registry/config/models.yaml | mock: False | cases: 26 | models: deepseek

## escalation_validator

| version | model | em:escalate | em:level | em:team | f1:also_notify | f1:triggered_rules | macroF1:level |
|---|---|---|---|---|---|---|---|
| 1.0.0 | deepseek | 0.75 | 0.625 | 0.625 | 0.75 | 0.625 | 0.617 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | deepseek | 8 | 0.625 | 0.75 | 2 | 23.71 | 40.02 | 3578 | 655 | 0.0 |

## insight_summarizer

| version | model | f1:escalated_review_ids | f1:themes.aspect | rougeL:summary |
|---|---|---|---|---|
| 1.0.0 | deepseek | 0.0 | 0.0 | 0.0 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | deepseek | 2 | 0.0 | 0.0 | 1 | 88.88 | 90.02 | 6320 | 2285 | 0.0 |

## review_extractor

| version | model | em:about_our_business | em:contains_pii | em:needs_guidance | f1:mentions.aspect | f1:pii_types |
|---|---|---|---|---|---|---|
| 1.0.0 | deepseek | 0.75 | 0.75 | 0.375 | 0.583 | 0.75 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | deepseek | 8 | 0.75 | 0.875 | 0 | 19.3 | 38.04 | 2637 | 590 | 0.0 |

## sentiment_classifier

| version | model | em:overall_sentiment | em:primary_category | f1:aspect_sentiments.aspect | macroF1:overall_sentiment | macroF1:primary_category |
|---|---|---|---|---|---|---|
| 1.0.0 | deepseek | 0.875 | 0.75 | 0.75 | 0.955 | 0.5 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | deepseek | 8 | 0.75 | 0.875 | 0 | 19.09 | 31.06 | 2231 | 573 | 0.0 |
