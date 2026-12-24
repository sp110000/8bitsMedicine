"""Capítulo 01 · EP07–EP15 · planos 3D de producción a partir de los guiones canónicos (plans/epNN/epNN_narracion.json, sin cambios).

    python3 scripts/cap01_planos3d.py 07 08 …   → projects/bysp/epNN/final/E*/0_<id>.shot.json

Cada plano del guion se asigna a una plantilla 3D ya validada de la biblioteca (mundos V11: corte de tronco celular,
microentorno de CGP, epitelio de intestino posterior, célula, núcleo, cromatina, mitocondria, embrión Carnegie). La cámara
de la plantilla se estira a la duración del plano (o se añade un avance lento si es estática). Los rótulos canónicos del
guion y las cifras que el guion narra se muestran como capa 2D de rótulos (permitido por CLAUDE.md); el mecanismo es 3D.
Duración = voz A del plano + 0,35 s de entrada + 1,4 s de respiro (cap01_entrega.py lo comprueba).
"""
import copy, json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
P = ROOT / "projects/bysp"
TPL = {
    "EMB10": "ep06/final/E1/0_EP06-E1-0.shot.json", "EMB16": "ep06/final/E1/3_EP06-E1-3.shot.json",
    "SACO": "ep06/final/E2/0_EP06-E2.shot.json", "CORTE": "ep06/final/E4/0_EP06-E4.shot.json",
    "RUTA": "ep06/final/E6/0_EP06-E6.shot.json", "MEDIA": "ep06/final/E7/0_EP06-E7.shot.json",
    "MICRO": "ep06/produccion/E8b_microentorno.shot.json", "EPI": "tejido3d/A2_organica.shot.json",
    "MIGR": "tejido3d/A_migracion.shot.json", "CELULA": "estilo/paisaje_molecular_celula.shot.json",
    "NUCLEO": "transicion/T2_membrana_nucleo.shot.json", "CROM": "motor3d/M4_cromatina.shot.json",
    "CROM_A": "motor3d/V4_A.shot.json", "CROM_B": "motor3d/V4_B.shot.json", "CROM_C": "motor3d/V4_C.shot.json",
    "MITO": "molecular/O1_mitocondria.shot.json", "BICAPA": "molecular/B1_bicapa.shot.json",
}
NOTA = {  # aviso de pantalla por plantilla (recreación, escala, colores convencionales)
    "EMB10": "modelo procedural esquemático BySP · colores convencionales",
    "EMB16": "reconstrucción Carnegie Collection (NIH 3D, CC BY 4.0) · escala normalizada",
    "SACO": "recreación CGI aprox. CS11 · esquemática · colores convencionales",
    "CORTE": "recreación CGI · corte transversal aprox. CS16 · esquemático · colores convencionales",
    "RUTA": "recreación CGI · ruta resaltada en color convencional", "MEDIA": "recreación CGI · línea media resaltada",
    "MICRO": "recreación CGI del microentorno · colores convencionales", "EPI": "recreación CGI de epitelio · colores convencionales",
    "MIGR": "recreación CGI de tejido · colores convencionales", "CELULA": "recreación CGI celular · colores convencionales",
    "NUCLEO": "recreación CGI · membrana y núcleo · colores convencionales",
    "CROM": "cromatina: nucleosoma PDB 1KX5 · colores convencionales", "CROM_A": "nucleosoma PDB 1KX5 · colores convencionales",
    "CROM_B": "nucleosoma PDB 1KX5 · colores convencionales", "CROM_C": "nucleosoma PDB 1KX5 · colores convencionales",
    "MITO": "recreación CGI de mitocondria · colores convencionales", "BICAPA": "bicapa lipídica · colores convencionales",
}
MAPA = {
    "07": ["EMB10", "EPI", "MIGR", "MICRO", "RUTA", "MICRO"],
    "08": ["MICRO", "CORTE", "CELULA", "RUTA", "EPI", "MIGR", "MICRO"],
    "09": ["MICRO", "MIGR", "MITO", "NUCLEO", "CELULA", "MEDIA", "CORTE"],
    "10": ["RUTA", "CORTE", "NUCLEO", "CELULA", "EPI", "EMB16", "CROM"],
    "11": ["CROM_A", "NUCLEO", "CROM", "CROM_B", "NUCLEO", "CROM_C", "CROM"],
    "12": ["CROM_B", "NUCLEO", "CROM", "CROM_C", "CROM_A", "MICRO"],
    "13": ["MICRO", "EMB16", "CELULA", "EMB10", "NUCLEO", "CROM"],
    "14": ["CELULA", "NUCLEO", "CROM", "MIGR", "EPI", "EMB16"],
    "15": ["EMB16", "EMB10", "RUTA", "CROM", "MICRO", "EMB16"],
}
DATOS = {  # cifras que el guion canónico narra, como gráfico/rótulo 2D
    ("09", "E5"): ["ciclo celular: humano aprox. 6 días · ratón aprox. 12 h"],
    ("11", "E1"): ["referencia somática: más del 79 % de CpG metiladas"],
    ("11", "E3"): ["mediana de metilación CpG: 16 % → 4,5 %", "embriones humanos · 5,5 a 9 semanas"],
    ("11", "E4"): ["dilución pasiva: aprox. 6 días por ciclo"],
    ("12", "E3"): ["22 ICR → 6 con más del 20 % a las 5,5 semanas", "excepciones a la 7.ª semana: IGF2R y PEG10"],
    ("12", "E4"): ["espermatozoide: aprox. 87 % de metilación"],
    ("13", "E3"): ["tipo I: infancia · tipo II: pospuberal (precursor GCNIS)"],
    ("14", "E2"): ["SOX17 → seminoma", "SOX2 / CD30 → carcinoma embrionario", "CD38 → TCam-2 (experimental)"],
}
SUST = {"β": "beta", "α": "alfa", "µ": "micro", "≈": "aprox.", "²": "2", "≠": "no equivale a"}
ENTRADA, RESPIRO, VSR = 0.35, 1.4, 24000


def limpio(t):
    for a, b in SUST.items(): t = t.replace(a, b)
    return t


def dur_voz(texto):
    from studio.tts import synthesize
    a, _ = synthesize(texto.lstrip("> ").strip(), voice="voz_a", speed=1.0)
    return len(a) / VSR


def camara(keys, d):
    keys = copy.deepcopy(keys); t1 = max(k["t"] for k in keys) or 0.0
    if len(keys) == 1 or t1 <= 0:
        k0 = keys[0]; e, g = k0["eye"], k0["target"]
        k1 = dict(k0, t=d, eye=[e[i] + 0.15 * (g[i] - e[i]) for i in range(3)])
        return [dict(k0, t=0.0), k1]
    for k in keys: k["t"] = round(k["t"] / t1 * d, 3)
    return keys


def plano(nn, s, tpl, d):
    sp = json.loads((P / TPL[tpl]).read_text(encoding="utf-8"))
    sp.update(id=f"EP{nn}-{s['id']}", title=f"EP{nn} · {s['id']}", duration=round(d, 3), fps=24, size=[1080, 1920], t0=0.0, ss=1); sp.pop("outline", None)
    if tpl.startswith("CROM"):      # límite de 1024 registros de uniformes en GPU NVIDIA: fibra de 5 nucleosomas
        sp["world"]["params"]["n"] = 5; sp["world"]["params"]["breathe"] = min(int(sp["world"]["params"].get("breathe", 5)), 3)
    sp["camera"]["keys"] = camara(sp["camera"]["keys"], d); sp["labels"] = []
    t = [0.3, round(d - 0.2, 2)]; caps = []
    chips = [limpio(x) for x in (s.get("labels") or [])] + [limpio(x) for x in DATOS.get((nn, s["id"]), [])]
    for i, c in enumerate(chips[:7]):
        caps.append({"text": c, "t": [round(0.6 + 0.35 * i, 2), t[1]], "pos": [0.07, 0.175 + 0.038 * i], "size": 0.026})
    caps.append({"text": NOTA[tpl], "t": t, "pos": [0.07, 0.955], "size": 0.018})
    sp["captions"] = caps
    sp["notes"] = dict(sp.get("notes") or {}, guion=f"narración canónica EP{nn} sin cambios (plans/ep{nn}/ep{nn}_narracion.json)",
                       visual_guion=s.get("visual", ""), plantilla=TPL[tpl])
    return sp


def main(eps):
    for nn in eps:
        plan = json.loads((ROOT / f"plans/ep{nn}/ep{nn}_narracion.json").read_text(encoding="utf-8"))
        out = P / f"ep{nn}/final"
        if out.exists(): shutil.rmtree(out)
        assert len(MAPA[nn]) == len(plan["shots"]), nn
        for s, tpl in zip(plan["shots"], MAPA[nn]):
            d = round(dur_voz(s["narration"]) + ENTRADA + RESPIRO, 2)
            f = out / s["id"] / f"0_EP{nn}-{s['id']}.shot.json"; f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(plano(nn, s, tpl, d), ensure_ascii=False, indent=1), encoding="utf-8")
            print(nn, s["id"], tpl, d)


if __name__ == "__main__":
    main(sys.argv[1:] or list(MAPA))
