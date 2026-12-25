"""Sincronía labial sobre vídeo real: pesos MuseTalk 1.5 (MIT) + Whisper tiny + MediaPipe Face Landmarker (Apache-2.0).

Implementación propia de la inferencia: no usa DWPose, S3FD ni el segmentador facial del proyecto original, cuyos datos
o pesos tienen restricciones no comerciales. Solo se modifica la mitad inferior del rostro y solo mientras hay habla.

    python -m studio.generation.labios entrada.mp4 voz.wav salida.mp4 [--desfase 0.0] [--habla 0.0:1.9]
"""
from __future__ import annotations
import argparse
import json
import subprocess
import urllib.request
from pathlib import Path

import numpy as np

HF = "https://huggingface.co/"
PESOS = {"unet.pth": HF + "TMElyralab/MuseTalk/resolve/main/musetalkV15/unet.pth", "musetalk.json": HF + "TMElyralab/MuseTalk/resolve/main/musetalkV15/musetalk.json",
         "face_landmarker.task": "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"}
OVALO = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
LABIOS = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
INTERIOR = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]
NARIZ, BARBILLA = 5, 152


def _pesos(d):
    d = Path(d); d.mkdir(parents=True, exist_ok=True)
    for n, u in PESOS.items():
        if not (d / n).exists():
            t = d / (n + ".part"); urllib.request.urlretrieve(u, t); t.replace(d / n)
    return d


def leer(f):
    r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", str(f)], capture_output=True, check=True).stdout)["streams"][0]
    n, d = map(int, r["r_frame_rate"].split("/")); w, h = r["width"], r["height"]
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, h, w, 3).copy(), n / d


def puntos(frames, fps, modelo):
    """Puntos faciales por fotograma, interpolados si falta alguno y suavizados. Error si el rostro no se ve en ≥ 80 %."""
    import mediapipe as mp
    from scipy.ndimage import gaussian_filter1d
    V = mp.tasks.vision
    o = V.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(modelo)), running_mode=V.RunningMode.VIDEO, num_faces=1)
    h, w = frames.shape[1:3]; P, ok = np.zeros((len(frames), 478, 2)), np.zeros(len(frames), bool)
    with V.FaceLandmarker.create_from_options(o) as d:
        for i, f in enumerate(frames):
            r = d.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(f)), round(i * 1000 / fps))
            if r.face_landmarks:
                P[i] = [(p.x * w, p.y * h) for p in r.face_landmarks[0]][:478]; ok[i] = True
    if ok.mean() < 0.8:
        raise ValueError(f"Rostro visible solo en el {ok.mean():.0%} de los fotogramas")
    x = np.arange(len(P)); g = np.flatnonzero(ok); q = P.reshape(len(P), -1)
    q = np.stack([np.interp(x, g, q[g, j]) for j in range(q.shape[1])], 1)
    return gaussian_filter1d(q, 1.0, axis=0).reshape(P.shape)


def cajas(P, w, h):
    from scipy.ndimage import gaussian_filter1d
    o = P[:, OVALO]; y2 = P[:, BARBILLA, 1]; ym = P[:, NARIZ, 1]
    c = np.stack([o[..., 0].min(1), 2 * ym - y2, o[..., 0].max(1), y2 + 0.045 * (y2 - ym) * 2], 1)
    c = gaussian_filter1d(c, 2.0, axis=0).round().astype(int)
    c[:, [0, 2]] = c[:, [0, 2]].clip(0, w); c[:, [1, 3]] = c[:, [1, 3]].clip(0, h)
    return c


def audio_por_cuadro(wav, n, fps, desfase, dev, dt):
    import torch
    from transformers import WhisperFeatureExtractor, WhisperModel
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(b, np.float32); a = np.concatenate([np.zeros(round(desfase * 16000), np.float32), a])[: round(n / fps * 16000) + 16000]
    fx = WhisperFeatureExtractor.from_pretrained("openai/whisper-tiny"); enc = WhisperModel.from_pretrained("openai/whisper-tiny").encoder.to(dev, dt).eval(); H = []
    for i in range(0, max(1, len(a)), 480000):
        x = fx(a[i:i + 480000], sampling_rate=16000, return_tensors="pt").input_features.to(dev, dt)
        with torch.no_grad():
            H.append(torch.stack(enc(x, output_hidden_states=True).hidden_states, 2)[0])
    H = torch.cat(H); z = torch.zeros_like(H[:4]); H = torch.cat([z, H, z, z, z])       # ventana de 10 pasos de 20 ms centrada en el cuadro
    pe = torch.zeros(50, 384); p = torch.arange(50)[:, None]; k = torch.exp(torch.arange(0, 384, 2) * (-np.log(10000.0) / 384)); pe[:, 0::2] = torch.sin(p * k); pe[:, 1::2] = torch.cos(p * k)
    return torch.stack([H[int(i * 50 / fps):][:10].reshape(50, 384) for i in range(n)]) + pe.to(dev, dt)


def _mascara(P, caja, h, w):
    """Labios y su recorrido vertical, con borde difuminado: conserva bigote, barba, pómulos, cuello y fondo originales."""
    import cv2
    x1, y1, x2, y2 = caja; m = np.zeros((h, w), np.float32); lado = max(8, x2 - x1); L = P[LABIOS]
    c = L.mean(0); eje = P[BARBILLA] - P[NARIZ]; eje = eje / (np.linalg.norm(eje) or 1); lat = np.array([-eje[1], eje[0]])
    d = L - c; u, v = d @ lat, d @ eje; u = u * 1.12; v = np.where(v > 0, v + 0.085 * lado, v - 0.012 * lado)
    q = c + u[:, None] * lat + v[:, None] * eje
    cv2.fillConvexPoly(m, cv2.convexHull(q.round().astype(np.int32)), 1.0)
    return cv2.GaussianBlur(m, (0, 0), max(1.2, lado * 0.022))


def _realzar(r, ref):
    """Iguala nitidez y grano del parche (256 px) a los del rostro original."""
    import cv2
    g = r.astype(np.float32); alta = lambda x: x - cv2.GaussianBlur(x, (0, 0), 1.6)
    hg, ho = alta(g), alta(ref.astype(np.float32)); k = float(np.clip(ho.std() / max(hg.std(), 1e-3), 1.0, 1.9))
    return g + (k - 1) * hg


def _precision(dev):
    """float16 en GPU; bfloat16 solo en procesadores con soporte propio (sin él es más lento que float32)."""
    import torch
    if dev == "cuda": return torch.float16
    try: return torch.bfloat16 if "amx_bf16" in Path("/proc/cpuinfo").read_text() else torch.float32
    except OSError: return torch.float32


def _tono(parche, ref, P, caja):
    """Diferencia media de color de la piel de los labios (sin el interior de la boca) entre el rostro original y el generado."""
    import cv2
    q = lambda k: (P[k] - np.array(caja[:2])).round().astype(np.int32); m = np.zeros(ref.shape[:2], np.uint8)
    cv2.fillPoly(m, [q(LABIOS)], 1); cv2.fillPoly(m, [q(INTERIOR)], 0)
    return ref[m > 0].mean(0) - parche[m > 0].mean(0) if m.sum() > 20 else np.zeros(3)


def sincronizar(video, wav, salida, pesos, desfase=0.0, habla=None, lote=4):
    import cv2
    import torch
    from diffusers import AutoencoderKL, UNet2DConditionModel
    d = _pesos(pesos); dev = "cuda" if torch.cuda.is_available() else "cpu"; dt = _precision(dev)
    F, fps = leer(video); n, h, w = F.shape[:3]; P = puntos(F, fps, d / "face_landmarker.task"); C = cajas(P, w, h)
    A = audio_por_cuadro(wav, n, fps, desfase, dev, dt)
    vae = AutoencoderKL.from_pretrained("stabilityai/sd-vae-ft-mse").to(dev, dt).eval()
    with torch.device("cpu"):
        un = UNet2DConditionModel(**json.loads((d / "musetalk.json").read_text()))
    un.load_state_dict(torch.load(d / "unet.pth", map_location="cpu", weights_only=True)); un = un.to(dev, dt).eval()
    peso = np.ones(n, np.float32)
    if habla:                                        # entrada y salida graduales: fuera del diálogo queda la actuación original
        t = np.arange(n) / fps; peso = np.clip(np.minimum((t - habla[0] + 0.12) / 0.12, (habla[1] + 0.16 - t) / 0.16), 0, 1).astype(np.float32)
    idx = np.flatnonzero(peso > 0); out = F.copy(); R = {}; tiempo = torch.tensor([0], device=dev)
    with torch.no_grad():
        for s in range(0, len(idx), lote):
            I = idx[s:s + lote]; recorte = lambda K: torch.from_numpy(np.stack([cv2.resize(F[i, C[i, 1]:C[i, 3], C[i, 0]:C[i, 2]], (256, 256), interpolation=cv2.INTER_LANCZOS4) for i in K])).permute(0, 3, 1, 2).to(dev, dt) / 127.5 - 1
            x = recorte(I); m = x.clone(); m[:, :, 128:] = -1
            z = lambda v: vae.encode(v).latent_dist.mean * vae.config.scaling_factor
            y = un(torch.cat([z(m), z(x)], 1), tiempo, encoder_hidden_states=A[I]).sample
            r = ((vae.decode(y / vae.config.scaling_factor).sample.float().clamp(-1, 1) + 1) * 127.5).permute(0, 2, 3, 1).cpu().numpy()
            for j, i in enumerate(I):
                x1, y1, x2, y2 = C[i]; R[i] = cv2.resize(r[j], (x2 - x1, y2 - y1), interpolation=cv2.INTER_LANCZOS4)
    # un único ajuste de color para todo el plano: el modelo tiende a pintar los labios, y corregir cuadro a cuadro parpadearía
    tono = np.median([_tono(R[i], F[i, C[i, 1]:C[i, 3], C[i, 0]:C[i, 2]], P[i], C[i]) for i in R], 0) if R else 0
    for i, parche in R.items():
        x1, y1, x2, y2 = C[i]; g = out[i].astype(np.float32); parche = _realzar(parche, F[i, y1:y2, x1:x2]) + tono
        a = (_mascara(P[i], C[i], h, w)[y1:y2, x1:x2] * peso[i])[..., None]; g[y1:y2, x1:x2] = g[y1:y2, x1:x2] * (1 - a) + parche * a
        out[i] = g.clip(0, 255).round().astype(np.uint8)
    q = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", str(salida)], stdin=subprocess.PIPE)
    q.communicate(out.tobytes())
    if q.returncode:
        raise RuntimeError("FFmpeg no pudo escribir la salida")
    return {"fotogramas": n, "editados": int(len(idx)), "dispositivo": dev, "rostro_px": int(np.median(C[:, 2] - C[:, 0]))}


def apertura(video, pesos):
    """Apertura labial medida por fotograma (distancia entre labios internos / alto facial). Sirve para verificar la sincronía."""
    F, fps = leer(video); P = puntos(F, fps, _pesos(pesos) / "face_landmarker.task")
    return np.linalg.norm(P[:, 13] - P[:, 14], axis=1) / np.linalg.norm(P[:, 10] - P[:, BARBILLA], axis=1), fps


if __name__ == "__main__":
    a = argparse.ArgumentParser(); [a.add_argument(x) for x in ("video", "wav", "salida")]; a.add_argument("--pesos", default="models/labios"); a.add_argument("--desfase", type=float, default=0); a.add_argument("--habla")
    z = a.parse_args(); print(sincronizar(z.video, z.wav, z.salida, z.pesos, z.desfase, tuple(map(float, z.habla.split(":"))) if z.habla else None))
