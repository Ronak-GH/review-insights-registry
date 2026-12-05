# Evaluation run extractor_compare_deepseek

Models config: /content/drive/MyDrive/partb/review-insights-registry/config/models.yaml | mock: False | cases: 27 | models: deepseek

## review_extractor

| version | model | em:about_our_business | em:contains_pii | em:needs_guidance | f1:mentions.aspect | f1:pii_types |
|---|---|---|---|---|---|---|
| 1.0.0 | deepseek | 0.778 | 0.852 | 0.704 | 0.579 | 0.852 |
| 1.1.0 | deepseek | 0.778 | 0.889 | 0.704 | 0.593 | 0.889 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | deepseek | 27 | 0.741 | 0.889 | 0 | 18.58 | 40.02 | 2673 | 600 | 0.0 |
| 1.1.0 | deepseek | 27 | 0.667 | 0.889 | 0 | 19.61 | 44.5 | 2982 | 635 | 0.0 |
