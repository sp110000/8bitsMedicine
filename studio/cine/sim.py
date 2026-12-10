"""Simulación biológica de agentes (CGP y otras células migratorias).

Clasificación honesta (se expone en get_capabilities y en los informes):
  - «aproximada»: modelo de agentes con paseo aleatorio persistente (ruido de Ornstein-Uhlenbeck sobre el rumbo),
    quimiotaxis hacia un gradiente analítico de ligando, confinamiento a un corredor tisular y repulsión de contacto.
    Comportamiento emergente cualitativo; parámetros NO calibrados con datos cuantitativos.
  - Los eventos de división y apoptosis son disparados por reglas (llegada al destino / fuera del gradiente)
    y animados de forma esquemática.
Integración de paso fijo y semilla fija → idéntico en cualquier proceso (render por segmentos reproducible).
"""
from __future__ import annotations
import math
from functools import lru_cache
import json
import numpy as np
from . import geom as G


class Field:
    """Concentración de ligando: suma de fuentes gaussianas (p. ej., SCF desde las crestas). Sólo cualitativo."""

    def __init__(self, sources, sigma):
        self.src = np.asarray(sources, float).reshape(-1, 2); self.sigma = float(sigma)

    def c(self, p):
        d2 = ((self.src - p) ** 2).sum(1)
        return float(np.exp(-d2 / (2 * self.sigma ** 2)).sum())

    def grad(self, p):
        d = self.src - p; d2 = (d ** 2).sum(1)
        w = np.exp(-d2 / (2 * self.sigma ** 2)) / self.sigma ** 2
        return (d * w[:, None]).sum(0)


def simulate(spec_json, fps=30):
    return _simulate(spec_json, fps)


@lru_cache(maxsize=16)
def _simulate(spec_json, fps):
    """spec: {n, seed, t0, t1, start:[[x,y]...] o start_path, corridor:[[x,y]...], width, speed, persistence,
    chemo, sources, sigma, divide_at_goal, goal_radius, strays:[índices], r}
    Devuelve dict con arrays por fotograma: pos[F,N,2], head[F,N], mot[F,N], div[F,N], apo[F,N], alive[F,N]."""
    s = json.loads(spec_json)
    rng = np.random.default_rng(s.get("seed", 1))
    n0 = s["n"]; nd = n0 if s.get("divide_at_goal") else 0; n = n0 + nd; F = int(round((s["t1"] - s["t0"]) * fps)) + 1; dt = 1.0 / fps
    cor = G.resample(G.catmull(s["corridor"], 16), 1.0); L = G.arclen(cor)
    width = s.get("width", 12.0); v0 = s.get("speed", 8.0); r = s.get("r", 6.0)
    if "arrive_by" in s:  # velocidad derivada de la cronología narrativa (no es una velocidad biológica medida)
        f0 = sum(s.get("start_range", [0.0, 0.15])) / 2
        v0 = L[-1] * (1 - f0) / max(0.5, s["arrive_by"] - s["t0"]) / 0.78
    field = Field(s.get("sources", [cor[-1]]), s.get("sigma", 60.0))
    chemo = s.get("chemo", 1.0); pers = s.get("persistence", 0.8)
    # posiciones iniciales: repartidas en el primer tramo del corredor (o dadas)
    if "start" in s:
        P = np.array(s["start"], float)
    else:
        f0, f1 = s.get("start_range", [0.0, 0.15])
        P = np.array([G.point_at(cor, f0 + (f1 - f0) * (i + 0.5) / n0)[0] for i in range(n0)])
        P += rng.normal(0, width * 0.25, P.shape)
    P = np.vstack([P, np.zeros((nd, 2))]) if nd else P
    H = rng.uniform(-math.pi, math.pi, n)
    strays = set(s.get("strays", []))
    goal = np.array(s.get("goal", cor[-1]), float); gr = s.get("goal_radius", 20.0)
    pos = np.zeros((F, n, 2)); head = np.zeros((F, n)); mot = np.zeros((F, n)); div = np.zeros((F, n))
    apo = np.zeros((F, n)); alive = np.ones((F, n), bool)
    arrived = np.full(n, -1.0); died = np.full(n, -1.0)
    born = np.zeros(n, bool); born[:n0] = True; split = np.zeros(n, bool)
    for f in range(F):
        t = f * dt
        for i in range(n):
            if died[i] >= 0 or not born[i]:
                continue
            p = P[i]
            # quimiotaxis: el rumbo tiende al gradiente (las extraviadas no lo detectan)
            g = field.grad(p)
            gn = np.hypot(*g)
            k = int(np.argmin(((cor - p) ** 2).sum(1)))
            off = p - cor[k]; dist = np.hypot(*off)
            tg = cor[min(k + 3, len(cor) - 1)] - cor[max(k - 3, 0)]; tg = tg / (np.hypot(*tg) + 1e-9)
            # rumbo deseado: guía de contacto a lo largo del tejido + quimiotaxis (las extraviadas no responden)
            want = s.get("guidance", 1.0) * tg + (0 if i in strays else chemo) * (g / (gn + 1e-12) if gn > 1e-9 else 0)
            if i in strays:
                want = np.array([math.cos(H[i]), math.sin(H[i])])
            target = math.atan2(want[1], want[0])
            if dist > width and i not in strays:
                back = math.atan2(-off[1], -off[0]); target = back
            dH = (target - H[i] + math.pi) % (2 * math.pi) - math.pi
            H[i] += dH * min(1.0, dt * 3.0) + rng.normal(0, math.sqrt(dt) * pers)
            at_goal = np.hypot(*(p - goal)) < gr
            if at_goal and arrived[i] < 0:
                arrived[i] = t
            speed = v0 * (0.25 if at_goal else 1.0) * (0.6 + 0.4 * (0.5 + 0.5 * math.sin(t * 2.2 + i)))
            if i in strays and t > s.get("stray_die_after", 3.0):
                died[i] = t if died[i] < 0 else died[i]
            P[i] = p + speed * dt * np.array([math.cos(H[i]), math.sin(H[i])])
        # repulsión de contacto (adhesión/exclusión de volumen)
        for i in range(n):
            if not born[i]:
                continue
            for j in range(i + 1, n):
                if not born[j]:
                    continue
                d = P[i] - P[j]; dd = np.hypot(*d)
                if 0 < dd < 2 * r:
                    push = (2 * r - dd) * 0.5 * d / dd
                    P[i] += push; P[j] -= push
        pos[f] = P; head[f] = H
        for i in range(n):
            alive[f, i] = born[i]
            mot[f, i] = 0.15 if arrived[i] >= 0 else 0.75
            if nd and i < n0 and arrived[i] >= 0 and not split[i]:
                u = (t - arrived[i] - 0.8 - (i % 3) * 0.5) / 1.6
                div[f, i] = float(np.clip(u, 0, 1))
                if u >= 1.0:  # citocinesis completa: nace la hija (conservación de células)
                    split[i] = True; div[f, i] = 0.0
                    j = n0 + i; c, sn = math.cos(H[i]), math.sin(H[i]); sep = r * 0.95
                    P[j] = P[i] + [c * sep, sn * sep]; P[i] = P[i] - [c * sep, sn * sep]
                    H[j] = H[i] + 0.4; born[j] = True; arrived[j] = t; split[j] = True
                    pos[f, i] = P[i]; pos[f, j] = P[j]; alive[f, j] = True
            if i in strays:
                apo[f, i] = float(np.clip((t - s.get("stray_die_after", 3.0)) / 2.5, 0, 1))
                mot[f, i] = 0.4 * (1 - apo[f, i])
                alive[f, i] = born[i] and apo[f, i] < 1
    return {"pos": pos, "head": head, "mot": mot, "div": div, "apo": apo, "alive": alive, "fps": fps,
            "t0": s["t0"], "n": n, "n0": n0, "strays": sorted(strays), "corridor": cor, "field": field}


def at(sim, t):
    f = int(np.clip(round((t - sim["t0"]) * sim["fps"]), 0, len(sim["pos"]) - 1))
    return f
