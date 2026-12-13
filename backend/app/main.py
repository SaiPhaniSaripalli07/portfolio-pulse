"""FastAPI app: contract ingestion, hybrid clause search and grounded Q&A."""
from __future__ import annotations

import re
import threading

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import answer, db, ingest
from .config import settings

app = FastAPI(title="Contract Clause Intelligence Assistant", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    contract_ids: list[str] | None = None


@app.on_event("startup")
def startup() -> None:
    db.init_db()

    # Warm the reranker (and local embedder, if used) so the first query meets the latency target.
    def warm() -> None:
        from .retrieval import _reranker
        _reranker()
        if settings.embedding_backend == "local":
            from .embeddings import _local_model
            _local_model()

    threading.Thread(target=warm, daemon=True).start()


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "llm_model": settings.llm_model,
        "embedding_model": settings.embedding_model,
        "embedding_backend": settings.embedding_backend,
        "reranker_model": settings.reranker_model,
        "groq_key_set": bool(settings.groq_api_key),
        "hf_token_set": bool(settings.hf_token),
    }


@app.get("/api/contracts")
def list_contracts() -> list[dict]:
    with db.session() as conn:
        rows = conn.execute(
            "SELECT k.*, COUNT(c.id) AS clauses FROM contracts k LEFT JOIN clauses c ON c.contract_id = k.id "
            "GROUP BY k.id ORDER BY k.id").fetchall()
    return [dict(r) for r in rows]


@app.get("/api/contracts/{contract_id}/pdf")
def contract_pdf(contract_id: str):
    with db.session() as conn:
        row = conn.execute("SELECT filename FROM contracts WHERE id = ?", (contract_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Contract not found")
    path = (settings.contracts_dir / row["filename"]).resolve()
    if not path.is_relative_to(settings.contracts_dir.resolve()) or not path.exists():
        raise HTTPException(404, "File missing")
    return FileResponse(path, media_type="application/pdf")


@app.post("/api/ask")
async def ask(req: AskRequest) -> dict:
    try:
        return await run_in_threadpool(answer.ask, req.question, req.contract_ids or None)
    except RuntimeError as e:  # missing keys etc.
        raise HTTPException(500, str(e)) from e


@app.post("/api/search")
async def search(req: AskRequest) -> dict:
    return await run_in_threadpool(answer.search, req.question, req.contract_ids or None)


@app.post("/api/ingest")
async def reingest() -> dict:
    return {"ingested": await run_in_threadpool(ingest.ingest_folder)}


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)) -> dict:
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", file.filename or "upload.pdf")
    if not name.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")
    data = await file.read()
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "File is not a valid PDF")
    if len(data) > 20 * 1024 * 1024:
        raise HTTPException(400, "PDF larger than 20 MB")
    settings.contracts_dir.mkdir(parents=True, exist_ok=True)
    path = settings.contracts_dir / name
    path.write_bytes(data)
    try:
        return await run_in_threadpool(ingest.ingest_file, path)
    except Exception as e:
        raise HTTPException(422, f"Could not ingest PDF: {e}") from e
