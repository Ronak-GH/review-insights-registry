# Evaluation run extractor_compare

Models config: C:\Ronak\Bits\Applied Gen AI\review-insights-registry\review-insights-registry\config\models.yaml | mock: False | cases: 27 | models: qwen, gpt_oss

## review_extractor

| version | model | em:about_our_business | em:contains_pii | em:needs_guidance | f1:mentions.aspect | f1:pii_types |
|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 0.481 | 0.481 | 0.481 | 0.351 | 0.481 |
| 1.0.0 | qwen | 0.481 | 0.481 | 0.481 | 0.351 | 0.481 |
| 1.1.0 | gpt_oss | 0.444 | 0.444 | 0.444 | 0.289 | 0.444 |
| 1.1.0 | qwen | 0.481 | 0.481 | 0.481 | 0.357 | 0.481 |

| version | model | cases | schema_valid_first_pass | schema_valid_after_repair | rule_violations | latency_p50_s | latency_p95_s | avg_in_tokens | avg_out_tokens | cost_usd_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 | gpt_oss | 27 | 0.481 | 0.481 | 0 | 0.05 | 0.79 | 1040 | 91 | 0.00566 |
| 1.0.0 | qwen | 27 | 0.481 | 0.481 | 0 | 0.25 | 18.81 | 1090 | 72 | 0.03138 |
| 1.1.0 | gpt_oss | 27 | 0.444 | 0.444 | 0 | 0.06 | 0.79 | 1004 | 68 | 0.00527 |
| 1.1.0 | qwen | 27 | 0.481 | 0.481 | 0 | 0.06 | 19.9 | 1144 | 72 | 0.03251 |
