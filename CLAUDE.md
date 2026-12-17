# portfolio-pulse — Contract Clause Intelligence Assistant (UC07.1)

Advanced-RAG assistant over contract PDFs: clause chunking → hybrid search (embeddings + BM25) → cross-encoder rerank → relevance gate → Groq LLM with validated `[C#]` citations.

## Phases
- **Phase 1 (done): working demo.** Read [docs/phase-1/PROJECT-STATE.md](docs/phase-1/PROJECT-STATE.md) before changing anything. It holds what was built, why, the environment facts and the known gaps (§6).
- **Phase 2 (next): production-ready.** It starts with a `/grill-me` session; see [docs/phase-1/PHASE-2-KICKOFF.md](docs/phase-1/PHASE-2-KICKOFF.md). Write the decisions to `docs/phase-2/DECISIONS.md` before building.

## Working agreements
- Grill before building: settle decisions with `/grill-me` (numbered questions, each with a recommendation), then build.
- Secrets live only in `.env`. Never read, print or commit it. The UC07.1 spec PDF is confidential and gitignored.
- Learning: after each major step, the user runs `/tutor` and lessons are copied into `docs/phase-N/concepts/`.

## Commands
- `./start-demo.sh`: API on :8000 and UI on :5173 (run in the user's own terminal)
- `make check`: verify the Groq and HF keys · `make ingest`: re-index `data/contracts/`
- Backend: `cd backend && uv run ...` (Python 3.12) · Frontend: `cd frontend && npm run build`

## Environment facts
- HF Inference returns 402 for this account, so `.env` uses `EMBEDDING_BACKEND=local`.
- Groq model: `openai/gpt-oss-120b`. It may emit `【C1】` citations; `answer.py` normalizes them.
