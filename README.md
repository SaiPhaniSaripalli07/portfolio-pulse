# Contract Clause Intelligence Assistant (UC07.1)

An **advanced RAG** assistant that answers questions about a contract portfolio **only from contract text**. Every answer cites the exact clauses it uses and comes with a confidence level. When the contracts don't contain the answer, it says **"insufficient context"** instead of guessing.

![App screenshot: a question about liability caps answered with four cited clauses, a confidence badge, timings and the evidence panel](docs/screenshots/app.png)

> **Project phases:** Phase 1, the working demo, is complete: see [docs/phase-1](docs/phase-1/README.md) for the snapshot, [project state](docs/phase-1/PROJECT-STATE.md) and [concepts](docs/phase-1/concepts/index.md). Phase 2, production-ready, is next: see the [kickoff](docs/phase-1/PHASE-2-KICKOFF.md).

## Highlights

- **Clause-aware chunking:** contract PDFs are split on their numbered structure (`7.`, `7.1`, `ARTICLE 7`), so each chunk is a complete clause with its contract, section and page.
- **Hybrid retrieval:** dense search (Hugging Face embeddings) and sparse search (BM25) run together and their results are merged with reciprocal rank fusion.
- **Semantic reranking:** a local cross-encoder reorders the candidates by how well each clause answers the question.
- **Grounded generation:** the Groq LLM sees only the top clauses and must cite them as `[C1]`, `[C2]` and so on. Any citation that doesn't match a clause it was sent is removed.
- **Honest refusals:** a relevance threshold returns "insufficient context" *before* the LLM is called.
- **Fast:** clause lookup takes about 20–150 ms, and a full answer is usually under 1 second.

## Architecture

![Architecture diagram](docs/diagrams/architecture.png)

## Request flow

![Sequence diagram](docs/diagrams/sequence.png)

## How the UC07.1 requirements are met

| Requirement | Implementation |
|---|---|
| Clause-aware semantic chunking | [`chunking.py`](backend/app/chunking.py): one chunk per numbered clause, with its contract, section, title and page |
| Vector + keyword stores | One SQLite file: embeddings for dense search, plus an FTS5 BM25 index for sparse search |
| Hybrid retrieval + semantic reranking | Reciprocal rank fusion, then the `ms-marco-MiniLM-L-6-v2` cross-encoder ([`retrieval.py`](backend/app/retrieval.py)) |
| Evidence-grounded answers | The LLM sees only the numbered clauses and must cite `[C#]` ([`answer.py`](backend/app/answer.py)) |
| Clause-level citations + confidence | Citations are checked against the clauses actually sent; confidence comes from the rerank scores |
| "Insufficient context" | Three checks: the best clause scores below the threshold, so no LLM call; the LLM replies `INSUFFICIENT_CONTEXT`; or the answer has no valid citation |
| ≤3 s clause lookup | About 20–150 ms locally. Every answer shows its timing. |

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12, FastAPI, numpy, pypdf |
| Storage | SQLite (FTS5 BM25 + embedding BLOBs) in one local file |
| Embeddings | Hugging Face `BAAI/bge-small-en-v1.5` (hosted Inference API or local, same vectors either way) |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` (local) |
| LLM | Groq `openai/gpt-oss-120b` (OpenAI-compatible API) |
| Frontend | React, Vite, TypeScript |
| Data | 6 synthetic contracts from [`generate_contracts.py`](backend/scripts/generate_contracts.py). All companies are fictional. |

## Quick start

**Prerequisites:** Node 20+, [uv](https://docs.astral.sh/uv/) for Python, a [Groq API key](https://console.groq.com/keys) (free tier), and optionally a [Hugging Face token](https://huggingface.co/settings/tokens).

```bash
git clone https://github.com/SaiPhaniSaripalli07/portfolio-pulse.git
cd portfolio-pulse

cp .env.example .env      # add GROQ_API_KEY (and HF_TOKEN); never commit .env
make setup                # install backend + frontend dependencies
make check                # verify the keys work (prints no secrets)
./start-demo.sh           # builds the index on first run, starts API + UI, opens the browser
```

The UI runs at **http://127.0.0.1:5173** and the API docs at **http://127.0.0.1:8000/docs**. Press `Ctrl+C` to stop both.

> **No Hugging Face credits?** Set `EMBEDDING_BACKEND=local` in `.env` and run `make ingest`. The same model then runs on your machine for free.

<details>
<summary>Run the API and UI separately</summary>

```bash
make data    # generate the sample PDFs and index them
make api     # terminal 1: FastAPI on :8000
make web     # terminal 2: React UI on :5173
```
</details>

## Try these questions

| Question | Expected behaviour |
|---|---|
| What is the liability cap in each contract? | One cited bullet per contract: 12 months' fees, USD 1M, 2× fees, 100% of the past 12 months' purchases |
| How much notice is required to terminate for convenience? | 90 days (MSA-001), 30 days (MSA-002), 60 days (SaaS, after the initial term) |
| Which contracts are governed by Delaware law? | NDA-001 and SAAS-001 |
| What happens if the supplier delivers late? | 0.5% per week, capped at 5% (SUP-001 §2.2) |
| What is the parental leave policy? | **Insufficient context**, without calling the LLM |

In the UI:
- Click a **citation chip** to see the exact clause, then **Open PDF at page N**.
- Open the **Retrieval trace** to see each clause's vector rank, BM25 rank and rerank score.
- Tick contracts in the sidebar to search only those.

## Project structure

```
backend/
  app/
    chunking.py      clause-aware PDF chunking
    ingest.py        PDF -> clauses -> embeddings -> SQLite
    embeddings.py    Hugging Face embeddings (hosted API or local)
    retrieval.py     dense + BM25 search, RRF fusion, cross-encoder rerank
    answer.py        relevance gate, Groq call, citation check, confidence
    main.py          FastAPI routes
  scripts/
    generate_contracts.py   synthetic contract PDFs
    check_keys.py           checks the Groq / HF keys
frontend/src/        React UI (chat, citations, evidence panel)
data/contracts/      sample contract PDFs
docs/diagrams/       architecture + sequence diagrams (PNG and HTML)
start-demo.sh        one-command demo launcher
```

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/ask` | `{question, contract_ids?}` returns the answer, citations, confidence, timings and retrieval trace |
| POST | `/api/search` | Clause lookup only, with no LLM call |
| GET | `/api/contracts` | Indexed contracts |
| GET | `/api/contracts/{id}/pdf` | The source PDF |
| POST | `/api/upload` | Upload and ingest a PDF |
| POST | `/api/ingest` | Re-index `data/contracts/` |

## Configuration (`.env`)

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | | Groq key for answers |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Any Groq chat model |
| `HF_TOKEN` | | Hugging Face token (only for `hf_api`) |
| `EMBEDDING_BACKEND` | `hf_api` | `hf_api` (hosted) or `local` |
| `MIN_RERANK_SCORE` | `-1.0` | Relevance threshold. Raise it to refuse more often. |
| `TOP_K_CANDIDATES` / `TOP_K_CONTEXT` | `20` / `6` | Clauses sent to the reranker / to the LLM (at most 2 per contract) |

## Limitations and next steps

- Contracts need numbered clauses. Scanned or unnumbered contracts need OCR or a layout-aware parser.
- Dense search compares the question against every clause, which is fine up to tens of thousands of clauses. To scale further, swap `DenseIndex` for an ANN index such as sqlite-vec, Milvus or Azure AI Search; the rest of the pipeline stays the same.
- Possible additions: an automatic evaluation set (retrieval recall and refusal accuracy), streaming answers, and user logins.
