"""Clause-aware chunking: split contract PDF text on its numbered structure.

Recognised structure (works for the synthetic contracts and most numbered contracts):
    "7. LIMITATION OF LIABILITY"   -> section heading (number + UPPERCASE title)
    "ARTICLE 7 - LIABILITY"        -> section heading
    "7.1 Cap on Liability. text"   -> clause (sub-clause) start
Each clause becomes one chunk. A section with no numbered sub-clauses becomes a
single chunk. Text before the first section becomes a "Preamble" chunk.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

SECTION_RE = re.compile(r"^(?:ARTICLE\s+)?(\d{1,2})[.)]?\s*[-–:]?\s+([A-Z][A-Z0-9 ,&/'()\-]{2,80})$")
CLAUSE_RE = re.compile(r"^(\d{1,2})\.(\d{1,2})[.)]?\s+(.*)$")
CLAUSE_TITLE_RE = re.compile(r"^([A-Z][A-Za-z0-9 ,&/'()\-]{1,60})\.\s+(.*)$")
FOOTER_RE = re.compile(r"\bPage\s+\d+(\s+of\s+\d+)?\s*$", re.IGNORECASE)
END_RE = re.compile(r"^IN WITNESS WHEREOF", re.IGNORECASE)


@dataclass
class Chunk:
    section_num: str
    section_title: str
    clause_num: str
    clause_title: str
    page: int
    lines: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.lines)).strip()


@dataclass
class ParsedContract:
    title: str
    pages: int
    effective_date: str
    parties: str
    chunks: list[Chunk]


def _page_lines(path: Path) -> list[tuple[int, str]]:
    reader = PdfReader(str(path))
    out: list[tuple[int, str]] = []
    for page_no, page in enumerate(reader.pages, start=1):
        for raw in (page.extract_text() or "").splitlines():
            line = raw.strip()
            if not line or (FOOTER_RE.search(line) and len(line) < 120):
                continue
            out.append((page_no, line))
    return out


def parse_contract(path: Path) -> ParsedContract:
    lines = _page_lines(path)
    n_pages = max((p for p, _ in lines), default=1)

    title = next((l for _, l in lines if l.isupper() and len(l) > 5), path.stem)
    full_text = " ".join(l for _, l in lines)
    date_m = re.search(r"Effective Date:?\s*([A-Z][a-z]+ \d{1,2}, \d{4})", full_text) or \
        re.search(r"as of ([A-Z][a-z]+ \d{1,2}, \d{4})", full_text)
    parties = re.findall(r"([A-Z][A-Za-z&\-]*(?: [A-Z][A-Za-z&\-]*)*,? (?:Inc\.|LLC|Ltd\.|GmbH|Co\.|Corporation))", full_text[:1500])
    seen: list[str] = []
    for p in parties:
        p = re.sub(r"^(between|and|by)\s+", "", p.strip())
        if p not in seen:
            seen.append(p)

    chunks: list[Chunk] = []
    current = Chunk("0", "PREAMBLE", "0", "Preamble", lines[0][0] if lines else 1)
    section_num, section_title = "0", "PREAMBLE"

    for page, line in lines:
        if END_RE.match(line):
            break
        sec = SECTION_RE.match(line)
        if sec and int(sec.group(1)) == int(section_num) + 1:
            chunks.append(current)
            section_num, section_title = sec.group(1), sec.group(2).strip()
            current = Chunk(section_num, section_title, section_num, section_title.title(), page)
            continue
        cl = CLAUSE_RE.match(line)
        if cl and cl.group(1) == section_num and section_num != "0":
            chunks.append(current)
            rest = cl.group(3)
            t = CLAUSE_TITLE_RE.match(rest)
            clause_title, first = (t.group(1), t.group(2)) if t else ("", rest)
            current = Chunk(section_num, section_title, f"{cl.group(1)}.{cl.group(2)}",
                            clause_title, page, [first])
            continue
        current.lines.append(line)
    chunks.append(current)

    # Drop empty section-heading chunks that were immediately followed by clauses;
    # keep the title line out of the preamble.
    kept = [c for c in chunks if c.text]
    for c in kept:
        if c.section_num == "0" and c.lines and c.lines[0] == title:
            c.lines = c.lines[1:]
    return ParsedContract(
        title=title,
        pages=n_pages,
        effective_date=date_m.group(1) if date_m else "",
        parties="; ".join(seen[:4]),
        chunks=[c for c in kept if c.text],
    )
