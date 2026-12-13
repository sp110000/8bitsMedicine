# Índices · Embriología y Capítulo 01 · V5

## 1. Índice general original de Embriología — NO DISPONIBLE EN EL PROYECTO
No he podido recuperar el índice original y **no lo reconstruyo de memoria** para no inventar títulos ni numeraciones.

Lo que consta:
- `docs/PROMPT_MAESTRO.md` (parte X) menciona un «temario oficial de **60 episodios en 13 unidades**». Ese texto se
  entregó en la conversación del 2026-12-10 y el documento indica que no se copió literalmente al repositorio.
- `data/curriculum/embriologia.json` (v1.0) contiene solo 2 entradas, en U1 «Gametogénesis», tema «Células germinales y
  herencia»: 1 «Células germinales primordiales» y 2 «Teoría cromosómica de la herencia». Su nota indica que el temario
  de 60 se importa aparte y que «no se inventan episodios ni se cambia la numeración».
- Búsqueda en Drive (carpetas «Embriología» y paquetes de guiones): no aparece el temario.

**Para completarlo:** basta con que la dirección aporte el temario (texto o archivo). Lo importaré con
`python -m studio curriculum-import` sin cambiar títulos ni orden.

### Discrepancias detectadas
1. **Terminología.** El temario habla de «60 *episodios*». La Biblia documental y la dirección actual usan «60
   *capítulos*», cada uno con varios episodios: el capítulo 01 tiene 16. Hay que fijar cuál es la unidad del temario.
2. **Jerarquía.** En `embriologia.json`, «Células germinales primordiales» es el *episodio 1* de U1. En la Biblia es el
   *Capítulo 01* (EP00-EP15).
3. **Configuración obsoleta en el prompt maestro** (30 fps, 60 s, Kokoro em_alex, marca arriba a la izquierda) frente a
   la producción vigente (24 fps, identidad BySP | VideoScope Films + historiasclinicas.net, duración libre).
4. **Numeración (NN/15)** con 16 episodios (EP00-EP15): es coherente porque EP00 es el prólogo, pero conviene
   confirmarla para los títulos públicos.

## 2. Índice oficial del Capítulo 01 · Células germinales primordiales
Títulos oficiales: guiones V4.1.1 (idénticos en V4 y V4.1), formato «Células germinales primordiales (NN/15) — título».

| Código | Título | Objetivo académico (canon V4.1.1) | Función narrativa | Narración ≈ |
|---|---|---|---|---|
| EP00 | Prólogo | Prólogo (exento de objetivos formales por norma). Función: situar a las CGP en el embrión de 5,5 semanas y en la transmisión hereditaria, anticipar su viaje y presentar la diferencia entre evidencia humana, modelos celulares y otras especies. | Apertura: el embrión de 5,5 sem y la promesa del viaje | 1:46 |
| EP01 | La línea germinal | 1. Definir célula germinal primordial. 2. Diferenciar línea germinal y línea somática. 3. Enumerar los marcadores que identifican a las CGP humanas y explicar por qué la expresión de OCT4/NANOG no implica pluripotencia. | Identidad: qué es la línea germinal | 1:57 |
| EP02 | Cronología del desarrollo | 1. Diferenciar edad posfecundación, edad gestacional y estadios de Carnegie. 2. Ordenar los eventos de las CGP entre la semana 2 y la 9 posfecundación. 3. Explicar por qué las equivalencias entre estadio, días y CRL son aproximadas. | Calendario: el mapa temporal | 2:54 |
| EP03 | El origen celular | 1. Comparar dónde se especifican las CGP en el ratón, el cerdo y el macaco. 2. Explicar por qué el origen humano no está resuelto. 3. Valorar el uso y los límites de las hPGCLC como modelo. | Origen: dónde nacen (incertidumbre humana) | 2:56 |
| EP04 | Señalización BMP | 1. Describir la vía BMP → receptor → pSMAD1/5/8 → núcleo. 2. Definir competencia y explicar su carácter transitorio. 3. Señalar el papel de WNT y ACTIVINA/NODAL y el nivel de evidencia en humanos. | Señal: BMP y competencia | 2:47 |
| EP05 | Especificación molecular | 1. Explicar las funciones de SOX17, TFAP2C y BLIMP1 (PRDM1) en la especificación humana. 2. Contrastar el circuito humano con el murino. 3. Reconocer CD38, la pérdida de SOX2 y el nivel de evidencia (H-iv frente a H). | Circuito humano SOX17-BLIMP1-TFAP2C | 2:51 |
| EP06 | Anatomía de la migración | 1. Localizar en 3D el saco vitelino, el alantoides, el intestino posterior, el mesenterio dorsal, la aorta, el mesonefros y las crestas gonadales. 2. Describir la secuencia topográfica de la ruta de las CGP. | Mapa 3D de la ruta | 2:40 |
| EP07 | Motilidad celular | 1. Distinguir el transporte pasivo de la migración activa. 2. Describir la hipótesis de salida tipo EMT. 3. Explicar el papel de las integrinas y la matriz extracelular. | Salir del epitelio y moverse | 2:23 |
| EP08 | Quimiotaxis | 1. Explicar los ejes CXCL12/CXCR4, KITLG/KIT y WNT5A/ROR2. 2. Distinguir la evidencia humana (expresión, modelos) de la funcional animal. 3. Analizar la controversia sobre las fibras nerviosas. | Orientarse: quimiotaxis | 2:35 |
| EP09 | Supervivencia y apoptosis | 1. Relacionar KITLG/KIT con la supervivencia de las CGP. 2. Describir la apoptosis dependiente de Bax de las CGP ectópicas. 3. Comparar la velocidad de proliferación humana y murina y su consecuencia epigenética. | Sobrevivir o morir | 2:24 |
| EP10 | Colonización gonadal | 1. Describir la llegada y la restricción del linaje en la cresta. 2. Explicar que el entorno somático determina la entrada en meiosis. 3. Delimitar los contenidos que corresponden a gametogénesis. | Llegar: colonización gonadal | 2:54 |
| EP11 | Reprogramación epigenética | 1. Describir con cifras la desmetilación del ADN en las CGP humanas. 2. Explicar los mecanismos propuestos (UHRF1, DNMT3, TET). 3. Identificar las regiones resistentes y distinguir asociación de hipótesis transgeneracional. | Borrar la memoria epigenética | 2:55 |
| EP12 | Impronta genómica | 1. Definir la impronta genómica y las ICR. 2. Explicar por qué la línea germinal debe borrar y reescribir la impronta. 3. Describir el momento del borrado en humanos y su relación con la enfermedad. | Impronta: borrar y reescribir | 2:45 |
| EP13 | Tumores extragonadales | 1. Relacionar la localización de los tumores germinales extragonadales con la ruta migratoria. 2. Clasificar por edad y relación con GCNIS (tipos I y II). 3. Comparar las teorías de origen y distinguir hipótesis de hecho. | Cuando el viaje falla: tumores | 2:53 |
| EP14 | Marcadores y pluripotencia | 1. Usar SOX17, CD38, SOX2 y CD30 para conectar las CGP con seminoma y carcinoma embrionario. 2. Explicar el papel de GCNIS e i(12p). 3. Distinguir pluripotencia por marcadores de pluripotencia funcional. 4. Sintetizar hecho, hipótesis y lo desconocido. | Marcadores compartidos y límites | 2:41 |
| EP15 | Síntesis y conclusión | 1. Integrar especificación, migración, reprogramación epigenética y correlación clínica en un modelo coherente, conservando el nivel de evidencia de cada parte. 2. Autoevaluar los objetivos principales mediante recuperación activa. | Síntesis y conclusión | 2:17 |

Duración narrada total ≈ 41:44 (4 595 palabras a 119 palabras/min). No incluye apertura, títulos ni cierres.

### Discrepancias de títulos entre documentos
- `PROPUESTA_CAPITULO01.md` (V1: MC00-MC08, 9 microclases) y `PROPUESTA_CAPITULO01_V2/V3` (MC00-MC15, con títulos
  como «Cronología de las CGP», «El circuito SOX17-BLIMP1-TFAP2C» o «Síntesis integradora y autoevaluación») difieren de
  los títulos V4+. Prevalecen los V4.1.1, que son los aprobados en estructura por la dirección.
- `DURACIONES_CAP01_V4_1_1.md` fija un límite de 3:00 por Short. Con esa norma, EP02, EP03 y EP13 la excedían. La
  directriz actual («no limitar artificialmente») la deja sin efecto, pero falta confirmar el formato de publicación.
