# -*- coding: utf-8 -*-
"""Capítulo 01 · Guion documental V4 (candidata a aprobación definitiva).
Parte de la V3 (que se conserva intacta) y aplica solo los cambios de CAMBIOS_V3_V4.md.
Genera: CAP01_GUION_DOCUMENTAL_MAESTRO_V4.md · episodios/EPxx_V4.md · ../MATRIZ_CONTINUIDAD_CAP01_V4.md · guiones_v4.json
"""
import json, re, copy, pathlib, sys
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "guiones_v3"))
import guiones_v3 as V3  # noqa: E402  (importa a su vez V2 y V1)
V1, V2 = V3.V1, V3.V2

V1.FUENTES.update({
 "An99": "Anderson R, Fässler R, Georges-Labouesse E, Hynes RO, Bader BL, Kreidberg JA, Schaible K, Heasman J, Wylie C. Mouse primordial germ cells lacking β1 integrins enter the germline but fail to migrate normally to the gonads. Development 1999;126(8):1655-1664. doi:10.1242/dev.126.8.1655 (resumen consultado).",
 "Ve20": "Vernet N, et al. Meiosis occurs normally in the fetal ovary of mice lacking all retinoic acid receptors. Sci Adv 2020;6(21):eaaz1139. PMC7244263 (resumen consultado).",
 "Ch20": "Chassot AA, et al. Retinoic acid synthesis by ALDH1A proteins is dispensable for meiosis initiation in the mouse fetal ovary. Sci Adv 2020;6(21):eaaz1261. PMC7244317 (resumen consultado).",
 "LB10": "Le Bouffant R, et al. Meiosis initiation in the human ovary requires intrinsic retinoic acid synthesis. Hum Reprod 2010;25(10):2579-2590. PMID 20670969 (resumen consultado).",
 "Chi11": "Childs AJ, Cowan G, Kinnell HL, Anderson RA, Saunders PTK. Retinoic acid signalling and the control of meiotic entry in the human fetal gonad. PLoS One 2011;6(6):e20249. PMC3108594 (resumen consultado).",
 "Mt12": "Maatouk DM, et al. Germ cells are not required to establish the female pathway in mouse fetal gonads. PLoS One 2012;7(10):e47238 (resumen consultado). ⚑ referencia identificada en búsqueda; datos bibliográficos completos por confirmar antes de la publicación.",
})

N = copy.deepcopy(V3.N)
# ---- Introducciones mínimas de prerrequisitos (primer capítulo del curso) ----
N[2][3] = "Hacia la segunda o tercera semana se especifican las células germinales primordiales. En ese momento el embrión es un disco plano de dos capas, y los libros de texto sitúan su origen en la capa superior, el epiblasto, de la que derivará todo el embrión. Pero en el ser humano este momento no se ha observado directamente: se infiere de modelos celulares y animales."
N[2][4] = "Entre la tercera y la cuarta semana, se reconocen en la pared del saco vitelino, una bolsa unida a la cara ventral del embrión, cerca de la base del alantoides. Durante la cuarta semana, el embrión se pliega sobre sí mismo, y ese plegamiento las incorpora al epitelio del intestino posterior."
N[2][6] = "Al mismo tiempo, y no después, su genoma pierde metilación: en un análisis de embriones humanos, el nivel típico de metilación de su genoma era de alrededor del dieciséis por ciento a las cinco semanas y media, y cercano al cinco por ciento entre la séptima y la novena."
N[3][1] = "En el ratón, el proceso se conoce con detalle. Hacia el sexto día, unas seis células del epiblasto proximal activan el gen Prdm1. Poco después, un grupo de unos cuarenta y cinco precursores se reúne en la base del alantoides, junto a la región posterior de la estría primitiva. La estría primitiva es el surco por el que, durante la gastrulación, las células del epiblasto se desplazan para formar las tres capas del embrión."
# ---- EP06: no deducir ausencia anatómica de una ilustración ----
N[6][3] = V3.N[6][3] + " Junto a la aorta se desarrollan también fibras nerviosas del sistema autónomo; volveremos a ellas."
# ---- EP07: integrina β1 verificada en el artículo original (An99) ----
N[7][2] = "Ya en el mesénquima, la migración se vuelve activa: las células emiten prolongaciones y avanzan con un movimiento ameboide. Se adhieren a la matriz extracelular, la red de proteínas que ocupa el espacio entre las células, y la usan como soporte. Las integrinas son los receptores que conectan la célula con esa matriz. En el ratón, las células germinales sin integrinas beta uno se incorporan a la línea germinal, pero colonizan la gónada con mucha menor eficacia. Otras moléculas de la matriz, como la laminina o la tenascina, se han propuesto como sustratos del desplazamiento."
# ---- EP10: formación somática de la gónada frente a colonización; ácido retinoico ----
N[10][1] = "La gónada no la construyen ellas. La cresta gonadal se forma a partir del epitelio que reviste la cavidad corporal y del tejido que hay bajo él, y en modelos animales se desarrolla aunque falten las células germinales. Pero su llegada importa: estimulan al epitelio vecino, y sin ellas el ovario no forma folículos y degenera. Además, una célula germinal que no queda envuelta por células de soporte degenera."
N[10][3] = "¿Qué decide si una célula germinal entrará en meiosis? En el ratón, las que quedan atrapadas fuera de la gónada entran en meiosis tanto si son XX como si son XY. En el testículo, las células de Sertoli lo impiden: entre otros mecanismos, producen la enzima CYP26B1, que degrada el ácido retinoico. Durante años se pensó que el ácido retinoico era la señal que desencadena la meiosis; sin embargo, ratones sin sus receptores, o sin las enzimas que lo fabrican, inician la meiosis con normalidad. En ovarios fetales humanos en cultivo, el ácido retinoico la estimula, pero no basta por sí solo. Su papel exacto en el ser humano sigue en estudio."
# ---- EP11: estadístico y denominador de Tang 2015 ----
N[11][0] = "Cada célula del cuerpo guarda una memoria química sobre su ADN. Una de sus formas principales es la metilación: la adición de grupos metilo a las citosinas, que contribuye a mantener genes silenciados. En las células de la gónada fetal y en las células madre embrionarias, el nivel típico de metilación de las regiones del genoma supera el setenta y nueve por ciento."
N[11][2] = "En células germinales humanas de embriones de cinco a nueve semanas, la metilación cae de forma espectacular. Si dividimos el genoma en pequeños tramos y tomamos el valor central, la mediana, en células femeninas de cinco semanas y media es del dieciséis por ciento. A las siete semanas desciende al cuatro coma cinco por ciento, y se mantiene así de baja a las nueve, en ambos sexos. Según sus autores, es la ola de desmetilación más completa conocida en el ser humano."
N[12][2] = "En las células germinales humanas, el borrado ocurre temprano. A las cinco semanas y media, de veintidós regiones de control examinadas, solo seis conservaban más del veinte por ciento de metilación. Hacia la séptima semana casi todas se han borrado; las excepciones observadas fueron IGF2R y PEG10. Por tanto, en humanos la mayor parte del borrado ocurre alrededor de la colonización de la cresta gonadal, antes que en el ratón. Incluso en los modelos celulares, a los cuatro o cinco días ya se detecta una pérdida parcial en regiones como H19 y GNAS."
# ---- EP15: cierre documental (preguntas al documento complementario) ----
N[15] = [
 "Volvamos al embrión de cinco semanas y media del comienzo, y recorramos el viaje que lo trajo hasta aquí.",
 "Hacia la segunda o tercera semana, en la región posterior del embrión, un pequeño grupo de células adquiere el destino germinal. Necesita la señal BMP durante una breve ventana de competencia, y en las células humanas el trío formado por SOX17, TFAP2C y BLIMP1 establece su identidad y silencia los programas somáticos.",
 "Se reconocen en la pared del saco vitelino. El plegamiento las lleva al intestino posterior. Atraviesan el mesenterio dorsal, guiadas, según los modelos, por señales químicas, y hacia la quinta semana llegan a las crestas gonadales, donde una gónada en formación las espera.",
 "Mientras viajan, borran casi toda la metilación de su ADN y la memoria de sus improntas. Las que se extravían suelen morir; algunas, quizá, sobreviven en la línea media.",
 "De su origen exacto en el embrión humano, de las señales que las guían y del destino de las que se pierden, aún sabemos poco. Esas preguntas siguen abiertas.",
 "Pero algo sí sabemos. Cada uno de nosotros procede de dos de estas células: una viajó dentro del embrión que llegaría a ser nuestra madre; la otra, dentro del que llegaría a ser nuestro padre. Las dos cruzaron un cuerpo diminuto, olvidaron casi toda su historia química y llegaron a tiempo.",
 "Antes de tener rostro, antes de tener sexo, el embrión ya ha apartado a quienes lo continuarán. Este fue el viaje de las células germinales primordiales: el comienzo de la siguiente generación."]

# ---- Ajustes de duración (≤ 3:00 con pausas y cierre): recortes sin pérdida de contenido nuclear ----
N[2][0] = "Fechar el desarrollo humano exige elegir un reloj. Los embriólogos cuentan desde la fecundación; la obstetricia, desde la última menstruación, unas dos semanas antes. Aquí usaremos siempre semanas después de la fecundación, aunque algunos libros las llamen «semanas de gestación»."
N[2][1] = "Existe además un tercer sistema: los estadios de Carnegie, que clasifican al embrión por su forma, no por su edad ni por su tamaño. Por eso, toda equivalencia entre estadio, días y longitud es solo aproximada."
N[2][5] = "Entre la cuarta y la sexta semana, abandonan el intestino, atraviesan el mesenterio dorsal y alcanzan las crestas gonadales. A las cuatro semanas y media ya se observan en el mesenterio; a las cinco y media, en la región gonadal."
N[3][5] = "Para estudiar lo que no podemos observar, se usan células madre humanas que, con las señales adecuadas, generan células semejantes a las germinales. Son un modelo poderoso, pero no reproducen todo el desarrollo."
N[3][4] = "¿Y en el ser humano? En muchos países, la ley o las directrices éticas limitan el cultivo de embriones humanos a catorce días, y los embriones de la tercera semana son extraordinariamente escasos. En un único embrión humano en gastrulación, las células con firma germinal aparecen asociadas a la región de la estría primitiva."
N[10][3] = "¿Qué decide si una célula germinal entrará en meiosis? En el ratón, las que quedan fuera de la gónada entran en meiosis, sean XX o XY. En el testículo, las células de Sertoli lo impiden; entre otros mecanismos, su enzima CYP26B1 degrada el ácido retinoico. Durante años se pensó que esta molécula desencadenaba la meiosis, pero ratones sin sus receptores, o sin las enzimas que la fabrican, la inician con normalidad. En ovarios fetales humanos en cultivo, el ácido retinoico la estimula, pero no basta por sí solo. Su papel exacto sigue en estudio."
N[11][5] = "Pero el borrado no es total. Más de cien mil regiones resisten, la mayoría ricas en secuencias repetidas, quizá para impedir que estos elementos se movilicen. Que algunas transmitan información entre generaciones es, por ahora, una hipótesis."
N[12][2] = "En las células germinales humanas, el borrado ocurre temprano. A las cinco semanas y media, de veintidós regiones de control examinadas, solo seis conservaban más del veinte por ciento de metilación. Hacia la séptima semana casi todas se han borrado; las excepciones observadas fueron IGF2R y PEG10. En humanos, por tanto, la mayor parte del borrado ocurre alrededor de la colonización de la gónada, antes que en el ratón."

N[2][6] = "Al mismo tiempo, y no después, su genoma pierde metilación: en embriones humanos, su nivel típico baja de alrededor del dieciséis por ciento a las cinco semanas y media a cerca del cinco por ciento entre la séptima y la novena."
N[2][7] = "A partir del tercer mes, algunas células germinales femeninas entran en meiosis; las masculinas permanecen en reposo durante el resto de la vida fetal."
N[11][2] = N[11][2].replace("Si dividimos el genoma en pequeños tramos y tomamos el valor central, la mediana, en células femeninas", "Tomando la mediana de pequeños tramos del genoma, en células femeninas").replace("cae de forma espectacular", "cae de forma drástica")
N[3][1] = N[3][1].replace("Poco después, un grupo", "Después, un grupo").replace("se desplazan para formar", "forman")

N[2][8] = "Este calendario será nuestro mapa. Pero su primera fecha es la más incierta: dónde y cuándo nace una célula germinal humana."
N[11][2] = N[11][2].replace(" Según sus autores, es", " Para sus autores, es")
N[11][6] = "Esta evidencia procede de pocos embriones. Y entre las memorias que se borran, una exige un tratamiento especial: la impronta genómica."

PREGUNTAS15 = [
 ("¿Qué factor de transcripción es indispensable para la especificación germinal en los modelos humanos, pero no participa en la del ratón?", "SOX17."),
 ("Ordena estas estaciones: mesenterio dorsal, pared del saco vitelino, cresta gonadal e intestino posterior.", "Saco vitelino, intestino posterior, mesenterio dorsal y cresta gonadal."),
 ("¿Por qué la desmetilación del genoma germinal tarda unas cuatro semanas en humanos y solo días en el ratón?", "Según la interpretación de sus autores, porque las células humanas se dividen más lentamente y la metilación se diluye con cada división."),
 ("Un recién nacido presenta un teratoma sacrococcígeo. ¿Se relaciona con la neoplasia de células germinales in situ?", "No. Es un tumor de tipo I, prepuberal, no relacionado con GCNIS."),
 ("Una célula expresa OCT4 y NANOG. ¿Es necesariamente pluripotente?", "No. La pluripotencia se demuestra con pruebas funcionales, no solo con marcadores."),
 ("¿Pueden formarse las crestas gonadales sin células germinales?", "Sí, en modelos animales la gónada somática se forma; pero sin células germinales el ovario no forma folículos y degenera."),
 ("¿Es el ácido retinoico imprescindible para iniciar la meiosis en el ovario fetal del ratón?", "No: ratones sin receptores de ácido retinoico o sin las enzimas que lo sintetizan inician la meiosis. En humanos su papel se estudia en cultivos."),
]

EXTRA = {
 2: [("Epiblasto: capa superior del disco bilaminar, origen de todo el embrión; saco vitelino ventral; plegamiento en la 4.ª semana", "La caps. 4 y 6 (definición mínima; desarrollo completo en capítulos posteriores)", "—", "Introducción de prerrequisito")],
 3: [("Estría primitiva y gastrulación (definición mínima)", "La cap. 5", "—", "Introducción de prerrequisito")],
 6: [("Fibras nerviosas autónomas cerca de la aorta: la ausencia en las figuras de los libros no demuestra su ausencia anatómica; Ma describe CGP junto a fibras nerviosas desde la 6.ª semana", "Ma; La fig. 16-19 (no las representa)", "H", "Se menciona sin atribuirles función (ver EP08)")],
 7: [("Las CGP β1-nulas entran en la línea germinal pero colonizan mal la gónada (quimeras); α3, α6 y αV no son imprescindibles", "An99 (artículo original)", "M", "Confirmada: β1. La «β2» de Larsen no se sostiene en el artículo original"),],
 10: [("La cresta gonadal se forma desde el epitelio celómico y el mesénquima; en ratones sin células germinales se forman la gónada bipotencial y los cordones testiculares; el ovario sin células germinales no forma folículos y degenera", "Mt12 y revisiones; Lar cap. 16", "M", "Matiza el «efecto inductor» de La p. 270"),
      ("Ratones sin los tres RAR o sin ALDH1A1-3 inician la meiosis ovárica (STRA8 expresado)", "Ve20, Ch20", "M", "Revisa el modelo del ácido retinoico como desencadenante"),
      ("En ovario fetal humano en cultivo, el AR aumenta la meiosis y el citral la bloquea; CYP26B1 sin cambios relevantes; AR no basta para inducir meiosis en testículo fetal humano", "LB10, Chi11", "H (cultivo de órgano)", "Papel parcial, no exclusivo")],
 11: [("16 % (♀, 5,5 sem) y 4,5 % (7 sem; bajo a las 9 sem, ambos sexos) son medianas de la metilación CpG por tramos de 1 kb (≥5 CpG; ≥20 % cubiertos a ≥5×); >79 % en soma gonadal femenina de 7 sem y en H9 ESC; ~5 % es el mínimo de la figura esquemática 7I", "Ta (Resultados; leyendas fig. 4A y 7I)", "H", "⚑ resuelto: mediana por tramos, no % de sitios CpG")],
}

def palabras(t): return len(re.findall(r"[\wáéíóúüñÁÉÍÓÚÜÑ]+", t))
def frases(t): return max(1, len(re.findall(r"[.?!:;](\s|$)", t)))
# Duración: habla a 119 palabras/min (ritmo medido de 8BM Voice V1) + pausas naturales del manifiesto
# (0,38 s entre frases; 0,85 s entre párrafos) + rótulo de título (3 s) + cola de transición (2 s).
# EP15 añade el cierre: 6 s de plano final en silencio y 20 s de fundido y créditos (documental).
P_FRASE, P_PARR, TITULO, COLA = 0.38, 0.85, 3.0, 2.0
def tiempos(i, narr):
    w = sum(palabras(p) for p in narr); habla = w / V2.WPM * 60
    nf = sum(frases(p) for p in narr); pausas = (nf - len(narr)) * P_FRASE + (len(narr) - 1) * P_PARR
    cierre = TITULO + (26.0 if i == 15 else COLA)
    return w, habla, pausas, cierre, habla + pausas + cierre
def mmss(s): s = round(s); return f"{s//60}:{s%60:02d}"

EP = []
for e3 in V3.EP:
    e = copy.deepcopy(e3); i = e["ep"]
    e["narracion"] = N[i]
    e["matriz"] = e["matriz"] + EXTRA.get(i, [])
    if i == 7: e["matriz"] = [r for r in e["matriz"] if "«integrina β2»" not in r[0]]
    if i == 11: e["matriz"] = [r for r in e["matriz"] if not r[0].startswith("Denominador")]
    for f in ("An99", "Ve20", "Ch20", "LB10", "Chi11", "Mt12"):
        if any(re.search(r"\b%s\b" % f, str(r[1])) for r in EXTRA.get(i, [])) and f not in e["fuentes"]:
            e["fuentes"].append(f)
    w, h, p, c, t = tiempos(i, N[i])
    e.update(palabras=w, duracion=mmss(h), t_habla=round(h, 1), t_pausas=round(p, 1), t_cierre=c, t_total=round(t, 1), duracion_total=mmss(t))
    EP.append(e)
EP[10]["terminos"] += ["CYP26B1 (/ci-ip veintiséis be uno/ ⚑)"]
EP[2]["terminos"] += ["epiblasto", "saco vitelino", "plegamiento"]
EP[3]["terminos"] += ["estría primitiva", "gastrulación"]
EP[7]["matriz"] = [r for r in EP[7]["matriz"] if "Integrina β1" != r[0]]
EP[6]["matriz"] = [(a, b, c, d.replace("las cadenas simpáticas no figuran en estas figuras (⚑ se retiran de la narración)", "que las cadenas simpáticas no figuren en estas figuras no demuestra su ausencia (V4: ver fila de fibras autónomas)")) for a, b, c, d in EP[6]["matriz"]]
EP[11]["simplificaciones"] = [s for s in EP[11]["simplificaciones"] if "ochenta" not in s] + ["«Supera el setenta y nueve por ciento» = «>79 %» (Ta), valor del texto; «nivel típico» = mediana de tramos de 1 kb."]
EP[15]["preguntas"] = ["Trasladadas al documento complementario BANCO_PREGUNTAS_CAP01_V4.md (no se narran)."]
EP[15]["escenas"] = ("Un único recorrido continuo de cámara por el embrión maestro, que retrocede de la semana 5,5 a la 3 y avanza de nuevo siguiendo la ruta (planos maestros de los episodios 03, 06, 08 y 10, reencuadrados). "
  "Párrafo de incógnitas: las zonas inciertas (origen, guía, células extraviadas) se muestran difusas, según la regla de certeza. "
  "Frase final sobre el embrión del prólogo, misma cámara y luz que el primer plano del episodio 00; 6 s de plano en silencio con la música resolviéndose. "
  "Documental: fundido a negro y créditos (~20 s). Shorts: cierre corporativo 8BM de 1,8 s. Sin preguntas en pantalla.")
EP[15]["objetivos"] = [o for o in EP[15]["objetivos"] if "pregunt" not in o.lower()] or EP[15]["objetivos"]

T = copy.deepcopy(V3.T)
T[14]["nota"] = T[14].get("nota", "") + " V4: el episodio 15 ya no incluye preguntas; la transición conduce a una síntesis continua."
T[9]["vis_in"] = "Cresta gonadal a escala tisular: el epitelio celómico ya engrosado (formación somática, previa e independiente) recibe a las CGP; tras su llegada, el epitelio prolifera y las envuelve."
T[5]["vis_out"] = T[5]["vis_out"] if "vis_out" in T[5] else ""

def md_ep(e, maestro=False):
    i = e["ep"]
    cab = f"*ID interno: {e['id']} · {e['palabras']} palabras · habla ≈ {e['duracion']} · con pausas y cierre ≈ {e['duracion_total']} (8BM Voice V1)*"
    L = [f"## {e['titulo']}", "", cab, ""]
    if maestro: return "\n".join(L + [p + "\n" for p in e["narracion"]])
    L += ["### Objetivos de aprendizaje"] + [f"{k+1}. {o}" for k, o in enumerate(e["objetivos"])] + ["", "### Conocimientos previos"] + [f"- {p}" for p in e["previos"]] + ["",
          "### Narración (palabra por palabra)"] + [f"> {p}\n>" for p in e["narracion"]] + ["", "### Terminología y pronunciaciones especiales (ver muestra de pronunciación V4)"] + [f"- {t}" for t in e["terminos"]] + ["",
          "### Matriz de evidencia", "| Afirmación | Fuente | Sistema | Estado |", "|---|---|---|---|"] + [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in e["matriz"]] + ["",
          "Sistemas: H = embrión/tejido humano · H-iv = modelo celular humano · M = ratón · O = otras especies · PNH = primate no humano. La = Langman 15.ª (página impresa) · Lar = Larsen 6.ª (capítulo/sección).", "",
          "### Simplificaciones pedagógicas"] + [f"- {s}" for s in e["simplificaciones"]] + ["", "### Bibliografía realmente consultada"] + [f"- {V1.FUENTES.get(f, f)}" for f in e["fuentes"]] + ["",
          "### Escenas y mecanismos (preliminar)", e["escenas"], "", "### Preguntas de autoevaluación (documento complementario; no se narran)"] + [f"{k+1}. {q}" for k, q in enumerate(e["preguntas"])] + ["",
          "### Duración estimada", f"Habla {mmss(e['t_habla'])} + pausas naturales {e['t_pausas']} s + rótulo y cierre {e['t_cierre']} s = **{e['duracion_total']}**", ""]
    if i < 15: L += [f"### Salida (hacia el episodio {i+1:02d})", f"Último estado visual: {T[i]['vis_out']} — ver MATRIZ_CONTINUIDAD_CAP01_V4.md.", ""]
    return "\n".join(L)

if __name__ == "__main__":
    (AQUI / "episodios").mkdir(exist_ok=True)
    tw = sum(e["palabras"] for e in EP); tt = sum(e["t_total"] for e in EP)
    for e in EP:
        (AQUI / "episodios" / f"EP{e['ep']:02d}_V4.md").write_text(f"# {e['titulo']}\nGuion V4 · CANDIDATA a aprobación definitiva · ⚑ = pendiente\n\n" + md_ep(e), encoding="utf-8")
    M = [f"# {V2.CAP} — Guion documental maestro V4", "", "8bitsMedicine Studios · Embriología médica · Capítulo 01 · 16 episodios (00-15)", "",
         f"Estado: **CANDIDATA a aprobación definitiva**. Narración: {tw} palabras · duración estimada con pausas, rótulos y cierre ≈ {mmss(tt)} (documental completo).", "",
         "Solo narración; matrices y fuentes en `episodios/EPxx_V4.md`; transiciones en `../MATRIZ_CONTINUIDAD_CAP01_V4.md`.", "", "---", ""]
    for e in EP: M += [md_ep(e, True), "---", ""]
    (AQUI / "CAP01_GUION_DOCUMENTAL_MAESTRO_V4.md").write_text("\n".join(M), encoding="utf-8")
    C = ["# Matriz de continuidad · Capítulo 01 · V4 (definitiva propuesta) · 15 transiciones", "", "Hereda la V3 (que se conserva). Cambios V4: frases de entrada y salida actualizadas; transición 09→10 con la formación somática de la cresta antes de la llegada de las CGP; transición 14→15 hacia una síntesis sin preguntas. Regla de **correspondencia de certeza** en todas las transiciones.", ""]
    for i in range(15):
        t = T[i]; a, b = EP[i], EP[i+1]
        C += [f"## Transición {i:02d} → {i+1:02d}", f"**{a['titulo']}** → **{b['titulo']}**", "", "| Campo | Detalle |", "|---|---|",
              f"| Última frase | «{a['narracion'][-1]}» |", f"| Primera frase | «{b['narracion'][0]}» |", f"| Último estado visual | {t['vis_out']} |", f"| Primer estado visual | {t['vis_in']} |",
              f"| Estadio del desarrollo | {t['est']} |", f"| Escala anatómica | {t['esc']} |", f"| Cámara | {t['cam']} |", f"| Identidad de los modelos | {t['mod']} |",
              f"| Iluminación | {t['luz']} |", f"| Paleta | {t['pal']} |", f"| Movimiento biológico | {t['mov']} |", f"| Continuidad sonora | {t['son']} |",
              f"| Rótulos | {t['rot']} |", f"| Correspondencia de certeza | {t['certeza']} |", f"| Nota | {t['nota']} |", ""]
    (AQUI.parent / "MATRIZ_CONTINUIDAD_CAP01_V4.md").write_text("\n".join(C), encoding="utf-8")
    B = ["# Banco de preguntas · Capítulo 01 · V4 (documento complementario)", "", "Las preguntas ya no se narran en el episodio 15. Este documento complementa al banco V2 (`BANCO_PREGUNTAS_CAP01.md`, 36 preguntas), que se conserva.", "", "## Preguntas de cierre (antes narradas en el episodio 15; 6 y 7 nuevas en V4)", ""]
    for k, (q, r) in enumerate(PREGUNTAS15): B += [f"{k+1}. **{q}**", f"   - Respuesta: {r}", ""]
    B += ["## Preguntas por episodio", ""]
    for e in EP[:15]: B += [f"### {e['titulo']}"] + [f"- {q}" for q in e["preguntas"]] + [""]
    (AQUI.parent / "BANCO_PREGUNTAS_CAP01_V4.md").write_text("\n".join(B), encoding="utf-8")
    (AQUI / "guiones_v4.json").write_text(json.dumps({"episodios": EP, "transiciones": T, "preguntas_cierre": PREGUNTAS15}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("EP\tpal\thabla\tpausas\tcierre\ttotal")
    for e in EP: print(f"EP{e['ep']:02d}\t{e['palabras']}\t{e['duracion']}\t{e['t_pausas']}\t{e['t_cierre']}\t{e['duracion_total']}")
    print(f"TOTAL {tw} palabras ≈ {mmss(tt)}")
