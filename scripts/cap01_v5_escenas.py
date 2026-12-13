"""Capítulo 01 · V5 (propuesta editorial): segmentación por escenas, visualización conceptual y etiquetas por episodio.
Cada escena = (párrafos de la narración que cubre [1-indexados], visualización científica, etiquetas, cámara/intención).
Las etiquetas siguen la norma de rotulado en reposo; los nombres son términos, nunca frases."""
E = {}
E["00"] = [
 ([1], "Embrión CS16 (NIH, escala de reconstrucción ≈10 mm) en giro lento; miembros superiores en paleta; región gonadal sin diferenciar.", ["5,5 semanas · aprox. 10 mm", "CS16"], "Órbita lenta que se detiene."),
 ([2], "Corte transversal del tronco: tubo neural, aorta dorsal, mesonefros y crestas gonadales; las CGP aparecen en la cresta.", ["tubo neural", "aorta dorsal", "mesonefros", "cresta gonadal"], "Dolly hacia el corte; reposo; rótulos secuenciales."),
 ([3], "CGP entre células somáticas; destino esquemático hacia óvulo y espermatozoide; línea germinal hacia la siguiente generación.", ["célula germinal primordial", "células somáticas", "óvulo", "espermatozoide", "línea germinal"], "Cámara fija; flechas que convergen."),
 ([4], "Disco embrionario de 2-3 semanas (esquema); migración en modelo de ratón (tiempo comprimido); doble hélice con pérdida progresiva de marcas 5mC.", ["esquema", "modelo: ratón", "ADN", "metilación (5mC)"], "Tres planos encadenados, uno por mecanismo."),
 ([5], "Tres fuentes de evidencia: embriones humanos, células humanas en cultivo, embrión de ratón.", ["embriones humanos", "modelo celular humano · in vitro", "modelo: ratón · E9,5"], "Planos fijos con identificación del modelo."),
 ([6, 7], "CGP ectópica junto a la cresta (hipótesis); pregunta final sobre la célula germinal.", ["cresta gonadal", "CGP ectópica", "hipótesis"], "Órbita corta que se detiene."),
]
E["01"] = [
 ([1], "Organismo humano translúcido: linajes somáticos (piel, músculo, corazón, neurona) que se ramifican y se detienen con el individuo.", ["línea somática"], "Travelling ascendente por el árbol de linajes."),
 ([2], "Un único linaje que atraviesa el borde del individuo y continúa en un embrión de la generación siguiente.", ["línea germinal", "gametos"], "Seguimiento del linaje que continúa; los somáticos se atenúan."),
 ([3], "Embrión de 4-5 semanas: las CGP aparecen antes que las gónadas y recorren el embrión hasta las crestas (ruta en luz tenue; anticipa EP06).", ["células germinales primordiales", "crestas gonadales"], "Grúa descendente; reposo antes de rotular."),
 ([4], "CGP 3D: núcleo con OCT4, NANOG, SOX17 y TFAP2C; KIT en la membrana; fosfatasa alcalina en superficie; se iluminan de forma secuencial.", ["OCT4", "NANOG", "SOX17", "TFAP2C", "KIT", "fosfatasa alcalina"], "Órbita que se detiene; aparición secuencial."),
 ([5], "Comparación: CGP frente a célula pluripotente con perfiles parcialmente coincidentes; prueba funcional (tres capas) solo en la pluripotente; DAZL al llegar a la gónada.", ["expresión", "pluripotencia", "DAZL"], "Pantalla dividida estática; transición temporal hacia la cresta."),
 ([6], "Calendario embrionario (semanas) sobre el que se coloca la CGP.", ["semanas"], "Travelling a lo largo del eje temporal."),
]
E["02"] = [
 ([1], "Dos relojes paralelos: edad posfecundación frente a edad gestacional (desfase ≈2 semanas).", ["posfecundación", "gestacional"], "Plano fijo comparativo."),
 ([2], "Serie de estadios de Carnegie por forma; bandas de incertidumbre en días y longitud.", ["estadios de Carnegie"], "Travelling lateral por la serie."),
 ([3], "Transición a la línea temporal maestra.", [], "Encadenado."),
 ([4], "Disco bilaminar (2.ª sem) → trilaminar (3.ª sem); epiblasto resaltado; zona de origen difusa (no observado en humanos).", ["epiblasto", "hipoblasto", "esquema"], "Corte del disco; zona difusa = desconocido."),
 ([5], "Saco vitelino y alantoides; CGP en su pared; plegamiento que incorpora el saco al intestino posterior.", ["saco vitelino", "alantoides", "intestino posterior"], "Revelación progresiva del plegamiento."),
 ([6], "Ruta intestino posterior → mesenterio dorsal → crestas; marcadores temporales 4,5 y 5,5 semanas.", ["mesenterio dorsal", "crestas gonadales", "4,5 semanas", "5,5 semanas"], "Seguimiento de la ruta; reposo en cada hito."),
 ([7], "Curva de metilación superpuesta al mismo eje (16 % → ≈5 %), simultánea a la migración.", ["metilación CpG (mediana)", "embriones humanos"], "Gráfico animado sobre el eje."),
 ([8], "Bifurcación ovario (meiosis desde el 3.er mes) / testículo (reposo).", ["ovario", "testículo", "meiosis"], "Pantalla dividida."),
 ([9], "El eje completo con la primera fecha difuminada.", ["?"], "Retroceso al inicio del eje."),
]
E["03"] = [
 ([1], "Disco embrionario humano con la región de origen difusa.", ["origen no observado"], "Plano fijo."),
 ([2], "Embrión de ratón E6-E7: epiblasto proximal con ~6 células Prdm1+; agregado de ~45 precursores en la base del alantoides junto a la estría primitiva posterior.", ["modelo: ratón", "Prdm1", "alantoides", "estría primitiva"], "Acercamiento al polo posterior."),
 ([3], "Disco de cerdo: CGP en el epiblasto posterior antes de la estría; contador ~60 → >300.", ["modelo: cerdo", "epiblasto posterior"], "Comparación de escala de disco plano."),
 ([4], "Macaco: CGP en el amnios naciente; frontera amnios-epiblasto con marcadores germinales.", ["modelo: macaco", "amnios", "frontera amnios-epiblasto"], "Revelación del amnios."),
 ([5], "Embrión humano en gastrulación (único caso): firma germinal asociada a la estría primitiva; marco de 14 días.", ["embrión humano", "estría primitiva"], "Plano fijo; sin estructuras inventadas."),
 ([6], "Placa de cultivo: células madre → hPGCLC.", ["modelo celular humano · in vitro", "hPGCLC"], "Acercamiento a la placa."),
 ([7], "Tres hipótesis superpuestas sobre el disco: epiblasto posterior / amnios / progenitor de frontera; zona compatible resaltada.", ["hipótesis", "epiblasto posterior", "amnios"], "Tres planos idénticos con una zona cada uno."),
 ([8], "Señal que llega desde fuera a la célula competente.", [], "Transición hacia la señal."),
]
E["04"] = [
 ([1], "Comparación: plasma germinal heredado (mosca/rana, esquema) frente a inducción en el epiblasto de mamífero.", ["plasma germinal", "inducción", "BMP"], "Pantalla dividida."),
 ([2], "Tejidos extraembrionarios del ratón liberan BMP4; receptor en la membrana; fosforilación de SMAD1/5/8; entrada al núcleo; BMP-NODAL → WNT3.", ["modelo: ratón", "BMP4", "receptor BMP", "SMAD1/5/8", "WNT3"], "Viaje de escala membrana → núcleo."),
 ([3], "Ventana de competencia: la misma señal sobre células que responden y que no responden.", ["competencia"], "Comparación lado a lado."),
 ([4], "Explantes de epiblasto de cerdo por fase; bloqueo de BMP: 0/5 explantes con CGP.", ["modelo: cerdo", "explantes", "inhibición de BMP"], "Secuencia temporal con contador."),
 ([5], "Modelo celular humano: estado precursor del mesendodermo; reloj 12 h (máximo) → 18 h (pérdida); WNT y ACTIVINA/NODAL.", ["modelo celular humano · in vitro", "12 h", "18 h", "WNT", "ACTIVINA/NODAL"], "Reloj animado sobre las células."),
 ([6], "BMP en el embrión humano: zona semitransparente (inferido).", ["inferido"], "Plano fijo."),
 ([7], "Núcleo con circuito génico que se enciende; comparación ratón/humano.", [], "Acercamiento al núcleo."),
]
E["05"] = [
 ([1], "Circuito del ratón (Prdm1, Prdm14, Tfap2c) frente al humano.", ["modelo: ratón", "Prdm1", "Prdm14", "Tfap2c"], "Esquema comparativo."),
 ([2], "SOX17 activado; sin SOX17 no hay CGP; SOX17 → PRDM1 (BLIMP1).", ["SOX17", "PRDM1 (BLIMP1)", "modelo celular humano · in vitro"], "Acercamiento a loci génicos."),
 ([3], "BLIMP1 reprime genes somáticos (endodermo, mesodermo, HOX); su ausencia los desreprime.", ["BLIMP1", "genes somáticos", "HOX"], "Loci que se apagan/encienden."),
 ([4], "TFAP2C: sin él no se forman CGP; apertura de cromatina en el potenciador de OCT4; KLF4.", ["TFAP2C", "OCT4", "KLF4"], "Cromatina que se abre."),
 ([5], "Trío interdependiente con GATA3 como efector de BMP; orden sin consenso.", ["GATA3", "sin consenso"], "Esquema en triángulo."),
 ([6], "Identidad resultante: OCT4, NANOG, pérdida de SOX2, CD38 en superficie.", ["OCT4", "NANOG", "SOX2", "CD38"], "Órbita y reposo."),
 ([7], "Distinción explícita de evidencia (cultivo frente a correlación en embrión).", ["modelo celular humano · in vitro"], "Plano fijo."),
 ([8], "CGP en la región posterior junto al saco vitelino.", ["saco vitelino"], "Retroceso a escala embrionaria."),
]
E["06"] = [
 ([1], "Embrión 3D de 3 a 6 semanas.", ["3-6 semanas"], "Órbita que se detiene."),
 ([2], "Saco vitelino con CGP cerca de la base del alantoides.", ["saco vitelino", "alantoides"], "Revelación con transparencia."),
 ([3], "Plegamiento craneocaudal y lateral; formación del intestino primitivo; CGP en el epitelio del intestino posterior.", ["intestino primitivo", "intestino posterior"], "Animación del plegamiento; reposo final."),
 ([4], "Corte transversal: intestino, mesenterio dorsal, aorta dorsal, mesonefros, crestas gonadales (~T10), epitelio celómico.", ["intestino", "mesenterio dorsal", "aorta dorsal", "mesonefros", "cresta gonadal", "epitelio celómico"], "Corte progresivo; rótulos secuenciales."),
 ([5], "Distribución observada a 4,5 y 5,5 semanas.", ["4,5 semanas", "5,5 semanas"], "Dos cortes comparados."),
 ([6], "Ruta completa como línea de luz.", ["ruta migratoria"], "Seguimiento continuo."),
 ([7], "Línea media resaltada.", ["línea media"], "Plano fijo."),
 ([8], "Acercamiento a una célula en el epitelio intestinal.", [], "Transición de escala."),
]
E["07"] = [
 ([1], "Transporte pasivo de CGP durante el plegamiento.", ["transporte pasivo"], "Animación global del plegamiento."),
 ([2], "CGP atravesando la membrana basal (tipo EMT, semitransparente).", ["membrana basal", "hipótesis"], "Escala celular; reposo antes de rotular."),
 ([3], "Migración ameboide: pseudópodos, integrinas β1 sobre la matriz; laminina y tenascina.", ["pseudópodos", "integrina β1", "matriz extracelular", "laminina", "tenascina", "modelo: ratón"], "Seguimiento de una célula; ciclos de adhesión."),
 ([4], "hPGCLC desplazándose sobre matriz de membrana basal; trayectorias.", ["modelo celular humano · in vitro"], "Vista cenital de cultivo."),
 ([5], "Línea temporal pasivo → activo.", ["pasivo", "activo"], "Esquema temporal."),
 ([6], "La célula se detiene ante una bifurcación.", [], "Transición."),
]
E["08"] = [
 ([1], "Gradiente químico en el mesénquima.", ["quimiotaxis"], "Plano fijo con gradiente."),
 ([2], "CXCL12 desde tejidos dorsales y mesonefros; CGP con CXCR4 que se orientan; experimento de CXCL12 uniforme → dispersión en la línea media.", ["modelo: ratón", "CXCL12", "CXCR4", "mesonefros"], "Comparación gradiente / uniforme."),
 ([3], "hPGCLC con CXCR4 alto; activación de genes de migración y supervivencia.", ["modelo celular humano · in vitro", "CXCR4"], "Acercamiento al núcleo."),
 ([4], "KITLG en el intestino posterior y la ruta (embrión humano); KIT en la CGP.", ["KITLG", "KIT", "embrión humano", "propuesto"], "Recorrido por la ruta."),
 ([5], "Ratón sin WNT5A: CGP retenidas en el intestino posterior.", ["modelo: ratón", "WNT5A", "ROR2"], "Comparación normal / mutante."),
 ([6], "Fibras simpáticas con CGP alineadas (humano, desde la 6.ª sem) frente a llegada tardía de nervios en otros primates y ratón.", ["fibras simpáticas", "controversia"], "Pantalla dividida."),
 ([7], "Una célula se aparta del gradiente.", [], "Transición."),
]
E["09"] = [
 ([1], "Población de CGP en la ruta con su entorno.", ["nicho"], "Plano general."),
 ([2], "KITLG soluble y de membrana; nicho móvil que acompaña a las CGP.", ["modelo: ratón", "KITLG soluble", "KITLG de membrana"], "Seguimiento del nicho."),
 ([3], "Célula que se desvía hacia la línea media, pierde KITLG y entra en apoptosis (Bax); NANOS3 en las que migran bien.", ["modelo: ratón", "apoptosis", "BAX", "NANOS3", "línea media"], "Comparación lateral / media."),
 ([4], "hPGCLC con CXCL12 → genes antiapoptóticos.", ["modelo celular humano · in vitro"], "Acercamiento."),
 ([5], "Ciclos de división: humano ≈6 días / ratón ≈12 h.", ["humano: ≈6 días", "ratón: ≈12 h"], "Relojes paralelos."),
 ([6], "Balanza proliferación / apoptosis; en humanos, supuesto.", ["proliferación", "apoptosis", "supuesto en humanos"], "Plano fijo."),
 ([7], "Las que siguen la ruta llegan a la cresta.", [], "Transición."),
]
E["10"] = [
 ([1], "Llegada a la región gonadal (5.ª sem) e invasión de las crestas (6.ª).", ["cresta gonadal", "5.ª semana", "6.ª semana"], "Acercamiento a la cresta."),
 ([2], "Cresta formada por epitelio celómico y mesénquima subyacente; ratón sin CGP: cresta presente; ovario sin folículos.", ["epitelio celómico", "modelo: ratón"], "Comparación con / sin CGP."),
 ([3], "Activación de genes germinales tardíos; gónada indiferenciada hasta la 7.ª semana.", ["genes germinales tardíos", "gónada indiferenciada"], "Plano fijo."),
 ([4], "Decisión meiótica: CGP fuera de la gónada en meiosis (ratón); Sertoli con CYP26B1 que degrada ácido retinoico; STRA8 sin receptores de AR; ovario humano en cultivo.", ["modelo: ratón", "Sertoli", "CYP26B1", "ácido retinoico", "STRA8"], "Esquema de células y señales."),
 ([5], "Ovario: ovogonias en meiosis desde el 3.er mes, máximo hacia el 5.º; testículo: reposo.", ["ovogonias", "meiosis", "reposo"], "Pantalla dividida."),
 ([6], "Referencia a capítulos posteriores (sin cartela).", [], "Plano de transición."),
 ([7], "Regreso en el tiempo hacia el ADN.", ["ADN"], "Transición de escala al núcleo."),
]
E["11"] = [
 ([1], "Doble hélice con grupos metilo en citosinas (5mC); referencia somática >79 %.", ["ADN", "citosina", "grupo metilo", "5mC"], "Escala molecular."),
 ([2], "Borrado durante migración y colonización.", ["reprogramación epigenética"], "Encadenado escala embrionaria → molecular."),
 ([3], "Curva de metilación 16 % → 4,5 % (5,5-9 semanas).", ["mediana CpG", "embriones humanos"], "Gráfico sobre eje temporal."),
 ([4], "UHRF1 apagado, DNMT3A/3B reprimidas, TET1/TET2 activas; dilución por división (≈6 días por ciclo).", ["UHRF1", "DNMT3A", "DNMT3B", "TET1", "TET2", "dilución pasiva"], "Replicación animada."),
 ([5], "Cromosoma X inactivo que pierde la marca represiva.", ["cromosoma X"], "Acercamiento al X."),
 ([6], "Regiones resistentes (repetidas) que permanecen metiladas; transmisión transgeneracional = hipótesis.", ["regiones resistentes", "hipótesis"], "Islas brillantes."),
 ([7], "Paso a la impronta.", [], "Transición."),
]
E["12"] = [
 ([1], "Par de homólogos con alelo materno y paterno; expresión monoalélica; regiones de control (ICR).", ["impronta genómica", "ICR", "alelo materno", "alelo paterno"], "Plano fijo comparativo."),
 ([2], "Problema de la línea germinal: borrar y reescribir según el sexo.", ["borrado", "reescritura"], "Esquema generacional."),
 ([3], "22 ICR → 6 con >20 % a 5,5 sem; excepciones IGF2R y PEG10 a la 7.ª.", ["22 ICR", "IGF2R", "PEG10", "embriones humanos"], "Contador animado."),
 ([4], "Remetilación masculina desde el 2.º trimestre; espermatozoide ≈87 %.", ["remetilación"], "Línea temporal."),
 ([5], "Deleción 15q11-q13: Prader-Willi (paterna) / Angelman (materna); 11p15: Beckwith-Wiedemann.", ["15q11-q13", "Prader-Willi", "Angelman", "11p15", "Beckwith-Wiedemann"], "Cariotipo estilizado."),
 ([6], "Flexibilidad y riesgo: célula extraviada.", ["hipótesis"], "Transición."),
]
E["13"] = [
 ([1], "CGP extraviada que sobrevive (semitransparente).", ["hipótesis"], "Plano fijo."),
 ([2], "Figura corporal translúcida: línea media; sitios por edad.", ["línea media", "sacrococcígeo", "intracraneal", "mediastino", "retroperitoneo"], "Revelación de puntos."),
 ([3], "Tabla tipo I / tipo II por edad; GCNIS como precursora testicular.", ["tipo I", "tipo II", "GCNIS", "teratoma sacrococcígeo"], "Esquema comparativo."),
 ([4], "Teoría de la célula germinal; discrepancia entre libros sobre el teratoma sacrococcígeo.", ["teoría germinal", "estría primitiva"], "Pantalla dividida."),
 ([5], "Alternativas: células madre embrionarias desplazadas, neurales, hipofisarias; sin CGP demostradas en cerebro fetal humano.", ["alternativas"], "Plano fijo."),
 ([6], "Puente a marcadores.", [], "Transición."),
]
E["14"] = [
 ([1], "Vocabulario molecular compartido CGP / tumores.", ["semejanza ≠ origen"], "Plano fijo."),
 ([2], "Tabla: SOX17 (seminoma), SOX2/CD30 (carcinoma embrionario), CD38 (TCam-2, experimental).", ["SOX17", "SOX2", "CD30", "CD38", "TCam-2"], "Tabla animada."),
 ([3], "GCNIS sin i(12p); i(12p) en tumores invasivos pospuberales.", ["GCNIS", "i(12p)"], "Cariotipo estilizado."),
 ([4], "Expresión ≠ función: prueba de tres capas; reprogramación de hPGCLC a hEGCLC.", ["OCT4", "NANOG", "tres capas", "hEGCLC", "modelo celular humano · in vitro"], "Comparación lado a lado."),
 ([5], "Sabemos / sospechamos / no sabemos (como composición visual, sin texto narrado en pantalla).", ["sabemos", "sospechamos", "no sabemos"], "Tres planos."),
 ([6], "Inicio del recorrido completo.", [], "Transición."),
]
E["15"] = [
 ([1], "Embrión de 5,5 semanas del EP00.", [], "Órbita que se detiene."),
 ([2], "Retroceso a 2-3 semanas: región posterior; BMP; trío SOX17-TFAP2C-BLIMP1.", ["BMP", "SOX17", "TFAP2C", "BLIMP1"], "Viaje temporal hacia atrás."),
 ([3], "Ruta completa: saco vitelino → intestino posterior → mesenterio dorsal → crestas.", ["saco vitelino", "intestino posterior", "mesenterio dorsal", "crestas gonadales"], "Recorrido continuo."),
 ([4], "Desmetilación e impronta; extraviadas que mueren o quizá sobreviven.", ["desmetilación", "impronta"], "Encadenado de escalas."),
 ([5], "Zonas inciertas difusas (origen, guía, extraviadas).", ["incertidumbre"], "Plano fijo."),
 ([6, 7, 8, 9], "Dos linajes germinales a través de generaciones; cierre sobre el embrión.", [], "Movimiento final lento; sin rótulos."),
]
