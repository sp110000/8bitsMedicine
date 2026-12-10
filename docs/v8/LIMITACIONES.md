# V8 — Limitaciones reales y qué se ha probado (y qué no)

## Probado en este contenedor (Linux, 4 CPU, sin GPU, sin OpenGL)

- Motor `cine` completo: EP01 «Células germinales primordiales» construido desde cero (no reutiliza vídeos
  anteriores), con voz Kokoro `em_alex`, alineación faster-whisper, render paralelo por segmentos, QA y métricas.
- Validación BioScene 2.1, capacidades faltantes, documentos-datos, operaciones MCP V8 (llamadas directas y
  `tools/list` del servidor MCP local).
- Persistencia: lógica de estados y verificación con un **doble** de la API de Drive (prueba simulada).
- `pytest -q`: 53 pruebas correctas (incluye `tests/test_v8.py`).

## NO probado aquí (no se declara)

- **Google Drive real**: no hay Colab ni cuenta de Google en este contenedor. La corrección de `local-165` está
  implementada y cubierta por pruebas simuladas; su funcionamiento real se comprueba con la celda 1 del
  cuaderno (`storage.diagnose()` imprime el nivel alcanzado) y con `verify_persistence` tras un render.
- **ChatGPT real**: sólo se ha usado el servidor MCP local y llamadas directas. El túnel HTTPS (cloudflared) no
  puede abrirse desde este contenedor (DNS bloqueado). La integración con ChatGPT se valida desde Colab.
- **GPU**: no hay GPU; el motor no la necesita. ModernGL está instalado pero sin contexto GL.

## Limitaciones del motor

- **Parpadeo residual**: con la cámara en movimiento, el MP4 V8 tiene 0,018 de píxeles A→B→A (V7: 0,002, pero
  casi estático). La causa principal (tramado) está corregida; el resto viene de texturas finas re-rasterizadas
  durante el zoom continuo. Mejoras posibles: zoom por escalones enteros en planos largos, LOD de textura
  ligado a la escala, texturas más gruesas.
- **Escala de organismo**: la correlación clínica se muestra en el embrión sagital; no hay aún un mundo de
  feto/recién nacido (V7 lo tenía como silueta). Capacidad faltante declarada.

- **Velocidad**: el raster cinematográfico es ~5–8× más lento que V7 (≈1,2–2 fotogramas/s por proceso frente a
  ≈10). Un episodio de 60 s tarda varios minutos con 4 procesos; en Colab gratuito (2 CPU) el doble.
- **Fidelidad**: migración y quimiotaxis son **aproximadas** (agentes con parámetros cualitativos, gradiente
  analítico); plegamiento, división, apoptosis, especificación, flujo y diferenciación son **esquemáticos**.
  Se declara en cada validación (`fidelity`) y en el proyecto.
- **Biblioteca**: tres mundos (embrión sagital, corte transversal, gónada). Otros órganos/temas requieren nuevos
  mundos: el validador lo informa como capacidad faltante.
- **Anatomía esquemática, no a escala**; morfología basada en los esquemas clásicos (Langman, Moore). La
  revisión del médico responsable es obligatoria antes de publicar.
- **Guion**: el EP01 V8 usa el borrador revisado de V6; no es un guion definitivo.
- **Resoluciones superiores** (1440×2560, 2160×3840): no se ofrecen por defecto; el experimento de resolución
  documenta por qué 540×960 ×2 es el punto elegido.

---

# V8.1 — Probado y no probado

**Probado aquí** (4 CPU, sin GPU, Mesa llvmpipe por EGL): motor `cine3d`, biblioteca, director, demo de 18,5 s
en tres looks, comparativa con Blender 5.1 (EEVEE y Cycles), estabilidad 2.5D/3D, cliente MCP **simulado** 25/25
(`docs/v81/mcp_aceptacion_simulada.json`), `pytest`: 69 pruebas.

**No probado** (no se declara): Google Drive real (dos fases), ChatGPT real, GPU (Colab T4), rendimiento en el Colab
gratuito (2 CPU: esperar ~2× el tiempo de CPU medido aquí si no hay GPU).

**Limitaciones del motor 3D**: compilación del shader ~20–65 s por escena y look en CPU (una vez por proceso);
anatomía esquemática (sin escala orgánica/sistémica); niebla, no volumétrica real; ≤ 160 instancias animadas por
escena; travelling rápido con ~0,17 de A→B→A por unidad de movimiento (ver `docs/V8.1.md` §1); los rótulos no
comprueban oclusión (un rótulo puede señalar algo oculto, p. ej. «KIT» anclado a la base del receptor).
