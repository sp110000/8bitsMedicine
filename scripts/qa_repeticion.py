"""QA de repetición audiovisual entre episodios (V7).

Mide, sin umbrales que se presenten como garantía de originalidad:
  · hash perceptual (dHash 64 bits) por fotograma muestreado;
  · similitud estructural (SSIM global en gris 36×64) del mejor emparejamiento;
  · similitud cromática-invariante (SSIM sobre bordes Sobel) para detectar
    «cambios exclusivamente cromáticos»;
  · reutilización declarada: plantilla, mundo y trayectoria de cámara de cada plano.
Excluye la apertura (1 s) y los créditos (cola posterior a los planos).

Uso: python3 scripts/qa_repeticion.py 07 08 … [--fps 1] [--out docs/v11/auditoria_v7]
"""
import argparse, glob, json, os, subprocess, sys
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def planos(nn):
    out = []
    for d in sorted(glob.glob(f"{R}/projects/bysp/ep{nn}/final/E*"), key=lambda p: int(p.rsplit("E", 1)[1])):
        s = json.load(open(glob.glob(d + "/*.shot.json")[0]))
        n = s.get("notes", {})
        cam = s.get("camera", {}).get("keys", [])
        out.append(dict(id=s["id"], dur=float(s["duration"]), mundo=s["world"]["type"],
                        plantilla=n.get("plantilla", "?"), cam=[k["eye"] + k["target"] for k in cam]))
    return out


def fotogramas(mp4, t0, t1, fps, w=36, h=64):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(t0), "-to", str(t1), "-i", mp4,
           "-vf", f"fps={fps},scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def dhash(f):
    # 9×8 por bloques sobre 36×64 → 64 bits
    g = f.reshape(8, 8, 9, 4).mean(axis=(1, 3))
    return (g[:, 1:] > g[:, :-1]).flatten()


def ssim(a, b):
    ma, mb = a.mean(), b.mean(); va, vb = a.var(), b.var()
    c = ((a - ma) * (b - mb)).mean(); C1, C2 = 6.5, 58.5
    return ((2 * ma * mb + C1) * (2 * c + C2)) / ((ma * ma + mb * mb + C1) * (va + vb + C2))


def bordes(f):
    gx = np.abs(np.diff(f, axis=1))[:-1]; gy = np.abs(np.diff(f, axis=0))[:, :-1]
    return gx + gy


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("eps", nargs="+")
    ap.add_argument("--fps", type=float, default=1.0); ap.add_argument("--out", default=f"{R}/docs/v11/auditoria_v7")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    E = {}
    for nn in a.eps:
        mp4 = f"{R}/output/v11/ep{nn}_final/trabajo/BySP_EP{nn}_es_1080x1920_24fps.mp4"
        P = planos(nn); tot = sum(p["dur"] for p in P)
        F = fotogramas(mp4, 1.0, 1.0 + tot, a.fps)
        # plano al que pertenece cada muestra
        lim = np.cumsum([p["dur"] for p in P]); idx = np.searchsorted(lim, np.arange(len(F)) / a.fps, side="right")
        E[nn] = dict(P=P, F=F, H=np.array([dhash(f) for f in F]), B=np.array([bordes(f) for f in F]),
                     idx=np.minimum(idx, len(P) - 1), tot=tot)
        print(nn, len(P), "planos", round(tot, 1), "s", len(F), "muestras", flush=True)
    eps = list(E); n = len(eps)
    M = np.zeros((n, n)); Mcrom = np.zeros((n, n)); detalle = []
    for i, x in enumerate(eps):
        for j, y in enumerate(eps):
            if i == j: continue
            X, Y = E[x], E[y]
            ham = (X["H"][:, None, :] != Y["H"][None, :, :]).sum(-1)      # muestras x × y
            k = ham.argmin(1)
            s_luz = np.array([ssim(X["F"][q], Y["F"][k[q]]) for q in range(len(k))])
            s_bor = np.array([ssim(X["B"][q], Y["B"][k[q]]) for q in range(len(k))])
            hm = ham.min(1)
            casi = (hm <= 10) & (s_bor >= 0.6)           # visualmente equivalente (descriptivo)
            M[i, j] = casi.mean(); Mcrom[i, j] = ((hm <= 10) & (s_bor >= 0.6) & (s_luz < 0.5)).mean()
            for p in range(len(X["P"])):
                sel = X["idx"] == p
                if not sel.any(): continue
                fr = casi[sel].mean()
                if fr >= 0.3:
                    q = np.bincount(Y["idx"][k[sel & casi]], minlength=len(Y["P"])).argmax() if (sel & casi).any() else -1
                    detalle.append(dict(plano=X["P"][p]["id"], otro_ep=y, plano_par=Y["P"][q]["id"] if q >= 0 else None,
                                        fraccion=round(float(fr), 2), segundos=round(float(fr * X["P"][p]["dur"]), 1),
                                        ssim_bordes=round(float(s_bor[sel].mean()), 2), ssim_luz=round(float(s_luz[sel].mean()), 2)))
    # reutilización declarada (plantilla/mundo/cámara)
    decl = {}
    for x in eps:
        for p in E[x]["P"]:
            decl.setdefault(p["plantilla"], []).append(p["id"])
    res = dict(episodios=eps, matriz_equivalencia=M.round(3).tolist(), matriz_solo_cromatico=Mcrom.round(3).tolist(),
               planos_compartidos=detalle, plantillas=decl,
               metodo="dHash 64b + SSIM gris 36×64 + SSIM de bordes; muestreo %.1f fps; excluye apertura y créditos. "
                      "Las cifras describen parecido; no certifican originalidad." % a.fps)
    json.dump(res, open(f"{a.out}/similitud.json", "w"), ensure_ascii=False, indent=1)
    print("\nmatriz (fracción de metraje de la fila con equivalente en la columna)")
    print("     " + " ".join(f"EP{e}" for e in eps))
    for i, x in enumerate(eps):
        print(f"EP{x} " + " ".join(f"{M[i,j]:.2f}" if i != j else "  -  " for j in range(n)))


if __name__ == "__main__":
    main()
