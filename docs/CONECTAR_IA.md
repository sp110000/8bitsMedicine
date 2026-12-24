# Conectar inteligencias artificiales a VideoScope Studio

Todo ocurre en tu equipo, sin API de pago. Primero arranca el motor y abre el enlace que imprime:

    python -m studio serve --host 127.0.0.1

«Modo web» significa que solo está abierta la página. Montaje, voces y exportación exacta funcionan; los agentes, los actores y la ciencia necesitan ese programa.

## Tu IA ayuda en el montaje (Anticristo y otras)

1. En **Anticristo de escritorio**: Ajustes → Servidor local (programación). Actívalo, copia el token y ten un modelo cargado.
2. En el estudio: módulo **IA** → Anticristo → pega el token → **Conectar IA**.
3. Pide lo que quieras. Verás los cambios propuestos y decides si aplicarlos. Se deshacen en un paso.

También sirven Ollama, LM Studio, llama.cpp o cualquier programa local compatible con la API de OpenAI. Solo se aceptan direcciones de este equipo (`127.0.0.1`): el guion no sale de él.

Límites: las versiones web y Android de Anticristo no tienen servidor local. Un modelo pequeño se equivoca a veces; revisa antes de aplicar. Con 2048 tokens de contexto no ve entero un montaje largo, y el estudio lo avisa.

## Otras IA manejan el estudio (MCP)

En el módulo **IA**, activa **Permitir que otras IA editen este montaje** y copia lo que necesite tu programa:

| Cliente | Configuración |
|---|---|
| Claude Code | `claude mcp add --transport http videoscope http://127.0.0.1:8000/mcp/TOKEN` |
| Clientes con MCP por HTTP | La dirección `http://127.0.0.1:8000/mcp/TOKEN` o la configuración JSON |
| Clientes que lanzan un programa (stdio) | Orden `python -m studio mcp`, desde la carpeta del proyecto. Lee el token de este equipo |
| Programas propios | `POST /api/v1/editor_state`, etc., con la cabecera `X-Token` |

### Verlas trabajar

En **Agentes en directo** aparece cada orden según llega: quién la pide, qué cambia y la imagen resultante. La línea de tiempo señala el plano afectado. Tú decides:

- **Hacerlo y mostrármelo**, o **Preguntarme antes de cada cambio**. Si no respondes en 100 segundos, no se hace.
- **Pausar agentes**: sus órdenes esperan.
- **Deshacer** en cada paso.
- **Seguir en el visor**: desactívalo si no quieres que el visor salte mientras trabajas.

**Vídeos del motor** muestra el progreso de las producciones médicas y permite añadir las terminadas al montaje. Todo lo que hace un agente puedes hacerlo tú con los mismos controles.

Una IA en la nube (ChatGPT, claude.ai) no puede entrar en `127.0.0.1`: necesita un túnel HTTPS, como explica `MCP_CAPACIDADES.md`. Eso expone el estudio mientras dure.

Herramientas del editor: `editor_state`, `editor_script`, `editor_add_shot`, `editor_update_shot`, `editor_move_shot`, `editor_remove_shot`, `editor_add_title`, `editor_grade`, `editor_voice`, `editor_split_shot`, `editor_add_render`, `editor_show`, `editor_play`, `editor_export`, `editor_undo`. Las del motor médico siguen disponibles en la misma conexión y no dependen de ese permiso: basta el token.

## Seguridad

- El token se guarda en `~/.videoscope` (solo tu usuario puede leerlo) y no cambia entre arranques. Para renovarlo, borra `~/.videoscope/token`. Con `BYSP_TOKEN` eliges el tuyo.
- Una IA solo puede usar esa lista de acciones, con datos comprobados. Nunca ejecuta código ni borra archivos. Exportar crea una descarga en tu navegador.
- Si quitas el permiso o cierras la pestaña, las IA dejan de poder editar.

## Qué se ha probado

- Anticristo: su servidor local real, sin modificar, con Qwen2.5 3B en CPU, desde el editor en Chromium. Respuestas de 3 a 16 s en la máquina de pruebas.
- MCP: el cliente oficial de Python, por HTTP y por stdio.
- Ollama, LM Studio, llama.cpp y los clientes de escritorio usan los mismos protocolos, pero no se han probado uno a uno.
