"""Runtime de escena: interpreta una escena BioScene y la dibuja instante a instante.

Capas (orden de composición):
   1 fondo ambiental · 2 estructuras profundas · 3 tejidos/órganos · 4 estructuras
   celulares · 5 elementos biológicos activos · 6 partículas funcionales ·
   7 iluminación/sombras · 8 profundidad · 9 etiquetas · 10 HUD · 11 subtítulos
Las capas 1–9 se dibujan aquí a resolución nativa (pixel art); 10–11 las añade
el compositor (render.py) en la rejilla de texto.
"""
from __future__ import annotations
import copy
import math
import numpy as np
from PIL import Image
from .camera import Camera
from .components import REGISTRY, draw_entity
from .dsl import resolve_time
from .palette import get, dim
from .pixel import View, ease, bayer, hashf
from .sim import Sim, SignalField, Agent, Rest

EVENT_KEYS = {"at", "group", "do", "subset"}


class SceneRuntime:
    def __init__(self, doc, idx, scene_tl, prev=None, t0=None, size=(360, 640), fps=30):
        self.doc, self.idx, self.tl = doc, idx, scene_tl
        sc = self.sc = doc["scenes"][idx]
        self.W, self.H = size
        self.k = size[0] / 360.0  # el mundo se define en unidades de 360×640; la resolución interna sólo cambia la densidad de píxel
        self.dt = 1.0 / fps
        world = doc["worlds"][sc["world"]]
        self.world = world
        over = sc.get("set", {})
        self.structs = []
        for s in world["structures"]:
            s = copy.deepcopy(s); s.update(over.get(s["id"], {}))
            s.setdefault("layer", REGISTRY[s["type"]].meta["layer"])
            self.structs.append(s)
        self.byid = {s["id"]: s for s in self.structs}
        if prev is not None and prev.sc["world"] == sc["world"] and sc.get("inherit", True):
            t_end = scene_tl["start"]
            for s in self.structs:  # persistencia anatómica: continúa donde terminó la escena anterior
                if s["id"] in prev.byid:
                    pe = prev.params(s["id"], t_end)
                    for kk, vv in pe.items():
                        if isinstance(vv, (int, float)) and kk not in over.get(s["id"], {}) and kk not in ("x", "y", "layer"):
                            s[kk] = vv
        rt = lambda spec, d=0.0: resolve_time(spec, scene_tl, d)
        self.rt = rt
        self.anims = []
        for a in sc.get("animate", []):
            base = self.byid[a["structure"]].get(a["param"], 0.0)
            self.anims.append((a["structure"], a["param"], a.get("from", base), a["to"], rt(a.get("start", "start")),
                               rt(a.get("end", "end")), a.get("ease", "inout")))
        self._cache = {}
        self.sim = Sim(self.anchor, self.path)
        self.t = (t0 if t0 is not None else scene_tl["start"]) - self.dt
        # cámara
        self.cam = Camera()
        for k in sc.get("camera", []):
            tk = rt(k["at"])
            if "target" in k:
                x, y = self.anchor(k["target"], tk)
            else:
                x, y = k.get("x", 180.0), k.get("y", 320.0)
            self.cam.add(t=tk, x=x, y=y, zoom=k.get("zoom", 1.0), ease=k.get("ease", "inout"),
                         follow=k.get("follow"), focus=k.get("focus", 1.0))
        # entidades
        for e in sc.get("entities", []):
            if e.get("from_previous") and prev is not None:
                for a in prev.sim.agents:
                    if a.alive and a.group == e["id"]:
                        b = copy.copy(a); b.state = {k: v for k, v in a.state.items() if not k.startswith("_")}
                        b.behavior = Rest(jitter=0.3); b.behavior.start(b, self.t, self.sim)
                        if e.get("type"):
                            b.type = e["type"]
                        self.sim.agents.append(b)
                if "at" in e:  # reubica el grupo heredado manteniendo la configuración relativa
                    g = self.sim.group(e["id"])
                    if g:
                        cx = sum(a.x for a in g) / len(g); cy = sum(a.y for a in g) / len(g)
                        tx, ty = self.anchor(e["at"], self.t)
                        k = e.get("respace", 1.0)
                        for a in g:
                            a.x, a.y = tx + (a.x - cx) * k, ty + (a.y - cy) * k
                            a.r = e.get("r", a.r); a.state["home"] = (a.x, a.y)
                            a.behavior = Rest(jitter=0.3); a.behavior.start(a, self.t, self.sim)
            else:
                appear = rt(e.get("appear", "start")) if "appear" in e else -1e9
                at = self.anchor(e.get("at", [180.0, 320.0]), self.t)
                self.sim.add_group(e["id"], e["type"], e.get("count", 1), at, self.t, e.get("spread", 4.0), e.get("r", 3.0),
                                   e.get("seed", idx + 1), appear, e.get("state"))
                for a in self.sim.group(e["id"]):
                    a.behavior = Rest(jitter=0.3); a.behavior.start(a, self.t, self.sim)
        for ev in sc.get("events", []):
            kw = {k: v for k, v in ev.items() if k not in EVENT_KEYS and k != "until"}
            if "until" in ev:  # fin semántico (p. ej., hasta el final de la frase): duración = fin − inicio
                kw["duration"] = max(0.4, rt(ev["until"]) - rt(ev["at"]))
            self.sim.at(rt(ev["at"]), ev["group"], ev["do"], ev.get("subset"), **kw)
        for fdef in sc.get("fields", []):
            self.sim.fields.append(SignalField(fdef["source"], fdef.get("rate", 8), fdef.get("life", 3.0),
                                               fdef.get("spread", 1.0), fdef.get("r", 0.8), seed=idx * 7 + 1,
                                               start=rt(fdef.get("start", "start")), end=rt(fdef.get("end", "end")),
                                               sink_group=fdef.get("bind_to")))
        self.labels = [dict(lb, _t0=rt(lb.get("at", "start")), _t1=rt(lb.get("until", "end"))) for lb in sc.get("labels", [])]
        self.spots = [dict(sp, _t0=rt(sp.get("at", "start")), _t1=rt(sp.get("until", "end"))) for sp in sc.get("spotlights", [])]
        bg = world.get("background", {})
        self._bg = self._background(bg)
        self._bayer = bayer(self.W, self.H)
        self.bgdef = bg

    # ----------------------------------------------------------- resolución
    def params(self, sid, t):
        s = self.byid[sid]
        p = dict(s)
        for (aid, par, a, b, t0, t1, ek) in self.anims:
            if aid != sid:
                continue
            if t >= t0:
                u = ease((t - t0) / max(1e-6, t1 - t0), ek)
                if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                    p[par] = a + (b - a) * u
                else:
                    p[par] = b if u >= 0.5 else a
            elif par not in s:
                p[par] = a
        return p

    def anchor(self, ref, t):
        if isinstance(ref, (list, tuple)):
            if len(ref) == 2 and all(isinstance(v, (int, float)) for v in ref):
                return float(ref[0]), float(ref[1])
            raise ValueError(f"anclaje no válido: {ref}")
        if ref.startswith("@"):
            p = self.sim.tracker(ref[1:])
            return p if p else (180.0, 320.0)
        sid, _, name = ref.partition(".")
        key = (sid, round(t, 4))
        if key not in self._cache:
            if len(self._cache) > 256:
                self._cache.clear()
            s = self.byid[sid]
            self._cache[key] = REGISTRY[s["type"]].anchors(self.params(sid, t))
        val = self._cache[key].get(name or "center")
        if val is None:
            raise KeyError(f"anclaje '{ref}' no existe (disponibles: {sorted(self._cache[key])})")
        return val

    def path(self, ref, t):
        if isinstance(ref, str):
            v = self.anchor(ref, t)
            return v if isinstance(v, list) else [v]
        return [self.anchor(r, t) if not (isinstance(r, (list, tuple)) and len(r) == 2 and isinstance(r[0], (int, float)))
                else tuple(r) for r in ref]

    # ----------------------------------------------------------- simulación
    def advance(self, t):
        while self.t + self.dt <= t + 1e-9:
            self.t += self.dt
            self.sim.step(self.t, self.dt)

    # ----------------------------------------------------------- dibujo
    def _background(self, bg):
        W, H = self.W, self.H
        nv = get("navy")
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.hypot((xx - W / 2) / (W * 0.62), (yy - H * 0.48) / (H * 0.55))
        b = bayer(W, H)
        lvl = np.clip(2.6 - d * 2.2 + (b - 0.5) * 0.9, 0, 3).astype(int)  # viñeta tramada en 4 niveles
        pal = np.array([nv[0], nv[1], nv[2], nv[3]], np.uint8)
        return pal[lvl]

    def draw(self, t):
        self.advance(t)
        img = Image.fromarray(self._bg.copy())
        cx, cy, z, focus = self.cam.at(t, self.sim.tracker)
        drift = self.sc.get("camera_drift", 0.0)
        if drift:  # deriva lenta continua: evita planos estáticos sin movimiento gratuito
            u = (t - self.tl["start"]) / max(1e-6, self.tl["end"] - self.tl["start"])
            z *= 1 + drift * max(0.0, min(1.0, u))
        v = View(img, cx, cy, z * self.k, focus)
        # capa 1: partículas ambientales con parallax (líquido extracelular / amniótico)
        nv = get("navy")
        for i in range(int(self.bgdef.get("particles", 70))):
            depth = 0.35 + 0.5 * hashf(i, 2)
            wx = (hashf(i, 1) - 0.5) * 1400 + 180; wy = (hashf(i, 3) - 0.5) * 2200 + 320
            wy += math.sin(t * 0.3 + i) * 3
            sx, sy = v.s(wx, wy, depth)
            sx %= self.W; sy %= self.H
            v.d.point((int(sx), int(sy)), fill=nv[4] if depth > 0.6 else nv[3])
        # capas 2–4: estructuras
        for s in sorted(self.structs, key=lambda s: s["layer"]):
            p = self.params(s["id"], t)
            if p.get("hidden") or p.get("reveal", 1.0) <= 0.001:
                continue
            comp = REGISTRY[s["type"]]
            if p.get("reveal", 1.0) < 0.999:  # revelación progresiva tramada
                tmp = Image.new("RGBA", img.size, (0, 0, 0, 0)); tv = View(tmp, cx, cy, z * self.k)
                comp.draw(tv, p, t)
                a = np.array(tmp)
                m = (a[..., 3] > 0) & (self._bayer < p["reveal"])
                arr = np.array(img); arr[m] = a[..., :3][m]; img = Image.fromarray(arr); v = View(img, cx, cy, z * self.k, focus)
            else:
                comp.draw(v, p, t)
        # capa 5: entidades activas
        for a in self.sim.agents:
            if a.alive and t >= a.born:
                draw_entity(v, a.type, a.x, a.y, a.r, a.heading, t + a.seed * 0.1, a.state)
        # capa 6: partículas funcionales (señales)
        for f in self.sim.fields:
            f.draw(v, t, draw_entity)
        # capa 7: iluminación selectiva (foco de atención tramado)
        arr = None
        for sp in self.spots:
            if sp["_t0"] <= t <= sp["_t1"]:
                k = ease((t - sp["_t0"]) / 0.6) * (1 - ease((t - sp["_t1"] + 0.6) / 0.6))
                x, y = v.s(*self.anchor(sp["target"], t)); R = v.px(sp.get("radius", 30))
                arr = np.array(img) if arr is None else arr
                yy, xx = np.mgrid[0:self.H, 0:self.W]
                dd = np.hypot(xx - x, yy - y) / max(1, R)
                m = (dd > 1) & (self._bayer < np.clip((dd - 1) * 1.5, 0, 1) * sp.get("strength", 0.65) * k)
                arr[m] = (arr[m] * 0.35 + np.array(nv[0]) * 0.65).astype(np.uint8)
        if arr is not None:
            img = Image.fromarray(arr); v = View(img, cx, cy, z * self.k, focus)
        # capa 9: etiquetas (líneas guía en píxel; el texto lo pone el compositor)
        labels = []
        for lb in self.labels:
            if lb["_t0"] <= t <= lb["_t1"]:
                try:
                    ax, ay = v.s(*self.anchor(lb["anchor"], t))
                except Exception:
                    continue
                text = lb["text"]
                if lb.get("text_from"):  # lectura dinámica de un componente (p. ej., 2n = 4 · ADN 4c)
                    sid, _, key = lb["text_from"].partition(".")
                    comp = REGISTRY[self.byid[sid]["type"]]
                    text = (getattr(comp, "info", lambda p: {})(self.params(sid, t)) or {}).get(key, text)
                labels.append({"text": text, "style": lb.get("style", "name"), "side": lb.get("side", "right"),
                               "anchor": (ax, ay), "age": t - lb["_t0"], "left": lb["_t1"] - t})
        return img, v, labels

    def scale_info(self):
        return self.sc.get("hud", {})
