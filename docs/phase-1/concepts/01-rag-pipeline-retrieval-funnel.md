# Architecture

Lessons on system design, APIs, data pipelines and distributed systems.

---

## The RAG Pipeline: Retrieval Funnel, Fail Closed
*2026-12-15 — Triggered by: walking through the UC07.1 contract clause assistant (portfolio-pulse)*

### Concept
Retrieval-Augmented Generation (RAG) means retrieving evidence first, then having the LLM answer only from it. A good pipeline is a **funnel**: cheap, high-recall stages narrow the corpus, precise but slower stages rank what's left, and the expensive LLM runs last on a handful of items. The decision "do we have evidence?" is made **before** the LLM is called (fail closed), and enforced again after generation by checking the citations.

### How It Works
There are two phases:
- **Ingestion, run once per document:** PDF → clause chunker → embedder → SQLite (clause rows + vectors + FTS5 keyword index).
- **Query, run on every question:** dense search and sparse (BM25) search run together → reciprocal rank fusion keeps the top 20 → a cross-encoder reranks them → a relevance gate → the LLM answers from the top 6 clauses → a citation check.

```mermaid
flowchart LR
    subgraph Ingest["Ingestion (once)"]
      PDF[Contract PDF] --> CH["Clause chunker"]
      CH --> EMB["Embedder (bge-small)"]
      EMB --> DB[("SQLite: clauses + vectors + FTS5")]
    end
    subgraph Query["Query (every question)"]
      Q[Question] --> D["Dense: cosine"]
      Q --> S["Sparse: BM25"]
      D --> RRF["RRF fusion → top 20"]
      S --> RRF
      RRF --> RR["Cross-encoder rerank"]
      RR --> G{"best score ≥ threshold?"}
      G -- no --> R1["insufficient context (no LLM)"]
      G -- yes --> LLM["LLM over [C1..C6]"]
      LLM --> V["citation check + confidence"]
    end
    DB -.-> D
    DB -.-> S
```

The funnel view, with counts at each stage:

![Retrieval funnel](../../diagrams/funnel.png)

```
103 clauses ──cheap, broad (dense+BM25)──► 20 ──precise, slower (cross-encoder)──► 6 ──gate──► expensive (LLM) ──► 1 cited answer
                                                                                   └─ no evidence ──► "insufficient context" (~30 ms, no LLM)
```

Why each stage exists:
- **Clause chunking:** the chunk is the unit that is both retrieved and cited, so it must be a complete clause.
- **Dense search:** matches meaning (paraphrases).
- **Sparse search (BM25):** matches exact rare terms (names, numbers, "Delaware", "net 30") that embeddings blur.
- **RRF:** merges by rank, `Σ 1/(60+rank)`, because cosine and BM25 scores aren't on comparable scales.
- **Cross-encoder:** reads the question and clause together, so it's far more precise. It's too slow for the whole corpus, so it only sees the top 20.
- **Gate + citation check:** the refusal decision is deterministic and tunable (`MIN_RERANK_SCORE`), and any invented citation is removed.

### Why It Matters
The invariant is that **every sentence shown to the user traces back to a retrieved clause**, which is the basis of trust in a legal tool. The funnel's first rule is *recall first*: a clause missed by the early stages can never be recovered later, which is why two complementary searches run together. The second rule is *fail closed early*: the LLM is helpful by default and will invent an answer from nothing, so it must never be the component that decides whether evidence exists. As a side benefit, refusals are fast (about 30 ms) and cost nothing.

### Debugging Mental Model
A wrong or missing answer is usually a **retrieval** failure, not a generation failure. Debug stage by stage with the retrieval trace (dense rank, BM25 rank, rerank score):
- The right clause is absent from both rank lists → a chunking or embedding problem, or the query vocabulary doesn't match.
- It's present in dense or BM25 but ranked low after reranking → a reranker issue, or the question is ambiguous.
- It's ranked highly but the answer was refused → the threshold is too strict, or the clause was cut by the per-contract cap.
- It reached the LLM but the answer is wrong or uncited → a prompt or citation-format problem. Example: gpt-oss wrote `【C1】`, which the citation check initially rejected, so correct answers were withheld.

### Real-World Example
In portfolio-pulse (`backend/app/`): `chunking.py` splits on `7.` and `7.1`, `retrieval.py:hybrid_search` runs dense and FTS5 search, fuses them with RRF and reranks with `ms-marco-MiniLM-L-6-v2`, and `answer.py:ask` applies the gate, the Groq call and the citation check. Measured: lookup 20–150 ms, LLM 0.4–1 s. "What is the parental leave policy?" was refused in 33 ms without an LLM call. "Liability cap in each contract" returned 4 cited bullets, one per contract, thanks to the cap of 2 clauses per contract in `select_context`.

### Key Takeaway
Retrieval decides and generation only phrases: make the cheap stages catch everything, make the precise stages filter, and refuse before the expensive step when there is no evidence.

### See Also
- Future lessons: clause-aware chunking, BM25 vs dense retrieval, reciprocal rank fusion, cross-encoder reranking, grounding and citations
