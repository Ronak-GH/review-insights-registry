# Evaluation run 20261204_220202

Models config: C:\Ronak\Bits\Applied Gen AI\review-insights-registry\review-insights-registry\config\models.yaml | mock: False | cases: 26 | models: qwen, gpt_oss

## escalation_validator

| version | model | em:escalate | em:level | em:team | f1:also_notify | f1:triggered_rules | macroF1:level |
|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 1.0.0 | qwen | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 8 | 0.0 | 0.0 | 0 | 0.04 | 0.23 | 0 | 0 | 0.0 |
| 1.0.0 | qwen | 8 | 0.0 | 0.0 | 0 | 0.06 | 0.11 | 0 | 0 | 0.0 |

## insight_summarizer

| version | model | f1:escalated_review_ids | f1:themes.aspect | rougeL:summary |
|---|---|---|---|---|
| 1.0.0 | gpt_oss | 0.0 | 0.0 | 0.0 |
| 1.0.0 | qwen | 0.0 | 0.0 | 0.0 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 2 | 0.0 | 0.0 | 0 | 0.16 | 0.27 | 0 | 0 | 0.0 |
| 1.0.0 | qwen | 2 | 0.0 | 0.0 | 0 | 0.05 | 0.05 | 0 | 0 | 0.0 |

## review_extractor

| version | model | em:about_our_business | em:contains_pii | em:needs_guidance | f1:mentions.aspect | f1:pii_types |
|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 1.0.0 | qwen | 0.125 | 0.125 | 0.125 | 0.083 | 0.125 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 8 | 0.0 | 0.0 | 0 | 0.05 | 0.81 | 269 | 23 | 0.00043 |
| 1.0.0 | qwen | 8 | 0.125 | 0.125 | 0 | 0.06 | 42.45 | 282 | 19 | 0.0024 |

## sentiment_classifier

| version | model | em:overall_sentiment | em:primary_category | f1:aspect_sentiments.aspect | macroF1:overall_sentiment | macroF1:primary_category |
|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 1.0.0 | qwen | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 8 | 0.0 | 0.0 | 0 | 0.05 | 0.07 | 0 | 0 | 0.0 |
| 1.0.0 | qwen | 8 | 0.0 | 0.0 | 0 | 0.05 | 0.38 | 0 | 0 | 0.0 |
