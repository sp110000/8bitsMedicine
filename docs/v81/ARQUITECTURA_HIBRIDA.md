# Decisión de arquitectura V8.1: motor híbrido 2.5D + 3D SDF

## Pregunta

¿Basta la arquitectura 2.5D de V8 (`studio/cine`) para un estudio cinematográfico biomédico, o hace falta 3D?
Se evaluaron tres opciones con el **mismo sujeto y el mismo encuadre** (embrión CS13 + saco vitelino), en el
mismo equipo (4 CPU, sin GPU, Mesa llvmpipe): ver `docs/v81/motores/comparativa.png` y `tiempos.json`.

| Capacidad pedida | V8 2.5D | cine3d (ModernGL, SDF) | Blender (bpy EEVEE/Cycles) |
|---|---|---|---|
| Geometría 3D real, profundidad y oclusión | capas con z por objeto; no hay volumen | **sí** (campo de distancias, profundidad por píxel) | sí (mallas) |
| Sombras dinámicas | sombra proyectada 2D | **sí** (sombras suaves por trazado de rayos) | sí |
| Materiales translúcidos | no | **sí** (2 pasadas: amnios, citoplasma de CGP, endotelio) | sí (SSS, transmisión) |
| Iluminación volumétrica | no | niebla por distancia (no dispersión real) | sí (EEVEE/Cycles volumétricos) |
| Deformación orgánica | por sprite/forma | **sí** (desplazamiento por ruido, uniones suaves, pseudópodos animados) | sí (con rigging/modificadores) |
| Cámaras 3D (órbita, dolly, grúa, ruta, seguimiento) | 2D (pan/zoom) | **sí** | sí |
| Cortes anatómicos | dibujo de sección | **sí**: plano de corte animado sobre el volumen con materiales internos (tubo neural, aortas, intestino, crestas) | sí (booleanos, más laborioso) |
| Transiciones multiescala | zoom 2D | **sí**: zoom a través + disolución tramada entre escenas compuestas | sí |
| Identidad píxel-arte (paleta controlada, contorno, sin antialiasing) | sí | **sí, nativa**: el shader no produce color sino (luz, material, profundidad, borde) y la paleta la pone el «look» | no nativa: hay que reconstruirla con AOV + post-proceso |
| Generado desde datos (plan JSON) sin ejecutar código | sí | **sí** (lista blanca → GLSL) | requiere scripts Python de Blender por escena |
| Coste por fotograma 540×960 (CPU) | ~0,6–0,8 s | ~1,5 s (ss1) / ~3,5 s (ss2) | EEVEE ~9–14 s · Cycles 64 spp ~3,5–9 s (ruido) |
| Dependencias | NumPy/OpenCV | ModernGL + EGL (MIT) | Blender completo (GPL, ~400 MB) |
| Navegador / Colab gratuito | sí | sí (EGL en Colab; GPU T4 si la hay) | posible, pesado |

## Decisión

* **Motor principal para cinematografía: `cine3d`.** Aporta lo que el 2.5D no puede (volumen, oclusión real, cortes
  sobre el volumen, translucidez, cámaras 3D) y **conserva la identidad píxel** porque la paleta se aplica después
  del trazado. Se generó desde la misma biblioteca componible que usa el director.
* **Blender no se incorpora al flujo de render.** Se demostró que funciona headless (EEVEE y Cycles) y que puede
  renderizar exactamente la misma anatomía (exportada a OBJ con `export_mesh`), pero: no aporta identidad píxel sin
  un post-proceso propio, es 3–10× más lento en este hardware, exige scripts Python por escena (riesgo para planes
  generados por un LLM) y es GPL. Queda como **ruta opcional de exportación** (mallas OBJ para Blender o visores web).
* **El 2.5D de V8 sigue** para diagramas, HUD, gráficos explicativos y los proyectos existentes (compatibilidad).

## Estabilidad temporal

Datos: `docs/v81/estabilidad2d.json` (2.5D, cámara compensada) y `docs/v81/estabilidad3d/estabilidad3d.json` (3D).
Ver el informe `docs/V8.1.md` para las cifras y la discusión.
