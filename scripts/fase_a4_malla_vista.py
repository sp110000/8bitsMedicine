"""Fase A.4 · vista directa de una malla triangular (rasterizado OpenGL, sin el raymarcher) para inspeccionar la
malla ORIGINAL sin conversión. Sombreado neutro: Lambert de llave + relleno + borde, mismo color base para todo.
Uso como módulo: render_mesh(V, F, eye, target, up, w, h, fov) -> uint8 RGB"""
import numpy as np
from studio.cine3d.renderer import context

VS = """#version 330
uniform mat4 M; in vec3 p; in vec3 n; out vec3 vn; out vec3 vp;
void main(){ vn=n; vp=p; gl_Position=M*vec4(p,1.0); }"""
FS = """#version 330
uniform vec3 eye; uniform vec3 key; uniform vec3 base; in vec3 vn; in vec3 vp; out vec4 o;
void main(){ vec3 N=normalize(vn); vec3 V=normalize(eye-vp); if(dot(N,V)<0.0) N=-N;
 float k=max(dot(N,normalize(key)),0.0); float f=max(dot(N,normalize(vec3(-key.x,0.3,-key.z))),0.0)*0.35;
 float r=pow(1.0-max(dot(N,V),0.0),3.0)*0.35; vec3 c=base*(0.22+0.78*k+f)+vec3(r);
 o=vec4(pow(c,vec3(1.0/2.2)),1.0);}"""


def _look(eye, tgt, up, fov, aspect, near, far):
    f = np.asarray(tgt, float) - eye; f /= np.linalg.norm(f); s = np.cross(f, up); s /= np.linalg.norm(s); u = np.cross(s, f)
    Vm = np.eye(4); Vm[0, :3], Vm[1, :3], Vm[2, :3] = s, u, -f; Vm[:3, 3] = -Vm[:3, :3] @ eye
    t = 1 / np.tan(np.radians(fov) / 2); P = np.zeros((4, 4))
    P[0, 0], P[1, 1] = t / aspect, t; P[2, 2] = (far + near) / (near - far); P[2, 3] = 2 * far * near / (near - far); P[3, 2] = -1
    return (P @ Vm).astype("f4")


def vertex_normals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def render_mesh(V, F, eye, target, up=(0, 1, 0), w=540, h=960, fov=40.0, key=(0.6, 0.8, 0.5), base=(0.86, 0.6, 0.52), bg=(0.03, 0.04, 0.12), ss=2):
    ctx = context(); W, H = w * ss, h * ss
    prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
    N = vertex_normals(V, F); data = np.hstack([V, N]).astype("f4")
    vbo = ctx.buffer(data.tobytes()); ibo = ctx.buffer(F.astype("i4").tobytes())
    vao = ctx.vertex_array(prog, [(vbo, "3f 3f", "p", "n")], ibo)
    eye = np.asarray(eye, float); d = np.linalg.norm(eye - np.asarray(target, float)); R = np.linalg.norm(V.max(0) - V.min(0))
    prog["M"].write(_look(eye, target, np.asarray(up, float), fov, W / H, max(d - R, d * 0.01), d + R).T.copy().tobytes())
    prog["eye"].value = tuple(eye); prog["key"].value = tuple(key); prog["base"].value = tuple(base)
    col = ctx.renderbuffer((W, H), samples=0); dep = ctx.depth_renderbuffer((W, H)); fbo = ctx.framebuffer([col], dep)
    fbo.use(); ctx.enable(ctx.DEPTH_TEST); fbo.clear(*bg, 1.0); vao.render()
    img = np.frombuffer(fbo.read(components=3), np.uint8).reshape(H, W, 3)[::-1]
    for o in (vao, vbo, ibo, fbo, col, dep, prog): o.release()
    if ss > 1: img = img.reshape(h, ss, w, ss, 3).mean((1, 3)).astype(np.uint8)
    return img
