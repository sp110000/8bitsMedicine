# Fase 0 — Auditoría del repositorio para GÉNESIS

Fecha: 2026-12-20 · Repositorio: `sp110000/8bitsMedicine` · Base auditada: commit `2f894a5` (Studio V8.1.3)

## 1. Qué es realmente el motor existente

| Área | Encontrado (verificado leyendo el código) | Relevancia para GÉNESIS |
|---|---|---|
| Versión | Studio **V8.1.3** (`README.md`, último commit «identidad corporativa 8bitsMedicine») | Base estable; no se toca |
| Motor 2D (`studio/engine`, V6/V7) | Pillow+NumPy, píxel-arte 360×640 ×3 *nearest*, BioScene DSL | No sirve para hiperrealismo; se deja intacto |
| Motor «cine» (`studio/cine`, V8) | Rasterizado de polígonos en paleta, simulación de agentes 2D | Ídem |
| Motor 3D `cine3d` (V8.1) | **Trazado de rayos SDF en GLSL (ModernGL)**, GPU o CPU con Mesa llvmpipe; el shader devuelve *(luz, material, profundidad, borde)* y el color sale de **rampas de paleta** → estética píxel | **Reutilizable**: contexto EGL, hilo GL único (`gl_thread`), patrón de compilación de shaders. **No reutilizable**: su salida cuantizada en paleta |
| Dirección (`cine3d/director.py`) | Plan JSON de rodaje, cámaras, transiciones, PNG máster reanudable, hash de plan | Patrón adoptado (manifiesto JSON + render reanudable) |
| Voz (`tts.py`, `narration.py`, `cine3d/voice.py`) | Kokoro-82M (Apache-2.0) vía kokoro-onnx (MIT), Piper opcional (GPL); voces `em_alex`, `em_santa` | Reutilizable para la narración española de GÉNESIS (pendiente de elegir voz grave; ver §5) |
| Subtítulos/alineación (`align.py`) | faster-whisper opcional; si no, estimación **declarada** | Reutilizable |
| QA (`studio/qa.py`) | QA técnico de piezas médicas | Patrón; GÉNESIS tiene su propio `studio/genesis/qa.py` |
| Registro de originalidad visual | **No existe** un registro de planos con hashes perceptuales. `director.shot_hashes` es un hash de *contenido del plan* para caché, no de similitud visual | **Creado** en `studio/genesis/qa.py` (dHash + histograma HSV + estructura de bordes, calibrado) |
| Marca (`studio/brand`) | Capa corporativa 8bitsMedicine (marca de agua + cierre) | **No se aplica** a GÉNESIS (otra productora: BySP Studios). Pendiente de diseño de marca BySP |
| Persistencia (`storage.py`) | Google Drive verificado | Reutilizable más adelante; no usado en Fase 3 |
| Pruebas | `tests/test_*.py` (pytest); las 3D se saltan sin contexto GL | Se añade `tests/test_genesis.py` con el mismo criterio |

## 2. Recursos de cómputo medidos en esta sesión

| Recurso | Valor |
|---|---|
| CPU | 4 núcleos |
| RAM | 15 GB |
| GPU | **Ninguna**. OpenGL 4.5 por **Mesa llvmpipe** (LLVM 20, 256 bits) vía EGL |
| Disco libre | ~60 GB |
| FFmpeg | sí (libx264) |

Consecuencia: todo el trabajo de esta fase es trazado de rayos en CPU. Las cifras de rendimiento de
`renders/phase3_tests/benchmark.json` son **de llvmpipe en 4 núcleos**, no extrapolables a GPU sin medir.

## 3. Capacidades faltantes (para la temporada completa)

1. Sombreado fotográfico lineal HDR, tonemapping fílmico, DOF — **implementado en esta fase** (`studio/genesis`).
2. Personajes humanos realistas: un trazador SDF produce figuras estilizadas. Solución adoptada en Fase 3:
   siluetas/contraluz con antropometría correcta. Para primeros planos humanos hará falta Blender (Cycles/EEVEE,
   GPL, local) con humanos de MakeHuman (CC0 en sus recursos exportados) — **no instalado; pendiente de aprobación**.
3. Multitudes (10 000 personas en P05): instanciación por SDF con repetición de dominio o *impostors* — no implementado.
4. Fluidos simulados (EP13): hoy sólo agua superficial procedural; falta un solver (p. ej. Taichi/PhiFlow, Apache/MIT).
5. Microscopía molecular (EP15): faltan estructuras PDB reales (RCSB, dominio público) → mallas de superficie.
6. Música original y diseño sonoro: no existen en el repositorio.
7. Voz grave en español con licencia comercial clara: Kokoro tiene voces españolas limitadas; evaluar en Fase 4.
8. Montaje multiplano con transiciones, título y subtítulos para episodios completos (no sólo planos sueltos).

## 4. Riesgos

| Riesgo | Mitigación |
|---|---|
| Coste de render en CPU (llvmpipe) | Resolución interna reducida + Lanczos; render reanudable; Kaggle/Colab GPU para producción (sin coste, dentro de sus condiciones) |
| «Valle inquietante» en humanos SDF | Dirección en silueta/contraluz; humanos detallados sólo cuando exista pipeline Blender aprobado |
| Afirmaciones científicas sin fuente | Clasificación obligatoria (Demostrada/Experimental/Plausible/Especulativa/Narrativa); bibliografía con obras reales y estado «por verificar» hasta consulta directa |
| Repetición visual entre episodios | Registro de firmas perceptuales + revisión humana obligatoria |
| Regresiones en series médicas | Módulo aislado `studio/genesis`; ningún archivo médico modificado; suite de pruebas existente ejecutada |
| Diferencias de driver GL | El render es determinista para un mismo driver; entre drivers puede variar en el último bit (documentado) |

## 5. Arquitectura propuesta (adoptada)

```
studio/genesis/            módulo nuevo, sin dependencias hacia el código médico salvo el contexto GL
  shaders/common.glsl      ruido determinista, cámara física, BRDF GGX/Smith/Schlick, cielo Rayleigh+Mie
  shaders/<escena>.glsl    una escena física por archivo (planet, landscape, settlement, mechanism, lab)
  render.py                SceneRenderer: radiancia lineal HDR + profundidad (RGBA32F), supermuestreo
  post.py                  DOF de lente delgada, ACES, gradación, viñeta, Lanczos, grano
  clips.py                 manifiesto -> fotogramas reanudables -> MP4 H.264; benchmark por plano
  qa.py                    QA técnico + originalidad (firmas perceptuales) + hojas de contactos
series/genesis/            biblia, ciencia, guiones, manifiestos, renders de referencia, informes
tests/test_genesis.py      pruebas automáticas
```

Decisión registrada (ADR-001): **ampliar, no reconstruir**. Se reutiliza el contexto GL de `cine3d` y se crea un
pipeline paralelo de sombreado fotográfico, porque el pipeline de paleta es una seña de identidad de las series
médicas y no debe cambiarse.

Decisión registrada (ADR-002): **rama**. El prompt pide `feature/genesis-series`; el entorno de esta sesión sólo
permite publicar en `ccr-5e7e9c03-w46xc3`. El trabajo se publica ahí; renombrar/crear `feature/genesis-series`
es una operación de un comando que queda a decisión del director.
