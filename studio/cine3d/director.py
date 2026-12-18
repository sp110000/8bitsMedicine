"""Lenguaje de dirección cinematográfica 3D (V8.1) — «Plan de rodaje».

Un PLAN es JSON (lo escribe ChatGPT/Claude como director) y NUNCA contiene código: sólo entidades de la
biblioteca, mecanismos registrados, cámaras, cortes, rótulos y transiciones de listas cerradas, con números
acotados. El director lo valida, informa lo que falta y lo renderiza por segmentos reanudables.

    {"engine": "cine3d", "title": "...", "look": "atlas|biolum|dramatico", "fps": 24, "size": [540, 960],
     "voice": "kokoro:em_alex", "speed": 1.0, "subtitles": true,
     "scenes": {"embrion": {"entities": [...], "detail": 0.5}},
     "shots": [{
        "id": "s1", "scene": "embrion", "dur": 4.0,
        "type": "plano_general|plano_medio|primer_plano|detalle|macro|cenital|contrapicado|subjetivo",
        "intent": "por qué existe el plano (texto libre)",
        "camera": {"move": "orbita|dolly|travelling|grua|seguimiento|fijo|ruta",
                   "target": "emb.heart" | [x,y,z] | {"follow": "pgc", "index": 0},
                   "dist": [110, 80], "yaw": [20, 60], "pitch": [10, 15], "fov": [40, 34], "roll": [0, 0],
                   "up": "dorsal_de:emb.cut_trunk" | [x,y,z], "eye": [[0, [x,y,z]], [1, [x,y,z]]],
                   "ease": "lineal|suave|entrada|salida", "handheld": 0.0},
        "cut": {"plane": "emb.cut_trunk", "offset": [40, 0]},
        "mechanism": {"type": "tejido|union_scf_kit|ninguno", "params": {...}},
        "labels": [{"text": "Cresta gonadal", "anchor": "emb.gonadal_ridge", "t": [0.2, 0.95]}],
        "caption": "texto breve", "scale_bar": "100 µm", "time_note": "tiempo comprimido",
        "narration": "locución del plano (voz Kokoro + subtítulos; si no cabe, el plano se alarga)",
        "transition_in": {"type": "corte|disolucion|fundido|zoom_a_traves", "dur": 0.6}}],
     "science": {"claims": [...], "requires": [{"entity": "embryo_cs13"}, {"anchor": "emb.gonadal_ridge"},
                                               {"mechanism": "union_scf_kit"}, {"structure": "texto"}]}}

Las coordenadas de pantalla de los rótulos se calculan con la MISMA cámara que el trazador de rayos.
"""
from __future__ import annotations
from .voice import has_narration, prepare as prepare_voice, to_srt
import copy
import hashlib
import json
import math
import os
import subprocess
import time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

from .library import compose, catalog, embryo_cut_plane, ENTITIES, LibraryError
from .looks import LOOKS, NAMES, INDEX
from .mechanisms import MECHANISMS

SHOT_TYPES = {"plano_general", "plano_medio", "primer_plano", "detalle", "macro", "cenital", "contrapicado", "subjetivo"}
MOVES = {"orbita", "dolly", "travelling", "grua", "seguimiento", "fijo", "ruta"}
EASES = {"lineal", "suave", "entrada", "salida"}
TRANSITIONS = {"corte", "disolucion", "fundido", "zoom_a_traves"}
LIMITS = {"shots": 40, "dur": 30.0, "total": 180.0, "labels": 8, "text": 64, "scenes": 12, "fps": (6, 60),
          "size": (96, 1920), "caption": 140, "narration": 600}


class PlanError(ValueError):
    pass


# ----------------------------------------------------------------------------------------- validación
def _num(x, lo, hi, what):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise PlanError(f"{what}: no es un número")
    if not math.isfinite(v) or v < lo or v > hi:
        raise PlanError(f"{what}: {v} fuera de [{lo}, {hi}]")
    return v


def _txt(s, n, what):
    if not isinstance(s, str):
        raise PlanError(f"{what}: debe ser texto")
    if len(s) > n:
        raise PlanError(f"{what}: más de {n} caracteres")
    return s


def validate(plan):
    """Valida estructura, listas cerradas y límites. Devuelve (plan_normalizado, informe).
    El informe enumera capacidades faltantes sin sustituirlas."""
    if not isinstance(plan, dict) or plan.get("engine") != "cine3d":
        raise PlanError("el plan debe ser un objeto con engine='cine3d'")
    P = copy.deepcopy(plan)
    if P.get("look", "atlas") not in LOOKS:
        raise PlanError(f"look desconocido (disponibles: {sorted(LOOKS)})")
    P["fps"] = int(_num(P.get("fps", 24), *LIMITS["fps"], "fps"))
    sz = P.get("size", [540, 960])
    P["size"] = [int(_num(sz[0], *LIMITS["size"], "ancho")), int(_num(sz[1], *LIMITS["size"], "alto"))]
    if "upscale" in P:  # Fase A.5: factor entero de escalado final (vecino más próximo)
        P["upscale"] = int(_num(P["upscale"], 1, 8, "upscale"))
    scenes = P.get("scenes") or {}
    if not scenes or len(scenes) > LIMITS["scenes"]:
        raise PlanError("el plan necesita 1–12 escenas")
    missing, anchors_by_scene = [], {}
    for name, sc in scenes.items():
        _txt(name, 40, "nombre de escena")
        try:
            _, A, _ = compose(sc)
        except LibraryError as e:
            missing.append({"escena": name, "falta": str(e)}); A = {}
        anchors_by_scene[name] = A
        if "render" in sc:  # Fase A.4 · opciones de render opt-in de la escena (multicapa, revelación selectiva)
            ro = sc["render"]
            if not isinstance(ro, dict) or set(ro) - RENDER_KEYS:
                raise PlanError(f"escena {name}.render: claves válidas {', '.join(sorted(RENDER_KEYS))}")
            _num(ro.get("layers", 1), 1, 4, f"escena {name}.render.layers")
            from .looks import INDEX as _IX
            for k in ("band", "cut_ao", "cut_l", "lift"):
                if k in ro: _num(ro[k], 0, 50, f"escena {name}.render.{k}")
            for mname, v in (ro.get("hist") or {}).items():
                _num(v, 0, 20, f"escena {name}.render.hist.{mname}")
            for mname in list((ro.get("trans") or {})) + list((ro.get("hist") or {})) + [ro.get(k) for k in ("focus", "envelope") if ro.get(k)] + \
                    [x for kv in (ro.get("inner") or {}).items() for x in kv]:
                if mname not in _IX:
                    raise PlanError(f"escena {name}.render: material '{mname}' no existe")
        if "detail" in sc:
            _num(sc["detail"], 0, 4, f"{name}.detail")
    shots = P.get("shots") or []
    if not shots or len(shots) > LIMITS["shots"]:
        raise PlanError("el plan necesita 1–40 planos")
    total = 0.0
    for i, s in enumerate(shots):
        w = f"plano {s.get('id', i)}"
        if s.get("scene") not in scenes:
            raise PlanError(f"{w}: escena '{s.get('scene')}' no definida")
        s["dur"] = _num(s.get("dur", 3), 0.3, LIMITS["dur"], f"{w}.dur"); total += s["dur"]
        if s.get("type", "plano_medio") not in SHOT_TYPES:
            raise PlanError(f"{w}: tipo de plano desconocido ({sorted(SHOT_TYPES)})")
        cam = s.setdefault("camera", {})
        if cam.get("move", "fijo") not in MOVES:
            raise PlanError(f"{w}: movimiento de cámara desconocido ({sorted(MOVES)})")
        if cam.get("ease", "suave") not in EASES:
            raise PlanError(f"{w}: curva desconocida ({sorted(EASES)})")
        for k, (lo, hi) in {"dist": (0.5, 2000), "yaw": (-1080, 1080), "pitch": (-89, 89), "fov": (5, 120),
                            "roll": (-180, 180), "handheld": (0, 1)}.items():
            if k in cam:
                v = cam[k] if isinstance(cam[k], list) else [cam[k]]
                if not 1 <= len(v) <= 8:
                    raise PlanError(f"{w}.camera.{k}: 1–8 valores")
                [_num(x, lo, hi, f"{w}.camera.{k}") for x in v]
        A = anchors_by_scene.get(s["scene"], {})
        tg = cam.get("target", [0, 0, 0])
        if isinstance(tg, str) and tg not in A:
            missing.append({"plano": s.get("id", i), "falta": f"ancla '{tg}' no existe en la escena"})
        if isinstance(tg, dict) and "follow" not in tg:
            raise PlanError(f"{w}.camera.target: objeto sin 'follow'")
        if "cut" in s:
            pl = s["cut"].get("plane")
            if "normal" in s["cut"]:
                nv = s["cut"]["normal"]
                if not (isinstance(nv, list) and len(nv) == 3):
                    raise PlanError(f"{w}.cut.normal: [x,y,z]")
                [_num(x, -1, 1, f"{w}.cut.normal") for x in nv]; _num(s["cut"].get("w", 0), -1e4, 1e4, f"{w}.cut.w")
                if sum(float(x) ** 2 for x in nv) < 1e-6:
                    raise PlanError(f"{w}.cut.normal nula")
            off = s["cut"].get("offset", 0)
            [_num(x, -1e4, 1e4, f"{w}.cut.offset") for x in (off if isinstance(off, list) else [off])]
            if "normal" in s["cut"]:
                pass
            elif pl not in A:
                missing.append({"plano": s.get("id", i), "falta": f"plano de corte '{pl}' no existe"})
        mech = (s.get("mechanism") or {}).get("type", "ninguno")
        if mech not in MECHANISMS:
            missing.append({"plano": s.get("id", i), "falta": f"mecanismo '{mech}' no implementado"})
        elif "evidence" in s or P.get("evidence_required") or "time_scale" in (s.get("mechanism") or {}).get("params", {}):
            # Fase A: una animación no puede transmitir más certeza que su fuente (studio/evidence.py)
            from studio import evidence
            mp = (s.get("mechanism") or {}).get("params", {})
            decl = MECHANISMS[mech].get("evidence_by", {}).get(str(mp.get("estado")), MECHANISMS[mech].get("evidence"))
            errs = evidence.check_shot(s, decl, bool(P.get("evidence_required")))
            if errs:
                raise PlanError(f"{w}: evidencia — " + "; ".join(errs))
        if "scale_bar_mm" in s:
            _num(s["scale_bar_mm"], 0.001, 1000, f"{w}.scale_bar_mm")
            if not any(str(k).endswith("mm_per_unit") for k in A):
                missing.append({"plano": s.get("id", i), "falta": "barra de escala calibrada sin entidad con `mm_per_unit`"})
        labels = s.get("labels", [])
        if len(labels) > LIMITS["labels"]:
            raise PlanError(f"{w}: máximo {LIMITS['labels']} rótulos")
        for lb in labels:
            _txt(lb.get("text", ""), LIMITS["text"], f"{w}.label")
            an = lb.get("anchor")
            if isinstance(an, str) and an not in A:
                missing.append({"plano": s.get("id", i), "falta": f"rótulo '{lb.get('text')}': ancla '{an}' no existe"})
        if "narration" in s:
            _txt(s["narration"], LIMITS["narration"], f"{w}.narration")
        for k in ("title", "placeholder"):  # EP00: título académico / tarjeta de previsualización (recurso pendiente)
            if k in s:
                _txt(s[k], 200, f"{w}.{k}")
        for k in ("caption", "scale_bar", "time_note", "intent"):
            if k in s:
                _txt(s[k], 400 if k == "intent" else LIMITS["caption"], f"{w}.{k}")
        if "reuso" in s:  # principio de originalidad: reutilizar un plano de otro episodio exige razón pedagógica explícita
            ru = s["reuso"]
            if not isinstance(ru, dict) or not str(ru.get("de", "")).strip() or not str(ru.get("razon", "")).strip():
                raise PlanError(f"{w}.reuso: requiere {{'de': plano de origen, 'razon': recapitulación | comparación científica | …}}")
            _txt(ru["razon"], 300, f"{w}.reuso.razon")
        if "animate" in s:  # Fase A.6
            an = s["animate"]
            if not isinstance(an, dict):
                raise PlanError(f"{w}.animate: objeto")
            from .looks import INDEX as _IX
            for k, v in an.items():
                if k == "ease":
                    if v not in EASES: raise PlanError(f"{w}.animate.ease desconocida")
                    continue
                if k.startswith("trans."):
                    mn = k[6:]
                    if mn not in _IX or mn not in ((scenes[s["scene"]].get("render") or {}).get("trans") or {}):
                        raise PlanError(f"{w}.animate.{k}: material no declarado translúcido en la escena")
                elif k not in ("key_i", "fill_i", "rim_i", "ambient", "lift", "dim", "ghost", "band"):
                    raise PlanError(f"{w}.animate: clave '{k}' no válida")
                vv = v if isinstance(v, list) else [v]
                if not 1 <= len(vv) <= 8: raise PlanError(f"{w}.animate.{k}: 1–8 valores")
                [_num(x, 0, 4, f"{w}.animate.{k}") for x in vv]
        lt = s.get("lighting") or {}
        if lt.get("key", "mundo") not in ("mundo", "camara"):
            raise PlanError(f"{w}.lighting.key: mundo | camara")
        tr = s.get("transition_in") or {"type": "corte"}
        if tr.get("type") not in TRANSITIONS:
            raise PlanError(f"{w}: transición desconocida ({sorted(TRANSITIONS)})")
        _num(tr.get("dur", 0.5), 0, 3, f"{w}.transition_in.dur")
    if total > LIMITS["total"]:
        raise PlanError(f"duración total {total:.1f} s > {LIMITS['total']} s")
    if "voice" in P:
        from studio.tts import VOICES
        if P["voice"] not in VOICES:
            raise PlanError(f"voz desconocida (disponibles: {sorted(VOICES)})")
    if "speed" in P:
        P["speed"] = _num(P["speed"], 0.7, 1.3, "speed")
    if not isinstance(P.get("subtitles", True), bool):
        raise PlanError("subtitles: true | false")
    if "brand" in P:
        from studio import brand
        try:
            brand.config(P["brand"])
        except brand.BrandError as e:
            raise PlanError(f"brand: {e}")
    sci = P.get("science") or {}
    for r in sci.get("requires", []):
        if "entity" in r and r["entity"] not in ENTITIES:
            missing.append({"ciencia": r, "falta": f"entidad '{r['entity']}' no existe en la biblioteca"})
        if "mechanism" in r and r["mechanism"] not in MECHANISMS:
            missing.append({"ciencia": r, "falta": f"mecanismo '{r['mechanism']}' no implementado"})
        if "anchor" in r and not any(r["anchor"] in A for A in anchors_by_scene.values()):
            missing.append({"ciencia": r, "falta": f"estructura/ancla '{r['anchor']}' no modelada"})
        if "structure" in r:  # texto libre: se declara como pendiente de modelar, nunca se sustituye
            missing.append({"ciencia": r, "falta": f"estructura '{r['structure']}' sin entidad asociada (pendiente de modelar)"})
    for c in sci.get("claims", []):
        if not c.get("refs"):
            missing.append({"ciencia": c.get("id"), "falta": "afirmación sin referencia"})
    report = {"duration": round(total, 2), "shots": len(shots), "scenes": sorted(scenes),
              "narrated_shots": sum(1 for x in shots if x.get("narration")),
              "missing_capabilities": missing, "complete": not missing,
              "library": {k: v for k, v in catalog().items() if k in ("by_scale", "missing_by_scale")}}
    report["ritmo"] = ritmo([{"id": x.get("id"), "dur": float(x.get("dur", 0)), "justificacion": x.get("justificacion") or x.get("intent")}
                             for x in shots])
    return P, report


def ritmo(planos, objetivo=4.5, lo=3.0, hi=8.0):
    """Ritmo documental de COMPRENSIÓN (directriz del director 2026-12-18, sustituye a 1,5–3 s): cada plano dura lo
    necesario para que un espectador atento lo entienda. Mínimo 3 s; texto en pantalla: 2 s + 1 s por cada 2,5 palabras;
    más de 8 s exige justificación. Media orientativa 4,5 s."""
    d = [p["dur"] for p in planos] or [0.0]
    minimo = {p["id"]: max(lo, 2.0 + len(str(p.get("texto", "")).split()) / 2.5) for p in planos}
    largos = [p["id"] for p in planos if p["dur"] > hi and not p.get("justificacion")]
    cortos = [p["id"] for p in planos if p["dur"] < minimo[p["id"]]]
    return {"planos": len(planos), "media_s": round(sum(d) / len(d), 2), "objetivo_s": objetivo,
            "largos_sin_justificar": largos, "cortos": cortos, "cumple": not largos and not cortos}


# ----------------------------------------------------------------------------------------- cámara
def _ease(u, kind):
    u = min(1.0, max(0.0, u))
    if kind == "lineal": return u
    if kind == "entrada": return u * u
    if kind == "salida": return 1 - (1 - u) ** 2
    return u * u * (3 - 2 * u)


def _track(v, u):
    """Valor escalar animado: número fijo o lista de claves equiespaciadas."""
    if not isinstance(v, list): return float(v)
    if len(v) == 1: return float(v[0])
    x = u * (len(v) - 1); i = min(int(x), len(v) - 2); f = x - i
    return float(v[i]) * (1 - f) + float(v[i + 1]) * f


def _resolve(target, A, inst):
    if isinstance(target, str):
        v = A.get(target); return np.zeros(3) if v is None or not hasattr(v, "__len__") else np.asarray(v, float)
    if isinstance(target, dict):
        items = inst.get(target["follow"], [])
        if not items: return np.zeros(3)
        it = items[min(int(target.get("index", 0)), len(items) - 1)]
        return np.asarray(it["pos"], float) + np.asarray(target.get("offset", [0, 0, 0]), float)
    return np.asarray(target, float)


def camera_at(cam, u, A, inst, t_abs=0.0):
    """→ (eye, target, fov, roll, up) para la fracción u del plano."""
    e = _ease(u, cam.get("ease", "suave"))
    tgt = _resolve(cam.get("target", [0, 0, 0]), A, inst)
    fov = _track(cam.get("fov", 40), e); roll = math.radians(_track(cam.get("roll", 0), e))
    up = cam.get("up", [0, 1, 0])
    if isinstance(up, str) and up.startswith("dorsal_de:"):
        c = A.get(up.split(":", 1)[1], {})
        th = math.radians(c.get("theta", -35)) if isinstance(c, dict) else 0.0
        up = [math.cos(th), math.sin(th), 0.0]
    up = np.asarray(up, float)
    if cam.get("move") == "ruta" and cam.get("eye"):
        keys = cam["eye"]; ts = [k[0] for k in keys]; ps = np.array([k[1] for k in keys], float)
        eye = np.array([np.interp(e, ts, ps[:, j]) for j in range(3)])
    else:
        d = _track(cam.get("dist", 100), e); yaw = math.radians(_track(cam.get("yaw", 0), e))
        pit = math.radians(_track(cam.get("pitch", 0), e))
        if np.allclose(up, [0, 1, 0]):
            eye = tgt + d * np.array([math.sin(yaw) * math.cos(pit), math.sin(pit), math.cos(yaw) * math.cos(pit)])
        else:  # órbita en el marco del «arriba» del plano (p. ej. dorsal en un corte transversal)
            n = cam.get("axis")
            if isinstance(n, str) and n.startswith("normal_de:"):
                c = A.get(n.split(":", 1)[1], {}); th = math.radians(c.get("theta", -35) if isinstance(c, dict) else -35)
                n = [math.sin(th), -math.cos(th), 0.0]
            fwd = np.asarray(n, float) if n is not None else np.cross(up, [0, 0, 1.0])
            fwd /= np.linalg.norm(fwd); side = np.cross(up, fwd)
            eye = tgt + d * (math.cos(pit) * (math.cos(yaw) * fwd + math.sin(yaw) * side) + math.sin(pit) * up)
    hh = float(cam.get("handheld", 0.0))
    if hh > 0:  # cámara en mano: ruido suave determinista (no aleatorio por fotograma)
        w = np.array([math.sin(t_abs * 1.3) + 0.5 * math.sin(t_abs * 3.1), math.sin(t_abs * 1.1 + 2) + 0.4 * math.sin(t_abs * 2.7),
                      math.sin(t_abs * 0.9 + 4)])
        eye = eye + w * hh * 0.012 * np.linalg.norm(eye - tgt)
    return eye, tgt, fov, roll, up


def project(P, eye, tgt, fov, roll, up, W, H):
    """Proyección idéntica a la del shader → (x, y) en píxeles (origen arriba-izquierda) o None."""
    fw = tgt - eye; fw = fw / np.linalg.norm(fw)
    r0 = np.cross(fw, up / np.linalg.norm(up)); r0 /= np.linalg.norm(r0); u0 = np.cross(r0, fw)
    rt = math.cos(roll) * r0 + math.sin(roll) * u0; u2 = math.cos(roll) * u0 - math.sin(roll) * r0
    d = np.asarray(P, float) - eye; z = d @ fw
    if z <= 0.1: return None
    f = 1.0 / math.tan(math.radians(fov) / 2)
    qx, qy = f * (d @ rt) / z, f * (d @ u2) / z
    return W / 2 + qx * H / 2, H / 2 - qy * H / 2


# ----------------------------------------------------------------------------------------- composición 2D
_B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 + 1 / 32


def _bayer(h, w, cell=2):
    b = np.kron(_B4, np.ones((cell, cell), np.float32))
    return np.tile(b, (h // b.shape[0] + 1, w // b.shape[1] + 1))[:h, :w]


def dissolve(a, b, k, cell=2):
    """Disolución por tramado ordenado (no mezcla de color): conserva la paleta y la nitidez del píxel."""
    m = _bayer(a.shape[0], a.shape[1], cell) < k
    out = a.copy(); out[m] = b[m]; return out


def zoom_nn(img, z, center=None):
    """Zoom entero-friendly por vecino más próximo alrededor de un centro (transición multiescala)."""
    h, w = img.shape[:2]; cx, cy = center if center is not None else (w / 2, h / 2)
    ys = np.clip(((np.arange(h) - h / 2) / z + cy).astype(int), 0, h - 1)
    xs = np.clip(((np.arange(w) - w / 2) / z + cx).astype(int), 0, w - 1)
    return img[ys][:, xs]


def layout_labels(items, W, H, measure, lh, reserved=(), safe=None, gap=10):
    """Fase A.1 · disposición reutilizable de rótulos sin colisiones.
    items: [(texto, (x, y))] con el punto EXACTO de la estructura. Para cada rótulo prueba posiciones candidatas
    (8 direcciones × 4 distancias) y elige la de menor coste (longitud de la línea + cruces) que: no solapa otros
    rótulos ni zonas reservadas (con separación mínima `gap`), queda dentro de la zona segura y no tapa los puntos
    de anclaje de los demás. Devuelve [(texto, ancla, caja(x0,y0,x1,y1), extremo_de_línea)] o caja None si no cabe."""
    sx0, sy0, sx1, sy1 = safe or (int(W * 0.04), int(H * 0.08), int(W * 0.96), int(H * 0.84))
    boxes = [tuple(b) for b in reserved]; placed = []; anchors = [p for _, p in items]
    order = sorted(range(len(items)), key=lambda i: anchors[i][1])
    out = [None] * len(items)
    def hit(b):
        return any(not (b[2] + gap <= o[0] or b[0] - gap >= o[2] or b[3] + gap <= o[1] or b[1] - gap >= o[3]) for o in boxes)
    def covers(b, me):
        return any(b[0] - 4 <= ax <= b[2] + 4 and b[1] - 4 <= ay <= b[3] + 4 for j, (ax, ay) in enumerate(anchors) if j != me)
    def cross(a0, a1, lines):
        def ccw(A, B, C): return (C[1] - A[1]) * (B[0] - A[0]) > (B[1] - A[1]) * (C[0] - A[0])
        return sum(1 for (b0, b1) in lines if ccw(a0, b0, b1) != ccw(a1, b0, b1) and ccw(a0, a1, b0) != ccw(a0, a1, b1))
    lines = []
    for i in order:
        txt, (x, y) = items[i]; tw = measure(txt) + 24; best = None
        for dist in (70, 120, 180, 260):
            for ang in (-30, -150, 30, 150, -60, -120, 60, 120, 0, 180):
                a = math.radians(ang); ex, ey = x + dist * math.cos(a), y + dist * math.sin(a)
                bx0 = ex if math.cos(a) >= 0 else ex - tw
                b = (bx0, ey - lh / 2, bx0 + tw, ey + lh / 2)
                if b[0] < sx0 or b[2] > sx1 or b[1] < sy0 or b[3] > sy1 or hit(b) or covers(b, i):
                    continue
                end = (b[0] if math.cos(a) >= 0 else b[2], ey)
                cost = dist + 400 * cross((x, y), end, lines)
                if best is None or cost < best[0]:
                    best = (cost, b, end)
            if best and best[0] < 1000:
                break
        if best:
            boxes.append(best[1]); lines.append(((x, y), best[2])); out[i] = (txt, (x, y), best[1], best[2])
        else:
            out[i] = (txt, (x, y), None, None)
    return out


# Fase A.4/A.5 · opciones de render de escena (todas opt-in)
RENDER_KEYS = {"layers", "trans", "focus", "inner", "tau", "ghost", "dim", "band", "envelope", "cut_ao", "cut_l", "lift", "hist"}


PAUSA_ROTULOS, PASO_ROTULOS, FUNDIDO_ROTULOS = 0.45, 0.40, 0.30  # s (norma BySP: rótulos sólo con el plano en reposo)


def _ventana(s, i, lb):
    """Ventana [t0, t1] (fracción del plano) de un rótulo. Con `reposo` (fracción en que termina el movimiento de cámara),
    los rótulos aparecen tras una pausa y de forma secuencial, y permanecen hasta el final del plano."""
    if not s.get("reposo"): return lb.get("t", [0.0, 1.0])
    return [s["reposo"] + (PAUSA_ROTULOS + PASO_ROTULOS * i) / s["dur"], 1.0]


def overlay(img, shot, u, labels_px, k=2, alpha=1.0, subtitle=None, reserved=None):
    """Rótulos, barra de escala, nota temporal y subtítulo a resolución final (×k), con tipografía nítida."""
    from studio.engine.render import font
    H, W = img.shape[0] * k, img.shape[1] * k
    im = Image.fromarray(img).resize((W, H), Image.LANCZOS if shot.get("_rotulado") else Image.NEAREST)
    if shot.get("_limpio") is not None: shot["_limpio"].append(np.asarray(im))  # máster sin texto (misma pasada)
    d = ImageDraw.Draw(im); d.fontmode = "1"
    if subtitle:  # independiente del fundido de rótulos: la voz no se interrumpe en las transiciones
        from studio.engine.render import wrap
        fsub = font("bold", max(16, int(W * 0.03)))
        lines = wrap(subtitle, fsub, W - W // 8)[:3]; lh = int(fsub.size * 1.3)
        y = int(H * 0.80) - len(lines) * lh // 2
        for i, ln in enumerate(lines):
            tw = fsub.getlength(ln)
            d.text(((W - tw) / 2, y + i * lh), ln, font=fsub, fill=(250, 244, 230), stroke_width=max(2, W // 360),
                   stroke_fill=(8, 6, 18))
    if shot.get("_rotulado") == "bysp":  # formato aprobado: minúsculas, una familia, líneas finas, sin cajas ni distintivos
        from . import anotaciones as an
        vis = [(t, (p[0] * k, p[1] * k)) for (t, p, t0, t1) in labels_px if p is not None and t0 <= u <= t1] if alpha > 0.02 else []
        bar = (shot["_bar_px"] * k, f"{shot['scale_bar_mm']:g} mm".replace(".", ",")) if shot.get("_bar_px") else None
        if shot.get("reposo") and alpha > 0.02:  # todos los rótulos dispuestos a la vez (posiciones estables); alfa secuencial
            todos = [(t_, (p_[0] * k, p_[1] * k), max(0.0, min(1.0, (u - t0_) * shot["dur"] / FUNDIDO_ROTULOS)))
                     for (t_, p_, t0_, t1_) in labels_px if p_ is not None and u <= t1_]
            out = an.draw(np.asarray(im), todos if any(x[2] > 0 for x in todos) else [], scale=bar, alpha=max(alpha, 0.0)) \
                if (todos or bar) else np.asarray(im)
        else:
            out = an.draw(np.asarray(im), vis, scale=bar, alpha=max(alpha, 0.0)) if (vis or bar) else np.asarray(im)
        notas = [x for x in (shot.get("caption"), shot.get("time_note")) if x]
        if notas:  # leyenda superior discreta (la evidencia queda en metadatos, no en pantalla)
            lay = an._layer(W, H); dd = ImageDraw.Draw(lay); f = an.font(W * 0.03)
            from studio.engine.render import wrap
            lineas = [l for x in notas for l in wrap(an.minus(x), f, int(W * 0.86))]
            for i, x in enumerate(lineas):
                dd.text((W * 0.07, H * 0.06 + i * f.size * 1.45), x, font=f, fill=an.INK + (int(225 * max(alpha, 0.3)),))
            out = np.asarray(an._composite(out, lay))
        return out
    if alpha <= 0.02: return np.asarray(im)
    movil = shot.get("label_style") == "movil"  # EP00: tipografía proporcional al ancho, legible en móvil (opt-in)
    fl, fs = (font("bold", int(W * 0.036)), font("reg", int(W * 0.03))) if movil else (font("bold", 26), font("reg", 22))
    ink, shade, accent = (244, 236, 222), (8, 6, 18), (255, 214, 120)
    boxes = [tuple(reserved)] if reserved else []  # marca de agua: los rótulos se apartan de ella
    if shot.get("label_style") in ("v2", "movil"):  # Fase A.1: rótulos legibles en móvil, sin colisiones (opcional por plano)
        fl2 = font("bold", int(W * 0.042)) if movil else font("bold", max(22, int(W * 0.034))); lh = int(fl2.size * 1.5)
        vis = [(t, (p[0] * k, p[1] * k)) for (t, p, t0, t1) in labels_px if p is not None and t0 <= u <= t1
               and 0 <= p[0] * k < W and 0 <= p[1] * k < H]
        for txt, (x, y), b, end in layout_labels(vis, W, H, fl2.getlength, lh, boxes):
            if b is None: continue
            d.line([(x, y), end], fill=shade, width=6); d.line([(x, y), end], fill=accent, width=2)
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=accent, outline=shade, width=2)
            d.rectangle(b, fill=(14, 10, 28), outline=accent, width=2)
            d.text((b[0] + 12, b[1] + (lh - fl2.size) / 2 - 2), txt, font=fl2, fill=ink)
        labels_px = []
    for (txt, p, t0, t1) in labels_px:
        if p is None or not (t0 <= u <= t1): continue
        x, y = p[0] * k, p[1] * k
        if not (0 <= x < W and 0 <= y < H): continue
        side = 1 if x < W * 0.55 else -1
        lx, ly = x + side * 70, y - 54
        tw = fl.getlength(txt); bx = lx if side > 0 else lx - tw - 16
        bx = min(max(bx, 12), W - tw - 28)
        for _ in range(12):  # evita solapes: desplaza la etiqueta hacia fuera del sujeto
            hit = [b for b in boxes if not (bx + tw + 18 < b[0] or bx - 2 > b[2] or ly + 36 < b[1] or ly - 4 > b[3])]
            if not hit: break
            ly = (max(b[3] for b in hit) + 10) if y >= H * 0.4 else (min(b[1] for b in hit) - 46)
        boxes.append((bx - 2, ly - 4, bx + tw + 18, ly + 36))
        d.line([(x, y), (lx, ly + 18)], fill=shade, width=6); d.line([(x, y), (lx, ly + 18)], fill=accent, width=2)
        d.rectangle([x - 5, y - 5, x + 5, y + 5], fill=accent, outline=shade, width=2)
        d.rectangle([bx - 2, ly - 4, bx + tw + 18, ly + 36], fill=(14, 10, 28), outline=accent, width=2)
        d.text((bx + 8, ly), txt, font=fl, fill=ink)
    y0 = H - 150
    if shot.get("caption"):
        from studio.engine.render import wrap
        lines = wrap(shot["caption"], fl, W - 80)[:3]; cl = int(fl.size * 1.38) if movil else 36
        for i, ln in enumerate(lines):
            d.text((40 + 2, 96 + i * cl + 2), ln, font=fl, fill=shade); d.text((40, 96 + i * cl), ln, font=fl, fill=ink)
    if shot.get("scale_bar"):
        d.rectangle([40, y0, 200, y0 + 10], fill=ink, outline=shade, width=2)
        d.text((40, y0 + 18), shot["scale_bar"], font=fs, fill=ink)
    if shot.get("time_note"):
        tw = fs.getlength(shot["time_note"])
        d.text((W - 40 - tw, y0 + 18), shot["time_note"], font=fs, fill=accent)
    if shot.get("_bar_px"):  # Fase A: barra calibrada (longitud real) en lugar del rectángulo fijo
        bl = int(round(shot["_bar_px"] * k)); yb = y0 - 46
        d.rectangle([40, yb, 40 + max(bl, 2), yb + 6], fill=ink, outline=shade, width=1)
        mm = shot["scale_bar_mm"]; d.text((40, yb + 10), f"{mm:g} mm".replace(".", ","), font=fs, fill=ink)
    if shot.get("evidence"):  # Fase A: distintivo del registro de evidencia
        from studio.evidence import badge
        fe = font("reg", int(W * 0.026) if movil else 20); txt = badge(shot["evidence"]); tw = fe.getlength(txt)
        if movil: y0 -= int(W * 0.012)
        d.text((W - 40 - tw + 1, y0 - 34 + 1), txt, font=fe, fill=shade); d.text((W - 40 - tw, y0 - 34), txt, font=fe, fill=(200, 210, 236))
    return np.asarray(im)


CARD_BG = (16, 20, 44)


def card_text(img, shot, ts):
    """EP00 · texto centrado a resolución final: `placeholder` (aviso de previsualización, fijo) o `title`
    (título académico: aparece y desaparece con fundido de 0,6 s). Es apertura NARRATIVA, no identidad corporativa."""
    from studio.engine.render import font, wrap
    im = Image.fromarray(img); d = ImageDraw.Draw(im); d.fontmode = "1"; W, H = im.size
    if shot.get("placeholder"):
        f = font("bold", int(W * 0.04)); lines = wrap(shot["placeholder"], f, int(W * 0.8))[:6]; lh = int(f.size * 1.4)
        y = H // 2 - len(lines) * lh // 2; col = (190, 200, 228)
        d.rectangle([W * 0.06, y - lh, W * 0.94, y + len(lines) * lh + lh // 2], outline=(120, 130, 170), width=max(2, W // 400))
    else:
        f = font("bold", int(W * 0.06)); lines = wrap(shot["title"], f, int(W * 0.84))[:4]; lh = int(f.size * 1.3)
        a = min(1.0, ts / 0.6, max(0.0, (shot["dur"] - ts) / 0.6)); y = int(H * 0.42) - len(lines) * lh // 2
        col = tuple(int(c * a) for c in (244, 236, 222))
    for i, ln in enumerate(lines):
        tw = f.getlength(ln); d.text(((W - tw) / 2, y + i * lh), ln, font=f, fill=col)
    return np.asarray(im)


# ----------------------------------------------------------------------------------------- render
class Director:
    def __init__(self, plan, look=None, ss=2, size=None, fps=None, steps=110):
        self._bar_px = {}
        self.plan, self.report = validate(plan)
        if look: self.plan["look"] = look
        if size: self.plan["size"] = list(size)
        if fps: self.plan["fps"] = int(fps)
        self.ss, self.steps = ss, steps
        self._scenes = {}; self._rend = {}; self.cues = []; self.text_track = []

    def scene(self, name):
        if name not in self._scenes:
            self._scenes[name] = compose(self.plan["scenes"][name])
        return self._scenes[name]

    def renderer(self, name, look):
        key = (name, look)
        if key not in self._rend:
            from .renderer import Renderer3D
            root = self.scene(name)[0]; w, h = self.plan["size"]
            ro = self.plan["scenes"][name].get("render") or {}  # Fase A.4: multicapa opt-in por escena
            kw = {"layers": int(ro.get("layers", 1)), "trans_override": ro.get("trans"), "inner": ro.get("inner"),
                  "focus": ro.get("focus"), "envelope": ro.get("envelope"),
                  **{k: float(ro[k]) for k in ("tau", "ghost", "dim", "band", "cut_ao", "cut_l", "lift") if k in ro}} if ro else {}
            if ro.get("hist"): kw["hist"] = ro["hist"]  # EP00 v3: textura histológica (sólo look documental)
            self._rend[key] = Renderer3D(root, w, h, look, ss=self.ss, steps=self.steps, **kw)
        return self._rend[key]

    def timeline(self):
        t, out = 0.0, []
        for s in self.plan["shots"]:
            out.append((t, t + s["dur"], s)); t += s["dur"]
        return out, t

    def _shot_frame(self, s, ts, look):
        fps = self.plan["fps"]; r = s.get("reposo")
        kb = int(round(min(ts / (r * s["dur"]), 1.0) * (s["dur"] * fps - 1))) if r else int(round(ts * fps))
        bl = _blender_frame(self.plan, s, kb)
        if bl:  # Blender Cycles (renderizador complementario): imagen + anclas NIH proyectadas; mismo overlay del motor
            W, H = self.plan["size"]; img = np.asarray(Image.open(bl[0]).convert("RGB").resize((W, H), Image.LANCZOS))
            J = json.loads(bl[1].read_text(encoding="utf-8")) if bl[1].exists() else {}
            labels = [(lb["text"], (J[k][0] * W, J[k][1] * H) if (k := lb["anchor"].split(".")[-1]) in J else None,
                       *_ventana(s, i, lb)) for i, lb in enumerate(s.get("labels", []))]
            if "scale_bar_mm" in s and J.get("px_por_mm_x"): self._bar_px[s["id"]] = float(s["scale_bar_mm"]) * J["px_por_mm_x"] * W
            return img, labels
        """Fotograma de un plano en su tiempo local ts (puede exceder dur: continuidad para transiciones)."""
        if s.get("placeholder"):  # EP00: recurso inexistente → tarjeta neutra rotulada, nunca una imagen que lo aparente
            W, H = self.plan["size"]; return np.zeros((H, W, 3), np.uint8) + np.array(CARD_BG, np.uint8), []
        name = s["scene"]; root, A, _ = self.scene(name); R = self.renderer(name, s.get("look", look))
        u = ts / s["dur"]; mech = s.get("mechanism") or {"type": "ninguno"}
        m = MECHANISMS[mech["type"]]
        inst = m["fn"](mech.get("params", {}), ts, set(R.groups))
        for g in R.groups:
            R.set_instances(g, inst.get(g, []))
        eye, tgt, fov, roll, up = camera_at(s["camera"], min(u / s["reposo"], 1.0) if s.get("reposo") else min(u, 1.15), A, inst, ts)
        cut = None
        if "cut" in s:
            c = s["cut"]; off = _track(c.get("offset", 0), _ease(min(u / s["reposo"] if s.get("reposo") else u, 1.0), c.get("ease", "suave")))
            if "normal" in c:  # corte genérico: se elimina lo que queda del lado de la normal (dot(p,n) > w + offset)
                nrm = np.asarray(c["normal"], float); nrm /= np.linalg.norm(nrm)
                cut = [*nrm.tolist(), float(c.get("w", 0.0)) + off]
                if "sphere" in c:  # Fase A.4: corte local (centro: ancla o [x,y,z]; radio) — sólo en escenas multicapa
                    sp = c["sphere"]; cc = _resolve(sp["center"], A, inst)
                    cut += [*np.asarray(cc, float).tolist(), float(sp["r"])]
            else:
                pl = A.get(c["plane"], {"theta": -35.0})
                cut = embryo_cut_plane({"R": A.get(c["plane"].split(".")[0] + ".R", 16.0)}, pl.get("theta", -35.0), off)[0]
        sc = self.plan["scenes"][name]
        self._animate(R, s, u)  # A.6: pistas de uniformes por plano (luz, transparencia, revelado), opt-in
        key = None
        if (s.get("lighting") or {}).get("key") == "camara" or LOOKS[s.get("look", look)].get("camera_key"):  # luz clave ligada a la cámara (arriba-izquierda, ¾ frontal)
            fw = (tgt - eye) / np.linalg.norm(tgt - eye); rt = np.cross(fw, up / np.linalg.norm(up)); rt /= np.linalg.norm(rt)
            u2 = np.cross(rt, fw); key = (-fw * 0.8 + u2 * 0.75 - rt * 0.55).tolist()
        img = R.render(ts, eye.tolist(), tgt.tolist(), fov=fov, roll=roll, cut=cut, up=up.tolist(),
                       detail=float(sc.get("detail", 0.5)), fog=sc.get("fog"), key=key)
        W, H = self.plan["size"]; labels = []
        for i, lb in enumerate(s.get("labels", [])):
            an = lb.get("anchor")
            P = _resolve(an, A, inst) if an is not None else None
            labels.append((lb["text"], project(P, eye, tgt, fov, roll, up, W, H) if P is not None else None,
                           *_ventana(s, i, lb)))
        mpu = next((v for k, v in A.items() if str(k).endswith("mm_per_unit")), None)
        if "scale_bar_mm" in s and mpu:  # barra calibrada: longitud real proyectada en el blanco
            fw = (tgt - eye) / np.linalg.norm(tgt - eye); rt = np.cross(fw, up / np.linalg.norm(up)); rt /= np.linalg.norm(rt)
            L = float(s["scale_bar_mm"]) / float(mpu)
            a, b = project(tgt, eye, tgt, fov, roll, up, W, H), project(tgt + rt * L, eye, tgt, fov, roll, up, W, H)
            if a is not None and b is not None:
                self._bar_px[s["id"]] = math.hypot(b[0] - a[0], b[1] - a[1])
        return img, labels

    def _animate(self, R, s, u):
        """Fase A.6 · `animate` del plano: valores escalares o listas de claves equiespaciadas sobre u (curva `ease`).
        Claves: key_i fill_i rim_i ambient (multiplican el valor del look), lift dim ghost band (absolutos),
        trans.<material> (sólo materiales declarados translúcidos en la escena). Sin `animate` no cambia nada;
        al cambiar de plano se restauran los valores base del renderer."""
        base = getattr(R, "_base_anim", None)
        if base is None:
            L = LOOKS[R.look]; ro = self.plan["scenes"][s["scene"]].get("render") or {}
            base = {"uKeyI": L["key_i"], "uFillI": L["fill_i"], "uRimI": L["rim_i"], "uAmb": L["ambient"],
                    "uLift": float(ro.get("lift", 0.0)), "uDim": float(ro.get("dim", 0.6)), "uGhost": float(ro.get("ghost", 0.25)),
                    "uBand": float(ro.get("band", 0.0)), "uTrans": [float(R.see.get(n, 0.0)) for n in NAMES]}
            R._base_anim = base
        an = s.get("animate") or {}
        e = _ease(u, an.get("ease", "suave"))
        mul = {"key_i": "uKeyI", "fill_i": "uFillI", "rim_i": "uRimI", "ambient": "uAmb"}
        ab = {"lift": "uLift", "dim": "uDim", "ghost": "uGhost", "band": "uBand"}
        for k, un in mul.items():
            R._set(un, float(base[un]) * (_track(an[k], e) if k in an else 1.0))
        for k, un in ab.items():
            R._set(un, _track(an[k], e) if k in an else float(base[un]))
        tr = list(base["uTrans"])
        for k, v in an.items():
            if k.startswith("trans."):
                tr[INDEX[k[6:]]] = _track(v, e)
        R._set("uTrans", tr)

    def frame(self, t, look=None):
        """Fotograma final (resolución ×2 con rótulos) en el tiempo global t."""
        look = look or self.plan["look"]; tl, T = self.timeline()
        for i, (t0, t1, s) in enumerate(tl):
            if t0 <= t < t1 or i == len(tl) - 1: break
        ts = t - t0; img, labels = self._shot_frame(s, ts, look)
        tr = s.get("transition_in") or {"type": "corte"}; td = float(tr.get("dur", 0.5))
        fade_lab = 1.0
        if i > 0 and tr["type"] != "corte" and ts < td:
            prev = tl[i - 1][2]; k = _ease(ts / td, "suave")
            pimg, _ = self._shot_frame(prev, prev["dur"] + ts, look)
            if tr["type"] == "disolucion":
                img = dissolve(pimg, img, k)
            elif tr["type"] == "fundido":
                bg = np.zeros_like(img) + img.reshape(-1, 3).min(0)
                img = dissolve(pimg, bg, k * 2) if k < 0.5 else dissolve(bg, img, (k - 0.5) * 2)
            elif tr["type"] == "zoom_a_traves":  # el plano anterior se amplía hacia su centro y el nuevo llega desde lejos
                a = zoom_nn(pimg, 1 + 5 * k * k); b = zoom_nn(img, 1 + 3 * (1 - k) ** 2) if k < 1 else img
                img = dissolve(a, b, min(1.0, k * 1.25))
            fade_lab = k
        sub = None
        if self.cues and self.plan.get("subtitles", True):
            from .voice import cue_at
            sub = cue_at(self.cues, t)
        so = dict(s, _bar_px=self._bar_px[s["id"]]) if s["id"] in self._bar_px else s
        if self.plan.get("rotulado"): so = dict(so, _rotulado=self.plan["rotulado"])
        self.limpio = []; so = dict(so, _limpio=self.limpio) if self.plan.get("rotulado") else so
        k = int(self.plan.get("upscale", 2))  # Fase A.5: escalado entero por vecino más próximo (2 por defecto)
        if self.plan.get("textos_quemados", True) is False:  # BySP · máster biológico sin texto (versiones por idioma)
            self.text_track.append({"t": round(t, 4), "plano": s["id"], "u": round(ts / s["dur"], 4), "alpha": round(fade_lab, 3),
                                    "rotulos": [{"texto": x[0], "xy": None if x[1] is None else [x[1][0] * k, x[1][1] * k],
                                                 "t": [x[2], x[3]]} for x in labels],
                                    "barra_px": so.get("_bar_px", 0) * k if so.get("_bar_px") else None,
                                    "subtitulo": (sub or {}).get("text") if isinstance(sub, dict) else sub})
            return np.repeat(np.repeat(img, k, 0), k, 1), (i, s["id"])
        out = overlay(img, so, ts / s["dur"], labels if fade_lab > 0.5 else [], k, fade_lab, sub, self.reserved())
        if s.get("placeholder") or s.get("title"):
            out = card_text(out, s, ts)
        return out, (i, s["id"])

    def brand_cfg(self):
        from studio import brand
        return brand.config(self.plan.get("brand"))

    def reserved(self):
        if not hasattr(self, "_reserved"):
            from studio import brand
            W, H = self.plan["size"]; k = int(self.plan.get("upscale", 2))
            self._reserved = brand.reserved_rect(W * k, H * k, self.brand_cfg())
        return self._reserved


def _code_hash():
    h = hashlib.sha256()
    for f in sorted(Path(__file__).resolve().parent.glob("*.py")):
        h.update(f.read_bytes())
    return h.hexdigest()


def shot_hashes(plan, look, ss, steps=110):
    """Huella por PLANO: su contenido, su escena, el plano anterior (transición), ajustes globales y código.
    Cambiar un plano sólo invalida ese plano y el siguiente (por su transición de entrada)."""
    code = _code_hash(); out = []; prev = None
    narr = [plan.get("voice"), plan.get("speed"), plan.get("subtitles", True)] if any(x.get("narration") for x in plan["shots"]) else []
    from studio import brand  # la marca de agua aparta los rótulos: su caja forma parte de la huella
    narr += [sorted((plan.get("blender") or {}).get("planos", []))]  # planos servidos por Blender Cycles
    narr += [brand.reserved_rect(plan["size"][0] * 2, plan["size"][1] * 2, brand.config(plan.get("brand")))]
    for s in plan["shots"]:
        h = hashlib.sha256(json.dumps([s, plan["scenes"][s["scene"]], prev, prev and plan["scenes"][prev["scene"]],
                                       look, plan["size"], plan["fps"], ss, code] + ([steps] if steps != 110 else []) + narr,
                                      sort_keys=True, default=str).encode())
        out.append(h.hexdigest()[:12]); prev = s
    return out


def plan_hash(plan, look, size, fps, ss, steps=110):
    return hashlib.sha256(("|".join(shot_hashes(plan, look, ss, steps)) + f"{size}{fps}").encode()).hexdigest()[:16]


def _blender_frame(plan, shot, k):
    """Fotograma externo de Blender Cycles (renderizador complementario) si el plan lo declara: plan["blender"] =
    {"dir": ruta, "planos": [ids]}. Devuelve (png, json de anclas proyectadas) o None (se usa el motor)."""
    b = plan.get("blender") or {}
    if shot["id"] not in b.get("planos", []): return None
    dd = Path(os.path.expandvars(b["dir"])) / shot["id"]; png = dd / f"{k:05d}.png"
    if not png.exists():  # transiciones: más allá del final del plano se usa su último fotograma conservado
        n = int(round(float(shot["dur"]) * float(plan.get("fps", 24))))
        png = dd / f"{n - 1:05d}.png" if k >= n else png
    return (png, png.with_suffix(".json")) if png.exists() else None


def render_plan(plan, out_dir, look=None, ss=2, size=None, fps=None, master_png=True, upscale=2, crf=16,
                t_range=None, log=print, steps=110):
    """Render por fotogramas con caché POR PLANO: cada fotograma final se guarda como PNG (máster sin pérdida).
    Reanudable (se saltan los PNG existentes) y re-renderizado selectivo (sólo los planos cuyo contenido cambió).
    Luego H.264 High CRF 16 con escalado por vecino más próximo (×upscale: 2 → 1080×1920, 4 → 2160×3840)."""
    D = Director(plan, look=look, ss=ss, size=size, fps=fps, steps=steps)
    track = None; narr = None
    if has_narration(D.plan):  # voz + subtítulos ANTES de las huellas: la duración de los planos puede cambiar
        bc = D.brand_cfg(); res = bc["end_card"]["duration"] if bc["end_card"]["enabled"] and not t_range else 0.0
        D.plan, track, D.cues, narr = prepare_voice(D.plan, log, reserve_end=res)
    look = D.plan["look"]; fps = D.plan["fps"]; tl, T = D.timeline()
    hs = shot_hashes(D.plan, look, ss, steps); h = plan_hash(D.plan, look, D.plan["size"], fps, ss, steps)
    out = Path(out_dir); base = out / f"frames_{look}"
    n = int(round(T * fps)); f0, f1 = 0, n
    if t_range:
        f0, f1 = int(t_range[0] * fps), min(n, int(t_range[1] * fps))
    starts = [int(round(t0 * fps)) for (t0, _, _) in tl]
    seq = Path(os.environ.get("BYSP_SEQ_DIR", out)) / f"seq_{look}"; seq.mkdir(parents=True, exist_ok=True)  # local en Colab
    for q in seq.glob("*.png"): q.unlink()
    t_start = time.time(); done = 0; skipped = 0
    for f in range(f0, f1):
        i = max(k for k in range(len(starts)) if starts[k] <= f)
        d = base / f"{tl[i][2]['id']}_{hs[i]}"; d.mkdir(parents=True, exist_ok=True)
        p = d / f"{f - starts[i]:05d}.png"
        if p.exists():
            skipped += 1
        else:
            img, (_, sid) = D.frame(f / fps)
            Image.fromarray(img).save(p, optimize=False, compress_level=3)
            done += 1
            if done % 24 == 0:
                el = time.time() - t_start
                log(f"[{look}] {f + 1}/{f1} plano {sid} · {el / done:.2f} s/fotograma")
        q = seq / f"{f:05d}.png"
        try:
            os.link(p, q)
        except OSError:
            import shutil; shutil.copyfile(p, q)
    fr = seq
    el = time.time() - t_start
    meta = {"plan_hash": h, "shot_hashes": dict(zip([s["id"] for s in D.plan["shots"]], hs)), "look": look, "fps": fps, "frames": [f0, f1], "rendered": done, "cached": skipped,
            "seconds": round(el, 1), "s_per_frame": round(el / max(1, done), 2), "report": D.report,
            "size_internal": D.plan["size"], "ss": ss, "steps": steps, "narration": narr}
    mp4 = out / f"{plan.get('title', 'plan').replace(' ', '_')[:40]}_{look}.mp4"
    W, H = D.plan["size"][0] * 2, D.plan["size"][1] * 2
    vf = f"scale={W * upscale // 2}:{H * upscale // 2}:flags=neighbor" if upscale != 2 else "null"
    meta.setdefault("brand", None)
    aud = []
    if track is not None:
        from studio.audio import write_wav
        from studio.config import SAMPLE_RATE as SR
        wav = out / f"voz_{look}.wav"; a0 = int(round(f0 / fps * SR)); a1 = int(round(f1 / fps * SR))
        write_wav(wav, track[a0:a1]); aud = ["-i", str(wav)]
        srt = mp4.with_suffix(".srt")
        srt.write_text(to_srt([{**c, "start": c["start"] - f0 / fps, "end": c["end"] - f0 / fps} for c in D.cues
                               if c["end"] > f0 / fps and c["start"] < f1 / fps]), encoding="utf-8")
        meta["srt"] = str(srt)
    # identidad corporativa: capa independiente, compuesta a la resolución FINAL (no en la rejilla del píxel)
    from studio import brand
    Wf, Hf = D.plan["size"][0] * upscale, D.plan["size"][1] * upscale
    b_in, b_f, b_out, meta["brand"] = brand.compose_args(Wf, Hf, fps, (f1 - f0) / fps, out / f".marca_{look}", D.brand_cfg(),
                                                         end_card=f1 == n, src="[base]", first_input=1 + len(aud) // 2)
    filt = f"[0:v]{vf}[base]" + (";" + b_f if b_f else "")
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-start_number", str(f0), "-i", str(fr / "%05d.png"),
           *aud, *b_in, "-filter_complex", filt, "-map", b_out, *(["-map", "1:a", "-c:a", "aac", "-b:a", "192k"] if aud else []),
           "-frames:v", str(f1 - f0), "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
           "-tune", "animation", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
           "-metadata", f"artist={D.brand_cfg().get('author', 'Santiago Polo, MD')}", "-metadata", f"title={plan.get('title', '')}",
           "-metadata", "comment=Cinematic Atlas", str(mp4)]
    subprocess.run(cmd, check=True)
    meta["mp4"] = str(mp4); meta["mp4_bytes"] = mp4.stat().st_size
    for q in seq.glob("*.png"): q.unlink()
    if not master_png:
        import shutil; shutil.rmtree(base, ignore_errors=True)
    if D.text_track:  # capa de textos independiente: rótulos (posición por fotograma), barra, subtítulos, títulos
        meta["capa_textos"] = str(out / f"capa_textos_{look}.json")
        Path(meta["capa_textos"]).write_text(json.dumps({"plan": D.plan.get("id"), "fps": fps, "fotogramas": D.text_track,
            "titulos": {x["id"]: {k: x[k] for k in ("title", "caption", "time_note", "scale_bar_mm") if k in x} for x in D.plan["shots"]}},
            ensure_ascii=False))
    (out / f"render_{look}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str))
    return meta
