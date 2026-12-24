# VideoScope Studio

Producción audiovisual y científica con ejecución local, código abierto y sin API de pago. Rama única: `Main`.

- **Editor y motor audiovisual:** [`VIDEOSCOPE_STUDIO.md`](VIDEOSCOPE_STUDIO.md)
- **Conectar Anticristo y otras IA:** [`docs/CONECTAR_IA.md`](docs/CONECTAR_IA.md)
- **Modelos y licencias:** [`docs/MODELOS.md`](docs/MODELOS.md)
- **Motor médico BySP (V11), Génesis y versiones anteriores:** a continuación
- **La llave (V4–V8):** [`bysp/`](bysp/)
- **Ramas consolidadas y cómo recuperarlas:** `docs/respaldo/RAMAS_2026-12-24.tsv` y `tools/restaurar_ramas.sh`

---

# BySP Studios — V11 (en desarrollo): estudio científico cinematográfico autónomo

> **BySP Studios** (antes *8bitsMedicine*). Identificadores: `BySP Studios` · `BySPStudios` · `bysp-studios`.
> Los nombres antiguos siguen funcionando como alias (`8bm://`, `BITS_TOKEN`, el notebook `8bitsMedicine_Studio_Colab.ipynb`).
> Detalle: [`docs/v11/MIGRACION_IDENTIDAD.md`](docs/v11/MIGRACION_IDENTIDAD.md).

**Estado V11:** la máquina de producción existe y está probada; la capacidad industrial (300 Shorts / 14 días) aún
**no** está demostrada: se mide con pilotos progresivos 3 → 10 → 30 → 100 → 300. Estado y cifras medidas:
[`docs/v11/ESTADO.md`](docs/v11/ESTADO.md) · informe: [`docs/v11/INFORME_V11.md`](docs/v11/INFORME_V11.md) ·
guía para agentes: [`CLAUDE.md`](CLAUDE.md).

| Pieza V11 | Dónde |
|---|---|
| Manifiestos declarativos versionados (`bysp.shot/1`, `bysp.episode/1`, `bysp.series/1`) con JSON Schema | `data/schemas/v11/`, `studio/production/manifest.py` |
| Compilador de episodios → plan de trabajos; cola persistente SQLite (WAL, arrendamientos, reintentos); caché CAS | `studio/production/` |
| Mundos V11 (IR biológico separado del render) | `studio/worlds/` (`kinesin_transport`, `trunk_cross_section`, `pgc_microenvironment`, `cell_landscape`, `cine3d_compose`) |
| Render SDF PBR (perfil CINEMATIC), capa de rótulos separada del máster, adaptador Cycles (MASTER), microscopía simulada (MICROSCOPY) | `studio/render/` |
| Biblioteca molecular con procedencia y licencia (PDB/UniProt) | `studio/molecular/`, `data/molecular/` |
| Ingesta bibliográfica con procedencia + recuperación selectiva + compilador de temario | `studio/biblio/` |

```bash
python3 -m studio.production validate projects/bysp/kinesina/prueba_F_animacion.shot.json
python3 -m studio.production compile  projects/bysp/piloto/KIN-01.episode.json --quality draft
python3 -m studio.production enqueue  projects/bysp/piloto/KIN-0*.episode.json --quality draft --batch piloto
python3 -m studio.production work --max 20          # trabajador local (sin nube, sin coste)
python3 -m studio.production status --batch piloto
python3 -m studio.biblio.ingest libro.pdf --license "CC BY 4.0" --title "…"   # índice local, nunca se publica
python3 -m pytest tests/test_v11_*.py -q
```

Todo lo anterior a V11 se conserva intacto (motores V5–V8.1, BioScene, cine3d, MCP, Drive).

---

# Studio V8.1.3 (8bitsMedicine), listo para producción

**Estado: listo para producir episodios.** Look por defecto *Cinematic Atlas*. El mismo motor funciona en Colab
gratuito, CPU, GPU dedicada o servidor (`profile: "auto"`). Los planes 3D admiten narración Kokoro con subtítulos,
y las piezas completas se guardan solas en Google Drive (mismo mecanismo verificado de V7.3/V8.1.1).
Identidad corporativa (marca de agua + cierre) automática: [`docs/MARCA.md`](docs/MARCA.md).
Capacidades para ChatGPT, Claude y cualquier cliente MCP: [`docs/MCP_CAPACIDADES.md`](docs/MCP_CAPACIDADES.md).
Notebook: `BySPStudios_Colab.ipynb` (el nombre antiguo `8bitsMedicine_Studio_Colab.ipynb` se mantiene como alias).

---

# 8bitsMedicine Studio V8.1 — Cinematic Production Readiness

**V8.1** añade el motor 3D `cine3d` (trazado de rayos SDF en GLSL vía ModernGL, GPU o CPU) con identidad píxel
nativa, una biblioteca anatómica **componible** por escalas (molecular → organismo), un **lenguaje de dirección**
(plan de rodaje JSON: tipo de plano, cámara 3D, cortes animados, mecanismos biológicos, rótulos 3D, transiciones
multiescala) con informe explícito de capacidades faltantes, render reanudable por PNG máster + H.264 (opcional 4K),
6 operaciones MCP nuevas y la prueba de aceptación real de Drive en dos fases. Informe: [`docs/V8.1.md`](docs/V8.1.md).

```bash
PYTHONPATH=. python3 -c "import json;from studio.cine3d.director import render_plan;\
render_plan(json.load(open('samples/v81_multiescala/plan.json')),'output/v81',look='atlas')"
python tools/compare_engines.py      # 2.5D vs cine3d vs Blender (mismo sujeto)
python tools/stability3d.py          # estabilidad temporal del 3D
python tools/mcp_acceptance.py --render   # cliente MCP SIMULADO (no sustituye la prueba con ChatGPT)
```

---

# 8bitsMedicine Studio V8 — Biomedical Cinematic Engine

**V8** añade el motor cinematográfico de píxel (`engine: "cine"`, BioScene 2.1): geometría anatómica procedural,
sombreado diferido con luz, oclusión y materiales en paleta, simulación de agentes con fidelidad declarada,
cámara con Bézier/dolly/seguimiento, 540×960 ×2 con texto en la misma rejilla, persistencia en Google Drive
verificada por API y 12 operaciones MCP nuevas. Informe con mediciones: [`docs/V8.md`](docs/V8.md) ·
demo: `samples/ep01_v8/` · limitaciones: [`docs/v8/LIMITACIONES.md`](docs/v8/LIMITACIONES.md).

```bash
python -m studio projects/v8/embriologia_ep01_cgp.cine.json        # EP01 V8: voz Kokoro + render + QA
python -m studio validate projects/v8/embriologia_ep01_cgp.cine.json
PYTHONPATH=. python3 tools/compare_versions.py A.mp4:A_tl.json:A B.mp4:B_tl.json:B --out comparativa
```

Los proyectos V6/V7 (BioScene 0.1/2.0, MKR, remaster) siguen funcionando con el motor anterior.

---


**Motor de simulación biológica, dirección cinematográfica y animación médica procedural en pixel art.**
Un archivo **BioScene** (JSON) describe mundos anatómicos, células, comportamientos, cámara y narración; el motor genera voz neuronal, alinea palabras, simula y renderiza el video 1080×1920 · 30 fps · 60 s, y ejecuta control de calidad.

```bash
python -m studio projects/embriologia_ep01_cgp.bioscene.json            # final + QA → output/<slug>/
python -m studio projects/embriologia_ep01_cgp.bioscene.json --preview  # rápido 540×960·15 fps
python -m studio validate projects/embriologia_ep01_cgp.bioscene.json
python -m studio frame projects/embriologia_ep01_cgp.bioscene.json 30 -o f.png
python -m studio library -o biblioteca.png                               # catálogo + sprites
python tests/test_engine.py && python tests/test_studio.py
```
- EP01 remasterizado: `samples/ep01_cgp_v6/` (MP4, MP3, SRT, timeline, BioScene, QA, hoja de contacto, biblioteca).
- Documentación: [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md) · [`docs/BIOSCENE_DSL.md`](docs/BIOSCENE_DSL.md) · [`docs/MATEPAD.md`](docs/MATEPAD.md) · [`docs/REFERENCIA_VISUAL_Y_HOJA_DE_RUTA.md`](docs/REFERENCIA_VISUAL_Y_HOJA_DE_RUTA.md)
- Servidor protegido por token (`BITS_TOKEN` o aleatorio impreso al arrancar).
- Voz predeterminada: **`kokoro:em_alex`** (masculina natural). Sin música ni efectos por defecto.

---
## Motor de voz y formato clásico (V5, conservado)

Fábrica audiovisual médica **100 % gratuita y de código abierto**: guion → voz neuronal → video vertical 1080×1920 · 30 fps · 60 s, operable desde una tablet vía Google Colab.

## Arranque rápido
- **Tablet / Colab:** abre `8bitsMedicine_Studio_Colab.ipynb` en Colab → ejecuta las celdas → abre el enlace `trycloudflare.com` en la MatePad.
- **Local:**
  ```bash
  pip install -r requirements.txt && python tools/download_models.py
  python -m studio projects/celulas_germinales.json     # → output/<slug>/{video.mp4, narracion.wav/.mp3, subtitulos.srt, timeline.json}
  python -m studio say "Texto a narrar" -o voz          # → voz.wav, voz.mp3, voz.json (marcas)
  python -m studio serve --port 8000                    # interfaz PWA
  python tests/test_studio.py
  ```

## Evaluación de motores de voz (medida, no supuesta)
Texto de prueba sobre células germinales primordiales; inteligibilidad medida transcribiendo con Whisper-small (WER = palabras mal reconocidas). RTF = segundos de cómputo por segundo de audio en CPU de 4 núcleos.

| Motor · voz | Licencia | WER | RTF | Veredicto |
|---|---|---|---|---|
| **Kokoro-82M · em_alex (es-419)** | Apache-2.0 | **0–3 %** | 0.25 | **Predeterminada.** Natural, pronuncia bien la terminología |
| Kokoro-82M · em_santa | Apache-2.0 | 0–3 % | 0.20 | Alternativa más grave |
| Piper · es_MX-ald | Unlicense (modelo) / GPL-3 (paquete) | 6–22 % (variable) | 0.07 | Respaldo rápido; opcional |
| Piper · es_MX-claude-high / es_ES-davefx | Apache-2.0 / CC0 | 6–8 % | 0.03 | Descartadas (calidad similar, davefx es acento español) |
| Edge TTS · es-CO-GonzaloNeural | Propietaria, sin licencia comercial | — | — | Única voz colombiana real, pero **no abierta**: sólo opcional para pruebas. No pudo probarse aquí (requiere WebSocket) |

Decisiones clave:
- `lang="es-419"` en Kokoro activa el **seseo latinoamericano** (θ→s). eSpeak-NG sólo se usa como fonemizador, nunca como voz.
- No existe hoy una voz masculina colombiana abierta de calidad. El camino es un **fine-tune propio** (ver hoja de ruta).
- Muestras en `samples/` (incluye el video de demostración).

## Arquitectura
```
projects/*.json ─► textnorm (siglas, unidades, ordinales, léxico médico)
                 ─► tts (Kokoro | Piper | Edge) frase a frase → marcas temporales exactas
                 ─► narration (ajuste automático a 60 s: acelera ≤1.3× o reparte pausas + cierre)
                 ─► audio (WAV 24 kHz PCM16, MP3 −16 LUFS)   ─► SRT + timeline.json
                 ─► video (Pillow → stdin FFmpeg, H.264 CRF20 + AAC −14 LUFS, faststart)
server.py (stdlib, sin dependencias) ◄── web/ PWA instalable, táctil, borradores en localStorage
```
Sincronización: cada frase se sintetiza por separado; su duración real define su inicio/fin. Las viñetas aparecen al iniciar su frase; los subtítulos resaltan palabra a palabra (estimado por caracteres).

### Formato de proyecto
```json
{"title": "...", "voice": "kokoro:em_alex", "duration": 60, "speed": 1.0, "fit": true,
 "theme": {"accent": "#34e8c4"}, "cta": "...",
 "scenes": [{"heading": "...", "text": "narración", "bullets": ["..."], "image": "ruta/opcional.png"}]}
```
Léxico de pronunciación ampliable en `projects/lexicon.json` (`{"SIGLA": "cómo se lee"}`).

## Rendimiento medido
Video de 60 s completo: **≈33 s** en CPU de 4 núcleos (audio 11 s + render 22 s). Colab gratuito (2 vCPU): estimado ~1 min.

## Hoja de ruta
1. **Voz colombiana propia**: grabar ~1 h de un narrador colombiano con consentimiento → fine-tune de Piper/StyleTTS2 en Colab → voz exclusiva y con derechos claros.
2. Diagramas generados por código (SVG/Pillow) para anatomía y vías de señalización.
3. Generación de guiones desde apuntes/fuentes con revisión médica obligatoria.
4. Cola de lotes y publicación programada.

## Voces de personaje
| Clave | Estilo | Base | Postproducción |
|---|---|---|---|
| `narrador_es` | Narrador documental castellano, grave y pausado | Kokoro em_santa, fonética `es` (España), 0.94× | −2 semitonos con formantes preservados, graves +4 dB, presencia 3 kHz, compresión de locutor |
| `ia_femenina` | IA femenina serena con brillo sintético | Kokoro ef_dora, `es`, 0.97× | chorus leve, brillo 6 kHz, sala corta, compresión |
| `narrador_es_piper` / `ia_femenina_piper` | Alternativas | Piper davefx (CC0) / sharvard F (CC-BY-3.0: citar «Sharvard corpus») | iguales |

Son **arquetipos de estilo**, no clones: no se imita la voz de actores de doblaje reales (requeriría su consentimiento). Los efectos no cambian la duración, así que la sincronización se mantiene. Ajusta los filtros en `studio/tts.py → FX`.
Muestras: `samples/voces/`.
