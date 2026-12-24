"""Compilador bibliográfico universal (V11).

ingest     PDF → índice persistente (SQLite + FTS5): documento (SHA-256, licencia, edición), páginas con texto y
           procedencia, estructura (índice/TOC del PDF), tablas detectadas, páginas sin capa de texto (OCR).
retrieve   búsqueda selectiva con procedencia (documento · página · sección) y extractos breves: nunca se entrega
           un libro entero a un modelo; sólo los fragmentos necesarios.
curriculum estructura del libro → manifiesto maestro de serie (bysp.series/1) en estado «proposed», revisable y
           aprobable antes de producir. No copia texto extenso ni ilustraciones protegidas: sólo títulos, objetivos
           de aprendizaje y referencias de página.
"""
