# Reconstrucción anatómica basada en datos reales: fuentes, licencias y arquitectura híbrida (V6.3)

Consultado el 17-12-2026. Solo se importa lo que tiene una licencia compatible con uso comercial y atribución.

## 1. Fuentes investigadas
| Fuente | Qué ofrece | Formato | Licencia / acceso | ¿Uso en BySP? |
|---|---|---|---|---|
| **NIH 3D – Carnegie Human Embryo** (3DPX-016955 E12, 016954 E14, 016953 E16, 016952 E18, 016951 E20, 016950 E23) | mallas de superficie del embrión entero, obtenidas por segmentación de cortes seriados de la Carnegie Collection (HDAC, NMHM); escultura y reparación en ZBrush/NIH 3D | STL, GLB, WRL, 3MF, BLEND | **CC BY 4.0** (verificado en la ficha y en la API de cada entrada) | **Sí**: estadios 12, 14 y 16 importados; 18, 20 y 23 disponibles para episodios futuros |
| 3D Atlas of Human Embryology (Ámsterdam; de Bakker et al., Science 2016) | 14 PDF 3D interactivos, estadios 7–23, con anatomía interna segmentada de 34 embriones | PDF 3D | listado como **CC BY-NC-ND** (no comercial, sin derivados; no confirmado en el sitio oficial) | **No** para producción. Sí como referencia visual de validación (consulta, no copia) |
| Virtual Human Embryo (EHD/LSU; DREM, NICHD) | cortes histológicos seriados etiquetados de un embrión representativo por estadio (1–23) | imágenes web | términos de reutilización no publicados en lo consultado | referencia de validación; reconstruir desde los cortes exigiría permiso explícito |
| HDBR Atlas (Newcastle/UCL) | modelos 3D de embriones CS12–CS23 y fetos; tejido para investigación | visor web; modelos completos bajo solicitud | biobanco con licencia HTA y aprobación de proyecto; sin licencia abierta de modelos | no sin acuerdo formal; posible solicitud futura del director |
| Carnegie Collection (HDAC, NMHM) | especímenes y cortes originales | físico / imágenes | acceso de investigación | origen de las mallas de NIH 3D |
| UNSW Embryology (Hill MA) | textos, tablas de estadios, imágenes con licencias mixtas | web | variable por imagen | referencia textual de criterios morfológicos |

## 2. Arquitectura híbrida implementada
- `data/mallas/registro.json`: registro de mallas con licencia, atribución, método y API de origen. Una licencia no
  incluida en `LICENCIAS_OK` hace fallar la importación.
- `studio/render/malla_sdf.py`:
  1. descarga desde la API oficial;
  2. centra y normaliza;
  3. calcula la distancia con signo exacta cerca de la superficie (signo por paridad, reutilizando `studio/cine3d/volumes.py` de la Fase A.4);
  4. guarda el volumen con su ficha de procedencia (SHA-256 del STL original).
- La entidad `embryo_mesh` de la biblioteca cine3d se comporta como cualquier primitiva SDF: unión suave con
  geometría procedural, cortes, materiales con dispersión subsuperficial, rótulos anclados, ruta industrial GPU y
  resolución adaptativa.
- Ni las mallas ni los volúmenes entran en el repositorio (público): se regeneran de forma determinista en cada
  sesión de Kaggle (2,5–4,3 min por malla en CPU).
- Combinaciones que el motor ya soporta: mallas (volúmenes SDF), SDF procedural, sombreadores GLSL, datos
  volumétricos, PDB (`molfield`, perfiles moleculares), materiales biológicos y cortes (`cut`).
- Combinaciones pendientes: deformación animada de mallas (los volúmenes son rígidos; solo admiten transformación
  de dominio) y morfogénesis continua entre mallas de estadios distintos.

## 3. Comparación: procedural frente a reconstrucción (`output/v11/ep06_piloto_v62/comparativa_procedural_vs_reconstruccion.png`)
Filas: estadios 12, 14 y 16. Columnas: procedural BySP, reconstrucción vista izquierda, reconstrucción vista derecha.

| Criterio | Procedural | Reconstrucción Carnegie |
|---|---|---|
| Proporción cefálica | cabeza poco diferenciada | prosencéfalo, mesencéfalo y rombencéfalo reconocibles |
| Curvatura | arco regular | curvatura real con flexuras cefálica y cervical |
| Arcos faríngeos | elipsoides | arcos y surcos reales |
| Somitas | relieves regulares | relieve somítico visible (E12, E14) |
| Prominencia cardíaca | esfera | volumen y posición reales |
| Ojo / oído | fosita esquemática | región óptica y ótica reales |
| Miembros | cilindros | esbozos y placas reales (E14, E16) |
| Saco vitelino / pedículo | sí (esquemático) | no incluidos en la malla (cordón cortado) |
| Anatomía interna | no | no (malla de superficie; el atlas de Ámsterdam la tiene, pero con licencia NC-ND) |

Defectos de la reconstrucción:
- la malla E12 está abierta ventralmente (se ve el interior);
- las mallas no incluyen saco vitelino, amnios ni vascularización;
- superficie suavizada en ZBrush (no es histología cruda).

## 4. Validación por estadio (criterios morfológicos de Carnegie; edades solo estimadas)
- **Estadios 12, 14 y 16:** reconstrucciones de especímenes reales de la colección que define los estadios, así que
  la morfología externa es de referencia. Falta revisarlos frente a las fotografías del Virtual Human Embryo desde
  varias vistas: lo propongo para la revisión del director.
- **Estadios 9, 10, 11, 13, 15 y 17:** no hay una malla abierta compatible. Siguen siendo procedurales y se rotulan
  «modelo procedural esquemático». Se pueden reconstruir con mayor fidelidad usando las mallas 12, 14 y 16 como
  anclas morfológicas, con cambios restringidos y documentados por hito.
- **Edades:** todos los rótulos dicen «edad estimada aprox.». El estadio se asigna por morfología.

## 5. Atribución obligatoria (en pantalla y en créditos)
«Modelos de embriones: Carnegie Human Embryo Stages 12, 14, 16 — NIH 3D (3DPX-016955, 016954, 016953), kbrowne;
Carnegie Collection of Embryology, Human Developmental Anatomy Center, National Museum of Health and Medicine.
CC BY 4.0.»

## Resultado de la prueba híbrida E1 (Kaggle 2×T4, kernel v11)
- Estadios 9–11 procedurales; 12, 14 y 16 son mallas NIH 3D (CC BY 4.0) convertidas a SDF con n=160. Los seis planos se renderizaron en Kaggle.
- El fundido final falló en Kaggle. El MP4 de 12,5 s se montó en local con ffmpeg xfade a partir de los seis segmentos.
- Los rótulos ya pasan a dos líneas y no se cortan en ningún estadio.
- Crítica:
  - Las mallas tienen un corte plano en el polo craneal: el SDF queda recortado en el borde de la caja. Hay que ampliar el margen.
  - Aparecen manchas oscuras (huecos y errores de signo por paridad).
  - CS12 sigue abierto ventralmente.
  - Los estadios 9–11 tienen mal encuadre: salen recortados y su nivel de detalle no es comparable al de las mallas. El salto 11→12 es evidente.
  - Faltan el saco vitelino y el pedículo en 12–16.
- **No aprobable como estándar.** Siguiente paso: ampliar el margen de la caja, usar signo por número de devanado o reparar la malla, unir el saco vitelino procedural y reencuadrar 9–11.

## V6.3 · Corrección de mallas (reparación r3)
- Pasos en `malla_sdf.reparar`, sin añadir anatomía:
  - conservar la componente conexa mayor;
  - cierre morfológico de 2 vóxeles y relleno de cavidades;
  - recomponer la SDF;
  - suavizado gaussiano de 1,2 vóxeles;
  - redondeo sustractivo del extremo truncado de la serie.
- Islas eliminadas: 6 en CS12. Vóxeles con signo corregido: 10 068 (CS12), 5 541 (CS14), 2 530 (CS16).
- Resultado: desaparecen las manchas oscuras por huecos.
- Limitación de la fuente: la bóveda craneal sigue casi plana, porque la serie de cortes original termina ahí (comprobado en el perfil de ocupación del volumen). No se inventa forma.
- La huella de los planos `cine3d_compose` incluye ahora las fichas de volumen (sha256).
- Progresión E1 r3 en Kaggle 2×T4: 0,067–0,113 s/fotograma por segmento. Faltan aún el saco vitelino y el pedículo en 12–16, y el reencuadre de 9–11.

## V6.3 · E4 corte transversal celular
- Nuevo primitivo reutilizable `epi_tubo` (`studio/render/corte_glsl.py`): epitelio tubular columnar o seudoestratificado con núcleos, membrana basal y uniones apicales.
- `trunk_cross_section` con `celular=true` compone:
  - neuroepitelio, endodermo, notocorda, endotelios, túbulos y conductos mesonéfricos, ectodermo;
  - mesotelio celómico y cresta gonadal engrosada;
  - mesénquima estrellado en Voronoi 3D;
  - CGP cortadas con núcleo.
- Las células sobresalen 6 µm sobre la matriz (relieve exagerado, declarado).
- Rendimiento en Kaggle 2×T4, perfil 0,75: 216 fotogramas en 122 s (0,57 s/fotograma); GPU al 89 %; 834 MB de VRAM.
- Crítica:
  - no hay eritroblastos (las luces vasculares son rojo plano);
  - los túbulos tienen aspecto de «rueda» demasiado regular;
  - el neuroepitelio es muy claro;
  - la cavidad celómica, con paredes planas, es heredada de la geometría esquemática;
  - los rótulos «mesénquima» y «epitelio celómico» no aparecen en los fotogramas revisados: hay que revisar la oclusión de sus anclas.
