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

## V8 — Motor cinematográfico: cómo debe operar ChatGPT

Todas las operaciones anteriores siguen funcionando igual. V8 añade (MCP, REST `/api/v1/<op>` y CLI):

| operación | para qué |
|---|---|
| `get_capabilities(section?)` | catálogo **real**: mundos, entidades, mecanismos, materiales, cámara, transiciones, fidelidad, límites, perfiles, hardware y lo que **falta** |
| `list_entities(world?)` · `list_mechanisms(world?)` · `list_materials()` · `list_cameras()` · `list_simulations()` | detalle de cada catálogo |
| `create_project(title, subject, unit, episode, topic, scenes?, duration?)` | esqueleto BioScene 2.1 validado (el guion lo escribe el director con el médico) |
| `validate_project(project)` | problemas bloqueantes + avisos + clasificación de fidelidad de cada mecanismo |
| `request_changes(project, changes)` | edición estructurada (`set`/`append`/`insert`/`remove` por ruta) y revalidación |
| `inspect_scene(project, scene, times?)` | fotogramas + entidades visibles, agentes, cámara y mecanismos con tiempos resueltos |
| `render_preview(project, times?)` | fotogramas PNG inmediatos |
| `render_sequence(project, scene? | t0,t1, profile?)` | clip MP4 ≤ 12 s (perfiles `preview`, `draft`, `cinematic`) |
| `generate_narration(project)` | voz Kokoro + alineación por palabras (la imagen se ajusta a la voz) |
| `render_video(project, quality, persist, public_links)` | episodio completo (asíncrono → `job_id`) |
| `get_render_status(job_id)` · `get_render_result(job_id)` | progreso y resultado |
| `get_quality_metrics(job_id)` | métricas objetivas del MP4 (nitidez, rejilla de píxel, shimmer, repetidos, estáticos, negros…) |
| `persist_render(job_id)` · `verify_persistence(job_id | production_id)` | guardar en Drive y **verificar** con la API |
| `list_productions` · `find_production` · `get_production` | recuperar producciones guardadas sin re-render |

### Instrucciones para pegar en ChatGPT (V8)

1. Antes de escribir un proyecto, llama a `get_capabilities`. Usa **sólo** mundos, anclas, mecanismos y
   easings que existan. Si el contenido pide algo que no existe (p. ej., un órgano sin mundo), dilo al usuario:
   no lo sustituyas por otra cosa.
2. No inventes ciencia ni referencias. El guion lo aprueba el Dr. Santiago Polo; mientras `review.status` no
   sea `aprobado`, el vídeo es un borrador.
3. Para mecanismos con evidencia limitada (`chemotaxis`, `ligand_receptor`) indica `evidence`
   (p. ej., «modelos animales») y nómbralo en la narración.
4. Flujo: `validate_project` → `inspect_scene` / `render_preview` de las escenas clave → corrige con
   `request_changes` → `render_video` → `get_render_status` hasta `done` → `get_render_result`.
5. **Enlaces**: entrega `persistent.view_url` como permanente **sólo** si
   `persistent.storage_state == "drive_api_verified"`. Si es `drive_mount_unverified`, llama a
   `verify_persistence(job_id)` unos minutos después; no presentes ningún enlace como permanente mientras
   tanto (usa el temporal `downloads.mp4.url` diciendo que caduca). `simulated` significa carpeta de pruebas,
   no Google Drive.
6. Informa al usuario de las clasificaciones de fidelidad (`aproximada` / `esquemática`) que devuelve la
   validación cuando sean relevantes para la docencia.

## V8.1 — Motor 3D y plan de rodaje

1. `get_capabilities_3d` — biblioteca anatómica por escala, mecanismos, looks, vocabulario de cámara y transiciones.
2. Escribe un **plan de rodaje** (`engine: "cine3d"`): especificación en [`docs/v81/DIRECCION_3D.md`](v81/DIRECCION_3D.md),
   ejemplo en `samples/v81_multiescala/plan.json`.
3. `validate_plan` → comunica al usuario `missing_capabilities` (nunca las sustituyas).
4. `preview_plan` (≤ 8 PNG con rótulos) → inspecciona → corrige el JSON.
5. `render_plan` (`preview` | `cinematic` | `master4k`; `t0/t1` para tramos) → `get_render_status`.
6. `export_mesh` si se quiere la geometría en Blender o un visor web.
7. `drive_acceptance` (`escribir` → reiniciar Colab → `recuperar`) para certificar la persistencia real.

La prueba con ChatGPT real se documenta en [`docs/v81/ACEPTACION_CHATGPT.md`](v81/ACEPTACION_CHATGPT.md); el cliente
`tools/mcp_acceptance.py` es **simulado** y no la sustituye.
