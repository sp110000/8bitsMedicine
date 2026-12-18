# Auditoría V7 — repetición audiovisual EP07–EP13 (capítulo 01)

Fecha: 2026-12-18. Fuente de las cifras: `scripts/qa_repeticion.py 07 08 09 10 11 12 13` sobre los másters
`output/v11/epNN_final/trabajo/BySP_EPNN_es_1080x1920_24fps.mp4` (ejecución real en el contenedor, CPU sin contención
relevante). Datos completos: `docs/v11/auditoria_v7/similitud.json`.

**Método.** Muestreo a 1 fps del metraje de planos (sin la apertura de 1 s ni los créditos). Cada muestra se compara
con todas las del otro episodio:
- dHash de 64 bits;
- SSIM en gris a 36×64;
- SSIM sobre bordes, que es insensible al color y detecta los cambios solo cromáticos.

Se cuenta como «visualmente equivalente» una muestra con distancia de Hamming ≤ 10 y SSIM de bordes ≥ 0,6. Son
criterios descriptivos para localizar problemas: **no certifican originalidad**. La reutilización declarada (plantilla,
mundo y cámara de cada plano) se lee de los manifiestos.

## Diagnóstico global

- **Plantillas compartidas.** Los 49 planos de EP07–EP13 proceden de solo 15 plantillas de escena.
  - Microentorno E8b: 7 planos.
  - Membrana-núcleo T2: 6 planos.
  - Cromatina M4: 5 planos.
  - Paisaje celular: 4 planos.
  - Cuatro plantillas más se usan 3 veces cada una.
- **Origen del problema.** En V6 se asignó una plantilla a cada oración según el tema; no se construyó el mecanismo de
  cada oración.
- **Cámara y rótulos.** Las cámaras eran la trayectoria de la plantilla, estirada a la duración del plano. Los rótulos
  eran chips fijos que sustituían al mecanismo. Esto confirma la observación del director.

Matriz de equivalencia: fracción del metraje de la fila que tiene un equivalente visual en la columna.

|      | EP07 | EP08 | EP09 | EP10 | EP11 | EP12 | EP13 |
|------|------|------|------|------|------|------|------|
| EP07 |  –   | 0,23 | 0,16 | 0,05 | 0,00 | 0,15 | 0,26 |
| EP08 | 0,21 |  –   | 0,27 | 0,32 | 0,00 | 0,12 | 0,23 |
| EP09 | 0,08 | 0,25 |  –   | 0,18 | 0,05 | 0,09 | 0,25 |
| EP10 | 0,04 | 0,49 | 0,34 |  –   | 0,14 | 0,15 | 0,52 |
| EP11 | 0,00 | 0,00 | 0,04 | 0,26 |  –   | 0,89 | 0,26 |
| EP12 | 0,10 | 0,09 | 0,14 | 0,22 | 0,78 |  –   | 0,30 |
| EP13 | 0,27 | 0,35 | 0,41 | 0,57 | 0,13 | 0,18 |  –   |

## Tabla por episodio

Abreviaturas:
- «Tiempo compartido»: segundos de planos con equivalente visual en otro episodio (≥ 30 % del plano).
- Escenarios: plantilla de cada plano, de E1 en adelante.

| Ep. | Duración (planos/total) | Planos | Escenarios | Mecanismos representados | Planos reutilizados | Tiempo compartido | Deficiencias científicas | Deficiencias cinematográficas | Recursos nuevos necesarios | Propuesta |
|---|---|---|---|---|---|---|---|---|---|---|
| EP07 | 132,9 / 142,0 s | 6 | EMB10, EPI, MIGR, MICRO, RUTA, MICRO | CGP en tejido; migración ameboide genérica | E1 (= EP13 E4), E4 y E6 (= EP12 E6), E5 (= EP08 E4) | 46 s | No se ven la transición epitelio-mesénquima ni el paso por la membrana basal (E2), ni las adhesiones de integrina (E3); el transporte pasivo (E1) no se distingue del activo (E5) | MICRO repetido dentro del episodio; cámara de plantilla | Ciclo adhesión–desprendimiento (**piloto P07**); salida por la membrana basal; plegamiento del intestino con CGP pasivas | Conservar E3 (A_migracion). Rehacer E1, E2, E4, E5 y E6 |
| EP08 | 146,0 / 155,0 s | 7 | MICRO, CORTE, CELULA, RUTA, EPI, MIGR, MICRO | Ninguno específico de señalización | E1 y E7 (= EP12), E2 y E3 (= EP10), E4 (= EP07), E6 (= EP09) | 70 s | No se ve ningún gradiente, receptor ni polarización. CXCL12 uniforme frente a gradiente (E2) solo narrado. KITLG, WNT5A–ROR2 y el debate sobre los nervios, sin imagen | Recorrido de EP07 reutilizado como explicación de la señalización | Gradiente CXCL12 y CXCR4 (**piloto P08**); variante «CXCL12 uniforme → dispersión»; KITLG de membrana; fibras nerviosas simpáticas | Rehacer los 7 planos; conservar CORTE como establecimiento si se cambia la cámara |
| EP09 | 137,7 / 146,7 s | 7 | MICRO, MIGR, MITO, NUCLEO, CELULA, MEDIA, CORTE | Mitocondria genérica | E1 (= EP07), E5 (= EP10), E4 (= EP11), E7 (= EP08) | 38 s | La apoptosis (E3) no se ve: se muestra una mitocondria sin vía apoptótica; KITLG soluble frente a anclado (E2), ausente; la división celular (E5), ausente | Plano de mitocondria inconexo con el relato | Apoptosis (contracción y fragmentación, ya existe en P13); mitosis de la CGP; KITLG soluble y de membrana | Conservar MEDIA (E6). Rehacer el resto |
| EP10 | 159,4 / 168,3 s | 7 | RUTA, CORTE, NUCLEO, CELULA, EPI, EMB16, CROM | Llegada a la gónada (solo como ruta) | E4 (53 s = EP08 E3), E7 (= EP12), E1 y E2 (= EP08), E6 (= EP13) | 109 s | No se ve la cresta gonadal formándose desde el epitelio celómico (E2), ni la invasión (E1), ni la entrada en meiosis (E4–E5) | El episodio más derivativo después de EP11 y EP12 | Cresta gonadal 3D (epitelio celómico y mesonefros); colonización; ovogonias y entrada en meiosis | Conservar EMB16 (E6) como transición; rehacer el resto |
| EP11 | 159,8 / 168,8 s | 7 | CROM_A, NUCLEO, CROM, CROM_B, NUCLEO, CROM_C, CROM | Cromatina genérica | 7 de 7 (= EP12) | 140 s | No se ven la retirada de grupos metilo ni la pérdida de UHRF1 (E4), ni la reactivación del X (E5), ni las regiones que resisten (E6) | 89 % del metraje equivale a EP12 | Marcas de metilo en CpG que desaparecen por dilución en la replicación; X inactivo que se descompacta; regiones repetidas que conservan la marca | Rehacer todo el episodio; reutilizar solo la geometría del nucleosoma |
| EP12 | 142,7 / 151,7 s | 6 | CROM_B, NUCLEO, CROM, CROM_C, CROM_A, MICRO | Cromatina genérica | 6 de 6 (= EP11 y EP07) | 125 s | No se ve la impronta parental, borrado y reescritura (E1–E4); las 22 ICR (E3) solo como cifra; deleción 15q11-q13 (E5) sin imagen | Indistinguible de EP11 | Alelos materno y paterno con marca diferencial (ICR); borrado en la CGP y reescritura según el sexo; cromosoma 15 con deleción | Rehacer todo el episodio |
| EP13 | 160,9 / 169,9 s | 6 | MICRO, EMB16, CELULA, EMB10, NUCLEO, CROM | Ninguno tumoral | E3 (51 s = EP10), E4 (= EP07), E2 (= EP10), E6 (= EP11), E1 (= EP07) | 132 s | Sin anatomía ni histopatología: no se ven las localizaciones en la línea media (E2), los tipos I–V (E3), las alternativas de origen (E5) ni la distinción entre hipótesis y hecho | Muestra embriones y cromatina para hablar de tumores | Apoptosis frente a supervivencia, masa y corte histológico (**piloto P13**); mapa anatómico de la línea media (recién nacido y adulto: **modelo anatómico pendiente**) | Rehacer todo el episodio; P13 como núcleo de E1, E3 y E4 |

## Detector permanente

`scripts/qa_repeticion.py` queda como control de calidad entre episodios. Funciona así:
- Calcula la matriz de equivalencia y la de equivalencia solo cromática.
- Localiza los planos compartidos y su par en el otro episodio, e indica la plantilla de origen.
- No da veredicto de originalidad: el director decide sobre las repeticiones pedagógicas justificadas.

Pendiente de evaluar, con su coste:
- embeddings visuales abiertos (CLIP, ejecutado en la GPU gratuita de Kaggle);
- comparación numérica de trayectorias de cámara a partir de los manifiestos.

## Pruebas piloto (directiva 10)

Mundos nuevos en `studio/worlds/cap01_pilotos.py` y planos en `projects/bysp/pilotos_v7/`.

| Piloto | Mundo | Mecanismo | Cámara | Luz y paleta | Plano memorable |
|---|---|---|---|---|---|
| P07 (22 s) | `migracion_adhesion` | Protrusión → adhesión de integrinas → contracción → desprendimiento con fibra de retracción | Seguimiento lateral a ras de la matriz, luego desde debajo de las fibrillas, luego tres cuartos posterior | Ámbar cálido, sombras suaves | Las adhesiones vistas desde debajo de la matriz |
| P08 (22 s) | `quimiotaxis_gradiente` | Gradiente de CXCL12 por densidad, ocupación asimétrica de CXCR4, polarización y avance | Picado alto sobre el campo, luego a ras de la membrana del lado de la fuente, luego contraplano | Azul frío y oro | El campo de quimiocina con la célula girando hacia la fuente |
| P13 (24 s) | `teratoma_seccion` | Apoptosis de CGP extraviadas; una sobrevive (HIPÓTESIS); masa encapsulada; corte progresivo con quistes, cartílago, tejido neural, pigmento y grasa | Plano general del mesénquima caudal, luego empuje lateral, luego frontal al corte | Malva claro, estilo histológico | La sección que descubre los tejidos del teratoma |

Rótulos: uno o dos a la vez, anclados a la entidad (con control de oclusión) y solo mientras se explica. Al pie, una
línea de convenciones.
