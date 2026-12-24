# CLAUDE.md — BySP Studios (antes 8bitsMedicine)

Estudio científico cinematográfico: manifiestos declarativos → render CGI → QA → Shorts médicos.
Director científico: Santiago Polo, MD. Idioma de trabajo: español. Estado vivo y siguiente paso: `docs/v11/ESTADO.md`.

## Reglas que no se negocian
- Prioridad: exactitud científica > fidelidad anatómica > coherencia biológica > pedagogía > realismo > cine > continuidad > autonomía > coste > rendimiento.
- Sin gasto: nada de suscripciones, APIs de pago, render facturado, pruebas que se conviertan en cobro. Ante riesgo de coste, parar y preguntar.
- Nunca ejecutar código generado por un LLM: los backends solo aceptan manifiestos validados por JSON Schema (`data/schemas/v11/`).
- No tocar narraciones canónicas ni producciones aprobadas sin autorización. No reescribir historial git. Privado por defecto.
- No publicar libros, credenciales ni entregables. Libros: solo índice local (`~/bysp_cache`), nunca en el repo.
- No inventar cifras: toda medida en docs sale de una ejecución real (indicar si hubo contención de CPU).
- Producciones nuevas: el mecanismo biológico es geometría 3D animada con cámara 3D; las capas 2D solo para rótulos/subtítulos/gráficos.
  `Vista`/`vista_img`/`emb3d` (compositor 2D) no se usan. EP06–EP13 en 2D = experimentales; producción bloqueada hasta que el director
  apruebe el estándar visual 3D (`data/estandar/capitulo01_estado.json`, `docs/v11/AUDITORIA_2D.md`).
- **Originalidad audiovisual (permanente):** cada episodio tiene producción audiovisual propia, diseñada para la frase del guion.
  Se reutilizan modelos 3D, materiales, mecanismos, estructuras, motores, componentes de infografía, iluminación y cámaras como
  biblioteca. Prohibido por defecto entre episodios: secuencias ya renderizadas, animaciones idénticas, composiciones casi iguales,
  la misma trayectoria de cámara sobre el mismo sujeto, o escenas cambiadas solo de color, rótulo, recorte o velocidad.
  Excepción: razón pedagógica explícita (recapitulación, comparación), declarada en `notes.reuso = {de, razon}` (manifiesto) o
  `reuso` (plan del Director) y listada en el informe. Antes de entregar: `python3 -m studio.production.originalidad verificar NN`
  (registro histórico `data/registro/planos.jsonl`); `cap01_entrega.py` bloquea si hay repeticiones no declaradas.
  Abaratar el cómputo no justifica repetir imagen.
- **Ritmo de comprensión (permanente, sustituye a «1,5–3 s»; directriz del 2026-12-18):** cada plano dura lo necesario
  para que un espectador atento lo entienda: mínimo 3 s; con texto en pantalla, 2 s + 1 s por cada 2,5 palabras; los mecanismos
  se dejan ver completos; más de 8 s solo con `justificacion`. Media orientativa 4,5 s. Cada corte aporta información nueva.
  El Director lo mide (`report["ritmo"]`, `director.ritmo`).
- **Diversidad audiovisual (permanente):** estilo documental (referencias: DW, BBC, National Geographic) con identidad BySP. El Director
  elige por frase del guion entre CGI biomédico, reconstrucción anatómica, cortes histológicos 3D, animación celular/molecular,
  infografías, gráficas, cronologías, diagramas de mecanismo, mapas anatómicos, comparaciones/pantalla dividida, microscopía
  (auténtica con licencia compatible o simulada y rotulada) y motion graphics. No todo episodio es CGI de células. Gráficas
  cuantitativas: solo datos verificables (guion canónico o fuente citada); las conceptuales se rotulan «esquema cualitativo».
  Referencia de implementación: `scripts/pilotos_doc.py` (storyboard, infografías PIL, montaje, storyboard PNG/MD).
  El detector de originalidad es un mínimo, no garantía de calidad cinematográfica.
- Hipótesis (p. ej. migración de CGP humanas) se rotulan como hipótesis; colores convencionales se declaran en pantalla.

## Mapa
- `studio/production/` manifiestos, compilador, cola SQLite (WAL, arrendamientos), CAS, QA. CLI: `python3 -m studio.production …`
- `studio/worlds/` mundos V11 (IR biológico; registro con `sources=` para el hash por mundo).
- `studio/render/` `scenegen.py` (compilador SDF→GLSL: `nest`, `bound`, `molfield`, `actin`), `sdf_pbr.py`, `shot.py`
  (hash de contenido, máster sin rótulos), `layers.py` (rótulos por idioma), `cycles.py` (MASTER), `microscopy.py`.
- `studio/molecular/` PDB/UniProt con procedencia; `studio/biblio/` ingesta + recuperación + temario.
- Legado intacto: `studio/cine3d/`, `studio/cine/`, `studio/engine/`, BioScene, MCP (`studio/mcp.py`), Drive (`studio/storage.py`).
- Specs de prueba: `projects/bysp/{kinesina,ep06,estilo,piloto,series}/`. Salidas: `output/` (ignorado por git).

## Trampas conocidas
- Niebla en unidades de escena: escalar `fog_density` al tamaño (nm vs µm). `far` por defecto = FEATURE·400: fijarlo en escenas grandes.
- `molfield`: `rmax ≤ 0.26·cell`, ≤ 20 campos; las máscaras se evalúan en el centro de cada molécula.
- La fuente aprobada no tiene α β µ ≈ ²: los tests comprueban glifos de rótulos (`≈` → «aprox.»).
- El hash de un plano incluye solo el código de su mundo: tocar un mundo invalida solo sus planos.
- Materiales nuevos: `studio/cine3d/looks.py` (NAMES, al final) + `data/materials/bio_pbr.json` con `basis` declarado.

## Pruebas
`python3 -m pytest tests/test_v11_*.py -q` (rápidas) · suite completa `python3 -m pytest tests -q` (lenta, usa GL por CPU).
Commits: mensajes en español, identificables por área («V11 núcleo», «V11 EP06», …), en `Main` (rama única).

## VideoScope Studio
Editor en `docs/` (una sola fuente web: `estudio.js`, `estudio.css`, `index.html`), rutas en `studio/vsapi.py`, exportación en `studio/exportacion.py`,
voz con fonemas en `studio/interpretacion.py`, actores privados en `studio/actores.py`, modelos y Kaggle en `studio/generation/`. Estado y límites: `VIDEOSCOPE_STUDIO.md`.
- IA: `studio/ia.py` (`ACCIONES`) y `ACTIONS` en `docs/estudio.js` son la misma lista cerrada; `tests/test_ia.py` comprueba que coinciden.
- `draw()` sirve al visor y a la exportación (motor y navegador): no crear un segundo dibujo. Los clips se leen con `reader()` de `docs/lib/exportar.js`, no con `currentTime`.
- Voces de la web en `docs/lib/`: catálogo, emociones y visemas deben coincidir con `tts.py` e `interpretacion.py` (`tests/test_web.py`). Archivo nuevo del editor → `EDITOR` en `studio/server.py`.
- Novelas: `studio/novela.py` (planificador, etapas, montaje), esquema `data/schemas/novela.schema.json`, cuadernos `studio/generation/kaggle/{claves,video}.py`, guía `docs/NOVELAS.md`. El id de un plano es la huella de su contenido: cambiar los textos de `planificar` obliga a regenerar imágenes ya hechas.
- Un modelo solo pasa a «probado» en `registro.py` tras una ejecución real de extremo a extremo.
- Prueba obligatoria al tocar el editor: `PYTHONPATH=. python tests/videoscope_e2e.py` y `tests/videoscope_web_e2e.py` (web sin motor).
