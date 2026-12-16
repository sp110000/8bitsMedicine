"""Perfil MICROSCOPY: imágenes de microscopía SIMULADAS con modelos físicos explícitos y límites declarados.

Técnicas implementadas
  tirf    Fluorescencia de reflexión interna total, molécula única (ensayo de motilidad in vitro): PSF de Airy
          (λ, NA), píxel de cámara en el plano de la muestra, campo evanescente exp(−z/d), fotones de Poisson,
          fondo, ruido de lectura, fotoblanqueo, desenfoque de movimiento dentro de la exposición, pasos de 8,2 nm
          con tiempos de espera exponenciales. Produce película + quimógrafo.
  cryoem  Micrografía criogénica de transmisión de un microtúbulo decorado con kinesina: proyección del potencial
          a partir de coordenadas atómicas (PDB 4HNA), aproximación de objeto de fase débil, CTF (300 kV, Cs,
          desenfoque, contraste de amplitud, envolvente) y dosis de electrones con ruido de Poisson.
Nada de esto es un dato experimental: cada salida lleva su ficha (técnica, parámetros, resolución, límites).
"""
from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TIRF_DEFAULTS = {
    "lam_motor_nm": 510.0, "lam_mt_nm": 580.0,     # GFP (emisión) y rodamina/TAMRA-tubulina
    "na": 1.49, "px_nm": 107.0,                     # objetivo TIRF 100× NA 1,49; píxel de cámara 10,7 µm (sCMOS 6,5 µm × 1,5 aprox.)
    "fov_um": [10.0, 17.8],                         # 9:16
    "fps": 10.0, "exposure_s": 0.1,
    "n_mt": 5, "mt_len_um": [7.0, 14.0], "mt_label_per_um": 60.0,
    "landing_per_um_s": 0.15, "velocity_um_s": 0.8, "velocity_sd": 0.12, "run_length_um": 1.0,
    "step_nm": 8.2, "photons_motor": 320.0, "photons_mt_fluor": 22.0, "bleach_s": 9.0,
    "background": 14.0, "read_noise": 1.6, "qe": 0.82, "tirf_depth_nm": 110.0,
    "seed": 11, "duration_s": 12.0,
}


def airy_psf(r_nm, lam_nm, na):
    """Intensidad normalizada del disco de Airy (pico = 1)."""
    from scipy.special import j1
    v = 2 * np.pi * na * np.asarray(r_nm, float) / lam_nm
    out = np.ones_like(v)
    nz = v > 1e-9
    out[nz] = (2 * j1(v[nz]) / v[nz]) ** 2
    return out


def resolution_nm(lam_nm, na):
    """Criterio de Rayleigh (lateral)."""
    return 0.61 * lam_nm / na


class TIRFAssay:
    """Ensayo de motilidad: microtúbulos inmovilizados sobre el cubreobjetos y kinesina-GFP en solución."""

    def __init__(self, **p):
        self.p = dict(TIRF_DEFAULTS, **p)
        rng = np.random.default_rng(int(self.p["seed"])); self.rng = rng
        W, H = self.p["fov_um"]; self.W, self.H = W * 1000, H * 1000
        self.mts = []
        for _ in range(int(self.p["n_mt"])):
            L = rng.uniform(*self.p["mt_len_um"]) * 1000
            c = np.array([rng.uniform(0.15, 0.85) * self.W, rng.uniform(0.15, 0.85) * self.H])
            ang = rng.uniform(0, np.pi * 2); d = np.array([np.cos(ang), np.sin(ang)])   # d apunta al extremo +
            a = c - d * L / 2
            n = rng.poisson(self.p["mt_label_per_um"] * L / 1000)
            s = np.sort(rng.uniform(0, L, n))
            self.mts.append({"minus": a, "dir": d, "len": L, "fluor_s": s, "fluor_t_bleach": rng.exponential(self.p["bleach_s"] * 6, n)})
        # eventos de motor: aterrizaje, velocidad, recorrido, pasos discretos de 8,2 nm con esperas exponenciales
        self.events = []
        T = float(self.p["duration_s"]) + 2.0
        for i, m in enumerate(self.mts):
            k = rng.poisson(self.p["landing_per_um_s"] * m["len"] / 1000 * T)
            for _ in range(k):
                t0 = rng.uniform(-2.0, T - 0.5); s0 = rng.uniform(0, m["len"] * 0.9)
                v = max(0.2, rng.normal(self.p["velocity_um_s"], self.p["velocity_sd"])) * 1000
                run = min(rng.exponential(self.p["run_length_um"] * 1000), m["len"] - s0)
                nsteps = int(run // self.p["step_nm"])
                dwell = rng.exponential(self.p["step_nm"] / v, nsteps)
                self.events.append({"mt": i, "t0": t0, "s0": s0, "steps_t": t0 + np.cumsum(dwell), "nsteps": nsteps,
                                    "t_bleach": t0 + rng.exponential(self.p["bleach_s"]), "v_nm_s": v})

    def motor_pos(self, ev, t):
        if t < ev["t0"]:
            return None
        k = int(np.searchsorted(ev["steps_t"], t))
        if k >= ev["nsteps"] and ev["nsteps"] > 0 and t > ev["steps_t"][-1] + 0.05:
            return None                                       # se suelta al final del recorrido
        if t > ev["t_bleach"]:
            return None                                       # fotoblanqueado
        m = self.mts[ev["mt"]]
        return m["minus"] + m["dir"] * (ev["s0"] + k * self.p["step_nm"])

    def _stamp(self, img, pts, amp, lam):
        """Suma PSF de Airy integradas por píxel (supermuestreo 3×3) en posiciones subpíxel."""
        px = self.p["px_nm"]; Hh, Ww = img.shape; rad = 4
        offs = (np.arange(3) - 1) / 3.0
        for (x, y), a in zip(pts, amp):
            cx, cy = x / px, y / px
            ix, iy = int(cx), int(cy)
            x0, x1 = max(0, ix - rad), min(Ww, ix + rad + 1); y0, y1 = max(0, iy - rad), min(Hh, iy + rad + 1)
            if x0 >= x1 or y0 >= y1:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            acc = np.zeros_like(gx)
            for ox in offs:
                for oy in offs:
                    acc += airy_psf(np.hypot(gx + ox - cx, gy + oy - cy) * px, lam, self.p["na"])
            # normalización: la integral del Airy sobre el plano ≈ λ²/(π NA²) en nm² → fotones por píxel
            norm = (math.pi * (self.p["na"] / lam) ** 2) * px * px / 9.0
            img[y0:y1, x0:x1] += a * acc * norm

    def frame(self, t, n_sub=6):
        """Imagen de dos canales (fotones detectados + ruido) para la exposición que empieza en t."""
        p = self.p; px = p["px_nm"]
        Wp, Hp = int(round(self.W / px)), int(round(self.H / px))
        mt = np.zeros((Hp, Wp)); mo = np.zeros((Hp, Wp))
        for m in self.mts:
            alive = m["fluor_t_bleach"] > t
            pts = m["minus"][None, :] + m["dir"][None, :] * m["fluor_s"][alive, None]
            self._stamp(mt, pts, np.full(len(pts), p["photons_mt_fluor"]), p["lam_mt_nm"])
        ez = math.exp(-25.0 / p["tirf_depth_nm"])             # la GFP del motor está ≈ 25 nm sobre el vidrio
        for ev in self.events:
            pos = [self.motor_pos(ev, t + (k + 0.5) / n_sub * p["exposure_s"]) for k in range(n_sub)]
            pos = [x for x in pos if x is not None]
            if pos:
                self._stamp(mo, pos, np.full(len(pos), p["photons_motor"] * ez / n_sub), p["lam_motor_nm"])
        rng = np.random.default_rng(int(p["seed"] * 1000 + round(t * 1000)))
        out = []
        for img in (mt, mo):
            e = rng.poisson((img + p["background"]) * p["qe"]).astype(float)
            out.append(e + rng.normal(0, p["read_noise"], e.shape))
        return out

    def kymograph(self, i_mt, times, ch=1):
        """Quimógrafo (posición a lo largo del microtúbulo × tiempo) del canal del motor."""
        m = self.mts[i_mt]; px = self.p["px_nm"]
        n = int(m["len"] // px)
        rows = []
        for t in times:
            img = self.frame(t)[ch]
            s = np.arange(n) * px
            pts = m["minus"][None, :] + m["dir"][None, :] * s[:, None]
            xi = np.clip((pts[:, 0] / px).astype(int), 0, img.shape[1] - 1); yi = np.clip((pts[:, 1] / px).astype(int), 0, img.shape[0] - 1)
            rows.append(img[yi, xi])
        return np.array(rows)

    def card(self):
        p = self.p
        return {"technique": "TIRF de molécula única (simulación)", "lam_nm": [p["lam_motor_nm"], p["lam_mt_nm"]], "NA": p["na"],
                "pixel_nm": p["px_nm"], "rayleigh_nm": [round(resolution_nm(p["lam_motor_nm"], p["na"])), round(resolution_nm(p["lam_mt_nm"], p["na"]))],
                "fps": p["fps"], "exposure_s": p["exposure_s"], "velocity_um_s": p["velocity_um_s"], "run_length_um": p["run_length_um"],
                "limits": "Cada kinesina es un punto difractado (~200 nm): sus dominios (~8 nm) y los pasos individuales no son "
                          "visibles a esta resolución; la posición se puede localizar con precisión de nm sólo con ajuste (FIONA).",
                "sources": ["Vale RD et al. 1996, Nature 380:451 (doi:10.1038/380451a0)", "Yildiz A et al. 2004, Science 303:676",
                            "Axelrod D 1981, J Cell Biol 89:141 (TIRF)"]}


def compose_rgb(ch_mt, ch_mo, lim_mt, lim_mo):
    """LUT magenta (microtúbulos) + verde (motores), contraste FIJO (sin autoajuste por fotograma: sin parpadeo)."""
    a = np.clip((ch_mt - lim_mt[0]) / (lim_mt[1] - lim_mt[0]), 0, 1) ** 0.9
    b = np.clip((ch_mo - lim_mo[0]) / (lim_mo[1] - lim_mo[0]), 0, 1) ** 0.8
    a = a * 0.6                                            # microtúbulos como referencia tenue; motores en primer plano
    rgb = np.stack([np.maximum(a * 0.95, b * 0.25), np.maximum(b, a * 0.05), np.maximum(a * 0.85, b * 0.3)], -1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def _upscale(rgb, W, H):
    """Ampliación por vecino más cercano: el píxel de cámara se ve tal cual (honestidad de muestreo)."""
    im = Image.fromarray(rgb)
    k = max(1, min(W // im.width, H // im.height))
    im = im.resize((im.width * k, im.height * k), Image.NEAREST)
    can = Image.new("RGB", (W, H), (0, 0, 0)); can.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return can, k


def scale_bar(img, px_nm, k, um=2.0, margin=0.06):
    d = ImageDraw.Draw(img); W, H = img.size
    L = int(round(um * 1000 / px_nm * k)); x1 = int(W * (1 - margin)); y = int(H * (1 - margin * 1.2))
    d.rectangle([x1 - L, y, x1, y + max(4, H // 240)], fill=(240, 240, 240))
    return img


def render_shot_micro(spec, out_root, frames=None, log=print, should_stop=None):
    """Igual contrato que render.shot.render_shot: <out>/<hash>/master/fNNNNN.png + shot.json."""
    from .shot import shot_hash, code_version
    m = spec.get("microscopy", {}); tech = m.get("technique", "tirf")
    hsh = shot_hash(spec); out = Path(out_root) / hsh; md = out / "master"; md.mkdir(parents=True, exist_ok=True)
    fps = float(spec.get("fps", 10)); n = int(round(float(spec["duration"]) * fps)); W, H = spec.get("size", [1080, 1920])
    report = {"hash": hsh, "frames": n, "times_s": {}, "id": spec.get("id"), "spec": spec, "code_version": code_version(spec["world"]["type"]),
              "size": [W, H], "fps": fps, "ss": 1, "profile": "microscopy"}
    if tech != "tirf":
        raise ValueError(f"técnica de película no implementada: {tech} (cryoem: sólo imagen fija, ver cryoem_micrograph)")
    params = {k: v for k, v in m.items() if k != "technique"}
    params.setdefault("duration_s", float(spec["duration"]) + float(spec.get("t0", 0)))
    sim = TIRFAssay(**params); report["card"] = sim.card()
    p = sim.p; bg = p["background"] * p["qe"]
    lim_mt = (bg + 2, bg + p["photons_mt_fluor"] * 5.0); lim_mo = (bg + 3, bg + p["photons_motor"] * 0.22)
    todo = [i for i in (frames if frames is not None else range(n)) if not (md / f"f{i:05d}.png").exists()]
    for i in todo:
        if should_stop and should_stop():
            break
        t1 = time.time(); t = float(spec.get("t0", 0)) + i / fps
        a, b = sim.frame(t)
        img, k = _upscale(compose_rgb(a, b, lim_mt, lim_mo), W, H)
        scale_bar(img, p["px_nm"], k, float(m.get("scale_bar_um", 2.0)))
        tmp = md / f".f{i:05d}.tmp.png"; img.save(tmp); os.replace(tmp, md / f"f{i:05d}.png")
        report["times_s"][str(i)] = round(time.time() - t1, 3)
    ts = list(report["times_s"].values())
    report["mean_s_per_frame"] = round(float(np.mean(ts)), 3) if ts else None
    report["complete"] = all((md / f"f{i:05d}.png").exists() for i in range(n))
    (out / "shot.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    report["dir"] = str(out)
    return report


def kymograph_png(spec, out_png, i_mt=None, H_out=1920, W_out=1080, annotate=True):
    """Quimógrafo del microtúbulo más largo (eje vertical = tiempo, horizontal = posición; pendiente = velocidad)."""
    m = spec.get("microscopy", {}); params = {k: v for k, v in m.items() if k != "technique"}
    params.setdefault("duration_s", float(spec["duration"]))
    sim = TIRFAssay(**params); p = sim.p
    i_mt = int(np.argmax([x["len"] for x in sim.mts])) if i_mt is None else i_mt
    times = np.arange(0, float(spec["duration"]), 1.0 / p["fps"])
    K = sim.kymograph(i_mt, times)
    bg = p["background"] * p["qe"]
    g = np.clip((K - bg - 3) / (p["photons_motor"] * 0.32), 0, 1) ** 0.8
    rgb = (np.stack([g * 0.2, g, g * 0.35], -1) * 255).astype(np.uint8)
    img, k = _upscale(rgb, W_out, H_out)
    if annotate:
        _kymo_axes(img, rgb.shape[1], rgb.shape[0], k, p, len(times), sim.mts[i_mt]["len"] / 1000)
    img.save(out_png)
    return {"png": str(out_png), "mt_length_um": round(sim.mts[i_mt]["len"] / 1000, 2), "rows": len(times), "px_nm": p["px_nm"],
            "seconds_per_row": 1.0 / p["fps"], "expected_slope_um_s": p["velocity_um_s"], "upscale": k}


def _kymo_axes(img, cols, rows, k, p, n_rows, mt_um):
    """Ejes legibles del quimógrafo: barras de escala (2 micrómetros, 2 s), sentido de los ejes y pendiente esperada.
    Sólo texto con glifos de la fuente aprobada (sin µ ni flechas)."""
    from ..cine3d.anotaciones import FONT
    W, H = img.size; ox, oy = (W - cols * k) // 2, (H - rows * k) // 2
    d = ImageDraw.Draw(img); f = ImageFont.truetype(str(FONT), 30); fs = ImageFont.truetype(str(FONT), 26)
    grey, white = (150, 150, 150), (235, 235, 235)
    d.rectangle([ox - 2, oy - 2, ox + cols * k + 1, oy + rows * k + 1], outline=(70, 70, 70), width=2)
    d.text((ox, oy - 120), "quimógrafo · un microtúbulo de %s micrómetros" % ("%.1f" % mt_um).replace(".", ","), font=f, fill=white)
    d.text((ox, oy - 75), "cada fila = un fotograma; cada traza diagonal = una kinesina", font=fs, fill=grey)
    d.text((ox, oy + rows * k + 18), "posición a lo largo del microtúbulo (horizontal)", font=fs, fill=grey)
    d.text((ox, oy + rows * k + 54), "tiempo hacia abajo (vertical)", font=fs, fill=grey)
    Lx = int(round(2000 / p["px_nm"] * k)); y0 = oy + rows * k + 110            # 2 micrómetros
    d.rectangle([ox, y0, ox + Lx, y0 + 6], fill=white); d.text((ox + Lx + 16, y0 - 12), "2 micrómetros", font=fs, fill=white)
    Ly = int(round(2.0 * p["fps"] * k)); x0 = ox + cols * k - 8                  # 2 s
    d.rectangle([x0, y0, x0 + 6, y0 + Ly], fill=white); d.text((x0 - 60, y0 + Ly / 2 - 14), "2 s", font=fs, fill=white)
    v = float(p["velocity_um_s"]); dx = v * 1000 / p["px_nm"] * k * 2.0       # recta de referencia: 2 s a la velocidad del modelo
    xa, ya = ox + 30, y0 + 70
    d.line([xa, ya, xa + dx, ya + Ly], fill=(110, 200, 140), width=3)
    d.text((xa + dx + 16, ya + Ly / 2 - 14), "pendiente de 0,8 micrómetros/s (modelo)" if abs(v - 0.8) < 1e-9 else
           "pendiente de %s micrómetros/s (modelo)" % ("%.2f" % v).replace(".", ","), font=fs, fill=(110, 200, 140))
    d.text((ox, H - 70), "datos simulados (no experimentales) · Vale et al. 1996", font=fs, fill=grey)


# ------------------------------------------------------------------------------------------------ crio-ME
CRYOEM_DEFAULTS = {"kv": 300.0, "cs_mm": 2.7, "defocus_um": 1.6, "amp_contrast": 0.07, "b_factor": 120.0,
                   "dose_e_A2": 40.0, "px_A": 1.0, "decorated": True, "length_nm": 190.0, "lowpass_A": 4.0, "seed": 5}


def electron_wavelength_A(kv):
    V = kv * 1e3
    return 12.2643 / math.sqrt(V * (1 + 0.978466e-6 * V))


def cryoem_micrograph(out_png, size=(1080, 1920), **kw):
    """Micrografía simulada de un microtúbulo (13 PF) decorado con dominios motores de kinesina (PDB 4HNA)."""
    from scipy.ndimage import gaussian_filter
    from ..molecular import pdb as P, surface as S
    from ..molecular.assets import MT, _lattice_frame
    p = dict(CRYOEM_DEFAULTS, **kw); rng = np.random.default_rng(int(p["seed"]))
    f = P.fetch("4HNA"); A = P.atoms(f, chains="ABK")
    R, o = _lattice_frame(A)
    D = S.to_local(A["xyz"], R, o) * 10.0                      # Å, marco del dímero (x = α→β, eje del PF)
    Z = {"C": 6, "N": 7, "O": 8, "S": 16, "P": 15, "MG": 12}
    w = np.array([Z.get(e, 6) for e in A["element"]], float)
    keep = np.isin(A["chain"], ["A", "B"] + (["K"] if p["decorated"] else []))
    keep &= ~((A["chain"] == "K") & (A["resseq"] > 337))
    D, w = D[keep], w[keep]
    Rad = MT["radius_nm"] * 10; rise = MT["rise_per_pf_nm"] * 10; per = MT["period_nm"] * 10
    W, H = size; px = p["px_A"]; L = p["length_nm"] * 10
    img = np.zeros((H, W))
    nd = int(L // per) + 3
    for k in range(13):
        ang = 2 * np.pi * k / 13; y = D[:, 1] + Rad; z = D[:, 2]
        Y = y * np.cos(ang) - z * np.sin(ang)                 # proyección a lo largo del haz (eje Z del mundo)
        for n in range(-1, nd):
            X = D[:, 0] + k * rise + n * per                    # eje del microtúbulo → vertical de la imagen
            row = (X / px + H * 0.5 - L / (2 * px)).astype(int); col = (Y / px + W / 2).astype(int)
            ok = (row >= 0) & (row < H) & (col >= 0) & (col < W)
            np.add.at(img, (row[ok], col[ok]), w[ok])
    phi = gaussian_filter(img, 1.2 / px)                       # factor de forma atómico + B aprox.
    phi = phi / (phi.max() + 1e-9)
    # objeto de fase débil + CTF en el espacio de Fourier
    lam = electron_wavelength_A(p["kv"]); df = p["defocus_um"] * 1e4; cs = p["cs_mm"] * 1e7; A_ = p["amp_contrast"]
    ky = np.fft.fftfreq(H, d=px); kx = np.fft.fftfreq(W, d=px); K2 = ky[:, None] ** 2 + kx[None, :] ** 2
    chi = np.pi * lam * df * K2 - 0.5 * np.pi * cs * lam ** 3 * K2 ** 2
    ctf = -(math.sqrt(1 - A_ ** 2) * np.sin(chi) + A_ * np.cos(chi)) * np.exp(-p["b_factor"] * K2 / 4)
    contrast = 0.35 * np.real(np.fft.ifft2(np.fft.fft2(phi) * ctf))   # escala de contraste ilustrativa (no calibrada en V)
    I = np.clip(1.0 + contrast, 0.05, None)
    e = rng.poisson(I * p["dose_e_A2"] * px * px).astype(float)
    view = gaussian_filter(e, p["lowpass_A"] / px / 2.355)    # filtro de visualización habitual (pasa bajos)
    lo, hi = np.percentile(view, [0.5, 99.5])
    g = (np.clip((view - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(g).convert("RGB")
    d = ImageDraw.Draw(im); Lb = int(round(250 / px)); x1 = int(W * 0.94); yb = int(H * 0.93)
    d.rectangle([x1 - Lb, yb, x1, yb + 8], fill=(250, 250, 250))
    im.save(out_png)
    return {"png": str(out_png), "technique": "crio-ME de transmisión (simulación)", "kV": p["kv"], "lambda_A": round(lam, 5),
            "defocus_um": p["defocus_um"], "Cs_mm": p["cs_mm"], "amp_contrast": A_, "dose_e_A2": p["dose_e_A2"], "pixel_A": px,
            "scale_bar_nm": 25, "decorated": p["decorated"], "atoms_per_dimer": int(len(w)),
            "limits": "Proyección de coordenadas atómicas con dispersión ∝ Z; contraste no calibrado en voltios; sin hielo "
                      "explícito, deriva, daño por radiación ni MTF de detector; la red es 13-3 con costura sin modelar en detalle.",
            "sources": ["PDB 4HNA (Gigant et al. 2013)", "Erickson & Klug 1971 (CTF)", "Vulović et al. 2013, J Struct Biol 183:19"]}


def cryoem_particles(out_png, size=(540, 960), pdb_id="1KX5", n=16, px_A=1.1, defocus_um=1.6, dose_e_A2=40.0, seed=5,
                     scale_bar_nm=10, **kw):
    """Perfil «microscopía simulada» de una estructura cualquiera: campo de partículas aisladas en hielo vítreo con
    orientaciones aleatorias (como en una micrografía de análisis de partícula única). Mismo modelo físico que
    `cryoem_micrograph`: proyección ∝ Z, objeto de fase débil, CTF (300 kV) y ruido de Poisson."""
    from scipy.ndimage import gaussian_filter
    from scipy.spatial.transform import Rotation
    from ..molecular import pdb as P
    p = dict(CRYOEM_DEFAULTS, defocus_um=defocus_um, dose_e_A2=dose_e_A2, **kw); rng = np.random.default_rng(int(seed))
    A = P.atoms(P.fetch(pdb_id)); D = A["xyz"] - A["xyz"].mean(0)
    Z = {"C": 6, "N": 7, "O": 8, "S": 16, "P": 15, "MG": 12}
    w = np.array([Z.get(e, 6) for e in A["element"]], float)
    W, H = size; img = np.zeros((H, W)); px = float(px_A)
    rad = float(np.linalg.norm(D, axis=1).max()) / px; centers = []
    for _ in range(4000):
        if len(centers) >= n:
            break
        c = rng.uniform([rad, rad], [W - rad, H - rad])
        if all(np.hypot(*(c - q)) > 2.05 * rad for q in centers):
            centers.append(c)
    for c in centers:
        X = Rotation.random(random_state=int(rng.integers(1 << 30))).apply(D) / px
        col = (X[:, 0] + c[0]).astype(int); row = (X[:, 1] + c[1]).astype(int)
        ok = (row >= 0) & (row < H) & (col >= 0) & (col < W)
        np.add.at(img, (row[ok], col[ok]), w[ok])
    phi = gaussian_filter(img, 1.2 / px); phi = phi / (phi.max() + 1e-9)
    lam = electron_wavelength_A(p["kv"]); df = p["defocus_um"] * 1e4; cs = p["cs_mm"] * 1e7; A_ = p["amp_contrast"]
    ky = np.fft.fftfreq(H, d=px); kx = np.fft.fftfreq(W, d=px); K2 = ky[:, None] ** 2 + kx[None, :] ** 2
    chi = np.pi * lam * df * K2 - 0.5 * np.pi * cs * lam ** 3 * K2 ** 2
    ctf = -(math.sqrt(1 - A_ ** 2) * np.sin(chi) + A_ * np.cos(chi)) * np.exp(-p["b_factor"] * K2 / 4)
    contrast = 0.35 * np.real(np.fft.ifft2(np.fft.fft2(phi) * ctf))
    I = np.clip(1.0 + contrast, 0.05, None)
    e = rng.poisson(I * p["dose_e_A2"] * px * px).astype(float)
    view = gaussian_filter(e, p["lowpass_A"] / px / 2.355)
    lo, hi = np.percentile(view, [0.5, 99.5])
    g = (np.clip((view - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(g).convert("RGB"); d = ImageDraw.Draw(im)
    Lb = int(round(scale_bar_nm * 10 / px)); x1 = int(W * 0.92); yb = int(H * 0.94)
    d.rectangle([x1 - Lb, yb, x1, yb + max(3, H // 200)], fill=(250, 250, 250))
    im.save(out_png)
    return {"png": str(out_png), "technique": "crio-ME de transmisión, partículas aisladas (simulación)", "pdb": pdb_id,
            "particulas": len(centers), "kV": p["kv"], "defocus_um": p["defocus_um"], "dose_e_A2": p["dose_e_A2"],
            "pixel_A": px, "scale_bar_nm": scale_bar_nm,
            "limits": "Proyección de coordenadas atómicas (∝ Z) sin hielo explícito, deriva, daño por radiación ni MTF del "
                      "detector; contraste no calibrado. Las orientaciones son aleatorias uniformes.",
            "sources": [f"PDB {pdb_id}", "Erickson & Klug 1971 (CTF)", "Vulović et al. 2013, J Struct Biol 183:19"]}
