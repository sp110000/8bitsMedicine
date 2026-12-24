# Evaluación crítica de las capacidades del motor cine3d (Fase A.1)

Pregunta del director: ¿las limitaciones visuales proceden del modelo o de la arquitectura?

**Respuesta: de ambos, en proporciones distintas según el defecto.** La hoja de contacto v1.0 fallaba sobre todo por el **modelo** (cabeza, corazón y miembros) y por la **configuración** (luz, ruido). Pero la v1.1 ya roza un **techo arquitectónico real**: la calidad anatómica que se pide para «patrimonio permanente» no se alcanzará de forma sostenible solo con primitivas SDF escritas a mano.

## 1. Diagnóstico por capacidad

| Capacidad | Estado actual | ¿Límite real? | Evidencia |
|---|---|---|---|
| Primitivas SDF (esfera, elipsoide, cápsula, cono, toro, caja, cadena ≤ 64) | Suficientes para formas orgánicas **suaves** | **Sí, para la anatomía fina**: no hay superficies de forma libre, ni pliegues afilados controlados, ni perfiles curvos variables más allá de la cadena | Cabeza v1.1: 5 elipsoides + 7 cápsulas + 6 sustracciones para una aproximación; cada surco exige un objeto |
| Operaciones (unión suave, resta, nest, displace, shell, beat) | Correctas | Parcial: `nest` solo asigna material (por eso hubo que sacar el corazón); falta una deformación espacial general (doblar o retorcer a lo largo de una curva) | Error del corazón en la ventana (corregido) |
| Complejidad alcanzable | Límite de 600 nodos; el CS16 v1.1 usa ≈110 | No es el cuello de botella | Prueba `test_cs16_entity` |
| Coste de render | 1,7 s/fotograma (ss = 2) con el CS16 v1.0; v1.1 medido en el benchmark de esta fase | Crece con cada nodo, porque cada paso del trazado de rayos evalúa **todo** el árbol | Benchmark |
| Materiales | Rampas cuantizadas por material, con translucidez de 2 pasadas | Parcial: una sola capa translúcida; sin textura por posición (gradientes anatómicos solo por luz) | Ventana cardíaca |
| Iluminación | Clave + relleno + borde, sombras suaves, AO, SSS aproximado; ahora también clave relativa a la cámara | Suficiente para el estilo; ya no deja caras muertas | Diagnóstico V02 |
| Píxel / cuantización | Rampas + difusión ordenada opcional (nuevo) | No es un límite: es la identidad | — |
| Importación de mallas | `asset` importa **esqueletos** JSON de cadenas y elipsoides; **no** mallas | **Sí: límite principal para el futuro** | library.asset |

## 2. Propuesta (NO ejecutada): sistema híbrido SDF + volúmenes horneados

**Idea:** conservar el trazador SDF y el pipeline de píxel. Añadir un **tipo de nodo nuevo, `volume`**: un campo de distancia muestreado en una textura 3D (p. ej. 128³ en float16 ≈ 4 MB), generado **fuera de línea** a partir de una malla anatómica.

**Origen de las mallas:**
- modelos esculpidos por el estudio (Blender, gratuito);
- reconstrucciones de embriones con licencia compatible (p. ej. recursos CC-BY, si existen para el estadio);
- segmentaciones propias de series histológicas abiertas.

**Dentro del motor:** el volumen se comporta como cualquier primitiva. Admite unión suave con SDF analíticas, cortes, `nest` de tejidos internos (un volumen por tejido), `beat` y `displace`.

| Opción | Ventajas | Inconvenientes | Coste computacional | Compatibilidad |
|---|---|---|---|---|
| **A. Seguir solo con SDF analíticas** (actual) | Sin dependencias; paramétrico; diffs legibles; ya funciona | La anatomía fina cuesta horas por estructura; techo de fidelidad visible en cabeza, cara y miembros | El render crece con los nodos | Total |
| **B. Híbrido SDF + volúmenes horneados (recomendada)** | Fidelidad de malla con el mismo estilo, cortes y animación; activos reutilizables entre capítulos; se esculpe con herramientas de arte | Hace falta un paso de horneado (trimesh o mesh-to-sdf, gratuitos, en CPU); pesos binarios fuera de GitHub (Drive), igual que los pesos de modelos; los volúmenes se deforman peor (el latido se haría con piezas SDF analíticas) | Muestrear una textura 3D es **más barato** que evaluar ≈100 nodos; se espera igual o mejor rendimiento. Horneado: segundos a minutos por activo en CPU | Total: es un nodo nuevo y las escenas antiguas no cambian |
| C. Rasterización de mallas (motor nuevo o Blender) | Calidad máxima, ecosistema enorme | Se pierden cortes SDF, la identidad de píxel ya construida y la determinación; es una migración completa | Bajo por fotograma, alto en migración | Nula: reescritura |

**Recomendación:** B, en un futuro módulo autorizado («Fase de activos anatómicos»).
- Primer paso: un **prototipo de 1 día** con un volumen de prueba (la cabeza del CS16 esculpida), midiendo calidad y rendimiento frente a la v1.1.
- No requiere servicios de pago. Colab solo si el horneado de volúmenes grandes excede la CPU del contenedor (no previsto a 128³).
- **No se ha ejecutado ninguna migración.**

## 3. Mejoras de motor hechas en esta fase (dentro del alcance)
Todas son opcionales o compatibles con lo anterior:
1. Looks `neutro` y `atlas_v2`: clave relativa a la cámara y difusión ordenada. `atlas` no cambia.
2. `layout_labels` + `label_style: "v2"`: rótulos sin colisiones, legibles en móvil.
3. Corrección de escritura de uniformes con arrays recortados (fallo latente).
4. Tipo de instancia `pgc_c1` (C-1 con núcleo, nucléolos, reposo y migración) y mecanismo `celula_c1`. La CGP original no cambia.
5. Materiales nuevos al final de `BASE` y `body_wall` translúcido para ventanas anatómicas.
6. Evidencia por estado del mecanismo (`evidence_by`): la morfología de reposo es 1A; la migración, 4.
