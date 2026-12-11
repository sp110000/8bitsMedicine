"""8BM BioVisual · volúmenes de distancia precalculados (prototipo Fase A.2).

Canal híbrido malla ↔ SDF:
    SDF analítica ──(sample_volume, GPU)──► rejilla ──(marching cubes)──► MALLA (.obj, editable en Blender)
    MALLA (esculpida, importada o refinada) ──(mesh_to_sdf, CPU)──► rejilla SDF n³ ──► textura 3D en el shader
El nodo SDF `{"prim": "volume", "name": …}` se comporta como cualquier primitiva: unión suave con SDF analíticas,
cortes, `nest`, `beat` (transformación de dominio) y materiales.

Los volúmenes NO se versionan en GitHub (binarios): se regeneran con scripts deterministas y se respaldan en Drive.
Cada volumen lleva un JSON de procedencia (origen, licencia, método, parámetros y SHA-256). Sin procedencia y licencia
compatible, `load` lo rechaza.
"""
from __future__ import annotations
import hashlib
import json
import time
from pathlib import Path
import numpy as np

VOL_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "volumes"
LICENSES = {"propio", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "PD"}


class VolumeError(ValueError):
    pass


# ----------------------------------------------------------------------------- malla
def grid_to_mesh(D, lo, hi):
    from skimage.measure import marching_cubes
    n = D.shape[0]; lo, hi = np.asarray(lo, float), np.asarray(hi, float); step = (hi - lo) / (n - 1)
    D = D.copy(); e = float(step.min())  # cierra la malla en el borde de la rejilla (estanca → signo bien definido)
    D[0], D[-1], D[:, 0], D[:, -1], D[:, :, 0], D[:, :, -1] = e, e, e, e, e, e
    v, f, _, _ = marching_cubes(D, 0.0, spacing=(step[2], step[1], step[0]))
    return v[:, ::-1] + lo, f[:, ::-1].astype(np.int64)  # (z,y,x) → (x,y,z); orientación hacia fuera


def _adjacency(nv, f):
    import scipy.sparse as sp
    i = np.concatenate([f[:, 0], f[:, 1], f[:, 2], f[:, 1], f[:, 2], f[:, 0]])
    j = np.concatenate([f[:, 1], f[:, 2], f[:, 0], f[:, 0], f[:, 1], f[:, 2]])
    A = sp.coo_matrix((np.ones(len(i)), (i, j)), shape=(nv, nv)).tocsr(); A.data[:] = 1.0
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    return sp.diags(1.0 / deg) @ A


def refine_mesh(v, f, taubin=(8, 0.5, -0.53), enhance=0.0, enhance_sigma=3):
    """Refinado offline (ejemplo de operación de malla imposible de expresar cómodamente como SDF analítica):
    - suavizado de Taubin (elimina el escalonado de marching cubes sin encoger la malla);
    - realce de relieve (enmascarado de enfoque geométrico): v += k·(v − suave(v)), que profundiza surcos y
      afila prominencias que la unión suave de primitivas había borrado. NO sustituye a un escultor."""
    W = _adjacency(len(v), f); v = v.copy()
    it, lam, mu = taubin
    for _ in range(it):
        v = v + lam * (W @ v - v); v = v + mu * (W @ v - v)
    if enhance:
        s = v.copy()
        for _ in range(enhance_sigma):
            s = 0.5 * s + 0.5 * (W @ s)
        v = v + enhance * (v - s)
    return v


def save_obj(path, v, f, header=""):
    with open(path, "w") as fh:
        fh.write(f"# 8bitsMedicine BioVisual · {header}\n")
        np.savetxt(fh, v, fmt="v %.5f %.5f %.5f"); np.savetxt(fh, f + 1, fmt="f %d %d %d")


def load_obj(path):
    V, F = [], []
    for ln in open(path):
        if ln.startswith("v "): V.append([float(x) for x in ln.split()[1:4]])
        elif ln.startswith("f "): F.append([int(x.split("/")[0]) - 1 for x in ln.split()[1:4]])
    return np.array(V), np.array(F, np.int64)


# ----------------------------------------------------------------------------- malla → SDF
def _surface_samples(v, f, spacing, with_normals=False):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fn = np.cross(b - a, c - a); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    k = np.maximum(1, np.ceil(area / spacing ** 2)).astype(int)
    rng = np.random.default_rng(0); idx = np.repeat(np.arange(len(f)), k)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx)); s = np.sqrt(r1)
    P = (1 - s)[:, None] * a[idx] + (s * (1 - r2))[:, None] * b[idx] + (s * r2)[:, None] * c[idx]
    if with_normals == "tri":
        return P, idx
    return (P, fn[idx]) if with_normals else P


def _pt_tri_dist(P, A, B, C):
    """Distancia exacta punto–triángulo (vectorizada; Ericson, Real-Time Collision Detection §5.1.5)."""
    ab, ac, ap = B - A, C - A, P - A
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = P - B; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = P - C; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = np.where(va + vb + vc == 0, 1e-30, va + vb + vc); v = vb / den; w = vc / den
    Q = A + ab * v[:, None] + ac * w[:, None]  # interior por defecto
    def put(mask, val):
        Q[mask] = val[mask]
    with np.errstate(divide="ignore", invalid="ignore"):
        e_bc = (va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0)
        put(e_bc, B + (C - B) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))[:, None])
        e_ac = (vb <= 0) & (d2 >= 0) & (d6 <= 0); put(e_ac, A + ac * (d2 / (d2 - d6))[:, None])
        e_ab = (vc <= 0) & (d1 >= 0) & (d3 <= 0); put(e_ab, A + ab * (d1 / (d1 - d3))[:, None])
        put((d6 >= 0) & (d5 <= d6), C); put((d3 >= 0) & (d4 <= d3), B); put((d1 <= 0) & (d2 <= 0), A)
    return np.linalg.norm(P - Q, axis=1)


def _exact_near(v, f, Q, d, near, tree, tri_of, k=8, chunk=200000):
    """Sustituye la distancia a muestras por la distancia EXACTA a los triángulos candidatos cerca de la superficie."""
    ii = np.nonzero(near)[0]
    for s0 in range(0, len(ii), chunk):
        sel = ii[s0:s0 + chunk]; _, nb = tree.query(Q[sel], k=k, workers=-1)
        T = tri_of[nb]; best = np.full(len(sel), np.inf)
        for j in range(k):
            t = T[:, j]; best = np.minimum(best, _pt_tri_dist(Q[sel], v[f[t, 0]], v[f[t, 1]], v[f[t, 2]]))
        d[sel] = best
    return d


def _parity_inside(v, f, lo, hi, n, axis, winding=False):
    """Interior por paridad de cruces de un rayo paralelo a `axis` (exacto para malla cerrada salvo autointersecciones).
    winding=True: número de devanado (suma de cruces con signo según la orientación del triángulo): las cáscaras que se
    solapan (p. ej. un esbozo de miembro modelado aparte e incrustado en el tronco) cuentan como interior."""
    a, b = [k for k in range(3) if k != axis]
    step = (hi - lo) / (n - 1); jit = np.array([1.37e-4, 2.91e-4, 0.0]) * step.min()  # evita rayos por aristas/vértices
    T = v[f]; ta, tb = T[..., a], T[..., b]
    i0 = np.clip(np.ceil((ta.min(1) - lo[a]) / step[a]), 0, n - 1).astype(int); i1 = np.clip(np.floor((ta.max(1) - lo[a]) / step[a]), 0, n - 1).astype(int)
    j0 = np.clip(np.ceil((tb.min(1) - lo[b]) / step[b]), 0, n - 1).astype(int); j1 = np.clip(np.floor((tb.max(1) - lo[b]) / step[b]), 0, n - 1).astype(int)
    na, nb = np.maximum(i1 - i0 + 1, 0), np.maximum(j1 - j0 + 1, 0); cnt = na * nb
    tri = np.repeat(np.arange(len(f)), cnt); off = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    ii = i0[tri] + off % np.maximum(na[tri], 1); jj = j0[tri] + off // np.maximum(na[tri], 1)
    px = lo[a] + ii * step[a] + jit[0]; py = lo[b] + jj * step[b] + jit[1]
    A, B, C = T[tri, 0], T[tri, 1], T[tri, 2]
    d = (B[:, b] - C[:, b]) * (A[:, a] - C[:, a]) + (C[:, a] - B[:, a]) * (A[:, b] - C[:, b])
    w1 = ((B[:, b] - C[:, b]) * (px - C[:, a]) + (C[:, a] - B[:, a]) * (py - C[:, b])) / np.where(d == 0, 1, d)
    w2 = ((C[:, b] - A[:, b]) * (px - C[:, a]) + (A[:, a] - C[:, a]) * (py - C[:, b])) / np.where(d == 0, 1, d)
    w3 = 1 - w1 - w2; ok = (d != 0) & (w1 >= 0) & (w2 >= 0) & (w3 >= 0)
    z = (w1 * A[:, axis] + w2 * B[:, axis] + w3 * C[:, axis])[ok]; col = (ii * n + jj)[ok]
    nrm_ax = np.cross(B - A, C - A)[:, axis][ok]; sg = np.where(nrm_ax > 0, 1, -1)
    span = float(hi[axis] - lo[axis]) * 4 + 10.0
    key0 = col * span + (z - lo[axis]); order = np.argsort(key0); key = key0[order]
    csum = np.concatenate([[0], np.cumsum(sg[order])])
    g = lo[axis] + np.arange(n) * step[axis]
    Ii, Jj, K = np.meshgrid(np.arange(n), np.arange(n), np.arange(n), indexing="ij")
    qk = (Ii * n + Jj) * span + (g[K] - lo[axis])
    i_hi = np.searchsorted(key, qk); i_lo = np.searchsorted(key, (Ii * n + Jj) * span - 1.0)
    if winding:  # cruces por debajo del punto: salir (normal +eje) = +1; entrar = −1 → interior si la suma < 0
        ins = (csum[i_hi] - csum[i_lo]) < 0
    else:
        ins = ((i_hi - i_lo) % 2 == 1)  # índices [a, b, axis]
    perm = [0, 0, 0]; perm[a], perm[b], perm[axis] = 0, 1, 2
    full = np.transpose(ins, np.argsort([a, b, axis]))  # → [x, y, z]
    return full.transpose(2, 1, 0)  # → [z, y, x] como la rejilla


def mesh_to_sdf(v, f, lo, hi, n=128, sign="pseudonormal", exact=False):
    """sign="paridad" (Fase A.4): signo por paridad de cruces en los 3 ejes con mayoría (2 de 3); robusto frente a
    errores de signo cerca de la superficie en mallas con autointersecciones. Por defecto, el método de la Fase A.2."""
    if sign in ("paridad", "devanado"):
        from scipy.spatial import cKDTree
        lo, hi = np.asarray(lo, float), np.asarray(hi, float); step = (hi - lo) / (n - 1)
        P, tri_of = _surface_samples(v, f, float(step.min()) * 0.25, with_normals="tri")
        g = [np.linspace(lo[i], hi[i], n) for i in range(3)]
        Z, Y, X = np.meshgrid(g[2], g[1], g[0], indexing="ij")
        Q = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1); tree = cKDTree(P)
        d, _ = tree.query(Q, workers=-1)
        if exact:  # distancia exacta a triángulos en la banda cercana (elimina el «picado» del muestreo discreto)
            d = _exact_near(v, f, Q, d, d < float(step.max()) * 2.0, tree, tri_of)
        votes = sum(_parity_inside(v, f, lo, hi, n, ax, winding=(sign == "devanado")).astype(np.int8) for ax in range(3))
        return (np.where(votes >= 2, -1.0, 1.0) * d.reshape(n, n, n)).astype(np.float32)
    return _mesh_to_sdf_pn(v, f, lo, hi, n)


def _mesh_to_sdf_pn(v, f, lo, hi, n=128):
    """SDF firmada en rejilla n³ desde una malla cerrada: distancia = vecino más próximo a muestras densas de la
    superficie (error ≤ ½ espaciado de muestreo); signo = relleno topológico de la ocupación (interior = 1)."""
    from scipy.spatial import cKDTree
    from scipy import ndimage
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); step = (hi - lo) / (n - 1)
    P, N = _surface_samples(v, f, float(step.min()) * 0.25, with_normals=True)
    tree = cKDTree(P)
    g = [np.linspace(lo[i], hi[i], n) for i in range(3)]
    Z, Y, X = np.meshgrid(g[2], g[1], g[0], indexing="ij")
    Q = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    d, ix = tree.query(Q, workers=-1)
    # signo cerca de la superficie: pseudonormal de la muestra más próxima (robusto, sin votación)
    sgn_near = np.sign(np.einsum("ij,ij->i", Q - P[ix], N[ix])).reshape(n, n, n)
    d = d.reshape(n, n, n)
    occ = np.zeros((n, n, n), bool)
    ij = np.clip(np.round((P - lo) / step).astype(int), 0, n - 1); occ[ij[:, 2], ij[:, 1], ij[:, 0]] = True
    fill = ndimage.binary_fill_holes(occ); core = fill & ~occ; out = ~fill
    # vóxeles de la cáscara: el signo lo decide la mayoría de su vecindad 3×3×3 (interior frente a exterior)
    shell_in = occ & (ndimage.uniform_filter(core.astype(np.float32), 3) > ndimage.uniform_filter(out.astype(np.float32), 3))
    inside = core | shell_in
    near = d < float(step.max()) * 2.0
    sign = np.where(near, np.where(sgn_near == 0, 1.0, sgn_near), np.where(inside, -1.0, 1.0))
    return (sign * d).astype(np.float32)


# ----------------------------------------------------------------------------- registro
def save(name, D, lo, hi, provenance):
    if provenance.get("license") not in LICENSES:
        raise VolumeError(f"licencia no compatible o ausente: {provenance.get('license')}")
    VOL_DIR.mkdir(parents=True, exist_ok=True)
    np.save(VOL_DIR / f"{name}.npy", D.astype(np.float16))
    h = hashlib.sha256((VOL_DIR / f"{name}.npy").read_bytes()).hexdigest()
    meta = {"name": name, "lo": list(map(float, lo)), "hi": list(map(float, hi)), "n": int(D.shape[0]), "dtype": "float16",
            "bytes": int(D.size * 2), "sha256": h, "created": time.strftime("%Y-%m-%d %H:%M:%S"), **provenance}
    (VOL_DIR / f"{name}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    return meta


def meta(name):
    p = VOL_DIR / f"{name}.json"
    if not p.exists():
        raise VolumeError(f"volumen '{name}' no existe (regenerar con su script de horneado)")
    m = json.loads(p.read_text())
    if m.get("license") not in LICENSES or not m.get("source"):
        raise VolumeError(f"volumen '{name}' sin procedencia/licencia compatible")
    return m


def load(name):
    m = meta(name); D = np.load(VOL_DIR / f"{name}.npy").astype(np.float32)
    return D, m


# ----------------------------------------------------------------------------- pinceles de escultura (malla)
def vertex_normals(v, f):
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def _dist_polyline(P, pts):
    pts = np.asarray(pts, float); best = np.full(len(P), np.inf)
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
        best = np.minimum(best, np.linalg.norm(P - (a + t[:, None] * ab), axis=1))
    return best


def brush_curve(v, f, pts, depth, width, profile="gauss"):
    """Pincel de surco/cresta a lo largo de una curva 3D cercana a la superficie: desplaza los vértices según su
    normal (depth < 0 → surco; > 0 → cresta) con caída gaussiana de anchura `width`. Operación de escultor
    reproducible y reutilizable (no depende del modelo)."""
    d = _dist_polyline(v, pts); w = np.exp(-(d / width) ** 2) if profile == "gauss" else np.clip(1 - d / width, 0, 1)
    return v + vertex_normals(v, f) * (depth * w)[:, None]
