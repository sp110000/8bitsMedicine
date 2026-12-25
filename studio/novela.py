"""Motor de novelas: de una novela escrita a planos, voces, imágenes, vídeo, labios y montaje.

La novela es un documento validado por data/schemas/novela.schema.json. Cada escena se escribe como un guion corriente:

    Amparo entra con un abrigo gastado.            acción
    REBECA (enfadada): Aquí no se sienta usted.     diálogo, con emoción opcional
    [DETALLE] A folded property deed on the table   plano detalle
    [REACCION AMPARO] Baja la mirada.               alguien escucha

`planificar` decide los planos con la gramática del drama corto: presentación, plano y contraplano sobre el hombro sin cruzar
el eje, primeros planos al subir la tensión y reacciones tras las frases duras. Todo se guarda en la carpeta privada del usuario.
"""
from __future__ import annotations
import base64
import functools
import hashlib
import json
import re
import subprocess
import threading
import time
import uuid
from pathlib import Path

import numpy as np

from .config import ROOT

SR, FPS, MAX_SEG = 24000, 24, 5.0                          # 5 s: lo que genera de una vez el modelo de vídeo
ESTILO = "Photorealistic cinematic film still, contemporary Latin American family drama, 50mm lens, shallow depth of field, soft warm interior light, natural skin texture, realistic wardrobe"
CARAS = {"neutral": "calm attentive expression", "intima": "tender vulnerable expression", "triste": "eyes wet with held-back tears, sorrowful expression", "tensa": "tense worried expression, tight jaw",
         "enfadada": "angry contemptuous expression, furrowed brow", "alegre": "warm genuine smile", "solemne": "dignified serene and firm expression"}
FUERTES = {"enfadada", "triste", "solemne"}
ETAPAS = ("voces", "claves", "video", "labios")
_L = threading.RLock()

GUIA = """Escribe una novela corta en español para VideoScope Studio y devuelve SOLO un JSON con esta forma:
{"titulo": "...", "gancho": "titular que cuenta el conflicto y deja una pregunta", "moraleja": "frase final breve",
 "personajes": {"amparo": {"nombre": "Amparo", "voz": "f_calida", "referencia": "physical description IN ENGLISH: age, face, hair, exact wardrobe"}},
 "lugares": {"comedor": {"nombre": "Comedor de Rebeca", "decorado": "set description IN ENGLISH: room, furniture, light"}},
 "escenas": [{"lugar": "comedor", "momento": "noche", "presentes": ["amparo", "rebeca"], "musica": "tension", "texto": "..."}]}
El «texto» de cada escena va por líneas:
  Lo que se ve, en presente, con los nombres de quienes aparecen.
  NOMBRE (emoción): diálogo.        emociones: neutral, intima, triste, tensa, enfadada, alegre, solemne
  [DETALLE] un objeto que cuenta algo (carta, móvil, llave).
  [REACCION NOMBRE] cómo escucha.
Las acciones, los detalles y las reacciones van EN INGLÉS: los lee el generador de imágenes. El diálogo, en español.
Reglas:
- Historia original. Nada de personas reales, marcas ni tramas copiadas.
- Estructura: 1) una injusticia en los primeros cinco segundos; 2) el agresor se crece; 3) una pista de que hay un secreto; 4) la prueba; 5) la verdad delante de todos; 6) consecuencia y lección, sin humillar.
- Frases de menos de 12 palabras, naturales y dichas en voz alta. Cada réplica cambia algo. Sin narrador salvo necesidad.
- De 2 a 4 personajes por escena, con edades, pelo y colores de ropa muy distintos entre sí. La ropa no cambia si no cambia el día.
- 8 a 12 réplicas por minuto. Un episodio de 5 minutos lleva unas 50 réplicas en 5 a 8 escenas.
- musica: tension, triste, calida, misterio, triunfo o ninguna.
Voces femeninas: f_calida (madura), f_natural (joven). Masculinas: m_grave, m_pausada (mayor), m_calida, m_serena, m_amable (joven), m_clara."""


def carpeta(i=None):
    from .actores import raiz
    p = raiz().parent / "novelas"; p.mkdir(parents=True, exist_ok=True)
    if i is None: return p
    if not re.fullmatch(r"nov_[0-9a-f]{12}", str(i)): raise ValueError("Novela no válida")
    if not (p / i).is_dir(): raise ValueError("No existe esa novela")
    return p / i


def _leer(p, otro=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else otro


def _escribir(p, d):
    with _L:
        t = p.with_suffix(".tmp"); t.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"); t.replace(p)


@functools.lru_cache(maxsize=1)
def _esquema():
    import jsonschema
    return jsonschema.Draft202012Validator(json.loads((ROOT / "data/schemas/novela.schema.json").read_text(encoding="utf-8")))


def _plano(t):                                                # sin tildes ni mayúsculas, para comparar nombres
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c)).strip()


def validar(n):
    e = next(iter(sorted(_esquema().iter_errors(n), key=lambda x: list(map(str, x.path)))), None)
    if e: raise ValueError(f"Novela no válida en «{'.'.join(map(str, e.path)) or 'raíz'}»: {e.message[:200]}")
    from . import tts
    for p in n["personajes"].values():
        if tts.VOICES.get(p["voz"], {}).get("engine") not in ("kokoro", "piper"): raise ValueError(f"{p['nombre']}: la voz «{p['voz']}» no sirve para diálogos")
    if len({_plano(p["nombre"]) for p in n["personajes"].values()}) != len(n["personajes"]): raise ValueError("Hay dos personajes con el mismo nombre")
    for k, e in enumerate(n["escenas"], 1):
        if e["lugar"] not in n["lugares"]: raise ValueError(f"Escena {k}: el lugar «{e['lugar']}» no existe")
        if set(e["presentes"]) - set(n["personajes"]): raise ValueError(f"Escena {k}: hay presentes que no están en el reparto")
        if not lineas(n, e, k): raise ValueError(f"Escena {k}: está vacía")
    return n


def lineas(n, e, k=0):
    """Texto de la escena → [(tipo, personaje, emoción, texto)]."""
    from .interpretacion import EMOCIONES
    quien = {_plano(p["nombre"]): i for i, p in n["personajes"].items()}; out = []
    for cruda in e["texto"].splitlines():
        l = cruda.strip()
        if not l: continue
        m = re.match(r"\[(DETALLE|GENERAL|REACCI[OÓ]N)(?:\s+([^\]]+))?\]\s*(.*)", l, re.I)
        if m:
            t = _plano(m[1]); i = quien.get(_plano(m[2] or ""))
            if t == "reaccion" and i is None: raise ValueError(f"Escena {k}: «{l[:50]}» no dice quién reacciona")
            out.append((t, i, "neutral", m[3])); continue
        m = re.match(r"([^\W\d_][^:()\[\]]{0,29}?)\s*(?:\(([^)]*)\))?\s*:\s*(\S.*)", l)
        if m and (_plano(m[1]) in quien or m[1].isupper()):
            i = quien.get(_plano(m[1])); emo = _plano(m[2] or "neutral")
            if i is None: raise ValueError(f"Escena {k}: «{m[1]}» no está en el reparto")
            if i not in e["presentes"]: raise ValueError(f"Escena {k}: {m[1]} habla pero no está entre los presentes")
            if emo not in EMOCIONES: raise ValueError(f"Escena {k}: emoción desconocida «{m[2]}». Usa {', '.join(EMOCIONES)}")
            if len(m[3]) > 470: raise ValueError(f"Escena {k}: réplica de más de 470 caracteres")
            out.append(("dialogo", i, emo, m[3])); continue
        out.append(("accion", None, "neutral", l))
    return out


def _segundos(t):
    return len(re.sub(r"\[[^\]]*\]", "", t)) / 14.5 + .3 * len(re.findall(r"[.?!…]", t)) + .35


def _trozos(t):
    """Parte una réplica larga por frases o comas, para que cada plano quepa en una toma."""
    if _segundos(t) <= MAX_SEG - .4: return [t]
    partes = re.split(r"(?<=[.?!…;])\s+|(?<=,)\s+", t); out = [""]
    for p in partes:
        while _segundos(p) > MAX_SEG - .4 and " " in p:                     # sin puntuación: por palabras
            c = p[:58].rsplit(" ", 1)[0]; out += [c, ""]; p = p[len(c):].strip()
        if out[-1] and _segundos(out[-1] + " " + p) > MAX_SEG - .4: out.append(p)
        else: out[-1] = (out[-1] + " " + p).strip()
    return [x for x in out if x]


def planificar(n):
    """Novela → lista de planos. Determinista: la misma novela da siempre los mismos planos."""
    P, out, lados, antes, veces = n["personajes"], [], {}, None, {}
    for k, e in enumerate(n["escenas"], 1):
        ls = lineas(n, e, k); orden = [i for t, i, *_ in ls if t == "dialogo"]; orden = list(dict.fromkeys(orden + e["presentes"]))
        lado = lados.setdefault(e["lugar"], {})                                    # en un mismo lugar cada uno conserva su lado: no se cruza el eje
        for i in orden: lado.setdefault(i, "left" if sum(v == "left" for v in lado.values()) <= len(lado) / 2 else "right")
        total = max(1, sum(t == "dialogo" for t, *_ in ls)); dichas, ultimo, j = 0, None, 0

        def plano(tipo, en, clave, accion, seg, **x):
            nonlocal j
            j += 1; accion += " Natural blinking and breathing, continuous restrained acting. Static camera."
            huella = json.dumps([k if tipo == "general" else 0, n.get("estilo"), n["lugares"][e["lugar"]]["decorado"], [[a, P[a]["nombre"], P[a]["referencia"]] for a in en], clave, accion, x.get("dialogo"), x.get("emocion"), P[x["habla"]]["voz"] if x.get("habla") else ""], ensure_ascii=False)
            i = "p" + hashlib.sha256(huella.encode()).hexdigest()[:10]          # el nombre sale del contenido: añadir una frase no obliga a rehacer los demás planos
            while any(q["id"] == i for q in out): i = "p" + hashlib.sha256(i.encode()).hexdigest()[:10]
            out.append({"id": i, "num": f"{k}.{j}", "escena": k, "lugar": e["lugar"], "tipo": tipo, "en_cuadro": en, "habla": None, "dialogo": None, "emocion": "neutral", "seg": round(max(2.0, min(MAX_SEG, seg)), 2),
                        "clave": clave, "accion": accion, "toma": "", "espejo": False, "encuadre": .5, **x})

        def reaccion(i, texto=""):
            otro = "right" if lado[i] == "left" else "left"
            plano("reaccion", [i], f"Close-up of {P[i]['nombre']} listening in silence, on the {lado[i]} side of frame, looking toward the {otro}, mouth closed, {texto or 'holding back emotion'}",
                  f"The person listens in silence, swallows and the expression slowly changes. {texto}", 2.4, texto=texto, encuadre=.42 if lado[i] == "left" else .58)
        if ls[0][0] not in ("accion", "general") and antes != e["lugar"]:
            plano("general", orden[:3], f"Wide establishing shot of the scene with {', '.join(P[i]['nombre'] for i in orden[:3])} facing each other, full bodies visible, {e.get('momento', '')}", "The people hold a tense silence and shift their weight.", 2.4, texto=n["lugares"][e["lugar"]]["nombre"])
        antes = e["lugar"]
        for q, (t, i, emo, x) in enumerate(ls):
            if t == "detalle": plano(t, [], f"Extreme close-up insert, no faces: {x}. {e.get('momento', '')}", f"{x}. Subtle realistic movement of the hands or object.", 2.6, texto=x)
            elif t == "reaccion": reaccion(i, x)
            elif t in ("accion", "general"):
                en = [a for a in e["presentes"] if re.search(rf"\b{re.escape(_plano(P[a]['nombre']))}\b", _plano(x))] or orden[:3]
                plano(t, en[:3], f"{'Wide shot' if t == 'general' or q == 0 else 'Medium shot'}: {x} {e.get('momento', '')}", x, _segundos(x) * .8, texto=x)
            else:
                dichas += 1; otro = next((a for a in ([ultimo] if ultimo and ultimo != i else []) + orden if a != i), None); mira = "right" if lado[i] == "left" else "left"
                cerca = emo in FUERTES and dichas / total > .5 or dichas / total > .8 or otro is None
                for c, tr in enumerate(_trozos(x)):
                    angulo = ("eye level", "slightly low angle", "tighter framing", "slightly wider framing")[veces.get(i, 0) % 4]; veces[i] = veces.get(i, 0) + 1
                    if cerca or c % 2:
                        en, clave = [i], f"Close-up of {P[i]['nombre']}, on the {lado[i]} side of frame, three-quarter view facing {mira}, whole face visible, {CARAS[emo]}, mouth closed, {angulo}"
                    else:
                        en, clave = [i, otro], f"Over-the-shoulder medium close-up of {P[i]['nombre']}, on the {lado[i]} side of frame facing {mira}, whole face visible and in focus, {CARAS[emo]}, mouth closed; in the {mira} foreground edge the blurred back of the head and shoulder of {P[otro]['nombre']}, {angulo}"
                    plano("dialogo", en, clave, f"The person in focus speaks with {CARAS[emo]}, small natural head movements.", _segundos(tr) + .45, habla=i, dialogo=tr, emocion=emo, encuadre=.4 if lado[i] == "left" else .6)
                sigue = ls[q + 1] if q + 1 < len(ls) else None
                if emo == "enfadada" and otro and (sigue is None or sigue[0] == "dialogo" and sigue[1] == i): reaccion(otro)   # el golpe se ve en quien lo recibe
                ultimo = i
    return out


# ---------- biblioteca ----------
def guardar(n):
    n = dict(n); i = n.pop("id", None); validar(n)
    if i: d = carpeta(i)
    else: i = "nov_" + uuid.uuid4().hex[:12]; d = carpeta() / i; d.mkdir()
    with _L:
        viejo = {p["id"]: p for p in _leer(d / "planos.json", [])}; planos = planificar(n)
        for p in planos:                                      # conserva la toma elegida
            p["toma"] = viejo.get(p["id"], {}).get("toma") or _mejor_toma(d, p, _leer(d / "calidad.json", {}))
        _escribir(d / "novela.json", n); _escribir(d / "planos.json", planos)
    return estado(i)


def abrir(i):
    d = carpeta(i); return {"id": i, "novela": _leer(d / "novela.json"), **estado(i)}


def escribir(premisa, minutos=3):
    """Escribe una novela con el modelo local conectado en IA y agentes. Si no cumple el formato, se le devuelve el error una vez."""
    from . import ia
    f = ia._archivo(); minutos = max(.5, min(13, float(minutos)))
    if not f.is_file(): raise ValueError("Conecta antes una IA, o copia las instrucciones y pega aquí lo que escriba la tuya.")
    if not 5 <= len(str(premisa).strip()) <= 2000: raise ValueError("Cuenta la idea en una o varias frases.")
    cfg = _leer(f); msgs = [{"role": "system", "content": GUIA}, {"role": "user", "content": f"Idea: {premisa}\nDuración aproximada: {minutos:g} minutos."}]; error = ""
    for _ in range(2):
        r = ia._http(cfg, "/chat/completions", {"model": cfg["model"], "messages": msgs, "temperature": .7, "stream": False}, 1800)
        try: s = r["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError): raise ValueError("La IA devolvió una respuesta que no entiendo.") from None
        try: n = leer(s); validar(n); return n
        except ValueError as e: error = str(e); msgs = msgs[:2] + [{"role": "assistant", "content": s[:6000]}, {"role": "user", "content": f"Corrige este error y devuelve el JSON completo: {error}"}]
    raise ValueError("Tu IA no ha conseguido escribirla en el formato necesario. " + error)


def leer(texto):
    """Saca la novela de lo que escribió una IA, aunque la envuelva en texto o en un bloque de código."""
    if len(texto) > 400_000: raise ValueError("Texto demasiado largo")
    for m in re.finditer(r"\{", texto):
        try: x, _ = json.JSONDecoder(strict=False).raw_decode(texto[m.start():])
        except ValueError: continue
        if isinstance(x, dict) and "escenas" in x: return x
    raise ValueError("No encuentro una novela en ese texto: debe incluir el JSON con «escenas».")


def borrar(i):
    import shutil
    shutil.rmtree(carpeta(i)); return {"ok": True}


def listar():
    r = []
    for f in sorted(carpeta().glob("nov_*/novela.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        s = estado(f.parent.name); r.append({k: s[k] for k in ("id", "titulo", "segundos", "planos_total", "hechos")})
    return r


def _tomas(d, i):
    return sorted((f.stem for f in (d / "claves").glob(i + "_*.png")), key=lambda t: int(t.split("_")[1]))


def _calificar(d, n, ps):
    """Mide cada toma nueva (caras, parecido con el retrato, nitidez) → {toma: resultado}. Sin OpenCV no hay nota y se usa la primera."""
    q = _leer(d / "calidad.json", {}); faltan = [(p, t) for p in ps for t in _tomas(d, p["id"]) if t not in q]
    if not faltan: return q
    try:
        from PIL import Image
        from .generation import control
        abrir = lambda f: np.array(Image.open(f).convert("RGB")); refs = {}
        for k in n["personajes"]:                       # solo ref_<personaje>: las copias ref_<personaje>-<huella> son la misma persona
            try: refs[k] = control.retrato(abrir(d / "claves" / f"ref_{k}.png"))
            except (ValueError, OSError): pass
        for p, t in faltan:
            ver = [p["habla"]] if p["habla"] else [] if p["tipo"] == "general" else p["en_cuadro"]; ver = {k: refs[k] for k in ver if k in refs}      # en general las caras son pequeñas: solo se cuentan
            q[t] = control.evaluar(abrir(d / "claves" / f"{t}.png"), ver, [v for k, v in refs.items() if k not in ver], len(p["en_cuadro"]))
    except Exception as e: print("Control de calidad no disponible:", str(e)[:200])
    _escribir(d / "calidad.json", q); return q


def _mejor_toma(d, p, q):
    return max(_tomas(d, p["id"]), key=lambda t: (q.get(t, {}).get("nota", 0), -int(t.split("_")[1])), default="")


def _voz(d, p):
    return _leer(d / "voces" / f"{p['id']}.json")


def _mejor(d, p):
    """Lo más avanzado que existe de un plano: (etapa, archivo)."""
    for e, f in (("labios", d / "final" / f"{p['id']}.mp4"), ("video", d / "video" / f"{p['id']}.mp4"), ("claves", d / "claves" / f"{p['toma'] or '-'}.png")):
        if f.is_file(): return e, f
    return None, None


def _dur(p, v):
    return round(max(p["seg"] if not v else 2.0, (v["duration"] + .45) if v else 0) * FPS) / FPS


def _junta(t):
    """La actuación se reparte en dos cuadernos; hacia fuera es una sola etapa: en curso mientras lo esté cualquiera, y con el error que haya."""
    a, v = t.get("accion"), t.get("video")
    if not a: return t
    x = a if not v or (a["estado"] == "en curso", a["estado"] == "error") > (v["estado"] == "en curso", v["estado"] == "error") else v
    return {**{k: y for k, y in t.items() if k != "accion"}, "video": x}


def estado(i):
    d = carpeta(i); n = _leer(d / "novela.json"); ps = _leer(d / "planos.json", []); t = _leer(d / "trabajos.json", {}); h = [p for p in ps if p["habla"]]; vs = {p["id"]: _voz(d, p) for p in h}; q = _leer(d / "calidad.json", {})
    lista = [{**{k: p.get(k) for k in ("id", "num", "escena", "tipo", "habla", "dialogo", "emocion", "texto", "toma")}, "segundos": _dur(p, vs.get(p["id"])), "etapa": _mejor(d, p)[0], "tomas": _tomas(d, p["id"]), "avisos": {t: q[t]["avisos"] for t in _tomas(d, p["id"]) if q.get(t, {}).get("avisos")}} for p in ps]
    return {"id": i, "titulo": n["titulo"], "segundos": round(sum(x["segundos"] for x in lista), 1), "planos_total": len(ps), "planos": lista, "trabajos": _junta(t), "kaggle": _kaggle_listo(),
            "hechos": {"voces": [sum(v is not None for v in vs.values()), len(h)], "claves": [sum(bool(x["tomas"]) for x in lista), len(ps)],
                       "video": [sum((d / "video" / f"{p['id']}.mp4").is_file() for p in ps), len(ps)], "labios": [sum((d / "final" / f"{p['id']}.mp4").is_file() for p in h), len(h)]}}


def elegir(i, plano, toma):
    d = carpeta(i); ps = _leer(d / "planos.json"); p = next((x for x in ps if x["id"] == plano), None)
    if not p or not re.fullmatch(rf"{re.escape(plano)}_\d+", str(toma)) or not (d / "claves" / f"{toma}.png").is_file(): raise ValueError("Esa toma no existe")
    if any(_leer(d / "trabajos.json", {}).get(x, {}).get("estado") == "en curso" for x in ("video", "accion")): raise ValueError("Espera a que termine el vídeo para cambiar de imagen.")
    if p["toma"] != toma:
        p["toma"] = toma; _escribir(d / "planos.json", ps)
        for s in ("video", "final"): (d / s / f"{plano}.mp4").unlink(missing_ok=True)     # ese vídeo partía de otra imagen
    return estado(i)


def imagen(i, toma):
    from io import BytesIO
    from PIL import Image
    if not re.fullmatch(r"(p[0-9a-f]{10}_\d+|ref_[a-z0-9_]+)", toma): raise ValueError("Imagen no válida")
    f = carpeta(i) / "claves" / f"{toma}.png"
    if not f.is_file(): raise LookupError(toma)
    b = BytesIO(); Image.open(f).convert("RGB").resize((416, 240) if toma[0] == "p" else (240, 240)).save(b, "JPEG", quality=82); return b.getvalue()


# ---------- producción ----------
def _marca(d, etapa, **x):
    with _L: t = _leer(d / "trabajos.json", {}); t[etapa] = {**t.get(etapa, {}), **x, "hora": time.time()}; _escribir(d / "trabajos.json", t)


def _voces(d, n, ps):
    from .audio import write_wav
    from .interpretacion import interpretar
    (d / "voces").mkdir(exist_ok=True); h = [p for p in ps if p["habla"]]
    for k, p in enumerate(h, 1):
        b = d / "voces" / p["id"]
        if not b.with_suffix(".json").is_file():
            r = interpretar(p["dialogo"], n["personajes"][p["habla"]]["voz"], 1.0, p["emocion"]); a = r.pop("audio")
            fin = min(len(a), int((r["phonemes"][-1][2] + .12) * SR)); write_wav(b.with_suffix(".wav"), a[:fin]); _escribir(b.with_suffix(".json"), {"duration": fin / SR, "visemes": r["visemes"], "words": r["words"]})
        _marca(d, "voces", estado="en curso", paso=f"{k} de {len(h)}")


def _labios(d, n, ps):
    from .generation import labios
    (d / "final").mkdir(exist_ok=True); h = [p for p in ps if p["habla"] and (d / "video" / f"{p['id']}.mp4").is_file()]
    if not h: raise ValueError("Primero hace falta el vídeo de los planos con diálogo.")
    for k, p in enumerate(h, 1):
        f = d / "final" / f"{p['id']}.mp4"; v = _voz(d, p)
        if v is None: raise ValueError("Genera antes las voces.")
        if not f.is_file():
            t = f.with_name("parcial.mp4"); labios.sincronizar(d / "video" / f"{p['id']}.mp4", d / "voces" / f"{p['id']}.wav", t, ROOT / "models/labios", desfase=.2, habla=(.2, .2 + v["duration"])); t.replace(f)
        _marca(d, "labios", estado="en curso", paso=f"{k} de {len(h)}")


def _guiado(p):
    """Rostros que hablan o reaccionan: los anima la propia voz. La acción entre varias personas o con objetos va con Wan (ahí el otro falló)."""
    return p["tipo"] in ("dialogo", "reaccion")


def _voz_b64(f):
    import base64, subprocess
    return base64.b64encode(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-c:a", "libvorbis", "-q:a", "5", "-f", "ogg", "-"], capture_output=True, check=True).stdout).decode()


def escena_kaggle(n, ps, d, tomas=2, tanda=1, guiado=False):
    """Documento que leen los cuadernos de imagen y vídeo. Solo lleva descripciones de personajes inventados."""
    out = []
    for p in ps:
        v = _voz(d, p) if p["habla"] else None; c = min(121, max(49, 4 * int(np.ceil((_dur(p, v) + .1) * FPS / 4)) + 1))
        out.append({**{k: p[k] for k in ("id", "lugar", "en_cuadro", "clave", "accion", "toma", "espejo")}, "cuadros": 121 if guiado else c, **({"dialogo": p["dialogo"], "voz_b64": _voz_b64(d / "voces" / f"{p['id']}.wav"), "inicio_voz": .2} if guiado and v else {})})
    return {"titulo": n["titulo"], "fps": FPS, "ancho": 1280, "alto": 704, "tomas": [10 * tanda + t for t in range(1, tomas + 1)], "estilo": n.get("estilo") or ESTILO, "personajes": n["personajes"], "lugares": {k: v["decorado"] for k, v in n["lugares"].items()}, "planos": out}


def _kaggle_listo():
    try: return bool(usuario_kaggle())
    except ValueError: return False


def usuario_kaggle(u=None):
    import os
    f = Path.home() / ".kaggle" / "kaggle.json"; g = carpeta() / "kaggle.txt"
    u = u or os.getenv("KAGGLE_USERNAME") or (_leer(f, {}).get("username")) or (g.read_text() if g.is_file() else "")
    if not re.fullmatch(r"[A-Za-z0-9-]{3,50}", u or ""): raise ValueError("Escribe tu usuario de Kaggle. La generación usa la cuota gratuita de tu cuenta.")
    g.write_text(u); return u


def producir(i, etapa, usuario=None, planos=None):
    """Lanza una etapa. Voces y labios, en este equipo; imágenes y vídeo, en cuadernos privados de Kaggle con cuota gratuita.
    `planos`: rehace solo esos planos, con otra semilla."""
    if etapa not in ETAPAS: raise ValueError("Etapas: " + ", ".join(ETAPAS))
    d = carpeta(i); n = _leer(d / "novela.json"); ps = _leer(d / "planos.json")
    if planos is not None:
        if not isinstance(planos, list) or not planos or set(planos) - {p["id"] for p in ps}: raise ValueError("Esos planos no existen")
        ps = [p for p in ps if p["id"] in planos]
    if etapa == "video" and _leer(d / "trabajos.json", {}).get("accion", {}).get("estado") == "en curso": raise ValueError("Esa etapa ya está en marcha.")
    if _leer(d / "trabajos.json", {}).get(etapa, {}).get("estado") == "en curso" and (etapa in ("claves", "video") or (i, etapa) in _VIVOS): raise ValueError("Esa etapa ya está en marcha.")
    if etapa in ("voces", "labios"):
        _VIVOS.add((i, etapa)); _marca(d, etapa, estado="en curso", paso="Preparando", error=None)

        def hilo():
            try: {"voces": _voces, "labios": _labios}[etapa](d, n, ps); _marca(d, etapa, estado="hecho", paso="")
            except Exception as e: _marca(d, etapa, estado="error", error=str(e)[:300])
            finally: _VIVOS.discard((i, etapa))
        threading.Thread(target=hilo, daemon=True).start(); return estado(i)
    from .generation import kaggle_api as k, kaggle_lanzar
    u = usuario_kaggle(usuario); t = _leer(d / "trabajos.json", {}); previas = t.get("claves", {}).get("cuadernos", []); nombre = f"vs-{i.replace('_', '-')}-{etapa}" + (f"-{len(previas) + 1}" if etapa == "claves" else "")
    if etapa == "video":
        if any(p["habla"] and _voz(d, p) is None for p in ps): raise ValueError("Genera antes las voces: fijan cuánto dura cada plano.")
        if any(not (d / "claves" / f"{p['toma']}.png").is_file() for p in ps): raise ValueError("Genera antes las imágenes.")
        ps = [p for p in ps if planos or not (d / "video" / f"{p['id']}.mp4").is_file()]
    else: ps = [p for p in ps if planos or not _tomas(d, p["id"])]
    if not ps: raise ValueError("Esa etapa ya está completa.")
    partes = [("claves", "claves", nombre, ps)] if etapa == "claves" else [x for x in (("video", "actua", nombre, [p for p in ps if _guiado(p)]), ("accion", "video", nombre + "-accion", [p for p in ps if not _guiado(p)])) if x[3]]
    for marca, cuaderno, nombre, qs in partes:
        f = d / f"kaggle_{marca}.json"; _escribir(f, {**escena_kaggle(n, qs, d, tanda=len(previas) + 1, guiado=cuaderno == "actua"), "semilla": 7 + t.get(marca, {}).get("veces", 0)})
        k.lanzar(u, nombre, kaggle_lanzar.codigo(cuaderno, f), [f"{u}/{c}" for c in previas])   # las tandas anteriores aportan retratos y tomas
        _marca(d, marca, estado="en curso", paso=f"{len(qs)} planos en Kaggle", error=None, usuario=u, cuaderno=nombre, veces=t.get(marca, {}).get("veces", 0) + 1, **({"cuadernos": previas + [nombre]} if etapa == "claves" else {}))
    return estado(i)


_VIVOS = set()


def refrescar(i):
    """Consulta los cuadernos en marcha y trae lo terminado."""
    d = carpeta(i)
    for e, t in list(_leer(d / "trabajos.json", {}).items()):
        if t.get("estado") != "en curso": continue
        if e in ("voces", "labios"):
            if (i, e) not in _VIVOS: _marca(d, e, estado="error", error="Se interrumpió. Vuelve a lanzarla: continúa donde quedó.")
            continue
        from .generation import kaggle_api as k
        s = str(k.estado(t["usuario"], t["cuaderno"]).get("status", "")).lower()
        if s not in ("complete", "error", "cancelacknowledged"): _marca(d, e, paso={"queued": "En cola en Kaggle", "running": "Generando en Kaggle"}.get(s, s)); continue
        with _L:
            if (i, e) in _VIVOS: continue
            _VIVOS.add((i, e))
        marca, e = e, "video" if e == "accion" else e
        try:
            rs, _ = k.salida(t["usuario"], t["cuaderno"], d / f"kaggle_{marca}"); (d / e).mkdir(exist_ok=True); m = 0      # lo hecho se aprovecha aunque el cuaderno fallara al final
            for r in rs:
                if r.suffix == {"claves": ".png", "video": ".mp4"}[e] and r.stat().st_size:
                    if e == "video": (d / "final" / r.name).unlink(missing_ok=True)          # los labios se rehacen sobre el vídeo nuevo
                    r.replace(d / e / r.name); m += 1
            if e == "claves":
                n = _leer(d / "novela.json"); ps = _leer(d / "planos.json"); q = _calificar(d, n, ps); [p.update(toma=p["toma"] or _mejor_toma(d, p, q)) for p in ps]; _escribir(d / "planos.json", ps)
            _marca(d, marca, estado="hecho" if s == "complete" else "error", paso=f"{m} archivos recibidos", error=None if s == "complete" else "El cuaderno se detuvo. Vuelve a lanzar la etapa: solo hará lo que falta.")
        finally: _VIVOS.discard((i, marca))
    return estado(i)


# ---------- música y montaje ----------
_ACORDES = {"tension": ((45, 52, 57, 60), (44, 52, 56, 59)), "triste": ((45, 57, 60, 64), (41, 57, 60, 65), (48, 55, 60, 64), (43, 55, 59, 62)), "calida": ((48, 55, 60, 64), (53, 57, 60, 65), (45, 57, 60, 64), (43, 55, 59, 62)),
            "misterio": ((38, 50, 53, 57), (39, 51, 55, 58)), "triunfo": ((41, 53, 57, 60), (43, 55, 59, 62), (48, 55, 60, 64), (48, 60, 64, 67))}


def musica(animo, seg):
    """Fondo original sintetizado: colchón de cuerdas y notas de piano. Sin muestras ni derechos de terceros."""
    n = int(seg * SR); a = np.zeros(n, np.float64); T = 4.0
    for k in range(int(np.ceil(seg / T))):
        ac = _ACORDES[animo][k % len(_ACORDES[animo])]; i0 = int(k * T * SR); m = min(n - i0, int((T + .8) * SR)); t = np.arange(m) / SR; env = np.minimum(1, t / .9) * np.clip((T + .8 - t) / .9, 0, 1)
        for x in ac:
            f = 440 * 2 ** ((x - 69) / 12); a[i0:i0 + m] += env * sum(np.sin(2 * np.pi * f * h * (1 + c) * t) / h ** 1.8 for h in (1, 2, 3) for c in (-.0016, .0016)) * .05
        for j in range(8 if animo in ("tension", "triunfo") else 4):                       # piano arpegiado
            s = i0 + int(j * T / (8 if animo in ("tension", "triunfo") else 4) * SR); q = min(n - s, int(1.6 * SR))
            if q > 0: u = np.arange(q) / SR; f = 440 * 2 ** ((ac[1 + j % 3] + 12 - 69) / 12); a[s:s + q] += .09 * np.exp(-3.2 * u) * np.minimum(1, u / .004) * (np.sin(2 * np.pi * f * u) + .35 * np.sin(4 * np.pi * f * u))
    f = min(n // 2, int(.9 * SR)); a[:f] *= np.linspace(0, 1, f); a[n - f:] *= np.linspace(1, 0, f); return (a / (np.abs(a).max() or 1) * .6).astype(np.float32)


def _data(b, mime):
    return f"data:{mime};base64," + base64.b64encode(b).decode()


def montar(i, corto=False):
    """→ proyecto del editor con lo mejor que haya de cada plano. `corto`: vertical de menos de 59 s que remite al episodio."""
    from io import BytesIO
    from PIL import Image
    from .audio import write_wav
    d = carpeta(i); n = _leer(d / "novela.json"); ps = _leer(d / "planos.json"); media, shots, items, t, tramos = [], [], [], 0.0, []
    for p in ps:
        v = _voz(d, p) if p["habla"] else None; dur = _dur(p, v)
        if corto and t + dur > 55: break
        e, f = _mejor(d, p); m = -1
        if f:
            if f.suffix == ".png": b = BytesIO(); Image.open(f).convert("RGB").save(b, "JPEG", quality=92); media.append(_data(b.getvalue(), "image/jpeg"))
            else: media.append(_data(f.read_bytes(), "video/mp4"))
            m = len(media) - 1
        s = {"m": m, "name": n["personajes"][p["habla"]]["nombre"] if p["habla"] else "", "line": p["dialogo"] or "", "action": (p.get("texto") or "")[:600], "scene": f"{p['escena']}. {n['lugares'][p['lugar']]['nombre']}", "duration": dur, "trim": 0, "rate": 1, "volume": -60,
             "transition": "cut", "camera": "in" if e == "claves" else "fixed", "gesture": "still", "strength": .8, "size": 230, "mouth": [480, 252], "hand": [500, 415], "events": [], "visemes": v["visemes"] if v else [], "words": v["words"] if v else [], "focus": p["encuadre"],
             "offset": .2 if v else 0, "voice": _data((d / "voces" / f"{p['id']}.wav").read_bytes(), "audio/wav") if v else "", "voiceDuration": v["duration"] if v else 0, "grade": {}}
        shots.append(s); ani = n["escenas"][p["escena"] - 1].get("musica", "tension")
        if tramos and tramos[-1][0] == p["escena"]: tramos[-1][3] = t + dur
        else: tramos.append([p["escena"], ani, t, t + dur])
        t += dur
    for _, ani, a, b in tramos:
        if ani != "ninguna" and b - a > 1:
            w = write_wav(d / "musica.wav", musica(ani, b - a)); items.append({"track": "music", "start": a, "duration": b - a, "gain": -13, "data": _data(Path(w).read_bytes(), "audio/wav"), "name": "Música: " + ani})
    titulo = lambda x, a, dur, **k: items.append({"track": "title", "text": x[:160], "start": round(max(0, a), 3), "duration": round(dur, 3), **k})
    if corto: titulo(n["gancho"], 0, t, pos="top", size=40, box=True); titulo("Historia completa en el canal", t - 2.6, 2.6, pos="center", size=46, box=True)
    else:
        titulo(n["gancho"], 0, min(4.5, t), pos="top", size=40, box=True)
        if n.get("moraleja"): titulo(n["moraleja"], t - 3.5, min(3.5, t), pos="center", size=52)
    return {"version": 2, "name": n["titulo"] + (" (corto)" if corto else ""), "script": "", "cast": {p["nombre"]: p["voz"] for p in n["personajes"].values()}, "media": media, "shots": shots, "items": items,
            "settings": {"aspect": "v" if corto else "h", "res": "1080", "fps": str(FPS), "format": "mp4", "subs": True, "loud": True, "caps": "word"}}
