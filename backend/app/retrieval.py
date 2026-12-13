"""Hybrid retrieval: dense (embeddings) + sparse (FTS5 BM25), fused with RRF, then cross-encoder reranking."""
from __future__ import annotations

import math
import re
import threading
import time
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import db
from .config import settings
from .embeddings import embed

RRF_K = 60


@dataclass
class Hit:
    clause_id: int
    contract_id: str
    contract_title: str
    section_num: str
    section_title: str
    clause_num: str
    clause_title: str
    page: int
    text: str
    dense_rank: int | None = None
    sparse_rank: int | None = None
    rrf: float = 0.0
    rerank_score: float = 0.0  # raw cross-encoder logit
    relevance: float = 0.0  # sigmoid(rerank_score), 0..1

    def heading(self) -> str:
        return f"{self.section_title} - {self.clause_title}" if self.clause_title else self.section_title


class DenseIndex:
    """All clause embeddings held in memory as one normalized matrix (fine for thousands of clauses)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._ids: np.ndarray | None = None
        self._contracts: np.ndarray | None = None
        self._matrix: np.ndarray | None = None

    def invalidate(self) -> None:
        with self._lock:
            self._matrix = None

    def _load(self) -> None:
        with db.session() as conn:
            rows = conn.execute("SELECT id, contract_id, embedding FROM clauses WHERE embedding IS NOT NULL").fetchall()
        self._ids = np.array([r["id"] for r in rows], dtype=np.int64)
        self._contracts = np.array([r["contract_id"] for r in rows], dtype=object)
        self._matrix = (np.stack([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows])
                        if rows else np.zeros((0, 1), dtype=np.float32))

    def search(self, qvec: np.ndarray, k: int, contract_ids: list[str] | None) -> list[int]:
        with self._lock:
            if self._matrix is None:
                self._load()
            ids, contracts, matrix = self._ids, self._contracts, self._matrix
        if len(ids) == 0:
            return []
        scores = matrix @ qvec
        if contract_ids:
            scores = np.where(np.isin(contracts, contract_ids), scores, -np.inf)
        order = np.argsort(-scores)[:k]
        return [int(ids[i]) for i in order if np.isfinite(scores[i])]


index = DenseIndex()


def _fts_query(text: str) -> str:
    words = [w for w in re.findall(r"[A-Za-z0-9]+", text.lower()) if len(w) > 2]
    return " OR ".join(f'"{w}"' for w in dict.fromkeys(words))


def sparse_search(query: str, k: int, contract_ids: list[str] | None) -> list[int]:
    q = _fts_query(query)
    if not q:
        return []
    sql = ("SELECT c.id FROM clauses_fts f JOIN clauses c ON c.id = f.rowid "
           "WHERE clauses_fts MATCH ?")
    params: list = [q]
    if contract_ids:
        sql += f" AND c.contract_id IN ({','.join('?' * len(contract_ids))})"
        params += contract_ids
    sql += " ORDER BY bm25(clauses_fts, 2.0, 1.0) LIMIT ?"
    params.append(k)
    with db.session() as conn:
        return [r["id"] for r in conn.execute(sql, params)]


def _load_hits(ids: list[int]) -> dict[int, Hit]:
    if not ids:
        return {}
    with db.session() as conn:
        rows = conn.execute(
            f"SELECT c.*, k.title AS contract_title FROM clauses c JOIN contracts k ON k.id = c.contract_id "
            f"WHERE c.id IN ({','.join('?' * len(ids))})", ids).fetchall()
    return {r["id"]: Hit(r["id"], r["contract_id"], r["contract_title"], r["section_num"], r["section_title"],
                         r["clause_num"], r["clause_title"], r["page"], r["text"]) for r in rows}


@lru_cache(maxsize=1)
def _reranker():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(settings.reranker_model)


def rerank(query: str, hits: list[Hit]) -> list[Hit]:
    if not hits:
        return hits
    import torch

    pairs = [(query, f"{h.contract_title}. {h.heading()}. {h.text}") for h in hits]
    scores = _reranker().predict(pairs, activation_fn=torch.nn.Identity(), show_progress_bar=False)
    for h, s in zip(hits, scores):
        h.rerank_score = float(s)
        h.relevance = 1 / (1 + math.exp(-float(s)))
    return sorted(hits, key=lambda h: h.rerank_score, reverse=True)


def hybrid_search(query: str, contract_ids: list[str] | None = None) -> tuple[list[Hit], dict]:
    t0 = time.perf_counter()
    k = settings.top_k_candidates
    qvec = embed([query], is_query=True)[0]
    t_embed = time.perf_counter()
    dense = index.search(qvec, k, contract_ids)
    sparse = sparse_search(query, k, contract_ids)
    t_search = time.perf_counter()

    fused: dict[int, float] = {}
    for rank, cid in enumerate(dense):
        fused[cid] = fused.get(cid, 0) + 1 / (RRF_K + rank + 1)
    for rank, cid in enumerate(sparse):
        fused[cid] = fused.get(cid, 0) + 1 / (RRF_K + rank + 1)
    top = sorted(fused, key=fused.get, reverse=True)[:k]
    hits_by_id = _load_hits(top)
    hits = []
    for cid in top:
        h = hits_by_id[cid]
        h.rrf = fused[cid]
        h.dense_rank = dense.index(cid) + 1 if cid in dense else None
        h.sparse_rank = sparse.index(cid) + 1 if cid in sparse else None
        hits.append(h)

    hits = rerank(query, hits)
    t_rerank = time.perf_counter()
    timings = {
        "embed_ms": round((t_embed - t0) * 1000),
        "search_ms": round((t_search - t_embed) * 1000),
        "rerank_ms": round((t_rerank - t_search) * 1000),
        "lookup_ms": round((t_rerank - t0) * 1000),
    }
    return hits, timings


def select_context(hits: list[Hit], max_per_contract: int = 2) -> list[Hit]:
    """Top reranked clauses above the relevance floor, capped per contract so
    cross-contract comparisons see every contract rather than one contract's clauses."""
    floor = settings.min_rerank_score
    chosen: list[Hit] = []
    per: dict[str, int] = {}
    for h in hits:
        if h.rerank_score < floor:
            break
        if per.get(h.contract_id, 0) >= max_per_contract:
            continue
        chosen.append(h)
        per[h.contract_id] = per.get(h.contract_id, 0) + 1
        if len(chosen) >= settings.top_k_context:
            break
    return chosen
