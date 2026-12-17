# Phase 1 — Project State

*Snapshot: 2026-12-17 · Commit at snapshot: `63757a7` · Status: **working demo, not production-ready***

Phase 1 goal: build a working end-to-end demo of the UC07.1 *Contract Clause Intelligence Assistant* in about 2 hours, covering every capability in the use-case spec: clause-aware chunking, hybrid retrieval, reranking, grounded answers, clause-level citations, "insufficient context", and clause lookup in ≤3 s.

---

## 1. What was built

| Area | Implementation | File |
|---|---|---|
| Sample data | 6 synthetic contracts (2 MSAs, 2 NDAs, 1 SaaS, 1 supply), with terms that differ on purpose so comparisons are meaningful | [`generate_contracts.py`](../../backend/scripts/generate_contracts.py) |
| Chunking | pypdf text extraction, then regex splitting on `7.` / `7.1` / `ARTICLE 7`. Strips footers and stops at "IN WITNESS WHEREOF". Result: 103 clauses. | [`chunking.py`](../../backend/app/chunking.py) |
| Storage | One SQLite file: `contracts`, `clauses` (with embedding BLOBs) and an `clauses_fts` FTS5 table (porter tokenizer) | [`db.py`](../../backend/app/db.py) |
| Embeddings | `BAAI/bge-small-en-v1.5` (384-d), through the HF Inference API or locally. Queries get the bge instruction prefix. | [`embeddings.py`](../../backend/app/embeddings.py) |
| Dense search | Brute-force cosine over an in-memory numpy matrix, reloaded after each ingest | [`retrieval.py`](../../backend/app/retrieval.py) `DenseIndex` |
| Sparse search | FTS5 `MATCH` with OR-ed quoted terms, ranked by `bm25()` with the heading weighted 2× | `retrieval.py` `sparse_search` |
| Fusion | Reciprocal rank fusion with k=60; top 20 kept | `retrieval.py` `hybrid_search` |
| Reranking | `cross-encoder/ms-marco-MiniLM-L-6-v2` (local); raw logits, plus sigmoid for relevance | `retrieval.py` `rerank` |
| Context selection | Rerank score ≥ `MIN_RERANK_SCORE` (-1.0), at most 2 clauses per contract, up to 6 clauses | `retrieval.py` `select_context` |
| Generation | Groq `openai/gpt-oss-120b`, temperature 0, reasoning effort low, a strict system prompt, clauses numbered `[C1]…[C6]` | [`answer.py`](../../backend/app/answer.py) |
| Grounding | Three gates: retrieval threshold (no LLM call), the `INSUFFICIENT_CONTEXT` reply, and no valid citation. Citation formats are normalized (`【C1】`, `(C1)`, `[C1, C2]`). | `answer.py` `ask` |
| Confidence | Heuristic: 0.8 × top relevance + 0.1 × supporting clauses (relevance ≥ 0.5, at most 2) → high / medium / low | `answer.py` `_confidence` |
| API | FastAPI: `/api/ask`, `/api/search`, `/api/contracts`, `/api/contracts/{id}/pdf`, `/api/upload`, `/api/ingest`, `/api/health` | [`main.py`](../../backend/app/main.py) |
| UI | React with Vite and TS: contract filter, chat, citation chips, evidence panel with "open PDF at page", confidence and timing badges, retrieval trace table, upload | [`App.tsx`](../../frontend/src/App.tsx) |
| Ops | `start-demo.sh` (one command), `Makefile`, `scripts/check_keys.py` | repo root |
| Docs | README, architecture, sequence and funnel diagrams (stack-diagram skill) | [`docs/diagrams/`](../diagrams/) |

## 2. Decisions made, and why

Decisions came from a grill-me session on 2026-12-13.

| Decision | Choice | Reason |
|---|---|---|
| Purpose and time budget | Working demo, 2 hours | Learning project; show the full pipeline end to end |
| Vector / keyword store | SQLite (FTS5 + BLOBs) instead of Milvus or Azure AI Search | No servers to run; one file; fast enough for hundreds of clauses |
| Embeddings | Hugging Face `bge-small-en-v1.5` | User's choice (free, open model) |
| LLM | Groq | User's choice (free tier, fast). `llama-3.3-70b-versatile` was retired on 2026-08-16, so `openai/gpt-oss-120b` is used. |
| Reranker | Local cross-encoder | Free, about 20–40 ms, and its scores also drive the refusal gate |
| Data | Synthetic PDFs from a script | Repeatable runs and known answers, so results can be checked |
| Backend / frontend | Python FastAPI / React | User's choice |
| Out of scope | Auth, streaming, Docker, deployment, evaluation | Time budget |

## 3. Environment facts

- **HF hosted inference returns `402 Payment Required`** on the user's account, so `.env` uses `EMBEDDING_BACKEND=local` (same model, same vectors).
- The Groq key works and `openai/gpt-oss-120b` is available. Blogs reported a possible tightening of the free-tier limits around 2026-12-14 (not verified).
- Tooling: Node 26 (Homebrew), uv with Python 3.12, and Playwright Chromium (used for rendering diagrams).
- Secrets live only in `.env` (gitignored). The UC07.1 spec PDF is confidential and also gitignored.

## 4. Measured behaviour (6 contracts, 103 clauses, M-series Mac)

| Question | Result | Lookup | Total |
|---|---|---|---|
| Liability cap in each contract? | 4 contracts cited, high confidence | 85–127 ms | 0.7–0.9 s |
| Notice to terminate for convenience? | 60 / 30 / 90 days, cited | 43 ms | 0.7 s |
| Delaware law? | SAAS-001 and NDA-001 | 45 ms | 0.4 s |
| Supplier late delivery? | 0.5% per week, capped at 5% | 41 ms | 0.5 s |
| Parental leave policy? | Insufficient context, no LLM call | 33 ms | 33 ms |
| CEO of Helios? | Insufficient context, no LLM call | 21 ms | 22 ms |

These were checked by hand. **There is no automated evaluation yet.**

## 5. Bugs found and fixed

| Symptom | Root cause | Fix |
|---|---|---|
| Correct answers withheld ("not backed by any cited clause") | gpt-oss cites as `【C1】`, not `[C1]` | `_normalize_citations` accepts several citation formats |
| Blank page in the browser | `useEffect(() => el.scrollIntoView())` returned a Promise in new browsers, and React treats the return value as a cleanup function | Use a block-bodied effect |
| Raw `**bold**` shown in answers | The model's markdown wasn't rendered | A small renderer for bullets and bold |
| HF embeddings failing | 402 from HF Inference (account credits) | Local backend with the same model |
| Servers "not running" | Servers started by the Claude session stopped when it ended | `start-demo.sh` runs in the user's own terminal |

## 6. Known gaps: why this is NOT production-ready

These are the starting points for the Phase 2 grill-me session.

**Correctness and quality**
- No evaluation set: no recall@k, citation accuracy, refusal precision or regression tests.
- `MIN_RERANK_SCORE` was chosen by eye on 7 questions; it isn't calibrated.
- The confidence score is a heuristic, not calibrated against outcomes.
- The chunker relies on regex and numbered clauses: no OCR, no tables, no scanned PDFs, no multi-column layouts.
- Contract text goes into the prompt unfiltered, so **prompt injection** from document content is possible.

**Testing**
- No unit, integration or end-to-end tests, and no CI.

**Scalability and performance**
- Dense search is brute force over an in-memory matrix, reloaded after every ingest.
- Ingestion runs synchronously inside the upload request, with no queue or background worker.
- SQLite on a single node: no concurrent writers, no replication.
- Models load in process; there is no model server or batching.

**Reliability**
- No retries, backoff, circuit breaker or fallback model for Groq.
- No streaming responses.
- Uses FastAPI's deprecated `on_event`; no health or readiness split.

**Security and privacy**
- No authentication or authorization, and no per-tenant or per-user contract access.
- CORS is hard-coded to localhost. Uploads are only checked for size and PDF header.
- Contract text is sent to a third-party LLM (Groq); there's no data-residency or redaction policy.
- Secrets come from `.env`; there is no secret manager.

**Operations**
- No Docker, deployment, structured logging, tracing or metrics. There is no cost or latency dashboard.
- Config comes from environment variables with no validation (for example, pydantic-settings).

**Frontend**
- No error boundary, no tests, a single large `App.tsx`, and no accessibility review.

## 7. How to run (Phase 1)

```bash
cp .env.example .env      # GROQ_API_KEY, HF_TOKEN; EMBEDDING_BACKEND=local if HF returns 402
make setup && make check
./start-demo.sh           # http://127.0.0.1:5173
```
