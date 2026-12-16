# Microambiente tisular 3D — directiva 9 y cambio de arquitectura

Estado: **implementado y en validación**. Sustituye, como método principal para las producciones nuevas, a la
arquitectura «planos fijos 3D + capas 2D animadas» (scripts `epNN_escenas.py`, que se conservan solo por
compatibilidad histórica).

## 1. Arquitectura

| Capa | Qué hace | Qué NO hace |
|---|---|---|
| Mundo 3D (`studio/worlds/tissue_micro.py`, `hindgut_tissue`) | Entidades con geometría SDF real; estado por fotograma (posición, forma y orientación de la CGP; desplazamiento y deformación de las vecinas) | — |
| Biblioteca de tejido (`studio/render/tissue_glsl.py`) | Campos procedurales infinitos y recortados: miles de células y fibrillas sin un nodo por objeto | No usa sprites ni texturas de fondo |
| Render (`studio/render/sdf_pbr.py`) | Trazado de esferas PBR: oclusión, sombras de contacto, subsuperficie, medio participativo, profundidad de campo por profundidad real | — |
| Capas 2D (`studio/render/layers.py`) | Rótulos, subtítulos, gráficos y anotaciones, proyectados desde anclas 3D | No representan mecanismos biológicos |

El movimiento biológico ocurre en el mundo 3D (cambian centros, segmentos animados y la teselación). La cámara se
mueve dentro del tejido por un camino que el mundo despeja de células (`clear_path`). No hay zoom digital,
paralaje artificial ni animación de capas como sustituto.

## 2. Compartimentos representados (de la luz al mesénquima)

| Compartimento | Geometría | Material | Base |
|---|---|---|---|
| Epitelio endodérmico del intestino posterior | Columnas poligonales (Voronoi 2D en xz), seudoestratificado (núcleos a alturas distintas), ápice en cúpula, caras laterales en contacto (hendidura 0,24 µm) | `epithelium`, núcleos `c1_nucleoplasma` | ilustrativo |
| Complejo de unión apical (uniones estrechas + adherentes) | Cinturón en el borde lateral apical de cada célula | `mol_membrane_protein` (violeta, convención) | convención |
| Membrana basal (lámina basal: colágeno IV + laminina) | Lámina continua y ondulada, sin teselas ni anillos; base de las columnas epiteliales | `basement_membrane` (translúcida 0,35) | ilustrativo |
| Mesénquima esplácnico | Células estrelladas (Voronoi 3D: nunca se interpenetran; contactos donde las prolongaciones llegan a la cara común) | `mesen_cell` | ilustrativo |
| Espacio intersticial hidratado (ácido hialurónico, proteoglicanos, agua) | Medio participativo tenue (dispersión hacia delante); nunca vacío oscuro | niebla de color | ilustrativo |
| Matriz fibrilar (fibronectina, colágeno I/III) | Fibrillas onduladas con orientación preferente; terminan en las membranas (sitios de adhesión) y se apartan de la célula migratoria | `ecm` | ilustrativo |
| CGP | Soma + protrusión anterior + urópodo + lamela lateral (segmentos animados con unión suave); núcleo con nucléolos | `pgc_peach` (convención BySP) | convención |

Omitido a esta escala (declarado en `CLASSIFICATION["omitted"]`): glicocáliz y moléculas individuales (nm), vasos del
plexo vitelino, hemidesmosomas. Los hemidesmosomas tipo I son propios de epitelios estratificados. El endodermo
intestinal se adhiere a la laminina por integrinas sin esas placas.

## 3. Garantías geométricas (sin penetraciones injustificadas)

- **Célula–célula.** Cada célula mesenquimatosa queda recortada por su región de Voronoi menos `gap`, así que dos
  células no pueden ocupar el mismo espacio. El contacto se redondea con un máximo suave.
- **CGP–vecinas.** Las ranuras 3–4 forman la envolvente de la CGP y tienen el mismo eje que el cuerpo, con un margen
  ≥ el redondeo de la unión suave + 0,35 µm (prueba `test_envolvente_contiene_a_la_cgp`). Esa envolvente actúa de
  dos maneras:
  - **Empuje.** Desplaza los centros vecinos; el Voronoi se recalcula y las vecinas se deforman y se apartan.
  - **Recorte.** Lo que aún quede dentro se aplana contra la CGP. Las caras recortadas muestran citoplasma, nunca
    un núcleo expuesto.
- **Fibrillas.**
  - Recortadas por las células: terminan en la membrana.
  - Desviadas por la envolvente (deformación del dominio), así que no atraviesan la CGP.
  - Nunca por encima de la membrana basal.
- **Cámara.** Los centros a menos de `clear_r + 3` µm del camino se eliminan, y la geometría a < 2 µm se recorta.
  La cámara nunca queda dentro de una célula (prueba `test_camino_de_camara_despejado_en_los_planos`, que detectó un
  tramo final sin despejar).
- **Membrana basal.** Es continua por construcción (una sola superficie ondulada). El epitelio apoya su cara basal
  exactamente en ella; el mesénquima queda debajo, con matriz entre ambos (`ceiling_gap`).
- **Translucidez.** La CGP se dibuja opaca: con transmisión, se veían por transparencia células y fibras de detrás, y
  eso se leía como penetración.

## 4. Escalas y simplificaciones (declaradas en pantalla y en `CLASSIFICATION`)

| Elemento | Real | Mostrado |
|---|---|---|
| CGP | ≈ 12–15 µm | 12,4 µm (radio 6,2) |
| Célula mesenquimatosa | soma ≈ 8–10 µm | 5–7 µm de soma + prolongaciones de hasta ≈ 11 µm |
| Separación entre células mesenquimatosas | variable | 12 µm de media (Voronoi con jitter 0,8; 30 % de huecos) |
| Epitelio del intestino posterior | ≈ 15–25 µm de alto | 18 µm; columnas de ≈ 5,4 µm |
| Membrana basal | ≈ 0,1 µm | 0,5 µm (5×) |
| Fibrillas de fibronectina / colágeno | ≈ 10–100 nm | 0,1–0,2 µm de diámetro (≈ 3–10×) |
| Hendidura intercelular epitelial | ≈ 20 nm | 0,24 µm (≈ 10×) |
| Velocidad de la CGP | ≈ 30–60 µm/h (ratón) | 1,6 µm/s de pantalla (tiempo acelerado ≈ 100–200×) |

**Hipótesis.** La forma y la locomoción de la CGP (protrusión anterior, urópodo, ciclo de ≈ 3 s de pantalla) se
basan en el ratón (Molyneaux 2001; Gomperts 1994). En humanos solo está documentada la posición (Mamsen 2012); la
dinámica no se ha observado. La orientación preferente de la fibronectina en la ruta también es un dato de ratón
(ffrench-Constant 1991).

**Colores.** El color de la CGP es una convención (melocotón BySP) y el del complejo de unión también (violeta). El
resto son tonos ilustrativos de tejido no teñido.

## 5. Referencias

- Mamsen LS et al. 2012, *Int J Dev Biol* 56:771 — CGP humanas en el intestino posterior y el mesenterio dorsal.
- Molyneaux KA et al. 2001, *Dev Biol* 240:488 — migración de CGP en ratón (time-lapse).
- Gomperts M et al. 1994, *Development* 120:135 — morfología de las CGP migratorias.
- ffrench-Constant C et al. 1991, *Development* 113:1365 — fibronectina en la ruta de las CGP (ratón).
- Yurchenco PD 2011, *Cold Spring Harb Perspect Biol* 3:a004911 — composición de la membrana basal.
- Toole BP 2001, *Semin Cell Dev Biol* 12:79 — ácido hialurónico en el mesénquima embrionario.

## 6. Biblioteca reutilizable: qué cubre ya y qué falta

| Recurso | Estado | Reutilizable en |
|---|---|---|
| `bm_sheet` (lámina basal continua) | hecho | epitelios, endotelio, cresta gonadal, túbulos |
| `epi_field` (epitelio columnar/seudoestratificado con unión apical) | hecho | intestino, epitelio celómico (bajar `height`), tubo neural |
| `mesen_field` (mesénquima laxo + fibrillas + célula migratoria) | hecho | mesenterio dorsal, cresta gonadal, conectivo laxo |
| Conectivo denso (haces paralelos de colágeno), cartílago (lagunas + matriz), hueso | pendiente | capítulos posteriores (no los necesita el Cap. 01) |
| Endotelio + luz vascular, eritrocitos | pendiente | EP06 (aorta dorsal) si el guion lo pide |
| Moléculas de la membrana basal y de la matriz a escala nm (colágeno IV, laminina, integrinas, factores de crecimiento) | se componen con `molfield`/`mvol` existentes (escala nm, mundos aparte) | planos de zoom molecular |

**Limitaciones visibles en T3D-A** (revisión de los fotogramas, pendientes):
- La superficie de la CGP es lisa: le faltan filopodios, ampollas y microvellosidades.
- Hay vetas tipo madera en algunas prolongaciones mesenquimales.
- Entre t = 6 y 8 s la cámara se acerca demasiado a la CGP.

## 7. Rendimiento (medido en este contenedor: 4 CPU, sin GPU, llvmpipe)

Contención: la generación de la voz A (≈ 1,5 núcleos, 9 GB) corría a la vez. La apertura de EP06 estaba en pausa.

| Medida | Valor |
|---|---|
| Evaluaciones del SDF por píxel (rayo primario + translucidez), sin prepaso | 96–106 |
| Ídem con prepaso «cone marching» a 1/4 | 45 (−53 %) |
| Tiempo, vista de prueba 270×480 ss1: sin prepaso → con prepaso | 2,30 s → 1,84 s |
| Perfil del coste (ablación) | campo de mesénquima ≈ 60 %, fibrillas ≈ 35 %, epitelio y CGP < 5 % |
| Compilación del sombreador (JIT de llvmpipe, primer fotograma) | ≈ 25 s |
| 1080×1920 ss1, por fotograma (T3D-A, 192 fotogramas) | media 12,73 s; mediana 11,46 s (con contención: carga 4–5) |
| 1080×1920 ss2, vista fija (T3D-V, 3 vistas) | 54,6–59,7 s por vista |

**Cuello de botella.** Es la CPU por píxel: cada paso del trazado evalúa un Voronoi 3D de 27 vecinos. La densidad
de células no cambia el coste, porque se recorre igual. Optimizaciones aplicadas:

- hash vectorial único (−7 %);
- frontera de Voronoi aproximada con los 2 vecinos más próximos, en vez de una segunda pasada de 27;
- empuje evaluado solo cerca de la CGP;
- caja propia de las fibrillas;
- prepaso «cone marching» conservador;
- alcance de sombra limitado (sombras de contacto).

Sin GPU, la siguiente palanca grande es la caché de geometría: un campo de distancias precalculado en textura 3D
para el tejido estático lejano. Queda pendiente.

## 8. GPU gratuita legítima (investigación; nada contratado)

Ninguna opción es a la vez gratuita, autónoma y sin credenciales del director:

- **Kaggle Notebooks.** ≈ 30 h/semana de GPU, sin tarjeta de crédito. Requiere la cuenta y el token de API del
  director, y revisar si sus términos permiten render no analítico.
- **Google Colab gratuito.** Interactivo y con sesiones limitadas. Requiere su cuenta y su navegador.
- **GitHub Actions.** Sin GPU en los ejecutores gratuitos; usarlo para render masivo sería contrario a la directiva.

Ninguna se activa sin autorización expresa. Todas se pueden usar sin ejecutar nada en el computador personal del
director.

## 9. EP06 rediseñado como planos 3D dinámicos (propuesta; se renderiza tras aprobar la prueba)

| Plano | Narración (V5, literal en `plans/ep06/`) | Representación 3D | Mundo |
|---|---|---|---|
| E1 | ver el embrión en tres dimensiones, 3.ª–6.ª semana | órbita de cámara real alrededor del embrión | embrión CS16 (EP06-A) |
| E2 | CGP en la pared del saco vitelino, cerca del alantoides | travelling por la pared del saco con CGP en el endodermo | pendiente: `epi_field` bajo + mesodermo extraembrionario |
| E3 | plegamiento: el saco dorsal se incorpora y forma el intestino | deformación 3D del embrión en el tiempo (no capas 2D) | pendiente: plegado animado |
| E4 | corte transversal del tronco: intestino, mesenterio, aorta | cámara que desciende y recorre el corte (paralaje real) | `trunk_cross_section` |
| E5 | 4,5 semanas: CGP en epitelio y en el mesénquima del mesenterio | dos planos dentro del tejido: CGP basal en el epitelio y CGP en el mesénquima | `hindgut_tissue` (fase epitelio por añadir) |
| E6 | la ruta: saco → intestino → mesenterio → pared dorsal → crestas | cámara que sigue a una CGP por el corte, con marcadores 3D en ruta | `trunk_cross_section` (`pgc_stage: ruta`) |
| E7 | recuerda la línea media | encuadre 3D de la línea media + rótulo | `trunk_cross_section` |
| E8 | acercarse a una sola célula que debe abandonar el epitelio | acercamiento continuo de la escala tisular a la celular | `hindgut_tissue` |

Textos, flechas y gráficos van en la capa 2D (rótulos anclados a 3D).
