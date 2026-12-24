"""Fase A.4 · auditoría geométrica de la malla NIH 3D 3DPX-016953 (sin modificar el original).
Uso: python scripts/fase_a4_auditar_malla.py data/externos/nih3d_3DPX-016953/original/stage_16-repaired-nih3d.stl OUT_JSON"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def read_stl(path):
    b = Path(path).read_bytes()
    n = int(np.frombuffer(b[80:84], "<u4")[0])
    assert 84 + 50 * n == len(b), "no es STL binario"
    rec = np.frombuffer(b[84:], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n)
    return b[:80], rec["n"].astype(np.float64), rec["v"].astype(np.float64)


def weld(tri, tol=1e-6):
    P = tri.reshape(-1, 3); key = np.round(P / tol).astype(np.int64)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    V = np.zeros((len(u), 3)); np.add.at(V, inv, P); V /= np.bincount(inv)[:, None]
    return V, inv.reshape(-1, 3)


def audit(path):
    hdr, Ns, T = read_stl(path)
    V, F = weld(T)
    deg = (F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 0] == F[:, 2])
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    Es = np.sort(E, 1); ue, cnt = np.unique(Es, axis=0, return_counts=True)
    # orientación consistente: cada arista interior debe aparecer una vez en cada sentido
    _, dcnt = np.unique(E, axis=0, return_counts=True)
    nc, lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V),) * 2), directed=False)
    sizes = np.bincount(lab[F[:, 0]])
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cr = np.cross(b - a, c - a); area = 0.5 * np.linalg.norm(cr, axis=1)
    vol = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)
    fn = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-30)
    nn = np.linalg.norm(Ns, axis=1); ok = nn > 0.5
    agree = float(np.mean(np.einsum("ij,ij->i", fn[ok], Ns[ok] / nn[ok, None]) > 0)) if ok.any() else None
    el = np.linalg.norm(V[ue[:, 0]] - V[ue[:, 1]], axis=1)
    C = V - V.mean(0); w, R = np.linalg.eigh(np.cov(C.T)); X = C @ R; ext = X.max(0) - X.min(0)
    return {
        "archivo": str(path), "bytes": Path(path).stat().st_size, "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "md5": hashlib.md5(Path(path).read_bytes()).hexdigest(), "cabecera_stl": hdr.rstrip(b"\0 ").decode("latin1"),
        "triangulos": int(len(F)), "vertices_soldados": int(len(V)), "triangulos_degenerados": int(deg.sum()),
        "aristas": int(len(ue)), "aristas_borde_(abiertas)": int((cnt == 1).sum()), "aristas_no_manifold_(>2)": int((cnt > 2).sum()),
        "aristas_dirigidas_repetidas_(orientacion_inconsistente)": int((dcnt > 1).sum()),
        "componentes": int(nc), "triangulos_por_componente_top10": sorted(map(int, sizes), reverse=True)[:10],
        "volumen_firmado_unidades3": vol, "normales_apuntan_afuera": vol > 0,
        "normales_guardadas_coinciden_con_orden_vertices": agree,
        "area_total_unidades2": float(area.sum()), "arista_media": float(el.mean()), "arista_p5_p95": [float(np.percentile(el, 5)), float(np.percentile(el, 95))],
        "bbox_min": V.min(0).tolist(), "bbox_max": V.max(0).tolist(), "extension_ejes_principales": sorted(map(float, ext), reverse=True),
        "autointersecciones": "no medidas aquí; NIH 3D declara 382 en el archivo de entrada (metadatos)",
    }


if __name__ == "__main__":
    r = audit(sys.argv[1]); Path(sys.argv[2]).write_text(json.dumps(r, indent=1, ensure_ascii=False)); print(json.dumps(r, indent=1, ensure_ascii=False))
