"""Ingest contract PDFs: clause-aware chunking -> embeddings -> SQLite (+ FTS5 index)."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from . import db
from .chunking import Chunk, parse_contract
from .config import settings
from .embeddings import embed


def contract_id_for(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", path.stem)[:80]


def embedding_text(contract_title: str, c: Chunk) -> str:
    """Text that gets embedded: heading context + clause body."""
    heading = f"{c.section_title.title()} - {c.clause_title}" if c.clause_title else c.section_title.title()
    return f"{contract_title.title()}. {heading}. {c.text}"


def ingest_file(path: Path) -> dict:
    parsed = parse_contract(path)
    cid = contract_id_for(path)
    vectors = embed([embedding_text(parsed.title, c) for c in parsed.chunks])

    with db.session() as conn:
        db.delete_contract(conn, cid)
        conn.execute(
            "INSERT INTO contracts (id, title, filename, parties, effective_date, pages) VALUES (?,?,?,?,?,?)",
            (cid, parsed.title.title(), path.name, parsed.parties, parsed.effective_date, parsed.pages),
        )
        for c, v in zip(parsed.chunks, vectors):
            cur = conn.execute(
                "INSERT INTO clauses (contract_id, section_num, section_title, clause_num, clause_title, page, text, embedding)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (cid, c.section_num, c.section_title.title(), c.clause_num, c.clause_title, c.page,
                 c.text, np.asarray(v, dtype=np.float32).tobytes()),
            )
            conn.execute(
                "INSERT INTO clauses_fts (rowid, heading, text) VALUES (?,?,?)",
                (cur.lastrowid, f"{parsed.title} {c.section_title} {c.clause_title}", c.text),
            )

    from .retrieval import index  # local import avoids a cycle
    index.invalidate()
    return {"contract_id": cid, "title": parsed.title.title(), "clauses": len(parsed.chunks)}


def ingest_folder(folder: Path | None = None) -> list[dict]:
    db.init_db()
    folder = folder or settings.contracts_dir
    return [ingest_file(p) for p in sorted(folder.glob("*.pdf"))]


if __name__ == "__main__":
    for r in ingest_folder():
        print(r)
