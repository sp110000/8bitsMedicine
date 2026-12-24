# EP01 — Células germinales primordiales · GUION MÉDICO DEFINITIVO (para aprobación)

Embriología · U01 Gametogénesis · Modo G · v002 · Estado: **Revisado por IA — pendiente de aprobación médica y audiovisual**

## Objetivos de aprendizaje
1. Describir la especificación del linaje germinal y sus reguladores (BMP, SOX17, BLIMP1/PRDM1, TFAP2C), distinguiendo evidencia en primates, modelos in vitro humanos y ratón.
2. Trazar la ruta: pared del saco vitelino junto a la alantoides → intestino posterior → mesenterio dorsal → crestas gonadales (≈ semanas 4–6).
3. Reconocer el papel de SCF (KITLG)–KIT y la reprogramación epigenética.
4. Correlacionar con los tumores germinales extragonadales de línea media.

## Locución por plano (tiempos del vídeo entregado, 75,7 s)
| Plano | Tiempo | Locución | Afirmaciones |
|---|---|---|---|
| 1 Gancho | 0–7,5 s | Todos los óvulos y espermatozoides descienden de unas pocas células: las células germinales primordiales. | A1 |
| 2 Especificación | → | En primates se especifican en la segunda semana, en el amnios naciente o el epiblasto posterior. La señal BMP activa SOX17, BLIMP1 y TFAP2C, que encienden el programa germinal. | A2, A3 |
| 3 Saco vitelino | → | Hacia la cuarta semana se identifican en la pared del saco vitelino, cerca de la alantoides. | A4 |
| 4 Plegamiento | → | Con el plegamiento del embrión, esa región queda incorporada a la pared del intestino posterior. | A5 |
| 5 Corte | → | Desde su epitelio salen al mesénquima y avanzan por el mesenterio dorsal. | A6 |
| 6 Migración | → | Migran activamente, emitiendo pseudópodos, y colonizan las crestas gonadales entre la cuarta y la sexta semana. | A6, A7 |
| 7 SCF–KIT | → | El ligando SCF, unido al receptor KIT, favorece su supervivencia y su migración; gran parte de esta evidencia procede del ratón. | A8 |
| 8 Epigenoma | → | Mientras proliferan, borran gran parte de la metilación de su ADN y reinician el epigenoma germinal. | A9 |
| 9 Clínica | 64,4–73,9 s | **Vídeo entregado:** Se propone que algunas células extraviadas originan tumores germinales extragonadales en la línea media, como en el mediastino o la región sacrococcígea. | A10 |
| Cierre | 73,9–75,7 s | (sin voz) | — |

Edad: semanas posfecundación (no edad gestacional obstétrica). Tiempo biológico comprimido, indicado en pantalla.

## Correcciones propuestas para el plano 9 (requieren aprobación; NO aplicadas)
1. **Subtítulo (defecto confirmado):** el subtítulo grabado se limita a 3 líneas y la palabra final «sacrococcígea» **no aparece nunca en pantalla** (el SRT sí está completo). Corrección: dividir la locución en dos frases:
   «Se propone que algunas células extraviadas originan tumores germinales extragonadales en la línea media. Por ejemplo, en el mediastino o en la región sacrococcígea.» → dos subtítulos de 2–3 líneas (64,35–70,63 s y 70,91–74,32 s).
2. **Rótulos (precisión anatómica):** a ~5 semanas (CS13) el mediastino no está delimitado y el rótulo apuntaba a la prominencia cardíaca; «región sacrococcígea» apuntaba a la eminencia caudal del modelo. Propuesta:
   - «Región torácica (futuro mediastino)» → prominencia cardíaca.
   - «Eminencia caudal (futura región sacrococcígea)» → extremo caudal.
3. **Coste verificado:** sólo se re-renderiza el plano 9 (~380 fotogramas, ~42 min en CPU); los planos 1–8 se reutilizan de la caché (huellas comprobadas). Duración final ≈ 76,6 s. Plan: `projects/embriologia/ep01/propuesta_correccion_plano9.json`.

## Simplificaciones y limitaciones declaradas
- Un único modelo esquemático CS13 para todos los estadios; la localización de la 4.ª semana se muestra sobre él.
- Alantoides: recurso nuevo esquemático (tubo endodérmico intestino posterior → pedículo).
- Especificación (2.ª semana): bloque tisular genérico; no modela amnios/epiblasto de ese estadio.
- SCF–KIT: representación estructural esquemática; evidencia funcional mayoritariamente murina (en pantalla).
- Origen exacto de las CGP humanas no establecido; no se afirma que el saco vitelino sea el origen.
- Las afirmaciones A1, A4 y A5 se apoyan en libros de texto recomendados que NO se han consultado en esta producción.
