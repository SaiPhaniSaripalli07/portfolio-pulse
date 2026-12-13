"""Embeddings via Hugging Face: hosted Inference API, or the same model locally.

Both backends use the same model, so an index built with one works with the other.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import numpy as np

from .config import settings

# bge models expect this instruction on queries (not on passages).
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def _normalize(m: np.ndarray) -> np.ndarray:
    m = np.asarray(m, dtype=np.float32)
    if m.ndim == 1:
        m = m[None, :]
    if m.ndim == 3:  # token-level output -> mean pool
        m = m.mean(axis=1)
    return m / np.clip(np.linalg.norm(m, axis=1, keepdims=True), 1e-12, None)


@lru_cache(maxsize=1)
def _hf_client():
    from huggingface_hub import InferenceClient

    if not settings.hf_token:
        raise RuntimeError("HF_TOKEN is not set in .env (or set EMBEDDING_BACKEND=local)")
    return InferenceClient(provider="hf-inference", api_key=settings.hf_token, timeout=30)


@lru_cache(maxsize=1)
def _local_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model)


def _embed_hf(texts: list[str]) -> np.ndarray:
    client = _hf_client()

    def one(t: str) -> np.ndarray:
        return _normalize(client.feature_extraction(t, model=settings.embedding_model))[0]

    with ThreadPoolExecutor(max_workers=8) as pool:
        return np.stack(list(pool.map(one, texts)))


def embed(texts: list[str], is_query: bool = False) -> np.ndarray:
    if is_query:
        texts = [QUERY_PREFIX + t for t in texts]
    if settings.embedding_backend == "local":
        return _normalize(_local_model().encode(texts, batch_size=32, show_progress_bar=False))
    return _embed_hf(texts)
