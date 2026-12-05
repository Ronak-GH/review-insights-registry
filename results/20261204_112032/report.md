# Evaluation run 20261204_112032

Models config: C:\Ronak\Bits\Applied Gen AI\review-insights-registry\review-insights-registry\config\models.yaml | mock: False | cases: 83 | models: qwen, gpt_oss

## escalation_validator

| version | model | em:escalate | em:level | em:team | f1:also_notify | f1:triggered_rules | macroF1:level |
|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 0.815 | 0.704 | 0.741 | 0.963 | 0.722 | 0.598 |
| 1.0.0 | qwen | 0.963 | 0.852 | 0.852 | 0.963 | 0.87 | 0.789 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 27 | 1.0 | 1.0 | 0 | 0.78 | 9.03 | 2643 | 149 | 0.01358 |
| 1.0.0 | qwen | 27 | 1.0 | 1.0 | 0 | 22.57 | 23.57 | 2700 | 102 | 0.06938 |

## insight_summarizer

| version | model | f1:escalated_review_ids | f1:themes.aspect | rougeL:summary |
|---|---|---|---|---|
| 1.0.0 | gpt_oss | 1.0 | 1.0 | 0.198 |
| 1.0.0 | qwen | 1.0 | 1.0 | 0.213 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 2 | 0.5 | 1.0 | 0 | 1.86 | 2.65 | 4564 | 1048 | 0.00231 |
| 1.0.0 | qwen | 2 | 0.5 | 1.0 | 0 | 41.28 | 70.18 | 4971 | 1171 | 0.01732 |

## review_extractor

| version | model | em:about_our_business | em:contains_pii | em:needs_guidance | f1:mentions.aspect | f1:pii_types |
|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 0.926 | 0.963 | 0.889 | 0.703 | 0.963 |
| 1.0.0 | qwen | 1.0 | 1.0 | 0.852 | 0.729 | 1.0 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 27 | 0.963 | 0.963 | 0 | 0.69 | 3.72 | 2246 | 191 | 0.01216 |
| 1.0.0 | qwen | 27 | 1.0 | 1.0 | 0 | 18.57 | 19.84 | 2265 | 154 | 0.06555 |

## sentiment_classifier

| version | model | em:overall_sentiment | em:primary_category | f1:aspect_sentiments.aspect | macroF1:overall_sentiment | macroF1:primary_category |
|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 1.0 | 0.963 | 1.0 | 1.0 | 0.955 |
| 1.0.0 | qwen | 1.0 | 0.963 | 1.0 | 1.0 | 0.955 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 27 | 0.963 | 1.0 | 0 | 0.55 | 2.77 | 1952 | 94 | 0.00988 |
| 1.0.0 | qwen | 27 | 1.0 | 1.0 | 0 | 15.47 | 17.27 | 1920 | 85 | 0.05062 |
