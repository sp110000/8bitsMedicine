# -*- coding: utf-8 -*-
"""Fuente única de los guiones del Capítulo 01 (V1). Genera los Markdown por Mundo con conteo de palabras y duración.
Ritmo medido de 8BM Voice V1 (voz A, narración de referencia): 119 palabras/min, pausas incluidas."""
import json, re, pathlib
WPM = 119
FUENTES = {
 "Ma": "Mamsen LS et al. Int J Dev Biol 2012;56:771-778. doi:10.1387/ijdb.120202lm (texto completo)",
 "Ro": "Roelen BAJ, Chuva de Sousa Lopes SM. Phil Trans R Soc B 2022;377:20210259. PMC9574628 (texto completo)",
 "Ta": "Tang WWC et al. Cell 2015;161:1453-1467. PMC4459712 (texto completo, ~70 % literal)",
 "Ir": "Irie N et al. Cell 2015;160:253-268. PMC4310934 (parcial)",
 "Ko": "Kobayashi T et al. Nature 2017;546:416-420. PMC5473469 (parcial)",
 "Ko21": "Kojima Y et al. Life Sci Alliance 2021;4(5):e202000974. PMC7918644 (parcial)",
 "Ch18": "Chen D et al. Cell Rep 2018;25(13):3591-3602.e5. PMC6342560 (parcial)",
 "Ch19": "Chen D et al. Cell Rep 2019;29(13):4568-4582.e5. PMC6939677 (parcial)",
 "CV23": "Castillo-Venzor A et al. Life Sci Alliance 2023;6(8):e202201706. PMC10203729 (parcial)",
 "Se25": "Sekulovski N et al. Genome Biol 2025;26:263. PMC12403939 (parcial)",
 "Po19": "Popovic M et al. Mol Hum Reprod 2019;25(9):519-526. PMC6802404 (texto completo)",
 "Mi17": "Mitsunaga S et al. PNAS 2017;114(46):E9913-E9922. PMC5699045 (parcial)",
 "St25": "Stucchi S et al. Stem Cell Reports 2025;21(1):102746. PMC12925952 (parcial)",
 "DF": "De Felici M et al. Int J Mol Sci 2021;22:5982. PMC8199495 (parcial)",
 "Zh": "Zhang Y et al. Sci Rep 2026;16:7086. PMC12920747 (parcial)",
 "Bo25": "Bode PK et al. Virchows Arch 2025;486(1):65-79. PMC11782398 (parcial)",
 "CM26": "Chen S, Matoso A. Diagn Pathol 2026;21:19. PMC12918240 (parcial)",
 "Fi25": "Fichtner A et al. Histopathology 2026;88(1):214-229. PMC12700052 (parcial)",
 "Ku20": "Kubota Y et al. Commun Biol 2020;3:544. PMC7528104 (parcial)",
 "UNSW": "UNSW Embryology (Hill MA): Carnegie stage table / Carnegie Stage Comparison (fuente educativa secundaria; leídas completas)",
}
MC = []
def mc(**k): MC.append(k)

# ---------------- MC00 ----------------
mc(id="MC00", mundo=0, titulo="Mapa del capítulo: el viaje de las células germinales primordiales",
 yt="Las células que crearán a tus hijos ya existen en la semana 3 | Mapa del capítulo",
 objetivos=["Identificar los cuatro bloques del capítulo y su secuencia lógica.", "Reconocer la distinción entre evidencia humana, de modelos celulares y animal que se usará en todo el capítulo."],
 previos=["Ninguno específico; recordatorio visual de las semanas 2-4 (disco embrionario, saco vitelino, alantoides)."],
 narracion=[
 "Antes de que existan los órganos, antes incluso de que el embrión tenga forma, un pequeño grupo de células ya guarda el futuro de la especie. Son las células germinales primordiales.",
 "En este capítulo seguiremos su historia completa, a través de cuatro mundos.",
 "En el primero, Identidad y especificación, veremos cómo y cuándo una célula del embrión temprano adquiere el destino germinal, y qué señales y genes lo deciden.",
 "En el segundo, El viaje celular, acompañaremos su migración desde la pared del saco vitelino hasta las crestas gonadales.",
 "En el tercero, Memoria epigenética, descubriremos cómo borran casi toda la memoria química de su ADN, incluida la impronta genómica.",
 "Y en el cuarto, Correlación clínica e integración, analizaremos qué ocurre cuando el viaje falla, y qué sabemos, y qué no sabemos todavía, sobre los tumores de células germinales.",
 "En cada paso distinguiremos la evidencia obtenida en embriones humanos de la que procede de modelos celulares y de otros animales. Empecemos."],
 terminos=["células germinales primordiales", "alantoides", "crestas gonadales", "impronta genómica"],
 matriz=[("Existen CGP precursoras de gametos que migran del saco vitelino a las crestas", "Ma, Ro", "H", "Hecho"), ("Borran la metilación y la impronta", "Ta", "H", "Hecho (n pequeño)"), ("Relación con tumores germinales", "DF, Zh", "H epidemiología + hipótesis", "Hipótesis predominante")],
 simplificaciones=["«Antes de que existan los órganos» es una licencia narrativa: los primordios de algunos órganos coexisten con las CGP en las semanas 3-4."],
 fuentes=["Ma", "Ro", "Ta", "DF", "Zh"],
 escenas="Reutiliza los planos del EP01 (embrión CS13, saco vitelino y alantoides, ruta, cresta) con la narración nueva; cuatro cartelas de «Mundo I-IV» con el color durazno de Embriología; cierre con el índice de 15 microclases. El plano 9 queda pendiente de corrección.",
 preguntas=["¿Cuáles son los cuatro bloques del capítulo?", "¿Por qué es importante distinguir evidencia humana de evidencia en modelos?"],
 siguiente="MC01 define qué es la línea germinal y por qué es única.")

# ---------------- MC01 ----------------
mc(id="MC01", mundo=1, titulo="La línea germinal: el único linaje que trasciende al individuo",
 yt="La única parte de ti que puede sobrevivirte | Línea germinal",
 objetivos=["Definir célula germinal primordial.", "Diferenciar línea germinal y línea somática.", "Enumerar los marcadores que identifican a las CGP humanas y explicar por qué la expresión de OCT4/NANOG no implica pluripotencia."],
 previos=["Concepto de linaje celular y diferenciación.", "Factores de transcripción (concepto)."],
 narracion=[
 "Tu organismo está formado por billones de células. Casi todas pertenecen a la línea somática: forman la piel, los músculos, el corazón o el cerebro, y su historia termina con la vida del individuo.",
 "Solo una pequeña población sigue un camino distinto: la línea germinal. Es la única capaz de formar gametos y, por tanto, de transmitir el genoma a la siguiente generación.",
 "Las fundadoras de ese linaje son las células germinales primordiales. Aparecen muy temprano, mucho antes que las gónadas que las albergarán. Durante semanas viajarán por el embrión hasta alcanzar las crestas gonadales, donde darán origen a las células precursoras de los óvulos o de los espermatozoides.",
 "¿Cómo se reconocen? En el embrión humano expresan una combinación característica de proteínas: OCT4 y NANOG, asociadas a la pluripotencia; SOX17 y TFAP2C, propias del programa germinal humano; el receptor KIT en su membrana; y la enzima fosfatasa alcalina. Ningún marcador aislado basta: es la combinación la que define su identidad.",
 "Una aclaración importante. Que una célula exprese OCT4 o NANOG no significa que sea pluripotente. Las células germinales primordiales están comprometidas con un destino: formar gametos. Ese compromiso es progresivo, y se vuelve definitivo después de colonizar la gónada, cuando activan genes germinales tardíos como DAZL.",
 "Comprender este linaje es comprender por qué ciertos errores del desarrollo pueden afectar la fertilidad, la herencia epigenética y el origen de algunos tumores. Pero primero necesitamos una brújula temporal: ¿cuándo ocurre cada etapa?"],
 terminos=["OCT4 (/ok-tó-cuatro/)", "NANOG (/ná-nog/)", "SOX17 (/sox diecisiete/)", "TFAP2C (/te-efe-a-pe-dos-ce/)", "KIT (/kit/)", "DAZL (/dázel/ ⚑ por validar)", "fosfatasa alcalina"],
 matriz=[("Solo la línea germinal forma gametos y transmite el genoma", "Concepto; Ro", "—", "Hecho"), ("Marcadores OCT4, NANOG, SOX17, TFAP2C en CGP humanas", "Ir, Ta", "H (semanas 6-7) + H-iv", "Hecho"), ("KIT en la membrana de las CGP", "Ma", "H", "Hecho"), ("Fosfatasa alcalina (TNAP) en CGP humanas", "Ir", "H", "Hecho"), ("Restricción del linaje tras la colonización, con DAZL", "Ro; Ir (DAZL solo en CGP gonadales)", "M, H, O", "Hecho/modelo"), ("Expresión de OCT4/NANOG ≠ pluripotencia funcional", "St25", "H-iv", "Principio metodológico")],
 simplificaciones=["«Células precursoras de los óvulos o espermatozoides» agrupa ovogonias y gonocitos/prospermatogonias, que se tratan en gametogénesis.", "«Billones de células»: orden de magnitud, no una cifra precisa."],
 fuentes=["Ro", "Ir", "Ta", "Ma", "St25"],
 escenas="Organismo adulto translúcido → zoom a un embrión de la semana 5 → separación cromática entre el soma (gris azulado) y las CGP (durazno). Escala celular: una CGP en 3D con su núcleo y 6 «etiquetas» moleculares que se encienden una a una. Rótulos: OCT4 · NANOG · SOX17 · TFAP2C · KIT · TNAP. Cartela «Expresión ≠ pluripotencia».",
 preguntas=["¿Qué distingue funcionalmente a la línea germinal de la somática?", "¿Basta la expresión de OCT4 para afirmar que una célula es pluripotente? Justifica.", "¿En qué momento se restringe definitivamente el linaje germinal?"],
 siguiente="MC02 establece la cronología y los sistemas de datación.")

# ---------------- MC02 ----------------
mc(id="MC02", mundo=1, titulo="Cronología de las células germinales primordiales y sistemas de datación embrionaria",
 yt="Semana a semana: el calendario secreto de tus células germinales",
 objetivos=["Diferenciar edad posfecundación, edad gestacional y estadios de Carnegie.", "Ordenar los eventos de las CGP entre la semana 2 y la 9 posfecundación.", "Explicar por qué las equivalencias entre estadio, días y CRL son aproximadas."],
 previos=["Fecundación y semanas 1-3 del desarrollo.", "Concepto de longitud vértice-nalga (CRL)."],
 narracion=[
 "En embriología humana conviven dos relojes. Los embriólogos cuentan el tiempo desde la fecundación; la obstetricia, desde el primer día de la última menstruación. La diferencia es de unas dos semanas. En este capítulo usaremos siempre semanas después de la fecundación.",
 "Existe además un tercer sistema: los estadios de Carnegie, que clasifican al embrión por su morfología, y no por su edad ni por su tamaño. Por eso, cualquier equivalencia entre estadio, días y longitud vértice-nalga es solo aproximada: los embriones varían, y las medidas de especímenes fijados pueden alterarse de forma notable.",
 "Con esa advertencia, ordenemos los hechos.",
 "Hacia la segunda o tercera semana se especifican las células germinales primordiales. Este momento se infiere de modelos celulares y animales: en el ser humano no se ha observado directamente.",
 "Entre la tercera y la cuarta semana, se reconocen en la pared del saco vitelino, cerca de la base del alantoides. Durante la cuarta semana, el plegamiento del embrión las incorpora al epitelio del intestino posterior.",
 "Entre la cuarta y la sexta semana, abandonan el intestino, atraviesan el mesenterio dorsal y alcanzan las crestas gonadales. En un embrión de cuatro semanas y media, de unos cinco milímetros, ya se observan en el mesenterio; hacia las cinco semanas y media, con unos nueve milímetros, se encuentran en la región gonadal.",
 "Mientras tanto, su genoma pierde metilación: alrededor del dieciséis por ciento en células femeninas de cinco semanas y media, y cerca del cinco por ciento entre la séptima y la novena semana.",
 "Después de la novena semana, las células germinales femeninas comienzan a entrar en meiosis, mientras que las masculinas entran en reposo.",
 "Esta línea de tiempo será nuestro mapa. Y ahora, volvamos al principio: ¿dónde nace exactamente una célula germinal humana?"],
 terminos=["estadios de Carnegie (/carnegui/ ⚑ validar: «cárnegui»)", "longitud vértice-nalga (CRL; en pantalla «CRL»)", "edad gestacional", "posfecundación"],
 matriz=[("Edad gestacional ≈ posfecundación + 2 semanas", "UNSW", "—", "Convención"), ("Los estadios de Carnegie son morfológicos; las equivalencias son aproximadas; encogimiento de especímenes", "UNSW", "H", "Hecho"), ("Especificación en la semana 2-3, inferida", "Ko; Ta (introducción); Ch19 (día 12 in vitro)", "O, H-iv, H-iv embrionario", "Inferencia"), ("Saco vitelino 3-4 sem; intestino posterior 4 sem; mesenterio-cresta 4-6 sem; CRL 5 mm a las 4,5 sem y 9 mm a las 5,5 sem", "Ma", "H", "Hecho"), ("Metilación 16 % (♀ sem 5,5) → ~5 % (sem 7-9)", "Ta", "H", "Hecho (n pequeño)"), ("Meiosis femenina después de la semana 9; reposo masculino", "Ta (introducción, como antecedente)", "H", "Hecho de la literatura citada")],
 simplificaciones=["Las semanas de Mamsen y Tang se tratan como posfecundación (Mamsen usa «post conception»; la equivalencia exacta con «semanas de desarrollo» de Tang ⚑).", "«Reposo» simplifica «quiescencia mitótica»."],
 fuentes=["UNSW", "Ma", "Ta", "Ko", "Ch19"],
 escenas="Línea de tiempo horizontal (en 9:16, vertical) con dos relojes superpuestos (posfecundación / gestacional, desplazados 2 semanas). Embriones esquemáticos a escala relativa de los estadios CS7, CS10, CS13, CS16 y CS20 con un rótulo «≈». Marcadores de evento en color durazno. Pequeño gráfico de barras de metilación (16 % → 5 %).",
 preguntas=["Un embrión de 5 semanas posfecundación, ¿qué edad gestacional tiene?", "¿Por qué no se puede asignar un estadio de Carnegie solo por la CRL?", "Ordena: cresta gonadal, saco vitelino, intestino posterior, mesenterio dorsal."],
 siguiente="MC03 aborda el origen de las CGP humanas y sus incertidumbres.")

# ---------------- MC03 ----------------
mc(id="MC03", mundo=1, titulo="Especificación germinal y el problema del origen humano",
 yt="¿Dónde nace la primera célula de la siguiente generación? Nadie lo sabe con certeza",
 objetivos=["Comparar dónde se especifican las CGP en el ratón, el cerdo y el macaco.", "Explicar por qué el origen humano no está resuelto.", "Valorar el uso y los límites de las hPGCLC como modelo."],
 previos=["Epiblasto, hipoblasto, amnios y estría primitiva (semanas 2-3)."],
 narracion=[
 "¿Dónde nace una célula germinal humana? La respuesta honesta es que todavía no lo sabemos con certeza.",
 "En el ratón, el proceso se conoce con detalle. Hacia el sexto día, unas seis células del epiblasto proximal activan el gen Prdm1. Poco después, un grupo de unos cuarenta y cinco precursores se reúne en la base del alantoides, junto a la región posterior de la estría primitiva.",
 "En el cerdo, cuyo embrión forma, como el nuestro, un disco plano, las células germinales aparecen en el epiblasto posterior, justo antes de que se forme la estría primitiva: primero, alrededor de sesenta; pocos días después, más de trescientas.",
 "En el macaco, en cambio, las primeras células germinales se han descrito en el amnios naciente, antes de la gastrulación. Y en la frontera entre el amnios y el epiblasto se detectan células con marcadores germinales.",
 "¿Y en el ser humano? Por razones éticas y legales, los embriones solo pueden cultivarse hasta el día catorce, justo cuando ocurre la especificación, y los embriones de la tercera semana son extraordinariamente escasos. En el análisis de un único embrión humano en gastrulación, en el estadio siete de Carnegie, las células con firma germinal aparecen asociadas a la región de la estría primitiva.",
 "Para estudiar lo que no podemos observar, se usan células madre pluripotentes humanas que, con las señales adecuadas, generan células semejantes a las germinales primordiales. Son un modelo poderoso, pero con límites: su eficiencia es variable y no reproducen todo el desarrollo posterior.",
 "Con estos datos coexisten tres hipótesis: un origen en el epiblasto posterior, un origen en el amnios, o un progenitor compartido en la frontera entre ambos. La evidencia actual apunta a la región posterior del embrión, probablemente cerca de esa frontera, pero la cuestión sigue abierta.",
 "Lo que sí conocemos mejor es la señal que desencadena el proceso."],
 terminos=["Prdm1 (ratón; /pe-erre-de-eme-uno/)", "epiblasto proximal", "estría primitiva", "amnios naciente", "hPGCLC (en pantalla; no se pronuncia: el guion dice «células semejantes a las germinales primordiales»)"],
 matriz=[("Ratón: ~6 células PRDM1+ (E6,25); ~45 precursores en la base del alantoides", "Ro", "M", "Hecho"), ("Cerdo: epiblasto posterior pre-estría; ~60 → >300 CGP", "Ko", "O", "Hecho"), ("Macaco: CGP en el amnios naciente antes de la gastrulación", "Ro, Ko, CV23 (citan a Sasaki 2016, no leído)", "PNH", "Hecho reportado (fuente secundaria)"), ("Células germinales en la frontera amnios-epiblasto (CS6/7)", "Se25", "PNH", "Hecho"), ("Regla de los 14 días; embriones de E9-E16 inaccesibles", "Ro, Ir", "—", "Hecho"), ("Embrión humano CS7: firma germinal en la región de la estría", "CV23, Se25 (reanálisis de Tyser 2021, no leído)", "H (n=1)", "Hecho por reanálisis"), ("Tres hipótesis de origen", "CV23, Se25, Po19, Ko", "H-iv, PNH", "Hipótesis"), ("Límites de las hPGCLC", "Ir", "H-iv", "Hecho")],
 simplificaciones=["«Hacia el sexto día» del ratón corresponde a E6,25.", "Se omiten los nombres de los marcadores de progenitores (TFAP2A, CLDN10) para no saturar; quedan en la matriz."],
 fuentes=["Ro", "Ko", "Ir", "CV23", "Se25", "Po19"],
 escenas="Pantalla dividida en tres especies con discos embrionarios esquemáticos (ratón en copa, cerdo plano, macaco con amnios) y el punto de origen en durazno. Escena humana: disco CS7 con una zona difusa y signo de interrogación, y tres flechas de hipótesis. Placa de cultivo con agregados de hPGCLC. Rótulos de evidencia: «Ratón», «Cerdo», «Macaco», «Humano n=1», «Modelo celular».",
 preguntas=["¿Por qué no se ha observado directamente la especificación germinal humana?", "¿Qué diferencia de origen se describe en el macaco frente al ratón?", "Menciona una ventaja y una limitación de las hPGCLC."],
 siguiente="MC04 explica la señal BMP y la ventana de competencia.")

# ---------------- MC04 ----------------
mc(id="MC04", mundo=1, titulo="BMP y la ventana de competencia germinal",
 yt="Una señal, una ventana de horas: así se decide el destino germinal",
 objetivos=["Describir la vía BMP → receptor → pSMAD1/5/8 → núcleo.", "Definir competencia y explicar su carácter transitorio.", "Señalar el papel de WNT y ACTIVINA/NODAL y el nivel de evidencia en humanos."],
 previos=["Transducción de señales: receptores con actividad cinasa y factores SMAD (concepto)."],
 narracion=[
 "La especificación germinal no es un programa que la célula active por sí sola. Necesita una señal externa: la proteína morfogenética ósea, conocida como BMP.",
 "En el ratón, BMP procede de los tejidos extraembrionarios vecinos al epiblasto. Al unirse a sus receptores en la membrana, estos fosforilan a las proteínas SMAD uno, cinco y ocho. Las SMAD fosforiladas entran en el núcleo y activan los genes que inician el destino germinal. El equilibrio entre BMP y otra señal, NODAL, induce además a WNT3.",
 "Pero la señal sola no basta. La célula debe ser competente, es decir, capaz de responder. Y la competencia es una ventana transitoria.",
 "En embriones de cerdo cultivados, el epiblasto de la fase bilaminar temprana no responde a las señales inductoras. Responde con eficacia justo antes de que aparezca la estría primitiva, y esa capacidad disminuye cuando comienza la gastrulación. Si se bloquea la señal BMP, la inducción desaparece: ninguno de cinco explantes tratados formó células germinales.",
 "En los modelos celulares humanos ocurre algo semejante. Las células madre se orientan primero hacia un estado precursor del mesendodermo. Hacia las doce horas alcanzan su máxima competencia germinal, y hacia las dieciocho ya la están perdiendo, a medida que se dirigen hacia endodermo y mesodermo. Para adquirir esa competencia hacen falta, además, WNT y ACTIVINA o NODAL. Si se inhibe BMP, la formación de células germinales cae drásticamente.",
 "Un matiz esencial: el papel de BMP en el embrión humano vivo no se ha demostrado directamente. Lo inferimos del ratón, del cerdo y de los modelos celulares humanos.",
 "Ahora bien, ¿qué genes enciende esta señal? En el ser humano, la respuesta revela un circuito distinto al del ratón."],
 terminos=["BMP (/be-eme-pe/)", "SMAD uno, cinco y ocho (en pantalla «pSMAD1/5/8»)", "NODAL (/nodal/)", "WNT3 (/uint tres/ ⚑ validar)", "ACTIVINA", "mesendodermo"],
 matriz=[("BMP de los tejidos extraembrionarios; BMP/NODAL induce WNT3", "Ro", "M", "Hecho"), ("pSMAD1/5/8 nuclear en el epiblasto posterior", "Ko", "O", "Hecho"), ("Competencia: ausente en el bilaminar temprano, máxima pre-estría, decae con la gastrulación; LDN193189 0/5", "Ko", "O ex vivo", "Hecho"), ("Pico de competencia ~12 h y declive ~18 h; WNT y ACTIVINA/NODAL necesarios; inhibir BMP reduce la inducción", "Ko", "H-iv", "Hecho"), ("BMP en el humano in vivo", "—", "—", "No demostrado (se declara)")],
 simplificaciones=["Se omite la identidad de los receptores BMP (tipo I/II) y los ligandos BMP2/4/8b.", "«Explantes» = epiblastos cultivados ex vivo."],
 fuentes=["Ro", "Ko", "Ir"],
 escenas="Escala molecular: membrana con receptor dimérico; ligandos BMP que se acoplan; fosforilación (destello) de SMAD; translocación nuclear. Escala tisular: disco embrionario con un gradiente posterior. Gráfico de «ventana de competencia» (curva en campana; eje de horas en H-iv y de estadios en cerdo). Cartela de evidencia «Ratón · Cerdo · Modelo humano».",
 preguntas=["¿Qué significa que una célula sea «competente» para una señal?", "¿Qué ocurre con la inducción germinal si se inhibe BMP en el modelo de cerdo?", "¿Está demostrado el papel de BMP en el embrión humano in vivo?"],
 siguiente="MC05 presenta el circuito transcripcional humano SOX17-TFAP2C-BLIMP1.")

# ---------------- MC05 ----------------
mc(id="MC05", mundo=1, titulo="El circuito humano SOX17-TFAP2C-BLIMP1",
 yt="El gen que el ratón no necesita y tú sí: SOX17",
 objetivos=["Explicar las funciones de SOX17, TFAP2C y BLIMP1 (PRDM1) en la especificación humana.", "Contrastar el circuito humano con el murino.", "Reconocer CD38, la pérdida de SOX2 y el nivel de evidencia (H-iv frente a H)."],
 previos=["Factores de transcripción y represión génica (concepto).", "MC04."],
 narracion=[
 "En el ratón, el destino germinal depende de tres factores: Prdm1, Prdm14 y Tfap2c. Durante años se asumió que el ser humano usaría el mismo circuito. Los modelos humanos mostraron otra cosa.",
 "El primer protagonista es SOX17. En el ratón no interviene en la especificación germinal; en las células humanas es indispensable. Sin SOX17 no se forman células germinales, y SOX17 es necesario para que se exprese PRDM1, también llamado BLIMP1.",
 "BLIMP1 actúa como un guardián: reprime los programas somáticos. Cuando falta, se activan genes de endodermo, de mesodermo y genes HOX que la célula germinal debería mantener apagados. En células humanas sin BLIMP1 se alteran más de novecientos genes, y dos tercios de ellos quedan desreprimidos.",
 "El tercer protagonista es TFAP2C. En células madre humanas a las que se elimina este gen, la formación de células germinales desaparece por completo, aunque esas mismas células siguen formando otros tejidos. TFAP2C ayuda a abrir regiones reguladoras asociadas a la pluripotencia, entre ellas un potenciador del gen OCT4, y favorece la expresión de KLF4.",
 "¿En qué orden actúan? Aquí no hay consenso. Algunos estudios sitúan a TFAP2C por encima de SOX17; otros lo describen actuando en paralelo y de forma interdependiente. Lo más prudente es entenderlos como un trío que se sostiene mutuamente, activado por la señal BMP a través de efectores inmediatos como GATA3.",
 "El resultado es una célula con una identidad singular: expresa OCT4 y NANOG, pierde SOX2, que en el ratón sí se mantiene, y muestra en su superficie la proteína CD38, presente en todas las células germinales humanas analizadas en las semanas seis y siete.",
 "Recuerda la naturaleza de esta evidencia: casi todo procede de células humanas en cultivo. En el embrión humano solo podemos observar correlaciones.",
 "Ahora que la célula tiene identidad, debe emprender su viaje. Para entenderlo, necesitamos ver el embrión en tres dimensiones."],
 terminos=["SOX17 (/sox diecisiete/)", "PRDM1 (/pe-erre-de-eme-uno/) = BLIMP1 (/blimp uno/)", "TFAP2C (/te-efe-a-pe-dos-ce/)", "Prdm14 (ratón)", "HOX (/jox/ ⚑ validar: «hox» o «jox»)", "KLF4 (/ka-ele-efe-cuatro/)", "GATA3 (/gata tres/)", "CD38 (/ce-de treinta y ocho/)", "SOX2 (/sox dos/)"],
 matriz=[("Ratón: Prdm1, Prdm14, Tfap2c; Sox17 sin papel", "Ko21 (introducción), Ch19", "M", "Hecho"), ("SOX17 indispensable; necesario para BLIMP1", "Ir, Ko21", "H-iv", "Hecho"), ("BLIMP1 reprime los programas somáticos; 920 genes alterados, 68 % desreprimidos", "Ir, Ta", "H-iv", "Hecho"), ("TFAP2C−/−: hPGCLC abolidas; los teratomas se conservan", "Ch18", "H-iv", "Hecho"), ("TFAP2C abre el potenciador naíf de OCT4 e induce KLF4", "Ch18", "H-iv", "Hecho/mecanismo propuesto"), ("Orden TFAP2C↔SOX17 sin consenso", "Ch19 frente a Ko21", "H-iv", "Controversia"), ("GATA3/GATA2 como efectores inmediatos de BMP", "Ko21", "H-iv", "Hecho"), ("Pérdida de SOX2; CD38 en todas las CGP TNAP+ (semanas 6-7)", "Ir", "H + H-iv", "Hecho"), ("Humano in vivo: solo correlación (triple+ NANOG/SOX17/TFAP2C en 2 de 26 embriones a día 12, in vitro)", "Ch19", "H embrión in vitro", "Hecho")],
 simplificaciones=["El «trío» resume una red con más nodos (NANOS3, PRDM14, KLF4, GATA3).", "«Otros tejidos» = teratomas formados por células TFAP2C−/−."],
 fuentes=["Ir", "Ko21", "Ch18", "Ch19", "Ta", "Ko"],
 escenas="Núcleo celular estilizado: tres «llaves» de colores (SOX17, TFAP2C, BLIMP1) entrelazadas en un triángulo; puertas rotuladas «endodermo», «mesodermo» y «HOX» que BLIMP1 cierra. Panel comparativo ratón/humano. Membrana con CD38 iluminado. Cartela fija «Evidencia: modelos celulares humanos».",
 preguntas=["¿Qué factor es indispensable en humanos pero no participa en el ratón?", "¿Qué ocurre en células humanas TFAP2C−/−?", "¿Por qué se describe el circuito como «interdependiente» y no lineal?"],
 siguiente="MC06 (Mundo II) construye la anatomía 3D de la ruta migratoria.")

# ---------------- MC06 ----------------
mc(id="MC06", mundo=2, titulo="Anatomía tridimensional de la ruta migratoria",
 yt="El mapa 3D del primer viaje de tu vida",
 objetivos=["Localizar en 3D el saco vitelino, el alantoides, el intestino posterior, el mesenterio dorsal, la aorta, las cadenas simpáticas, el mesonefros y las crestas gonadales.", "Describir la secuencia topográfica de la ruta de las CGP."],
 previos=["Plegamiento del embrión e intestino primitivo (semana 4)."],
 narracion=[
 "Para seguir el viaje de las células germinales necesitamos un mapa tridimensional del embrión de cuatro a seis semanas.",
 "Comencemos por el saco vitelino. Hacia la tercera y cuarta semana, las células germinales se reconocen en su pared, cerca de la base del alantoides, una pequeña evaginación del extremo caudal.",
 "En la cuarta semana, el embrión se pliega en dos direcciones: de la cabeza a la cola y de lado a lado. Este plegamiento incorpora la porción dorsal del saco vitelino al interior del cuerpo y forma el intestino primitivo. Su parte caudal es el intestino posterior, y las células germinales quedan dentro de su epitelio.",
 "Ahora hagamos un corte transversal del tronco. En el centro, el tubo intestinal. Por encima, el mesenterio dorsal, una lámina que suspende el intestino de la pared posterior del cuerpo. Más arriba, en la línea media, la aorta dorsal, y a ambos lados, las cadenas simpáticas en formación. Lateralmente se sitúan los mesonefros, y en su cara medial se engrosan las crestas gonadales.",
 "En un embrión de cuatro semanas y media, las células germinales se observan en el epitelio del intestino posterior y en el mesénquima del mesenterio dorsal. Una semana después, se encuentran ya en la región de las crestas.",
 "La ruta, por tanto, va del saco vitelino al intestino posterior; del intestino, al mesenterio dorsal; de ahí, a la pared dorsal del cuerpo; y finalmente, a las crestas gonadales, a ambos lados de la línea media.",
 "Ten presente esa línea media: es el eje del viaje, y será clave para entender los tumores del cuarto mundo.",
 "Pero ¿cómo logra una célula abandonar un epitelio y desplazarse por los tejidos?"],
 terminos=["alantoides", "intestino posterior", "mesenterio dorsal (/me-sen-TÉ-rio/; prueba de pronunciación pendiente de aprobación)", "mesonefros", "crestas gonadales", "cadenas simpáticas"],
 matriz=[("CGP en la pared del saco vitelino junto al alantoides, semanas 3-4", "Ma", "H", "Hecho"), ("El plegamiento incorpora el saco vitelino dorsal al intestino posterior", "Ma (introducción, citando a Freeman y Witschi)", "H", "Hecho clásico"), ("CGP OCT4+ en el epitelio del intestino posterior y el mesénquima del mesenterio a las 4,5 semanas", "Ma (Fig., CRL 5 mm)", "H", "Hecho"), ("CGP en la región gonadal a las 5,5 semanas", "Ma (CRL 9 mm)", "H", "Hecho"), ("Relaciones topográficas aorta / cadena simpática / mesonefros / cresta", "Anatomía general ⚑ libro de texto", "H", "⚑ Pendiente de fuente del curso")],
 simplificaciones=["Se omite el celoma y el epitelio celómico que engrosa la cresta.", "«Cresta gonadal» y «cresta genital» se usan como sinónimos ⚑ (se unificará con el libro del curso)."],
 fuentes=["Ma", "Ro"],
 escenas="**La microclase más tridimensional:** el embrión CS13 del EP01 (reutilizado) → transparencia progresiva → el plegamiento (planos s04-s05 del EP01) → el tronco cortado transversal (s05-s07 del EP01) con capas rotuladas. La ruta animada como una línea de luz durazno. Rótulos: Saco vitelino · Alantoides · Intestino posterior · Mesenterio dorsal · Aorta dorsal · Cadena simpática · Mesonefros · Cresta gonadal.",
 preguntas=["Describe en orden las estaciones de la ruta.", "¿En qué relación topográfica se encuentra la cresta gonadal respecto al mesonefros?", "¿Por qué la línea media tiene importancia clínica?"],
 siguiente="MC07 explica la salida del epitelio, la motilidad y la matriz.")

# ---------------- MC07 ----------------
mc(id="MC07", mundo=2, titulo="Salir del epitelio y moverse: transporte pasivo, motilidad y matriz extracelular",
 yt="Primero las arrastran, luego caminan: cómo se mueven tus células germinales",
 objetivos=["Distinguir el transporte pasivo de la migración activa.", "Describir la hipótesis de salida tipo EMT.", "Explicar el papel de las integrinas y la matriz extracelular."],
 previos=["Epitelio, membrana basal y mesénquima.", "Concepto de matriz extracelular e integrinas."],
 narracion=[
 "Al principio, las células germinales no viajan por sí mismas. Durante el plegamiento son transportadas pasivamente, como pasajeras de los movimientos del propio embrión.",
 "Una vez dentro del epitelio del intestino posterior, la situación cambia. Para salir, deben atravesar la membrana basal y pasar al mesénquima del mesenterio dorsal. En embriones humanos de cuatro a cinco semanas se ha propuesto que lo hagan mediante un proceso semejante a la transición epitelio-mesénquima, el mismo tipo de cambio que permite a otras células abandonar un epitelio y volverse móviles. Es una hipótesis: los propios autores advierten que las células germinales quizá no sean células epiteliales típicas, y que podrían usar otro mecanismo.",
 "Ya en el mesénquima, la migración se vuelve activa. Las células germinales se adhieren a la matriz extracelular, la red de proteínas que ocupa el espacio entre las células, y la usan como soporte. Las integrinas son los receptores que conectan la célula con esa matriz. En el ratón, sin la integrina beta uno las células germinales se especifican, pero su migración hacia las crestas queda gravemente obstaculizada; otras integrinas, en cambio, resultan prescindibles. A lo largo de la ruta abunda la fibronectina, una proteína de la matriz propuesta como sustrato del desplazamiento.",
 "En el laboratorio, las células humanas semejantes a las germinales se desplazan activamente sobre matrices de membrana basal, lo que muestra su capacidad intrínseca de moverse.",
 "Durante décadas se discutió si esta migración era activa o pasiva. Hoy se entiende como una combinación: primero, transporte pasivo; después, desplazamiento activo.",
 "Moverse, sin embargo, no basta. Para llegar al destino correcto, la célula necesita orientarse."],
 terminos=["transición epitelio-mesénquima (en pantalla «tipo EMT»)", "membrana basal", "integrina beta uno (en pantalla «integrina β1»)", "fibronectina", "Matrigel (no se nombra en la narración)"],
 matriz=[("Fase inicial pasiva", "Ro; Ma", "M; H (morfología)", "Hecho/interpretación"), ("Salida tipo EMT a las 4-5 semanas", "Ma", "H (morfología)", "Hipótesis"), ("Las CGP quizá no sean epiteliales típicas", "Ma", "H", "Advertencia de los autores"), ("Sin integrina β1 la migración queda gravemente afectada; α3, α6 y αV prescindibles", "Ro", "M", "Hecho"), ("Fibronectina en la ruta", "Ma (citando a Fujimoto)", "—", "Evidencia indirecta"), ("Migración activa de hPGCLC sobre Matrigel", "Mi17", "H-iv", "Hecho")],
 simplificaciones=["Se omiten los pseudópodos y la E-cadherina ⚑ (sin fuente leída).", "«Matrices de membrana basal» describe Matrigel."],
 fuentes=["Ma", "Ro", "Mi17"],
 escenas="Escala celular: epitelio intestinal en corte con una CGP (durazno, redondeada y grande) que perfora la membrana basal (animación tipo EMT rotulada «hipótesis»). Mesénquima con fibras de matriz (fibronectina) e integrinas en la superficie celular como «anclas»; la célula avanza por ciclos de adhesión y desadhesión. Panel inferior: placa de cultivo con trayectorias de hPGCLC.",
 preguntas=["¿Qué parte del viaje es pasiva?", "¿Por qué la salida tipo EMT se considera una hipótesis?", "¿Qué ocurre en ratones sin integrina β1?"],
 siguiente="MC08 explica la quimiotaxis.")

# ---------------- MC08 ----------------
mc(id="MC08", mundo=2, titulo="Quimiotaxis: CXCL12/CXCR4, KITLG/KIT y WNT5A/ROR2",
 yt="Siguiendo un rastro químico: la brújula de las células germinales",
 objetivos=["Explicar los ejes CXCL12/CXCR4, KITLG/KIT y WNT5A/ROR2.", "Distinguir la evidencia humana (expresión, modelos) de la funcional animal.", "Analizar la controversia sobre las fibras nerviosas."],
 previos=["Receptores acoplados a proteína G y receptores tirosina cinasa (concepto).", "MC07."],
 narracion=[
 "Orientarse en un embrión significa leer gradientes químicos. Este proceso se llama quimiotaxis.",
 "El eje mejor estudiado es el de la quimiocina CXCL12 y su receptor CXCR4. En el ratón, CXCL12 se expresa en los tejidos dorsales y en el mesonefros, y las células germinales expresan CXCR4. Cuando se añade CXCL12 de manera uniforme a cortes de intestino en cultivo, las células salen del intestino, pero quedan dispersas en la línea media: pierden la dirección. Y los ratones sin CXCR4 llegan con menos células germinales a las crestas.",
 "¿Y en el ser humano? Las células humanas semejantes a las germinales expresan intensamente CXCR4, y al exponerlas a CXCL12 activan genes de migración y de supervivencia. Es una evidencia sólida, pero procede de modelos celulares.",
 "El segundo eje es KIT y su ligando, KITLG, también llamado factor de células madre. En embriones humanos, este ligando se detecta en el epitelio del intestino posterior y a lo largo de la ruta migratoria, mientras que KIT aparece en las células germinales. Su función quimiotáctica en humanos se propone, pero no se ha demostrado.",
 "Un tercer eje, descrito en el ratón, es WNT5A, que actúa sobre el receptor ROR2: sin WNT5A, las células germinales quedan retenidas en el intestino posterior.",
 "Existe además una controversia. En embriones humanos, a partir de la sexta semana, se observaron células germinales a lo largo de fibras nerviosas simpáticas, y se propuso que los nervios las guiaran. Sin embargo, en otros primates y en el ratón, los nervios llegan después que las células germinales. La pregunta sigue abierta.",
 "Seguir las señales tiene una consecuencia: las células que se pierden quedan sin ellas. Y sin señales, una célula germinal no sobrevive."],
 terminos=["CXCL12 (/ce-equis-ce-ele doce/)", "CXCR4 (/ce-equis-ce-erre cuatro/)", "quimiocina", "KITLG (/kit-ele-ge/) = factor de células madre (SCF)", "WNT5A (/uint cinco a/ ⚑)", "ROR2 (/ror dos/)"],
 matriz=[("CXCL12 dorsal y mesonéfrico; Cxcr4 en CGP; CXCL12 uniforme → dispersión en la línea media; Cxcr4−/− con menos CGP", "Ro", "M", "Hecho"), ("hPGCLC CXCR4+; CXCL12 induce genes de migración y antiapoptóticos", "Mi17", "H-iv", "Hecho"), ("SCF en el epitelio del intestino posterior y la ruta; c-Kit en CGP; papel quimiotáctico sugerido", "Ma", "H (expresión)", "Hecho + hipótesis"), ("WNT5A/ROR2: retención en el intestino sin WNT5A", "Ro", "M", "Hecho"), ("CGP sobre nervios simpáticos desde la semana 6", "Ma", "H", "Hecho morfológico"), ("Los nervios llegan después que las CGP en tití y ratón", "Ro", "PNH, M", "Hecho; controversia")],
 simplificaciones=["«Otros primates» = tití (marmoset).", "Se omite el tipo de receptor (CXCR4 acoplado a proteína G; KIT tirosina cinasa) ⚑ puede añadirse en rótulo."],
 fuentes=["Ro", "Mi17", "Ma"],
 escenas="Campo de gradiente coloreado (CXCL12 en cian desde el mesonefros y la pared dorsal); CGP con receptores CXCR4 que «leen» el gradiente y giran. Reutilización del mecanismo SCF-KIT del EP01 (s06) para KITLG/KIT. Mini panel: ratón Wnt5a−/− con CGP retenidas en el intestino. Controversia: nervio simpático en amarillo con CGP alineadas, y el rótulo «¿guía o coincidencia?».",
 preguntas=["¿Qué ocurre si CXCL12 se distribuye de forma uniforme?", "¿Qué tipo de evidencia existe para CXCR4 en humanos?", "Expón los argumentos a favor y en contra del papel guía de los nervios."],
 siguiente="MC09 trata la supervivencia, la proliferación y la apoptosis.")

# ---------------- MC09 ----------------
mc(id="MC09", mundo=2, titulo="Sobrevivir, proliferar o morir: KITLG, Bax y la dinámica poblacional",
 yt="Las células que se pierden mueren… casi siempre",
 objetivos=["Relacionar KITLG/KIT con la supervivencia de las CGP.", "Describir la apoptosis dependiente de Bax de las CGP ectópicas.", "Comparar la velocidad de proliferación humana y murina y su consecuencia epigenética."],
 previos=["Apoptosis: vía mitocondrial y Bax (concepto).", "MC08."],
 narracion=[
 "Durante el viaje, cada célula germinal depende de su entorno para seguir viva.",
 "La señal de supervivencia mejor conocida es, de nuevo, KITLG. En el ratón existe en dos formas: una soluble y otra anclada en la membrana de las células vecinas. Ambas son necesarias, y la forma de membrana se ha descrito como un nicho que acompaña a las células germinales durante su desplazamiento.",
 "Cuando una célula se aleja de la ruta y pierde el contacto con KITLG, activa la apoptosis, la muerte celular programada, a través de la proteína Bax. En el ratón, las células germinales de la línea media presentan casi cuatro veces más apoptosis que las situadas lateralmente. Si se elimina Bax específicamente en las células germinales, aumenta el número de células ectópicas, aunque con el tiempo también desaparecen, por mecanismos aún desconocidos. Otras proteínas, como NANOS3, protegen a las que migran correctamente.",
 "En las células humanas semejantes a las germinales, CXCL12 induce genes antiapoptóticos, lo que sugiere que orientación y supervivencia también están conectadas en nuestra especie.",
 "Mientras migran, las células germinales se dividen, pero a ritmos muy distintos según la especie. En el ser humano, una célula germinal tarda unos seis días en duplicarse; en el ratón, unas doce horas. Esta lentitud tendrá consecuencias en el tercer mundo, porque condiciona la velocidad con la que se borra la memoria epigenética.",
 "El balance entre proliferación y apoptosis determina cuántas células llegan a la gónada. Y explica algo clínicamente importante: normalmente, casi todas las células extraviadas mueren.",
 "Pero ¿qué ocurre con las que sí llegan a su destino?"],
 terminos=["apoptosis", "Bax (/bax/)", "NANOS3 (/nanos tres/)", "ectópicas"],
 matriz=[("KITLG soluble y de membrana, ambos necesarios; nicho de membrana", "Ro", "M", "Hecho"), ("Sin SCF, apoptosis dependiente de Bax", "Ro; Ma (introducción)", "M", "Hecho"), ("3,7 veces más apoptosis en la línea media", "Ro", "M", "Hecho"), ("Deleción de Bax en CGP → más ectópicas; eliminación final por un mecanismo desconocido", "Ro", "M", "Hecho"), ("NANOS3 protege", "Ro", "M", "Hecho"), ("CXCL12 induce genes antiapoptóticos en hPGCLC", "Mi17", "H-iv", "Hecho"), ("Duplicación ~6 días (H) frente a ~12 h (M)", "Ta", "H / M", "Hecho")],
 simplificaciones=["«Casi cuatro veces» = 3,7.", "No se dan cifras absolutas de CGP humanas ⚑ (sin fuente leída)."],
 fuentes=["Ro", "Ma", "Mi17", "Ta"],
 escenas="Población de CGP en la ruta (luz durazno); una célula se desvía hacia la línea media, pierde el contacto con KITLG (halo verde que se apaga) y se fragmenta (apoptosis estilizada, sin dramatismo). Contadores divididos «Humano: 6 días / Ratón: 12 h» con relojes. Balanza «proliferación / apoptosis».",
 preguntas=["¿Qué proteína media la apoptosis de las CGP sin KITLG en el ratón?", "¿Qué sucede con las CGP ectópicas si falta Bax?", "¿Qué consecuencia tiene la proliferación lenta de las CGP humanas?"],
 siguiente="MC10 describe la colonización gonadal y el destino sexual.")

# ---------------- MC10 ----------------
mc(id="MC10", mundo=2, titulo="Colonización de las crestas gonadales y destino sexual del linaje germinal",
 yt="Llegar a la gónada: el entorno decide si serás óvulo o espermatozoide",
 objetivos=["Describir la llegada y la restricción del linaje en la cresta.", "Explicar que el entorno somático determina la entrada en meiosis.", "Delimitar los contenidos que corresponden a gametogénesis."],
 previos=["Concepto de meiosis.", "MC06-MC09."],
 narracion=[
 "Hacia la quinta semana, las células germinales que han completado el viaje se instalan en las crestas gonadales. En un embrión de cinco semanas y media ya se encuentran en la región gonadal.",
 "La llegada marca un cambio de estado. Hasta aquí, las células germinales conservaban rasgos de flexibilidad. Tras colonizar la gónada, activan genes germinales tardíos, y su linaje queda definitivamente restringido: su destino será formar gametos.",
 "¿Quién decide si formarán óvulos o espermatozoides? No solo su sexo cromosómico, sino también el entorno somático que las rodea. Una observación en el ratón lo muestra con claridad: las células germinales que quedan atrapadas en la glándula suprarrenal entran en meiosis, el programa típico femenino, tanto si son XX como si son XY. En humanos también se han encontrado células germinales en la suprarrenal, y las masculinas siguen allí un patrón femenino, aunque no se ha demostrado que entren en meiosis.",
 "En la gónada humana, los caminos divergen después de la novena semana. En el ovario, las células germinales comienzan a entrar en meiosis. En el testículo, en cambio, entran en un estado de reposo mitótico, y no completarán su diferenciación hasta mucho después.",
 "Las señales moleculares que desencadenan la meiosis y la formación de los gametos pertenecen al siguiente capítulo, dedicado a la gametogénesis.",
 "Antes de llegar allí, debemos volver atrás en el tiempo. Porque, mientras viajaban, las células germinales realizaban otra transformación, invisible al microscopio: estaban borrando su memoria."],
 terminos=["colonización", "XX / XY (/equis equis, equis i griega/)", "glándula suprarrenal", "reposo mitótico (quiescencia)"],
 matriz=[("Colonización hacia las semanas 4-5; CGP en la región gonadal a las 5,5 semanas", "Ro; Ma", "H", "Hecho"), ("Restricción del linaje tras colonizar (DAZL)", "Ro", "M, H, O", "Hecho/modelo"), ("CGP en la suprarrenal entran en meiosis sea cual sea su sexo", "Ro", "M", "Hecho"), ("CGP masculinas en la suprarrenal humana siguen un patrón femenino; meiosis no demostrada", "Ma (introducción); Ro", "H", "Hecho"), ("Meiosis femenina después de la semana 9; quiescencia masculina", "Ta (introducción)", "H", "Hecho de la literatura citada")],
 simplificaciones=["«Hasta mucho después» evita detallar la pubertad y los gonocitos (gametogénesis).", "Se omiten el ácido retinoico y STRA8 ⚑ (reservados para el capítulo siguiente)."],
 fuentes=["Ro", "Ma", "Ta"],
 escenas="Cresta gonadal en 3D (reutiliza el final del EP01) que se puebla de CGP. Bifurcación animada: ovario (CGP entrando en meiosis, cromosomas que se aparean) frente a testículo (CGP en reposo, con un reloj detenido). Mini escena de la suprarrenal con una CGP «perdida» rotulada «ratón: meiosis / humano: patrón femenino». Cartela «Continúa en: Gametogénesis».",
 preguntas=["¿Qué determina la entrada en meiosis de una CGP según el modelo murino de la suprarrenal?", "¿Qué ocurre después de la semana 9 en el ovario y en el testículo?", "¿Qué cambia en el linaje germinal tras colonizar la gónada?"],
 siguiente="MC11 (Mundo III) aborda la reprogramación epigenética.")

# ---------------- MC11 ----------------
mc(id="MC11", mundo=3, titulo="Borrar la memoria: desmetilación global del genoma germinal humano",
 yt="Tus células germinales borran el 95 % de su memoria química",
 objetivos=["Describir con cifras la desmetilación del ADN en las CGP humanas.", "Explicar los mecanismos propuestos (UHRF1, DNMT3, TET).", "Identificar las regiones resistentes y distinguir asociación de hipótesis transgeneracional."],
 previos=["Metilación del ADN en islas CpG y su papel en el silenciamiento (concepto).", "Replicación del ADN."],
 narracion=[
 "Cada célula del cuerpo guarda una memoria química sobre su ADN. Una de sus formas principales es la metilación: la adición de grupos metilo a las citosinas, que contribuye a mantener genes silenciados. En las células somáticas y en las células madre embrionarias, cerca del ochenta por ciento de las regiones analizadas está metilado.",
 "La línea germinal no puede transmitir esa memoria tal cual. Debe borrarla.",
 "En células germinales humanas de embriones de cuatro a nueve semanas, la metilación cae de forma espectacular. En células femeninas de cinco semanas y media, la mediana es del dieciséis por ciento. A las siete semanas desciende al cuatro coma cinco por ciento, y entre la séptima y la novena se mantiene cerca del cinco por ciento. Es la ola de desmetilación más completa conocida en el ser humano.",
 "¿Cómo ocurre? Las células germinales apagan la maquinaria que copia la metilación en cada división: la proteína UHRF1 se vuelve indetectable, y las metiltransferasas DNMT3A y DNMT3B se reprimen. Al mismo tiempo aumentan las enzimas TET1 y TET2, que oxidan los grupos metilo. Los autores proponen que la metilación se diluye división tras división. Y como en humanos cada división tarda unos seis días, el proceso se prolonga unas cuatro semanas, frente a unos cinco días en el ratón.",
 "En las células femeninas, el cromosoma X inactivo pierde una marca represiva característica, lo que indica su reactivación.",
 "Pero el borrado no es total. Más de cien mil regiones resisten, la mayoría ricas en secuencias repetidas. Entre ellas, la mitad de los retrotransposones jóvenes de tipo SVA mantienen una metilación apreciable, lo que podría proteger al genoma de su movilización. Algunas regiones resistentes se asocian estadísticamente con rasgos neurológicos y metabólicos; que transmitan información entre generaciones es, por ahora, una hipótesis.",
 "Esta evidencia procede de pocos embriones, con solo dos réplicas por estadio. Y queda una memoria que merece atención especial: la impronta genómica."],
 terminos=["citosina", "metiltransferasas", "UHRF1 (/u-hache-erre-efe uno/)", "DNMT3A/3B (/de-ene-eme-te tres a, tres be/)", "TET1/TET2 (/tet uno, tet dos/)", "retrotransposones SVA (/ese-uve-a/)", "cromosoma X inactivo"],
 matriz=[("Soma y células madre embrionarias: >79 % de metilación", "Ta", "H", "Hecho"), ("16 % (♀ sem 5,5) → 4,5 % (sem 7) → ~5 % (sem 7-9)", "Ta", "H", "Hecho (n pequeño)"), ("«La ola de desmetilación más completa conocida en humanos»", "Ta", "H", "Afirmación de los autores"), ("UHRF1 indetectable; DNMT3A/B reprimidas; TET1/2 altas", "Ta", "H", "Hecho"), ("Dilución acoplada a la replicación", "Ta", "H", "Interpretación de los autores"), ("~4 semanas (H) frente a ~5 días (M); duplicación ~6 días", "Ta", "H/M", "Hecho"), ("Xi sin focos H3K27me3 a la semana 7 → reactivación", "Ta", "H", "Inferencia"), ("116.618 regiones resistentes, 93,9 % repetitivas; la mitad de los SVA con >30 %", "Ta", "H", "Hecho"), ("Asociación GWAS y herencia transgeneracional", "Ta", "H (estadística)", "Asociación / hipótesis")],
 simplificaciones=["«Cerca del ochenta por ciento» = «>79 %».", "«Pierde una marca represiva» = pérdida de los focos H3K27me3.", "El término «escapistas» (escapees) se sustituye por «regiones resistentes»."],
 fuentes=["Ta", "Ro"],
 escenas="Escala molecular: doble hélice con grupos metilo como pequeñas esferas que se desprenden en cada replicación (dilución). Enzimas UHRF1 que se apagan y TET que se encienden. Gráfico 16 % → 4,5 % → 5 % sobre la línea de tiempo del MC02. El cromosoma X se «abre». Islas brillantes que permanecen metiladas (regiones resistentes) con el rótulo «asociación ≠ causalidad».",
 preguntas=["¿Por qué la desmetilación humana tarda ~4 semanas?", "¿Qué enzimas aumentan y cuáles disminuyen durante el proceso?", "¿Está demostrada la herencia transgeneracional a través de las regiones resistentes?"],
 siguiente="MC12 trata la impronta genómica.")

# ---------------- MC12 ----------------
mc(id="MC12", mundo=3, titulo="Impronta genómica: borrar y reescribir según el sexo",
 yt="Genes que recuerdan si vienen de mamá o de papá",
 objetivos=["Definir la impronta genómica y las ICR.", "Explicar por qué la línea germinal debe borrar y reescribir la impronta.", "Describir el momento del borrado en humanos y su relación con la enfermedad."],
 previos=["MC11.", "Herencia mendeliana y alelos."],
 narracion=[
 "Para la mayoría de los genes da igual si la copia procede de la madre o del padre. Pero en un grupo de genes no: solo se expresa una de las dos copias, según su origen parental. Este fenómeno se llama impronta genómica, y se controla mediante regiones de control cuya metilación difiere entre el alelo materno y el paterno.",
 "Pensemos en el problema que esto plantea a la línea germinal. Una mujer hereda improntas paternas en la mitad de esas regiones; sin embargo, todos sus óvulos deberán llevar improntas maternas. En el varón ocurre lo mismo, a la inversa. La única solución es borrar las improntas y volver a escribirlas según el sexo de quien formará los gametos.",
 "En las células germinales humanas, el borrado ocurre temprano. A las cinco semanas y media, solo seis de veintidós regiones de control conservan más del veinte por ciento de metilación. Hacia la séptima semana casi todas se han borrado; las excepciones observadas fueron IGF2R y PEG10. Por tanto, en humanos la mayor parte del borrado ocurre antes de colonizar la cresta gonadal, antes que en el ratón. Incluso en los modelos celulares, a los cuatro o cinco días ya se detecta una pérdida parcial en regiones como H19 y GNAS.",
 "La reescritura llega más tarde y depende del sexo. En la línea masculina, la remetilación se observa desde el segundo trimestre, y el espermatozoide maduro alcanza alrededor del ochenta y siete por ciento de metilación.",
 "Si el borrado o la reescritura fallan, puede producirse una expresión anómala de genes improntados. Existen enfermedades humanas causadas por alteraciones de la impronta, que estudiarás en genética médica.",
 "Borrar la memoria vuelve a las células germinales extraordinariamente flexibles. Esa flexibilidad es necesaria, pero también entraña un riesgo, que exploraremos en el último mundo."],
 terminos=["impronta genómica", "regiones de control de la impronta (en pantalla «ICR»)", "alelo", "IGF2R (/i-ge-efe dos erre/)", "PEG10 (/peg diez/)", "H19 (/hache diecinueve/)", "GNAS (/gue-nas/ ⚑ validar)"],
 matriz=[("Concepto de impronta e ICR con metilación diferencial", "Ta (contexto); concepto general ⚑ libro de genética", "—", "Hecho conceptual"), ("6/22 ICR con >20 % a la semana 5,5; casi todas borradas a la semana 7, excepto IGF2R y PEG10", "Ta", "H", "Hecho"), ("Borrado predominante antes de la colonización y antes que en el ratón", "Ta", "H/M", "Interpretación de los autores"), ("Pérdida parcial en H19 y GNAS en hPGCLC a los días 4-5", "Ta", "H-iv", "Hecho"), ("Remetilación masculina desde el segundo trimestre; espermatozoide ~87 %", "Ta (citando a Wermann 2010 y datos publicados)", "H", "Hecho de la literatura citada"), ("Enfermedades de impronta", "⚑ libro de genética", "—", "Mencionadas sin detalle")],
 simplificaciones=["«La mitad de esas regiones» simplifica que la impronta paterna afecta a las ICR metiladas paternamente.", "No se nombran síndromes concretos ⚑ hasta disponer de una fuente leída."],
 fuentes=["Ta"],
 escenas="Par de cromosomas homólogos con «sellos» de color (materno magenta, paterno cian) en las ICR. Animación: los sellos se borran en la CGP y se reescriben en un solo color según el sexo (óvulo: todos maternos; espermatozoide: todos paternos). Contador 22 ICR → 6 → 2 (IGF2R, PEG10). Cartela «Continúa en: Genética médica».",
 preguntas=["¿Por qué la línea germinal debe borrar la impronta?", "¿Qué ICR escaparon al borrado en el estudio de Tang?", "¿Cuándo ocurre el borrado en humanos respecto a la colonización gonadal?"],
 siguiente="MC13 (Mundo IV) aborda los tumores germinales extragonadales.")

# ---------------- MC13 ----------------
mc(id="MC13", mundo=4, titulo="Tumores germinales extragonadales de línea media: clasificación y teorías de origen",
 yt="Cuando una célula germinal se pierde: tumores en la línea media",
 objetivos=["Relacionar la localización de los tumores germinales extragonadales con la ruta migratoria.", "Clasificar por edad y relación con GCNIS (tipos I y II).", "Comparar las teorías de origen y distinguir hipótesis de hecho."],
 previos=["MC06, MC09.", "Concepto de neoplasia y lesión precursora."],
 narracion=[
 "Normalmente, las células germinales que se extravían mueren. Pero si alguna sobrevive en el lugar equivocado, podría originar un tumor de células germinales fuera de la gónada.",
 "Estos tumores extragonadales no aparecen al azar: se concentran en la línea media del cuerpo, el mismo eje que recorren las células germinales durante su viaje. En niños predominan en la región sacrococcígea y en el cráneo; en adultos, en el mediastino, el retroperitoneo y el cráneo. Representan una minoría, alrededor del tres por ciento de todos los tumores germinales, y casi la mitad de ellos se localiza en el sistema nervioso central.",
 "Para entenderlos, la patología distingue tipos según la edad y el origen. Los tumores de tipo uno aparecen en recién nacidos y niños pequeños, típicamente antes de los seis años: son los teratomas y los tumores del saco vitelino prepuberales. El teratoma sacrococcígeo neonatal pertenece a este grupo. Los de tipo dos aparecen desde la adolescencia; incluyen seminomas, carcinomas embrionarios y otros, y en el testículo derivan de una lesión precursora llamada neoplasia de células germinales in situ, o GCNIS. Los tumores germinales mediastínicos de adolescentes y adultos se clasifican en este segundo tipo.",
 "La explicación más aceptada para su localización en la línea media es la teoría de la célula germinal: células germinales primordiales que no alcanzaron la gónada, no fueron eliminadas y quedaron detenidas en su maduración. Se ha propuesto incluso que algunas sigan las fibras nerviosas simpáticas hasta otros órganos.",
 "Pero existen alternativas. Algunos autores proponen un origen en células madre embrionarias desplazadas durante la gastrulación; otros, en células madre neurales o, para los tumores intracraneales, en poblaciones residentes en la hipófisis. Y hay una objeción importante: no se han demostrado células germinales primordiales en el cerebro fetal humano.",
 "La teoría germinal es plausible y predominante, pero sigue siendo una hipótesis. Para avanzar, necesitamos herramientas que conecten la biología con la patología: los marcadores."],
 terminos=["extragonadales", "sacrococcígea (/sa-cro-coc-CÍ-gea/; prueba pendiente)", "mediastino", "retroperitoneo", "teratoma", "tumor del saco vitelino", "seminoma", "carcinoma embrionario", "GCNIS (en pantalla; la narración dice «neoplasia de células germinales in situ»)", "hipófisis"],
 matriz=[("Localización en la línea media: niños (sacrococcígea, cráneo); adultos (mediastino > retroperitoneo > cráneo)", "DF", "H", "Hecho"), ("~3 % de los tumores germinales; casi la mitad de los extragonadales en el SNC", "Ma (citando a Arora y Smith)", "H", "Hecho epidemiológico citado"), ("Tipo I: prepuberal (<6 años), teratoma/tumor del saco vitelino, sin GCNIS", "CM26, Fi25, Bo25", "H", "Clasificación (OMS 2016 vía revisiones)"), ("Sacrococcígeo neonatal = tipo I; mediastínico adolescente/adulto = tipo II", "Bo25 (tabla 3)", "H", "Clasificación"), ("Tipo II testicular derivado de GCNIS", "Fi25, CM26", "H", "Hecho patológico"), ("Teoría de la célula germinal «la más aceptada»", "DF", "—", "Hipótesis predominante"), ("Vía por la cadena simpática", "Ma", "—", "Hipótesis"), ("Alternativas: células madre embrionarias, neurales, hipofisarias", "Zh", "—", "Hipótesis"), ("Sin evidencia de CGP en el cerebro fetal humano", "Zh", "H", "Hecho (ausencia de evidencia)")],
 simplificaciones=["El teratoma mediastínico infantil puede ser de tipo prepuberal (Bo25); la narración generaliza «adolescentes y adultos» → tipo II.", "No se menciona el tipo III (espermatocítico) ni el esquema 0-5 de Oosterhuis-Looijenga.", "La clasificación OMS 2016 se cita a través de revisiones (no se leyó el original)."],
 fuentes=["DF", "Ma", "Zh", "Bo25", "CM26", "Fi25", "Ku20"],
 escenas="Figura corporal neutra translúcida con la línea media iluminada; los sitios aparecen como puntos (sacrococcígeo y cráneo en niño; mediastino, retroperitoneo y cráneo en adulto). Reutiliza el plano 9 corregido del EP01 (rótulos «futuro mediastino» y «eminencia caudal»). Tabla animada tipo I / tipo II con iconos de edad. Balanza «Teoría germinal / alternativas» con el rótulo «HIPÓTESIS».",
 preguntas=["¿Por qué los tumores germinales extragonadales se concentran en la línea media?", "Un teratoma sacrococcígeo neonatal, ¿de qué tipo es y se relaciona con GCNIS?", "Menciona una teoría alternativa al origen en CGP y una objeción a la teoría germinal."],
 siguiente="MC14 conecta los marcadores moleculares con la patología.")

# ---------------- MC14 ----------------
mc(id="MC14", mundo=4, titulo="Marcadores compartidos, pluripotencia y límites del conocimiento",
 yt="Expresar OCT4 no te hace pluripotente: biología vs patología",
 objetivos=["Usar SOX17, CD38, SOX2 y CD30 para conectar las CGP con seminoma y carcinoma embrionario.", "Explicar el papel de GCNIS e i(12p).", "Distinguir pluripotencia por marcadores de pluripotencia funcional.", "Sintetizar hecho, hipótesis y lo desconocido."],
 previos=["MC05, MC13."],
 narracion=[
 "Las células germinales primordiales y algunos tumores germinales comparten un lenguaje molecular. Conocerlo ayuda a entender su parentesco, pero exige no confundir semejanza con origen.",
 "Una línea celular derivada de un seminoma, llamada TCam-2, se parece mucho a las células humanas semejantes a las germinales: expresa SOX17 y CD38, y su perfil se sitúa entre esas células y las germinales de la gónada fetal. En cambio, las células madre embrionarias y las de carcinoma embrionario expresan SOX2 y CD30. Se ha propuesto usar estas diferencias para distinguir el seminoma del carcinoma embrionario, aunque esa aplicación todavía requiere validación.",
 "Otro dato clave: en el testículo, la lesión precursora GCNIS no presenta el isocromosoma del brazo corto del cromosoma doce, la alteración característica de los tumores invasivos pospuberales. Se piensa que esta alteración aparece durante la progresión hacia el tumor invasivo. Los teratomas y los tumores del saco vitelino prepuberales, en cambio, no se asocian a GCNIS.",
 "Ahora, una distinción fundamental: expresión no es función. Que una célula germinal exprese OCT4 y NANOG no demuestra que sea pluripotente. La pluripotencia se comprueba con pruebas funcionales, como la capacidad de diferenciarse en las tres capas germinales. Las células germinales primordiales están comprometidas con un destino. Sin embargo, en cultivo pueden reprogramarse: a partir de células humanas semejantes a las germinales se han obtenido líneas que sí se diferencian en las tres capas. Esa capacidad latente es una de las razones por las que se propone que una célula germinal extraviada podría originar un tumor con tejidos muy diversos.",
 "Resumamos con honestidad. Sabemos que la ruta existe y que los tumores extragonadales siguen la línea media. Sospechamos que muchos derivan de células germinales extraviadas. Y todavía no sabemos por qué unas pocas escapan a la apoptosis.",
 "En la última microclase reuniremos todo el capítulo."],
 terminos=["TCam-2 (/te-cam dos/)", "CD30 (/ce-de treinta/)", "isocromosoma 12p (en pantalla «i(12p)»)", "pospuberal", "tres capas germinales (ectodermo, mesodermo, endodermo)"],
 matriz=[("TCam-2 similar a hPGCLC; SOX17, CD38; perfil intermedio", "Ir", "H-iv / línea tumoral", "Hecho"), ("Células madre embrionarias y carcinoma embrionario: SOX2 y CD30", "Ir", "H-iv", "Hecho"), ("Uso diagnóstico CD38/SOX17 frente a CD30/SOX2", "Ir", "—", "Propuesta no validada"), ("GCNIS sin i(12p); i(12p) en la progresión", "Fi25, CM26", "H", "Hecho + «se piensa»"), ("Teratoma/tumor del saco vitelino prepuberales no relacionados con GCNIS", "Fi25, CM26, Bo25", "H", "Hecho (clasificación)"), ("Expresión ≠ pluripotencia funcional", "Principio; St25", "—", "Principio"), ("hEGCLC derivadas de hPGCLC: diferenciación en tres capas", "St25", "H-iv", "Hecho"), ("Pluripotencia latente → tumores con tejidos diversos", "Ro, DF", "—", "Hipótesis")],
 simplificaciones=["«Se ha obtenido líneas» = hEGCLC (St25); no se mencionan las CGE de fetos humanos (Shamblott 1998, no leído).", "«Muchos derivan» refleja la hipótesis predominante; no es un hecho."],
 fuentes=["Ir", "Fi25", "CM26", "Bo25", "St25", "Ro", "DF"],
 escenas="Tabla molecular «semáforo»: columnas CGP · seminoma · carcinoma embrionario; filas SOX17, CD38, SOX2, CD30 (encendido/apagado). Cariotipo estilizado con i(12p) resaltado. Escena «expresión ≠ función»: una célula con etiquetas OCT4/NANOG frente a una prueba de tres capas (tres colores). Cartela final de tres columnas: SABEMOS · SOSPECHAMOS · NO SABEMOS.",
 preguntas=["¿Qué marcadores diferencian, en principio, el seminoma del carcinoma embrionario?", "¿Presenta GCNIS el i(12p)?", "¿Por qué la expresión de OCT4 no demuestra pluripotencia?"],
 siguiente="MC15 integra todo el capítulo y propone la autoevaluación.")

# ---------------- MC15 ----------------
mc(id="MC15", mundo=4, titulo="Síntesis integradora y autoevaluación del Capítulo 01",
 yt="¿Dominas las células germinales primordiales? 5 preguntas de examen",
 objetivos=["Integrar los cuatro mundos en un modelo coherente.", "Autoevaluar los objetivos principales mediante recuperación activa."],
 previos=["MC01-MC14."],
 narracion=[
 "Recorramos el capítulo completo.",
 "Hacia la segunda o tercera semana, en la región posterior del embrión, un pequeño grupo de células recibe la señal BMP durante una breve ventana de competencia. En los modelos humanos, el trío formado por SOX17, TFAP2C y BLIMP1 establece su identidad y silencia los programas somáticos.",
 "Entre la tercera y la cuarta semana se reconocen en la pared del saco vitelino. El plegamiento las incorpora al intestino posterior. Desde allí pasan al mesenterio dorsal, orientadas por señales como CXCL12 y KITLG, y hacia la quinta semana colonizan las crestas gonadales.",
 "Mientras viajan, borran casi toda la metilación de su ADN y sus improntas. Las que se extravían suelen morir por apoptosis; si sobreviven, podrían originar tumores de la línea media.",
 "Ahora, ponte a prueba. Detén el video después de cada pregunta.",
 "Primera. ¿Qué factor de transcripción es indispensable para la especificación germinal humana, pero no participa en la del ratón? Respuesta: SOX17.",
 "Segunda. Ordena estas estaciones: mesenterio dorsal, pared del saco vitelino, cresta gonadal e intestino posterior. Respuesta: saco vitelino, intestino posterior, mesenterio dorsal y cresta gonadal.",
 "Tercera. ¿Por qué la desmetilación del genoma germinal tarda unas cuatro semanas en humanos y solo días en el ratón? Respuesta: porque las células germinales humanas se dividen mucho más lentamente, y la metilación se diluye con cada división.",
 "Cuarta. Un recién nacido presenta un teratoma sacrococcígeo. ¿Se relaciona con la neoplasia de células germinales in situ? Respuesta: no. Es un tumor de tipo uno, prepuberal, no relacionado con esa lesión.",
 "Quinta. Una célula expresa OCT4 y NANOG. ¿Es necesariamente pluripotente? Respuesta: no. La pluripotencia se demuestra con pruebas funcionales, no solo con marcadores.",
 "Encontrarás más preguntas en el material complementario. Este fue el viaje de las células germinales primordiales: el origen celular de la siguiente generación."],
 terminos=["(los de MC01-MC14)"],
 matriz=[("Todas las afirmaciones resumen MC01-MC14", "Ver matrices previas", "—", "Heredado"), ("Explicación de la dilución por replicación", "Ta", "H", "Interpretación de los autores (se presenta como explicación aceptada; ⚑ matizar «se explica principalmente»)")],
 simplificaciones=["La respuesta 3 presenta como causa la interpretación de Tang (dilución acoplada a la replicación).", "«Hacia la segunda o tercera semana» engloba la inferencia temporal (MC02)."],
 fuentes=["(todas las del capítulo)"],
 escenas="Montaje rápido de los planos clave de cada mundo (reutilización total, sin render nuevo salvo cartelas). Preguntas en pantalla con cuenta regresiva y el ícono «pausa»; respuestas reveladas con animación sobria. Cierre con la tarjeta corporativa 8BM y historiasclinicas.net.",
 preguntas=["(5 en el video) + banco de unas 30 preguntas en documento aparte (Fase 2b)"],
 siguiente="Fin del capítulo. Puente: Capítulo 02 (no iniciado).")

# --------------- generación ---------------
NOMBRE_MUNDO = {0: "Introducción", 1: "Mundo I · Identidad y especificación", 2: "Mundo II · El viaje celular", 3: "Mundo III · Memoria epigenética", 4: "Mundo IV · Correlación clínica e integración"}
def palabras(txt): return len(re.findall(r"[\wáéíóúüñÁÉÍÓÚÜÑ]+", txt))
def dur(n): s = round(n / WPM * 60); return f"{s//60}:{s%60:02d}"
def md(m, n):
    L = [f"## {m['id']} · {m['titulo']}", "", f"**Título propuesto para YouTube:** {m['yt']}  ", f"**Bloque:** {NOMBRE_MUNDO[m['mundo']]}  ", f"**Palabras:** {n} · **Duración estimada (voz A, 119 palabras/min):** {dur(n)}", "",
         "### Objetivos de aprendizaje"] + [f"{i+1}. {o}" for i, o in enumerate(m["objetivos"])] + ["", "### Conocimientos previos"] + [f"- {p}" for p in m["previos"]] + ["",
         "### Guion narrado (palabra por palabra)"] + [f"> {p}\n>" for p in m["narracion"]] + ["", "### Terminología y pronunciaciones especiales"] + [f"- {t}" for t in m["terminos"]] + ["",
         "### Matriz de evidencia", "| Afirmación | Fuente | Sistema | Estado |", "|---|---|---|---|"] + [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in m["matriz"]] + ["",
         "### Simplificaciones pedagógicas"] + [f"- {s}" for s in m["simplificaciones"]] + ["", "### Bibliografía realmente consultada"] + [f"- {FUENTES.get(f, f)}" for f in m["fuentes"]] + ["",
         "### Escenas y mecanismos previstos (preliminar)", m["escenas"], "", "### Preguntas de autoevaluación"] + [f"{i+1}. {q}" for i, q in enumerate(m["preguntas"])] + ["",
         f"### Conexión con la siguiente microclase\n{m['siguiente']}", "", "---", ""]
    return "\n".join(L)
if __name__ == "__main__":
    out = pathlib.Path(__file__).parent; resumen = []; total = 0
    for mundo in range(5):
        partes = [f"# Capítulo 01 · Guiones V1 · {NOMBRE_MUNDO[mundo]}", "Estado: **BORRADOR para aprobación del director (Fase 2)**. Pronunciaciones no aprobadas. ⚑ = pendiente de verificación.", ""]
        for m in [x for x in MC if x["mundo"] == mundo]:
            n = palabras(" ".join(m["narracion"])); total += n; resumen.append((m["id"], m["titulo"], n, dur(n))); partes.append(md(m, n))
        (out / f"guiones_mundo{mundo}.md").write_text("\n".join(partes), encoding="utf-8")
    (out / "guiones_v1.json").write_text(json.dumps(MC, ensure_ascii=False, indent=1), encoding="utf-8")
    t = round(total / WPM * 60)
    print("\n".join(f"{a}\t{c} palabras\t{d}\t{b}" for a, b, c, d in resumen)); print(f"TOTAL {total} palabras ≈ {t//60}:{t%60:02d}")
