# Phase 1 — Concepts

Lessons generated with the `/tutor` skill while building Phase 1. Each one explains the *why* behind part of the pipeline, with links to the code that implements it.

| # | Lesson | What it covers | Code |
|---|---|---|---|
| 01 | [The RAG pipeline: retrieval funnel, fail closed](01-rag-pipeline-retrieval-funnel.md) | The two phases (ingest, query), why each stage exists, the 103 → 20 → 6 → 1 funnel, refusing before the LLM | [`retrieval.py`](../../../backend/app/retrieval.py), [`answer.py`](../../../backend/app/answer.py) |

## Planned lessons

Topics not covered yet. Run each with `/tutor`, then copy the lesson from `~/.claude/skills/tutor/docs/` into this folder.

| Run | Topic |
|---|---|
| `/tutor "clause-aware chunking vs fixed-size chunking"` | Why the chunk must be a complete clause |
| `/tutor --research "dense vs sparse retrieval and BM25"` | What each search catches and misses |
| `/tutor "reciprocal rank fusion"` | Merging ranked lists whose scores aren't comparable |
| `/tutor --research "bi-encoder vs cross-encoder reranking"` | Why a second model reranks the top 20 |
| `/tutor --deep "grounding, citations and refusing with insufficient context"` | The three anti-hallucination checks |
| `/tutor --debug "the bugs we hit"` | HF 402, the `【C1】` citation format, the blank React page |

## Diagrams

- [Architecture](../../diagrams/architecture.png): components and data flow
- [Sequence](../../diagrams/sequence.png): one question, 11 steps, including the refusal branch
- [Retrieval funnel](../../diagrams/funnel.png): 103 clauses → 1 cited answer
