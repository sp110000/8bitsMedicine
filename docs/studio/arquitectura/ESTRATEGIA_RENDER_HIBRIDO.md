# Estrategia de render híbrido e informe del prototipo de cabeza CS16 — v0.1

Fase A.2 · 2026-12-11 · Rama experimental `ccr-2fb3f87a-pvsg8a-fase-a2`. **Sin fusionar con producción.** La calidad anatómica y cinematográfica la valida la dirección, no estos números.

## 1. Alternativas investigadas y elección

| Alternativa | Veredicto | Motivo |
|---|---|---|
| Rasterizar mallas (pipeline clásico) junto al trazador SDF | No | Exige un segundo renderer y la composición de profundidades; rompe cortes, `nest` y materiales por región, que hoy son gratis en SDF |
| **SDF precalculada en textura 3D** (malla → rejilla) muestreada dentro del trazador | **Elegida** | Una primitiva más (`{"prim":"volume"}`); cortes, booleanas, `beat`, materiales y look siguen funcionando sin cambios en el renderer |
| Estructura de aceleración (BVH) sobre triángulos en GLSL | No ahora | Coste de implementación alto en GLSL 3.3; sin ventaja frente a la textura a esta escala |
| Rejilla dispersa (sparse/VDB) | No ahora | Sin biblioteca libre trivial en este entorno; 128³ densa ocupa solo 8 MB |
| Bibliotecas de malla → SDF (pysdf, trimesh…) | Falló la instalación (pysdf no compila) | Se escribió un canal propio con scipy y scikit-image (`studio/cine3d/volumes.py`) |

## 2. Qué se construyó (código real)
- `volumes.py`:
  - `grid_to_mesh` (marching cubes con malla cerrada);
  - `mesh_to_sdf` (distancia con cKDTree + signo por pseudonormal cerca de la superficie y por relleno lejos);
  - `brush_curve` (pinceles de surco);
  - `save`/`meta`/`load` con **licencia y procedencia obligatorias** y SHA-256.
- `sdf.py`: primitiva `volume`, `compile_scene_ex` (devuelve los volúmenes), `MAX_VOLUMES = 4`.
  `compile_scene` se mantiene idéntica para el código existente.
- `renderer.py`: crea una textura 3D por volumen (f32, filtro lineal).
- `embryo_cs16.py`: parámetro `head_volume`. **Solo la caja cefálica** se sustituye; el resto del embrión sigue siendo analítico.
- Variantes comparadas:
  - **A:** v1.1 analítica actual;
  - **B0:** ida y vuelta (analítica → malla → SDF);
  - **B2:** B0 + escultura con script (surco nasolagrimal y segundo surco faríngeo).

## 3. Resultados MEDIDOS (CPU, 4 núcleos, render por software; misma cámara, resolución y luz)

| Medida | A | B0 | B2 |
|---|---|---|---|
| s/fotograma, neutro, ss=2, 540×960 (media de 5 cámaras) | 2,73 | 2,71 | 2,71 |
| s/fotograma, atlas_v2 | 2,73 | 2,77 | 2,78 |
| IoU de silueta frente a A (lateral / oblicua / frontal) | 1 | 0,998 / 0,998 / 0,995 | 0,998 / 0,998 / 0,995 |
| Distancia superficie B → referencia 256³: media / p95 / Hausdorff | — | 13,2 / 18,8 / 58,1 µm | 13,7 / 19,2 / 176 µm (incluye los surcos esculpidos, que son cambios intencionados) |
| Vóxel | — | 53,7 µm | 53,7 µm |
| Memoria de textura adicional (teórica, calculada; sin GPU física: llvmpipe usa RAM — ver fase_a3/ACLARACIONES) | 0 | 8,4 MB | 8,4 MB |
| Disco (f16) | 0 | 4,2 MB | 4,2 MB |
| Preparación: rejilla GPU + marching cubes | — | 0,19 s | 0,19 s |
| Preparación: malla → SDF (CPU) | — | 93,5 s | 97,1 s (+ pinceles 0,14 s) |
| Malla | — | 71 872 vértices / 143 740 triángulos | ídem |
| Indicador de alta frecuencia (laplaciano medio, lateral) | 11,85 | 12,11 | 12,17 |

Los tiempos absolutos de esta tanda son mayores que los de la Fase A.1 (1,9 s), porque la máquina tenía otra carga. **La comparación válida es A frente a B dentro de la misma tanda:** el coste de render es **igual dentro del ruido** (±2 %). Esto está medido, no supuesto.

**Refinado algorítmico de malla** (Taubin + realce): desplaza los vértices 11-18 µm de media, por debajo del vóxel. **No aporta anatomía (resultado negativo).**

## 4. Observaciones visuales (para que la dirección las juzgue)
1. **Silueta:** prácticamente idéntica (IoU ≥ 0,995).
2. **Cortes:** en el corte sagital, B muestra correctamente el corazón dentro de la prominencia cardíaca. A lo oculta porque su distancia interior analítica está sobrestimada, así que la piel gana la asignación de material. **Esta es una ventaja real de B.**
3. **Deformación:** `beat` envolviendo un volumen compila (test). La deformación por dominio funciona igual que con la SDF analítica.
4. **Artefactos de B:**
   - textura fina de «piel de naranja» y pequeñas motas en primer plano por la interpolación trilineal a 54 µm;
   - estrías horizontales en el límite de la caja cefálica (costura analítica/volumen);
   - se pierde la variación de material por regiones dentro de la cabeza (A la tenía).
   Los grandes hoyos del primer horneado (errores de signo) **se corrigieron** con la pseudonormal.
5. **Escultura:** los surcos de B2 son poco visibles. La escultura por script **no sustituye** a una escultora o escultor. El valor del canal está en poder importar una malla esculpida a mano (Blender, libre), no en los pinceles.

## 5. Conclusión honesta
- **Ventajas demostradas:**
  - coste de render igual;
  - memoria pequeña;
  - cortes más correctos;
  - acepta mallas esculpidas, con procedencia y licencia trazadas;
  - compatible con todo el pipeline.
- **Ventaja anatómica NO demostrada todavía:** B0 y B2 se derivan de la misma anatomía analítica. Para mejorarla hace falta **esculpir a mano** sobre el OBJ exportado (`output/fase_a2/horneado/*.obj`) con referencias verificadas.
- **Artefactos pendientes:** costura de caja, textura de vóxel y materiales regionales.
  - Alternativas propuestas: mayor resolución (192³ ≈ 28 MB de GPU, no medido), mezcla suave en la costura, y un volumen de materiales (segunda textura con etiquetas).
- **Recomendación:** mantener A en producción. Aprobar B solo como canal para **importar escultura manual**, tras una prueba con una malla esculpida por una persona.

## 5b. ¿Se necesita GPU o Colab?
**No.** Todo se ejecutó en CPU. El horneado tarda unos 95 s por volumen.

## 6. Propuesta de transparencia multicapa (sin reconstruir el renderer)
- **Estado actual:** `SEE_THROUGH` admite una sola capa translúcida. El rayo continúa tras la primera superficie translúcida y elige un único material.
- **Propuesta en dos pasos:**
  1. **Pelado de profundidad acotado (2-3 capas) dentro del mismo sombreador:** el bucle del trazador acumula hasta K superficies translúcidas (front-to-back, alfa por material) antes de la opaca. Es un cambio local en `renderer.py`. Coste esperado aproximado: ×(1+K·0,5) en planos con capas. **Estimado, no medido.**
  2. **Cortes pedagógicos por capa:** un plano de corte por material (`cut: {material: "body_wall", plane: …}`) como alternativa a la transparencia cuando la lectura sea más clara.
- **OIT** (orden independiente, ponderada) no aplica: no rasterizamos. El pelado en el trazador ya es exacto en orden.
- **Aceptación:**
  - la ventana cardíaca muestra pared y corazón con dos capas sin ruido;
  - las imágenes doradas actuales no cambian con K=1.
