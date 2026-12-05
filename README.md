# Customer Review Insights - Versioned Prompt Registry (D5 Part B)

A 4-step LLM pipeline that turns raw customer reviews into structured, rule-checked insights,
built around a versioned prompt registry, Pydantic v2 schemas and a one-command evaluation
on three open-weight models (Qwen, DeepSeek, gpt-oss-20b), all run free of charge:
gpt-oss-20b and Qwen on the Groq free tier, DeepSeek-R1-Distill-7B locally in Ollama
(or all three in Ollama with `config/models_local.yaml`).

```
review text --P1 review_extractor--> aspects + evidence + PII flag
            --P2 sentiment_classifier--> aspect / overall sentiment + primary category
            --P3 escalation_validator--> escalate? level, team, rules fired   (business rules: config/rules.yaml)
batch of reviews --P4 insight_summarizer--> weekly summary for managers
```

## Setup (Windows, PowerShell)
```powershell
cd review-insights-registry
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # then open .env and paste your free Groq key (console.groq.com/keys)
# install Ollama from https://ollama.com, then:
ollama pull deepseek-r1:7b
python tools/smoke_test.py    # checks the key and that all 3 models answer
```
(macOS/Linux: `source .venv/bin/activate`, `cp .env.example .env`.)

## Run
| What | Command |
|---|---|
| Offline self-test (no key needed) | `python tests/test_end_to_end.py` |
| Build the golden set from your labels | `python tools/build_golden.py` (reads `data/labels_to_fill.csv` + `data/summary_labels.yaml`) |
| Check the golden set | `python tools/check_golden.py` |
| Token count of the prompts | `python tools/token_report.py` |
| **Full evaluation, 3 models (the one command)** | `python evaluate.py` |
| Compare two versions of one prompt | `python evaluate.py --compare sentiment_classifier=1.0.0,1.1.0` |
| Run the whole pipeline on sample reviews | `python run_pipeline.py data/sample_reviews.jsonl --model qwen` |

Each evaluation writes `results/<timestamp>/`: `run_meta.json` (provider, model ids, versions, command),
`per_case.jsonl` / `per_case.csv` (every case x model: output, errors, repairs, tokens, latency, cost),
`summary.csv` and `report.md` (one table per prompt).

## Results in this repository
| Run folder (`results/`) | Command | What it is |
|---|---|---|
| `20261204_112032` | `python evaluate.py --models qwen,gpt_oss` | full golden set (83 cases), Qwen + gpt-oss on Groq |
| `deepseek_s8` | `python evaluate.py --model deepseek --sample 8 --run-name deepseek_s8` | DeepSeek-R1 7B (Ollama, Colab T4), balanced sample of 8 cases per prompt |
| `extractor_compare_deepseek` | `python evaluate.py --compare review_extractor=1.0.0,1.1.0 --model deepseek --run-name extractor_compare_deepseek` | version comparison, all 27 extractor cases |
| `extractor_compare` | `python evaluate.py --compare review_extractor=1.0.0,1.1.0 --model qwen,gpt_oss --run-name extractor_compare` | same comparison on Groq, partial (stopped by the free tier's daily token limit) |

The report is `report.pdf`; the data handling statement is `data/DATA_STATEMENT.md`.

## Repository layout
| Path | What it is | Written by |
|---|---|---|
| `config/rules.yaml` | taxonomy, teams, escalation rules, summary rules | **student** |
| `prompts/<id>/<version>.yaml` | prompt registry entries (metadata, template, few-shots, model variants, changelog) | **student** (text), scaffold by AI |
| `data/golden_set.jsonl` | 83 cases (27 reviews x 3 prompts + 2 weekly summaries), 19 edge/adversarial | **student** (labels) |
| `data/DATA_STATEMENT.md` | sources, anonymisation, PII handling, how labels were made | **student** |
| `schemas/reviews.py` | Pydantic v2 input/output models, enums, nested models, constraints, business-rule validator | AI-assisted |
| `registry/registry.py` | load, validate, version (semver), render (Jinja2), model variants, token counts | AI-assisted |
| `llm/client.py` | client for Groq / Ollama (OpenAI-compatible), rate-limit retries, think-tag stripping, cost estimate; mock client for tests | AI-assisted |
| `pipeline/runner.py` | render -> call -> parse -> validate -> one repair attempt (first-pass vs repaired tracked separately) | AI-assisted |
| `evaluation/metrics.py`, `evaluate.py` | exact match, set F1, accuracy, macro-F1, ROUGE-L, rule violations, p50/p95, tokens, cost | AI-assisted |

## Metrics per prompt
| Prompt | Task type | Metrics |
|---|---|---|
| review_extractor | extraction | set F1 on aspects and PII types, exact match on PII flag and product/store |
| sentiment_classifier | classification | accuracy + macro-F1 on overall sentiment and primary category, set F1 on aspects |
| escalation_validator | validation | accuracy + macro-F1 on level, exact match on escalate/team, set F1 on rules fired, **rule-violation count** |
| insight_summarizer | generation | ROUGE-L on the summary, set F1 on themes and escalated ids |

For every prompt and model: schema validity first pass and after one repair, latency p50/p95,
input/output tokens and estimated cost (prices in `config/models.yaml`).

## Reproducibility
Temperature 0, seed 42, pinned prompt versions, model ids and provider recorded in `run_meta.json`.
Hosted models can still change behind the same id; the date of each run is recorded.

## Data handling
No real customer data is stored here. Reviews in `data/` are anonymised or written to follow the same
structure and rules as real reviews. The extractor flags personal data (PII) and the summary never repeats it.

## Declaration of AI use
The code scaffolding (registry, schemas structure, client, runner, evaluation harness, tests) was written
with help from an AI assistant (Claude). The business rules, prompt text, few-shot examples, golden set and
the analysis in the report are my own work.
