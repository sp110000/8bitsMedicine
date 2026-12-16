"""Recuperación selectiva con procedencia. Devuelve extractos breves (≤ `max_chars`) con documento, página y sección:
lo justo para documentar una afirmación o preparar un guion, sin reproducir el libro."""
from __future__ import annotations

import re

from .ingest import connect


def _fts_query(q):
    words = [w for w in re.findall(r"[\wáéíóúñü-]+", q.lower()) if len(w) > 2]
    return " OR ".join(f'"{w}"' for w in words) if words else '""'


def search(q, k=8, doc=None, max_chars=320, db=None):
    c = connect(db)
    sql = ("SELECT chunks.doc, chunks.page, chunks.section, snippet(chunks, 3, '«', '»', ' … ', 40) AS snip, bm25(chunks) AS score "
           "FROM chunks WHERE chunks MATCH ?" + (" AND chunks.doc = ?" if doc else "") + " ORDER BY score LIMIT ?")
    rows = c.execute(sql, (_fts_query(q), doc, k) if doc else (_fts_query(q), k)).fetchall()
    out = []
    for r in rows:
        sec = c.execute("SELECT title FROM sections WHERE doc=? AND idx=?", (r["doc"], r["section"])).fetchone() if r["section"] is not None else None
        d = c.execute("SELECT title, license FROM documents WHERE id=?", (r["doc"],)).fetchone()
        lab = c.execute("SELECT label FROM pages WHERE doc=? AND page=?", (r["doc"], r["page"])).fetchone()
        out.append({"doc": r["doc"][:12], "title": d["title"], "license": d["license"], "page": r["page"],
                    "page_label": lab["label"] if lab else None, "section": sec["title"] if sec else None,
                    "excerpt": r["snip"][:max_chars], "score": round(r["score"], 3)})
    c.close()
    return out


def outline(doc, max_level=3, db=None):
    c = connect(db)
    rows = c.execute("SELECT idx, level, title, page_start, page_end FROM sections WHERE doc LIKE ? AND level<=? ORDER BY idx",
                     (doc + "%", max_level)).fetchall()
    c.close()
    return [dict(r) for r in rows]


def section_text(doc, idx, max_chars=6000, db=None):
    """Texto de UNA sección (para un guion concreto), truncado: nunca el documento completo."""
    c = connect(db)
    s = c.execute("SELECT * FROM sections WHERE doc LIKE ? AND idx=?", (doc + "%", idx)).fetchone()
    if not s:
        return None
    rows = c.execute("SELECT page, text FROM chunks WHERE doc=? AND CAST(page AS INTEGER) BETWEEN ? AND ? ORDER BY rowid",
                     (s["doc"], s["page_start"], s["page_end"])).fetchall()
    c.close()
    txt = "\n".join(r["text"] for r in rows)
    return {"section": s["title"], "pages": [s["page_start"], s["page_end"]], "text": txt[:max_chars], "truncated": len(txt) > max_chars}
