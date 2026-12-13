"""Clause-anchored generation with Groq: answer only from retrieved clauses, cite them, or refuse."""
from __future__ import annotations

import re
import time
from functools import lru_cache

from openai import OpenAI

from .config import settings
from .retrieval import Hit, hybrid_search, select_context

INSUFFICIENT = "INSUFFICIENT_CONTEXT"

SYSTEM_PROMPT = f"""You are a contract clause analyst. Answer the user's question using ONLY the numbered contract clauses provided.

Rules:
- Every factual sentence must end with one or more citations like [C1] or [C2][C3], referring to the clause numbers given.
- Never use outside knowledge, never guess, never infer terms that are not written in the clauses.
- If the clauses do not contain the answer, reply with exactly: {INSUFFICIENT}
- If the clauses answer only part of the question, answer that part and state plainly which part the clauses do not cover.
- When comparing contracts, use one bullet per contract, naming the contract.
- Quote exact figures (amounts, days, percentages) as written. Be concise: at most ~150 words."""


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not set in .env")
    return OpenAI(api_key=settings.groq_api_key, base_url=settings.llm_base_url, timeout=30)


def _format_context(ctx: list[Hit]) -> str:
    return "\n\n".join(
        f"[C{i}] Contract: {h.contract_title} ({h.contract_id}) | Section {h.clause_num} {h.heading()} | page {h.page}\n{h.text}"
        for i, h in enumerate(ctx, start=1)
    )


def _normalize_citations(text: str) -> str:
    """Models vary their citation style: 【C1】, (C1), [C1, C3], [C1-C2]. Rewrite all to [C1][C3]."""
    def expand(m: re.Match) -> str:
        nums = [int(n) for n in re.findall(r"\d+", m.group(1))]
        if "-" in m.group(1) or "–" in m.group(1):
            nums = list(range(min(nums), max(nums) + 1)) if len(nums) == 2 else nums
        return "".join(f"[C{n}]" for n in nums)

    return re.sub(r"[\[【(]\s*(C\d+(?:\s*[,;\-–]\s*C?\d+)*)\s*[\]】)]", expand, text)


def _citation(i: int, h: Hit) -> dict:
    return {
        "ref": f"C{i}", "clause_id": h.clause_id, "contract_id": h.contract_id,
        "contract_title": h.contract_title, "clause_num": h.clause_num, "heading": h.heading(),
        "page": h.page, "text": h.text, "relevance": round(h.relevance, 3),
    }


def _confidence(cited: list[Hit]) -> tuple[str, float]:
    top = max(h.relevance for h in cited)
    supporting = sum(1 for h in cited if h.relevance >= 0.5)
    score = round(min(1.0, 0.8 * top + 0.1 * min(supporting, 2)), 2)
    level = "high" if score >= 0.75 else "medium" if score >= 0.45 else "low"
    return level, score


def _hit_dict(h: Hit) -> dict:
    return {
        "clause_id": h.clause_id, "contract_id": h.contract_id, "contract_title": h.contract_title,
        "clause_num": h.clause_num, "heading": h.heading(), "page": h.page, "text": h.text,
        "dense_rank": h.dense_rank, "sparse_rank": h.sparse_rank,
        "rerank_score": round(h.rerank_score, 3), "relevance": round(h.relevance, 3),
    }


def search(query: str, contract_ids: list[str] | None = None, limit: int = 8) -> dict:
    hits, timings = hybrid_search(query, contract_ids)
    return {"query": query, "results": [_hit_dict(h) for h in hits[:limit]], "timings": timings}


def ask(question: str, contract_ids: list[str] | None = None) -> dict:
    t0 = time.perf_counter()
    hits, timings = hybrid_search(question, contract_ids)
    ctx = select_context(hits)
    base = {"question": question, "retrieved": [_hit_dict(h) for h in hits[:8]]}

    def insufficient(reason: str) -> dict:
        timings["total_ms"] = round((time.perf_counter() - t0) * 1000)
        return {**base, "status": "insufficient_context", "answer": None, "reason": reason,
                "citations": [], "confidence": {"level": "none", "score": 0.0}, "timings": timings}

    # Gate 1: retrieval found nothing relevant enough -> do not call the LLM at all.
    if not ctx:
        return insufficient("No contract clause was relevant enough to ground an answer.")

    t_llm = time.perf_counter()
    resp = _client().chat.completions.create(
        model=settings.llm_model,
        temperature=0,
        max_tokens=1500,
        **({"reasoning_effort": settings.llm_reasoning_effort} if "gpt-oss" in settings.llm_model else {}),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Clauses:\n\n{_format_context(ctx)}\n\nQuestion: {question}"},
        ],
    )
    answer = _normalize_citations((resp.choices[0].message.content or "").strip())
    timings["llm_ms"] = round((time.perf_counter() - t_llm) * 1000)

    # Gate 2: the model itself says the clauses don't answer the question.
    if INSUFFICIENT in answer:
        return insufficient("The retrieved clauses do not answer this question.")

    # Gate 3: keep only citations that point at clauses we actually supplied.
    used = sorted({int(n) for n in re.findall(r"\[C(\d+)\]", answer) if 1 <= int(n) <= len(ctx)})
    answer = re.sub(r"\[C(\d+)\]", lambda m: m.group(0) if int(m.group(1)) in used else "", answer)
    if not used:
        return insufficient("The model's answer was not backed by any cited clause, so it was withheld.")

    cited = [ctx[n - 1] for n in used]
    level, score = _confidence(cited)
    timings["total_ms"] = round((time.perf_counter() - t0) * 1000)
    return {**base, "status": "answered", "answer": answer, "reason": None,
            "citations": [_citation(n, ctx[n - 1]) for n in used],
            "confidence": {"level": level, "score": score}, "timings": timings}
