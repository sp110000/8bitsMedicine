"""Control de calidad técnico y de originalidad visual de GÉNESIS.

Técnico (por MP4, con ffprobe + decodificación completa): resolución, fps, duración, códec, nº de fotogramas,
fotogramas negros accidentales, discontinuidades bruscas no declaradas, decodificación completa sin errores.

Originalidad (entre planos): firma por plano = dHash 64 bits de fotogramas muestreados + histograma de color HSV
+ mapa de bordes reducido + descriptor de cámara del manifiesto. Distinguimos:
  * reutilizar un RECURSO (mismo shader/escena con otra cámara/acción) -> permitido, se informa;
  * reutilizar un PLANO (mismo shader + firma perceptual casi idéntica) -> bloqueado salvo excepción declarada
    (p. ej. EP29 reproduce P01 de EP00 a propósito: `"reuse_exception": "GENESIS_EP00_P01"`).
Los umbrales están calibrados con pares reales (ver series/genesis/quality_reports/originality_calibration.json).
Un aprobado automático NO sustituye la revisión visual humana (hoja de contactos).
"""
from __future__ import annotations
import json, subprocess
from pathlib import Path
import numpy as np
import cv2


def probe(mp4):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                          "stream=width,height,r_frame_rate,codec_name,pix_fmt,nb_read_frames:format=duration",
                          "-of", "json", str(mp4)], capture_output=True, text=True, check=True)
    j = json.loads(out.stdout); s = j["streams"][0]
    num, den = map(int, s["r_frame_rate"].split("/"))
    return {"width": s["width"], "height": s["height"], "fps": num / den, "codec": s["codec_name"], "pix_fmt": s["pix_fmt"],
            "frames": int(s["nb_read_frames"]), "duration": float(j["format"]["duration"])}


def read_frames(mp4, step=1, size=None):
    cap = cv2.VideoCapture(str(mp4)); i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i % step == 0:
            yield i, (cv2.resize(f, size, interpolation=cv2.INTER_AREA) if size else f)
        i += 1
    cap.release()


def dhash(img):
    g = cv2.cvtColor(cv2.resize(img, (9, 8), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    return np.packbits((g[:, 1:] > g[:, :-1]).flatten())


def hamming(a, b):
    return int(np.unpackbits(np.bitwise_xor(a, b)).sum())


def technical(mp4, expect_w=1080, expect_h=1920, expect_fps=24, dur_range=(6.0, 10.5), allowed_cuts=()):
    p = probe(mp4)
    lum, diffs, prev, decoded = [], [], None, 0
    for i, f in read_frames(mp4, 1, (135, 240)):
        decoded += 1
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
        lum.append(float(g.mean()))
        if prev is not None:
            diffs.append(float(np.abs(g - prev).mean()))
        prev = g
    black = [i for i, l in enumerate(lum) if l < 4.0]
    med = float(np.median(diffs)) if diffs else 0.0
    jumps = [i + 1 for i, d in enumerate(diffs) if d > max(25.0, 8 * med) and (i + 1) not in allowed_cuts]
    checks = {
        "resolution": p["width"] == expect_w and p["height"] == expect_h,
        "fps": abs(p["fps"] - expect_fps) < 1e-3,
        "duration": dur_range[0] <= p["duration"] <= dur_range[1],
        "codec_h264_yuv420p": p["codec"] == "h264" and p["pix_fmt"] == "yuv420p",
        "full_decode": decoded == p["frames"] and decoded > 0,
        "no_black_frames": not black,
        "no_unjustified_jumps": not jumps,
    }
    return {"probe": p, "decoded_frames": decoded, "black_frames": black, "jumps": jumps,
            "mean_luma": round(float(np.mean(lum)), 2), "median_interframe_diff": round(med, 3),
            "checks": checks, "pass": all(checks.values())}


def signature(mp4, samples=12):
    p = probe(mp4); step = max(1, p["frames"] // samples)
    hashes, hist, edges = [], np.zeros(48, np.float64), []
    for i, f in read_frames(mp4, step, (270, 480)):
        hashes.append(dhash(f))
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        h = np.concatenate([cv2.calcHist([hsv], [c], None, [16], [0, 256 if c else 180]).flatten() for c in range(3)])
        hist += h / h.sum()
        edges.append(cv2.resize(cv2.Canny(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), 60, 140), (27, 48), interpolation=cv2.INTER_AREA).astype(np.float32))
    return {"hashes": hashes, "hist": hist / max(len(hashes), 1), "edges": np.mean(edges, 0)}


def compare(sa, sb):
    """Distancias entre dos planos: dHash mínima entre pares de fotogramas (0–64), histograma (Bhattacharyya 0–1),
    estructura (1 − correlación de mapas de bordes)."""
    dmin = min(hamming(a, b) for a in sa["hashes"] for b in sb["hashes"])
    bh = float(cv2.compareHist(sa["hist"].astype(np.float32), sb["hist"].astype(np.float32), cv2.HISTCMP_BHATTACHARYYA))
    ea, eb = sa["edges"].flatten(), sb["edges"].flatten()
    corr = float(np.corrcoef(ea, eb)[0, 1]) if ea.std() > 0 and eb.std() > 0 else 1.0
    return {"dhash_min": dmin, "hist_bhattacharyya": round(bh, 4), "edge_struct_dist": round(1 - corr, 4)}


# Umbrales calibrados con pares reales (series/genesis/quality_reports/originality_calibration.json, Fase 3):
# positivos (recodificado / regradado / reencuadrado 6 %): dHash ≤ 3, bordes ≤ 0,27;
# negativos (5 planos distintos): dHash ≥ 18, bordes ≥ 0,71. Umbral en el hueco, con margen.
# El histograma de color NO decide: cambiar sólo el color de un plano no lo convierte en otro plano
# (regla 13 de la biblia). Se informa como dato auxiliar.
THRESH = {"dhash_min": 8, "edge_struct_dist": 0.40}


def is_same_shot(d):
    return d["dhash_min"] <= THRESH["dhash_min"] and d["edge_struct_dist"] <= THRESH["edge_struct_dist"]


def contact_sheet(mp4, out_png, cols=4, rows=3, label=""):
    p = probe(mp4); n = cols * rows; idx = set(np.linspace(0, p["frames"] - 1, n).astype(int).tolist())
    tiles = []
    for i, f in read_frames(mp4, 1, (270, 480)):
        if i in idx:
            t = f.copy()
            cv2.putText(t, f"{i/24:5.2f}s  f{i}", (8, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(t)
    while len(tiles) < n:
        tiles.append(np.zeros((480, 270, 3), np.uint8))
    grid = np.vstack([np.hstack(tiles[r * cols:(r + 1) * cols]) for r in range(rows)])
    head = np.full((48, grid.shape[1], 3), 16, np.uint8)
    cv2.putText(head, label, (10, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (235, 225, 200), 1, cv2.LINE_AA)
    cv2.imwrite(str(out_png), np.vstack([head, grid]))
    return out_png


def run_qa(manifest_path, log=print):
    man = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    out = Path(man["output_dir"]); rep = {"manifest": str(manifest_path), "shots": {}, "originality": []}
    sigs = {}
    for shot in man["shots"]:
        mp4 = out / f"{man['prefix']}_{shot['id']}_1080x1920.mp4"
        if not mp4.exists():
            rep["shots"][shot["id"]] = {"pass": False, "error": "MP4 inexistente"}; continue
        tech = technical(mp4, allowed_cuts=tuple(shot.get("cuts", [])))
        contact_sheet(mp4, out / f"{man['prefix']}_{shot['id']}_CONTACT_SHEET.png", label=f"GENESIS  {shot['id']}  {shot['title']}")
        sigs[shot["id"]] = (shot, signature(mp4))
        rep["shots"][shot["id"]] = tech
        log(f"[QA] {shot['id']}: {'OK' if tech['pass'] else 'FALLO'} {tech['checks']}")
    ids = list(sigs)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            (sa, ga), (sb, gb) = sigs[ids[i]], sigs[ids[j]]
            d = compare(ga, gb)
            same_asset = sa["scene"] == sb["scene"]
            same = is_same_shot(d)
            exc = sa.get("reuse_exception") == sb["id"] or sb.get("reuse_exception") == sa["id"]
            rep["originality"].append({"a": ids[i], "b": ids[j], **d, "same_asset": same_asset,
                                       "same_shot": same, "verdict": "EXCEPCION_DECLARADA" if (same and exc) else ("BLOQUEADO" if same else "ORIGINAL")})
    rep["all_technical_pass"] = all(s.get("pass") for s in rep["shots"].values())
    rep["originality_pass"] = all(o["verdict"] != "BLOQUEADO" for o in rep["originality"])
    rep["human_review_required"] = True
    (out / "QA.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    return rep
