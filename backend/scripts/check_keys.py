"""Check that the Groq and Hugging Face keys in .env work. Prints no secrets.

Run:  uv run python scripts/check_keys.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import settings  # noqa: E402

ok = True
try:
    from app.answer import _client
    models = sorted(m.id for m in _client().models.list().data)
    print(f"Groq: OK ({len(models)} models). Configured LLM_MODEL={settings.llm_model} available: "
          f"{settings.llm_model in models}")
    if settings.llm_model not in models:
        ok = False
        print("  Available models:", ", ".join(models))
except Exception as e:  # noqa: BLE001
    ok = False
    print("Groq: FAILED -", type(e).__name__, str(e)[:200])

try:
    from app.embeddings import embed
    v = embed(["limitation of liability"], is_query=True)
    print(f"Embeddings ({settings.embedding_backend}): OK, dimension {v.shape[1]}")
except Exception as e:  # noqa: BLE001
    ok = False
    print(f"Embeddings ({settings.embedding_backend}): FAILED -", type(e).__name__, str(e)[:200])

sys.exit(0 if ok else 1)
