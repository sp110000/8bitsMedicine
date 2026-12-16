# Motor de CGI médico 3D multiescala — estado, capacidades y demostración

Estado: **experimental, a la espera de la aprobación del director**. EP06 es solo el banco de pruebas.
EP07 y siguientes siguen bloqueados (`data/estandar/capitulo01_estado.json`).
Diagnóstico de la dependencia 2D: `docs/v11/AUDITORIA_2D.md`. Tejido y matriz extracelular: `docs/v11/MICROAMBIENTE_3D.md`.

## 1. Principio

Un mecanismo biológico es un **estado 3D en el tiempo**: posiciones, orientaciones, deformaciones y topología de
entidades con geometría. La imagen sale siempre de una cámara 3D con llaves, situada dentro del mundo.

| Capa | Módulo | Función |
|---|---|---|
| Mundo | `studio/worlds/*.py` | Estado por instante (`state(t)`, `apply`) y anclas 3D para la cámara y los rótulos |
| Compilador | `studio/render/scenegen.py` | Compila el SDF a GLSL: volúmenes PDB (`mvol`), campos moleculares, cuerpos rígidos, cajas envolventes |
| Bibliotecas | `tissue_glsl.py`, `dna_glsl.py` | Tejido y matriz; ADN B continuo |
| Render | `studio/render/sdf_pbr.py` | Trazado de esferas PBR con GGX, subsuperficie, oclusión ambiental, sombras suaves y medio participativo |
| Posproceso | `studio/render/post.py` | Profundidad de campo por profundidad real (CoC), bloom y gradación |
| 2D | `studio/render/layers.py` | Solo rótulos, leyendas y barra de escala, proyectados desde anclas 3D |

No se usan sprites, zoom digital, paralaje artificial ni fondos fijos como sustituto del mecanismo.

## 2. Matriz de capacidades (estado real, 2026-12-16)

| Escala | Estado | Qué hay | Qué falta |
|---|---|---|---|
| ADN y cromatina | **hecho** (este documento, § 3) | Nucleosoma con la superficie de PDB 1KX5 (6 etiquetas: H3, H4, H2A, H2B, esqueleto y bases). ADN B continuo de doble hebra con surcos, fosfatos y pares de bases. Fibra irregular de 10 nm sin choques. «Respiración» del extremo del ADN | Colas de histonas flexibles; remodeladores; transcripción |
| Proteínas y maquinaria | **hecho** (KIN-F) | Kinesina-1 desde PDB 4HNA, con paso mano sobre mano de 8 nm sobre un microtúbulo de tubulina α/β | El tallo enrollado y el conector del cuello están estilizados |
| Tejido, espacio intercelular y matriz | **hecho** (T3D-A) | Epitelio, membrana basal continua, mesénquima, matriz fibrilar, medio intersticial y CGP migrando | Mesenterio dorsal, cresta gonadal |
| Células | parcial | Células con forma Voronoi 3D que se deforman y nunca se interpenetran; CGP con protrusión, urópodo y núcleo | Superficie de la CGP lisa (faltan filopodios, ampollas y microvellosidades); vetas en prolongaciones mesenquimales |
| Membranas celulares | parcial | Membranas como superficies continuas a escala µm | **Bicapa lipídica molecular** (fosfolípidos, colesterol, integrina–fibronectina): pendiente |
| Orgánulos | **insuficiente** | El mundo `cell_landscape` tiene una mitocondria con crestas en placa y retículo, pero es estático y diagramático | Mitocondria con crestas tubulolamelares, RE, Golgi y dinámica: pendiente |
| Mecanismos dinámicos | **hecho** en tres | Migración celular; paso de la kinesina; respiración del nucleosoma | Uno por orgánulo y uno por membrana |

Decisión: el plano de orgánulos se revisó con una vista rasante de prueba y se dejó **fuera de la demostración**. Se
ve como una ilustración estática: placas planas, cadenas de cuentas y moléculas «confeti». Sería exactamente lo que el
director no quiere como representación principal.

## 3. Cromatina 3D (nuevo)

**Datos y modelo.** Fichas: `data/molecular/nucleosome_1kx5.json` y `studio/molecular/chromatin.py`.

- **Nucleosoma.** Superficie molecular de PDB 1KX5 (Davey 2002, rayos X, 1,9 Å, CC0).
  - Horneado a 0,13 nm con el volumen de masa real (202 nm³).
  - Etiquetas por átomo suavizadas en el sombreador: sin bordes en escalera.
- **ADN fuera de la partícula.** Modelo de doble hélice B, contrastado con el cristal (`measure()`):
  - 10,5 pb/vuelta y 0,334 nm/pb;
  - fosfatos a 0,95 nm del eje;
  - surco menor de 145°;
  - la fase se transporta y coincide con la medida en la unión.
- **Fibra.** Irregular «de 10 nm», con conectores de 25–50 pb (Ou 2017, ChromEMT). No es la fibra regular de 30 nm.
- **Disposición garantizada.** Comprobada en `tests/test_v11_cromatina.py` en t = 0–6 s:
  - superficie contra superficie, el mínimo entre nucleosomas es 1,87 nm;
  - ADN a ≥ 2,64 nm de las demás partículas;
  - radio de curvatura del conector ≥ 3 nm (sin codos);
  - remuestreo uniforme por longitud de arco.
- **Mecanismo.** Exposición espontánea del sitio del extremo de salida (Polach & Widom 1995; Li 2005):
  - los ~11 pb terminales se despegan del octámero y vuelven;
  - las demás partículas solo fluctúan (3°, 0,4 nm);
  - escala real de milisegundos, ralentizada y declarada en pantalla.
- **Nucleoplasma.** Proteínas de fondo con forma irregular, sin esferas, con densidad declarada. El recorrido de la
  cámara se vacía de ellas (`clear_path`).

**Correcciones de render de esta iteración** (afectan a todos los mundos):

| Problema | Causa | Corrección |
|---|---|---|
| Vetas tipo madera / marmoleado en sombras | Estimador de penumbra «mejorado» con pasos limitados sobre SDF no exactos | Modo `shadow_step`: paso denso creciente y estimador clásico k·h/t. Origen de la sombra empujado fuera de las vecinas. ADN simplificado en rayos de sombra |
| Facetas de vóxel en superficies PDB | Gradiente a la escala del vóxel | `normal_eps` (épsilon mínimo de la normal) |
| Aureolas naranjas al desenfocar | La profundidad de campo mezclaba primer plano y fondo | Desenfoque normalizado ponderado por el círculo de confusión, por nivel |
| Moteado naranja en ADN lejano | Aliasing de fosfatos y bases | Nivel de detalle por distancia a la cámara (16 → 38 nm) |

## 4. Demostración (banco EP06, 9,5 s, 1080×1920)

`python3 scripts/motor3d_entrega.py` encadena tres planos 3D ya renderizados. Cada uno tiene su mundo, su cámara 3D
móvil y su dinámica. La capa 2D lleva solo título, nota, rótulos anclados y una barra de escala, calculada con la
cámara real del fotograma en el plano de foco.

| # | Plano | Escala | Qué se mueve en 3D | Cámara |
|---|---|---|---|---|
| 1 | T3D-A, fotogramas 0–71 | 10 µm | La CGP migra entre células mesenquimales que se deforman; fibrillas de matriz y membrana basal | Travelling dentro del tejido |
| 2 | KIN-F, fotogramas 120–191 | 10 nm | La kinesina-1 da un paso mano sobre mano sobre el microtúbulo | Arco lateral que sigue al motor |
| 3 | M4 cromatina, fotogramas 0–83 | 10 → 5 nm | La fibra fluctúa y el extremo del ADN se despega del octámero | Acercamiento de 46 a 20 nm entre los nucleosomas |

**Evidencia de que es geometría 3D.** Además del vídeo:

- `M4_tres_vistas_mismo_instante.png`: el mismo instante (t = 3,3 s) desde tres cámaras separadas 77–109°, cada una
  renderizada de nuevo;
- `T3D-V_tres_vistas_mismo_instante.png`, en la entrega del tejido;
- `hoja_fotogramas.png`.

Salidas en `output/v11/motor3d/<fecha>/`, fuera de git.

## 5. Rendimiento medido

Contenedor: 4 CPU, sin GPU, Mesa llvmpipe.

| Plano | Resolución | Fotogramas | s/fotograma (media) | Contención |
|---|---|---|---|---|
| T3D-A tejido | 1080×1920 ss1 | 192 | 12,73 (mediana 11,46; sin los 2 primeros 12,39) | Sí: carga 4–5 (otros procesos en paralelo) |
| T3D-V vistas | 1080×1920 ss2 | 1 cada una | 54,6–59,7 | Carga 3,3–4,1 |
| M4 cromatina | 1080×1920 ss1 | 84 | 6,77 (mediana 6,74; sin los 2 primeros 6,44) | Parcial: carga 0,7 → 4,3 (vista previa en paralelo) |
| M4 vistas A/B/C | 1080×1920 ss1 | 1 cada una | 30,2–31,4 (incluye la compilación JIT) | Carga 1,7–2,9 |
| KIN-F kinesina | 1080×1920 ss2 | 317 | 5,96 | Render anterior |

Los dos primeros fotogramas de cada proceso incluyen la compilación JIT del sombreador (≈ 15–30 s). A 6,8 s/fotograma,
10 s de vídeo de cromatina cuestan ≈ 27 min de CPU en este contenedor.

## 6. Siguiente (orden propuesto, sin producir episodios)

1. **Bicapa lipídica molecular.** Fosfolípidos instanciados, colesterol, proteínas transmembrana e integrina–fibronectina.
   Debe enlazar con la membrana de la CGP del tejido.
2. **Orgánulos dinámicos.**
   - Mitocondria con crestas tubulolamelares (tomografía crio-ET), dinámica de fisión y fusión.
   - RE y Golgi.
3. **Superficie celular.** Filopodios, ampollas y microvellosidades en la CGP; quitar las vetas del mesénquima.
4. **Continuidad de escala.** Un plano continuo tejido → célula → núcleo → cromatina, sin cortes.
5. **QA de rótulos.** `layers.py` no comprueba si el ancla está tapada.
   - En la demostración, el rótulo de la membrana basal señalaba una célula mesenquimal que la tapaba; se retiró.
   - Corrección prevista: pase de profundidad del render y prueba de visibilidad del ancla.
6. **Rendimiento.** Caché de geometría estática (SDF en textura 3D). Investigar GPU gratuita legítima
   (`MICROAMBIENTE_3D.md` § 8; nada contratado).

## 7. Reproducir

```
python3 scripts/motor3d_specs.py                                     # M4 + vistas V4_A/B/C (deterministas)
python3 scripts/cap01_render3d.py projects/bysp/motor3d/M4_cromatina.shot.json
for v in A B C; do python3 scripts/cap01_render3d.py projects/bysp/motor3d/V4_$v.shot.json; done
python3 scripts/motor3d_entrega.py                                   # MP4 + hoja + tres vistas + medidas
python3 -m pytest tests/test_v11_cromatina.py -q
```
