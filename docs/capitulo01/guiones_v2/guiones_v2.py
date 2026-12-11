# -*- coding: utf-8 -*-
"""Capítulo 01 · Guion documental continuo V2. Fuente única.
Reutiliza objetivos, matrices, fuentes y terminología de la V1 (que se conserva intacta como versión histórica)
y sustituye títulos, narración, transiciones y escenas. Genera:
  CAP01_GUION_DOCUMENTAL_MAESTRO_V2.md · episodios/EP00..EP15_V2.md · ../MATRIZ_CONTINUIDAD_CAP01.md · guiones_v2.json
"""
import json, re, copy, pathlib, sys
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "guiones"))
import guiones_v1 as V1  # noqa: E402

WPM = 119
CAP = "Células germinales primordiales"
TITULOS = ["Prólogo", "La línea germinal", "Cronología del desarrollo", "El origen celular", "Señalización BMP",
           "Especificación molecular", "Anatomía de la migración", "Motilidad celular", "Quimiotaxis",
           "Supervivencia y apoptosis", "Colonización gonadal", "Reprogramación epigenética", "Impronta genómica",
           "Tumores extragonadales", "Marcadores y pluripotencia", "Síntesis y conclusión"]
BLOQUE = {0: "Apertura", 1: "Identidad", 2: "Identidad", 3: "Identidad", 4: "Identidad", 5: "Identidad",
          6: "Viaje", 7: "Viaje", 8: "Viaje", 9: "Viaje", 10: "Viaje", 11: "Memoria", 12: "Memoria",
          13: "Clínica", 14: "Clínica", 15: "Cierre"}  # momentos narrativos internos: NO aparecen en pantalla

N = {}  # narración V2 por episodio
N[0] = [
 "Cinco semanas y media después de la fecundación. El embrión mide unos nueve milímetros. Sus extremidades son apenas esbozos, y sus gónadas todavía no se han diferenciado.",
 "Sin embargo, junto a la pared dorsal de su cuerpo, un pequeño grupo de células está terminando un viaje que comenzó semanas atrás.",
 "Son las células germinales primordiales: las únicas que, algún día, podrán formar óvulos o espermatozoides. Todo lo que este embrión transmita a la siguiente generación pasará por ellas.",
 "Nacen lejos del lugar donde vivirán. Adquieren su identidad muy temprano, en una etapa que casi nunca ha podido observarse en un embrión humano. Atraviesan el cuerpo en formación siguiendo señales químicas. Y, mientras avanzan, borran casi toda la memoria química de su ADN.",
 "Esta historia se reconstruye con piezas de distinto valor: embriones humanos donados para la investigación, células humanas cultivadas en el laboratorio y experimentos en otras especies. En este documental diremos siempre de dónde procede cada dato. Y diremos también lo que todavía no sabemos.",
 "Porque, cuando el viaje falla, algunas de estas células podrían estar en el origen de tumores poco frecuentes.",
 "Para entender por qué, empecemos por la pregunta más básica: ¿qué hace diferente a una célula germinal?"]
N[1] = [
 "Casi todas las células de un organismo pertenecen a la línea somática. Forman la piel, los músculos, el corazón o el cerebro, y su historia termina con la vida del individuo.",
 "Solo una pequeña población sigue un camino distinto: la línea germinal. Es la única capaz de formar gametos y, por tanto, de transmitir el genoma a la siguiente generación.",
 "Las fundadoras de ese linaje son las células germinales primordiales. Aparecen muy temprano, mucho antes que las gónadas que las albergarán. Durante semanas recorrerán el embrión hasta alcanzar las crestas gonadales, donde darán origen a las precursoras de los óvulos o de los espermatozoides.",
 "¿Cómo se reconocen? En el embrión humano expresan una combinación característica de proteínas: OCT4 y NANOG, asociadas a la pluripotencia; SOX17 y TFAP2C, propias del programa germinal humano; el receptor KIT en su membrana; y la enzima fosfatasa alcalina. Ningún marcador aislado basta: es la combinación la que define su identidad.",
 "Una aclaración importante. Que una célula exprese OCT4 o NANOG no significa que sea pluripotente. Las células germinales primordiales están comprometidas con un destino: formar gametos. Ese compromiso es progresivo, y se considera definitivo después de colonizar la gónada, cuando activan genes germinales tardíos como DAZL.",
 "Para seguir a estas células necesitamos, antes que nada, un calendario fiable."]
N[2] = [
 "Fechar el desarrollo humano exige elegir un reloj. Los embriólogos cuentan el tiempo desde la fecundación; la obstetricia, desde el primer día de la última menstruación. La diferencia es de unas dos semanas. En este documental usaremos siempre semanas después de la fecundación.",
 "Existe además un tercer sistema: los estadios de Carnegie, que clasifican al embrión por su morfología, y no por su edad ni por su tamaño. Por eso, cualquier equivalencia entre estadio, días y longitud vértice-nalga es solo aproximada: los embriones varían, y las medidas de especímenes fijados pueden alterarse de forma notable.",
 "Con esa advertencia, ordenemos los hechos.",
 "Hacia la segunda o tercera semana se especifican las células germinales primordiales. Este momento se infiere de modelos celulares y animales: en el ser humano no se ha observado directamente.",
 "Entre la tercera y la cuarta semana, se reconocen en la pared del saco vitelino, cerca de la base del alantoides. Durante la cuarta semana, el plegamiento del embrión las incorpora al epitelio del intestino posterior.",
 "Entre la cuarta y la sexta semana, abandonan el intestino, atraviesan el mesenterio dorsal y alcanzan las crestas gonadales. En un embrión de cuatro semanas y media, de unos cinco milímetros, ya se observan en el mesenterio; hacia las cinco semanas y media, con unos nueve milímetros, se encuentran en la región gonadal.",
 "Al mismo tiempo, y no después, su genoma pierde metilación: alrededor del dieciséis por ciento en células femeninas de cinco semanas y media, y cerca del cinco por ciento entre la séptima y la novena semana.",
 "Después de la novena semana, las células germinales femeninas comienzan a entrar en meiosis, mientras que las masculinas entran en reposo.",
 "Este calendario será nuestro mapa. Pero su primera fecha es también la más incierta: el momento, y el lugar, en que nace una célula germinal humana."]
N[3] = [
 "El lugar exacto en que nace una célula germinal humana todavía no se conoce con certeza.",
 "En el ratón, el proceso se conoce con detalle. Hacia el sexto día, unas seis células del epiblasto proximal activan el gen Prdm1. Poco después, un grupo de unos cuarenta y cinco precursores se reúne en la base del alantoides, junto a la región posterior de la estría primitiva.",
 "En el cerdo, cuyo embrión forma, como el nuestro, un disco plano, las células germinales aparecen en el epiblasto posterior, justo antes de que se forme la estría primitiva: primero, alrededor de sesenta; pocos días después, más de trescientas.",
 "En el macaco, en cambio, las primeras células germinales se han descrito en el amnios naciente, antes de la gastrulación. Y en la frontera entre el amnios y el epiblasto se detectan células con marcadores germinales.",
 "¿Y en el ser humano? Por razones éticas y legales, los embriones solo pueden cultivarse hasta el día catorce, justo cuando ocurre la especificación, y los embriones de la tercera semana son extraordinariamente escasos. En el análisis de un único embrión humano en gastrulación, en el estadio siete de Carnegie, las células con firma germinal aparecen asociadas a la región de la estría primitiva.",
 "Para estudiar lo que no podemos observar, se usan células madre pluripotentes humanas que, con las señales adecuadas, generan células semejantes a las germinales primordiales. Son un modelo poderoso, pero con límites: su eficiencia es variable y no reproducen todo el desarrollo posterior.",
 "Con estos datos coexisten tres hipótesis: un origen en el epiblasto posterior, un origen en el amnios, o un progenitor compartido en la frontera entre ambos. La evidencia actual apunta a la región posterior del embrión, probablemente cerca de esa frontera, pero la cuestión sigue abierta.",
 "Sea cual sea el lugar exacto, en todas las especies y modelos estudiados el proceso necesita una misma señal."]
N[4] = [
 "Esa señal es la proteína morfogenética ósea, conocida como BMP. La especificación germinal no es un programa que la célula active por sí sola: necesita recibirla desde fuera.",
 "En el ratón, BMP procede de los tejidos extraembrionarios vecinos al epiblasto. Al unirse a sus receptores en la membrana, estos fosforilan a las proteínas SMAD uno, cinco y ocho. Las SMAD fosforiladas entran en el núcleo y activan los genes que inician el destino germinal. El equilibrio entre BMP y otra señal, NODAL, induce además a WNT3.",
 "Pero la señal sola no basta. La célula debe ser competente, es decir, capaz de responder. Y la competencia es una ventana transitoria.",
 "En embriones de cerdo cultivados, el epiblasto de la fase bilaminar temprana no responde a las señales inductoras. Responde con eficacia justo antes de que aparezca la estría primitiva, y esa capacidad disminuye cuando comienza la gastrulación. Si se bloquea la señal BMP, la inducción desaparece: ninguno de cinco explantes tratados formó células germinales.",
 "En los modelos celulares humanos ocurre algo semejante. Las células madre se orientan primero hacia un estado precursor del mesendodermo. Hacia las doce horas alcanzan su máxima competencia germinal, y hacia las dieciocho ya la están perdiendo, a medida que se dirigen hacia endodermo y mesodermo. Para adquirir esa competencia hacen falta, además, WNT y ACTIVINA o NODAL. Si se inhibe BMP, la formación de células germinales cae drásticamente.",
 "Un matiz esencial: el papel de BMP en el embrión humano vivo no se ha demostrado directamente. Lo inferimos del ratón, del cerdo y de los modelos celulares humanos.",
 "Dentro del núcleo, la señal enciende un circuito de genes. Y en el ser humano ese circuito no es el mismo que en el ratón."]
N[5] = [
 "En el ratón, el destino germinal depende de tres factores: Prdm1, Prdm14 y Tfap2c. Durante años se asumió que el ser humano usaría el mismo circuito. Los modelos celulares humanos mostraron otra cosa.",
 "El primer protagonista es SOX17. En el ratón no interviene en la especificación germinal; en las células humanas es indispensable. Sin SOX17 no se forman células germinales, y SOX17 es necesario para que se exprese PRDM1, también llamado BLIMP1.",
 "BLIMP1 actúa como un guardián: reprime los programas somáticos. Cuando falta, se activan genes de endodermo, de mesodermo y genes HOX que la célula germinal debería mantener apagados. En células humanas sin BLIMP1 se alteran más de novecientos genes, y dos tercios de ellos quedan desreprimidos.",
 "El tercer protagonista es TFAP2C. En células madre humanas a las que se elimina este gen, la formación de células germinales desaparece por completo, aunque esas mismas células siguen formando otros tejidos. TFAP2C ayuda a abrir regiones reguladoras asociadas a la pluripotencia, entre ellas un potenciador del gen OCT4, y favorece la expresión de KLF4.",
 "¿En qué orden actúan? Aquí no hay consenso. Algunos estudios sitúan a TFAP2C por encima de SOX17; otros lo describen actuando en paralelo y de forma interdependiente. Lo más prudente es entenderlos como un trío que se sostiene mutuamente, activado por la señal BMP a través de efectores inmediatos como GATA3.",
 "El resultado es una célula con una identidad singular: expresa OCT4 y NANOG, pierde SOX2, que en el ratón sí se mantiene, y muestra en su superficie la proteína CD38, presente en todas las células germinales humanas analizadas en las semanas seis y siete.",
 "Recuerda la naturaleza de esta evidencia: casi todo procede de células humanas en cultivo. En el embrión humano solo podemos observar correlaciones.",
 "Con esa identidad, las células germinales esperan en la región posterior del embrión, junto al saco vitelino. Desde allí comenzará su viaje."]
N[6] = [
 "Para seguir ese viaje necesitamos ver el embrión en tres dimensiones, entre la tercera y la sexta semana.",
 "Comencemos por el saco vitelino. Hacia la tercera y cuarta semana, las células germinales se reconocen en su pared, cerca de la base del alantoides, una pequeña evaginación del extremo caudal.",
 "En la cuarta semana, el embrión se pliega en dos direcciones: de la cabeza a la cola y de lado a lado. Este plegamiento incorpora la porción dorsal del saco vitelino al interior del cuerpo y forma el intestino primitivo. Su parte caudal es el intestino posterior, y las células germinales quedan dentro de su epitelio.",
 "Ahora hagamos un corte transversal del tronco. En el centro, el tubo intestinal. Por encima, el mesenterio dorsal, una lámina que suspende el intestino de la pared posterior del cuerpo. Más arriba, en la línea media, la aorta dorsal, y a ambos lados, las cadenas simpáticas en formación. Lateralmente se sitúan los mesonefros, y en su cara medial se engrosan las crestas gonadales.",
 "En un embrión de cuatro semanas y media, las células germinales se observan en el epitelio del intestino posterior y en el mesénquima del mesenterio dorsal. Una semana después, se encuentran ya en la región de las crestas.",
 "La ruta, por tanto, va del saco vitelino al intestino posterior; del intestino, al mesenterio dorsal; de ahí, a la pared dorsal del cuerpo; y finalmente, a las crestas gonadales, a ambos lados de la línea media.",
 "Recuerda esa línea media: volveremos a ella cuando hablemos de tumores.",
 "Ahora acerquémonos a una sola célula, en el momento en que debe abandonar el epitelio del intestino."]
N[7] = [
 "Para llegar hasta ese epitelio, las células germinales no tuvieron que moverse por sí mismas. Durante el plegamiento fueron transportadas pasivamente, como pasajeras de los movimientos del propio embrión.",
 "Para salir, en cambio, deben atravesar la membrana basal y pasar al mesénquima del mesenterio dorsal. En embriones humanos de cuatro a cinco semanas se ha propuesto que lo hagan mediante un proceso semejante a la transición epitelio-mesénquima, el mismo tipo de cambio que permite a otras células abandonar un epitelio y volverse móviles. Es una hipótesis: los propios autores advierten que las células germinales quizá no sean células epiteliales típicas, y que podrían usar otro mecanismo.",
 "Ya en el mesénquima, la migración se vuelve activa. Las células germinales se adhieren a la matriz extracelular, la red de proteínas que ocupa el espacio entre las células, y la usan como soporte. Las integrinas son los receptores que conectan la célula con esa matriz. En el ratón, sin la integrina beta uno las células germinales se especifican, pero su migración hacia las crestas queda gravemente obstaculizada; otras integrinas, en cambio, resultan prescindibles. A lo largo de la ruta abunda la fibronectina, una proteína de la matriz propuesta como sustrato del desplazamiento.",
 "En el laboratorio, las células humanas semejantes a las germinales se desplazan activamente sobre matrices de membrana basal, lo que muestra su capacidad intrínseca de moverse.",
 "Durante décadas se discutió si esta migración era activa o pasiva. Hoy se entiende como una combinación: primero, transporte pasivo; después, desplazamiento activo.",
 "Moverse, sin embargo, no basta. Para llegar al destino correcto, la célula necesita orientarse."]
N[8] = [
 "Orientarse dentro de un embrión significa leer gradientes químicos. Este proceso se llama quimiotaxis.",
 "El eje mejor estudiado es el de la quimiocina CXCL12 y su receptor CXCR4. En el ratón, CXCL12 se expresa en los tejidos dorsales y en el mesonefros, y las células germinales expresan CXCR4. Cuando se añade CXCL12 de manera uniforme a cortes de intestino en cultivo, las células salen del intestino, pero quedan dispersas en la línea media: pierden la dirección. Y los ratones sin CXCR4 llegan con menos células germinales a las crestas.",
 "¿Y en el ser humano? Las células humanas semejantes a las germinales expresan intensamente CXCR4, y al exponerlas a CXCL12 activan genes de migración y de supervivencia. Es una evidencia sólida, pero procede de modelos celulares.",
 "El segundo eje es KIT, el receptor que ya identificamos en la membrana de estas células, y su ligando, KITLG, también llamado factor de células madre. En embriones humanos, este ligando se detecta en el epitelio del intestino posterior y a lo largo de la ruta migratoria. Su función quimiotáctica en humanos se propone, pero no se ha demostrado.",
 "Un tercer eje, descrito en el ratón, es WNT5A, que actúa sobre el receptor ROR2: sin WNT5A, las células germinales quedan retenidas en el intestino posterior.",
 "Existe además una controversia. En embriones humanos, a partir de la sexta semana, se observaron células germinales a lo largo de fibras nerviosas simpáticas, y se propuso que los nervios las guiaran. Sin embargo, en otros primates y en el ratón, los nervios llegan después que las células germinales. La pregunta sigue abierta.",
 "Seguir las señales tiene una consecuencia: la célula que se aparta de ellas queda expuesta."]
N[9] = [
 "Durante el viaje, cada célula germinal depende de su entorno para seguir viva.",
 "La señal de supervivencia mejor conocida es, de nuevo, KITLG. En el ratón existe en dos formas: una soluble y otra anclada en la membrana de las células vecinas. Ambas son necesarias, y la forma de membrana se ha descrito como un nicho que acompaña a las células germinales durante su desplazamiento.",
 "Cuando una célula se aleja de la ruta y pierde el contacto con KITLG, activa la apoptosis, la muerte celular programada, a través de la proteína Bax. En el ratón, las células germinales de la línea media presentan casi cuatro veces más apoptosis que las situadas lateralmente. Si se elimina Bax específicamente en las células germinales, aumenta el número de células ectópicas, aunque con el tiempo también desaparecen, por mecanismos aún desconocidos. Otras proteínas, como NANOS3, protegen a las que migran correctamente.",
 "En las células humanas semejantes a las germinales, CXCL12 induce genes antiapoptóticos, lo que sugiere que orientación y supervivencia también están conectadas en nuestra especie.",
 "Mientras migran, las células germinales se dividen, pero a ritmos muy distintos según la especie. En el ser humano, una célula germinal tarda unos seis días en duplicarse; en el ratón, unas doce horas. Esta lentitud será decisiva cuando veamos cómo se borra su memoria epigenética.",
 "El balance entre proliferación y apoptosis determina cuántas células llegan a la gónada. Y explica algo clínicamente importante: normalmente, casi todas las células extraviadas mueren.",
 "Las que permanecen en la ruta, en cambio, alcanzan su destino."]
N[10] = [
 "Hacia la quinta semana, las células germinales que han completado el viaje se instalan en las crestas gonadales. En un embrión de cinco semanas y media ya se encuentran en la región gonadal.",
 "La llegada marca un cambio de estado. Tras colonizar la gónada, activan genes germinales tardíos, y su linaje queda definitivamente restringido: su destino será formar gametos.",
 "¿Quién decide si formarán óvulos o espermatozoides? No solo su sexo cromosómico, sino también el entorno somático que las rodea. Una observación en el ratón lo muestra con claridad: las células germinales que quedan atrapadas en la glándula suprarrenal entran en meiosis, el programa típico femenino, tanto si son XX como si son XY. En humanos también se han encontrado células germinales en la suprarrenal, y las masculinas siguen allí un patrón femenino, aunque no se ha demostrado que entren en meiosis.",
 "En la gónada humana, los caminos divergen después de la novena semana. En el ovario, las células germinales comienzan a entrar en meiosis. En el testículo, en cambio, entran en un estado de reposo mitótico, y no completarán su diferenciación hasta mucho después.",
 "Las señales moleculares que desencadenan la meiosis y la formación de los gametos se estudian en la gametogénesis.",
 "Pero estas células no llegan a la gónada iguales a como partieron. Mientras migraban y se dividían, se estaba produciendo otra transformación, invisible al microscopio. Para verla, debemos volver unas semanas atrás y descender hasta su ADN."]
N[11] = [
 "Cada célula del cuerpo guarda una memoria química sobre su ADN. Una de sus formas principales es la metilación: la adición de grupos metilo a las citosinas, que contribuye a mantener genes silenciados. En las células somáticas y en las células madre embrionarias, cerca del ochenta por ciento de las regiones analizadas está metilado.",
 "La línea germinal no puede transmitir esa memoria tal cual. Debe borrarla, y lo hace durante el mismo periodo en que migra y coloniza la gónada.",
 "En células germinales humanas de embriones de cuatro a nueve semanas, la metilación cae de forma espectacular. En células femeninas de cinco semanas y media, la mediana es del dieciséis por ciento. A las siete semanas desciende al cuatro coma cinco por ciento, y entre la séptima y la novena se mantiene cerca del cinco por ciento. Es la ola de desmetilación más completa conocida en el ser humano.",
 "¿Cómo ocurre? Las células germinales apagan la maquinaria que copia la metilación en cada división: la proteína UHRF1 se vuelve indetectable, y las metiltransferasas DNMT3A y DNMT3B se reprimen. Al mismo tiempo aumentan las enzimas TET1 y TET2, que oxidan los grupos metilo. Los autores proponen que la metilación se diluye división tras división. Y como cada división humana tarda unos seis días, el proceso se prolonga unas cuatro semanas, frente a unos cinco días en el ratón.",
 "En las células femeninas, el cromosoma X inactivo pierde una marca represiva característica, lo que indica su reactivación.",
 "Pero el borrado no es total. Más de cien mil regiones resisten, la mayoría ricas en secuencias repetidas. Entre ellas, la mitad de los retrotransposones jóvenes de tipo SVA mantienen una metilación apreciable, lo que podría proteger al genoma de su movilización. Algunas regiones resistentes se asocian estadísticamente con rasgos neurológicos y metabólicos; que transmitan información entre generaciones es, por ahora, una hipótesis.",
 "Esta evidencia procede de pocos embriones, con solo dos réplicas por estadio. Y entre las memorias que se borran, hay una que exige un tratamiento especial: la impronta genómica."]
N[12] = [
 "Para la mayoría de los genes da igual si la copia procede de la madre o del padre. Pero en un grupo de genes no: solo se expresa una de las dos copias, según su origen parental. Este fenómeno se llama impronta genómica, y se controla mediante regiones de control cuya metilación difiere entre el alelo materno y el paterno.",
 "Pensemos en el problema que esto plantea a la línea germinal. Una mujer hereda de su padre improntas paternas; sin embargo, todos sus óvulos deberán llevar improntas maternas. En el varón ocurre lo mismo, a la inversa. La única solución es borrar las improntas y volver a escribirlas según el sexo de quien formará los gametos.",
 "En las células germinales humanas, el borrado ocurre temprano. A las cinco semanas y media, solo seis de veintidós regiones de control conservan más del veinte por ciento de metilación. Hacia la séptima semana casi todas se han borrado; las excepciones observadas fueron IGF2R y PEG10. Por tanto, en humanos la mayor parte del borrado ocurre alrededor de la colonización de la cresta gonadal, antes que en el ratón. Incluso en los modelos celulares, a los cuatro o cinco días ya se detecta una pérdida parcial en regiones como H19 y GNAS.",
 "La reescritura llega más tarde y depende del sexo. En la línea masculina, la remetilación se observa desde el segundo trimestre, y el espermatozoide maduro alcanza alrededor del ochenta y siete por ciento de metilación.",
 "Si el borrado o la reescritura fallan, puede producirse una expresión anómala de genes improntados. Existen enfermedades humanas causadas por alteraciones de la impronta, que se estudian en genética médica.",
 "Borrar la memoria vuelve a estas células excepcionalmente flexibles. Esa flexibilidad es necesaria. Pero se ha propuesto que también podría entrañar un riesgo, cuando una célula se extravía y sobrevive."]
N[13] = [
 "Normalmente, las células germinales que se extravían mueren. Pero si alguna sobrevive en el lugar equivocado, podría originar un tumor de células germinales fuera de la gónada.",
 "Estos tumores extragonadales no aparecen al azar: se concentran en la línea media del cuerpo, el mismo eje que recorren las células germinales durante su viaje. En niños predominan en la región sacrococcígea y en el cráneo; en adultos, en el mediastino, el retroperitoneo y el cráneo. Representan una minoría, alrededor del tres por ciento de todos los tumores germinales, y casi la mitad de ellos se localiza en el sistema nervioso central.",
 "Para entenderlos, la patología distingue tipos según la edad y el origen. Los tumores de tipo uno aparecen en recién nacidos y niños pequeños, típicamente antes de los seis años: son los teratomas y los tumores del saco vitelino prepuberales. El teratoma sacrococcígeo neonatal pertenece a este grupo. Los de tipo dos aparecen desde la adolescencia; incluyen seminomas, carcinomas embrionarios y otros, y en el testículo derivan de una lesión precursora llamada neoplasia de células germinales in situ, o GCNIS. Los tumores germinales mediastínicos de adolescentes y adultos se clasifican en este segundo tipo.",
 "La explicación más aceptada para su localización en la línea media es la teoría de la célula germinal: células germinales primordiales que no alcanzaron la gónada, no fueron eliminadas y quedaron detenidas en su maduración. Se ha propuesto incluso que algunas sigan las fibras nerviosas simpáticas hasta otros órganos.",
 "Pero existen alternativas. Algunos autores proponen un origen en células madre embrionarias desplazadas durante la gastrulación; otros, en células madre neurales o, para los tumores intracraneales, en poblaciones residentes en la hipófisis. Y hay una objeción importante: no se han demostrado células germinales primordiales en el cerebro fetal humano.",
 "La teoría germinal es plausible y predominante, pero sigue siendo una hipótesis. Para ponerla a prueba, necesitamos un puente entre la biología del desarrollo y la patología: los marcadores moleculares."]
N[14] = [
 "Las células germinales primordiales y algunos tumores germinales comparten un lenguaje molecular. Conocerlo ayuda a entender su parentesco, pero exige no confundir semejanza con origen.",
 "Una línea celular derivada de un seminoma, llamada TCam-2, se parece mucho a las células humanas semejantes a las germinales: expresa SOX17 y CD38, los mismos marcadores que distinguen a la célula germinal humana, y su perfil se sitúa entre esas células y las germinales de la gónada fetal. En cambio, las células madre embrionarias y las de carcinoma embrionario expresan SOX2 y CD30. Se ha propuesto usar estas diferencias para distinguir el seminoma del carcinoma embrionario, aunque esa aplicación todavía requiere validación.",
 "Otro dato clave: en el testículo, la lesión precursora GCNIS no presenta el isocromosoma del brazo corto del cromosoma doce, la alteración característica de los tumores invasivos pospuberales. Se piensa que esta alteración aparece durante la progresión hacia el tumor invasivo. Los teratomas y los tumores del saco vitelino prepuberales, en cambio, no se asocian a GCNIS.",
 "Y volvemos a una distinción del comienzo: expresión no es función. Que una célula germinal exprese OCT4 y NANOG no demuestra que sea pluripotente. La pluripotencia se comprueba con pruebas funcionales, como la capacidad de diferenciarse en las tres capas germinales. Las células germinales primordiales están comprometidas con un destino. Sin embargo, en cultivo pueden reprogramarse: a partir de células humanas semejantes a las germinales se han obtenido líneas que sí se diferencian en las tres capas. Esa capacidad latente es una de las razones por las que se propone que una célula germinal extraviada podría originar un tumor con tejidos muy diversos.",
 "Sabemos que la ruta existe y que los tumores extragonadales siguen la línea media. Sospechamos que muchos derivan de células germinales extraviadas. Y todavía no sabemos por qué unas pocas escapan a la apoptosis.",
 "Con estas piezas podemos, por fin, recorrer el viaje completo."]
N[15] = [
 "Volvamos al embrión de cinco semanas y media del comienzo, y recorramos el viaje que lo trajo hasta aquí.",
 "Hacia la segunda o tercera semana, en la región posterior del embrión, un pequeño grupo de células adquiere el destino germinal. Por los modelos animales y celulares sabemos que necesita la señal BMP durante una breve ventana de competencia. En las células humanas en cultivo, el trío formado por SOX17, TFAP2C y BLIMP1 establece su identidad y silencia los programas somáticos.",
 "Entre la tercera y la cuarta semana se reconocen en la pared del saco vitelino. El plegamiento las incorpora al intestino posterior. Atraviesan el mesenterio dorsal, guiadas, según los modelos, por señales como CXCL12, y hacia la quinta semana colonizan las crestas gonadales.",
 "Mientras viajan, borran casi toda la metilación de su ADN y sus improntas. Las que se extravían suelen morir; si sobreviven, podrían originar tumores de la línea media.",
 "Cinco preguntas para comprobar lo aprendido. Haz una pausa después de cada una.",
 "Primera. ¿Qué factor de transcripción es indispensable para la especificación germinal en los modelos humanos, pero no participa en la del ratón? Respuesta: SOX17.",
 "Segunda. Ordena estas estaciones: mesenterio dorsal, pared del saco vitelino, cresta gonadal e intestino posterior. Respuesta: saco vitelino, intestino posterior, mesenterio dorsal y cresta gonadal.",
 "Tercera. ¿Por qué la desmetilación del genoma germinal tarda unas cuatro semanas en humanos y solo días en el ratón? Respuesta: según la interpretación más aceptada, porque las células humanas se dividen más lentamente y la metilación se diluye con cada división.",
 "Cuarta. Un recién nacido presenta un teratoma sacrococcígeo. ¿Se relaciona con la neoplasia de células germinales in situ? Respuesta: no. Es un tumor de tipo uno, prepuberal, no relacionado con esa lesión.",
 "Quinta. Una célula expresa OCT4 y NANOG. ¿Es necesariamente pluripotente? Respuesta: no. La pluripotencia se demuestra con pruebas funcionales, no solo con marcadores.",
 "Este fue el viaje de las células germinales primordiales: el origen celular de la siguiente generación. Un viaje que, en el embrión humano, todavía guarda muchas preguntas."]

# ---- ajustes de metadatos respecto a la V1 ----
EXTRA_MATRIZ = {
 0: [("Embrión de 5,5 semanas, CRL ~9 mm, CGP en la región gonadal", "Ma", "H", "Hecho"),
     ("Gónadas aún indiferenciadas a las 5,5 semanas", "⚑ libro de texto (diferenciación gonadal ~sem 6-7)", "H", "⚑ Pendiente de fuente del curso"),
     ("Extremidades como esbozos en esa etapa", "⚑ libro de texto / UNSW (CS15-16)", "H", "⚑ Pendiente de fuente del curso")],
}
ESCENAS = {
 0: "Apertura en frío sobre el embrión maestro (CS15-16, ~9 mm) en penumbra; la cámara orbita lento desde ventral hasta la pared dorsal; un puñado de CGP en durazno junto a la cresta gonadal. Tres tarjetas de evidencia (embrión humano / célula en cultivo / otras especies) que se convierten en el sistema de iconos de todo el documental. Sin índice ni lista de episodios. El plano 9 sigue pendiente de corrección.",
}
PREVIOS_EXTRA = {}

def palabras(t): return len(re.findall(r"[\wáéíóúüñÁÉÍÓÚÜÑ]+", t))
def dur(n): s = round(n / WPM * 60); return f"{s//60}:{s%60:02d}"
def titulo(i): return f"{CAP} ({i:02d}/15) — {TITULOS[i]}"

EP = []
for i, m in enumerate(V1.MC):
    e = copy.deepcopy(m)
    e.update(ep=i, titulo=titulo(i), bloque=BLOQUE[i], narracion=N[i])
    e.pop("yt", None); e.pop("mundo", None); e.pop("siguiente", None)
    e["matriz"] = EXTRA_MATRIZ.get(i, []) + [tuple(r) for r in e["matriz"]]
    if i in ESCENAS: e["escenas"] = ESCENAS[i]
    e["escenas"] = e["escenas"].replace("Cartela «Continúa en: Gametogénesis».", "Rótulo discreto «Gametogénesis» (referencia, no cartela de cierre).").replace("Cartela «Continúa en: Genética médica».", "Rótulo discreto «Genética médica».")
    e["palabras"] = palabras(" ".join(N[i])); e["duracion"] = dur(e["palabras"])
    EP.append(e)
EP[0]["objetivos"] = ["Situar a las CGP en el embrión humano y en la transmisión hereditaria.", "Reconocer los tres tipos de evidencia (embrión humano, modelo celular humano, otras especies) que se usarán en todo el documental."]
EP[0]["preguntas"] = ["¿Por qué las CGP son las únicas células que pueden transmitir el genoma a la siguiente generación?", "¿Qué tres tipos de evidencia sostienen lo que sabemos sobre ellas?"]
EP[15]["objetivos"] = ["Integrar especificación, migración, reprogramación epigenética y correlación clínica en un modelo coherente, conservando el nivel de evidencia de cada parte.", "Autoevaluar los objetivos principales mediante recuperación activa."]
EP[15]["preguntas"] = ["Las 5 integradas en la narración", "Banco complementario: docs/capitulo01/BANCO_PREGUNTAS_CAP01.md (36 preguntas)"]
EP[15]["escenas"] = "Sin montaje de «resumen» con cortes rápidos: un único recorrido continuo de cámara por el embrión maestro, que retrocede de la semana 5,5 a la 3 y avanza de nuevo siguiendo la ruta (los planos maestros de los episodios 03, 06, 08 y 10, reencuadrados). Las preguntas aparecen como rótulos sobrios sobre la imagen en reposo (sin cuenta regresiva ni efectos de concurso); la respuesta se revela con la voz. Plano final: el embrión del prólogo, misma cámara y luz que el primer plano del episodio 00. En la versión Shorts, cierre corporativo 8BM de 1,8 s; en el documental, fundido a negro y créditos."

# ---- transiciones (15) ----
# campos: est (estadio), esc (escala), cam (cámara), mod (modelos), luz, pal (paleta), mov (movimiento), son (sonido), rot (rótulos), vis_out, vis_in, nota
T = {
 0: dict(vis_out="Embrión maestro CS15-16 visto desde dorsal; CGP durazno en la cresta, pulsando suavemente.", vis_in="Mismo embrión; la cámara sube y se aleja hasta mostrar la silueta somática (gris azulado) frente a las CGP (durazno).", est="CS15-16 (~5,5 sem posfecundación, ~9 mm) en ambos lados", esc="Embrión completo → embrión completo", cam="Órbita dorsal lenta; continúa el mismo movimiento sin corte (dolly out)", mod="Embrión maestro E-M1; CGP maestra C-1", luz="Clave fría cenital y contraluz cálido sobre las CGP", pal="Fondo azul noche; soma gris azulado; CGP durazno", mov="CGP con latido de luz lento; sin migración visible", son="Fondo ambiental grave continuo; la voz entra sin pausa larga (≤0,85 s)", rot="Desaparece el rótulo del título del prólogo; aparece el título del episodio 01", nota="Continuidad estricta."),
 1: dict(vis_out="Primer plano de una CGP con sus seis etiquetas moleculares; DAZL encendido como última.", vis_in="La CGP se reduce a un punto y se coloca sobre una línea de tiempo vertical; aparecen los dos relojes.", est="Sin estadio fijo (célula esquemática) → línea temporal sem 2-9", esc="Celular → esquema temporal", cam="Zoom out frontal estático", mod="CGP maestra C-1 (misma geometría y color)", luz="Se mantiene la clave fría; el fondo pasa a gráfico", pal="Durazno sobre azul noche; relojes en blanco cálido", mov="Las etiquetas moleculares se apagan una a una", son="Sin cambio de ambiente; un tic sutil al aparecer los relojes", rot="Las 6 etiquetas desaparecen; aparecen «posfecundación» y «gestacional»", nota="Cambio de escala de célula a calendario: es esquema, no anatomía."),
 2: dict(vis_out="Línea de tiempo completa; el primer hito (sem 2-3, «especificación») parpadea con un signo «≈».", vis_in="Disco embrionario CS7 visto desde dorsal; zona posterior difusa con signo de interrogación.", est="Línea temporal → CS7 (~15-17 días)", esc="Esquema temporal → embrión bilaminar/trilaminar", cam="El hito se amplía y se convierte en el disco (match cut por forma)", mod="Disco embrionario maestro D-7 (nuevo; se reutiliza en 03, 04 y 15)", luz="Fría, difusa; sin contraluz (incertidumbre)", pal="Azul noche; epiblasto en marfil; zona posterior durazno pálido", mov="Ninguno; respiración muy lenta del disco", son="Continuo", rot="Desaparece la línea temporal; rótulo de especie «Humano · n = 1»", nota="RETROCESO TEMPORAL declarado: de la sem 9 a la 2-3; el rótulo de la semana lo indica."),
 3: dict(vis_out="Disco humano con tres flechas de hipótesis que convergen en la región posterior.", vis_in="El mismo disco; acercamiento a la región posterior hasta la membrana de una célula del epiblasto.", est="CS6-7 en ambos lados", esc="Embrión → célula → membrana", cam="Dolly in continuo, cenital", mod="Disco D-7; célula del epiblasto (precursora, marfil)", luz="Fría; aparece un brillo cian de la señal BMP desde el borde extraembrionario", pal="Se introduce el cian como color de señal (BMP)", mov="Partículas de BMP difundiendo", son="Continuo; textura más fina al entrar en escala molecular", rot="Desaparecen las flechas de hipótesis; los rótulos de especie pasan a «Ratón · Cerdo · Modelo humano»", nota="Las especies cambian de rótulo; el universo visual no."),
 4: dict(vis_out="Núcleo celular con SMAD fosforiladas entrando; se encienden puntos en la cromatina.", vis_in="El mismo núcleo; los puntos de cromatina se resuelven en tres factores (SOX17, TFAP2C, BLIMP1).", est="Equivalente CS6-7 / modelo celular", esc="Molecular → molecular", cam="Estática dentro del núcleo; leve deriva", mod="Núcleo de la célula precursora, que adquiere el color durazno al final del episodio 05", luz="Interior nuclear cálido-tenue", pal="Cian (señal) → tres colores de factor; la célula vira de marfil a durazno", mov="Los SMAD se disocian; los factores se ensamblan", son="Continuo", rot="Rótulo fijo «Evidencia: modelos celulares humanos» permanece en el episodio 05", nota="Continuidad estricta."),
 5: dict(vis_out="Zoom out: la célula ya durazno junto a otras CGP en la región posterior del embrión, próxima al saco vitelino.", vis_in="Embrión maestro en transparencia en la semana 3-4; CGP en la pared del saco vitelino junto al alantoides.", est="CS7-9 → CS10-11 (~3-4 sem)", esc="Celular → embrión completo", cam="Dolly out continuo hasta plano general lateral", mod="CGP C-1 (durazno) → embrión maestro E-M1 en su fase de 3-4 sem", luz="Pasa a la clave general del embrión (fría cenital + contraluz)", pal="Durazno + estructuras anatómicas en marfil translúcido", mov="Inicio del plegamiento apenas sugerido", son="Continuo; ambiente amplio", rot="Desaparece el rótulo de modelo celular; aparecen etiquetas anatómicas", nota="Avance temporal moderado y real."),
 6: dict(vis_out="Corte transversal del tronco; una CGP en el epitelio del intestino posterior iluminada.", vis_in="Misma CGP en el mismo epitelio, a escala celular: membrana basal visible.", est="CS13 (~4,5 sem, ~5 mm)", esc="Tisular → celular", cam="Dolly in sobre el corte, sin cambio de ángulo", mod="Embrión E-M1 en corte; CGP C-1", luz="Constante", pal="Constante", mov="La CGP se redondea y emite prolongaciones", son="Continuo", rot="Desaparecen las 8 etiquetas anatómicas excepto «Intestino posterior»", nota="Continuidad estricta."),
 7: dict(vis_out="CGP ya en el mesénquima, avanzando por fibras de matriz; se detiene.", vis_in="Mismo campo de mesénquima; aparece el gradiente cian de CXCL12 desde dorsal.", est="CS13-15", esc="Celular → celular/tisular", cam="Ligero dolly out para abarcar el gradiente", mod="CGP C-1; matriz", luz="Constante; el gradiente añade luz cian dorsal", pal="Se añade cian (CXCL12) por coherencia con el código de señal", mov="La célula gira hacia el gradiente", son="Continuo", rot="«Integrina β1» desaparece; aparecen CXCL12/CXCR4", nota="Continuidad estricta."),
 8: dict(vis_out="Una CGP se desvía hacia la línea media y se aleja del gradiente.", vis_in="La misma célula desviada; el halo verde de KITLG a su alrededor comienza a apagarse.", est="CS14-16", esc="Celular", cam="Seguimiento lateral de la célula desviada", mod="CGP C-1 (instancia desviada)", luz="La zona de la línea media se vuelve más fría", pal="Verde KITLG se introduce como color de supervivencia", mov="La célula se ralentiza", son="Continuo; el ambiente pierde un armónico", rot="Desaparece «controversia: nervios»", nota="Continuidad estricta."),
 9: dict(vis_out="Población de CGP que alcanza la cresta mientras una ectópica se fragmenta en segundo plano.", vis_in="Cresta gonadal a escala tisular poblándose de CGP.", est="CS15-16 (~5-5,5 sem)", esc="Celular → tisular", cam="Dolly out y elevación hacia la cresta", mod="CGP C-1; cresta del embrión E-M1", luz="Contraluz cálido vuelve sobre la cresta", pal="Durazno dominante", mov="Agrupamiento en la cresta", son="Continuo", rot="Desaparecen los contadores 6 días/12 h", nota="Este plano coincide con el estado del embrión del prólogo: se cierra el círculo."),
 10: dict(vis_out="Cresta colonizada; la cámara entra en una CGP y atraviesa su núcleo.", vis_in="Doble hélice con grupos metilo; rótulo de semana «4,5 → 9».", est="Retroceso: sem 4-9 en paralelo con la migración", esc="Tisular → molecular", cam="Dolly in continuo hasta la cromatina", mod="CGP C-1 → ADN maestro", luz="Interior nuclear cálido-tenue (mismo que en el episodio 04/05)", pal="Metilos en magenta tenue sobre ADN marfil", mov="Replicación lenta", son="Continuo; textura fina (molecular) como en el episodio 04", rot="Aparece el rótulo «Simultáneo a la migración»", nota="RETROCESO TEMPORAL declarado: la desmetilación no ocurre después de la colonización, sino durante la migración."),
 11: dict(vis_out="ADN casi sin metilos salvo islas brillantes resistentes.", vis_in="Par de cromosomas homólogos con sellos de impronta materno/paterno.", est="Sem 5,5-7", esc="Molecular → cromosómico", cam="Dolly out del ADN al cromosoma", mod="ADN maestro → cromosomas homólogos", luz="Constante", pal="Sellos magenta (materno) y cian claro (paterno) ⚑ revisar contraste con el cian de señal", mov="Los sellos comienzan a desvanecerse", son="Continuo", rot="Desaparece «asociación ≠ causalidad»", nota="Continuidad estricta."),
 12: dict(vis_out="Cromosomas sin sellos dentro de una CGP; zoom out a una CGP aislada en la línea media.", vis_in="Figura corporal translúcida con la línea media iluminada.", est="Embrión → posnatal (salto clínico)", esc="Cromosómico → celular → cuerpo completo", cam="Dolly out largo continuo", mod="CGP C-1 → figura corporal neutra (nuevo modelo clínico, mismo material translúcido que el embrión)", luz="La clave fría se mantiene; aparece un acento ámbar clínico", pal="Se añade ámbar para patología", mov="La CGP extraviada persiste (no se fragmenta)", son="Continuo; ligero descenso de registro", rot="Aparecen sitios anatómicos clínicos", nota="SALTO TEMPORAL declarado (vida posnatal); la línea media conecta con el episodio 06."),
 13: dict(vis_out="Balanza «teoría germinal / alternativas» sobre la figura corporal.", vis_in="Tabla molecular «semáforo» con CGP, seminoma y carcinoma embrionario.", est="Posnatal", esc="Cuerpo → molecular/tabla", cam="Push in hacia el mediastino que se convierte en la tabla", mod="Figura corporal → CGP C-1, célula de seminoma y de carcinoma embrionario (mismo lenguaje visual)", luz="Constante", pal="Ámbar + durazno", mov="Mínimo", son="Continuo", rot="Desaparece «HIPÓTESIS»", nota="Continuidad estricta."),
 14: dict(vis_out="Cartela de tres columnas SABEMOS · SOSPECHAMOS · NO SABEMOS que se disuelve.", vis_in="Embrión maestro del prólogo, mismo encuadre y luz.", est="Posnatal → CS15-16", esc="Tabla → embrión completo", cam="Fundido encadenado al encuadre exacto del primer plano del episodio 00", mod="Embrión maestro E-M1", luz="Clave del prólogo", pal="Paleta del prólogo", mov="Latido de las CGP del prólogo", son="Continuo; retorno del ambiente del prólogo", rot="Desaparecen todas las tablas", nota="RETORNO declarado al comienzo (estructura circular)."),
}

def md_ep(e, para_maestro=False):
    i = e["ep"]
    L = [f"## {e['titulo']}", "", f"*ID interno: {e['id']} · momento narrativo interno: {e['bloque']} (no se muestra) · {e['palabras']} palabras · ≈ {e['duracion']} con 8BM Voice V1 (119 palabras/min)*", ""]
    if para_maestro:
        return "\n".join(L + [p + "\n" for p in e["narracion"]])
    L += ["### Objetivos de aprendizaje"] + [f"{k+1}. {o}" for k, o in enumerate(e["objetivos"])] + ["", "### Conocimientos previos"] + [f"- {p}" for p in e["previos"]] + ["",
          "### Narración (palabra por palabra)"] + [f"> {p}\n>" for p in e["narracion"]] + ["", "### Terminología y pronunciaciones especiales (no aprobadas)"] + [f"- {t}" for t in e["terminos"]] + ["",
          "### Matriz de evidencia", "| Afirmación | Fuente | Sistema | Estado |", "|---|---|---|---|"] + [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in e["matriz"]] + ["",
          "Sistemas: H = embrión/tejido humano · H-iv = modelo celular humano · M = ratón · O = otras especies (cerdo) · PNH = primate no humano.", "",
          "### Simplificaciones pedagógicas"] + [f"- {s}" for s in e["simplificaciones"]] + ["", "### Bibliografía realmente consultada"] + [f"- {V1.FUENTES.get(f, f)}" for f in e["fuentes"]] + ["",
          "### Escenas y mecanismos (preliminar)", e["escenas"], "", "### Preguntas de autoevaluación"] + [f"{k+1}. {q}" for k, q in enumerate(e["preguntas"])] + [""]
    if i > 0: L += [f"### Entrada (desde el episodio {i-1:02d})", f"Primer estado visual: {T[i-1]['vis_in']}", ""]
    if i < 15: L += [f"### Salida (hacia el episodio {i+1:02d})", f"Último estado visual: {T[i]['vis_out']} — ver MATRIZ_CONTINUIDAD_CAP01.md, transición {i:02d}→{i+1:02d}.", ""]
    return "\n".join(L)

if __name__ == "__main__":
    (AQUI / "episodios").mkdir(exist_ok=True)
    total = sum(e["palabras"] for e in EP)
    for e in EP:
        (AQUI / "episodios" / f"EP{e['ep']:02d}_V2.md").write_text(f"# {e['titulo']}\nGuion V2 · BORRADOR para revisión del director · ⚑ = pendiente\n\n" + md_ep(e), encoding="utf-8")
    s = round(total / WPM * 60)
    M = [f"# {CAP} — Guion documental maestro V2", "", "8bitsMedicine Studios · Asignatura: Embriología médica · Capítulo 01 · 16 episodios (00-15)", "",
         f"Estado: **BORRADOR para revisión del director**. Narración continua: {total} palabras ≈ {s//60}:{s%60:02d} con 8BM Voice V1 (estimado a 119 palabras/min; las pausas entre episodios no se cuentan).", "",
         "Este documento es la lectura continua del documental: solo la narración. Los títulos de episodio aparecen como marcas de corte. Las matrices, fuentes y escenas de cada episodio están en `episodios/EPxx_V2.md`; las transiciones, en `../MATRIZ_CONTINUIDAD_CAP01.md`.", "", "---", ""]
    for e in EP: M += [md_ep(e, True), "---", ""]
    (AQUI / "CAP01_GUION_DOCUMENTAL_MAESTRO_V2.md").write_text("\n".join(M), encoding="utf-8")
    C = ["# Matriz de continuidad · Capítulo 01 · 15 transiciones", "", "Generada desde `guiones_v2/guiones_v2.py`. Estado: propuesta para revisión. Modelos maestros: E-M1 (embrión que envejece de CS10 a CS16), D-7 (disco CS6-7), C-1 (CGP), ADN maestro, figura corporal clínica.", ""]
    for i in range(15):
        t = T[i]; a, b = EP[i], EP[i+1]
        C += [f"## Transición {i:02d} → {i+1:02d}", f"**{a['titulo']}** → **{b['titulo']}**", "",
              "| Campo | Detalle |", "|---|---|",
              f"| Última frase | «{a['narracion'][-1]}» |", f"| Primera frase | «{b['narracion'][0]}» |",
              f"| Último estado visual | {t['vis_out']} |", f"| Primer estado visual | {t['vis_in']} |",
              f"| Estadio del desarrollo | {t['est']} |", f"| Escala anatómica | {t['esc']} |", f"| Cámara (posición y orientación) | {t['cam']} |",
              f"| Identidad de los modelos | {t['mod']} |", f"| Iluminación | {t['luz']} |", f"| Paleta | {t['pal']} |", f"| Movimiento biológico | {t['mov']} |",
              f"| Continuidad sonora | {t['son']} |", f"| Rótulos que permanecen / desaparecen | {t['rot']} |", f"| Nota de continuidad | {t['nota']} |", ""]
    (AQUI.parent / "MATRIZ_CONTINUIDAD_CAP01.md").write_text("\n".join(C), encoding="utf-8")
    (AQUI / "guiones_v2.json").write_text(json.dumps({"episodios": EP, "transiciones": T}, ensure_ascii=False, indent=1), encoding="utf-8")
    for e in EP: print(f"EP{e['ep']:02d}\t{e['palabras']}\t{e['duracion']}\t{e['titulo']}")
    print(f"TOTAL {total} ≈ {s//60}:{s%60:02d}")
