"""Originalidad audiovisual entre episodios (principio permanente de BySP Studios, directriz 10).

Registro histórico de planos (`data/registro/planos.jsonl`: solo huellas, ningún fotograma ni entregable) y
verificación antes de entregar un episodio:

  · equivalencia visual: huella perceptual (dHash 64 bits sobre gris) a 2 fps, emparejada sin importar el orden
    ni la velocidad; al ser en gris, detecta también los cambios solo de color;
  · trayectoria de cámara idéntica sobre el mismo mundo (claves de cámara y tipo de mundo de los manifiestos);
  · reutilización declarada: un plano puede repetir otro solo si su manifiesto declara
    notes.reuso = {"de": "<EPxx-Eyy>", "razon": "recapitulación | comparación científica | …"}; se lista en el informe.

Limitaciones conocidas (declaradas): los recortes fuertes, las simetrías y los cambios de encuadre grandes sobre la
misma animación pueden escapar a la huella; la revisión del director sigue siendo necesaria. Ningún umbral certifica
originalidad: solo bloquea repeticiones evidentes.

    python3 -m studio.production.originalidad registrar-episodio 07 MASTER.mp4 projects/bysp/ep07/final [--offset 1.0]
    python3 -m studio.production.originalidad registrar-plano EP P07-03 plano.mp4 [--spec plano.shot.json]
    python3 -m studio.production.originalidad verificar 07 [--json informe.json]   → código 2 si hay repeticiones no declaradas
"""
from __future__ import annotations

import argparse, glob, hashlib, json, os, subprocess, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
REGISTRO = ROOT / "data" / "registro" / "planos.jsonl"
FPS_HUELLA = 2.0
HAM_MAX = 6           # bits distintos (de 64) para considerar dos fotogramas visualmente equivalentes
FRAC_MIN = 0.5        # fracción de fotogramas del plano con equivalente en el otro → plano equivalente


def _frames(mp4, t0=0.0, t1=None, w=36, h=64):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(t0)] + (["-to", str(t1)] if t1 else []) + ["-i", str(mp4),
           "-vf", f"fps={FPS_HUELLA},scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def informativo(f, umbral=24.0, frac=0.15):
    """Fotograma con contenido suficiente para compararlo: ≥ 15 % de píxeles se apartan del fondo (mediana).
    Los esquemas escasos sobre fondo liso (una célula centrada en negro) dan dHash casi iguales sin ser la misma imagen."""
    return bool((np.abs(f - np.median(f)) > umbral).mean() >= frac)


def dhash(f):
    g = f.reshape(8, 8, 9, 4).mean(axis=(1, 3))
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def _cam_huella(spec):
    if not spec:
        return None
    keys = [[round(float(x), 1) for x in k.get("eye", []) + k.get("target", [])] for k in spec.get("camera", {}).get("keys", [])]
    w = spec.get("world", {})
    return hashlib.sha1(json.dumps([w.get("type"), keys], sort_keys=True).encode()).hexdigest()[:16]


def _leer():
    if not REGISTRO.exists():
        return []
    return [json.loads(x) for x in REGISTRO.read_text().splitlines() if x.strip()]


def _escribir(entradas):
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    REGISTRO.write_text("".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n" for e in entradas))


def registrar(ep, plano, mp4, spec=None, t0=0.0, dur=None):
    """Añade (o sustituye) la huella de un plano en el registro histórico."""
    F = _frames(mp4, t0, (t0 + dur) if dur else None)
    e = {"ep": str(ep), "plano": plano, "dur": round(float(dur or len(F) / FPS_HUELLA), 2),
         "mundo": (spec or {}).get("world", {}).get("type"), "camara": _cam_huella(spec),
         "reuso": (spec or {}).get("notes", {}).get("reuso"), "huellas": [f"{dhash(f):016x}" for f in F],
         "info": [informativo(f) for f in F]}
    R = [x for x in _leer() if not (x["ep"] == e["ep"] and x["plano"] == plano)] + [e]
    _escribir(sorted(R, key=lambda x: (x["ep"], x["plano"])))
    return e


def _specs(spec_dir):
    out = []
    for d in sorted(glob.glob(f"{spec_dir}/E*"), key=lambda p: int(p.rsplit("E", 1)[1])):
        s = glob.glob(d + "/*.shot.json")
        if s:
            out.append(json.load(open(s[0])))
    return out


def registrar_episodio(ep, master, spec_dir, offset=1.0):
    """Registra cada plano de un máster montado (planos consecutivos desde `offset`, sin apertura ni créditos)."""
    t = float(offset); n = 0
    for s in _specs(spec_dir):
        registrar(ep, s["id"], master, s, t, float(s["duration"])); t += float(s["duration"]); n += 1
    return n


def reemplazar(ep):
    """Marca como versión reemplazada (se conserva en el historial, no se compara) los planos registrados de un episodio."""
    R = _leer()
    for x in R:
        if x["ep"] == str(ep):
            x["reemplazado"] = True
    _escribir(R)


def registrar_doc(ep, master, plan_json, doc_dir, offset=1.0):
    """Episodio con dirección documental: planos en el orden de doc/plan.json (los gráficos avanzan el tiempo pero no se
    registran: son composiciones tipográficas propias de cada bloque). Sustituye la versión anterior del episodio."""
    reemplazar(ep); t = float(offset); n = 0
    for r in json.load(open(plan_json)):
        if r["tipo"] == "3d":
            sp = json.load(open(f"{doc_dir}/{r['E']}/{r['j']:02d}_ep{ep}_{r['E']}.shot.json"))
            registrar(ep, sp["id"], master, sp, t, float(r["dur"])); n += 1
        t += float(r["dur"])
    return n


def _bits(h):
    return np.array([[(int(x, 16) >> (63 - i)) & 1 for i in range(64)] for x in h], np.uint8)


def comparar(a, b):
    """Fracción de fotogramas de `a` con un equivalente visual en `b` (independiente del orden y la velocidad)."""
    if not a["huellas"] or not b["huellas"]:
        return 0.0
    A, B = _bits(a["huellas"]), _bits(b["huellas"])
    ham = (A[:, None, :] != B[None, :, :]).sum(-1)
    ok = ham.min(1) <= HAM_MAX
    var = np.array([bin(int(x, 16)).count("1") for x in a["huellas"]])
    ok &= (var >= 8) & (var <= 56)          # fotogramas casi uniformes (fondos lisos) no cuentan como prueba
    if a.get("info") and b.get("info"):     # esquemas escasos: solo cuentan fotogramas con contenido en ambos lados
        ia, ib = np.array(a["info"], bool), np.array(b["info"], bool)
        ham = np.where(ib[None, :], ham, 64); ok = (ham.min(1) <= HAM_MAX) & ia & (var >= 8) & (var <= 56)
    return float(ok.mean()) if ok.sum() >= 2 else 0.0


def verificar(ep, json_out=None):
    R = [x for x in _leer() if not x.get("reemplazado")]; ep = str(ep)
    mios = [x for x in R if x["ep"] == ep]; otros = [x for x in R if x["ep"] != ep]
    hallazgos = []
    for a in mios:
        for b in otros:
            fr = comparar(a, b)
            cam = a["camara"] and a["camara"] == b["camara"]
            if fr >= FRAC_MIN or cam:
                dec = a.get("reuso") or {}
                ok = bool(dec.get("razon")) and dec.get("de") in (b["plano"], f"EP{b['ep']}", b["ep"])
                hallazgos.append({"plano": a["plano"], "repite": f"EP{b['ep']} {b['plano']}", "fraccion_visual": round(fr, 2),
                                  "camara_identica": bool(cam), "declarado": ok, "razon": dec.get("razon")})
    # huella no discriminante: un plano «igual» a planos de ≥ 6 episodios distintos sin cámara común suele ser un campo
    # casi uniforme (p. ej. histología lisa): se informa para revisión humana, pero no cuenta como repetición
    for pl in {h["plano"] for h in hallazgos}:
        hs = [h for h in hallazgos if h["plano"] == pl]
        if len({h["repite"].split()[0] for h in hs}) >= 6 and not any(h["camara_identica"] for h in hs):
            for h in hs:
                h["no_discriminante"] = True
    no_dec = [h for h in hallazgos if not h["declarado"] and not h.get("no_discriminante")]
    inf = {"ep": ep, "planos": len(mios), "comparados_con": len({x['ep'] for x in otros}), "hallazgos": hallazgos,
           "repeticiones_no_declaradas": len(no_dec), "veredicto": "apto" if not no_dec else "BLOQUEADO: repetición no declarada",
           "criterio": f"dHash 64 b a {FPS_HUELLA} fps, Hamming ≤ {HAM_MAX}, ≥ {int(FRAC_MIN * 100)} % del plano; o cámara idéntica "
                       "sobre el mismo mundo. Descriptivo: no certifica originalidad."}
    if json_out:
        Path(json_out).write_text(json.dumps(inf, ensure_ascii=False, indent=1))
    return inf


def main(argv=None):
    ap = argparse.ArgumentParser(prog="originalidad"); sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("registrar-episodio"); a.add_argument("ep"); a.add_argument("master"); a.add_argument("specs"); a.add_argument("--offset", type=float, default=1.0)
    b = sp.add_parser("registrar-plano"); b.add_argument("ep"); b.add_argument("plano"); b.add_argument("mp4"); b.add_argument("--spec")
    c = sp.add_parser("verificar"); c.add_argument("ep"); c.add_argument("--json")
    x = ap.parse_args(argv)
    if x.cmd == "registrar-episodio":
        print(registrar_episodio(x.ep, x.master, x.specs, x.offset), "planos registrados")
    elif x.cmd == "registrar-plano":
        registrar(x.ep, x.plano, x.mp4, json.load(open(x.spec)) if x.spec else None); print("registrado")
    else:
        inf = verificar(x.ep, x.json)
        for h in inf["hallazgos"]:
            print(f"  {h['plano']} ≈ {h['repite']}  visual {h['fraccion_visual']:.2f}  cámara idéntica {h['camara_identica']}  "
                  f"{'declarado: ' + str(h['razon']) if h['declarado'] else 'NO DECLARADO'}")
        print(f"EP{inf['ep']}: {inf['veredicto']} ({inf['repeticiones_no_declaradas']} no declaradas, {inf['planos']} planos)")
        return 0 if not inf["repeticiones_no_declaradas"] else 2


if __name__ == "__main__":
    sys.exit(main())
