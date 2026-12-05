"""Check that the API key works and each model in config/models.yaml answers (free: Groq free tier + local Ollama).

    python tools/smoke_test.py                              # Groq + Ollama
    python tools/smoke_test.py config/models_local.yaml     # all Ollama
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from llm.client import LLMClient, load_models_config  # noqa: E402

if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "models.yaml")
    c = LLMClient(load_models_config(cfg_path))
    ok = True
    for alias, info in c.cfg["models"].items():
        r = c.chat(alias, [{"role": "user", "content": 'Reply with JSON only: {"ok": true}'}], {"max_tokens": 1500})
        status = "OK" if (r.text and not r.error) else "FAILED"
        ok &= status == "OK"
        print(f"{alias:9s} {info['provider']:7s} {info['id']:25s} {status:6s} {r.latency_s:5.1f}s  {r.text[:60] or r.error[:120]}")
    print("\nAll models reachable." if ok else "\nFor a failing Ollama model: is Ollama running and the model pulled (ollama pull <id>)? For Groq: check the key in .env.")
