# Estándar visual de BySP Studios — propuesta (pendiente de aprobación del director)

**Objetivo del director (2026-12-16):**
- calidad cinematográfica comparable a XVIVO y Markos Kay;
- rigor molecular de Drew Berry;
- coherencia espacial y densidad biológica de David Goodsell.

**Regla:** no se copian imágenes ni se usan como fondos o texturas. De cada referencia se extraen **principios** y se
reproducen con nuestro motor 3D (SDF, PDB y campos procedurales) y con datos científicos citados.

## 1. Qué aprendemos de cada referencia

| Referencia | Principio | Cómo lo reproduce nuestro motor |
|---|---|---|
| **MEB y crio-ET de matriz nativa** (Lansky 2019, J Struct Biol X 1:100002; imágenes del director) | La matriz es una **red jerárquica**: haces de fibronectina de 80–200 nm que se ramifican en filamentos de ≈ 20 nm. En las bifurcaciones se conserva el ancho total; hay afinamientos y superficies rugosas. El colágeno VI forma «cuentas en hilo» cada ≈ 85 nm, en retículos densos o abiertos. La red se apoya sobre las células y se ancla a ellas | Red de aristas de Voronoi horneada en textura 3D periódica (caché de geometría), con dos escalas: haces y filamentos finos. El grosor varía por fibrilla y engrosa en los nodos. Las fibrillas terminan en las membranas (anclaje) y son más densas junto a las células |
| MEB de células sobre matriz | La superficie celular nunca es lisa: pliegues, microvellosidades, ampollas y prolongaciones que tocan la red | Microestructura de superficie en el SDF, fundamentada caso a caso (§ 3) |
| **Advertencia científica sobre la MEB** | En MEB la muestra está deshidratada (secado de punto crítico): el gel de ácido hialurónico se colapsa y el espacio parece **vacío negro**. En vida ese espacio es un **gel hidratado** que expande los espacios intercelulares (Toole 2001; hialuronidasa en esclerotomo y esbozo del ala) | Medio intersticial participativo y heterogéneo, nunca vacío. Con la MEB se toma la geometría, no el «aire» |
| **Drew Berry** (WEHI) | Primero los datos: estructuras, dinámica y velocidades medidas de la literatura. Todo lo no dirigido se agita por movimiento browniano; los motores avanzan con dirección. El tiempo se ralentiza y se declara. El color sirve para separar componentes, no es una propiedad óptica real | PDB con procedencia (`studio/molecular`); movimiento térmico en `molfield` e instancias; velocidades citadas en los mundos; rótulo de tiempo y color convencional en pantalla |
| **David Goodsell** (PDB-101, CellPACK) | Densidad: el interior celular está ocupado en un 20–30 % por macromoléculas (bacterias; revisión de 2013). Cada compartimento tiene su población coherente. El color codifica compartimento y función | `molfield` con fracción de volumen declarada y medida por compartimento. Paleta por compartimento con leyenda. Empaquetado por receta, como autoPACK/cellPACK |
| **XVIVO** | Dirección cinematográfica: un sujeto protagonista, profundidad de campo corta, contraluz y luz de borde, perspectiva atmosférica, travellings suaves, materiales translúcidos con brillo húmedo | Profundidad de campo por CoC físico; contraluz y borde; medio participativo; cámara con splines Catmull-Rom; translucidez volumétrica de la célula protagonista |
| **Markos Kay** | Complejidad orgánica generativa: detalle procedural en varias escalas, translucidez y flujo | Ruido y teselaciones procedurales ligados a la biología (no decorativos) e interior volumétrico |

## 2. Criterios del estándar (verificables)

| Área | Criterio | Prueba |
|---|---|---|
| Geometría | Ningún mecanismo representado con primitivas genéricas: esferas, cápsulas o «cables» sin estructura | Revisión por plano y lista de primitivas del mundo |
| Geometría | Sin interpenetraciones injustificadas | Pruebas de holgura (`tests/test_v11_*`) |
| Superficie celular | Microestructura con base bibliográfica (pliegues, microvellosidades, ampollas, prolongaciones), sin irregularidad decorativa | Cada rasgo con cita en `CLASSIFICATION` |
| Matriz | Red jerárquica conectada (haces y filamentos), anclada a las células. Espacio intersticial hidratado, nunca aire ni vacío | Vista cercana: ramificación visible y medio presente |
| Óptica | A escala µm las células son casi transparentes: Δn ≈ 0,01–0,04 (Tuchin; la relación núcleo/citoplasma está en discusión). Se muestra **translucidez con contraste realzado** como convención declarada | Núcleo visible a través del citoplasma en la célula protagonista |
| Óptica | Colores convencionales siempre declarados; nunca presentados como color real | Rótulo «colores convencionales» |
| Densidad | Fracción de volumen macromolecular declarada por compartimento (citoplasma ≈ 20–30 %) | Medida en el mundo y escrita en el informe del plano |
| Movimiento | Agitación térmica en lo no dirigido; mecanismo dirigido con velocidades citadas; factor temporal en pantalla | Parámetros del mundo y rótulo |
| Luz | Luz clave, de relleno y de borde coherentes en todo el plano; sombras de contacto; perspectiva atmosférica del medio | Revisión de la hoja de fotogramas |
| Cámara | Cámara 3D dentro del mundo, sin zoom digital ni paralaje 2D; enfoque guiado al sujeto | Spec del plano |
| Escalas | Cambio de escala con continuidad geométrica (misma superficie en ambos niveles), niveles de detalle y transición declarada | Prueba de transición (§ 4) |
| Rendimiento | Se mide s/fotograma en el mismo plano antes y después de cada cambio, indicando la contención | `scripts/motor3d_bench.py` → `output/v11/state/motor3d_bench.jsonl` |

## 3. Célula germinal primordial: qué está fundamentado

| Rasgo | Evidencia | Cómo se muestra |
|---|---|---|
| Forma irregular con seudópodos durante la salida y la migración; redonda o elíptica al asentarse | Humano, ME: Fujimoto, Miyayama y Fuyuta 1977, Anat Rec 188:315 | Soma deformable con seudópodo anterior y lobulación de baja frecuencia |
| Prolongaciones citoplásmicas; protrusiones ricas en actina para pasar por espacios estrechos | Ratón: Gomperts 1994; Anderson 2000; Goodwin et al. (Sci Adv, lámina de luz) | Filopodios y prolongaciones que se extienden y se retraen |
| Microvellosidades (≈ 100 nm × 150–600 nm, hasta 2 µm) y ampollas | CGP de pollo, MEB (1978) | Por homología, declarado |
| Núcleo grande y redondo con nucléolos prominentes; citoplasma rico en glucógeno; gotas lipídicas | Humano, ME: Fujimoto 1977; estudio de 1993 (26–31 días); Fukuda 1975 | Interior volumético: núcleo, nucléolos, granulación de glucógeno y gotas lipídicas |
| Rodeada de células somáticas y en estrecho contacto con ellas; la fibronectina se concentra en los contactos de sus prolongaciones | Fujimoto 1977; mesenterio dorsal rico en fibronectina (ratón, 1986); García-Castro 1997 | Contacto con aplanamiento y densificación de la matriz en los contactos |

## 4. Prueba de continuidad multiescala (definición)

Recorrido: tejido → espacio intercelular → membrana celular → interior celular → núcleo → cromatina → ADN.

- Cada nivel es un mundo 3D con sus unidades (µm o nm).
- La transición entre dos niveles se hace sobre **la misma entidad**: la superficie de la membrana, la envoltura
  nuclear o la fibra de cromatina. En ese punto la geometría de ambos niveles coincide en posición, orientación y
  aspecto, y la mezcla se hace por nivel de detalle a lo largo de unos fotogramas.
- La escala (aumento) se rotula en pantalla durante todo el recorrido.

## 5. Estado de implementación por criterio (iteración 2, 2026-12-16)

Detalle y mediciones: `ITERACION2_ORGANICA.md`. **Pendiente de aprobación del director**; nada de esto desbloquea EP07+.

| Criterio | Estado | Evidencia o limitación |
|---|---|---|
| Sin primitivas genéricas | Parcial | La CGP ya no es una esfera (`organic_cell`) y la matriz es una red ramificada. Las células mesenquimatosas siguen siendo celdas de Voronoi suavizadas, sin microestructura |
| Sin interpenetraciones injustificadas | Hecho en el tejido | Envolventes de contacto; las fibrillas terminan en la membrana real (corregido: antes quedaban a ≈ 0,5 µm) |
| Superficie celular fundamentada | Hecho en la CGP | Cada rasgo citado en § 3; sin ruido decorativo. Las ampollas y las microvellosidades son por homología (pollo), declaradas |
| Matriz jerárquica e hidratada | Hecho | Haces y filamentos finos pericelulares con gel participativo. Las fibrillas finas se afinan hasta 0 (sin caras de corte) |
| Translucidez con núcleo visible | Parcial | Volumen interior con núcleo, nucléolos y orgánulos. A distancia media el núcleo apenas se insinúa; se subió σ del citoplasma (0,05 → 0,10 µm⁻¹, declarado en la spec) |
| Colores convencionales declarados | Hecho | Rótulos en pantalla y `basis` en `bio_pbr.json`. Los perfiles moleculares separan convención (CPK, paleta) de simulación física (crio-ME) |
| Densidad declarada | Parcial | Paisaje molecular ≈ 20 % (medida); la CGP no modela densidad molecular (escala µm) |
| Movimiento | Hecho en la CGP | Filopodios, ampollas y lobulación animados; gel con deriva. Factor temporal rotulado |
| Luz coherente | Parcial | Clave, relleno y borde comunes. El volumen de la CGP recibe luz sin sombras de la escena (solo la autosombra del núcleo): puede verse más iluminada que sus vecinas |
| Cámara 3D | Hecho | Travellings con splines y enfoque al objetivo. Corredores de visión despejados y declarados en la spec (`clear_path`) |
| Escalas | Parcial | Transición en 3 tramos con campo de visión real rotulado; los tramos son mundos distintos unidos por fundidos (declarado) |
| Rendimiento | Medido, no resuelto | El coste por fotograma sube con el contenido nuevo; ver `ITERACION2_ORGANICA.md` § 7–8 |
| Rótulos sin ocultación | Hecho | Prueba de visibilidad del ancla por profundidad y material (`layers._visible`, `qa_oclusion.jsonl`) |

## 6. Fuentes

Lansky Z. et al. 2019, J Struct Biol X 1:100002 (PMC7001979) · Fujimoto T., Miyayama Y., Fuyuta M. 1977, Anat Rec 188:315 ·
Gomperts M. et al. 1994, Development 120:135 · García-Castro M.I. et al. 1997, J Cell Biol 138:471 ·
Toole B.P. 2001, Semin Cell Dev Biol 12:79 · Goodsell D.S., Franzen M.A., Herman T. 2018 (PMC6186495) ·
Johnson G.T. et al. 2015, cellPACK, Nat Methods 12:85 (PMC4281296) · WEHI, perfil de Drew Berry (wehi.edu.au) ·
PDB-101, «Molecular animation Q&A» · XVIVO, *The Inner Life of the Cell* (SIGGRAPH 2006) · Markos Kay (mrkism.com) ·
Klein T. 2019, tesis TU Wien (construcción instantánea de entornos biológicos densos).
