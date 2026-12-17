# Phase 2 — Kickoff: from demo to production-ready

Phase 2 turns the Phase 1 demo into a production-ready system. It's also a way to build real engineering skills. **No decisions have been made yet.** They are settled in a grill-me session before any code is written.

## How to start (in a new Claude session)

1. Open a new Claude Code session in this folder. It reads [`CLAUDE.md`](../../CLAUDE.md) automatically.
2. Paste this prompt:

```
/grill-me I want to make this project production-ready as Phase 2.
Read docs/phase-1/PROJECT-STATE.md first: section 6 lists the known gaps.
Grill me on the decisions, then write them to docs/phase-2/DECISIONS.md
before we build anything.
```

3. Answer each round. Reply "yes" to accept a recommendation, or give your own answer.
4. When every decision is settled, have Claude write `docs/phase-2/DECISIONS.md` and a step-by-step `docs/phase-2/PLAN.md`, then build one step at a time.

## Decisions Phase 2 will need to settle

These are starting points for the session, not answers:

- **Goal and scope:** what "production-ready" means here (portfolio-grade, team-internal tool, or multi-tenant SaaS), and which gaps from PROJECT-STATE §6 are in scope.
- **Quality bar:** build the evaluation set first? Which metrics (retrieval recall@k, citation accuracy, refusal precision and recall) and what targets?
- **Retrieval stack:** keep SQLite or move to Postgres + pgvector, OpenSearch/Elasticsearch, Milvus, or Azure AI Search, and why.
- **Ingestion:** a background queue and workers; better PDF parsing (layout-aware parsing, OCR, tables).
- **Models:** which embedding, reranker and LLM providers; a fallback model; streaming; cost limits.
- **Security:** auth (OIDC?), per-user contract permissions, prompt-injection defenses, data privacy with third-party LLMs.
- **Engineering:** tests (unit, integration, end-to-end), CI, Docker, deployment target, observability (logs, traces, metrics), configuration with pydantic-settings.
- **Frontend:** component structure, error handling, streaming UI, accessibility.

## Learning loop for Phase 2

For each major step:

1. `/grill-me` to decide.
2. Build it.
3. `/tutor "<concept>"` (or `--research`) to learn the why.
4. Copy the lesson into `docs/phase-2/concepts/`.
