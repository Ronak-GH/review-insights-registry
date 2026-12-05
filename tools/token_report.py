"""Count the tokens you wrote in each prompt (system + template + few-shots). Brief: >= 4 prompts,
each >= 500 tokens, >= 4,000 in total.

    python tools/token_report.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from registry.registry import PromptRegistry  # noqa: E402

if __name__ == "__main__":
    reg = PromptRegistry()
    rows = reg.token_report()
    latest = {pid: reg.get(pid).version for pid in reg.ids()}
    print(f"{'prompt':24s} {'version':8s} {'tokens':>7s} {'shots':>5s}")
    for r in rows:
        flag = "" if r["authored_tokens"] >= 500 else "  <-- under 500"
        print(f"{r['prompt_id']:24s} {r['version']:8s} {r['authored_tokens']:7d} {r['few_shots']:5d}{flag}")
    total = sum(r["authored_tokens"] for r in rows if r["version"] == latest[r["prompt_id"]])
    print(f"\nPrompts: {len(latest)} | total tokens (latest versions): {total} "
          f"-> {'OK' if total >= 4000 and len(latest) >= 4 else 'needs >= 4 prompts and >= 4,000 tokens'}")
