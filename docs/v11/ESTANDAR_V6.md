# Fase V6 — Estándar cinematográfico biomédico de BySP Studios

Estado: **en desarrollo** (primera iteración). La producción del EP06 no ha empezado. Las pruebas visuales esperan la
aprobación del director.

## 1. Identidad visual propia (no copia de referencias)
Las referencias (XVIVO, Drew Berry/WEHI, Markos Kay, David Goodsell) se usan como criterios, no como estilos a imitar:
- **Goodsell:** el citoplasma está abarrotado; la escala y la densidad molecular son datos, no decoración.
  Se aplica con `molfield` y estructuras PDB con procedencia.
- **Berry/WEHI:** la dinámica es molecular y estocástica; el movimiento se ralentiza y se declara («tiempo acelerado/ralentizado»).
- **XVIVO:** claridad narrativa del plano: un sujeto, profundidad de campo que guía y luz que modela.
- **Kay:** abstracción luminosa reservada a transiciones entre escalas; nunca sustituye a la anatomía.

Rasgos propios de BySP:
- paleta neutra fría de fondo con sujetos cálidos;
- colores convencionales declarados en pantalla;
- luz de contorno suave y perspectiva aérea;
- grano fino;
- rótulos con placa oscura;
- cámara documental: lenta, con foco físico (CoC limitado a 1/56 del ancho).

## 2. Catálogo de recursos 3D reutilizables (parametrizables, con fuentes)
| Recurso | Escala | Primitiva / mundo | Parámetros | Fundamento | Estado |
|---|---|---|---|---|---|
| Bicapa lipídica con colesterol, glucolípidos y proteínas de 7 hélices | nm | `bilayer` / `bicapa_lipidica` | densidad, asimetría, proteínas | D_HH 3,9 nm; área por lípido ~0,65 nm² | validado (B1) |
| Mitocondria con crestas lamelares | µm | `mitochondrion` / `organulos` | r, crestas, curvatura, sección | Frey & Mannella 2000; Cogliati 2016 | validado (O1) |
| **Aparato de Golgi + vesículas COPI** | µm | `golgi` / `organulos` | r, cisternas, paso, curvatura | Ladinsky et al. 1999; Klumperman 2011 | **nuevo, prototipo (O2)** |
| **RE rugoso + ribosomas en polisomas** | µm | `er_sheets` / `organulos` | r, láminas, paso | Shibata et al. 2010; Terasaki et al. 2013 | **nuevo, prototipo (O2)** |
| Cromatina / nucleosoma 1KX5 (atómico, orgánico) | nm | `chromatin_nucleus`, `perfiles_moleculares` | perfil, detalle | PDB 1KX5 | validado |
| Kinesina–microtúbulo | nm | `kinesin_transport` | paso 8 nm | PDB, ciclo ATP | validado |
| Tejido orgánico (epitelio, CGP, matriz, fibras, microvellos) | µm | `hindgut_tissue_v2` | densidad de fibras, grosor, microvellos | ver A3 | validado (A3) |
| Corte transversal del tronco ~CS16 | mm | `trunk_cross_section` | estadio, CGP | Carnegie | validado (EP06-B) |
| Embrión CS16 | mm | `cine3d_compose` | — | Carnegie | validado (EP06-A); faltan estados CS10–CS15 |
| Paisaje molecular mesoescalar | nm–µm | `cell_landscape` | — | Goodsell | validado |

Todos los colores de orgánulos y moléculas son convencionales (`basis` declarado en `data/materials/bio_pbr.json`).

## 3. Lista del director: estado honesto
| Tema | Estado tras esta iteración |
|---|---|
| Mitocondrias y crestas | hecho (O1) |
| Membranas / proteínas transmembrana | bicapa con proteínas genéricas de 7 hélices; faltan proteínas con PDB (p. ej. canales, integrinas) |
| RE, Golgi, ribosomas, vesículas | **prototipo nuevo (O2)**; faltan rampas de Terasaki, RE liso tubular y gemación animada |
| Núcleo, cromatina, ADN | nucleosoma y cromatina existentes; falta envoltura nuclear con poros |
| Citoesqueleto | microtúbulos y actina existentes en escenas moleculares; no integrados en la célula orgánica |
| Uniones celulares | **pendiente** (desmosomas, uniones estrechas y adherentes) |
| Matriz extracelular / espacio intercelular | A3 (fibras, matriz hidratada); falta membrana basal molecular |
| SSS, luz volumétrica, DOF físico | ya en el motor; DOF físico con CoC limitado (v5) |
| Transiciones entre escalas | TR-1/TR-2 existentes; falta el enlace E7→E8 del EP06 |
| Citoplasma abarrotado, no confeti | **pendiente prioritario**: O2 muestra orgánulos aislados sobre fondo vacío, que todavía parece de presentación |

## 4. EP06: pruebas de estándar (`projects/bysp/ep06/piloto_v6/`)
- **E1** (embrión), **E4** (corte del tronco, con los 6 rótulos canónicos en orden) y **E8** (CGP en el epitelio).
  Abarcan las tres escalas del episodio.
- Narración y rótulos canónicos sin cambios. Solo se ajustaron textos internos de desarrollo
  («Escena orgánica v2» → «Intestino posterior, 4–5 semanas · recreación CGI»).
- Consulta científica pendiente para el director: el guion de E1 dice «embrión de 3 a 6 semanas», pero el modelo
  actual solo representa CS16 (5,5–6 semanas). **No he añadido el rótulo «3-6 semanas»** a un modelo que muestra un
  único estadio: hace falta animar estados CS10→CS16 o que el director decida.
- Perfil: producción 0,75; E8 también a 1,0 para comparar; escala adaptativa medida en GPU para E1, E4 y O2.
