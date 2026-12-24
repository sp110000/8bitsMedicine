# EP02 «Cronología del desarrollo» — nota de producción

Estado: **en producción · pruebas de escena para aprobación de dirección** (no hay aprobación médica definitiva).
Narración: V4.1.1, sin cambios de texto (`plans/ep02/ep02_narracion.json`), voz A.

## Realismo por plano (PROTOCOLO §5)

| Plano | Contenido | Nivel de realismo |
|---|---|---|
| E1 | Dos reglas (posfecundación / gestacional), desfase de 2 semanas, fórmulas sincronizadas con la voz («unas dos semanas antes» → EG = EPF + 2 semanas; «Aquí usaremos…» → EPF = EG − 2 semanas); espécimen CS16 en el día 37 | Eje abstracto + espécimen recreado |
| E2 | Serie Carnegie CS10–23 a escala relativa real (14 px/mm) con barra de 1 mm; travelling en 3 reposos; bandas de días por estadio; rótulo «estadios de Carnegie» | Especímenes procedurales (referencia de estilo: colección Carnegie/UNSW, no incrustada) |
| E3 | Encadenado: los especímenes se ordenan sobre el eje maestro (semanas posfecundación) | Abstracto + especímenes |
| E4 | Corte H&E del disco bilaminar → trilaminar; epiblasto resaltado; zona difusa de origen rotulada «esquema» | H&E recreado; zona = no observado en humanos |
| E5 | Plegamiento sagital: saco vitelino, alantoides, CGP incorporadas al intestino posterior | **Esquema** (proceso; rotulado) |
| E6 | Corte transversal H&E ~5 semanas; CGP intestino → mesenterio dorsal → crestas; reposos «4,5 semanas» y «5,5 semanas» | H&E recreado |
| E7 | Metilación CpG (mediana), embriones humanos: 16 % (5,5 sem) → ~5 % (7–9 sem); banda de migración 4–6 sem; sin puntos intermedios inventados (tramo discontinuo) | Gráfico (datos: Tang et al., 2015) |
| E8 | Pantalla dividida: ovario (nidos, profase I resaltada) / testículo (cordones en reposo) | H&E recreado |
| E9 | Eje completo; retroceso al inicio; la primera fecha (2–3 sem) se difumina con «?» | Abstracto |

Fuentes: matriz de evidencia V4.1.1 (tabla de estadios UNSW/Hill; Mamsen 2012; Tang 2015; Kobayashi 2017; Chen 2019; Langman 15.ª; Larsen 6.ª).

## Scripts
`scripts/ep02_secciones.py` (cortes) · `studio/cine3d/carnegie.py` (especímenes) · `scripts/ep02_escenas.py` (E1–E9) · `scripts/ep02_entrega.py` (montaje).

## Revisión de dirección científica (2026-12-13)
- E4, E6, E8: recuadro de referencia anatómica (localización del tejido y plano de corte) y pie con el tipo de corte: disco en vista dorsal con plano transversal; embrión CS15–16 con plano transversal a nivel del mesonefros; ovoides de ovario y testículo con plano y campo mostrado.
- E5: panel inferior sincronizado con el plegamiento: embrión recreado en 3D (CS10 → CS12, vista lateral, mismo sentido que el corte sagital) con su saco vitelino.
- E7: narración modificada por dirección: se elimina «y no después» («Al mismo tiempo, su genoma pierde metilación…»); misma voz A.
