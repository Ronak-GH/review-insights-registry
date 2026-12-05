"""One-command evaluation.

    python evaluate.py                                   # all prompts (latest), all 3 models
    python evaluate.py --model qwen --prompts sentiment_classifier --prompt-version sentiment_classifier=1.0.0
    python evaluate.py --compare sentiment_classifier=1.0.0,1.1.0 --models qwen,gpt_oss
    python evaluate.py --model deepseek --sample 6       # balanced sample of 6 cases per prompt
    python evaluate.py --model deepseek --resume <run>   # continue a stopped run
    python evaluate.py --mock                            # offline dry run (no API key needed)
    python evaluate.py --models-config config/models_local.yaml   # all three models in Ollama

Writes results/<run_name>/: run_meta.json, per_case.jsonl, per_case.csv, summary.csv, report.md
"""
import argparse
import csv
import datetime as dt
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from evaluation.metrics import score_case, summarise  # noqa: E402
from llm.client import LLMClient, MockClient, load_models_config  # noqa: E402
from pipeline.runner import run_prompt  # noqa: E402
from registry.registry import PromptRegistry  # noqa: E402


def balanced_sample(cases: list[dict], n: int) -> list[dict]:
    """Per prompt: about half edge/adversarial cases, the rest normal cases spread evenly over the list."""
    out = []
    for pid in dict.fromkeys(c["prompt_id"] for c in cases):
        pc = [c for c in cases if c["prompt_id"] == pid]
        hard = [c for c in pc if set(c.get("tags", [])) & {"edge", "adversarial"}]
        normal = [c for c in pc if c not in hard]
        hard = hard[:max(1, (n + 1) // 2)] if normal else hard[:n]     # about half tricky, half normal
        k = min(len(normal), n - len(hard))
        pick = [normal[round(i * (len(normal) - 1) / max(1, k - 1))] for i in range(k)] if k > 0 else []
        chosen = {id(c) for c in hard + pick}
        out += [c for c in pc if id(c) in chosen]
    return out


def load_golden(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write_csv(path: Path, rows: list[dict]):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def md_table(rows: list[dict], cols: list[str]) -> str:
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(r.get(c, "")) for c in cols) + " |" for r in rows]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--golden", default=str(ROOT / "data" / "golden_set.jsonl"))
    ap.add_argument("--models", "--model", dest="models", default="all",
                    help="comma list of model aliases from the models config (qwen, deepseek, gpt_oss), or 'all'")
    ap.add_argument("--prompts", default="all", help="comma list of prompt ids, or 'all'")
    ap.add_argument("--compare", default="", help="prompt_id=v1,v2 : run several versions of one prompt")
    ap.add_argument("--prompt-version", default="", help="pin versions, e.g. sentiment_classifier=1.0.0 (comma-separate several)")
    ap.add_argument("--run-name", default="")
    ap.add_argument("--mock", action="store_true", help="offline: a fake 'perfect' model, to test the harness")
    ap.add_argument("--max-repairs", type=int, default=1)
    ap.add_argument("--max-cases-per-prompt", type=int, default=0, help=argparse.SUPPRESS)
    ap.add_argument("--sample", type=int, default=0,
                    help="balanced sample of N cases per prompt: about half edge/adversarial, half normal cases spread evenly")
    ap.add_argument("--resume", default="", help="run name to continue: cases already in its per_case.jsonl are skipped")
    ap.add_argument("--models-config", default=str(ROOT / "config" / "models.yaml"),
                    help="config/models.yaml (Groq + Ollama) or config/models_local.yaml (all Ollama)")
    args = ap.parse_args(argv)

    cfg = load_models_config(args.models_config)
    models = list(cfg["models"]) if args.models == "all" else args.models.split(",")
    reg = PromptRegistry()
    golden = load_golden(Path(args.golden))
    prompt_ids = reg.ids() if args.prompts == "all" else args.prompts.split(",")
    versions = {pid: ["latest"] for pid in prompt_ids}
    for pin in filter(None, args.prompt_version.split(",")):
        pid, v = pin.split("=")
        versions[pid] = [v]
    if args.compare:
        pid, vs = args.compare.split("=")
        versions = {pid: vs.split(",")}
        prompt_ids = [pid]

    client = MockClient(cfg) if args.mock else LLMClient(cfg)
    run_name = args.resume or args.run_name or dt.datetime.now().strftime("%Y%m%d_%H%M%S") + ("_mock" if args.mock else "")
    out_dir = ROOT / "results" / run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    live = out_dir / "per_case.jsonl"
    rows = []
    if args.resume and live.exists():
        rows = [json.loads(l) for l in open(live, encoding="utf-8") if l.strip()]
        print(f"Resuming {run_name}: {len(rows)} results already saved")
    elif live.exists():
        live.unlink()
    done = {(r["case_id"], r["version"], r["model"]) for r in rows}
    cases = [c for c in golden if c["prompt_id"] in prompt_ids]
    n_sample = args.sample or args.max_cases_per_prompt
    if n_sample:
        cases = balanced_sample(cases, n_sample)
    total = len(cases) * len(models) * sum(len(versions[p]) for p in prompt_ids) // max(1, len(prompt_ids))
    print(f"Cases: {len(cases)} | models: {models} | prompts: {prompt_ids} | ~{total} calls")
    for case in cases:
        for ver in versions[case["prompt_id"]]:
            entry = reg.get(case["prompt_id"], ver)
            for model in models:
                if (case["case_id"], entry.version, model) in done:
                    continue
                if args.mock:
                    client.expected = case["expected"]
                res = run_prompt(entry, client, model, case["input"], max_repairs=args.max_repairs)
                row = res.to_dict()
                row.update(case_id=case["case_id"], tags=",".join(case.get("tags", [])), expected=case["expected"],
                           scores=score_case(entry.eval, res.output, case["expected"]))
                rows.append(row)
                with open(live, "a", encoding="utf-8") as f:       # saved after every case: safe to stop and --resume
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
                status = "ok" if res.valid_final else ("repaired" if res.repairs and res.valid_final else "INVALID")
                print(f"  {case['case_id']:8s} {entry.id}@{entry.version} {model:9s} {status:8s} "
                      f"{res.latency_s:5.1f}s {' | '.join(res.errors[:1])[:90]}")

    spec_by_prompt = {pid: reg.get(pid).eval for pid in prompt_ids}
    summary = summarise(rows, spec_by_prompt)

    meta = {"run_name": run_name, "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
            "providers": "mock" if args.mock else cfg["providers"], "models_config": cfg["_path"],
            "models": {m: cfg["models"][m] for m in models}, "golden_file": args.golden, "cases": len(cases),
            "prompt_versions": {pid: [reg.get(pid, v).version for v in versions[pid]] for pid in prompt_ids},
            "python": platform.python_version(), "max_repairs": args.max_repairs,
            "sample_per_prompt": n_sample, "resumed": bool(args.resume), "command": " ".join(sys.argv)}
    (out_dir / "run_meta.json").write_text(json.dumps(meta, indent=2))
    flat = [{**{k: v for k, v in r.items() if k not in ("output", "expected", "scores", "errors", "raw_text")},
             **r["scores"], "errors": " || ".join(r["errors"])[:500], "output": json.dumps(r["output"])[:500]} for r in rows]
    write_csv(out_dir / "per_case.csv", flat)
    write_csv(out_dir / "summary.csv", summary)

    base_cols = ["prompt_id", "version", "model", "cases", "schema_valid_first_pass", "schema_valid_after_repair",
                 "rule_violations", "latency_p50_s", "latency_p95_s", "avg_in_tokens", "avg_out_tokens", "cost_usd_total"]
    report = [f"# Evaluation run {run_name}", "", f"Models config: {cfg['_path']} | mock: {args.mock} | cases: {len(cases)} | models: {', '.join(models)}", ""]
    for pid in prompt_ids:
        srows = [s for s in summary if s["prompt_id"] == pid]
        metric_cols = sorted({k for s in srows for k in s if ":" in k})
        report += [f"## {pid}", "", md_table(srows, ["version", "model"] + metric_cols), "", md_table(srows, base_cols[1:]), ""]
    (out_dir / "report.md").write_text("\n".join(report))
    print(f"\nSaved to {out_dir}")
    print("\n".join(report))
    return out_dir


if __name__ == "__main__":
    main()
