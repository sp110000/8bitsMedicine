# -*- coding: utf-8 -*-
"""Capítulo 01 · Guion documental V4.1 (revisión menor tras el dictamen del director sobre la V4).
Parte de la V4 (que se conserva intacta) y aplica solo las correcciones de CAMBIOS_V4_V4_1.md.
Genera: CAP01_GUION_DOCUMENTAL_MAESTRO_V4_1.md · episodios/EPxx_V4_1.md · ../BANCO_PREGUNTAS_CAP01_V4_1.md · guiones_v4_1.json
"""
import json, copy, pathlib, sys
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "guiones_v4"))
import guiones_v4 as V4  # noqa: E402
V1 = V4.V1

V1.FUENTES["Mt12"] = ("Maatouk DM, Mork L, Hinson A, Kobayashi A, McMahon AP, Capel B. Germ cells are not required to establish the female "
                      "pathway in mouse fetal gonads. PLoS One 2012;7(10):e47238. doi:10.1371/journal.pone.0047238. PMC3473035 (resumen y partes del texto consultados; referencia confirmada en PMC, ADS y Duke Scholars).")
V1.FUENTES["STRev"] = ("Revisiones clínicas sobre teratoma sacrococcígeo (p. ej. PMC8128526; Indian J Med Paediatr Oncol 2018;39:4-7; J Korean Neurosurg Soc 2021;64(3)): "
                       "≈1/35 000-40 000 nacidos vivos como cifra más repetida, con rango entre poblaciones (≈1/10 000 en Finlandia a ≈1/50 000 en Japón); predominio femenino ≈3-4:1 (resúmenes consultados).")
V1.FUENTES["IHC"] = ("Nonaka D. Differential expression of SOX2 and SOX17 in testicular germ cell tumors. Am J Clin Pathol 2009 (citado en Mod Pathol; resumen consultado: SOX17+ en ~94 % de seminomas; SOX2 y CD30+ en carcinoma embrionario); "
                     "tablas de inmunohistoquímica del College of American Pathologists (consultadas). ⚑ Datos bibliográficos completos de Nonaka por confirmar antes de publicar.")

N = copy.deepcopy(V4.N)
N[0][3] = "Nacen lejos del lugar donde vivirán. Adquieren su identidad muy temprano, en una etapa que casi nunca ha podido observarse en un embrión humano. Atraviesan el cuerpo en formación; en los modelos animales, orientadas por señales químicas. Y, mientras avanzan, borran casi toda la memoria química de su ADN."
N[1][4] = "Una aclaración importante. Que una célula exprese OCT4 o NANOG no significa que sea pluripotente. Las células germinales primordiales están comprometidas con un destino: formar gametos. Ese destino se consolida de forma progresiva, sobre todo después de colonizar la gónada, cuando activan genes germinales tardíos como DAZL."
N[2][1] = "Existe además un tercer sistema: los estadios de Carnegie, que clasifican al embrión por su forma. Por eso, toda equivalencia entre estadio, días y longitud es solo aproximada."
N[2][3] = "Hacia la segunda o tercera semana se especifican las células germinales primordiales. En la segunda semana el embrión es un disco plano de dos capas; durante la tercera, la gastrulación lo convierte en un disco de tres. Los libros de texto sitúan su origen en la capa superior, el epiblasto. Pero en el ser humano este momento no se ha observado directamente: se infiere de modelos celulares y animales."
N[3][7] = "Sea cual sea el lugar exacto, en los mamíferos estudiados la célula necesita recibir señales desde fuera. Y una de ellas destaca."
N[4][0] = "Esa señal es la proteína morfogenética ósea, conocida como BMP. En moscas, gusanos o ranas, la línea germinal se hereda a través de un citoplasma especial del óvulo. En los mamíferos estudiados, en cambio, se induce, y BMP es una de las señales principales, aunque no la única."
N[10][3] = ("¿Qué decide si una célula germinal entrará en meiosis? En el ratón, las que quedan fuera de la gónada entran en meiosis, sean XX o XY. En el testículo, las células de Sertoli lo impiden; entre otros mecanismos, su enzima CYP26B1 degrada el ácido retinoico. "
            "Se pensaba que esta molécula desencadenaba la meiosis; pero en ratones sin sus receptores, o sin las enzimas que la fabrican, las células germinales del ovario fetal siguen activando STRA8, un gen clave para entrar en meiosis, y la inician. "
            "En ovarios fetales humanos en cultivo, el ácido retinoico la estimula, pero no basta por sí solo. Su papel exacto sigue en estudio.")
N[11][0] = ("Cada célula del cuerpo guarda una memoria química sobre su ADN. Una de sus formas principales es la metilación: la adición de grupos metilo a las citosinas, que contribuye a mantener genes silenciados. "
            "En el estudio que seguiremos, las poblaciones de comparación, células somáticas de una gónada femenina de siete semanas y una línea de células madre embrionarias humanas, superan el setenta y nueve por ciento.")
N[13][2] = ("La patología distingue tipos según la edad y el origen. Los de tipo uno aparecen en la primera infancia: son los teratomas y los tumores del saco vitelino prepuberales. "
            "Aquí se incluye el teratoma sacrococcígeo, el tumor más frecuente del recién nacido: su frecuencia se estima en torno a uno de cada treinta y cinco mil nacimientos, con diferencias entre poblaciones, y es unas tres a cuatro veces más común en niñas. "
            "Los de tipo dos aparecen desde la adolescencia; incluyen seminomas y carcinomas embrionarios, y en el testículo derivan de una lesión precursora llamada neoplasia de células germinales in situ, o GCNIS. Los tumores germinales mediastínicos de adolescentes y adultos se clasifican en este segundo tipo.")
N[14][1] = ("En el diagnóstico patológico ya se usan algunos de estos marcadores: SOX17 ayuda a reconocer el seminoma, mientras que SOX2 y CD30 se expresan en el carcinoma embrionario. "
            "CD38 es distinto. Una línea celular de seminoma, llamada TCam-2, lo expresa junto con SOX17, igual que las células humanas semejantes a las germinales; pero su utilidad diagnóstica es, por ahora, un hallazgo experimental.")
N[15] = N[15][:5] + [
 "Cada uno de nosotros procede de dos linajes germinales. Uno recorrió el embrión que llegaría a ser nuestra madre; el otro, el que llegaría a ser nuestro padre.",
 "Sus células atravesaron un cuerpo diminuto, borraron gran parte de su memoria epigenética y alcanzaron su destino.",
 "Mucho antes de que se diferenciaran los ovarios y los testículos, el embrión ya estaba preparando el comienzo de otra generación.",
 "Este fue el viaje de las células germinales primordiales."]

PREG = {
 1: ["¿Qué distingue funcionalmente a la línea germinal de la somática?", "¿Basta la expresión de OCT4 para afirmar que una célula es pluripotente? Justifica.", "¿Cómo se consolida progresivamente el destino germinal y qué papel tiene la colonización de la gónada?"],
 2: ["Un embrión de 5 semanas posfecundación, ¿qué edad gestacional tiene?", "¿Por qué no se puede asignar un estadio de Carnegie solo por la longitud?", "¿Cuántas capas tiene el disco embrionario en la 2.ª semana y en la 3.ª, y qué proceso lo cambia?"],
 4: ["¿Qué significa que una célula sea «competente» para una señal?", "¿Qué ocurre con la inducción germinal si se inhibe BMP en el modelo de cerdo?", "¿Está demostrado el papel de BMP en el embrión humano in vivo? ¿Es BMP la única señal necesaria?"],
 10: ["¿Se forma la gónada somática sin células germinales en los modelos animales? ¿Qué estructura ovárica sí las necesita?", "En el ratón, ¿qué les ocurre a las células germinales que quedan fuera de la gónada?", "¿Qué demostraron los ratones sin receptores de ácido retinoico sobre el inicio de la meiosis, y qué no demostraron?"],
 11: ["¿Qué poblaciones celulares usó Tang 2015 como comparación de metilación?", "¿Qué significa que el 16 % sea una mediana de tramos de 1 kb?", "¿Está demostrada la herencia transgeneracional a través de las regiones resistentes?"],
 13: ["¿Por qué los tumores germinales extragonadales se concentran en la línea media?", "Un teratoma sacrococcígeo neonatal, ¿de qué tipo es, con qué frecuencia aproximada aparece y se relaciona con GCNIS?", "Menciona una teoría alternativa al origen en CGP y una objeción a la teoría germinal."],
 14: ["¿Qué marcadores de uso diagnóstico diferencian el seminoma del carcinoma embrionario?", "¿Por qué CD38 se considera un hallazgo experimental y no un marcador diagnóstico establecido?", "¿Presenta GCNIS el i(12p)? ¿Por qué la expresión de OCT4 no demuestra pluripotencia?"],
}
CIERRE = copy.deepcopy(V4.PREGUNTAS15)
CIERRE[6] = ("¿Es el ácido retinoico imprescindible para iniciar la meiosis en el ovario fetal del ratón?",
             "No: sin sus receptores o sin las enzimas que lo sintetizan, las células germinales siguen activando STRA8 e inician la meiosis. Esto no demuestra que todo el desarrollo posterior sea normal en todos los casos, ni se extrapola al ser humano, donde el AR estimula la meiosis en cultivo de ovario fetal.")

EXTRA = {
 0: [("Orientación por señales químicas: demostrada en modelos animales y celulares; no observada en el embrión humano", "Ro, Mi17; Lar cap. 1", "M, O, H-iv", "Matizado en V4.1")],
 1: [("El destino germinal se consolida de forma progresiva; las hPGCLC pueden reprogramarse en cultivo", "St25; Ir", "H-iv", "Sustituye «definitivo»")],
 2: [("Disco bilaminar en la 2.ª semana; trilaminar tras la gastrulación (3.ª semana)", "La caps. 4-5", "H", "Confirmada")],
 3: [("En los mamíferos estudiados la línea germinal es inducida (BMP entre otras señales: WNT, NODAL/ACTIVINA)", "Lar cap. 1; Ko; Ro", "M, O, H-iv", "Sin generalización universal")],
 10: [("Ratones sin RAR (Ve20) o sin ALDH1A1-3 (Ch20): las CGP del ovario fetal expresan STRA8 e inician la meiosis; Ve20 obtuvo además descendencia de ovarios injertados", "Ve20, Ch20", "M", "Se narra solo el inicio (STRA8 + entrada en meiosis)")],
 11: [("Poblaciones de comparación con >79 %: soma gonadal femenina de 7 sem y línea ESC H9", "Ta (Resultados)", "H; H-iv", "Precisado en V4.1")],
 13: [("Teratoma sacrococcígeo ≈1/35 000-40 000 nacidos vivos (rango por población 1/10 000-1/50 000); ♀:♂ ≈3-4:1; tumor neonatal más frecuente", "STRev; La p. 67 (1/37 000); Lar cap. 1 (1/20 000-70 000; 4:1)", "H (epidemiología)", "Verificada")],
 14: [("SOX17 (seminoma) frente a SOX2 y CD30 (carcinoma embrionario): panel inmunohistoquímico de uso diagnóstico", "IHC", "H (patología)", "Establecido"),
      ("CD38 en TCam-2 y hPGCLC: hallazgo experimental", "Ir", "H-iv", "No es marcador diagnóstico establecido")],
}

EP = []
for e4 in V4.EP:
    e = copy.deepcopy(e4); i = e["ep"]
    e["narracion"] = N[i]
    e["matriz"] = e["matriz"] + EXTRA.get(i, [])
    for f in ("STRev", "IHC"):
        if any(f in str(r[1]) for r in EXTRA.get(i, [])) and f not in e["fuentes"]:
            e["fuentes"].append(f)
    if i in PREG: e["preguntas"] = PREG[i]
    w, h, p, c, t = V4.tiempos(i, N[i])
    e.update(palabras=w, duracion=V4.mmss(h), t_habla=round(h, 1), t_pausas=round(p, 1), t_cierre=c, t_total=round(t, 1), duracion_total=V4.mmss(t))
    EP.append(e)
EP[15]["escenas"] = EP[15]["escenas"].replace("Frase final sobre el embrión del prólogo", "Cierre (cuatro párrafos aprobados por el director) sobre el embrión del prólogo")
T = copy.deepcopy(V4.T)
V4.T = T

def fix(s): return s.replace("MATRIZ_CONTINUIDAD_CAP01_V4.md", "MATRIZ_CONTINUIDAD_VISUAL_CAP01_V4_1.md").replace("muestra de pronunciación V4", "muestra de pronunciación V4 (pendiente de escucha)")

if __name__ == "__main__":
    (AQUI / "episodios").mkdir(exist_ok=True)
    tw = sum(e["palabras"] for e in EP); tt = sum(e["t_total"] for e in EP)
    for e in EP:
        (AQUI / "episodios" / f"EP{e['ep']:02d}_V4_1.md").write_text(f"# {e['titulo']}\nGuion V4.1 · estructura aprobada; aprobación científica definitiva condicionada a esta revisión · ⚑ = pendiente\n\n" + fix(V4.md_ep(e)), encoding="utf-8")
    M = [f"# {V4.V2.CAP} — Guion documental maestro V4.1", "", "8bitsMedicine Studios · Embriología médica · Capítulo 01 · 16 episodios (00-15)", "",
         f"Estado: **estructura aprobada por el director (2026-12-11); revisión menor V4.1 pendiente de aprobación científica definitiva**. Narración: {tw} palabras · duración estimada con pausas, rótulos y cierre ≈ {V4.mmss(tt)}.", "",
         "Solo narración; matrices y fuentes en `episodios/EPxx_V4_1.md`.", "", "---", ""]
    for e in EP: M += [fix(V4.md_ep(e, True)), "---", ""]
    (AQUI / "CAP01_GUION_DOCUMENTAL_MAESTRO_V4_1.md").write_text("\n".join(M), encoding="utf-8")
    B = ["# Banco de preguntas · Capítulo 01 · V4.1 (material académico complementario)", "", "Las preguntas no se narran. Se conservan el banco V2 (36 preguntas) y el V4.", "", "## Preguntas de síntesis", ""]
    for k, (q, r) in enumerate(CIERRE): B += [f"{k+1}. **{q}**", f"   - Respuesta: {r}", ""]
    B += ["## Preguntas por episodio", ""]
    for e in EP[:15]: B += [f"### {e['titulo']}"] + [f"- {q}" for q in e["preguntas"]] + [""]
    (AQUI.parent / "BANCO_PREGUNTAS_CAP01_V4_1.md").write_text("\n".join(B), encoding="utf-8")
    (AQUI / "guiones_v4_1.json").write_text(json.dumps({"episodios": EP, "transiciones": T, "preguntas_sintesis": CIERRE}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("EP\tpal\thabla\tpausas\tcierre\ttotal")
    for e in EP: print(f"EP{e['ep']:02d}\t{e['palabras']}\t{e['duracion']}\t{e['t_pausas']}\t{e['t_cierre']}\t{e['duracion_total']}")
    print(f"TOTAL {tw} palabras ≈ {V4.mmss(tt)}")
