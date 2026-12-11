# Continuidad de 8bitsMedicine Studios (entre IAs)

Actualizado: 2026-12-10 · Rama activa: `ccr-2fb3f87a-pvsg8a` (base `2f894a5`, V8.1.3)
Prompt maestro vigente: [`docs/PROMPT_MAESTRO.md`](PROMPT_MAESTRO_V8.2.md) (resumen; el texto íntegro lo conserva Santiago Polo, MD)

## Estado
- Serie oficial: **Embriología** (60 episodios, 13 unidades). Producción actual: **EP01 — Células germinales primordiales** (Modo G).
- Proyecto EP01: `projects/embriologia/ep01/` (proyecto.json, guion_medico.md, matriz_evidencia.json, referencias.json).
- Estado EP01: proyecto validado (0 capacidades faltantes) → previsualización revisada y corregida → render definitivo en curso
  en un contenedor de Claude Code en la nube (llvmpipe, CPU, igual que Colab). Pendiente: auditoría, Drive, aprobación médica.

## Capacidades verificadas en esta sesión
- cine3d + Kokoro (em_alex) funcionan fuera de Colab (Claude Code en la nube): `pip install -r requirements.txt`, `apt-get install libegl1`, `python tools/download_models.py kokoro` y `voices`.
- 41 pruebas (test_v81, test_v812, test_brand) aprobadas aquí.
- Recurso nuevo: entidad `allantois` (embrionaria, esquemática) en `studio/cine3d/library.py`.

## Decisiones científicas EP01
- No se afirma origen en el saco vitelino; especificación ~2.ª semana en amnios naciente/epiblasto posterior (evidencia en primates, Sasaki 2016).
- SCF–KIT rotulado como evidencia principalmente murina. Tumores extragonadales: «se propone».
- DOI de Tang 2015 (Cell) pendiente de verificar.

## Reglas de la serie
- Duración: la que exija el contenido, máximo 3 min (Shorts). Entrega: MP4 original sin recomprimir por la conversación + Drive privado (conector autorizado por el usuario).

## Identidad corporativa
- v1.1 (2026-12-11): marca de agua animada 8BM por defecto (`docs/MARCA.md`). Aprobada por Santiago Polo, MD (2026-12-11) como identidad predeterminada de todas las asignaturas y de los 60 episodios de Embriología.
- EP01: la marca se compone en ffmpeg sobre los PNG máster limpios → se puede rehacer con la marca nueva sin re-renderizar el 3D.

## Pendiente
1. Auditar el MP4 de EP01; persistir en Drive (conector de Google Drive o Colab).
2. Aprobación médica de Santiago Polo, MD. Luego EP02 — Teoría de los cromosomas y la herencia.
