# 8BM BioVisual Engine · Arquitectura de visualización biológica multiescala — v0.1 (propuesta)

Fecha: 2026-12-11 · Fase A.2.
- Nombre técnico provisional; el repositorio y la marca no cambian.
- Estado: **diseño**. Solo el canal híbrido de volúmenes está implementado (prototipo).

## 1. Estado actual (código real)

| Pieza | Archivo | Qué hace hoy |
|---|---|---|
| Compilador SDF → GLSL | `studio/cine3d/sdf.py` | Árbol de datos (primitivas, operaciones) → una función `mapS` compilada; ≤ 600 nodos; ≤ 160 instancias animadas (9 tipos); `beat`; `volume` (A.2) |
| Trazador + píxel | `studio/cine3d/renderer.py` | Trazado de rayos, una capa translúcida, cuantización a rampas, contornos, difusión ordenada opcional, texturas 3D (A.2) |
| Biblioteca | `studio/cine3d/library.py` + `masters/` | Entidades con escala, anclas, fuente y versión; `compose()` resuelve relaciones por anclas |
| Mecanismos | `studio/cine3d/mechanisms.py` | Funciones deterministas t → instancias por grupo; con declaración de evidencia |
| Dirección | `studio/cine3d/director.py` | Plan JSON validado (cámaras, cortes, rótulos, transiciones, evidencia) → fotogramas con caché por plano |
| Evidencia | `studio/evidence.py` | Registros 1A-6, dominios, componentes (A.2), distintivo |
| Volúmenes | `studio/cine3d/volumes.py` | Malla ↔ SDF, pinceles, procedencia y licencia (A.2) |

**Escalas que existen hoy en `library.SCALES`:** molecular, subcelular, celular, histológica, embrionaria, orgánica, sistémica, organismo, cada una con su unidad declarada.

## 2. Limitaciones verificadas
1. **Una escena = un árbol SDF y un sistema de coordenadas.** No hay jerarquía de escalas: «entrar» en una célula exige un corte de plano a otra escena (`transition_in: zoom_a_traves` hace un zoom 2D sobre el fotograma, no una transición 3D continua).
2. **Una capa translúcida** (medido en la Fase A.1 con la C-1). Ver `ESTRATEGIA_RENDER_HIBRIDO.md` §4.
3. **Instancias:** 160 por escena y 4 vec4 por instancia. Bastan para decenas de células o moléculas visibles, no para miles.
4. **El estado biológico vive en los mecanismos** (código Python por mecanismo), no en las entidades. No hay un modelo de estados reutilizable.
5. **Coste por fotograma:** crece con los nodos; cada píxel evalúa todo el árbol. Medido: CS16 v1.0 1,25 s, v1.1 1,9 s, ventana cardíaca 3,7 s (ss=2, 540×960).

## 3. Arquitectura propuesta

### 3.1 Escalas como «mundos» enlazados (no un único mundo)
Cada escala es una **escena propia** con su unidad física. Un **enlace de escala** conecta un ancla de la escena padre con la escena hija:

```json
{"from": "embrion.cut_gonadal_ridge", "to": "tejido_cresta", "factor": 1000, "label": "×1000 · esquemático"}
```

| Escala | Unidad | Representación preferente | Ejemplo existente |
|---|---|---|---|
| Macroscópica | mm-cm | SDF analítica + volúmenes horneados (órganos esculpidos) | `embryo_cs16` |
| Tisular | 10-100 µm | `tissue_block`, láminas, poblaciones instanciadas | `tejido` |
| Celular | µm | instancias con forma propia (`pgc_c1`) y orgánulos como sub-instancias | C-1 |
| Molecular | nm | glifos o modelos por dominios (gramática visual) | `union_scf_kit` |
| Genómica | nm (esquemático) | glifos de cromatina, ADN y ARN; nunca atómico salvo justificación | — |

**Transiciones:** se combinan tres recursos existentes, sin motor nuevo:
- (a) una cámara que entra hasta llenar el encuadre con la estructura de enlace;
- (b) un fundido o disolución (`dissolve`);
- (c) la escena hija empieza con la cámara equivalente.

El **rótulo de escala** («×1000», «esquemático») es obligatorio en cada enlace: el validador lo exigirá, igual que exige `time_note`.

**Distinción obligatoria:** escala real (barra calibrada con `mm_per_unit`), ampliación (factor declarado) y esquema (sin barra, con el rótulo «representación esquemática»).

### 3.2 Niveles de detalle por propósito pedagógico
Cada entidad declara representaciones alternativas, por ejemplo `representations: {"glifo": …, "dominios": …, "estructura": …}`. El plan elige una por plano. **No hay LOD automático por distancia:** la elección es pedagógica.

### 3.3 Capas del sistema
1. **Datos científicos:** entidades, estados, expresión y evidencia. JSON validado y sin código.
2. **Comportamiento:** mecanismos dirigidos por estados (ver MODELO_ENTIDADES §4) que producen cambios de estado en el tiempo.
3. **Representación:** mapea el estado a la geometría (forma, receptores, posición, material).
4. **Render:** compilador SDF, volúmenes, instancias, capas translúcidas y píxel.

Hoy las capas 2 y 3 están mezcladas dentro de cada mecanismo.

## 4. Dependencias y riesgos
- **Dependencias:** ninguna de pago. numpy, scipy, scikit-image y moderngl ya están. Blender es opcional para esculpir.
- **Riesgos:**
  - complejidad del validador;
  - coste de render en escenas densas;
  - que se lea «escala real» donde hay un esquema (lo mitiga el rótulo obligatorio).

## 5. Compatibilidad
- Todo es aditivo: escenas, planes y entidades actuales siguen válidos.
- Los enlaces de escala son una clave nueva y opcional del plan.

## 6. Costes
- **Medidos:** ver `ESTRATEGIA_RENDER_HIBRIDO.md` (benchmark A.2).
- **Estimados, sin medir:**
  - enlaces de escala ≈ 1-2 días;
  - modelo de estados ≈ 1 semana;
  - capas translúcidas por pelado ≈ 1-2 semanas.

## 7. Fases
1. Enlaces de escala y validador de rótulos.
2. Modelo de estados y capa de representación.
3. Volúmenes en producción (si la Fase A.2 se aprueba).
4. Transparencia multicapa.

Detalle en `ROADMAP_CAPACIDADES_STUDIO.md`.

## 8. Criterios de aceptación
- Una transición embrión → cresta gonadal → C-1 con rótulos de escala correctos.
- Ninguna regresión en las imágenes doradas.
- Coste por fotograma medido y dentro de lo que el director apruebe.
