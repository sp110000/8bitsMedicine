"""EP01 · E4 «¿Cómo se reconocen?» — del corte histológico a la célula germinal primordial en 2D.

    python3 scripts/ep01_e4.py <trabajo> [--prueba]      → es/E4.mp4 y limpio/E4.mp4 (1080×1920, 24 fps)

Estructura (dos planos montados sin corte):
  E4a (sin voz, PRE s): campo histológico H&E procedimental → acercamiento → reposo → disolución al esquema
      didáctico de la CGP → reposo → rótulos de partes (secuenciales).
  E4b (narración del §4): cámara al núcleo — OCT4, NANOG, SOX17, TFAP2C se importan por el poro nuclear y se unen
      al ADN; la ARN polimerasa II transcribe y el ARNm sale al citoplasma — cámara a la membrana: KITLG se une a KIT,
      dímero, autofosforilación — cámara a la superficie inferior: la fosfatasa alcalina (TNAP, anclada por GPI)
      hidroliza un sustrato fosforilado y libera Pi — plano general con los seis marcadores a la vez.
Rótulos: sólo tras el reposo de cámara (pausa 0,45 s, paso 0,40 s, fundido 0,30 s), como el motor del director.
La sincronía con la voz se toma de las marcas de la locución (caché de voz A) si existen; si no, de una estimación.
El tejido es ORIGINAL (studio/cine3d/histologia.py): la micrografía de referencia no se incorpora a la imagen.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.cine3d import anotaciones as an, histologia as hi, celula2d as c2
from studio.cine3d.celula2d import ease, N, RN, SITIOS, ADN_Y, PORO_IMP, PORO_EXP, ANG_KIT, ANG_TNAP, normal, membrana

W, H, FPS = 1080, 1920, 24
PAUSA, PASO, FUNDE = 0.45, 0.40, 0.30
TXT = ("¿Cómo se reconocen? En el embrión humano expresan una combinación característica de proteínas: OCT4 y NANOG, "
       "asociadas a la pluripotencia; SOX17 y TFAP2C, propias del programa germinal humano; el receptor KIT en su membrana; "
       "y la enzima fosfatasa alcalina. Ningún marcador aislado basta: es la combinación la que define su identidad.")
PRE = 11.0
# silencios añadidos en la locución (tras la palabra clave, en s) para que cada acción molecular se vea completa
PAUSAS = {"humano;": 1.6, "membrana;": 2.0, "alcalina.": 1.4}


def tiempos(marcas=None, pausado=False, cortes=None):
    """Instantes (s desde el inicio de E4) de cada palabra clave; interpolación por caracteres dentro de cada frase."""
    if not marcas:
        dn = len(TXT.split()) / (125 / 60); marcas = [{"text": TXT, "start": 0.0, "end": dn}]
    T, pos = {}, 0
    for m in marcas:
        i = TXT.find(m["text"], pos); pos = i + len(m["text"])
        for k in ("OCT4", "NANOG", "SOX17", "TFAP2C", "KIT", "fosfatasa", "Ningún"):
            j = m["text"].find(k)
            if j >= 0 and k not in T: T[k] = PRE + 0.35 + m["start"] + (m["end"] - m["start"]) * j / len(m["text"])
    T["fin_voz"] = PRE + 0.35 + marcas[-1]["end"]
    if not pausado:
        cortes = [(PRE + 0.35 + c, g) for c, g in cortes] if cortes else \
                 [(PRE + 0.35 + _t_char(marcas, TXT.find(k) + len(k)), g) for k, g in PAUSAS.items()]
        T = {x: v + sum(g for tk, g in cortes if v > tk) for x, v in T.items()}
    return T


def _t_char(marcas, ci):
    pos = 0
    for m in marcas:
        i = TXT.find(m["text"], pos); pos = i + len(m["text"])
        if i <= ci <= pos: return m["start"] + (m["end"] - m["start"]) * (ci - i) / len(m["text"])
    return marcas[-1]["end"]


def tramo(t, a, b):
    return ease((t - a) / max(1e-6, b - a))


class Camara:
    """Secuencia de poses (t0, t1, centro, zoom) con interpolación suave; devuelve pose y si está en reposo."""
    def __init__(self, poses):
        self.p = poses

    def __call__(self, t):
        c, z = np.array(self.p[0][2], float), self.p[0][3]; mov = False
        for t0, t1, cc, zz in self.p[1:]:
            if t >= t1: c, z = np.array(cc, float), zz
            elif t > t0:
                u = ease((t - t0) / (t1 - t0)); c = c + (np.array(cc) - c) * u; z = z * (zz / z) ** u; mov = True; break
            else: break
        return c, z, mov


def rotulos(dt, cam, t, grupo, t_reposo, t_fin, fs):
    """grupo: [(texto, ancla_mundo, (x, y) de pantalla, alineación, [t_propio])] — aparecen en secuencia tras el reposo
    de cámara (o tras su propio instante, si es posterior); el texto queda en una columna fija de pantalla."""
    for i, g in enumerate(grupo):
        txt, q, (tx, ty), anc = g[:4]; a0 = max(t_reposo + PAUSA + PASO * i, (g[4] + PAUSA) if len(g) > 4 else 0)
        al = tramo(t, a0, a0 + FUNDE) * (1 - tramo(t, t_fin - FUNDE, t_fin))
        if al <= 0.02: continue
        x, y = cam.s(q); ex = tx - (8 if anc[0] == "l" else -8 if anc[0] == "r" else 0); ey = ty + (16 if anc[0] == "m" and ty < y else -16 if anc[0] == "m" else 0)
        dt.line([(x, y), (ex, ey)], fill=an.INK + (int(150 * al),), width=2)
        dt.ellipse((x - 4, y - 4, x + 4, y + 4), fill=an.INK + (int(200 * al),))
        dt.text((tx, ty), txt, font=fs, fill=an.INK + (int(232 * al),), anchor=anc)


def render(trabajo, marcas=None, prueba=False, pausado=False, cortes=None):
    T = tiempos(marcas, pausado, cortes); D = round(T["fin_voz"] + 2.2, 2)
    tk, tn, ts, ta = T["OCT4"], T["NANOG"], T["SOX17"], T["TFAP2C"]; tK, tF, tC = T["KIT"], T["fosfatasa"], T["Ningún"]
    tej = hi.Tejido(seed=11); ox, oy, rc, nuc = tej.objetivo
    esc = RN / nuc[2]                                 # px de esquema por µm: el núcleo histológico coincide con el del esquema
    # cámara del microscopio (µm): de 430 µm de campo a la célula, con su centro donde estará C del esquema
    h_c0, h_w0, h_w1 = (nuc[0] + 35, nuc[1] - 60), 430.0, W / esc
    h_c1 = (nuc[0] - (N[0] - W / 2) / esc, nuc[1] - (N[1] - H / 2) / esc)
    P_TF = (N[0], N[1] + 20); P_KIT = membrana(ANG_KIT, 0) + (25, 0); P_TN = membrana(ANG_TNAP, 0) + (0, -30)
    cam_poses = Camara([(0, 0, (540, 960), 1.0),
                        (PRE - 0.2, tk - 1.4, P_TF, 2.25),
                        (tK - 1.7, tK - 0.25, P_KIT, 2.4),
                        (tF - 1.6, tF - 0.2, P_TN, 2.4),
                        (tC - 0.4, tC + 1.1, (540, 960), 0.92)])
    reposos = {"tf": tk - 1.4, "kit": tK - 0.25, "tn": tF - 0.2, "fin": tC + 1.1}
    fs = an.font(W * 0.028); fsm = an.font(W * 0.024)
    out = Path(trabajo); (out / "es").mkdir(parents=True, exist_ok=True); (out / "limpio").mkdir(exist_ok=True)
    ff = lambda p: subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                     "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(p)], stdin=subprocess.PIPE)
    pe, pl = ff(out / "es/E4.mp4"), ff(out / "limpio/E4.mp4")
    cam = c2.Cam(W, H); n = int(round(D * FPS)); paso = 6 if prueba else 1
    imp0 = N + (RN + 150) * normal(PORO_IMP); poro_i = N + RN * normal(PORO_IMP); poro_e = N + RN * normal(PORO_EXP)
    act0 = membrana(ANG_TNAP, 0) + normal(ANG_TNAP) * 58; nn0 = normal(ANG_TNAP); tg0 = np.array([-nn0[1], nn0[0]])
    def pi_pos(t0, t):                                       # Pi liberado: se aleja del centro activo
        v = tramo(t, t0 + 1.1, t0 + 2.2); q = act0 + nn0 * 10
        return q + nn0 * 120 * v + tg0 * 90 * v
    llegada = {"OCT4": tk + 0.3, "NANOG": tn + 0.3, "SOX17": ts + 0.3, "TFAP2C": ta + 0.3}
    for f in range(0, n, paso):
        t = f / FPS
        # ── E4a: histología ──
        if t < 6.9 and (f == 0 or t <= 4.4 + 1 / FPS):
            u = tramo(t, 0.0, 4.4); w = h_w0 * (h_w1 / h_w0) ** u
            cc = np.array(h_c0) + (np.array(h_c1) - h_c0) * u
            hist = tej.render(cc[0], cc[1], w, W, H)
        mezcla = tramo(t, 5.7, 6.9)
        cc, z, mov = cam_poses(t); cam.set(cc, z)
        if mezcla > 0:
            img = c2.lienzo(cam); d = ImageDraw.Draw(img)
            c2.celula(d, cam, t)
            brillo = {k: tramo(t, v - 0.1, v + 0.3) * (1 - 0.5 * tramo(t, v + 0.8, v + 1.6)) + 0.5 * tramo(t, v + 0.8, v + 1.6) for k, v in llegada.items()}
            c2.nucleo(d, cam, t, brillo)
            # factores de transcripción: citoplasma → poro → sitio en el ADN
            for k, tb in llegada.items():
                u = tramo(t, tb - 1.7, tb)
                if u <= 0: continue
                dst = np.array([SITIOS[k], ADN_Y - 22]); q = c2.receptor_bezier(imp0, poro_i, dst, u) if u < 1 else dst
                c2.factor(d, cam, k, q, 0.25 * np.sin(3 * t + len(k)) * (1 - u))
            # transcripción: ARN polimerasa II y ARNm hacia el poro de salida
            tp = ta + 1.0; up = tramo(t, tp, tp + 1.6)
            if t > tp:
                xp = c2.ADN_X0 + 40 + (c2.ADN_X1 - c2.ADN_X0 - 60) * up; c2._rot_ell(d, cam, (xp, ADN_Y + 20), 24, 17, 0, c2.COL["pol"], (230, 230, 240), 1.2)
                largo = int(4 + 40 * up); cola = [(xp - 6 * i, ADN_Y + 40 + 6 * np.sin(0.7 * i + 3 * t)) for i in range(largo)]
                if t > tp + 1.6:                                                        # el ARNm viaja al citoplasma
                    v = tramo(t, tp + 1.6, tp + 3.6); dst = poro_e + 90 * normal(PORO_EXP)
                    q0 = c2.receptor_bezier(np.array(cola[0]), poro_e, dst, v)
                    cola = [(q0[0] - 5 * i * np.cos(PORO_EXP + 0.6), q0[1] - 5 * i * np.sin(PORO_EXP + 0.6) + 5 * np.sin(0.7 * i + 3 * t)) for i in range(largo)]
                c2._line(d, cam, cola, c2.COL["arnm"], 4.0)
            # KIT y KITLG
            uK = tramo(t, tK - 0.9, tK + 0.6); nk = normal(ANG_KIT); mk = membrana(ANG_KIT, t, -5)
            lig = None if t < tK - 0.9 else mk + nk * (300 - 190 * uK)
            c2.kit(d, cam, t, 1 - tramo(t, tK + 0.6, tK + 1.3), tramo(t, tK + 1.4, tK + 1.9), lig)
            if t > tK + 1.9:                                                            # señal hacia el citoplasma
                v = (t - tK - 1.9) % 1.6 / 1.6; q = mk - nk * (95 + 120 * v)
                c2._circ(d, cam, q, 10 * (1 - v) + 3, outline=c2.COL["P"], w=2)
            # TNAP: sustrato fosforilado → hidrólisis → Pi
            act, nn, tg = c2.tnap(d, cam, t, None, 0)
            for j, t0 in enumerate((tF - 0.9, tF + 1.0)):
                u = tramo(t, t0, t0 + 0.9); v = tramo(t, t0 + 1.1, t0 + 2.2)
                if u <= 0: continue
                q = act + nn * (160 - 150 * u) + tg * (60 * (1 - u) * (1 if j else -1))
                if t < t0 + 1.1: c2.sustrato_fosf(d, cam, q, True, 0.4 * j)
                else:
                    c2.sustrato_fosf(d, cam, q + nn * 140 * v - tg * 70 * v, False, 0.4 * j)
                    c2.fosfato(d, cam, pi_pos(t0, t), 7)
            esq = c2.a_pantalla(img, cam).astype(np.float32)
            if mezcla < 1: lim = hist.astype(np.float32) * (1 - mezcla) + esq * mezcla
            else: lim = esq
        else:
            lim = hist.astype(np.float32)
        lim = np.clip(lim, 0, 255).astype(np.uint8)
        # ── rótulos (sólo con cámara en reposo) ──
        tx = an._layer(W, H); dt = ImageDraw.Draw(tx)
        if t < 5.9:
            al = tramo(t, 4.4 + PAUSA, 4.4 + PAUSA + FUNDE) * (1 - tramo(t, 5.55, 5.85))
            if al > 0.02:
                dt.text((W * 0.07, H * 0.115), "corte histológico · H&E", font=fsm, fill=an.INK + (int(225 * al),))
                dt.text((W * 0.07, H * 0.115 + W * 0.034), "recreación", font=fsm, fill=an.INK + (int(170 * al),))
        L, Rr = 60, 1020
        partes = [("pseudópodo", membrana(c2.PSEUDO, t, -40), (L, 440), "lm"), ("núcleo", N + (-130, -100), (300, 380), "lm"),
                  ("nucléolo", c2.NL, (620, 380), "lm"), ("aparato de Golgi", N + (RN + 80) * normal(-0.75), (Rr, 470), "rm"),
                  ("membrana plasmática", membrana(0.75, t), (Rr, 1560), "rm"), ("mitocondria", np.array(c2.MITO[2][0], float), (Rr, 1640), "rm"),
                  ("retículo endoplásmico", N + (RN + 60) * normal(2.9), (L, 1600), "lm")]
        rotulos(dt, cam, t, partes, 6.9, PRE - 0.2, fs)
        Rp = reposos
        tfs = [("OCT4", (SITIOS["OCT4"], ADN_Y - 30), (250, 900), "mm", llegada["OCT4"]), ("NANOG", (SITIOS["NANOG"], ADN_Y - 30), (560, 880), "mm", llegada["NANOG"]),
               ("SOX17", (SITIOS["SOX17"], ADN_Y - 34), (390, 800), "mm", llegada["SOX17"]), ("TFAP2C", (SITIOS["TFAP2C"], ADN_Y - 34), (780, 830), "mm", llegada["TFAP2C"]),
               ("ADN", (c2.ADN_X1 - 20, ADN_Y - 12), (950, 990), "mm", ta + 0.3), ("ARNm", poro_e + 30 * normal(PORO_EXP), (150, 1430), "lm", ta + 3.4)]
        rotulos(dt, cam, t, tfs, Rp["tf"], tK - 1.7, fs)
        mk0 = membrana(ANG_KIT, t, -5); nk = normal(ANG_KIT)
        rotulos(dt, cam, t, [("KIT", mk0 + nk * 64 + (0, -46), (640, 660), "mm", tK + 0.6), ("KITLG", mk0 + nk * 110 + (0, -12), (930, 700), "mm", tK + 0.6),
                             ("P", mk0 - nk * 44 + (0, 34), (330, 1260), "mm", tK + 1.9)], Rp["kit"], tF - 1.6, fs)
        mt = membrana(ANG_TNAP, t); ntt = normal(ANG_TNAP)
        rotulos(dt, cam, t, [("fosfatasa alcalina", mt + ntt * 36 + (-22, 0), (540, 1380), "mm", tF), ("Pi", pi_pos(tF + 1.0, tF + 2.2), (900, 1500), "mm", tF + 2.2)],
                Rp["tn"], tC - 0.4, fs)
        rotulos(dt, cam, t, [("OCT4", (SITIOS["OCT4"], ADN_Y - 28), (L, 400), "lm"), ("SOX17", (SITIOS["SOX17"], ADN_Y - 28), (L, 470), "lm"),
                             ("NANOG", (SITIOS["NANOG"], ADN_Y - 28), (560, 400), "lm"), ("TFAP2C", (SITIOS["TFAP2C"], ADN_Y - 28), (Rr, 470), "rm"),
                             ("KIT", membrana(ANG_KIT, t) + (0, -40), (Rr, 1520), "rm"), ("fosfatasa alcalina", membrana(ANG_TNAP, t) + (0, 40), (540, 1620), "mm")],
                Rp["fin"], D + 1, fs)
        fe = np.asarray(an._composite(lim, tx))
        for _ in range(paso): pl.stdin.write(lim.tobytes()); pe.stdin.write(fe.tobytes())
    pe.stdin.close(); pl.stdin.close(); pe.wait(); pl.wait()
    return {"dur": D, "pre": PRE, "tiempos": {k: round(v, 2) for k, v in T.items()}}


if __name__ == "__main__":
    m = c = None; f = Path(sys.argv[1]) / "marcas_E4.json"
    if f.exists(): j = json.loads(f.read_text(encoding="utf-8")); m, c = j["marcas"], j["cortes"]
    info = render(sys.argv[1], m, "--prueba" in sys.argv, cortes=c)
    if m:                                                    # subtítulos de E4 con los mismos desplazamientos
        sh = lambda v: PRE + 0.35 + v + sum(g for tk, g in c if v > tk)
        from studio.cine3d.voice import to_srt
        cues = [{"text": x["text"], "start": round(sh(x["start"]), 3), "end": round(sh(x["end"] - 1e-3), 3)} for x in m]
        (Path(sys.argv[1]) / "E4.srt").write_text(to_srt(cues), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False))
