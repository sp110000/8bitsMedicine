# -*- coding: utf-8 -*-
"""Capítulo 01 · Guion V4.1.1: parche de consistencia científica sobre la V4.1 (que se conserva intacta).
Cambios: CAMBIOS_V4_1_V4_1_1.md. Genera CAP01_GUION_DOCUMENTAL_MAESTRO_V4_1_1.md, episodios/EPxx_V4_1_1.md y guiones_v4_1_1.json."""
import json, copy, pathlib, sys
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "guiones_v4_1"))
import guiones_v4_1 as V41  # noqa: E402
V4, V1 = V41.V4, V41.V1

V1.FUENTES["IHC"] = ("Nonaka D. Differential expression of SOX2 and SOX17 in testicular germ cell tumors. Am J Clin Pathol 2009;131(5):731-736. "
                     "doi:10.1309/AJCP7MNCNBCRN8NO. PMID 19369635 (referencia aportada por el director; respalda SOX17 frente a SOX2 para seminoma frente a carcinoma embrionario; "
                     "no se le atribuyen resultados sobre CD30).")
V1.FUENTES["Fi25"] = ("Fichtner A, Zschäbitz S, Nettersheim D, Bremmer F. Molecular pathology of testicular germ cell tumours: an update for practicing pathologists. "
                      "Histopathology 2026;88(1):214-229 (publicado en línea el 12-12-2025). doi:10.1111/his.70040. PMID 41384700. PMC12700052 (texto leído parcialmente: "
                      "seminoma D2-40+, SOX17+, CD117+; carcinoma embrionario SOX2+, CD30+; panel de marcadores según los subtipos sospechados).")

N = copy.deepcopy(V41.N)
N[9][2] = ("En el ratón, cuando una célula se aleja de la ruta y pierde el contacto con KITLG, activa la apoptosis, la muerte celular programada, a través de la proteína Bax. "
           "Allí, las células germinales de la línea media presentan casi cuatro veces más apoptosis que las situadas lateralmente. Si se elimina Bax específicamente en las células germinales, "
           "aumenta el número de células ectópicas, aunque con el tiempo también desaparecen, por mecanismos aún desconocidos. Otras proteínas, como NANOS3, protegen a las que migran correctamente.")
N[9][5] = ("El balance entre proliferación y apoptosis determina cuántas células llegan a la gónada. En el ratón, casi todas las células extraviadas mueren; "
           "en el ser humano se supone algo semejante, aunque no se ha observado directamente.")
N[10][1] = ("La gónada no la construyen ellas. La cresta gonadal se forma a partir del epitelio que reviste la cavidad corporal y del tejido que hay bajo él, y en ratones se desarrolla aunque falten las células germinales. "
            "Los libros de texto describen que su llegada estimula al epitelio vecino. Lo demostrado en el ratón es que, sin ellas, el ovario no forma folículos y degenera.")
N[14][1] = ("En el diagnóstico patológico ya se usan algunos de estos marcadores: SOX17 ayuda a reconocer el seminoma, mientras que SOX2 y CD30 se expresan en el carcinoma embrionario, "
            "siempre interpretados junto con la morfología y otros marcadores. CD38 es distinto: una línea celular de seminoma, TCam-2, lo expresa junto con SOX17, "
            "igual que las células humanas semejantes a las germinales; pero su utilidad diagnóstica es, por ahora, un hallazgo experimental.")

MATRIZ_FIX = {
 9: [("En el ratón, apoptosis dependiente de Bax en CGP que pierden KITLG; en humanos, destino de las extraviadas no observado directamente", "Ro; Lar cap. 1", "M; H = inferencia", "Especie explícita en la narración (V4.1.1)")],
 10: [("Proliferación del epitelio celómico estimulada por las CGP", "La p. 270; Lar caps. 1 y 16 (afirmación de los libros, sin especie ni experimento citado)", "Libro de texto", "Atribuida a los libros; no demostrada por separado en humanos"),
      ("Gónada somática sin células germinales; ovario sin folículos", "Mt12 (ratón)", "M", "Confirmada en el ratón"),
      ("«Una CGP no envuelta por células de soporte degenera»", "Lar caps. 1 y 16", "Libro de texto", "Retirada de la narración en V4.1.1 por falta de especie y sistema identificados")],
 14: [("Panel IHC: seminoma SOX17+, D2-40+, CD117+; carcinoma embrionario SOX2+, CD30+; interpretación con la morfología y otros marcadores", "IHC (Nonaka 2009: SOX17/SOX2); Fi25 (CD30, D2-40, CD117; panel por subtipo)", "H (patología)", "Establecido; CD30 no se atribuye a Nonaka")],
}

EP = []
for e in V41.EP:
    e = copy.deepcopy(e); i = e["ep"]
    e["narracion"] = N[i]
    if i == 14:
        e["matriz"] = [r for r in e["matriz"] if not r[0].startswith("SOX17 (seminoma)")]
        if "Fi25" not in e["fuentes"]: e["fuentes"].append("Fi25")
    e["matriz"] += MATRIZ_FIX.get(i, [])
    w, h, p, c, t = V4.tiempos(i, N[i])
    e.update(palabras=w, duracion=V4.mmss(h), t_habla=round(h, 1), t_pausas=round(p, 1), t_cierre=c, t_total=round(t, 1), duracion_total=V4.mmss(t))
    EP.append(e)

if __name__ == "__main__":
    (AQUI / "episodios").mkdir(exist_ok=True)
    fix = lambda s: V41.fix(s)
    tw = sum(e["palabras"] for e in EP)
    for e in EP:
        (AQUI / "episodios" / f"EP{e['ep']:02d}_V4_1_1.md").write_text(f"# {e['titulo']}\nGuion V4.1.1 · parche de consistencia sobre la V4.1 · pendiente de aprobación científica definitiva · ⚑ = pendiente\n\n" + fix(V4.md_ep(e)), encoding="utf-8")
    M = [f"# {V4.V2.CAP} — Guion documental maestro V4.1.1", "", "Estado: **estructura aprobada por el director; aprobación científica definitiva pendiente**. Parche de consistencia sobre la V4.1 (EP09, EP10, EP14).", "",
         f"Narración: {tw} palabras. Duraciones: ver DURACIONES_CAP01_V4_1_1.md.", "", "---", ""]
    for e in EP: M += [fix(V4.md_ep(e, True)), "---", ""]
    (AQUI / "CAP01_GUION_DOCUMENTAL_MAESTRO_V4_1_1.md").write_text("\n".join(M), encoding="utf-8")
    (AQUI / "guiones_v4_1_1.json").write_text(json.dumps({"episodios": EP, "transiciones": V41.T, "preguntas_sintesis": V41.CIERRE}, ensure_ascii=False, indent=1), encoding="utf-8")
    for e in EP: print(f"EP{e['ep']:02d}\t{e['palabras']}\t{e['t_habla']}\t{e['t_pausas']}")
