"""Rótulos en GPU (ruta industrial, PIPE_VERSION gpu-post-3).

En la v4 cada fotograma rasterizaba en CPU una capa RGBA de 1080×1920 (texto, halo, guardado .npy) en procesos
aparte: con 2 T4 y 4 vCPU las GPU esperaban 40–105 s por plano. Ahora:

1. Prerasterización + caché: cada texto distinto se rasteriza UNA vez (texto + halo oscuro + placa translúcida) como
   un sprite RGBA pequeño y se sube a la GPU; se reutiliza en todos los fotogramas (y planos del mismo proceso).
2. Por fotograma solo se calcula la geometría (proyección del ancla, disposición sin solapes, aparición/desaparición)
   y la oclusión, leyendo de la GPU una ventana de 5×5 píxeles de profundidad/material por ancla (no el búfer entero).
3. Composición en GPU: sprites como cuadriláteros texturizados y líneas guía/puntos de ancla como campos de distancia
   con halo, mezclados sobre el fotograma terminado antes de la conversión a YUV.

Legibilidad (directriz v5): cuerpo 2,8 % del ancho (antes 2,4 %), placa oscura translúcida bajo el texto, halo, línea
guía de ≥ 2 px con contorno oscuro y punto de ancla con anillo.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE_FRAC = 0.028          # cuerpo del rótulo (fracción del ancho de salida)
PLATE_ALPHA = 0.46         # placa oscura bajo el texto
INK = (236, 238, 242)

VERT_Q = """#version 330
in vec2 in_pos; uniform vec4 uRect; uniform vec2 uOut; out vec2 uv; out vec2 px;
void main(){ uv = in_pos*0.5+0.5; px = uRect.xy + uv*uRect.zw;
  gl_Position = vec4(px/uOut*2.0-1.0, 0.0, 1.0); }"""
FRAG_SPR = """#version 330
uniform sampler2D uSpr; uniform float uA; in vec2 uv; in vec2 px; out vec4 o;
void main(){ vec4 c = texture(uSpr, vec2(uv.x, uv.y)); o = vec4(c.rgb, c.a*uA); }"""
FRAG_LINE = """#version 330
uniform vec2 uP0, uP1; uniform float uW, uR, uA; uniform vec3 uInk; in vec2 uv; in vec2 px; out vec4 o;
float seg(vec2 p, vec2 a, vec2 b){ vec2 ab=b-a; float h=clamp(dot(p-a,ab)/max(dot(ab,ab),1e-6),0.0,1.0); return length(p-a-ab*h); }
void main(){ float dl = seg(px, uP0, uP1) - uW*0.5; float dc = length(px-uP1) - uR;
  float core = max(clamp(0.5-dl,0.0,1.0)*0.82, clamp(0.5-dc,0.0,1.0));
  float d = min(dl, dc); float halo = clamp(1.0 - max(d,0.0)/(uW*1.6+1.5), 0.0, 1.0)*0.55;
  float a = core + halo*(1.0-core); vec3 c = mix(vec3(0.05), uInk, core/max(a,1e-4));
  o = vec4(c, a*uA); }"""


def _sprite(text, size, plate=True):
    """Texto → RGBA (sin premultiplicar) con halo y placa. Se calcula una vez por (texto, tamaño)."""
    from ..cine3d.anotaciones import font
    f = font(size); bb = f.getbbox(text); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad = int(round(size * 0.42)); k = max(3, int(size * 0.18) | 1)
    w, h = int(tw + 2 * pad), int(th + 2 * pad)
    txt = Image.new("L", (w, h), 0); ImageDraw.Draw(txt).text((pad - bb[0], pad - bb[1]), text, font=f, fill=255)
    ta = np.asarray(txt, np.float32) / 255.0
    halo = np.asarray(txt.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(k * 0.6)), np.float32) / 255.0 * 0.7
    base = halo
    if plate:
        pl = Image.new("L", (w, h), 0); ImageDraw.Draw(pl).rounded_rectangle((0, 0, w - 1, h - 1), radius=int(size * 0.35), fill=255)
        base = np.maximum(base, np.asarray(pl.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0 * PLATE_ALPHA)
    a = ta + base * (1 - ta)
    rgb = (np.array(INK, np.float32) * ta[..., None] + 12.0 * base[..., None] * (1 - ta[..., None])) / np.maximum(a[..., None], 1e-4)
    off = (pad - bb[0], pad - bb[1])          # posición del origen del texto dentro del sprite
    return np.dstack([rgb.clip(0, 255), a * 255]).astype(np.uint8), off


class RotulosGPU:
    def __init__(self, ctx, out_w, out_h):
        self.ctx, self.W, self.H = ctx, out_w, out_h
        vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.ps = ctx.program(vertex_shader=VERT_Q, fragment_shader=FRAG_SPR)
        self.pl = ctx.program(vertex_shader=VERT_Q, fragment_shader=FRAG_LINE)
        self.vs = ctx.vertex_array(self.ps, [(vbo, "2f", "in_pos")]); self.vl = ctx.vertex_array(self.pl, [(vbo, "2f", "in_pos")])
        for p in (self.ps, self.pl):
            p["uOut"].value = (float(out_w), float(out_h))
        self.cache = {}; self.rasterizados = 0

    def sprite(self, text, size, plate=True):
        key = (text, round(size, 2), plate)
        if key not in self.cache:
            img, off = _sprite(text, size, plate)
            t = self.ctx.texture((img.shape[1], img.shape[0]), 4, np.ascontiguousarray(img[::-1]).tobytes())
            t.filter = (0x2601, 0x2601); self.cache[key] = (t, off, img.shape[1], img.shape[0]); self.rasterizados += 1
        return self.cache[key]

    def dibujar(self, fbo, items):
        """items: dicts {"tipo": "texto", "text", "size", "pos": (x, y) origen del texto en píxeles de imagen, "a"}
        o {"tipo": "guia", "p0", "p1", "a"} (y hacia abajo, como PIL). Mezcla sobre fbo (salida, y GL hacia arriba)."""
        if not items:
            return
        c = self.ctx; fbo.use(); c.viewport = (0, 0, self.W, self.H)
        c.enable(c.BLEND); c.blend_func = (c.SRC_ALPHA, c.ONE_MINUS_SRC_ALPHA, c.ZERO, c.ONE)
        lw = max(2.0, self.W / 540); r = max(3.0, self.W / 300)
        try:
            for it in items:
                if it["a"] <= 0.01:
                    continue
                if it["tipo"] == "guia":
                    (x0, y0), (x1, y1) = it["p0"], it["p1"]; m = lw * 3 + r + 4
                    lx, hx, ly, hy = min(x0, x1) - m, max(x0, x1) + m, min(y0, y1) - m, max(y0, y1) + m
                    self.pl["uRect"].value = (lx, self.H - hy, hx - lx, hy - ly)
                    self.pl["uP0"].value = (x0, self.H - y0); self.pl["uP1"].value = (x1, self.H - y1)
                    self.pl["uW"].value = lw; self.pl["uR"].value = r; self.pl["uA"].value = float(it["a"])
                    self.pl["uInk"].value = tuple(v / 255.0 for v in INK); self.vl.render(mode=0x0005)
                else:
                    t, off, w, h = self.sprite(it["text"], it["size"], it.get("plate", True))
                    x, y = it["pos"][0] - off[0], it["pos"][1] - off[1]
                    t.use(location=0); self.ps["uSpr"].value = 0; self.ps["uA"].value = float(it["a"])
                    self.ps["uRect"].value = (float(x), float(self.H - y - h), float(w), float(h)); self.vs.render(mode=0x0005)
        finally:
            c.disable(c.BLEND)


def ajustar(texto, size, ancho):
    """Parte un texto en líneas que caben en `ancho` px (por « · » primero, luego por palabras)."""
    from ..cine3d.anotaciones import font
    f = font(size)
    if f.getlength(texto) <= ancho:
        return [texto]
    piezas = texto.split(" · "); lineas, cur = [], ""
    for pz in piezas:
        cand = pz if not cur else cur + " · " + pz
        if f.getlength(cand) <= ancho:
            cur = cand; continue
        if cur:
            lineas.append(cur)
        cur = ""
        for w in pz.split(" "):
            c2 = w if not cur else cur + " " + w
            if f.getlength(c2) <= ancho or not cur:
                cur = c2
            else:
                lineas.append(cur); cur = w
    if cur:
        lineas.append(cur)
    return lineas


def plan(spec, world, st, t, eye, tgt, fov, roll, up, W, H, project, ventana, lang="es", qa=None):
    """Geometría de los rótulos del fotograma (sin rasterizar). ventana(x, y) → (prof, mat) 5×5 en la resolución de
    render alrededor del píxel de salida (x, y) o None. Misma regla de oclusión que layers._visible."""
    from ..cine3d import anotaciones as an
    from ..cine3d.looks import INDEX
    from .layers import _text
    size = W * SIZE_FRAC; A = world.anchors(st); vis = []
    for lb in spec.get("labels", []):
        a, b = lb.get("t", [0, 1e9])
        if not (a <= t <= b) or lb["anchor"] not in A:
            continue
        k = max(0.0, min(1.0, (t - a) / 0.4, (b - t) / 0.4)); pa = np.asarray(A[lb["anchor"]], float)
        p = project(pa, eye, tgt, fov, roll, np.asarray(up, float), W, H)
        if p is None or not (0 <= p[0] < W and 0 <= p[1] < H):
            continue
        win = ventana(p[0], p[1])
        if win is not None:
            dep, mat = win; dist = float(np.linalg.norm(pa - np.asarray(eye, float)))
            if lb.get("mat"):
                ok = bool(np.isin(np.rint(mat), [INDEX[m] for m in lb["mat"] if m in INDEX]).any())
            else:
                ok = bool((dep >= dist - float(lb.get("r", 0.25 * dist))).any())
            if not ok:
                if qa is not None:
                    qa.append({"ancla": lb["anchor"], "t": round(t, 3), "resultado": "oculto: rótulo omitido"})
                continue
        vis.append((an.minus(_text(lb["text"], lang)), (float(p[0]), float(p[1])), k))
    items = []
    f = an.font(size)
    for (text, (ax, ay), (tx, ty), side), (_, _, k) in zip(an.place([(x[0], x[1]) for x in vis], W, H, size), vis):
        tw = f.getlength(text); bb = f.getbbox(text); yb = ty + (bb[3] + bb[1]) / 2
        x0 = tx + tw + size * 0.55 if side < 0 else tx - size * 0.55
        items.append({"tipo": "guia", "p0": (x0, yb), "p1": (ax, ay), "a": k})
        items.append({"tipo": "texto", "text": text, "size": size, "pos": (tx, ty), "a": k})
    for cp in spec.get("captions", []):
        a, b = cp.get("t", [0, 1e9])
        if a <= t <= b:
            x, y = cp.get("pos", [0.07, 0.94]); sz = W * float(cp.get("size", 0.022)) * 1.1
            alpha = max(0.0, min(1.0, (t - a) / 0.4, (b - t) / 0.4)) * 0.85
            for j, linea in enumerate(ajustar(_text(cp["text"], lang), sz, W * (1 - x) - W * 0.05)):   # nunca se corta
                items.append({"tipo": "texto", "text": linea, "size": sz, "pos": (x * W, y * H + j * sz * 1.45), "a": alpha})
    return items
