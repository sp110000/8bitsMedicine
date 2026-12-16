"""V11: ingesta bibliográfica, recuperación con procedencia y compilador curricular (PDF sintético, sin red)."""
import json

import pytest

pymupdf = pytest.importorskip("pymupdf")

from studio.biblio import curriculum, ingest, retrieve  # noqa: E402
from studio.production import manifest  # noqa: E402

BODY = ("Epithelial tissue covers body surfaces and lines cavities. The basement membrane anchors the epithelium "
        "to the underlying connective tissue. ") * 6


def _pdf(path):
    d = pymupdf.open()
    pages = [
        "Chapter 9 Tissues\nCHAPTER OBJECTIVES\nAfter studying this chapter, you will be able to:\n"
        "- Identify the main tissue types\n- Describe the basement membrane and its\nanchoring role\nIntroduction text.",
        "9.1 Epithelium\nLEARNING OBJECTIVES\nBy the end of this section, you will be able to:\n"
        "- Explain the structure of epithelial tissue\n- Distinguish tight junctions from gap junctions\n"
        "The epithelium is a sheet of cells.\n" + BODY,
        "9.2 Connective Tissue\n" + BODY.replace("Epithelial", "Connective"),
        "Key Terms\nbasement membrane: thin extracellular layer",
    ]
    for t in pages:
        p = d.new_page()
        p.insert_textbox(pymupdf.Rect(36, 36, 560, 800), t, fontsize=9)
    d.set_toc([[1, "Chapter 9 Tissues", 1], [2, "9.1 Epithelium", 2], [2, "9.2 Connective Tissue", 3], [2, "Key Terms", 4]])
    d.save(path)


@pytest.fixture()
def db(tmp_path):
    pdf = tmp_path / "libro.pdf"; _pdf(pdf)
    dbp = tmp_path / "biblio.sqlite"
    st = ingest.ingest(pdf, title="Libro de prueba", license="CC BY 4.0", db=dbp, log=lambda *a: None)
    return dbp, st


def test_ingest_dedupe_y_paginas(db, tmp_path):
    dbp, st = db
    assert st["pages"] == 4 and st["sections"] == 4 and st["chunks"] >= 4
    again = ingest.ingest(tmp_path / "libro.pdf", db=dbp, log=lambda *a: None)
    assert again["duplicate"] is True


def test_chunks_acotados_sin_lineas_en_blanco():
    txt = "\n".join(f"Line {i} of a laid-out page without blank lines between paragraphs." for i in range(200))
    ch = list(ingest._chunks(txt, size=500, overlap=60))
    assert len(ch) > 10 and max(len(c) for c in ch) <= 500 + 70


def test_busqueda_con_procedencia(db):
    dbp, st = db
    r = retrieve.search("basement membrane", k=3, db=dbp)
    assert r and all({"page", "section", "license", "excerpt"} <= set(x) for x in r)
    assert all(len(x["excerpt"]) <= 320 for x in r) and r[0]["license"] == "CC BY 4.0"
    sec = retrieve.section_text(st["doc"][:12], 1, max_chars=200, db=dbp)
    assert sec["truncated"] is True and len(sec["text"]) == 200


def test_rechunk_conserva_texto(db):
    dbp, st = db
    r = ingest.rechunk(st["doc"][:12], db=dbp, size=300, overlap=40)
    assert r["chunks"] > st["chunks"]
    assert retrieve.search("tight junctions", k=1, db=dbp)


def test_curriculo_objetivos_y_validacion(db):
    dbp, st = db
    s = curriculum.chapter_to_series(st["doc"][:12], r"^Chapter 9", "serie-test", "Histología", "T09", db=dbp)
    assert manifest.validate(json.loads(json.dumps(s)), "bysp.series/1") == []
    eps = [e for u in s["chapters"][0]["units"] for e in u["episodes"]]
    assert [e["title"] for e in eps] == ["9.1 Epithelium", "9.2 Connective Tissue"]          # sin «Key Terms»
    assert eps[0]["learning_objectives"] == ["Explain the structure of epithelial tissue",
                                             "Distinguish tight junctions from gap junctions"]
    assert s["chapters"][0]["learning_objectives"][1] == "Describe the basement membrane and its anchoring role"
    assert all(e["status"] == "proposed" and e["source_refs"][0]["license"] == "CC BY 4.0" for e in eps)
