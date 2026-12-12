"""Mecanismos biológicos animados (V8.1): producen, para cada instante, las instancias de cada grupo.

Son deterministas (semilla fija) para que un plano se pueda re-renderizar por segmentos y reanudar.
Cada mecanismo declara los grupos que necesita; si la escena no los tiene, el director lo informa como
capacidad faltante (no se sustituye por otra cosa).

Los tiempos son CINEMATOGRÁFICOS: la migración de las CGP dura días y la señalización KIT segundos–minutos;
el plano los comprime y el plan debe declararlo (rótulo «tiempo comprimido»).
"""
from __future__ import annotations
import math
import numpy as np


def _smooth(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def _polyline(pts, u):
    """Punto y tangente en la fracción u ∈ [0,1] de una polilínea."""
    P = np.asarray(pts, float); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); L = seg.sum()
    s = (u % 1.0) * L if u >= 0 else 0.0
    for i, l in enumerate(seg):
        if s <= l or i == len(seg) - 1:
            f = min(1.0, s / max(l, 1e-6)); d = (P[i + 1] - P[i]) / max(l, 1e-6)
            return P[i] + (P[i + 1] - P[i]) * f, d
        s -= l
    return P[-1], np.array([1.0, 0, 0])


def tejido(p, t, groups):
    """Escena histológica: lámina epitelial (epi), mesénquima estrellado disperso (mesen), CGP que migran
    por una ruta (pgc) y eritrocitos que fluyen por un vaso (rbc)."""
    rng = np.random.default_rng(int(p.get("seed", 3))); out = {}
    if "epi" in groups:
        ext = p.get("epi_extent", [44, 26]); y = float(p.get("epi_y", 0.0)); sp = float(p.get("epi_spacing", 3.2))
        items = []
        for i, x in enumerate(np.arange(-ext[0] / 2, ext[0] / 2 + 0.1, sp)):
            for j, z in enumerate(np.arange(-ext[1] / 2, ext[1] / 2 + 0.1, sp)):
                jit = rng.normal(0, 0.25, 3)
                items.append({"pos": [x + jit[0] * 0.5, y + 0.15 * math.sin(x * 0.4 + z * 0.3 + t * 0.8), z + jit[2] * 0.5], "r": float(p.get("epi_r", 1.55)),
                              "dir": [0, 1, 0], "phase": float(i + j)})
        out["epi"] = items
    if "mesen" in groups:
        lo, hi = np.array(p.get("mesen_lo", [-24, -18, -14])), np.array(p.get("mesen_hi", [24, -4, 8]))
        items = []
        for k in range(int(p.get("n_mesen", 14))):
            a = rng.uniform(lo, hi); ph = rng.uniform(0, 6.28)
            items.append({"pos": (a + 0.3 * np.array([math.sin(t * 0.5 + ph), math.cos(t * 0.4 + ph), 0])).tolist(),
                          "r": float(rng.uniform(1.2, 1.7)), "phase": ph})
        out["mesen"] = items
    if "pgc" in groups:
        route = p.get("route", [[-26, -10, 4], [-8, -8, 2], [10, -6, 0], [26, -4, -2]])
        n = int(p.get("n_pgc", 6)); speed = float(p.get("pgc_speed", 0.035)); items = []
        for k in range(n):
            u = (k / n) * 0.9 + t * speed * (0.8 + 0.4 * ((k * 37) % 7) / 7)
            pos, d = _polyline(route, u)
            off = np.array([math.sin(k * 2.3) * 4, math.cos(k * 1.7) * 2.2, math.sin(k * 3.1) * 4])
            wob = 0.4 * np.array([math.sin(t * 1.3 + k), 0.5 * math.sin(t * 0.9 + 2 * k), math.cos(t * 1.1 + k)])
            items.append({"pos": (pos + off + wob).tolist(), "r": 2.3, "dir": (d + 0.3 * wob).tolist(),
                          "phase": float(k * 1.9), "mot": 0.75})
        out["pgc"] = items
    if "rbc" in groups:
        path = p.get("vessel", [[-40, 6, -10], [0, 7, -12], [40, 6, -10]])
        n = int(p.get("n_rbc", 12)); v = float(p.get("flow", 0.09)); items = []
        for k in range(n):
            pos, d = _polyline(path, (k / n + t * v) % 1.0)
            off = np.array([0, math.sin(k * 2.1) * 1.0, math.cos(k * 1.3) * 1.0])
            items.append({"pos": (pos + off).tolist(), "r": 0.95, "dir": [math.sin(k + t), 1.0, math.cos(k * 0.7)], "phase": float(k)})
        out["rbc"] = items
    return out


def union_scf_kit(p, t, groups):
    """SCF (dímero) se une a los dominios D1–D3 de dos KIT → dimerización del receptor → autofosforilación
    de los dominios cinasa (partículas de fosfato emisivas) → señal intracelular (partículas que descienden).
    Fases (s, relativas al plano): llegada [0, t_union], dimerización [t_union, t_dim], fosforilación
    [t_dim, t_fos], señal [t_fos, …]. Topología según estructuras cristalográficas KIT–SCF (Yuzawa et al., 2007)."""
    tu, td, tf = float(p.get("t_union", 2.0)), float(p.get("t_dim", 3.0)), float(p.get("t_fos", 3.8))
    r = float(p.get("r_kit", 1.3)); rng = np.random.default_rng(int(p.get("seed", 11))); out = {}
    pairs = p.get("pairs", [[-5, 0], [9, -6], [-14, -9], [16, -14], [-2, -15]])
    focus = 0  # el par 0 es el foco del plano
    kit, lig, pho, sig = [], [], [], []
    for k, (x, z) in enumerate(pairs):
        delay = 0.0 if k == focus else 0.6 + 0.5 * k
        a_dim = _smooth((t - td - delay) / max(0.1, td - tu))  # 0→1 acercamiento
        gap = 3.6 - 1.6 * a_dim
        bound = t > tu + delay
        for s in (-1, 1):
            tilt = 0.0 if not bound else -s * 0.5 * a_dim
            kit.append({"pos": [x + s * gap / 2, 0.0, z], "r": r, "dir": [0, 1, 0], "phase": float(k * 2 + (s > 0)),
                        "state": tilt})
        # ligando: desciende con trayectoria browniana amortiguada hasta el sitio de unión entre ambos receptores
        y_site = r * 3.9
        start = np.array([x + 6 * math.sin(k * 1.7), 16.0 + 2 * k, z + 5 * math.cos(k * 2.3)])
        site = np.array([x, y_site, z])
        u = _smooth((t - delay * 0.5) / max(0.1, tu))
        jit = (1 - u) * 0.8 * np.array([math.sin(t * 3.1 + k), math.sin(t * 2.3 + 2 * k), math.cos(t * 2.7 + k)])
        lig.append({"pos": (start + (site - start) * u + jit).tolist(), "r": 1.15, "dir": [0, 1, 0], "phase": float(k)})
        # fosforilación: tirosinas en los dominios cinasa (debajo de la membrana)
        a_f = _smooth((t - tf - delay) / 0.6)
        if a_f > 0.02:
            for s in (-1, 1):
                for j in range(2):
                    base = np.array([x + s * (gap / 2 + 0.9), -r * (1.6 + j * 0.9), z + (0.8 if j else -0.8)])
                    pho.append({"pos": base.tolist(), "r": 0.55 * a_f, "phase": float(j), "state": 0.6 + 0.4 * math.sin(t * 6 + j + k)})
        # señal: partículas que parten de los dominios cinasa hacia el citoplasma
        if t > tf + delay + 0.3:
            for j in range(4):
                ph = (t - tf - delay - 0.3) * 0.45 + j * 0.25
                f = ph % 1.0
                q = np.array([x + math.sin(j * 2.1 + k) * (2 + 6 * f), -r * 3.2 - 14 * f, z + math.cos(j * 1.7 + k) * (2 + 6 * f)])
                sig.append({"pos": q.tolist(), "r": 0.5 * (1 - 0.5 * f), "phase": float(j), "state": 1.0})
    if "kit" in groups: out["kit"] = kit
    if "scf" in groups: out["scf"] = lig
    if "pho" in groups: out["pho"] = pho
    if "sig" in groups: out["sig"] = sig
    return out


def beat_wave(t, bpm=150.0, time_scale=1.0, offset=0.0, systole=0.35):
    """Misma onda que la operación SDF `beat` (0 = relajado, 1 = contracción máxima)."""
    ph = (t * bpm / 60.0 * time_scale - offset) % 1.0
    up = _smooth(ph / (systole * 0.3)) if systole > 0 else 0.0
    down = _smooth((ph - systole * 0.3) / (systole * 1.3))
    return up * (1.0 - down)


def latido(p, t, groups):
    """Flujo pulsátil de eritrocitos sincronizado con el latido (mismos bpm, time_scale y fase que `beat`).
    Durante la sístole la sangre avanza deprisa; en la diástole, despacio. Sin luz sincronizada."""
    out = {}
    if "rbc" not in groups:
        return out
    bpm, ts = float(p.get("bpm", 150.0)), float(p.get("time_scale", 1.0)); sy = float(p.get("systole", 0.35))
    f = bpm / 60.0 * ts; path = p.get("vessel", [[-10, 0, 0], [10, 0, 0]])
    n = int(p.get("n_rbc", 12)); v = float(p.get("flow", 0.25)); a = float(p.get("pulsatility", 0.7))
    cyc = t * f; k0 = math.floor(cyc); ph = cyc - k0
    # avance acumulado: fracción (1−a) continua + fracción a concentrada en la sístole (rampa suave)
    adv = (1 - a) * cyc + a * (k0 + _smooth(ph / max(0.05, sy)))
    items = []
    for k in range(n):
        pos, d = _polyline(path, (k / n + adv * v / max(f, 1e-6)) % 1.0)
        off = np.array([0, math.sin(k * 2.1) * 0.25, math.cos(k * 1.3) * 0.25]) * float(p.get("spread", 1.0))
        items.append({"pos": (pos + off).tolist(), "r": float(p.get("r_rbc", 0.3)), "dir": [math.sin(k), 1.0, math.cos(k * 0.7)],
                      "phase": float(k)})
    out["rbc"] = items
    return out


def celula_c1(p, t, groups):
    """C-1 en primer plano (Fase A.1): una CGP en reposo (estado 0) o en migración (estado 1), avance lento por el
    eje `dir`. Representa narrativamente un LINAJE, no el seguimiento documentado de una célula humana."""
    est = p.get("estado", "reposo"); m = {"reposo": 0.0, "migracion": 1.0}.get(est, est)
    m = float(min(1.0, max(0.0, float(m))))
    d = np.array(p.get("dir", [1.0, 0.0, 0.0]), float); d /= np.linalg.norm(d)
    pos = np.array(p.get("pos", [0, 0, 0]), float) + d * float(p.get("speed", 0.6)) * m * t
    out = {}
    if "c1" in groups:
        it = {"pos": pos.tolist(), "r": float(p.get("r", 6.0)), "dir": d.tolist(), "phase": float(p.get("fase", 1.3)), "mot": m}
        if "contacto" in p:  # Fase A.5 (C-1 v2): cara de contacto con el tejido subyacente, 0..1
            it["state"] = float(min(1.0, max(0.0, float(p["contacto"]))))
        out["c1"] = [it]
    return out


def c1_migracion(p, t, groups):
    """Fase A.6 · ciclo migratorio PEDAGÓGICO de la C-1 v2 (reconstrucción, no registro): reposo → polarización →
    protrusión frontal → desplazamiento del cuerpo (la protrusión se acorta: su extremo queda fijo en el sustrato) →
    retracción posterior. Tiempo comprimido. No atribuye a la CGP humana un tipo concreto de protrusión ni de motor
    (lamelipodio, bleb, etc.): la forma es una convención. Opcional: células mesenquimales vecinas (grupo `mesen`),
    casi inmóviles, como contexto tisular."""
    T = [float(x) for x in p.get("fases", [1.5, 3.5, 6.0, 8.5, 10.5])]  # fin de: reposo, polarización, protrusión, desplazamiento, retracción
    r = float(p.get("r", 6.0)); d = np.array(p.get("dir", [1.0, 0.0, 0.0]), float); d /= np.linalg.norm(d)
    pol = _smooth((t - T[0]) / (T[1] - T[0]))                       # polarización 0→1
    ext = 0.15 * pol + (float(p.get("protrusion", 1.5)) - 0.15) * _smooth((t - T[1]) / (T[2] - T[1]))  # protrusión
    mv = _smooth((t - T[2]) / (T[3] - T[2]))                         # desplazamiento del cuerpo 0→1
    adv = float(p.get("paso", 0.55)) * r * mv                         # avance del cuerpo
    ext -= adv / (0.38 * r)                                           # extremo frontal fijo mientras avanza el cuerpo
    ret = pol + adv / (0.45 * r) * 0.9                                # la cola se estira (el extremo trasero casi no se mueve)
    rt = _smooth((t - T[3]) / (T[4] - T[3]))
    ret = ret * (1 - rt) + (0.55 * pol) * rt                          # retracción posterior
    adv += 0.06 * r * rt                                              # pequeño avance final del cuerpo al retraerse la cola
    pos = np.array(p.get("pos", [0, 0, 0]), float) + d * adv
    out = {}
    if "c1" in groups:
        out["c1"] = [{"pos": pos.tolist(), "r": r, "dir": d.tolist(), "phase": float(p.get("fase", 1.3)), "mot": pol,
                      "div": max(0.0, ext) + 1.0, "apo": max(0.0, ret) + 1.0, "state": float(p.get("contacto", 1.0))}]
    if "mesen" in groups:
        rng = np.random.default_rng(int(p.get("seed", 5))); items = []
        for c in p.get("vecinas", []):
            ph = rng.uniform(0, 6.28)
            items.append({"pos": (np.asarray(c[:3], float) + 0.15 * np.array([math.sin(t * 0.4 + ph), 0, math.cos(t * 0.3 + ph)])).tolist(),
                          "r": float(c[3]) if len(c) > 3 else 1.6, "phase": ph})
        out["mesen"] = items
    return out


def instancias_fijas(p, t, groups):
    """EP00 · marcadores estáticos en posiciones dadas (p. ej. CGP en las crestas gonadales de un corte).
    `items` [[x,y,z], ...], `r` (tamaño AMPLIADO por convención de lectura), `t_on` segundos de aparición por item
    (crecen en 0,6 s). Sin movimiento: no representa dinámica."""
    g = p.get("grupo", "pgc"); r = float(p.get("r", 0.4)); ton = p.get("t_on", [])
    items = []
    for i, c in enumerate(p.get("items", [])):
        k = _smooth((t - (float(ton[i]) if i < len(ton) else 0.0)) / 0.6)
        if k > 0.02:
            items.append({"pos": [float(x) for x in c[:3]], "r": r * k, "dir": [0.0, 1.0, 0.0], "phase": float(i)})
    return {g: items} if g in groups else {}


def gradiente_quimico(p, t, groups):
    """EP00 · MODELO ANIMAL (ratón): CGP que avanzan hacia la región de mayor concentración de una señal química
    (gradiente esquemático; molécula no especificada). Partículas `sig` más densas hacia el destino (+x), con deriva
    lenta; CGP orientadas hacia +x; mesénquima casi inmóvil. No representa el embrión humano."""
    rng = np.random.default_rng(int(p.get("seed", 9))); out = {}
    lo, hi = np.array(p.get("lo", [-40, -2, -14]), float), np.array(p.get("hi", [40, 8, 14]), float)
    if "sig" in groups:
        items = []; L = float(p.get("escala", 18.0))
        for k in range(int(p.get("n_sig", 60))):
            u = rng.uniform(0, 1); x = hi[0] + L * math.log(u * (1 - math.exp(-(hi[0] - lo[0]) / L)) + math.exp(-(hi[0] - lo[0]) / L))
            yz = rng.uniform(lo[1:], hi[1:]); ph = rng.uniform(0, 6.28)
            items.append({"pos": [x + 0.6 * math.sin(t * 0.5 + ph), yz[0] + 0.4 * math.sin(t * 0.7 + ph), yz[1]],
                          "r": float(p.get("r_sig", 0.32)), "dir": [0, 1, 0], "phase": ph})
        out["sig"] = items
    if "pgc" in groups:
        items = []; v = float(p.get("velocidad", 1.6))
        for k in range(int(p.get("n_pgc", 6))):
            x0 = lo[0] + 6 + k * 5.0 + rng.uniform(-2, 2); z = rng.uniform(-9, 9); y = rng.uniform(0.5, 3.5)
            ph = rng.uniform(0, 6.28); w = 0.25 * math.sin(t * 1.1 + ph)
            items.append({"pos": [x0 + v * t, y, z + 0.8 * math.sin(t * 0.4 + ph)], "r": float(p.get("r_pgc", 2.2)),
                          "dir": [1.0, 0.0, w], "phase": ph})
        out["pgc"] = items
    if "mesen" in groups:
        items = []
        for k in range(int(p.get("n_mesen", 10))):
            a = rng.uniform(lo, hi); ph = rng.uniform(0, 6.28)
            items.append({"pos": (a + 0.2 * np.array([math.sin(t * 0.4 + ph), 0, math.cos(t * 0.3 + ph)])).tolist(),
                          "r": float(rng.uniform(1.6, 2.2)), "phase": ph})
        out["mesen"] = items
    return out


def c1_desmetilacion(p, t, groups):
    """EP00 · C-1 en reposo con marcas de metilación (grupo `metil`) sobre la cromatina que se pierden de forma
    escalonada; queda una fracción (`residuo`, por defecto 12 %): «casi toda», no toda. Marcas = convención visual
    (no son moléculas a escala); la pérdida global de metilación en CGP humanas está medida (Tang 2015); la
    secuencia temporal animada es interpolada."""
    out = celula_c1(p, t, groups)
    if "metil" in groups:
        from .masters.ep00_activos import cromatina_puntos
        fib = cromatina_puntos(p["pos"], p.get("dir", [1, 0, 0]), float(p.get("r", 6.0)), float(p.get("fase", 1.3)),
                               int(p.get("n_fibras", 9)), int(p.get("seed_cromatina", 21)))
        rng = np.random.default_rng(int(p.get("seed", 5))); t0, t1 = p.get("ventana", [1.5, 7.0]); res = float(p.get("residuo", 0.12))
        items = []
        for f in fib:
            for q in f[1::1]:
                # todas las variables aleatorias se extraen SIEMPRE (la secuencia no depende de t: sin parpadeo)
                keep = rng.uniform() < res; toff = rng.uniform(t0, t1); jit = rng.normal(size=3) * 0.15
                k = 1.0 if keep else 1.0 - _smooth((t - toff) / 0.6)
                if k > 0.03:
                    q = np.asarray(q) + jit
                    if "plano_z" in p:  # convención de lectura: las marcas se agrupan junto al plano de corte (visibles en la sección)
                        q[2] = float(p["plano_z"]) + (q[2] - float(p["plano_z"])) * 0.12
                    items.append({"pos": q.tolist(), "r": float(p.get("r_metil", 0.34)) * k,
                                  "dir": [0, 1, 0], "phase": 0.0})
        out["metil"] = items[:150]
    return out


def ninguno(p, t, groups):
    return {}


from studio.evidence import declare as _ev, component as _co, with_components as _wc

MECHANISMS = {
    "tejido": dict(fn=tejido, groups=["epi", "mesen", "pgc", "rbc"], scale="celular/histológica",
                   description="lámina epitelial, mesénquima estrellado, CGP migrando por una ruta, eritrocitos en flujo",
                   evidence=_ev("1B", "embrionario", "humano", "especímenes fijados",
                                ["Mamsen LS et al. Int J Dev Biol 2012;56:771-778"],
                                "posiciones observadas en embriones humanos; el movimiento entre ellas es reconstruido")),
    "union_scf_kit": dict(fn=union_scf_kit, groups=["kit", "scf", "pho", "sig"], scale="molecular",
                          description="unión SCF–KIT, dimerización, autofosforilación y señal intracelular",
                          evidence=_ev("4", "estructural", "humano (proteínas)", "cristalografía in vitro",
                                       ["Yuzawa S et al. Cell 2007"],
                                       "topología cristalográfica; la secuencia temporal animada es inferida")),
    "latido": dict(fn=latido, groups=["rbc"], scale="embrionaria/orgánica",
                   description="flujo pulsátil de eritrocitos sincronizado con la operación `beat` (mismos bpm y fase)",
                   evidence=_wc(_ev("1B", "clinico", "humano", "ecografía transvaginal del primer trimestre",
                                    ["Revisión ecográfica, synapse.koreamed.org/articles/1516091459"],
                                    "reconstrucción animada; ver componentes"), [
                       _co("frecuencia ≈150 lpm", "1A", "clinico", "funcional",
                           ["Revisión ecográfica, synapse.koreamed.org/articles/1516091459"], "humano", "ecografía in vivo",
                           observed="FC ≈145-160 lpm a 7,6-8 sem EG", inferred="correspondencia EG ↔ CS16 por conversión de edad"),
                       _co("contracción rítmica de las cavidades", "1B", "clinico", "dinamica",
                           ["Revisión ecográfica, synapse.koreamed.org/articles/1516091459"], "humano", "ecografía in vivo",
                           observed="actividad cardíaca rítmica", inferred="forma de la deformación"),
                       _co("amplitud 12 % lineal", "4", "embrionario", "convencion", ["docs/studio/fase_a1/LATIDO_FUNDAMENTO.md"],
                           note="amplitud pedagógica, no medida"),
                       _co("desfases aurícula → ventrículo → tracto de salida", "4", "embrionario", "convencion",
                           ["docs/studio/fase_a1/LATIDO_FUNDAMENTO.md"], note="secuencia cualitativa; tiempos no medidos")])),
    "celula_c1": dict(fn=celula_c1, groups=["c1"], scale="celular",
                      description="CGP C-1 en primer plano: reposo (esférica) o migración (polarizada, pseudópodo frontal)",
                      evidence=_ev("4", "embrionario", "humano", "morfología en tejido fijado; dinámica inferida",
                                   ["Mamsen LS et al. Int J Dev Biol 2012;56:771-778"],
                                   "la forma migratoria se interpreta a partir de imágenes fijas; no hay registro dinámico humano"),
                      evidence_by={"reposo": _ev("1A", "embrionario", "humano", "histología de tejido fijado",
                                                 ["Mamsen LS et al. Int J Dev Biol 2012;56:771-778"],
                                                 "célula grande, redonda, núcleo grande y nucléolos prominentes (morfología)")}),
    "c1_migracion": dict(fn=c1_migracion, groups=["c1", "mesen"], scale="celular",
                         description="C-1 v2: ciclo migratorio pedagógico (polarización, protrusión, desplazamiento, retracción)",
                         evidence=_ev("4", "embrionario", "humano", "morfología en tejido fijado; dinámica reconstruida",
                                      ["Mamsen LS et al. Int J Dev Biol 2012;56:771-778"],
                                      "no existe registro dinámico de la migración de CGP humanas; el ciclo y el tipo de protrusión son convenciones")),
    "instancias_fijas": dict(fn=instancias_fijas, groups=["pgc"], scale="cualquiera",
                             description="marcadores estáticos en posiciones dadas (tamaño ampliado por convención)",
                             evidence=_ev("4", "embrionario", "humano", "localización en tejido fijado",
                                          ["Mamsen LS et al. Int J Dev Biol 2012;56:771-778"],
                                          "localización en crestas gonadales observada; número, tamaño y posición exacta son convención")),
    "gradiente_quimico": dict(fn=gradiente_quimico, groups=["sig", "pgc", "mesen"], scale="celular",
                              description="MODELO ANIMAL: CGP que avanzan hacia la región de mayor concentración de una señal química",
                              evidence=_ev("2", "experimental", "ratón", "embrión de ratón; estudios funcionales",
                                           ["Roelen BAJ, Chuva de Sousa Lopes SM. Phil Trans R Soc B 2022;377:20210259"],
                                           "guía química demostrada en modelos animales; no observada en el embrión humano; "
                                           "gradiente y molécula esquemáticos")),
    "c1_desmetilacion": dict(fn=c1_desmetilacion, groups=["c1", "metil"], scale="subcelular",
                             description="C-1 en reposo con pérdida escalonada de marcas de metilación sobre la cromatina (queda un residuo)",
                             evidence=_ev("1B", "embrionario", "humano", "secuenciación con bisulfito de CGP humanas (fetales)",
                                          ["Tang WWC et al. Cell 2015;161:1453-1467"],
                                          "pérdida global medida en CGP humanas; marcas y secuencia temporal = representación esquemática")),
    "ninguno": dict(fn=ninguno, groups=[], scale="cualquiera", description="sin instancias animadas", evidence=None),
}
