"""Central settings, read once from the project-root .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    llm_model: str = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
    llm_reasoning_effort: str = os.getenv("LLM_REASONING_EFFORT", "low")

    hf_token: str = os.getenv("HF_TOKEN", "")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
    embedding_backend: str = os.getenv("EMBEDDING_BACKEND", "hf_api")

    reranker_model: str = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
    min_rerank_score: float = float(os.getenv("MIN_RERANK_SCORE", "-1.0"))
    top_k_candidates: int = int(os.getenv("TOP_K_CANDIDATES", "20"))
    top_k_context: int = int(os.getenv("TOP_K_CONTEXT", "6"))

    data_dir: Path = ROOT / "data"
    contracts_dir: Path = ROOT / "data" / "contracts"
    db_path: Path = ROOT / "data" / "contracts.db"


settings = Settings()
