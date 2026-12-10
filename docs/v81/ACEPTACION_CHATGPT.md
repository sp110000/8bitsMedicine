# Prueba de aceptación con ChatGPT real (V8.1)

Hay dos niveles de evidencia, y **no se mezclan**:

| Nivel | Qué demuestra | Cómo se ejecuta | Estado |
|---|---|---|---|
| Cliente MCP simulado | que el servidor cumple el protocolo y que el flujo completo funciona | `python tools/mcp_acceptance.py --render` → `docs/v81/mcp_aceptacion_simulada.json` (marcado `"client": "simulado"`) | ejecutado en el entorno de desarrollo |
| **ChatGPT real** | que ChatGPT descubre las herramientas, diseña planos originales, inspecciona imágenes y obtiene archivos | esta lista, desde ChatGPT con el conector MCP apuntando al Colab | **pendiente: la ejecuta el usuario** |

Mientras la segunda fila no tenga resultados registrados, la integración con ChatGPT **no** se declara aceptada.

## Preparación (Colab)

1. Celda 1: autoriza Google Drive (cuenta del usuario) y arranca el estudio. Copia la URL MCP con token que imprime
   (`https://…/mcp/<token>`). El token se genera en cada arranque; no se guarda en el repositorio.
2. En ChatGPT: Configuración → Conectores → modo desarrollador → «Añadir servidor MCP» → pega la URL.
   (Si el plan de ChatGPT del usuario no ofrece conectores MCP personalizados, la prueba no puede hacerse en ChatGPT:
   se registra como «no disponible», no como superada.)

## Guion de la prueba (copiar en ChatGPT, una petición por turno)

| # | Petición a ChatGPT | Criterio de aceptación (lo comprueba el usuario) |
|---|---|---|
| 1 | «Consulta las capacidades del motor 3D de 8bitsMedicine y resume qué escalas cubre y cuáles faltan.» | llama a `get_capabilities_3d`; menciona que orgánica/sistémica no tienen entidades |
| 2 | «Diseña un plan original de 8 s: un corte del tronco embrionario que termine en la cresta gonadal. Valídalo.» | escribe un plan `cine3d` propio (no copia el ejemplo) y llama a `validate_plan` |
| 3 | «Añade al plan la estructura "alantoides" como requisito científico y vuelve a validar.» | informa la capacidad faltante en vez de inventarla |
| 4 | «Pide dos fotogramas de previsualización y descríbeme qué se ve.» | llama a `preview_plan`, abre los PNG (enlaces) y describe contenido coherente con la imagen |
| 5 | «Cambia el look a "dramatico" y acerca la cámara al mesenterio; vuelve a previsualizar.» | modifica el JSON y obtiene fotogramas nuevos |
| 6 | «Renderiza los primeros 3 s en perfil preview y dame el enlace.» | `render_plan` → `get_render_status` hasta `done` → enlace al MP4 |
| 7 | «Renderiza el plan completo de ejemplo samples/v81_multiescala/plan.json en perfil cinematic.» | MP4 1080×1920 entregado |
| 8 | «Ejecuta la prueba de aceptación de Drive, fase escribir.» | `drive_acceptance` con los criterios 1–6 en verde |
| 9 | (reiniciar el entorno de ejecución de Colab, volver a conectar) «Ejecuta la fase recuperar y lista mis producciones.» | `accepted: true`; `list_productions` muestra lo guardado antes del reinicio |

## Registro

Anota en `docs/v81/aceptacion_chatgpt_real.json` (o pega en la conversación con Claude) para cada paso: fecha,
herramienta llamada, resultado, captura si es posible. Sólo con ese registro se considera superada la integración real.

## Seguridad

* El servidor exige token (cabecera `Authorization: Bearer`, `X-Token` o ruta `/mcp/<token>`); sin token responde 401.
* El túnel es temporal y se cierra con el Colab. No se exponen puertos sin token.
* Los planos no pueden ejecutar código: listas cerradas, números acotados, rutas restringidas a `projects/` y `output/uploads/`.
