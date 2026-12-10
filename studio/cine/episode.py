"""Reproductor de episodios del motor «cine» (BioScene 2.1, engine = "cine").

Hereda de engine.render.Episode el compositor de texto (HUD, rótulos, subtítulos y pie a 1080×1920 sin
antialiasing) y el render paralelo por segmentos; sustituye el mundo por el pipeline cinematográfico V8.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image
from ..engine.render import Episode
from ..engine.dsl import resolve_time
from .raster import Canvas
from .view import View
from .camera import Camera, smooth_track
from .worlds import WORLDS
from . import geom as G


SUPERSAMPLE = 1  # V8.1: pixelización por cobertura (ver raster.Canvas.downsample)


class _Scaled:
    """Vista supermuestreada vista desde la rejilla final (para anclar rótulos e informes)."""
    def __init__(self, v, k):
        self.v, self.k = v, k
        self.cx, self.cy, self.z = v.cx, v.cy, v.z / k

    def s(self, x, y, par=1.0):
        a, b = self.v.s(x, y, par)
        return np.asarray(a) / self.k, np.asarray(b) / self.k


def _scene_tl(tl, k):
    s = dict(tl["scenes"][k]); s["end"] = tl["scenes"][k + 1]["start"] if k + 1 < len(tl["scenes"]) else tl["duration"]
    return s


class CineEpisode(Episode):
    def __init__(self, doc, timeline, fps=30):
        super().__init__(doc, timeline, fps)
        self.stl = [_scene_tl(timeline, k) for k in range(len(self.scenes))]
        self.worlds, self.cams, self.labs = [], [], []
        for k, sc in enumerate(self.scenes):
            stl = self.stl[k]
            rt = lambda spec, d=0.0: resolve_time(spec, stl, d)
            mech = []
            for m in sc.get("mechanisms", []):
                mm = dict(m); mm["_t0"] = rt(m.get("at", "start")); mm["_t1"] = rt(m.get("until", "end"))
                mm["_end"] = stl["end"] + 1.0
                mech.append(mm)
            if sc.get("continue") and k > 0 and self.scenes[k - 1]["world"] == sc["world"]:
                # misma simulación que la escena anterior (continuidad celular): se reconstruye con todos los mecanismos
                mech = self.worlds[k - 1].mech + mech
                for mm in mech:
                    mm["_end"] = max(mm.get("_end", 0), stl["end"] + 1.0)
                W = WORLDS[sc["world"]](mech, fps, sc.get("state"))
                self.worlds[k - 1] = W
                self._rebind_prev = True
            else:
                W = WORLDS[sc["world"]](mech, fps, sc.get("state"))
            self.worlds.append(W)
            keys, track = [], None
            if sc.get("track"):
                tr0 = sc["track"]
                track = (lambda W=W, tr=tr0: (lambda t: W.anchors(t).get(tr, W.anchors(t).get("pgc", (0, 0)))))()
            for sh in sc.get("shots", []):
                tk = rt(sh.get("at", "start"))
                if "anchor" in sh:
                    x, y = W.anchors(tk)[sh["anchor"]]
                else:
                    x, y = sh.get("x", 0.0), sh.get("y", 0.0)
                x += sh.get("dx", 0.0); y += sh.get("dy", 0.0)
                keys.append({"t": tk, "x": float(x), "y": float(y), "zoom": float(sh.get("zoom", 1.0)),
                             "ease": sh.get("ease", "cine"), "track_w": float(sh.get("track_w", 0.0))})
                if sh.get("track"):
                    tr = sh["track"]
                    track = (lambda W=W, tr=tr: (lambda t: W.anchors(t).get(tr, W.anchors(t).get("pgc", (0, 0)))))()
            if not keys:
                keys = [{"t": stl["start"], "x": 0.0, "y": 0.0, "zoom": 1.0}]
            self.cams.append(Camera(keys, track=track, handheld=sc.get("handheld", 1.2), seed=k))
            self.labs.append([dict(lb, _t0=rt(lb.get("at", "start")), _t1=rt(lb.get("until", "end"))) for lb in sc.get("labels", [])])
        self._last = {}

    # ----------------------------------------------------------------- una escena
    def draw_scene(self, k, t):
        W = self.worlds[k]
        x, y, z = self.cams[k].at(t)
        ss = int(self.doc.get("output", {}).get("supersample", SUPERSAMPLE))
        view = View(self.aw * ss, self.ah * ss, x, y, z * self.aw * ss / 540.0)  # encuadre independiente de la resolución
        cv = Canvas(self.aw * ss, self.ah * ss, view.dither_offset, ss=ss)
        cv.dither = float(self.doc.get("output", {}).get("dither", 0.0))
        W.draw(cv, view, t)
        cv = cv.downsample()
        view = _Scaled(view, ss)
        # viñeta cinematográfica (en niveles de luz → sigue cuantizada a la paleta)
        if not hasattr(self, "_vig"):
            yy, xx = np.mgrid[0:self.ah, 0:self.aw]
            r = np.hypot((xx - self.aw / 2) / (self.aw * 0.62), (yy - self.ah * 0.45) / (self.ah * 0.62))
            self._vig = np.clip(1.15 - 0.55 * r ** 2.2, 0.45, 1.0).astype(np.float32)
        cv.lev *= self._vig
        img = cv.add_glow(cv.resolve(), 0.6)
        A = W.anchors(t)
        labels = []
        for lb in self.labs[k]:
            if lb["_t0"] <= t <= lb["_t1"] and lb["anchor"] in A:
                ax, ay = view.s(*A[lb["anchor"]])
                if -20 <= ax <= self.aw + 20 and -20 <= ay <= self.ah + 20:
                    labels.append({"text": lb["text"], "anchor": (float(np.clip(ax, 2, self.aw - 3)), float(np.clip(ay, 2, self.ah - 3))),
                                   "side": lb.get("side", "right"), "style": lb.get("style", "name"),
                                   "age": t - lb["_t0"], "left": lb["_t1"] - t})
        self._last[k] = (cv, view)
        return img, labels

    def world(self, t):
        k = self.scene_at(t)
        nxt = k + 1 if k + 1 < len(self.scenes) else None
        if nxt is not None:
            typ, d = self.trans(nxt); s1 = self.tl["scenes"][nxt]["start"]
            if not (t >= s1 - d / 2 and d > 0):
                nxt = None
        if nxt is None:
            typ, d = self.trans(k); s0 = self.tl["scenes"][k]["start"]
            if k > 0 and t < s0 + d / 2 and d > 0:
                nxt, k = k, k - 1
        if nxt is None:
            img, labels = self.draw_scene(k, t)
            return Image.fromarray(img), labels, k
        typ, d = self.trans(nxt); s1 = self.tl["scenes"][nxt]["start"]
        u = (t - (s1 - d / 2)) / d; u = u * u * (3 - 2 * u)
        A, la = self.draw_scene(k, t); B, lb = self.draw_scene(nxt, t)
        if typ == "cut":
            out = B if u >= 0.5 else A
        elif typ == "section":  # plano de corte anatómico que barre el encuadre (sagital → transversal)
            yline = int(u * (self.ah + 6)) - 3
            out = A.copy(); out[:max(0, yline)] = B[:max(0, yline)]
            out[max(0, yline - 1):max(0, yline + 2)] = np.array(self.accent, np.uint8)
        else:
            from ..engine.pixel import bayer
            m = bayer(self.aw, self.ah) < u
            out = np.where(m[..., None], B, A)
        return Image.fromarray(out), (lb if u > 0.5 else la), (nxt if u > 0.5 else k)

    def entity_report(self, t, low):
        k = self.scene_at(t)
        a = np.asarray(low).astype(np.int16)
        fluid = (a[..., 2] > a[..., 0] + 6) & (a.sum(2) < 200)
        rep = {"t": round(t, 2), "scene": self.scenes[k]["id"], "occupancy": round(1 - float(fluid.mean()), 3)}
        if k in self._last:
            cv, view = self._last[k]
            rep["visible"] = sorted(cv.ids)[:60]
            rep["agents"] = {i: [round(b[0] + b[2]) / 2, round(b[1] + b[3]) / 2] for i, b in cv.ids.items() if i.startswith(("pgc", "germ", "ectopic"))}
            rep["camera"] = {"x": round(view.cx, 1), "y": round(view.cy, 1), "zoom": round(view.z, 3)}
        # posiciones en coordenadas de MUNDO (independientes de la cámara): continuidad real de las células
        A = self.worlds[k].anchors(t)
        rep["agents_world"] = {a: [round(float(v[0]), 2), round(float(v[1]), 2)] for a, v in A.items() if a.startswith("pgc:")}
        # paso máximo entre fotogramas consecutivos (un «teletransporte» sería > 1,5 radios celulares)
        B = self.worlds[k].anchors(max(0.0, t - 1.0 / self.fps))
        steps = [float(np.hypot(*(np.asarray(A[a]) - np.asarray(B[a])))) for a in rep["agents_world"] if a in B]
        rep["max_step_world"] = round(max(steps), 2) if steps else 0.0
        return rep
