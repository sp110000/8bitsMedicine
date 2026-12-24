# Referencias anatómicas del CS16: qué se consultó realmente (Fase A.1)

Fecha de consulta: 2026-12-11.

Las páginas web se leyeron con una herramienta de lectura automática:
- **«literal»**: texto devuelto tal cual por la herramienta;
- **«resumen»**: la herramienta devolvió solo un resumen generado por modelo. No se trata como verificado.

No se copió ninguna ilustración: las imágenes de las fuentes **no** se usaron como textura ni como calco. El modelo es una construcción geométrica propia.

## 1. Fuentes consultadas

| Fuente | URL | Estado | Qué verifica |
|---|---|---|---|
| UNSW Embryology, Carnegie Stage 16 (Hill MA) | embryology.med.unsw.edu.au/…/Carnegie_stage_16 | Cargada. Literal hasta ≈40 000 caracteres; el resto (ojo, oído, corazón, miembros en detalle), solo resumen | Ver §2 |
| UNSW Embryology, Carnegie Stage 17 | …/Carnegie_stage_17 | Cargada (mismo límite) | Rasgos que aparecen en CS17 |
| The Virtual Human Embryo (Endowment for Human Development) | ehd.org/virtual-human-embryo/stage.php?stage=16 | Cargada, literal | Longitud, edad, pigmento retiniano, placa del pie, espécimen de referencia |
| HDBR | hdbr.org | Solo la portada. Sin contenido por estadios | Nada específico del CS16 |
| 3D Atlas of Human Embryology (de Bakker et al.) | 3dembryoatlas.com | Solo la portada. Los PDF 3D por estadio no se abrieron | Nada específico del CS16 |
| de Bakker BS et al., Science 2016 | doi 10.1126/science.aag0053 | **403, inaccesible** | — |
| UNSW, comparación de estadios | …/Carnegie_stage_comparison | **404** | — |
| Langman 15.ª ed. esp. | (libro del director) | p. 270 consultada en fases previas (gónada indiferente). Capítulo de cabeza y cuello **no** reconsultado en esta fase | Gónada |
| Larsen 6.ª ed. | (libro del director) | Cap. 16 en fases previas. **No** reconsultado | Sistema urogenital |

## 2. Afirmaciones verificadas (literal)

**UNSW CS16**
- «Week 6, 37 - 42 days, 8 - 11 mm»; «GA - week 8».
- Rasgos que se pueden identificar en el estadio: «nasal pit, nasolacrimal groove, eye, 1st, 2nd and 3rd pharyngeal arches, 1st pharyngeal groove, maxillary and mandibular components of 1st pharyngeal arch, auricular hillocks, fourth ventricle of brain, heart prominence, upper limb bud, mesonephric ridge, lower limb bud, umbilical cord».
- «Eye showing retinal pigment, … cervical sinus, heart, developing arm with hand plate, foot plate».
- «nasal pits moved ventrally».

**EHD (Virtual Human Embryo), estadio 16**
- «greatest length of 8 to 11 mm and an estimated postfertilization age of 39 days».
- «The retinal pigment is distinct and the foot plate has formed».
- Espécimen de referencia: Carnegie #6517, 10,5 mm.

**UNSW CS17**
- «hand digital rays»; «external acoustic meatus»; «liver pronminance» (sic); «thigh, ankle».
- Por tanto, los **rayos digitales no se nombran en el CS16** y sí en el CS17. El modelo CS16 no los incluye.

## 3. Correspondencia con el modelo v1.1

| Estructura modelada | Base | Estado |
|---|---|---|
| Arcos 1, 2 y 3; primer surco; maxilar y mandibular | UNSW CS16 literal | Verificada |
| Montículos auriculares | UNSW CS16 literal | Presencia verificada. **Número (6) y disposición (3 + 3): solo resumen** ⚑ |
| Seno cervical | UNSW CS16 literal | Verificada |
| Fositas nasales y surco nasolagrimal | UNSW CS16 literal | Fosita modelada; **surco nasolagrimal no modelado** (limitación) |
| Pigmento retiniano | UNSW y EHD literal | Verificada |
| Cristalino (vesícula; cavidad en «D») | Solo resumen | ⚑ Modelado como disco claro pequeño |
| Fisura coroidea abierta | Resumen del CS17: «retinal fissure is largely closed» | ⚑ Modelada como muesca ventral; pendiente de verificación |
| Párpados | Resumen: surco palpebral en formación; pliegues en el CS17 | **No modelados** (correcto para el CS16) |
| IV ventrículo (techo delgado) | UNSW CS16 literal | Verificada. La depresión dorsal es una interpretación ⚑ |
| Prominencia mesencefálica, vesículas telencefálicas, flexuras cefálica y cervical | **No verificadas** en el texto literal de esta fase | ⚑ Morfología general clásica; requiere validación del director con su atlas |
| Prominencia cardíaca | UNSW CS16 literal | Verificada |
| Prominencia hepática | «liver» en CS16; «liver prominence» literal solo en CS17 | ⚑ Modelada moderada |
| Placa de la mano y placa del pie | UNSW y EHD literal | Verificada |
| Segmentos del miembro (brazo/antebrazo) | No verificados | No modelados |
| Somitas en superficie | No verificado en esta fase (afirmación de la Fase A basada en UNSW CS15) | Ausentes en el modelo ⚑ |
| Cordón umbilical | Literal | Verificada. Hernia fisiológica no verificada: no se modela |
| Cresta mesonéfrica | Literal | Verificada. Mesonefros interno modelado |
| Crestas gonadales, mesenterio, intestino, aorta | No verificados en esta consulta web (Langman p. 270; Mamsen 2012 de fases previas) | Topografía clásica ⚑ |

## 4. Qué haría falta para cerrar los ⚑ (sin coste)
- La página completa «Stage 16» del Virtual Human Embryo (`intro.php?stage=16`): no se abrió.
- El atlas HDBR (hdbratlas.org).
- Los PDF 3D del 3D Atlas, que requieren un lector 3D-PDF.

Cualquiera de ellos puede consultarlos el director. Si tiene acceso al capítulo de cabeza y cuello de Langman, pido que valide las prominencias encefálicas y las flexuras.
