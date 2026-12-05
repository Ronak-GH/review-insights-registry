"""Task metrics: exact match, set F1, accuracy, macro-F1, ROUGE-L, latency percentiles."""
from collections import defaultdict


def get_path(obj, path: str):
    """'mentions.aspect' -> list of aspect values from a list of dicts; 'level' -> scalar."""
    cur = [obj]
    for key in path.split("."):
        nxt = []
        for c in cur:
            if isinstance(c, list):
                nxt += [x.get(key) for x in c if isinstance(x, dict)]
            elif isinstance(c, dict):
                nxt.append(c.get(key))
        cur = nxt
    flat = []
    for c in cur:
        flat += c if isinstance(c, list) else [c]
    return flat if ("." in path or isinstance((obj or {}).get(path), list)) else (flat[0] if flat else None)


def norm(v):
    return " ".join(str(v).lower().split()) if v is not None else None


def set_f1(pred, gold) -> float:
    p, g = {norm(x) for x in (pred or []) if x is not None}, {norm(x) for x in (gold or []) if x is not None}
    if not p and not g:
        return 1.0
    if not p or not g:
        return 0.0
    tp = len(p & g)
    if tp == 0:
        return 0.0
    prec, rec = tp / len(p), tp / len(g)
    return 2 * prec * rec / (prec + rec)


def rouge_l(pred: str, ref: str) -> float:
    a, b = (pred or "").lower().split(), (ref or "").lower().split()
    if not a or not b:
        return 0.0
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a)):
        for j in range(len(b)):
            dp[i + 1][j + 1] = dp[i][j] + 1 if a[i] == b[j] else max(dp[i][j + 1], dp[i + 1][j])
    lcs = dp[-1][-1]
    prec, rec = lcs / len(a), lcs / len(b)
    return 0.0 if lcs == 0 else 2 * prec * rec / (prec + rec)


def score_case(spec, pred: dict | None, gold: dict) -> dict:
    """Per-case scores. A missing/invalid output scores 0 on everything."""
    out = {}
    for f in spec.label_fields + spec.exact_fields:
        out[f"em:{f}"] = float(pred is not None and norm(get_path(pred, f)) == norm(get_path(gold, f)))
    for f in spec.set_fields:
        out[f"f1:{f}"] = set_f1(get_path(pred, f), get_path(gold, f)) if pred is not None else 0.0
    if spec.text_field:
        out[f"rougeL:{spec.text_field}"] = rouge_l((pred or {}).get(spec.text_field, ""), gold.get(spec.text_field, ""))
    return out


def macro_f1(preds: list, golds: list) -> float:
    labels = {norm(g) for g in golds} | {norm(p) for p in preds if p is not None}
    f1s = []
    for lab in labels:
        tp = sum(1 for p, g in zip(preds, golds) if norm(p) == lab and norm(g) == lab)
        fp = sum(1 for p, g in zip(preds, golds) if norm(p) == lab and norm(g) != lab)
        fn = sum(1 for p, g in zip(preds, golds) if norm(p) != lab and norm(g) == lab)
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return sum(f1s) / len(f1s) if f1s else 0.0


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    v = sorted(values)
    k = (len(v) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def summarise(rows: list[dict], spec_by_prompt: dict) -> list[dict]:
    """One summary row per (prompt, version, model)."""
    groups = defaultdict(list)
    for r in rows:
        groups[(r["prompt_id"], r["version"], r["model"])].append(r)
    out = []
    for (pid, ver, model), rs in sorted(groups.items()):
        spec = spec_by_prompt[pid]
        n = len(rs)
        row = {"prompt_id": pid, "version": ver, "model": model, "cases": n,
               "schema_valid_first_pass": round(sum(r["valid_first_pass"] for r in rs) / n, 3),
               "schema_valid_after_repair": round(sum(r["valid_final"] for r in rs) / n, 3),
               "repairs": sum(r["repairs"] for r in rs),
               "rule_violations": sum(r["rule_violations"] for r in rs),
               "provider_errors": sum(bool(r["provider_error"]) for r in rs)}
        score_keys = sorted({k for r in rs for k in r["scores"]})
        for k in score_keys:
            row[k] = round(sum(r["scores"].get(k, 0.0) for r in rs) / n, 3)
        for f in spec.label_fields:
            preds = [get_path(r["output"], f) if r["output"] else None for r in rs]
            golds = [get_path(r["expected"], f) for r in rs]
            row[f"macroF1:{f}"] = round(macro_f1(preds, golds), 3)
        lat = [r["latency_s"] for r in rs]
        row.update({"latency_p50_s": round(percentile(lat, 0.5), 2), "latency_p95_s": round(percentile(lat, 0.95), 2),
                    "avg_in_tokens": round(sum(r["in_tokens"] for r in rs) / n), "avg_out_tokens": round(sum(r["out_tokens"] for r in rs) / n),
                    "cost_usd_total": round(sum(r["cost_usd"] for r in rs), 5)})
        out.append(row)
    return out
