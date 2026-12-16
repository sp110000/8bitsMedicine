"""Ingesta de documentos (PDF) con procedencia por página.

    python -m studio.biblio.ingest <pdf> --title "…" --license "CC BY 4.0" [--source-url …] [--edition …]
El PDF NO se copia al repositorio ni a git: sólo se indexa (texto por página para búsqueda local). El índice vive
en BYSP_STATE_DIR (por defecto output/v11/state/biblio.sqlite, fuera de git).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import time
from pathlib import Path

from ..config import ROOT

DB = Path(os.environ.get("BYSP_STATE_DIR", ROOT / "output" / "v11" / "state")) / "biblio.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  id TEXT PRIMARY KEY, title TEXT, authors TEXT, edition TEXT, license TEXT, source_url TEXT, pages INTEGER,
  bytes INTEGER, added REAL, meta TEXT
);
CREATE TABLE IF NOT EXISTS pages (
  doc TEXT, page INTEGER, label TEXT, chars INTEGER, needs_ocr INTEGER, tables INTEGER, images INTEGER, text_sha TEXT,
  PRIMARY KEY (doc, page)
);
CREATE TABLE IF NOT EXISTS sections (
  doc TEXT, idx INTEGER, level INTEGER, title TEXT, page_start INTEGER, page_end INTEGER, parent INTEGER,
  PRIMARY KEY (doc, idx)
);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(doc UNINDEXED, page UNINDEXED, section UNINDEXED, text,
  tokenize = 'unicode61 remove_diacritics 2');
"""


def connect(path=None):
    p = Path(path or DB); p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p); c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _clean(t):
    t = t.replace("­", "").replace("\r", "")
    t = re.sub(r"-\n(?=[a-záéíóúñ])", "", t)            # guiones de corte de línea
    return re.sub(r"[ \t]+", " ", t)


def _units(text, size):
    """Párrafos; si la página no los separa con líneas en blanco (PDF maquetados), líneas; nada mayor que `size`."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if len(paras) <= 1:
        paras = [ln.strip() for ln in text.split("\n") if ln.strip()]
    for p in paras:
        while len(p) > size:                               # corte en fin de frase cuando lo hay
            k = max(p.rfind(". ", 0, size), p.rfind("; ", 0, size))
            k = k + 1 if k > size // 3 else size
            yield p[:k].strip(); p = p[k:].strip()
        if p:
            yield p


def _chunks(text, size=1400, overlap=150):
    buf = ""
    for p in _units(text, size):
        if len(buf) + len(p) + 1 > size and buf:
            yield buf
            tail = buf[-overlap:]; sp = tail.find(" ")
            buf = (tail[sp + 1:] if sp >= 0 else tail) + " " + p
        else:
            buf = (buf + "\n" + p) if buf else p
    if buf:
        yield buf


def rechunk(doc, db=None, size=1400, overlap=150):
    """Re-fragmenta un documento ya indexado a partir del texto guardado (sin reabrir el PDF): migración de índices
    creados con el fragmentador anterior (una página = un fragmento cuando el PDF no separa párrafos)."""
    c = connect(db)
    d = c.execute("SELECT id FROM documents WHERE id LIKE ?", (doc + "%",)).fetchone()
    if not d:
        raise ValueError(f"documento no indexado: {doc}")
    rows = c.execute("SELECT page, section, text FROM chunks WHERE doc=? ORDER BY rowid", (d["id"],)).fetchall()
    pages = {}
    for r in rows:                                         # reconstruye el texto por página (sin el solapamiento)
        pg = int(r["page"]); prev = pages.get(pg)
        pages[pg] = (r["section"], r["text"] if prev is None else prev[1] + "\n" + r["text"][overlap:])
    c.execute("BEGIN"); c.execute("DELETE FROM chunks WHERE doc=?", (d["id"],)); n = 0
    for pg in sorted(pages):
        sec, txt = pages[pg]
        for ch in _chunks(txt, size, overlap):
            c.execute("INSERT INTO chunks(doc, page, section, text) VALUES(?,?,?,?)", (d["id"], pg, sec, ch)); n += 1
    c.execute("COMMIT"); c.close()
    return {"doc": d["id"], "pages": len(pages), "chunks": n}


def ingest(pdf, title=None, license=None, source_url=None, edition=None, authors=None, db=None, log=print,
           detect_tables=True, max_pages=None):
    import pymupdf
    pdf = Path(pdf); sha = file_sha(pdf)
    c = connect(db)
    if c.execute("SELECT 1 FROM documents WHERE id=?", (sha,)).fetchone():
        log(f"ya indexado (SHA-256 idéntico): {sha[:12]}")
        return {"doc": sha, "duplicate": True}
    t0 = time.time()
    d = pymupdf.open(pdf)
    n = d.page_count if max_pages is None else min(d.page_count, max_pages)
    meta = d.metadata or {}
    toc = d.get_toc(simple=True)                          # [[nivel, título, página(1-based)], …]
    secs = []
    for i, (lvl, ttl, pg) in enumerate(toc):
        parent = next((j for j in range(len(secs) - 1, -1, -1) if secs[j]["level"] < lvl), None)
        secs.append({"idx": i, "level": lvl, "title": ttl.strip(), "page_start": pg, "parent": parent})
    for i, s in enumerate(secs):                          # fin = inicio de la siguiente sección de nivel ≤
        nxt = next((t["page_start"] for t in secs[i + 1:] if t["level"] <= s["level"]), d.page_count + 1)
        s["page_end"] = max(s["page_start"], nxt - 1) if nxt > s["page_start"] else s["page_start"]
    def section_at(pg):
        best = None
        for s in secs:
            if s["page_start"] <= pg <= s["page_end"] and (best is None or s["level"] >= best["level"]):
                best = s
        return best["idx"] if best else None
    seen_text = set(); stats = {"pages": 0, "needs_ocr": 0, "tables": 0, "dup_pages": 0, "chunks": 0}
    c.execute("BEGIN")
    for i in range(n):
        p = d[i]; pg = i + 1
        txt = _clean(p.get_text("text"))
        chars = len(txt.strip())
        tables = 0
        if detect_tables and chars > 200:
            try:
                tables = len(p.find_tables().tables)
            except Exception:
                tables = 0
        imgs = len(p.get_images(full=False))
        tsha = hashlib.sha256(re.sub(r"\s+", " ", txt).strip().encode()).hexdigest()
        needs_ocr = int(chars < 40 and imgs > 0)
        c.execute("INSERT INTO pages VALUES(?,?,?,?,?,?,?,?)", (sha, pg, p.get_label() or str(pg), chars, needs_ocr, tables, imgs, tsha))
        stats["pages"] += 1; stats["needs_ocr"] += needs_ocr; stats["tables"] += tables
        if tsha in seen_text and chars > 0:
            stats["dup_pages"] += 1; continue              # páginas repetidas (p. ej. en blanco o duplicadas)
        seen_text.add(tsha)
        sec = section_at(pg)
        for ch in _chunks(txt):
            c.execute("INSERT INTO chunks(doc, page, section, text) VALUES(?,?,?,?)", (sha, pg, sec, ch)); stats["chunks"] += 1
        if pg % 200 == 0:
            log(f"  {pg}/{n} páginas")
    for s in secs:
        c.execute("INSERT INTO sections VALUES(?,?,?,?,?,?,?)", (sha, s["idx"], s["level"], s["title"], s["page_start"], s["page_end"], s["parent"]))
    c.execute("INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?,?)",
              (sha, title or meta.get("title") or pdf.stem, authors or meta.get("author"), edition, license, source_url,
               d.page_count, pdf.stat().st_size, time.time(), json.dumps({"pdf_meta": meta, "indexed_pages": n, "stats": stats,
                                                                           "ocr_available": bool(shutil.which("tesseract"))}, ensure_ascii=False)))
    c.execute("COMMIT"); c.close()
    stats.update({"doc": sha, "sections": len(secs), "seconds": round(time.time() - t0, 1)})
    log(f"indexado {pdf.name}: {stats}")
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bysp-ingest")
    ap.add_argument("pdf"); ap.add_argument("--title"); ap.add_argument("--license"); ap.add_argument("--source-url")
    ap.add_argument("--edition"); ap.add_argument("--authors"); ap.add_argument("--db"); ap.add_argument("--max-pages", type=int)
    ap.add_argument("--no-tables", action="store_true")
    o = ap.parse_args(argv)
    print(json.dumps(ingest(o.pdf, o.title, o.license, o.source_url, o.edition, o.authors, o.db, detect_tables=not o.no_tables,
                            max_pages=o.max_pages), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
