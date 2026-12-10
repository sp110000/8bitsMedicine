# 8bitsMedicine Studio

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
