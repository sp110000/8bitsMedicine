"""Capítulo 01 · producción autónoma de un episodio, con puntos de control y medidas (sin intervención ni sondeo humano).

    python3 scripts/cap01_episodio.py <NN> [--esperar]
Etapas: (1) voz A en caché  (2) planos 3D V11 renderizados  (3) apertura  (4) escenas  (5) montaje  (6) QA  (7) entrega.
Con --esperar, las etapas 1–3 esperan (comprobación cada 2 min) a que las cadenas en segundo plano terminen.
Cada etapa es reanudable: si su salida existe y es válida, no se repite. Medidas → output/capitulo01/EPNN/medidas.json.
Entrega para revisión en el teléfono: output/capitulo01/EPNN/entrega/ (MP4, SRT, QA, hoja de contacto, referencias).
"""
import json, os, resource, shutil, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.textnorm import split_sentences
from studio.tts import voz_a_clave

NN = sys.argv[1]; ESPERAR = "--esperar" in sys.argv
# Orden del director (2026-12-16): no se producen episodios con la arquitectura 2D/2.5D. Solo con --experimental, y la
# salida queda marcada como EXPERIMENTAL (no publicable). Registro: data/estandar/capitulo01_estado.json.
_EST = json.loads((ROOT / "data/estandar/capitulo01_estado.json").read_text(encoding="utf-8"))
if str(_EST["episodios"].get(f"EP{NN}", "")).startswith(("experimental_2d", "sin_escenas")) or not _EST["estandar_aprobado"]:
    if "--experimental" not in sys.argv:
        sys.exit(f"[EP{NN}] BLOQUEADO: {_EST['produccion_bloqueada']} (estado: {_EST['episodios'].get(f'EP{NN}')}). "
                 "Para una prueba interna no publicable: --experimental")
BASE = ROOT / "output/capitulo01" / ("EXPERIMENTAL_NO_PUBLICAR" if "--experimental" in sys.argv else "") / f"EP{NN}"; TRAB = BASE / "trabajo"; ENT = BASE / "entrega"; MED = BASE / "medidas.json"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text(encoding="utf-8"))
med = json.loads(MED.read_text()) if MED.exists() else {"episodio": f"EP{NN}", "etapas": {}}


def guarda(): BASE.mkdir(parents=True, exist_ok=True); MED.write_text(json.dumps(med, ensure_ascii=False, indent=1))


def espera(nombre, ok):
    t0 = time.time()
    while not ok():
        if not ESPERAR: sys.exit(f"[EP{NN}] falta: {nombre} (use --esperar o lance la cadena correspondiente)")
        time.sleep(120)
    med["etapas"].setdefault(nombre, {})["espera_s"] = round(time.time() - t0, 1); guarda()


def voz_lista():
    c = ROOT / "output/voz_a/cache"
    return all((c / f"{voz_a_clave(f)}.wav").exists() for s in PLAN["shots"] for f in split_sentences(s.get("narration") or ""))


def planos3d_listos():
    from studio.render.shot import shot_hash
    for p in sorted((ROOT / f"projects/bysp/ep{NN}/produccion").glob("*.shot.json")):
        sp = json.loads(p.read_text()); n = int(round(float(sp["duration"]) * float(sp.get("fps", 24))))
        d = ROOT / "output/v11/shots" / shot_hash(sp) / "master"
        if not d.exists() or len(list(d.glob("f*.png"))) < n: return False
    return True


APERT = ROOT / f"output/apertura/embriologia_ep{NN}/BySP_apertura_EMB-C01-E{NN}_es.mp4"


def etapa(nombre, cmd, hecho):
    if hecho(): return
    t0 = time.time(); la = os.getloadavg()[0]; print(f"[EP{NN}] {nombre}…", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    med["etapas"][nombre] = {"s": round(time.time() - t0, 1), "rc": r.returncode, "loadavg_inicio": round(la, 2),
                             "loadavg_fin": round(os.getloadavg()[0], 2), "rss_max_hijos_mb": round(ru.ru_maxrss / 1024, 1)}
    guarda()
    if r.returncode: sys.exit(f"[EP{NN}] {nombre} falló (rc {r.returncode})")


def main():
    BASE.mkdir(parents=True, exist_ok=True); t0 = time.time()
    espera("voz", voz_lista); espera("planos3d", planos3d_listos); espera("apertura", APERT.exists)
    ids = [s["id"] for s in PLAN["shots"]]
    etapa("escenas", [sys.executable, f"scripts/ep{NN}_escenas.py", str(TRAB)],
          lambda: all((TRAB / f"{c}/{i}.mp4").exists() for c in ("es", "limpio") for i in ids))
    pub = TRAB / f"BySP_EP{NN}_es_1080x1920_24fps.mp4"
    etapa("montaje", [sys.executable, "scripts/cap01_entrega.py", NN, str(TRAB)], pub.exists)
    etapa("qa", [sys.executable, "scripts/cap01_qa.py", NN, str(TRAB)], (TRAB / f"qa_EP{NN}.json").exists)
    ENT.mkdir(parents=True, exist_ok=True)
    for f in (pub, TRAB / f"BySP_EP{NN}_es.srt", TRAB / f"qa_EP{NN}.json", TRAB / "hoja_contacto.png", TRAB / "entrega_medidas.json"):
        if f.exists(): shutil.copy2(f, ENT / f.name)
    g = ROOT / f"docs/capitulo01/guiones_v5/episodios/EP{NN}_V5.md"
    if g.exists(): shutil.copy2(g, ENT / f"guion_y_referencias_EP{NN}_V5.md")
    med["total_sesion_s"] = round(time.time() - t0, 1); med["fin"] = time.strftime("%Y-%m-%dT%H:%M:%S"); guarda()
    print(f"[EP{NN}] entregado en {ENT}", flush=True)


if __name__ == "__main__":
    main()
