# Capacidades de Studio para ChatGPT, Claude y otros clientes MCP (V8.1.3)

Studio no depende de ningún proveedor de IA. Cualquier cliente que hable **MCP** (Model Context Protocol, transporte
«Streamable HTTP») puede investigar, dirigir, producir y revisar. ChatGPT y Claude usan **las mismas** herramientas,
la misma biblioteca anatómica y el mismo almacenamiento. La biblioteca vive en el repositorio (versionada con git) y
las producciones en Google Drive (`Mi unidad/8bitsMedicine/…`, versiones `vNNN` con SHA-256).

## Conexión

1. En Colab, ejecuta la **celda 1** y después la **celda 3**. Imprime `ChatGPT conector MCP: https://…/mcp/<token>`.
2. **ChatGPT**: Ajustes → Conectores (modo desarrollador) → *Crear* → pega la URL completa.
   **Claude** (claude.ai o Claude Desktop): Ajustes → Conectores → *Añadir conector personalizado* → la misma URL.
   **Claude Code**: `claude mcp add --transport http bits https://…/mcp/<token>`.
3. Seguridad: todas las rutas exigen el token del estudio (`Authorization: Bearer`, `X-Token`, `?token=` o
   `/mcp/<token>`). El token es aleatorio en cada sesión salvo que definas `BITS_TOKEN`. No está en el repositorio.
   El túnel HTTPS (cloudflared, gratuito) sólo existe mientras la celda 3 está en marcha. No compartas la URL:
   quien la tenga puede controlar el estudio hasta que la sesión termine.
4. El servidor **no ejecuta código**: sólo las operaciones de la tabla con argumentos JSON validados. Los planos y
   proyectos son datos (listas cerradas y números acotados); las rutas se limitan a `projects/` y `output/uploads/`.

## Flujo de producción de un episodio 3D (Cinematic Atlas)

1. **Investigar** (lo hace la IA, fuera del estudio): libros universitarios de Medicina, artículos y fuentes
   verificables. La ciencia dirige la imagen, nunca al revés. Nunca se inventan referencias.
2. `get_capabilities_3d`: qué entidades, anclas, mecanismos, tipos de plano, movimientos y looks existen.
3. Escribir el **plan de rodaje** (`engine: "cine3d"`, ver [`v81/DIRECCION_3D.md`](v81/DIRECCION_3D.md)), con
   `subject`, `unit`, `episode`, `topic`, `narration` por plano y `science` (afirmaciones con `refs`, requisitos).
4. `validate_plan`: lee `missing_capabilities` y comunícalas al médico responsable. Lo que falta **no** se sustituye
   por geometría genérica: se modela (ampliando la biblioteca) o se replantea el plano.
5. `preview_plan` (≤ 8 PNG): revisa encuadre, rótulos y escala. Ajusta y repite.
6. `preview_brand` con un PNG de `preview_plan` como fondo: comprueba que la marca no tapa estructuras ni rótulos.
7. `get_render_profiles` → `render_plan` (`profile: "auto"`) → `get_render_status` hasta `done` →
   `get_render_result`. La pieza completa se guarda sola en Google Drive.
8. Presenta un enlace como **permanente** sólo si `persistent.storage_state == "drive_api_verified"`. Si sale
   `drive_mount_unverified`, usa `verify_persistence`.
9. El médico responsable revisa y aprueba. La validación técnica automática no es aprobación científica.

Los episodios 2.5D (BioScene 2.0/2.1, `engine: "cine"`) siguen disponibles con `validate_project` → `render_video`.

## Identidad corporativa 8bitsMedicine Studios

Se añade sola a cada producción nueva, en los dos motores (cine3d y 2.5D), compuesta a la resolución final:

- **Marca de agua** permanente arriba a la izquierda: «8bitsMedicine / S T U D I O S / [logo] historiasclinicas.net».
  Ocupa el 30 % del ancho, como máximo el 6 % de la altura, con opacidad del 90 %. En cine3d, los rótulos se apartan de ella.
- **Cierre** de 1,8 s, incluido en la duración del episodio (en cine3d la voz termina antes; si no cabe, se alarga
  el último plano). Sin introducción corporativa: el episodio empieza con la medicina.
- `get_brand` (qué se puede cambiar), `set_brand` (posición, tamaño, opacidad, activar/desactivar, duración del
  cierre; para la sesión), `preview_brand` (PNG 1080×1920 para revisar, también sobre un fotograma de `preview_plan`).
  Un plan puede llevar `"brand": {"watermark": {...}}`. Los textos de marca no se cambian por MCP.
  Especificación completa: [`MARCA.md`](MARCA.md).

## Perfiles de render y hardware

El motor es el mismo en Colab gratuito, CPU local, GPU dedicada, estación de trabajo o servidor: sólo cambia la calidad.

| Perfil | Cobertura | Pasos | Salida | Uso |
|---|---|---|---|---|
| `preview` | 1×1 | 80 | 12 fps, 1080×1920 | revisión rápida |
| `cinematic` | 2×2 | 110 | 1080×1920 | producción en CPU/Colab (validado en V8.1) |
| `master4k` | 2×2 | 110 | 2160×3840 | máster en CPU |
| `gpu_cinematic` | 3×3 | 160 | 1080×1920 | GPU dedicada |
| `gpu_master4k` | 4×4 | 200 | 2160×3840 | GPU dedicada, máster |

`auto` (por defecto) elige `gpu_cinematic` si OpenGL corre en una GPU real y `cinematic` si corre en Mesa/CPU.
Un perfil `gpu_*` pedido sin GPU se degrada a su equivalente CPU, sin fallar: **producir no exige GPU**.
También puedes fijarlo con la variable `BITS_RENDER_PROFILE`.

## Operaciones disponibles

`*` = obligatorio. «lectura» = no modifica nada (los clientes pueden ejecutarla sin confirmación).

| Operación | Tipo | Argumentos | Qué hace |
|---|---|---|---|
| `list_voices` | lectura | — | Voces neuronales disponibles (Kokoro por defecto, masculina em_alex). |
| `preview_voice` | escritura | `text`*, `voice`, `speed` | Sintetiza un texto corto (≤600 caracteres) y devuelve un MP3 de prueba. |
| `validate_project` | lectura | `project`* | Valida un proyecto (MKR, BioScene 0.1/2.0 o remaster) y devuelve problemas legibles. |
| `generate_narration` | escritura | `project`* | Genera la narración neuronal + alineación por palabras (asíncrono → job_id). |
| `render_preview` | lectura | `project`*, `t`, `times` | Devuelve fotogramas PNG de previsualización (síncrono). |
| `render_video` | escritura | `project`*, `quality`, `persist`, `public_links` | Produce el MP4 1080×1920 con voz, subtítulos y QA (asíncrono → job_id). |
| `get_render_status` | lectura | `job_id`* | Estado y progreso de un trabajo. |
| `get_render_result` | lectura | `job_id`*, `expires_hours`, `include_mp4_base64`, `public_links` | Enlaces HTTPS de descarga firmados y temporales (MP4, MP3, SRT, hoja de contacto, fotogramas). Entrega downloads.mp4.url al usuario. |
| `persist_render` | escritura | `job_id`*, `public_links` | Guarda en Google Drive un trabajo ya renderizado (sin re-render); public_links opcional. |
| `list_productions` | escritura | `subject` | Producciones guardadas en Google Drive (persisten aunque Colab se apague). |
| `find_production` | escritura | `query`, `subject`, `number` | Busca producciones guardadas por texto, asignatura o número de episodio. |
| `get_production` | escritura | `production_id`*, `version`, `verify_integrity`, `temporary_link` | Enlaces permanentes (Drive), tamaño, duración, SHA-256 y revisión de una producción guardada; verify_integrity recalcula SHA-256; temporary_link la sirve también por el túnel. |
| `list_renders` | escritura | `limit` | Vídeos ya producidos y sus job_id (recuperar enlaces sin volver a renderizar). |
| `get_file_chunk` | escritura | `file_id`*, `index` | Descarga por MCP un archivo entregable (file_id de get_render_result) en trozos de ≤ 4 MB. |
| `get_capabilities` | lectura | `section` | Catálogo real del motor V8 (mundos, entidades, mecanismos, materiales, cámara, fidelidad, perfiles, hardware) y lo que FALTA. Consúltalo antes de escribir un proyecto. |
| `list_entities` | lectura | `world` | Entidades anatómicas (ids de ancla) de cada mundo. |
| `list_mechanisms` | lectura | `world` | Mecanismos biológicos por mundo, rutas y su clasificación de fidelidad. |
| `list_materials` | lectura | — | Materiales de píxel (rampa, difusa, translucidez, emisión). |
| `list_cameras` | lectura | — | Movimientos, easings, campos de plano y transiciones de cámara. |
| `list_simulations` | lectura | — | Modelo de simulación de agentes y parámetros. |
| `create_project` | lectura | `title`*, `subject`, `unit`, `episode`, `topic`, `scenes`, `duration` | Crea un esqueleto BioScene 2.1 (engine cine); las escenas las aporta el director. |
| `request_changes` | lectura | `project`*, `changes`* | Aplica cambios estructurados (set/append/insert/remove por ruta) y revalida. |
| `inspect_scene` | lectura | `project`*, `scene`*, `times` | Fotogramas + entidades visibles, agentes, cámara y mecanismos de una escena. |
| `render_sequence` | escritura | `project`*, `scene`, `t0`, `t1`, `profile` | Clip MP4 corto (≤ 12 s) de una escena o intervalo (perfil preview/draft/cinematic). |
| `get_quality_metrics` | lectura | `job_id`, `path` | Métricas objetivas de calidad del MP4 de un trabajo. |
| `verify_persistence` | escritura | `production_id`, `version`, `path`, `job_id`, `timeout` | Re-verifica en la API de Drive (ID auténtico, SHA-256, permisos) una versión guardada; sólo entonces hay enlace permanente. |
| `get_capabilities_3d` | lectura | — | Catálogo del motor 3D: biblioteca anatómica por escala (fuente, licencia, fidelidad), mecanismos, looks, tipos de plano, movimientos, transiciones, límites y escalas sin cobertura. |
| `validate_plan` | lectura | `plan`* | Valida un plan de rodaje 3D y devuelve las capacidades que faltan (nunca las sustituye). |
| `preview_plan` | lectura | `plan`*, `times`, `look` | Fotogramas PNG con rótulos de un plan 3D en los tiempos indicados (≤ 8, síncrono). |
| `render_plan` | escritura | `plan`*, `look`, `profile`, `t0`, `t1`, `persist`, `public_links` | Renderiza un plan 3D (PNG máster reanudable + MP4 H.264) — asíncrono → job_id. profile: auto (por defecto, según hardware) / preview / cinematic / master4k / gpu_cinematic / gpu_master4k; t0/t1 para un tramo. Reanudable: los fotogramas ya hechos de cada plano se reutilizan. Con 'narration' por plano añade voz Kokoro + subtítulos. Las piezas completas se guardan en Google Drive (persist). |
| `export_mesh` | escritura | `plan`*, `scene`*, `resolution` | Exporta una escena del plan como malla OBJ (Blender/visores web). |
| `get_brand` | lectura | — | Identidad corporativa 8bitsMedicine Studios: textos, colores, tipografías, marca de agua y cierre; qué parámetros se pueden cambiar y con qué límites. |
| `set_brand` | escritura | `watermark`, `end_card`, `reset` | Cambia la marca de agua (enabled, position top_left/top_right/bottom_left/bottom_right, width, max_height, opacity, márgenes, shadow, logo_plate) o el cierre (enabled, duration 1,5–2 s) para las próximas producciones de la sesión; reset=true restaura brand.json. |
| `preview_brand` | lectura | `background`, `t_card`, `watermark`, `end_card` | PNG 1080×1920 para verificar la marca de agua (sobre un PNG de output/, p. ej. de preview_plan) o el cierre en el instante t_card; admite ajustes de prueba sin guardarlos. |
| `get_render_profiles` | lectura | — | Hardware detectado (GPU real o CPU) y perfiles de render disponibles; indica el perfil que se usará con profile='auto'. |
| `drive_acceptance` | escritura | `phase` | Prueba de aceptación real de Google Drive: fase 'escribir' y, tras reiniciar Colab, 'recuperar'. |

## Trabajos, caché y reanudación (ya disponible)

- Cada render es un **trabajo persistente** (`output/jobs/<id>.json`). Si Colab se corta, el trabajo queda como
  `interrupted` y se relanza con la misma llamada.
- **Caché por plano**: cada fotograma se guarda como PNG máster en `frames_<look>/<plano>_<huella>/`. Al relanzar
  se reutiliza todo lo hecho. Si cambias un plano, sólo se rehacen ese plano y el siguiente (su transición).
- Producción **por lotes** de episodios 2.5D: celda 2 de Colab (`studio/queue.py`, con pausa y reanudación).

## Arquitectura prevista (no implementada hasta que haya hardware)

Decisiones tomadas para que la estación de producción con GPU no requiera reconstruir nada:

- **El mismo servidor** (`python -m studio serve`) en el PC con GPU: el perfil `auto` aprovecha la GPU sin cambios.
- **Acceso remoto** desde la tablet, ChatGPT o Claude: túnel autenticado (Cloudflare Tunnel con Access, o
  Tailscale). Nunca puertos abiertos; token propio por cliente.
- **Almacenamiento**: disco local como caché de trabajo + sincronización con Google Drive mediante el mismo
  `storage.persist` (verificación por API y SHA-256).
- **Cola GPU**: un único hilo GL (`gl_thread`) ya serializa el uso de la GPU. Sólo se añadirá una cola multi-trabajo
  cuando la producción real lo necesite.
- **Dominio** `8bitsmedicine.historiasclinicas.net`: reservado para un futuro centro de control y catálogo (PWA
  mínima). No se desarrolla ahora.
