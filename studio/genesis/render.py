"""Renderizador fotográfico de GÉNESIS.

Reutiliza el contexto OpenGL/EGL del motor cine3d (`studio.cine3d.renderer.context`, mismo hilo GL), pero NO su
pipeline de paleta: aquí el shader devuelve radiancia lineal HDR + profundidad, y `post.py` aplica óptica de cámara
(profundidad de campo por círculo de confusión, viñeteado, aberración cromática leve), tonemapping fílmico ACES,
gradación y grano. Así el aspecto es fotográfico y el código médico existente queda intacto.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np

SHADERS = Path(__file__).parent / "shaders"
VERT = """#version 330
in vec2 in_pos; out vec2 uv; void main(){ uv=in_pos*0.5+0.5; gl_Position=vec4(in_pos,0.0,1.0); }"""


def shader_source(scene: str) -> str:
    return (SHADERS / "common.glsl").read_text() + "\n" + (SHADERS / f"{scene}.glsl").read_text()


class SceneRenderer:
    """Un programa GLSL por escena; render(t, cam) -> float32 HxWx4 (rgb lineal, profundidad)."""

    def __init__(self, scene: str, w: int, h: int):
        from studio.cine3d.renderer import context
        self.ctx = ctx = context()
        self.w, self.h, self.scene = w, h, scene
        self.prog = ctx.program(vertex_shader=VERT, fragment_shader=shader_source(scene))
        vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.vao = ctx.vertex_array(self.prog, [(vbo, "2f", "in_pos")])
        self.tex = ctx.texture((w, h), 4, dtype="f4")
        self.fbo = ctx.framebuffer(color_attachments=[self.tex])

    def _set(self, k, v):
        if k in self.prog:
            self.prog[k].value = v

    def render(self, t: float, eye, target, fov=40.0, roll=0.0, params=(0.0, 0.0, 0.0), ss=1):
        """ss>1: supermuestreo con desplazamiento subpíxel (antialiasing estocástico ordenado)."""
        self.fbo.use()
        self._set("uRes", (float(self.w), float(self.h))); self._set("uTime", float(t))
        self._set("uEye", tuple(map(float, eye))); self._set("uTarget", tuple(map(float, target)))
        self._set("uFov", float(fov)); self._set("uRoll", float(roll))
        for i, p in enumerate(params):
            self._set(f"uP{i}", float(p))
        offs = [(0.0, 0.0)] if ss <= 1 else [((i + 0.5) / ss - 0.5, ((i * 7 % ss) + 0.5) / ss - 0.5) for i in range(ss)]
        acc = None
        for o in offs:
            self._set("uJitter", o)
            self.vao.render(mode=5)  # TRIANGLE_STRIP
            a = np.frombuffer(self.fbo.read(components=4, dtype="f4"), "f4").reshape(self.h, self.w, 4)
            acc = a.copy() if acc is None else acc + a
        out = acc / len(offs)
        return out[::-1].copy()  # OpenGL tiene el origen abajo
