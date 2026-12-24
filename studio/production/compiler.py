"""Compilador de producción: manifiesto de pieza → plan de trabajos con hashes de contenido.

Resuelve mundos, anclas, activos moleculares, perfiles/backends, voz y formato. Lo que no existe NO se sustituye:
se agrupa en `missing` (capacidad → dónde se necesita) para la cola de desarrollo. Narraciones canónicas: se
verifican contra su SHA-256 aprobado y nunca se modifican.

Claves de caché (qué invalida qué):
  render_shot  ← todo lo que cambia píxeles (plano sin rótulos + versión del código de render)
  labels       ← rótulos/leyendas + idioma + hash del máster
  tts          ← texto exacto + voz + velocidad + versión del motor de voz
  music        ← fuente/progresión/semilla/duración
  compose      ← todas las anteriores + subtítulos + marca + formato
Cambiar un subtítulo o la música sólo recompone; nunca re-renderiza geometría.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
from pathlib import Path

from . import budget, manifest
from .manifest import ROOT, sha

ASPECTS = {"9:16": 9 / 16, "16:9": 16 / 9, "1:1": 1.0}
QUALITY = {"preview": {"scale": 0.25, "ss": 1, "fps": 12}, "draft": {"scale": 0.5, "ss": 1, "fps": 24},
           "final": {"scale": 1.0, "ss": None, "fps": None}}
# Formatos con plantilla de montaje implementada (los demás están contemplados en el contrato, no implementados).
FORMATS_IMPLEMENTED = {"educational_short", "scientific_loop", "microdocumentary", "visual_essay", "documentary"}
CHARS_PER_S = 14.5   # estimación previa de la locución (es, velocidad 1.0); la comprobación real ocurre tras la síntesis


def _module_exists(mod):
    try:
        return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError):
        return False


def backends():
    """Perfil → backend y disponibilidad REAL en esta máquina."""
    cyc = _module_exists("bpy") and _module_exists("studio.render.cycles")
    return {
        "cinematic": {"backend": "sdf_pbr", "available": True},
        "microscopy": {"backend": "microscopy", "available": _module_exists("studio.render.microscopy")},
        "master": {"backend": "cycles", "available": cyc},
        "legacy": {"backend": "engine_v7", "available": False,
                   "note": "el motor de píxel sigue disponible por studio.ops (render_video); sin adaptador de plano V11"},
    }


def _tts_version():
    """Código y léxico que determinan el audio sintetizado (cambiar la pronunciación invalida la voz en caché)."""
    h = hashlib.sha256()
    for p in (ROOT / "studio" / "tts.py", ROOT / "studio" / "textnorm.py", ROOT / "projects" / "lexicon.json"):
        if p.exists():
            h.update(p.read_bytes())
    return h.hexdigest()[:12]


def _voice_ok(voice):
    from .. import tts
    if voice in tts.VOICES:
        spec = tts.VOICES[voice]
    elif ":" in voice:
        spec = {"engine": voice.split(":")[0]}
    else:
        return False, f"voz desconocida: {voice}"
    eng = spec.get("engine")
    if eng == "kokoro":
        from ..config import MODELS  # respeta BYSP_MODELS/BITS_MODELS: se comprueban los archivos, no la variable
        falta = [n for n in ("kokoro-v1.0.onnx", "voices-v1.0.bin") if not (MODELS / n).is_file()]
        return not falta, f"modelos Kokoro ausentes en {MODELS}: {', '.join(falta)} (python tools/download_models.py)" if falta else None
    if eng == "piper":
        from ..config import MODELS
        nombre = spec.get("voice") or voice.split(":", 1)[1]
        falta = [n for n in (f"{nombre}.onnx", f"{nombre}.onnx.json") if not (MODELS / n).is_file()]
        return not falta, f"modelo Piper ausente en {MODELS}: {', '.join(falta)} (python tools/download_models.py)" if falta else None
    if eng == "edge":
        return False, "edge-tts es un servicio externo de pruebas: no se usa en producción"
    return True, None


def _scale_spec(spec, quality):
    q = QUALITY[quality]
    s = copy.deepcopy(spec)
    if q["scale"] != 1.0:
        W, H = s.get("size", [1080, 1920])
        s["size"] = [max(64, int(round(W * q["scale"] / 2) * 2)), max(64, int(round(H * q["scale"] / 2) * 2))]
    if q["ss"]:
        s["ss"] = q["ss"]
    if q["fps"]:
        s["fps"] = q["fps"]
    return s


def compile_episode(src, quality="final", lang=None):
    from .. import worlds
    from ..render.layers import label_hash
    from ..render.shot import shot_hash
    ep = manifest.load_episode(src)
    lang = lang or ep.get("language", "es")
    profile_default = ep.get("profile", "cinematic")
    BK = backends()
    plan = {"episode": {k: ep.get(k) for k in ("id", "title", "subtitle", "version", "status", "format", "aspect", "language", "series")},
            "quality": quality, "lang": lang, "shots": [], "scenes": [], "audio": [], "missing": {}, "errors": [], "warnings": []}

    def miss(cap, where):
        plan["missing"].setdefault(cap, []).append(where)

    if ep["format"] not in FORMATS_IMPLEMENTED:
        miss(f"format:{ep['format']}", ep["id"])
    src_ids = {s["id"] for s in ep.get("sources", [])}
    # narración canónica: nunca se modifica, se verifica
    nar = ep.get("narration", {"mode": "none"})
    full_txt, full_sha = manifest.narration_text(ep)
    plan["narration_sha256"] = full_sha
    if nar.get("canonical"):
        if nar.get("approved_sha256") and nar["approved_sha256"] != full_sha:
            plan["errors"].append("narración canónica distinta de la aprobada (SHA-256): requiere aprobación de dirección")
        elif not nar.get("approved_sha256"):
            plan["warnings"].append("narración marcada canónica sin approved_sha256: regístralo al aprobarla")
    voice = nar.get("voice", "kokoro:em_alex"); speed = float(nar.get("speed", 1.0)); lead = float(nar.get("lead_in", 0.35))
    if nar.get("mode") == "tts":
        ok, why = _voice_ok(voice)
        if not ok:
            miss(f"voice:{voice}", why)
    t_acc = 0.0
    for sc in ep["scenes"]:
        dur_sc = 0.0; shot_ids = []
        for k, item in enumerate(sc["shots"]):
            where = f"{sc['id']}/{k}"
            try:
                spec, ref = manifest.resolve_shot(item)
            except manifest.ManifestError as e:
                plan["errors"] += e.problems; continue
            spec.setdefault("profile", profile_default)
            prof = spec["profile"]
            if prof == "adaptive":
                prof = "cinematic"   # regla actual: el único backend completo en CPU; se declara en el plan
            spec["profile"] = prof
            b = BK.get(prof)
            if not b or not b["available"]:
                miss(f"backend:{prof}", where)
            wt = spec["world"]["type"]
            try:
                wdef = worlds.get(wt)
            except KeyError:
                miss(f"world:{wt}", where); wdef = None
            if wdef:
                if prof not in wdef["profiles"]:
                    miss(f"world_profile:{wt}:{prof}", where)
                anchors = wdef.get("anchors")
                if anchors is not None:
                    need = {lb["anchor"] for lb in spec.get("labels", [])}
                    fol = spec["camera"].get("follow")
                    if fol and fol != "com":
                        need.add(fol)
                    if spec.get("lens", {}).get("focus_on"):
                        need.add(spec["lens"]["focus_on"])
                    for a in sorted(need - set(anchors)):
                        miss(f"anchor:{wt}:{a}", where)
                for a in wdef.get("assets", []):
                    if not (ROOT / "data" / "molecular" / f"{a}.json").exists():
                        miss(f"asset:{a}", where)
            from ..render.layers import missing_glyphs
            for lb in spec.get("labels", []) + spec.get("captions", []):
                for tx in (lb["text"].values() if isinstance(lb["text"], dict) else [lb["text"]]):
                    bad = missing_glyphs(tx)
                    if bad:
                        plan["errors"].append(f"{where}: «{tx}» usa caracteres sin glifo en la tipografía: {''.join(bad)}")
            W, H = spec.get("size", [1080, 1920])
            if ep.get("aspect") and abs(W / H - ASPECTS[ep["aspect"]]) > 0.01:
                plan["errors"].append(f"{where}: tamaño {W}×{H} no corresponde a {ep['aspect']}")
            rs = _scale_spec(spec, quality)
            h = shot_hash(rs)
            fps = float(rs.get("fps", 24)); nfr = int(round(float(rs["duration"]) * fps))
            spf, basis, _ = budget.per_frame(wt, prof, rs.get("size", [540, 960]), int(rs.get("ss", 1)), rs.get("steps"))
            plan["shots"].append({"scene": sc["id"], "index": k, "id": spec.get("id"), "ref": ref, "spec": rs, "hash": h,
                                  "labels_hash": label_hash(rs, lang), "frames": nfr, "fps": fps, "profile": prof,
                                  "backend": b["backend"] if b else None, "world": wt,
                                  "est_s": round(spf * nfr, 1) if spf else None, "basis": basis,
                                  "classification": (wdef or {}).get("classification")})
            dur_sc += float(rs["duration"]); shot_ids.append(h)
        txt = (sc.get("narration") or "").strip()
        est_n = len(txt) / CHARS_PER_S / speed if txt else 0.0
        if txt and nar.get("mode") == "tts" and est_n + lead > dur_sc:
            plan["warnings"].append(f"{sc['id']}: la locución estimada ({est_n:.1f} s) podría no caber en {dur_sc:.1f} s "
                                    "(se comprueba tras sintetizar; el texto no se modifica)")
        for cl in sc.get("claims", []):
            bad = [s for s in cl.get("sources", []) if s not in src_ids]
            if bad:
                plan["errors"].append(f"{sc['id']}: afirmación con fuentes inexistentes {bad}")
            if not cl.get("sources") and cl["basis"] not in ("illustrative", "convention"):
                plan["warnings"].append(f"{sc['id']}: afirmación sin fuente: «{cl['text'][:60]}»")
            if cl["basis"] == "hypothesis":
                plan["warnings"].append(f"{sc['id']}: afirmación hipotética — la locución debe presentarla como hipótesis")
        audio_key = None
        if txt and nar.get("mode") == "tts":
            audio_key = sha({"text": txt, "voice": voice, "speed": speed, "tts": _tts_version()})[:20]
            plan["audio"].append({"scene": sc["id"], "key": audio_key, "text": txt, "voice": voice, "speed": speed})
        plan["scenes"].append({"id": sc["id"], "title": sc.get("title"), "t0": round(t_acc, 3), "duration": round(dur_sc, 3),
                               "shots": shot_ids, "audio": audio_key, "narration_est_s": round(est_n, 1)})
        t_acc += dur_sc
    plan["duration"] = round(t_acc, 3)
    mus = ep.get("music", {"source": "none"})
    if mus.get("source") in ("owned", "licensed"):
        miss(f"music:{mus.get('source')}:{mus.get('id')}", "registro de licencias de música aún no implementado")
    plan["music"] = {"key": sha({"m": mus, "d": plan["duration"], "v": 1})[:20], **mus} if mus.get("source") == "procedural" else None
    plan["brand"] = ep.get("brand", {"watermark": True, "end_card": True})
    plan["subtitles"] = ep.get("subtitles", {"srt": True, "burn": True})
    plan["sources"] = ep.get("sources", [])
    plan["approvals"] = ep.get("approvals", [])
    plan["compose_key"] = sha({"shots": [(s["hash"], s["labels_hash"]) for s in plan["shots"]],
                               "audio": [a["key"] for a in plan["audio"]], "music": plan["music"], "brand": plan["brand"],
                               "subs": plan["subtitles"], "scenes": [(s["id"], s["t0"], s["duration"]) for s in plan["scenes"]],
                               "ep": plan["episode"], "lang": lang, "lead": lead, "v": 2})[:20]   # v2: subtítulos a escala correcta
    plan["budget"] = budget.summarize(plan["shots"])
    plan["ok"] = not plan["errors"] and not plan["missing"]
    return plan


def compile_series(src):
    """Manifiesto maestro → resumen de episodios y sus manifiestos (los que existen se compilan en modo «preview»
    sólo para detectar capacidades faltantes; no se renderiza nada)."""
    se = manifest.load_series(src)
    out = {"series": se["id"], "title": se["title"], "version": se["version"], "status": se.get("status"), "episodes": [],
           "missing": {}, "errors": []}
    for ch in se["chapters"]:
        for un in ch["units"]:
            for e in un["episodes"]:
                row = {"chapter": ch["id"], "unit": un["id"], "id": e["id"], "title": e["title"], "status": e.get("status", "proposed"),
                       "manifest": e.get("manifest")}
                if e.get("manifest") and (ROOT / e["manifest"]).exists():
                    try:
                        p = compile_episode(e["manifest"], quality="preview")
                        row.update({"ok": p["ok"], "duration": p["duration"], "shots": len(p["shots"])})
                        for k, v in p["missing"].items():
                            out["missing"].setdefault(k, []).extend(f"{e['id']}:{w}" for w in v)
                    except manifest.ManifestError as ex:
                        row["ok"] = False; out["errors"].append(f"{e['id']}: {ex}")
                out["episodes"].append(row)
    return out


def dev_queue(plans):
    """Agrupa capacidades faltantes de varios planes: qué desarrollar primero (por número de usos)."""
    agg = {}
    for p in plans:
        for cap, where in p.get("missing", {}).items():
            agg.setdefault(cap, []).extend(f"{p['episode']['id']}:{w}" for w in where)
    return sorted(({"capability": k, "uses": len(v), "where": v[:20]} for k, v in agg.items()), key=lambda x: -x["uses"])
