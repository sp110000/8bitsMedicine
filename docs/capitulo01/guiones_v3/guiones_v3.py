# -*- coding: utf-8 -*-
"""Capítulo 01 · Guion documental V3 (tras la auditoría bibliográfica con Langman 15.ª y Larsen 6.ª).
Parte de la V2 (que se conserva intacta) y aplica solo los cambios documentados en CAMBIOS_V2_V3.md.
Genera: CAP01_GUION_DOCUMENTAL_MAESTRO_V3.md · episodios/EPxx_V3.md · ../MATRIZ_CONTINUIDAD_CAP01_V3.md · guiones_v3.json
"""
import json, re, copy, pathlib, sys
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "guiones_v2"))
sys.path.insert(0, str(AQUI.parent / "guiones"))
import guiones_v2 as V2  # noqa: E402
import guiones_v1 as V1  # noqa: E402

V1.FUENTES.update({
 "La": "Sadler TW. Langman. Embriología médica. 15.ª ed. en español (trad. G. Enríquez Cotera). L'Hospitalet de Llobregat: Wolters Kluwer; © 2023. ISBN 978-84-19284-86-0 (original: Langman's Medical Embryology, 15th ed., Wolters Kluwer, © 2023, ISBN 978-1-9751-1996-0). Leído por OCR; páginas impresas citadas.",
 "Lar": "Schoenwolf GC, Bleyl SB, Brauer PR, Francis-West PH. Larsen's Human Embryology. 6th ed. Philadelphia: Elsevier; © 2021. ISBN 978-0-323-69604-3. Edición electrónica sin paginación impresa: se cita capítulo/sección/figura.",
})

N = copy.deepcopy(V2.N)
# ---- EP00: morfología a las 5,5 semanas (Langman cuadro 6-4; Langman p. 270) ----
N[0][0] = "Cinco semanas y media después de la fecundación. El embrión mide alrededor de un centímetro. Sus brazos son pequeñas paletas, y sus gónadas todavía no muestran si serán ovarios o testículos."
# ---- EP02: terminología, especificación según los libros, meiosis, denominador de metilación ----
N[2][0] = "Fechar el desarrollo humano exige elegir un reloj. Los embriólogos cuentan el tiempo desde la fecundación; la obstetricia, desde el primer día de la última menstruación. La diferencia es de unas dos semanas. En este documental usaremos siempre semanas después de la fecundación. Atención: algunos libros llaman «semanas de gestación» a esas mismas semanas posfecundación."
N[2][3] = "Hacia la segunda o tercera semana se especifican las células germinales primordiales. Los libros de texto las sitúan en el epiblasto; pero en el ser humano este momento no se ha observado directamente: se infiere de modelos celulares y animales."
N[2][6] = "Al mismo tiempo, y no después, su genoma pierde metilación: alrededor del dieciséis por ciento de sus sitios CpG siguen metilados en células femeninas de cinco semanas y media, y cerca del cinco por ciento entre la séptima y la novena semana."
N[2][7] = "A partir del tercer mes, algunas células germinales femeninas comienzan a entrar en meiosis. Las masculinas, en cambio, detienen sus divisiones y permanecen en reposo durante el resto de la vida fetal."
# ---- EP03: formulación de la regla de los 14 días; posición de los libros ----
N[3][4] = "¿Y en el ser humano? En muchos países, la ley o las directrices éticas limitan el cultivo de embriones humanos a catorce días, justo cuando ocurre la especificación, y los embriones de la tercera semana son extraordinariamente escasos. En el análisis de un único embrión humano en gastrulación, en el estadio siete de Carnegie, las células con firma germinal aparecen asociadas a la región de la estría primitiva."
N[3][6] = "Con estos datos coexisten tres hipótesis: un origen en el epiblasto posterior, que es el que recogen los libros de texto; un origen en el amnios; o un progenitor compartido en la frontera entre ambos. La evidencia actual apunta a la región posterior del embrión, probablemente cerca de esa frontera, pero la cuestión sigue abierta."
# ---- EP04: inducción frente a plasma germinal (Larsen cap. 1) ----
N[4][0] = "Esa señal es la proteína morfogenética ósea, conocida como BMP. En moscas, gusanos o ranas, la línea germinal se hereda a través de un citoplasma especial del óvulo. En los mamíferos, en cambio, se induce: la célula necesita recibir señales desde fuera."
# ---- EP06: altura torácica, epitelio celómico (Larsen cap. 16; Langman fig. 16-19) ----
N[6][3] = "Ahora hagamos un corte transversal del tronco. En el centro, el tubo intestinal. Por encima, el mesenterio dorsal, una lámina que suspende el intestino de la pared posterior del cuerpo. Más arriba, en la línea media, la aorta dorsal. Lateralmente se sitúan los mesonefros, y en su cara medial, bajo el epitelio que reviste la cavidad corporal, se engrosan las crestas gonadales, aproximadamente a la altura del décimo segmento torácico."
# ---- EP07: movimiento ameboide; otras moléculas de adhesión ----
N[7][2] = "Ya en el mesénquima, la migración se vuelve activa: las células emiten prolongaciones y avanzan con un movimiento ameboide. Se adhieren a la matriz extracelular, la red de proteínas que ocupa el espacio entre las células, y la usan como soporte. Las integrinas son los receptores que conectan la célula con esa matriz. En el ratón, sin la integrina beta uno las células germinales se especifican, pero su migración hacia las crestas queda gravemente obstaculizada. Otras moléculas, como la fibronectina, la laminina o la tenascina, se han propuesto como sustratos del desplazamiento."
# ---- EP08: pez cebra; atracción desde la gónada (Larsen cap. 1) ----
N[8][1] = "El eje mejor estudiado es el de la quimiocina CXCL12 y su receptor CXCR4. En el ratón, CXCL12 se expresa en los tejidos dorsales y en el mesonefros, y las células germinales expresan CXCR4. Cuando se añade CXCL12 de manera uniforme a cortes de intestino en cultivo, las células salen del intestino, pero quedan dispersas en la línea media: pierden la dirección. En ratones y peces cebra sin el ligando o sin el receptor, la migración hacia la gónada se altera."
# ---- EP10: papel inductor, consolidación (no irreversibilidad absoluta), decisión de la meiosis, cronología ----
N[10] = [
 "Hacia la quinta semana, las células germinales alcanzan la región de las gónadas primitivas, y durante la sexta invaden las crestas gonadales.",
 "Su llegada no es pasiva. Las células germinales estimulan al epitelio vecino para que prolifere y forme las células de soporte que las rodearán. Si no llegan, las gónadas no se desarrollan o quedan rudimentarias. Y, a la inversa, una célula germinal que no queda envuelta por células de soporte degenera.",
 "Dentro de la gónada activan genes germinales tardíos, y su destino como precursoras de gametos se consolida. Aun así, hasta la séptima semana la gónada no muestra si será ovario o testículo.",
 "¿Qué decide si una célula germinal entrará en meiosis? En el ratón, las que quedan atrapadas fuera de la gónada, por ejemplo en la glándula suprarrenal, entran en meiosis tanto si son XX como si son XY. Lo que lo impide es el testículo: las células de Sertoli envuelven a las células germinales, degradan el ácido retinoico que favorece la meiosis y detienen sus divisiones. En humanos se han encontrado células germinales masculinas en la suprarrenal con un patrón femenino, aunque no se ha demostrado que entren en meiosis.",
 "En el ovario humano, a partir del tercer mes, algunas ovogonias inician la meiosis, y hacia el quinto mes el número de células germinales alcanza su máximo. En el testículo permanecen en reposo durante el resto de la vida fetal.",
 "La meiosis, la formación de los gametos y la determinación del sexo se estudian en los capítulos siguientes.",
 "Pero estas células no llegan a la gónada iguales a como partieron. Mientras migraban y se dividían, se estaba produciendo otra transformación, invisible al microscopio. Para verla, debemos volver unas semanas atrás y descender hasta su ADN."]
# ---- EP11: denominador y atribución ----
N[11][0] = "Cada célula del cuerpo guarda una memoria química sobre su ADN. Una de sus formas principales es la metilación: la adición de grupos metilo a las citosinas, que contribuye a mantener genes silenciados. En las células somáticas y en las células madre embrionarias, alrededor del ochenta por ciento de los sitios CpG analizados está metilado."
N[11][2] = "En células germinales humanas de embriones de cuatro a nueve semanas, la metilación cae de forma espectacular. En células femeninas de cinco semanas y media, la mediana es del dieciséis por ciento. A las siete semanas desciende al cuatro coma cinco por ciento, y entre la séptima y la novena se mantiene cerca del cinco por ciento. Según sus autores, es la ola de desmetilación más completa conocida en el ser humano."
# ---- EP12: enfermedades de impronta verificadas en ambos libros ----
N[12][4] = "La impronta explica por qué algunas enfermedades dependen del progenitor que transmite la alteración. Una misma pequeña deleción del cromosoma quince produce el síndrome de Prader-Willi si afecta a la copia paterna, y el síndrome de Angelman si afecta a la materna. Las alteraciones de la región 11p15 causan el síndrome de Beckwith-Wiedemann, con sobrecrecimiento."
# ---- EP13: teratoma sacrococcígeo (datos y discrepancia de origen entre los libros) ----
N[13][1] = "Estos tumores extragonadales no aparecen al azar: se concentran en la línea media del cuerpo, el mismo eje que recorren las células germinales durante su viaje. En niños predominan en la región sacrococcígea y en el cráneo; en adultos, en el mediastino, el retroperitoneo y el cráneo."
N[13][2] = "Para entenderlos, la patología distingue tipos según la edad y el origen. Los tumores de tipo uno aparecen en recién nacidos y niños pequeños: son los teratomas y los tumores del saco vitelino prepuberales. Aquí se incluye el teratoma sacrococcígeo, el tumor más frecuente del recién nacido, que aparece en uno de cada varias decenas de miles de nacimientos y es más común en niñas. Los de tipo dos aparecen desde la adolescencia; incluyen seminomas, carcinomas embrionarios y otros, y en el testículo derivan de una lesión precursora llamada neoplasia de células germinales in situ, o GCNIS. Los tumores germinales mediastínicos de adolescentes y adultos se clasifican en este segundo tipo."
N[13][3] = "La explicación más aceptada para su localización en la línea media es la teoría de la célula germinal: células germinales primordiales que no alcanzaron la gónada, no fueron eliminadas y quedaron detenidas en su maduración. Pero incluso los libros de texto discrepan: para el teratoma sacrococcígeo, uno propone su origen en células germinales extraviadas, y otro, en restos de la estría primitiva."
N[13][4] = "Existen además otras alternativas: células madre embrionarias desplazadas durante la gastrulación, células madre neurales o, para los tumores intracraneales, poblaciones residentes en la hipófisis. Y hay una objeción importante: no se han demostrado células germinales primordiales en el cerebro fetal humano."

EXTRA = {
 0: [("Embrión de 36-42 días: 9-14 mm, radios digitales en las placas de las manos; de 31-35 días: miembros superiores en forma de paleta", "La, cuadro 6-4, p. 96", "H", "Confirmada"),
     ("Gónada sin rasgos morfológicos de sexo hasta la 7.ª semana", "La, p. 270; Lar cap. 16 (fase bipotencial hasta el final de la 6.ª semana)", "H", "Confirmada")],
 2: [("Las CGP se forman en el epiblasto durante la 2.ª semana, cruzan la estría y migran a la pared del saco vitelino; en la 4.ª semana migran hacia la gónada, a la que llegan al final de la 5.ª", "La, p. 14 (fig. 2-1) y p. 33", "—", "Confirmada (libro); origen humano directo no observado (CV23)"),
     ("Larsen usa «weeks of gestation» para semanas posfecundación (fin del periodo embrionario = «end of the eighth week of gestation, i.e., second month after fertilization»)", "Lar, Introducción", "—", "Advertencia terminológica"),
     ("Algunas ovogonias forman ovocitos primarios al tercer mes; máximo de ~7 millones de células germinales al 5.º mes", "La, pp. 26-27 (figs. 2-16, 2-17)", "H", "Confirmada"),
     ("Gonocitos masculinos latentes desde la 6.ª semana", "Lar cap. 1; La p. 34 (inactivas hasta la pubertad)", "H", "Confirmada")],
 3: [("El origen humano exacto (momento y lugar) es desconocido; en el ratón, desde el epiblasto a través de la parte caudal de la estría; en algunos monos, en el amnios", "Lar cap. 1 («In the Research Lab: Origin of PGCs»)", "M, PNH", "Confirmada"),
     ("Langman presenta el origen epiblástico como hecho", "La, p. 14", "—", "Imprecisión del libro respecto a la evidencia humana")],
 4: [("En mosca, gusano y rana, la línea germinal depende del plasma germinal materno; en el ratón, y probablemente en humanos, es inducida (Wnt3, Bmp4 desde el trofoblasto)", "Lar cap. 1 («Molecular Regulation of PGC Development»)", "M; O", "Confirmada")],
 5: [("Larsen sitúa a SOX17 «downstream of Blimp1 signaling»", "Lar cap. 1", "H-iv (cita un estudio con iPSC)", "Contradictoria con Ir/Ko21 (SOX17 por encima de BLIMP1); se mantiene la V2")],
 6: [("Las CGP migran por el mesenterio dorsal del intestino posterior durante la 4.ª semana", "La, p. 270, fig. 16-18 B", "H", "Confirmada"),
     ("Se detienen a ambos lados de la línea media, bajo el epitelio celómico, medial a cada mesonefros, a la altura de ~T10", "Lar cap. 1 y cap. 16 (fig. 16.1); La fig. 16-19 (aorta, cresta, mesonefros a las 6 sem)", "H", "Confirmada; las cadenas simpáticas no figuran en estas figuras (⚑ se retiran de la narración)")],
 7: [("Migración ameboide con pseudópodos", "La, p. 270; Lar fig. 1.1C", "H", "Confirmada"),
     ("Sustratos: tenascina C, «integrina β2» y laminina", "Lar cap. 1", "M (implícito)", "Discrepancia con Ro (integrina β1); se narra β1 (Ro) y se citan laminina/tenascina sin precisar la integrina del libro")],
 8: [("CXCL12/CXCR4 como señales atrayentes; migración alterada en ratón y pez cebra sin ligando o receptor; SDF1 también es factor de supervivencia", "Lar cap. 1", "M, O", "Confirmada")],
 9: [("La señalización c-kit/steel suprime la apoptosis durante la migración; las CGP extraviadas suelen degenerar, aunque no siempre", "Lar cap. 1", "M", "Confirmada")],
 10: [("Las CGP llegan a las gónadas primitivas al inicio de la 5.ª semana e invaden las crestas en la 6.ª; si no llegan, las gónadas no se desarrollan o son rudimentarias (efecto inductor)", "La, pp. 270-271 (fig. 16-21)", "H", "Confirmada"),
      ("Las CGP inducen al epitelio celómico a formar células de soporte; sin investidura, degeneran", "Lar cap. 1 y cap. 16", "H/M", "Confirmada"),
      ("En el ratón, las CGP fuera de la gónada o XY en ambiente XX entran en meiosis; las células de Sertoli (Cyp26b1) protegen del ácido retinoico mesonéfrico; mecanismo del arresto mitótico desconocido", "Lar cap. 1 y cap. 16 («Sertoli Cells Are Main Organizers of Testes»)", "M", "Confirmada (modelo); sustituye a «el entorno decide»"),
      ("Ovocitos primarios desde el 3.er mes; máximo al 5.º mes", "La, pp. 26-27", "H", "Confirmada")],
 11: [("Inactivación del X: el X inactivo se reactiva en las ovogonias al inicio de la vida fetal", "Lar cap. 2", "H", "Confirmada"),
      ("Denominador de las cifras de metilación: % de CpG metilados (WGBS) por muestra", "Ta", "H", "⚑ Verificar mediana frente a media en el texto original")],
 12: [("Impronta: expresión monoalélica según el origen parental; ~40-60 genes (Langman) / ~80 (Larsen); patrones establecidos en la gametogénesis; borrado en las CGP", "La, p. 5; Lar cap. 2 (fig. 2.9)", "—", "Confirmada (las cifras difieren entre libros)"),
      ("Deleción 15q11-q13: Prader-Willi (paterna) / Angelman (materna)", "La, p. 24 (figs. 2-13, 2-14); Lar cap. 2", "H", "Confirmada"),
      ("11p15 y síndrome de Beckwith-Wiedemann; mola completa biparental recurrente (NLRP7)", "Lar cap. 2", "H", "Confirmada")],
 13: [("Teratoma sacrococcígeo: tumor más frecuente del neonato; 1/37 000 (Langman) o 1/20 000-70 000 (Larsen); más frecuente en mujeres (4:1, Larsen)", "La, p. 67; Lar cap. 1", "H", "Confirmada; cifras distintas entre libros"),
      ("Origen del teratoma sacrococcígeo: restos de la estría primitiva (Langman, fig. 5-9) frente a CGP (Larsen)", "La, pp. 14, 67-68; Lar cap. 1", "—", "Discrepancia entre libros: hipótesis"),
      ("Langman: teratomas «de origen incierto»; CGP o células epiblásticas", "La, p. 14 (fig. 2-2)", "—", "Confirma el enfoque de hipótesis de la V2")],
}
QUITAR_MATRIZ = {13: ["~3 % de los tumores germinales; casi la mitad de los extragonadales en el SNC", "Vía por la cadena simpática"]}

def palabras(t): return len(re.findall(r"[\wáéíóúüñÁÉÍÓÚÜÑ]+", t))
def dur(n): s = round(n / V2.WPM * 60); return f"{s//60}:{s%60:02d}"

EP = []
for e2 in V2.EP:
    e = copy.deepcopy(e2); i = e["ep"]
    e["narracion"] = N[i]
    e["matriz"] = [r for r in e["matriz"] if r[0] not in QUITAR_MATRIZ.get(i, [])] + EXTRA.get(i, [])
    for f in ("La", "Lar"):
        if any(re.search(r"\b%s\b" % f, str(r[1])) for r in EXTRA.get(i, [])) and f not in e["fuentes"]:
            e["fuentes"].append(f)
    e["palabras"] = palabras(" ".join(N[i])); e["duracion"] = dur(e["palabras"])
    EP.append(e)
EP[6]["terminos"] = [t for t in EP[6]["terminos"] if "simpáticas" not in t] + ["epitelio celómico (narración: «epitelio que reviste la cavidad corporal»)", "décimo segmento torácico"]
EP[6]["escenas"] = EP[6]["escenas"].replace(" · Cadena simpática", "")
EP[6]["objetivos"][0] = "Localizar en 3D el saco vitelino, el alantoides, el intestino posterior, el mesenterio dorsal, la aorta, el mesonefros y las crestas gonadales."
EP[6]["matriz"] = [r for r in EP[6]["matriz"] if not r[0].startswith("Relaciones topográficas")]
EP[10]["terminos"] += ["células de Sertoli", "ácido retinoico", "ovogonias"]
EP[12]["terminos"] += ["Prader-Willi (/prader vili/)", "Angelman (/ányelman/ ⚑)", "Beckwith-Wiedemann (/békuiz vídeman/ ⚑)"]
EP[12]["simplificaciones"] = [s for s in EP[12]["simplificaciones"] if "síndromes concretos" not in s] + ["«Pequeña deleción» = microdeleción 15q11-q13; se omiten la disomía uniparental y las mutaciones del centro de impronta (Lar cap. 2)."]
EP[13]["simplificaciones"] += ["«Una de cada varias decenas de miles» resume las cifras distintas de ambos libros (1/37 000; 1/20 000-70 000).", "Se retira de la narración la cifra «3 % de los tumores germinales» (fuente secundaria citada por Ma) para no confundirla con el «3 % de las neoplasias malignas infantiles» que Larsen da para el teratoma sacrococcígeo: denominadores distintos."]
EP[0]["simplificaciones"] = ["«Alrededor de un centímetro» redondea 9-14 mm (La, cuadro 6-4) y los ~9 mm de Ma."]

# --- continuidad: se hereda la V2, con ajustes ---
T = copy.deepcopy(V2.T)
T[5]["vis_in"] = "Embrión maestro en transparencia en la semana 3-4; CGP en la pared del saco vitelino junto al alantoides (referencia anatómica: La fig. 16-18 A; diseño original de Studio)."
T[6]["vis_out"] = "Corte transversal del tronco (referencias: La fig. 16-19; Lar fig. 16.1, rediseñadas de forma original): aorta dorsal, mesenterio, mesonefros y cresta; una CGP en el epitelio del intestino posterior iluminada."
T[9]["vis_in"] = "Cresta gonadal a escala tisular: el epitelio celómico prolifera al llegar las CGP (efecto inductor) y forma cordones sexuales primitivos."
for k in T: T[k]["certeza"] = "Hecho: trazo nítido y opaco. Modelo animal o celular: icono de especie o modelo visible. Hipótesis: semitransparencia, contorno discontinuo y rótulo «HIPÓTESIS». Desconocido: zona difusa sin geometría definida."

def md_ep(e, maestro=False):
    i = e["ep"]
    L = [f"## {e['titulo']}", "", f"*ID interno: {e['id']} · {e['palabras']} palabras · ≈ {e['duracion']} con 8BM Voice V1 (119 palabras/min)*", ""]
    if maestro: return "\n".join(L + [p + "\n" for p in e["narracion"]])
    L += ["### Objetivos de aprendizaje"] + [f"{k+1}. {o}" for k, o in enumerate(e["objetivos"])] + ["", "### Conocimientos previos"] + [f"- {p}" for p in e["previos"]] + ["",
          "### Narración (palabra por palabra)"] + [f"> {p}\n>" for p in e["narracion"]] + ["", "### Terminología y pronunciaciones especiales (no aprobadas)"] + [f"- {t}" for t in e["terminos"]] + ["",
          "### Matriz de evidencia", "| Afirmación | Fuente | Sistema | Estado |", "|---|---|---|---|"] + [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in e["matriz"]] + ["",
          "Sistemas: H = embrión/tejido humano · H-iv = modelo celular humano · M = ratón · O = otras especies · PNH = primate no humano. La = Langman 15.ª (página impresa) · Lar = Larsen 6.ª (capítulo/sección).", "",
          "### Simplificaciones pedagógicas"] + [f"- {s}" for s in e["simplificaciones"]] + ["", "### Bibliografía realmente consultada"] + [f"- {V1.FUENTES.get(f, f)}" for f in e["fuentes"]] + ["",
          "### Escenas y mecanismos (preliminar)", e["escenas"], "", "### Preguntas de autoevaluación"] + [f"{k+1}. {q}" for k, q in enumerate(e["preguntas"])] + [""]
    if i < 15: L += [f"### Salida (hacia el episodio {i+1:02d})", f"Último estado visual: {T[i]['vis_out']} — ver MATRIZ_CONTINUIDAD_CAP01_V3.md.", ""]
    return "\n".join(L)

if __name__ == "__main__":
    (AQUI / "episodios").mkdir(exist_ok=True)
    total = sum(e["palabras"] for e in EP); s = round(total / V2.WPM * 60)
    for e in EP:
        (AQUI / "episodios" / f"EP{e['ep']:02d}_V3.md").write_text(f"# {e['titulo']}\nGuion V3 · BORRADOR para revisión del director · ⚑ = pendiente\n\n" + md_ep(e), encoding="utf-8")
    M = [f"# {V2.CAP} — Guion documental maestro V3", "", "8bitsMedicine Studios · Embriología médica · Capítulo 01 · 16 episodios (00-15)", "",
         f"Estado: **BORRADOR para revisión del director**. Incorpora la auditoría bibliográfica (Langman 15.ª, Larsen 6.ª). Narración: {total} palabras ≈ {s//60}:{s%60:02d} con 8BM Voice V1.", "",
         "Solo narración; matrices y fuentes en `episodios/EPxx_V3.md`; transiciones en `../MATRIZ_CONTINUIDAD_CAP01_V3.md`.", "", "---", ""]
    for e in EP: M += [md_ep(e, True), "---", ""]
    (AQUI / "CAP01_GUION_DOCUMENTAL_MAESTRO_V3.md").write_text("\n".join(M), encoding="utf-8")
    C = ["# Matriz de continuidad · Capítulo 01 · V3 · 15 transiciones", "", "Hereda la V2 (que se conserva). Cambios: frases de entrada/salida actualizadas, referencias anatómicas de los libros para los planos de la ruta (las figuras de Studio serán originales; los libros no se copian) y una regla de **correspondencia de certeza** entre la narración y la animación.", ""]
    for i in range(15):
        t = T[i]; a, b = EP[i], EP[i+1]
        C += [f"## Transición {i:02d} → {i+1:02d}", f"**{a['titulo']}** → **{b['titulo']}**", "", "| Campo | Detalle |", "|---|---|",
              f"| Última frase | «{a['narracion'][-1]}» |", f"| Primera frase | «{b['narracion'][0]}» |", f"| Último estado visual | {t['vis_out']} |", f"| Primer estado visual | {t['vis_in']} |",
              f"| Estadio del desarrollo | {t['est']} |", f"| Escala anatómica | {t['esc']} |", f"| Cámara | {t['cam']} |", f"| Identidad de los modelos | {t['mod']} |",
              f"| Iluminación | {t['luz']} |", f"| Paleta | {t['pal']} |", f"| Movimiento biológico | {t['mov']} |", f"| Continuidad sonora | {t['son']} |",
              f"| Rótulos | {t['rot']} |", f"| Correspondencia de certeza | {t['certeza']} |", f"| Nota | {t['nota']} |", ""]
    (AQUI.parent / "MATRIZ_CONTINUIDAD_CAP01_V3.md").write_text("\n".join(C), encoding="utf-8")
    (AQUI / "guiones_v3.json").write_text(json.dumps({"episodios": EP, "transiciones": T}, ensure_ascii=False, indent=1), encoding="utf-8")
    for e in EP: print(f"EP{e['ep']:02d}\t{e['palabras']}\t{e['duracion']}\t{e['titulo']}")
    print(f"TOTAL {total} ≈ {s//60}:{s%60:02d}")
