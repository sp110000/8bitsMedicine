# V7.3 — Almacenamiento persistente y entrega (Google Drive)

## Configuración (una vez por sesión de Colab)
1. Celda 1 con `guardar_en_drive = True`: Google pide dos autorizaciones (montar Drive y acceso a la API de Drive).
   Son tokens de la sesión de Colab: **no** se guardan en GitHub ni en el proyecto.
2. `enlaces_publicos = False` (por defecto): los archivos son privados; los enlaces funcionan si quien los abre
   ha iniciado sesión con tu cuenta de Google (ChatGPT web/Android en tu móvil: sí).
   `True`: sólo MP4, MP3, SRT y hoja de contacto de cada versión pasan a «cualquiera con el enlace: lector».
3. Celda 3: servidor + túnel, como antes.

## Qué se guarda
`Mi unidad/8bitsMedicine/<Asignatura>/<Unidad>/EP<nn> - <tema>/v<nnn>_<fecha>/`
video.mp4 · narracion.mp3 · subtitulos.srt · hoja_de_contacto.png · proyecto.json · informe_tecnico.json ·
referencias.json · qa/remaster_report.json · manifest.json (SHA-256, bytes, duración real, ID de Drive, revisión).
- Nunca se sobrescribe: cada producción distinta es una versión nueva; si el MP4 es idéntico (SHA-256) no se duplica.
- La carpeta de versión se escribe como `.tmp` y se renombra al completarse; después se relee y se verifica el SHA-256.

## Operaciones MCP
| Operación | Uso |
|---|---|
| `render_video` | guarda en Drive automáticamente al terminar (`persist`, `public_links`) |
| `get_render_result` | `persistent`: `drive_file_id`, `view_url`, `download_url`, `bytes`, `duration_seconds`, `sha256`, `persistence`, `visibility`, `academic_review`, `technical_validation`; si aún no estaba en Drive lo guarda (sin re-render) |
| `persist_render` | guarda un trabajo antiguo ya renderizado |
| `list_productions` / `find_production` / `get_production` | recuperar desde Drive tras reiniciar Colab (`verify_integrity` recalcula SHA-256; `temporary_link` lo sirve también por el túnel y habilita `get_file_chunk`) |
| `get_file_chunk` | alternativa por fragmentos (≤ 4 MB) |

`technical_validation` (QA automática) y `academic_review` (aprobación del Dr. Santiago Polo) son campos separados.

## Correcciones del motor (remaster)
- `duration: 60` → duración final **exacta** (60,000 s medidos): primero ajusta pausas y velocidad de imagen
  (nunca más rápida que ×1/0,85), sin cortar voz. Si el guion no cabe, **no recorta conceptos**: devuelve un error
  con la propuesta para el director/médico.
- Subtítulos antiguos: se detectan en el vídeo original y la franja se tapa **sólo** mientras existían; cada
  subtítulo nuevo permanece hasta el siguiente → 0 s de franja vacía (`empty_cover_seconds` en el informe).
- Rótulos antiguos incompatibles: `legacy_labels` (`box`, `from`, `to`, `action: cover|keep`); los `keep` cuyo
  texto no se mencione en la narración nueva generan aviso de coherencia (`coherence`).

## Resultados de la prueba (en este contenedor)
- EP01 ya renderizado (trabajo `d428f336f93e`, 34,3 MB) guardado **sin re-render** como v001; repetir no duplica.
- Simulación de «Colab apagado»: se eliminó `output/` y se arrancó un servidor nuevo con otro túnel:
  `list_productions`, `find_production("germinales")` y `get_production(verify_integrity)` recuperaron el EP01 con
  SHA-256 correcto y generaron un enlace temporal nuevo, sin renderizar.
- EP01 con las correcciones: v003, **60,000 s**, 0 s de franja vacía, coherencia sin avisos (v002 quedó guardada con
  franjas vacías: no se borra; las versiones no se sobrescriben).
- 42/42 pruebas automáticas.

## Limitaciones (honestas)
- **No probado contra tu Google Drive real**: aquí no hay Colab; Drive se simuló con una carpeta (`BITS_STORAGE_DIR`).
  En Colab hay que confirmar que aparecen `drive_file_id` y los enlaces (el ID se lee del montaje o de la API).
- Para *llamar* a las herramientas MCP hace falta un servidor encendido (Colab + túnel). Los **enlaces de Drive** sí
  funcionan con Colab apagado. Sin servidor, ChatGPT puede encontrar los vídeos con su propio conector de Google Drive
  buscando la carpeta `8bitsMedicine`.
- Drive muestra una página de confirmación para descargar archivos > 100 MB (los episodios de 60 s ocupan ~35 MB).
- La URL del túnel cambia en cada sesión: hay que actualizar el conector en ChatGPT (lo resolverá un servidor fijo).

## V8 — Corrección de los IDs falsos (`local-165`) y persistencia verificada

**Causa demostrada.** En Colab, Google Drive se monta con DriveFS. Al escribir un archivo nuevo, DriveFS le
asigna de inmediato un identificador **temporal** `local-NNN` (atributo extendido `user.drive.id`) y lo sube
después, en segundo plano. V7.3 leía ese atributo justo después de copiar y lo aceptaba como ID de Drive:
`https://drive.google.com/file/d/local-165/view` no existe. Además, la búsqueda por la API sólo se usaba si el
atributo faltaba, nunca para confirmar.

**Corrección (studio/storage.py).**

1. `valid_drive_id()` rechaza `local-…` y cualquier valor que no tenga forma de ID de Drive.
2. `drive_id()` reintenta con espera exponencial (hasta `BITS_DRIVE_SYNC_TIMEOUT`, 120 s) leyendo el atributo
   **y** buscando por la API (nombre + carpeta padre desde «Mi unidad»), hasta obtener un ID auténtico.
3. `verify_remote()` consulta `files.get` (id, tamaño, `sha256Checksum`, papelera) y `permissions.list`;
   el archivo sólo se considera persistido si el **tamaño y el SHA-256 remotos coinciden con los locales**.
4. Cada archivo y cada versión tienen un **estado** explícito:

| estado | significado | ¿enlace permanente? |
|---|---|---|
| `local` | sólo en el disco del servidor | no |
| `simulated` | carpeta de pruebas (`BITS_STORAGE_DIR`), no es Google Drive | no |
| `drive_mount_unverified` | escrito en el montaje, sin ID auténtico verificado todavía | no (`pending_sync_id` informativo) |
| `drive_api_verified` | ID auténtico; existencia, tamaño y SHA-256 confirmados por la API | **sí** |

5. `links()` sólo genera URL para `drive_api_verified`. Un ID local **nunca** produce un enlace.
6. `verify_persistence` (MCP) y `storage.verify()` re-verifican más tarde una versión que quedó pendiente.
7. `storage.diagnose()` (celda 1 de Colab) hace una prueba real de extremo a extremo con un archivo de sonda.

Escrituras seguras, versiones `v###_fecha` sin sobrescritura, deduplicación por SHA-256 y privacidad por defecto
se mantienen de V7.3.

**Qué está probado y qué no.** Las pruebas `tests/test_v8.py` cubren el rechazo de `local-…`, el estado
`simulated` de una carpeta de pruebas, la transición `drive_mount_unverified → drive_api_verified` y el rechazo
por SHA-256 distinto **con un doble de la API** (prueba simulada). En este contenedor no hay Colab ni cuenta de
Google: la integración con Google Drive real **no se ha podido probar aquí**; debe confirmarse ejecutando la
celda 1 (que imprime el nivel alcanzado) y un `render_video` en Colab.

## V8.1 — Aceptación real en dos fases

`storage.acceptance('escribir')` (o la operación MCP `drive_acceptance`, o el parámetro `prueba_aceptacion_drive`
de la celda 1) escribe un archivo de aceptación en `Mi unidad/8bitsMedicine/.aceptacion_drive/`, espera su ID
auténtico, lo verifica por la API (tamaño + SHA-256) y registra el resultado. Tras **reiniciar el entorno de
ejecución**, `acceptance('recuperar')` comprueba que la sesión es otra (`boot_id`), que el archivo sigue ahí con el
mismo ID y SHA-256 y que la API lo confirma. Criterios: `montaje_real`, `autenticacion_api`, `subida_efectiva`,
`id_autentico`, `sha256_integro`, `enlace_permanente`, `recuperacion_tras_reinicio`. Sólo `accepted: true` en la
fase 2 certifica persistencia real; una carpeta local nunca pasa `montaje_real`.

### V8.1.1 — Corrección: criterio único de «montaje real»

Defecto: `acceptance()` comparaba `backend_name()` con `"drive"`, pero el backend se llama `"google_drive"`, así que
en Colab real devolvía `montaje_real: False` aunque `diagnose()` llegara a `drive_api_verified`. Ahora
`storage.mount_status()` es el único criterio (lo usan `backend_name()`, `diagnose()`, `acceptance()`, el estado
de cada archivo y, por tanto, el servidor MCP, que corre en el mismo proceso de Colab): la carpeta de
almacenamiento debe estar dentro de `/content/drive/MyDrive` **y** ese camino debe estar en un montaje FUSE según
`/proc/self/mounts` (DriveFS: `fuse.drive`). Una carpeta local con la misma ruta ya no cuenta (antes `diagnose()` sí
la aceptaba como montaje, aunque luego exigía un ID auténtico). Pruebas de regresión en `tests/test_v81.py`.
