# Integración con ChatGPT (director) — 8bitsMedicine Studio V7

ChatGPT dirige el episodio (ciencia, guion, puesta en escena); el estudio lo interpreta, genera la voz
neuronal Kokoro (gratuita, local), renderiza y devuelve el MP4. Sin APIs de generación de pago.

## Modalidades evaluadas
| Modalidad | Estado | Cuándo usarla |
|---|---|---|
| **Servidor MCP** (`/mcp`) | implementado y probado (JSON-RPC sobre HTTP) | ChatGPT con conectores personalizados / modo desarrollador: ChatGPT llama a las herramientas solo, sin copiar nada |
| **API REST** (`/api/v1/<operación>`) | implementado y probado | GPT personalizado con *Actions*, scripts, la PWA |
| **CLI / Python** (`python -m studio op …`, `studio.ops`) | implementado | Colab, depuración |
| **Importar proyecto** (JSON en la PWA o `/api/v1/upload`) | implementado | Cuando ChatGPT no tenga acceso a herramientas: entrega un `.json` y se sube desde la tablet |
| studio.historiasclinicas.net | **no verificado** (no tengo acceso a ese dominio desde aquí) | Puede alojar el estudio detrás de un proxy inverso HTTPS con el token; no hace falta tocar el motor |
| Proceso remoto gratuito | Colab gratuito + túnel HTTPS (p. ej. `cloudflared tunnel --url http://localhost:8000`, sin cuenta) | El token protege el motor; el túnel muere con la sesión |

ChatGPT necesita una URL **HTTPS pública**. En Colab: celda 3 → copia la URL MCP impresa
(`https://<túnel>/mcp/<token>`) → en ChatGPT: *Ajustes → Conectores → Crear* (modo desarrollador) → pega la URL,
autenticación «ninguna» (el token va en la ruta). No compartas esa URL: equivale a la contraseña.

## Operaciones (idénticas en MCP, REST y CLI)
| Operación | Argumentos | Devuelve |
|---|---|---|
| `list_voices` | — | voces; por defecto `kokoro:em_alex` (masculina natural). eSpeak nunca aparece |
| `preview_voice` | `text`, `voice?`, `speed?` (0.7–1.3) | MP3 de prueba |
| `validate_project` | `project` (objeto JSON o ruta) | `valid`, `problems` legibles, escenas, duración estimada, informe científico |
| `generate_narration` | `project` | `job_id` (voz + alineación por palabras) |
| `render_preview` | `project`, `t?`/`times?` | PNG de fotogramas (inmediato) |
| `render_video` | `project`, `quality` final/preview | `job_id` |
| `get_render_status` | `job_id` | `queued/running/done/error/interrupted` + progreso |
| `get_render_result` | `job_id`, `include_mp4_base64?` | URLs `/out/…` (MP4, MP3, SRT, hoja de contacto, QA) |

Las URLs `/out/…` requieren el token (`?token=`). Los trabajos se guardan en `output/jobs/`; si Colab se reinicia
quedan `interrupted` y relanzar `render_video` reaprovecha audio y segmentos.

## Formatos de proyecto que ChatGPT puede entregar
1. **Remaster de un vídeo original aprobado** (`"remaster": "1.0"`) — conserva íntegra la imagen original
   (no se sustituye por diapositivas ni sprites), elimina la voz antigua, genera la nueva y resincroniza cada
   escena (imagen intacta si cabe; si no, ralentización ≤ ×1.25 y, como último recurso, prolonga el último
   fotograma; el informe lo detalla). Puede tapar los subtítulos antiguos (`cover_box`) y quemar los nuevos.
   Ejemplo: `projects/remaster/embriologia_ep01_remaster.json`. Sube el original con
   `POST /api/v1/upload?name=ep01.mp4` (cuerpo = bytes) y usa `"source_video": "output/uploads/ep01.mp4"`.
2. **MKR 1.0** (`docs/MKR.md`) — episodio nuevo descrito como conocimiento; el compilador dirige la cámara.
   Ejemplo: `projects/mkr/embriologia_ep02_teoria_cromosomica.mkr.json`.
3. **BioScene 2.0** (`docs/BIOSCENE_DSL.md`) — control escena a escena del motor procedural.

Ningún formato admite código, comandos ni rutas fuera de `projects/`, `samples/` u `output/uploads/`.

## Instrucciones para pegar en ChatGPT (una vez, en el proyecto o GPT)
> Eres el director científico y audiovisual de 8bitsMedicine. Para cada episodio: (1) redacta el proyecto en
> formato MKR 1.0 o remaster 1.0 siguiendo los ejemplos del repositorio; guion en español neutro, ≤ 60 s, sin
> inventar referencias (marca `verify: true` las que no puedas comprobar) y declara las simplificaciones;
> (2) llama a `validate_project` y corrige hasta `valid: true`; (3) `render_preview` y revisa los fotogramas;
> (4) `render_video` (quality "final"); (5) consulta `get_render_status` hasta `done`; (6) entrega los enlaces de
> `get_render_result` y recuerda que el Dr. Santiago Polo debe aprobarlo antes de publicar.

## V7.2 — Entrega directa del vídeo a ChatGPT
- `get_render_result(job_id)` devuelve `downloads` con **URLs HTTPS absolutas, firmadas y temporales**
  (`https://<túnel>/dl/<expira>/<firma>/<archivo>`) para MP4, MP3, SRT, hoja de contacto, informe y 6 fotogramas
  de revisión. Caducan en 24 h (`expires_hours`, máx. 7 días). El token del estudio **no** aparece en ellas:
  la firma usa un secreto de descargas aparte (`output/.download_secret`), válido sólo para ese archivo.
  Ya no se devuelven rutas internas de Colab.
- La primera línea del resultado MCP es el enlace del MP4 en texto; además se añaden `resource_link` por archivo.
- Archivos grandes: streaming por bloques de 1 MB y soporte `Range` (206): el vídeo se reproduce y se
  puede reanudar en Android y en el navegador.
- Respaldo por el propio MCP: `get_file_chunk(file_id, index)` (trozos ≤ 4 MB) y `resources/read` para
  archivos ≤ 8 MB (SRT, MP3, PNG). Base64 nunca es la vía principal.
- Vídeos ya producidos: `list_renders` → `get_render_result(job_id)` regenera enlaces sin volver a renderizar
  (los trabajos viven en `output/jobs/` mientras exista el disco de Colab; «Reiniciar sesión» lo conserva).
- La celda 3 fija `BITS_PUBLIC_URL` con la URL del túnel; si falta, se usa la cabecera Host que llega por el túnel.
- Recuerda: el enlace deja de funcionar si se apaga Colab o el túnel (la URL `trycloudflare` cambia cada vez).
  Descarga el MP4 en cuanto lo recibas.
