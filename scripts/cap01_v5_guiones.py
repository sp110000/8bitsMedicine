"""Capítulo 01 · V5 (propuesta editorial pendiente de aprobación): guiones completos EP00-EP15.

    python3 scripts/cap01_v5_guiones.py
Fuente del canon: docs/capitulo01/guiones_v4_1_1 (narración, objetivos, matriz de evidencia, simplificaciones,
bibliografía, salida). EP00 = narración de la última versión audiovisual entregada (con la eliminación aprobada).
La narración de EP01-EP15 NO se modifica: las mejoras se proponen en AUDITORIA_CAP01_V5.md.
"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
from cap01_v5_escenas import E
SRC = ROOT / "docs/capitulo01/guiones_v4_1_1/episodios"; OUT = ROOT / "docs/capitulo01/guiones_v5"; (OUT / "episodios").mkdir(parents=True, exist_ok=True)
WPM = 119.0
EP00 = ["Cinco semanas y media después de la fecundación. El embrión mide alrededor de un centímetro. Sus brazos son pequeñas paletas, y sus gónadas todavía no muestran si serán ovarios o testículos.",
        "Sin embargo, junto a la pared dorsal de su cuerpo, un pequeño grupo de células está terminando un viaje que comenzó semanas atrás.",
        "Son las células germinales primordiales: las únicas que, algún día, podrán formar óvulos o espermatozoides. Todo lo que este embrión transmita a la siguiente generación pasará por ellas.",
        "Nacen lejos del lugar donde vivirán. Adquieren su identidad muy temprano, en una etapa que casi nunca ha podido observarse en un embrión humano. Atraviesan el cuerpo en formación; en los modelos animales, orientadas por señales químicas. Y, mientras avanzan, borran casi toda la memoria química de su ADN.",
        "Esta historia se reconstruye con piezas de distinto valor: embriones humanos donados para la investigación, células humanas cultivadas en el laboratorio y experimentos en otras especies.",
        "Porque, cuando el viaje falla, algunas de estas células podrían estar en el origen de tumores poco frecuentes.",
        "Para entender por qué, empecemos por la pregunta más básica: ¿qué hace diferente a una célula germinal?"]
OBJ00 = "Prólogo (exento de objetivos formales por norma). Función: situar a las CGP en el embrión de 5,5 semanas y en la transmisión hereditaria, anticipar su viaje y presentar la diferencia entre evidencia humana, modelos celulares y otras especies."

def secciones(txt):
    out, cur = {}, None
    for ln in txt.splitlines():
        m = re.match(r"^### (.+)$", ln)
        if m: cur = m.group(1).split(" (")[0].strip(); out[cur] = []; continue
        if cur: out[cur].append(ln)
    return {k: "\n".join(v).strip() for k, v in out.items()}

def parrafos(nar): return [p.lstrip("> ").strip() for p in nar.split("\n") if p.startswith("> ") and p[2:].strip()]

def dur(pars):
    w = sum(len(p.split()) for p in pars); s = sum(len(re.findall(r"[.!?…]", p)) for p in pars)
    t = w / WPM * 60 + 0.38 * s + 0.85 * (len(pars) - 1); return w, t

eps, titulos = [], {}
for i in range(16):
    k = f"{i:02d}"; f = SRC / f"EP{k}_V4_1_1.md"; txt = f.read_text(encoding="utf-8"); S = secciones(txt)
    titulo = re.search(r"^# (.+)$", txt, re.M).group(1).strip(); titulos[k] = titulo
    pars = EP00 if k == "00" else parrafos(S.get("Narración", ""))
    eps.append((k, titulo, S, pars))

def ep_md(idx):
    k, titulo, S, pars = eps[idx]; w, t = dur(pars)
    L = [f"# EP{k} · {titulo}", "", "Guion V5 · **propuesta editorial pendiente de aprobación** · narración "
         + ("= versión audiovisual entregada (con la eliminación aprobada)" if k == "00" else "= canon V4.1.1 sin cambios (propuestas en la auditoría V5)"), ""]
    L += ["## Código y título oficial", f"EP{k} · {titulo}", ""]
    L += ["## Objetivo pedagógico", OBJ00 if k == "00" else S.get("Objetivos de aprendizaje", "").strip(), ""]
    if k != "00" and S.get("Conocimientos previos"): L += ["**Conocimientos previos**", "", S["Conocimientos previos"], ""]
    L += ["## Duración estimada", f"{w} palabras · habla y pausas ≈ {int(t // 60)}:{int(t % 60):02d} a {WPM:.0f} palabras/min (8BM Voice V1, sin aceleración) "
          "+ título/apertura y cierre según la plantilla de producción vigente. Cifra a confirmar con la narración real.", ""]
    L += ["## Guion íntegro de la narración", ""] + [f"> {p}\n>" for p in pars] + [""]
    L += ["## Segmentación por escenas, visualización y etiquetas", "",
          "| Escena | Narración (párrafos) | Visualización científica (concepto) | Etiquetas (tras reposo de cámara) | Cámara / intención |", "|---|---|---|---|---|"]
    for j, (ps, vis, lab, cam) in enumerate(E[k], 1):
        frag = " ".join(pars[p - 1] for p in ps if p - 1 < len(pars)); frag = (frag[:140] + "…") if len(frag) > 140 else frag
        L.append(f"| E{j} | §{','.join(map(str, ps))} «{frag}» | {vis} | {' · '.join(lab) if lab else '—'} | {cam} |")
    L += ["", "## Conceptos y estructuras que deben aparecer identificados",
          ", ".join(dict.fromkeys(x for _, _, lab, _ in E[k] for x in lab if x not in ('?',))) or "—", ""]
    prev = eps[idx - 1] if idx else None
    L += ["## Conexión con el episodio anterior",
          ("Ninguno: prólogo del capítulo." if not prev else f"EP{prev[0]} termina con: «{prev[3][-1]}» Este episodio responde a esa frase desde su primer párrafo."), ""]
    L += ["## Transición hacia el siguiente episodio", f"Última frase: «{pars[-1]}»"]
    if S.get("Salida"): L += ["", S["Salida"]]
    L += [""]
    if S.get("Terminología y pronunciaciones especiales"): L += ["## Terminología y pronunciación", S["Terminología y pronunciaciones especiales"], ""]
    if S.get("Matriz de evidencia"): L += ["## Matriz de evidencia (demostrado / modelo / hipótesis)", S["Matriz de evidencia"], ""]
    if S.get("Simplificaciones pedagógicas"): L += ["## Incertidumbres y simplificaciones", S["Simplificaciones pedagógicas"], ""]
    L += ["## Referencias bibliográficas específicas", S.get("Bibliografía realmente consultada", "Véase la bibliografía consolidada."), ""]
    return "\n".join(L)

maestro = ["# Células germinales primordiales — Guion documental maestro V5", "",
           "Propuesta editorial **pendiente de aprobación de la dirección**. EP00 = versión audiovisual entregada; EP01-EP15 = canon V4.1.1 con su estructura de producción ampliada. Recomendaciones: `AUDITORIA_CAP01_V5.md`. Índices: `INDICE_CAP01_V5.md`. Bibliografía: `BIBLIOGRAFIA_CAP01_V5.md`.", ""]
tot_w = tot_t = 0
for idx in range(16):
    md = ep_md(idx); k = eps[idx][0]
    (OUT / "episodios" / f"EP{k}_V5.md").write_text(md, encoding="utf-8")
    w, t = dur(eps[idx][3]); tot_w += w; tot_t += t
    maestro += ["---", "", md.replace("\n# ", "\n## ").replace("\n## ", "\n### ", 0), ""]
(OUT / "CAP01_GUION_MAESTRO_V5.md").write_text("\n".join(maestro), encoding="utf-8")
# bibliografía consolidada
refs = {}
for k, _, S, _ in eps:
    for ln in S.get("Bibliografía realmente consultada", "").splitlines():
        if ln.startswith("- ") and "todas las del capítulo" not in ln: refs.setdefault(ln[2:].strip(), []).append(k)
B = ["# Bibliografía consolidada · Capítulo 01 · V5", "", "Solo fuentes consultadas realmente (grado de lectura indicado en cada entrada). Identificadores (DOI, PMID, PMC) tal como constan en los registros del proyecto; no se han añadido identificadores de memoria.", "",
     "| Referencia | Episodios |", "|---|---|"] + [f"| {r} | {', '.join('EP' + e for e in v)} |" for r, v in sorted(refs.items(), key=lambda x: x[0].lower())]
(OUT / "BIBLIOGRAFIA_CAP01_V5.md").write_text("\n".join(B), encoding="utf-8")
print("episodios", len(eps), "palabras", tot_w, "duración narrada total ≈", f"{int(tot_t // 60)}:{int(tot_t % 60):02d}", "referencias", len(refs))
