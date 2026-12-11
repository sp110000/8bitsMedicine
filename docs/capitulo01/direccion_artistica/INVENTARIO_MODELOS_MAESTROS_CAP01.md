# Inventario de modelos maestros · Capítulo 01
Estado: **diseño conceptual para revisión; no se ha implementado nada**.

**Capacidades del motor.** Lo que figura como «Existe» se ha comprobado leyendo el código de `studio/cine3d/` (`library.py`, `mechanisms.py`, `looks.py`, `director.py`) en la rama actual y la documentación V8.1. **No se ha ejecutado ningún render para comprobarlo.** Lo que figura como «No existe» no aparece en el registro `ENTITIES` ni en `MECHANISMS`.

**Fuentes de referencia anatómica.** Se citan La = Langman 15.ª, Lar = Larsen 6.ª y los artículos del guion. Las figuras de los libros se usan solo como referencia anatómica: los modelos de Studio son originales y no copian ilustraciones.

**Convención de identificadores:** `CAP01-<grupo><nº>`.

**Leyenda de capacidad del motor:**
- ✅ existe y sirve tal cual;
- 🟡 existe una base, pero necesita parámetros o variantes nuevas (cambio de motor);
- ❌ no existe.

---

## A. Modelos embrionarios por estadio de Carnegie

### CAP01-A1 · Embrión maestro CS15-16 («E-M», prólogo y cierre)
| Campo | Contenido |
|---|---|
| Descripción | Embrión humano de ≈5,5 semanas posfecundación con exterior completo e interior visible por transparencia o corte |
| Fuente | La cuadro 6-4 (36-42 d: 9-14 mm, placas de las manos con radios digitales; 31-35 d: miembros superiores en paleta) y p. 270 (gónada indiferenciada); Lar Introducción (tabla de estadios); Ma (≈9 mm a 5,5 sem). ⚑ Asignación exacta CS15 frente a CS16 por verificar con la tabla de Carnegie (O'Rahilly, UNSW) |
| Escala | Embrionaria, ≈9-10 mm (CRL) |
| Estadio | CS15-16 |
| Morfología | Curvatura en C menos marcada que en CS13; cabeza grande; vesícula óptica con cristalino; fosita nasal; prominencia cardíaca y hepática; **miembros superiores en paleta o placa de mano incipiente, inferiores en paleta más pequeña**; cola corta; somitas; cordón umbilical con hernia fisiológica en formación ⚑ (verificar el estadio). Interior: tubo neural, notocorda, aorta dorsal (pares que se fusionan; ⚑ nivel por verificar), intestino posterior, mesenterio dorsal, mesonefros grandes, **crestas gonadales engrosadas** y CGP (C-1) en las crestas |
| Materiales y colores | Piel translúcida gris azulado rosada; interior con mesénquima violáceo; CGP en durazno (exclusivo) |
| Movimientos | Latido cardíaco lento (prominencia que pulsa); flujo en la aorta y los vasos umbilicales; leve deriva en el líquido amniótico; CGP con un pulso de luz lento |
| Episodios | 00, 10 (colonización), 15 |
| Motor | 🟡 Solo existe `embryo_cs13` (CS13-14: esbozos de miembros como elipsoides, 30 pares de somitas, interior con anclas en el plano de corte θ = −35°). **No hay variante CS15-16** |
| Limitaciones | Miembros = elipsoides sin placa de mano; sin cordón umbilical ni hernia; sin vesícula óptica ni cristalino detallados; anatomía esquemática y no a escala; un solo plano de corte predefinido |
| Desarrollo futuro | Parámetro de estadio (o entidad `embryo_cs15_16`) con miembros en paleta o placa, cordón umbilical, ojo y proporciones; anclas para la cresta y la ventana dorsal |

### CAP01-A2 · Embrión CS13 (≈4,5 sem, ≈5 mm)
| Campo | Contenido |
|---|---|
| Descripción | Estadio de la migración por el mesenterio dorsal |
| Fuente | Ma (4,5 sem, ≈5 mm, CGP en el mesenterio); La p. 270 |
| Escala / estadio | Embrionaria; CS13 |
| Morfología | Ya la implementa `embryo_cs13` |
| Materiales y colores | Como A1 |
| Movimientos | Latido, flujo aórtico, CGP migrando (instancias) |
| Episodios | 06, 07, 08, 09 |
| Motor | ✅ `embryo_cs13` con corte `emb.cut_trunk` y anclas `cut_aorta`, `cut_gut`, `cut_mesentery`, `cut_gonadal_ridge`, `cut_mesonephros`, `cut_coelom` |
| Limitaciones | Revisión científica de su morfología pendiente (V8.1 §10); el mesenterio es una cadena de esferas |
| Desarrollo futuro | Mesenterio como lámina; epitelio celómico diferenciado sobre la cresta |

### CAP01-A3 · Embrión CS10-12 (≈3,5-4 sem): plegamiento
| Campo | Contenido |
|---|---|
| Descripción | Embrión en plegamiento cefalocaudal y lateral que incorpora el saco vitelino dorsal como intestino |
| Fuente | La p. 89 (fig. 6-18), cap. 6; La p. 14 (fig. 2-1) |
| Escala / estadio | Embrionaria; CS10-12 |
| Morfología | Disco que se curva; pliegues cefálico y caudal; intestino anterior, medio y posterior; conducto vitelino; alantoides en el pedículo |
| Materiales y colores | Ectodermo azul pálido, endodermo ámbar, CGP en durazno |
| Movimientos | **Plegamiento animado** (protagonista del EP06); las CGP son arrastradas con el endodermo |
| Episodios | 02, 05, 06 |
| Motor | ❌ (el motor 2.5D V8 tenía el plegamiento como esquema; en cine3d no existe) |
| Limitaciones | El SDF permite deformar por parámetros, pero no hay entidad ni mecanismo de plegamiento |
| Desarrollo futuro | Entidad paramétrica «disco → tubo» con un parámetro de plegamiento animable |

## B. Disco embrionario y anexos

### CAP01-B1 · Disco bilaminar (2.ª semana) y trilaminar (CS6-7)
| Campo | Contenido |
|---|---|
| Descripción | Disco plano de epiblasto e hipoblasto; en CS6-7, estría primitiva y paso a tres capas |
| Fuente | La caps. 4-5; CV23 (embrión CS7, n = 1) |
| Escala / estadio | Embrionaria, ≈0,2-1 mm; días 8-19 |
| Morfología | Epiblasto cilíndrico dorsal; hipoblasto cúbico ventral; cavidad amniótica encima; saco vitelino debajo; estría primitiva caudal en CS6-7 |
| Materiales y colores | Epiblasto marfil; hipoblasto ámbar; amnios azul translúcido |
| Movimientos | Ingresión celular por la estría (gastrulación) |
| Episodios | 02, 03, 04, 15 |
| Motor | ❌ (existen `amnion` y `yolk_sac` sueltos; no hay disco ni estría) |
| Limitaciones | — |
| Desarrollo futuro | Entidad disco con capas y estría; variantes de especie: **cilindro de huevo de ratón**, disco del cerdo y disco del macaco con amnios, necesarias para el registro 2 |

### CAP01-B2 · Amnios
Membrana translúcida que envuelve al embrión maestro (A1) y el disco (B1). Fuente: La cap. 4. Escala embrionaria; CS6-16. Material azul translúcido. Movimiento: deriva lenta. Episodios: 00, 03, 15. **Motor: ✅ `amnion` (esquemática).** Limitación: tamaño único, sin pliegue. Desarrollo: ajuste a A1.

### CAP01-B3 · Saco vitelino con islotes sanguíneos
Esfera ventral. Fuente: La p. 14 (fig. 2-1), p. 270 (fig. 16-18 A). CS7-13. Material ámbar apagado con islotes rojos. Movimiento: flujo vitelino. Episodios: 02, 05, 06. **Motor: ✅ `yolk_sac`.** Limitación: sin islotes animados en 3D ⚑. Desarrollo: islotes y conducto vitelino.

### CAP01-B4 · Alantoides
Evaginación caudal del saco vitelino hacia el pedículo. Fuente: La p. 14, figs. 2-1 y 16-18 A. CS7-11. **Motor: ✅ `allantois`** (presente en `ENTITIES`, aunque no figura en la tabla de DIRECCION_3D). Limitación: esquemática. Episodios: 02, 03, 06.

## C. Anatomía de la ruta

### CAP01-C1 · Corte del tronco a la altura de la cresta gonadal
| Campo | Contenido |
|---|---|
| Descripción | Sección transversal con dorsal arriba |
| Fuente | La fig. 16-19 (6 sem) y p. 270; Lar cap. 16 (fig. 16.1, solo el pie) y cap. 1 (≈T10, bajo el epitelio celómico); Ma (fibras nerviosas autónomas) |
| Escala / estadio | Tisular, ≈0,5-1 mm de campo; CS13-16 |
| Morfología | Tubo neural y notocorda; aorta(s) dorsal(es) en la línea media; intestino posterior con luz; mesenterio dorsal; mesonefros laterales con túbulos; crestas gonadales en la cara medial del mesonefros bajo el epitelio celómico; celoma; **fibras nerviosas autónomas cerca de la aorta, presentes pero discretas** |
| Materiales y colores | Paleta de soma; CGP en durazno |
| Movimientos | Flujo aórtico; CGP en tránsito; corte que se abre con barrido |
| Episodios | 06, 07, 08, 09, 10 |
| Motor | ✅ Corte animado `cut: {plane: "emb.cut_trunk"}` sobre `embryo_cs13`, con anclas. 🟡 Faltan las fibras nerviosas, los túbulos mesonéfricos y el epitelio celómico como capa diferenciada |
| Desarrollo futuro | Esas tres estructuras; corte a nivel ajustable |

### CAP01-C2 · Intestino posterior y su epitelio (campo celular)
Epitelio endodérmico con C-1 incluida. Fuente: Ma; La p. 270. Escala celular. CS11-13. **Motor: 🟡** `tissue_block` + `cell_population(epi)` + mecanismo `tejido`; lámina plana, no tubo. Desarrollo: tubo epitelial con membrana basal (F2). Episodios: 06, 07.

### CAP01-C3 · Mesenterio dorsal (campo tisular)
Lámina de mesénquima entre el intestino y la pared dorsal. Fuente: La pp. 231-235, 270 (fig. 16-18 B). **Motor: 🟡** `tissue_block` + `cell_population(mesen)` + `ecm_fibers`; sin forma de lámina. Episodios: 06, 07.

### CAP01-C4 · Aorta dorsal con flujo
**Motor: ✅** `vessel` (endotelio translúcido) + `cell_population(rbc)` con flujo en el mecanismo `tejido`. Limitación: eritrocitos genéricos; en estos estadios son nucleados ⚑ (el material `rbc_primitive` existía en el 2.5D). Episodios: 06, 08.

### CAP01-C5 · Mesonefros
**Motor: 🟡** cadena epitelial dentro de `embryo_cs13`, sin túbulos ni glomérulos. Fuente: La cap. 16. Episodios: 06, 10.

### CAP01-C6 · Cresta gonadal
| Campo | Contenido |
|---|---|
| Descripción | Engrosamiento del epitelio celómico y del mesénquima subyacente que **se forma por sí mismo** (formación somática) y es colonizado por las CGP |
| Fuente | La p. 270; Lar cap. 16; Mt12 |
| Escala / estadio | Tisular → celular; CS13-17 |
| Morfología | Epitelio celómico que prolifera; cordones sexuales primitivos incipientes; CGP envueltas por células de soporte |
| Movimientos | Proliferación del epitelio (antes de la llegada y acelerada después); CGP rodeadas |
| Episodios | 06, 09, 10, 15 |
| Motor | 🟡 Cadena `ridge` dentro de `embryo_cs13`; sin escala celular propia |
| Desarrollo futuro | Bloque tisular de la cresta con E2 (células de soporte) |

## D. Célula germinal primordial maestra

### CAP01-D1 · C-1, la CGP protagonista
| Campo | Contenido |
|---|---|
| Descripción | La célula que el espectador sigue en todo el capítulo |
| Fuente | Morfología de la CGP: célula grande y redondeada, citoplasma claro, núcleo grande con nucléolo prominente, pseudópodos al migrar (La p. 270; Lar fig. 1.1C, solo el pie); fosfatasa alcalina y KIT en la membrana (Ir, Ma) |
| Escala | Celular (⚑ diámetro por verificar antes de rotular) |
| Estadio | Todo el capítulo |
| Morfología | Esfera ligeramente irregular; núcleo esférico central; nucléolo; en migración, forma polarizada con pseudópodos frontales y urópodo |
| Materiales y colores | Citoplasma durazno translúcido; núcleo durazno oscuro; nucléolo cálido; membrana con un borde ligeramente más claro |
| Estados | 1. Especificación (aparece en el disco, desde lo difuso) · 2. Reposo · 3. Migración (pseudópodos) · 4. Mitosis · 5. Apoptosis (solo en el escenario del ratón) · 6. Colonización (rodeada) · 7. Interior nuclear (EP11-12) |
| Episodios | Todos |
| Motor | 🟡 `cell_population(kind=pgc)`: instancias ≤ 96 por población (≤ 160 en total) con dirección y «motilidad» en el mecanismo `tejido`, que mueve las células por una polilínea. Material `pgc` = **verde azulado**, no durazno. Verificado en `sdf.py`: la CGP (`kind 0`) tiene citoplasma translúcido, **pseudópodo** animado según `mot`, núcleo opaco excéntrico y nucléolo. El shader **admite además los parámetros por instancia `div` (división en dos esferas) y `apo` (encogimiento con superficie irregular)**, pero ningún mecanismo registrado los anima hoy |
| Limitaciones | Mitosis y apoptosis solo como parámetros del shader, sin mecanismo que los controle; sin interior nuclear; el color no coincide con la identidad aprobada |
| Desarrollo futuro | Rampa durazno; mecanismo que anime `div` y `apo` (la apoptosis, solo en el escenario del ratón); LOD con orgánulos; enlace C-1 → H1 (interior nuclear) para el zoom a través |

## E. Células somáticas y de soporte

| ID | Recurso | Fuente | Escala | Motor | Episodios |
|---|---|---|---|---|---|
| CAP01-E1 | Células del mesénquima estrelladas | Histología general | Celular | ✅ `cell_population(mesen)` | 06-09 |
| CAP01-E2 | Células de soporte del epitelio celómico (precursoras de pregranulosa o Sertoli) que envuelven a las CGP | La p. 270-272; Lar cap. 16 | Celular | ❌ | 10 |
| CAP01-E3 | Células de Sertoli con CYP26B1 (**ratón**, registro 2) | Lar cap. 16; Ve20, Ch20 | Celular | ❌ | 10 |
| CAP01-E4 | Epitelio intestinal | — | Celular | ✅ `cell_population(epi)` | 06-07 |
| CAP01-E5 | Células somáticas genéricas («línea somática») en gris azulado | — | Celular | 🟡 (`mesen` o `epi` con otro material) | 01 |
| CAP01-E6 | Eritrocitos primitivos nucleados | — | Celular | 🟡 `rbc` genérico | 06, 08 |

## F. Matriz extracelular, membrana basal e integrinas

| ID | Recurso | Fuente | Motor | Episodios |
|---|---|---|---|---|
| CAP01-F1 | Fibras de matriz (fibronectina, laminina, tenascina como sustratos **propuestos**) | Ro; Lar cap. 1 | ✅ `ecm_fibers` (≤ 40 fibras), sin distinción molecular | 07 |
| CAP01-F2 | Membrana basal bajo el epitelio intestinal | — | ❌ | 06-07 |
| CAP01-F3 | Integrina β1 (heterodímero α/β en la membrana) | An99 (ratón) | ❌ (solo existe el receptor KIT) | 07 |

**Regla:** F3 solo se muestra con el icono del ratón. El experimento se representa en quimeras con las CGP β1-nulas, que colonizan peor la gónada.

## G. Receptores, ligandos y señalización

| ID | Recurso | Registro de evidencia | Motor | Episodios |
|---|---|---|---|---|
| CAP01-G1 | BMP (dímero) + receptor + SMAD1/5/8 fosforiladas → núcleo | 2 (ratón, cerdo), 3 (hPGCLC), 4 (humano) | ❌ (solo `particles` genéricas) | 04 |
| CAP01-G2 | WNT3, NODAL/ACTIVINA como partículas de apoyo | 2, 3 | ❌ | 04 |
| CAP01-G3 | CXCL12 (partículas cian en gradiente) + CXCR4 | 2 (ratón, pez cebra), 3 (hPGCLC) | 🟡 `particles` + `receptor_population` (KIT, no CXCR4) | 08 |
| CAP01-G4 | KITLG (SCF) + KIT: unión, dimerización, autofosforilación | 2 (ratón); KITLG en tejido humano = 1 (tinción) | ✅ `union_scf_kit` (fases `t_union`, `t_dim`, `t_fos`) + `lipid_bilayer` | 08, 09 |
| CAP01-G5 | WNT5A / ROR2 | 2 (ratón) | ❌ | 08 |
| CAP01-G6 | Factores SOX17, TFAP2C y BLIMP1 como glifos sobre la cromatina | 3 (hPGCLC) | ❌ | 05, 15 |
| CAP01-G7 | Ácido retinoico y su degradación por CYP26B1 | 2 (ratón); cultivo humano = 3 | ❌ | 10 |

## H. Núcleo, cromatina, ADN, cromosomas y metilación

| ID | Recurso | Fuente | Motor | Episodios |
|---|---|---|---|---|
| CAP01-H1 | Interior nuclear (envoltura con poros, cromatina, nucléolo) | — | ❌ | 04, 05, 11, 12 |
| CAP01-H2 | Doble hélice con CpG y grupos metilo (esferas magenta) | Ta | ❌ | 11 |
| CAP01-H3 | Maquinaria UHRF1, DNMT3A/B, TET1/2 como glifos | Ta | ❌ | 11 |
| CAP01-H4 | Cromosoma X inactivo y su reactivación (pérdida de H3K27me3) | Ta; Lar cap. 2 | ❌ | 11 |
| CAP01-H5 | Par de homólogos con sellos de impronta materna o paterna; ICR | Ta; La p. 5; Lar cap. 2 | ❌ | 12 |
| CAP01-H6 | Gráfica de metilación con medianas (16 % → 4,5 %), con una nota de que son medianas por tramos | Ta | ❌ (gráfica = capa de montaje, no 3D) | 02, 11 |

## I. Modelos clínicos y anatomopatológicos

| ID | Recurso | Fuente | Motor | Episodios |
|---|---|---|---|---|
| CAP01-I1 | Figura corporal translúcida (recién nacido o adulto) con la línea media iluminada | DF, Zh | 🟡 `neonate` (silueta) | 13, 14 |
| CAP01-I2 | Teratoma sacrococcígeo (masa en la región sacrococcígea del recién nacido) **esquemático, no fotográfico** | La p. 67 (fig. 5-9, solo referencia); STRev | ❌ | 13 |
| CAP01-I3 | Localizaciones extragonadales (región sacrococcígea, cráneo/pineal-supraselar, mediastino, retroperitoneo) | DF; Bo25 | ❌ | 13 |
| CAP01-I4 | Panel inmunohistoquímico esquemático (SOX17, SOX2, CD30) frente a CD38 experimental | IHC; Ir | ❌ (capa gráfica) | 14 |
| CAP01-I5 | GCNIS en el túbulo seminífero (esquema) | Fi25, CM26 | ❌ | 13, 14 |
| CAP01-I6 | «Libros abiertos» para la discrepancia (esquema original, sin reproducir figuras) | — | ❌ (capa gráfica) | 13 |

**Regla clínica:** sin imágenes de pacientes reales ni fotografías clínicas. Todo es esquemático y original.

---

## Resumen de capacidades

| Grupo | Existe | Parcial | No existe |
|---|---|---|---|
| A | A2 | A1 | A3 |
| B | B2, B3, B4 | — | B1 (y variantes de especie) |
| C | C1 (parcial), C4 | C2, C3, C5, C6 | — |
| D | — | D1 | — |
| E | E1, E4 | E5, E6 | E2, E3 |
| F | F1 | — | F2, F3 |
| G | G4 | G3 | G1, G2, G5, G6, G7 |
| H | — | — | H1-H6 |
| I | — | I1 | I2-I6 |

**Lectura:** el motor actual cubre de forma razonable el **viaje anatómico** (EP06-09). No cubre los estadios tempranos (EP02-05), la escala nuclear (EP11-12) ni la clínica (EP13-14). Los requisitos de desarrollo están ordenados en `VIABILIDAD_TECNICA_STUDIO_CAP01.md`.
