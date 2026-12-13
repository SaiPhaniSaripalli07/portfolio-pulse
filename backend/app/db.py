"""SQLite storage: one file holds contracts, clauses, embeddings and the FTS5 (BM25) index."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager

from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS contracts (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    filename TEXT NOT NULL,
    parties TEXT,
    effective_date TEXT,
    pages INTEGER,
    ingested_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS clauses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contract_id TEXT NOT NULL REFERENCES contracts(id) ON DELETE CASCADE,
    section_num TEXT,
    section_title TEXT,
    clause_num TEXT,
    clause_title TEXT,
    page INTEGER,
    text TEXT NOT NULL,
    embedding BLOB
);
CREATE INDEX IF NOT EXISTS idx_clauses_contract ON clauses(contract_id);
CREATE VIRTUAL TABLE IF NOT EXISTS clauses_fts USING fts5(
    heading, text, tokenize = 'porter unicode61'
);
"""


def connect() -> sqlite3.Connection:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def session():
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with session() as conn:
        conn.executescript(SCHEMA)


def delete_contract(conn: sqlite3.Connection, contract_id: str) -> None:
    ids = [r["id"] for r in conn.execute("SELECT id FROM clauses WHERE contract_id = ?", (contract_id,))]
    conn.executemany("DELETE FROM clauses_fts WHERE rowid = ?", [(i,) for i in ids])
    conn.execute("DELETE FROM clauses WHERE contract_id = ?", (contract_id,))
    conn.execute("DELETE FROM contracts WHERE id = ?", (contract_id,))
