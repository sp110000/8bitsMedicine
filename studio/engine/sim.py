"""Motor de comportamientos biológicos (simulación pedagógica, determinista).

IMPORTANTE: son modelos *representacionales*. Las velocidades, tiempos y
tamaños están escalados para la comprensión visual; NO son valores
fisiológicos medidos ni tienen capacidad predictiva. Cada comportamiento existe
para comunicar un mecanismo concreto (migración, quimiotaxis, unión ligando-
receptor, mitosis, apoptosis, flujo, difusión).

Integración con paso fijo (dt = 1/fps) desde el inicio de la escena: el mismo
instante produce siempre el mismo estado (previsualizaciones reproducibles).
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from .pixel import point_at, catmull, ease


@dataclass
class Agent:
    id: str
    group: str
    type: str
    x: float
    y: float
    r: float
    seed: int
    heading: float = 0.0
    alive: bool = True
    born: float = 0.0
    state: dict = field(default_factory=dict)
    behavior: object = None
    hx: float = 0.0  # desplazamiento respecto a un anclaje (células adheridas a tejido)
    hy: float = 0.0
    index: int = 0


# ------------------------------------------------------------------ comportamientos

class Behavior:
    """Base. update() devuelve True cuando el comportamiento termina."""
    def __init__(self, **kw):
        self.kw = kw

    def start(self, a, t, ctx):
        pass

    def update(self, a, t, dt, ctx):
        return False


class Attach(Behavior):
    """La célula sigue a un punto anatómico que se deforma (p. ej., durante el plegamiento)."""
    def start(self, a, t, ctx):
        ax, ay = ctx.anchor(self.kw["anchor"], t)
        if not a.state.get("_attached"):
            a.hx, a.hy = a.x - ax, a.y - ay; a.state["_attached"] = 1

    def update(self, a, t, dt, ctx):
        ax, ay = ctx.anchor(self.kw["anchor"], t)
        j = self.kw.get("jitter", 0.25)
        a.x = ax + a.hx + j * math.sin(t * 1.7 + a.seed)
        a.y = ay + a.hy + j * math.cos(t * 1.3 + a.seed * 2)
        a.state["moving"] = 0.0
        return False


class Rest(Behavior):
    def start(self, a, t, ctx):
        a.state["home"] = (a.x, a.y)

    def update(self, a, t, dt, ctx):
        hx, hy = a.state["home"]; j = self.kw.get("jitter", 0.4)
        a.x = hx + j * math.sin(t * 1.1 + a.seed); a.y = hy + j * math.cos(t * 0.9 + a.seed * 1.3)
        a.state["moving"] = max(0.0, a.state.get("moving", 0) - dt * 2)
        return False


class FollowPath(Behavior):
    """Migración ameboide a lo largo de una trayectoria anatómica: fases de
    avance (pseudópodo extendido) y de pausa, con dispersión lateral entre células."""
    def start(self, a, t, ctx):
        pts = ctx.path(self.kw["path"], t)
        self.pts = catmull(pts, 60) if len(pts) > 2 else pts
        a.state["u"] = 0.0
        a.state["t0"] = t + self.kw.get("stagger", 0.0) * a.index
        a.state["lat"] = (random.Random(a.seed).random() - 0.5) * 2 * self.kw.get("spread", 3.0)
        self.L = sum(math.dist(p, q) for p, q in zip(self.pts, self.pts[1:])) or 1.0

    def update(self, a, t, dt, ctx):
        if t < a.state["t0"]:
            a.state["moving"] = 0.0; return False
        dur = self.kw.get("duration")
        speed = (self.L / dur) if dur else self.kw.get("speed", 10.0)
        run = 0.35 + 0.65 * max(0.0, math.sin(t * self.kw.get("rhythm", 4.0) + a.seed)) if self.kw.get("amoeboid", True) else 1.0
        a.state["u"] = min(1.0, a.state["u"] + speed * run * dt * 1.25 / self.L)
        (px, py), (tx, ty) = point_at(self.pts, a.state["u"])
        lat = a.state["lat"] * math.sin(math.pi * min(1.0, a.state["u"] * 1.0 + 0.15))
        tx_, ty_ = px - ty * lat, py + tx * lat
        a.x += (tx_ - a.x) * min(1, dt * 8); a.y += (ty_ - a.y) * min(1, dt * 8)
        a.heading = math.atan2(ty, tx) + 0.25 * math.sin(t * 2.3 + a.seed)
        a.state["moving"] = min(1.0, run if a.state["u"] < 1 else 0)
        if a.state["u"] >= 1.0:
            a.state["home"] = (a.x, a.y); a.state["moving"] = 0
            return True
        return False


class Chemotaxis(Behavior):
    """Desplazamiento orientado por un gradiente hacia una fuente (más ruido aleatorio).
    assign='split' reparte células alternativamente entre fuentes (p. ej., crestas izquierda/derecha)."""
    def start(self, a, t, ctx):
        srcs = self.kw["targets"]
        k = a.index % len(srcs) if self.kw.get("assign", "split") == "split" else 0
        self.k = k
        a.state["target_k"] = k
        a.state["jit"] = random.Random(a.seed * 3)

    def update(self, a, t, dt, ctx):
        srcs = self.kw["targets"]
        tx, ty = ctx.anchor(srcs[a.state["target_k"]], t)
        rr = a.state["jit"]
        spread = self.kw.get("spread", 4.0)
        tx += math.cos(a.seed) * spread; ty += math.sin(a.seed * 1.7) * spread
        dx, dy = tx - a.x, ty - a.y; d = math.hypot(dx, dy)
        if d < self.kw.get("arrive", 1.5):
            a.state["home"] = (a.x, a.y); a.state["moving"] = 0; return True
        sp = self.kw.get("speed", 8.0) * (0.4 + 0.6 * max(0.0, math.sin(t * 4 + a.seed)))
        noise = self.kw.get("noise", 0.6)
        ang = math.atan2(dy, dx) + noise * (rr.random() - 0.5)
        a.heading += math.atan2(math.sin(ang - a.heading), math.cos(ang - a.heading)) * min(1, dt * 6)
        step = min(d, sp * dt)
        a.x += math.cos(a.heading) * step; a.y += math.sin(a.heading) * step
        a.state["moving"] = 0.4 + 0.6 * (sp / max(1e-6, self.kw.get("speed", 8.0)))
        return False


class Divide(Behavior):
    """Mitosis: elongación, surco de segmentación y dos células hijas."""
    def start(self, a, t, ctx):
        a.state["dv_t0"] = t + self.kw.get("stagger", 0.0) * a.index

    def update(self, a, t, dt, ctx):
        dur = self.kw.get("duration", 1.4)
        u = (t - a.state["dv_t0"]) / dur
        if u < 0:
            return False
        if u < 1:
            a.state["divide"] = u; return False
        a.state["divide"] = 0
        ax, ay = math.cos(a.heading + math.pi / 2), math.sin(a.heading + math.pi / 2)
        a.x -= ax * a.r * 1.1; a.y -= ay * a.r * 1.1
        ctx.spawn(a, a.x + ax * a.r * 2.2, a.y + ay * a.r * 2.2)
        a.state["home"] = (a.x, a.y)
        return True


class Differentiate(Behavior):
    """Cambio de identidad celular gradual (p. ej., célula epiblástica → CGP; CGP → ovogonia)."""
    def start(self, a, t, ctx):
        a.state["df_t0"] = t + self.kw.get("stagger", 0.0) * a.index
        a.state["from"] = self.kw.get("from"); a.state["to_type"] = self.kw["to"]

    def update(self, a, t, dt, ctx):
        u = (t - a.state["df_t0"]) / self.kw.get("duration", 1.5)
        if u < 0:
            return False
        if self.kw.get("from"):
            a.type = self.kw["to"]; a.state["morph"] = min(1.0, max(0.0, u))
            return u >= 1
        a.state["to"] = self.kw["to"]; a.state["morph"] = min(1.0, u)
        if u >= 1:
            a.type = self.kw["to"]; a.state.pop("to", None); a.state["morph"] = 1.0; return True
        return False


class Apoptosis(Behavior):
    """Muerte celular programada: retracción, formación de cuerpos apoptóticos y eliminación."""
    def start(self, a, t, ctx):
        a.state["ap_t0"] = t + self.kw.get("delay", 0.0)

    def update(self, a, t, dt, ctx):
        u = (t - a.state["ap_t0"]) / self.kw.get("duration", 2.0)
        if u < 0:
            return False
        a.state["apoptosis"] = min(1.0, u); a.state["moving"] = 0
        if u >= 1:
            a.alive = False; return True
        return False


class Bind(Behavior):
    """Unión ligando-receptor representada: muestra receptores y ocupación progresiva."""
    def start(self, a, t, ctx):
        a.state["kit"] = 1; a.state["bd_t0"] = t

    def update(self, a, t, dt, ctx):
        a.state["bound"] = min(1.0, (t - a.state["bd_t0"]) / self.kw.get("duration", 2.5))
        return False


BEHAVIORS = {"attach": Attach, "rest": Rest, "follow_path": FollowPath, "chemotaxis": Chemotaxis,
             "divide": Divide, "differentiate": Differentiate, "apoptosis": Apoptosis, "bind": Bind}


# ------------------------------------------------------------------ partículas (difusión)

class SignalField:
    """Difusión de moléculas señalizadoras desde una fuente: paseo aleatorio con
    deriva radial y desvanecimiento. Pedagógico: comunica la idea de gradiente."""
    def __init__(self, source, rate=8, life=3.0, spread=1.0, r=0.8, seed=0, start=0.0, end=1e9, sink_group=None):
        self.source, self.rate, self.life, self.spread, self.r = source, rate, life, spread, r
        self.rng = random.Random(seed); self.parts = []; self.start, self.end = start, end
        self.sink_group = sink_group
        self.acc = 0.0

    def update(self, t, dt, ctx):
        if self.start <= t <= self.end:
            self.acc += self.rate * dt
            sx, sy = ctx.anchor(self.source, t)
            while self.acc >= 1:
                self.acc -= 1
                a = self.rng.random() * 2 * math.pi
                self.parts.append([sx + math.cos(a) * 2, sy + math.sin(a) * 2, t, a, None])
        keep = []
        for p in self.parts:
            age = t - p[2]
            if age > self.life:
                continue
            if p[4] is None:
                p[3] += (self.rng.random() - 0.5) * 1.2
                v = self.spread * (8 + 4 * self.rng.random())
                p[0] += math.cos(p[3]) * v * dt; p[1] += math.sin(p[3]) * v * dt
                if self.sink_group:
                    for a in ctx.group(self.sink_group):
                        if math.hypot(a.x - p[0], a.y - p[1]) < a.r * 1.35:
                            p[4] = a; p[2] = t - self.life * 0.5; break
            else:  # unida a la membrana de una célula diana
                a = p[4]; ang = math.atan2(p[1] - a.y, p[0] - a.x)
                p[0], p[1] = a.x + math.cos(ang) * a.r * 1.15, a.y + math.sin(ang) * a.r * 1.15
            keep.append(p)
        self.parts = keep

    def draw(self, v, t, draw_entity):
        for p in self.parts:
            age = (t - p[2]) / self.life
            draw_entity(v, "signal", p[0], p[1], self.r, 0, t, {"alpha": 1 - age})


# ------------------------------------------------------------------ simulador

class Sim:
    def __init__(self, anchor_fn, path_fn):
        self.agents: list[Agent] = []
        self.fields: list[SignalField] = []
        self.schedule = []  # (t, group, subset, behavior_cls, kw)
        self._anchor, self._path = anchor_fn, path_fn
        self.t = None
        self._n = 0

    # contexto para los comportamientos
    def anchor(self, ref, t):
        return self._anchor(ref, t)

    def path(self, ref, t):
        return self._path(ref, t)

    def group(self, g):
        return [a for a in self.agents if a.alive and a.group == g]

    def spawn(self, parent, x, y):
        self._n += 1
        a = Agent(id=f"{parent.group}#{self._n}", group=parent.group, type=parent.type, x=x, y=y, r=parent.r,
                  seed=parent.seed * 31 + self._n, heading=parent.heading, index=len(self.group(parent.group)))
        a.state = {k: v for k, v in parent.state.items() if k in ("kit", "bound", "home")}
        a.state["home"] = (x, y)
        self.agents.append(a)
        a.behavior = Rest(jitter=0.3); a.behavior.start(a, self.t or 0, self)
        return a

    def add_group(self, gid, typ, n, at, t, spread=4.0, r=3.0, seed=1, appear=0.0, state=None):
        rng = random.Random(seed)
        for i in range(n):
            ang = rng.random() * 2 * math.pi; d = spread * math.sqrt(rng.random())
            self.agents.append(Agent(id=f"{gid}#{i}", group=gid, type=typ, x=at[0] + math.cos(ang) * d,
                                     y=at[1] + math.sin(ang) * d, r=r * (0.9 + 0.2 * rng.random()), seed=seed * 100 + i,
                                     heading=rng.random() * 6.28, born=appear, index=i, state=dict(state or {})))
            self._n += 1

    def at(self, t, group, behavior, subset=None, **kw):
        self.schedule.append((t, group, subset, BEHAVIORS[behavior], kw))
        self.schedule.sort(key=lambda e: e[0])

    def step(self, t, dt):
        for ev in [e for e in self.schedule if e[0] <= t and not e[-1].get("_done")]:
            t0, g, subset, cls, kw = ev
            kw["_done"] = True
            members = [a for a in self.agents if a.alive and a.group == g]
            if subset is not None:
                members = [members[i] for i in subset if i < len(members)]
            clean = {k: v for k, v in kw.items() if not k.startswith("_")}
            for a in members:
                a.behavior = cls(**clean); a.behavior.start(a, t, self)
        for a in list(self.agents):
            if a.alive and a.behavior is not None and t >= a.born:
                if a.behavior.update(a, t, dt, self):
                    if not isinstance(a.behavior, (Apoptosis,)):
                        a.behavior = Rest(jitter=0.3); a.behavior.start(a, t, self)
        for f in self.fields:
            f.update(t, dt, self)
        self.t = t

    def tracker(self, ref):
        g = self.group(ref)
        if not g:
            return None
        return sum(a.x for a in g) / len(g), sum(a.y for a in g) / len(g)
