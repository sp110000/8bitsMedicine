"""Canal entre VideoScope Studio y las inteligencias artificiales, en los dos sentidos.

  IA → estudio   Un cliente MCP (o REST) pide una acción; el editor abierto la recoge, la ejecuta y devuelve el resultado.
  estudio → IA   El editor pregunta a un modelo local con API compatible con OpenAI (Anticristo, Ollama, LM Studio, llama.cpp).

Las dos vías comparten ACCIONES, una lista cerrada: la IA solo aporta datos y nunca código. Solo se admiten modelos de este
mismo equipo, así que ni el guion sale de él ni puede haber cobros.
"""
from __future__ import annotations
import contextvars
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
import uuid
from urllib.parse import urlparse

# nombre: (descripción, argumentos). «*» = obligatorio. Las ejecuta ACTIONS, en docs/estudio.js.
ACCIONES = {
    "state": ("Lee el montaje abierto: planos numerados desde 1, títulos, reparto y duración.", {}),
    "script": ("Añade planos al final a partir de un guion. Un párrafo por acción, «PERSONAJE: diálogo» en su línea, y encabezados «INT. LUGAR - NOCHE».", {"text": "string*"}),
    "add_shot": ("Añade un plano con cartón de storyboard. «after» es el plano tras el que se inserta (0 = al principio); sin él, va al final.",
                 {"action": "string", "name": "string", "line": "string", "scene": "string", "duration": "number", "after": "number"}),
    "update_shot": ("Cambia datos de un plano: diálogo (line), acción, personaje (name), duración en segundos, transition cut|fade, camera fixed|in|out|pan.",
                    {"shot": "number*", "line": "string", "action": "string", "name": "string", "duration": "number", "transition": "string", "camera": "string"}),
    "move_shot": ("Mueve un plano a otra posición.", {"shot": "number*", "to": "number*"}),
    "remove_shot": ("Quita un plano. Se puede deshacer.", {"shot": "number*"}),
    "add_title": ("Añade un título sobre el vídeo.", {"text": "string*", "start": "number*", "duration": "number"}),
    "grade": ("Corrige el color de un plano, o de todos si no indicas «shot». exposure −2..2, contrast 0.5..1.6, saturation 0..2, temperature −1..1, vignette 0..1, grain 0..1.",
              {"shot": "number", "exposure": "number", "contrast": "number", "saturation": "number", "temperature": "number", "vignette": "number", "grain": "number"}),
    "voice": ("Genera con voz neuronal local el diálogo de un plano. «voice» es un id de list_voices; emotion: neutral, tensa, triste…", {"shot": "number*", "voice": "string", "emotion": "string"}),
    "split_shot": ("Divide un plano en dos, a «at» segundos de su comienzo.", {"shot": "number*", "at": "number*"}),
    "add_render": ("Añade al final del montaje un vídeo ya terminado por el motor. «job_id» es el que devolvió la producción.", {"job_id": "string*", "name": "string"}),
    "show": ("Lleva el visor de la persona a un plano, para enseñárselo.", {"shot": "number*"}),
    "play": ("Reproduce el montaje en el editor, desde un plano si lo indicas.", {"shot": "number"}),
    "export": ("Exporta el montaje completo y lo entrega como descarga en el editor. Vuelve enseguida: consulta «export» en state para saber si terminó.",
               {"format": "string", "resolution": "number", "fps": "number", "aspect": "string"}),
    "undo": ("Deshace el último cambio.", {}),
}
AGENTE = contextvars.ContextVar("agente", default="Agente")    # nombre con el que se presentó el cliente MCP
_TIPO = {"string": str, "number": (int, float)}


def validar(nombre, args):
    """→ argumentos limpios. Rechaza acciones y tipos fuera de la lista; ignora claves desconocidas."""
    if nombre not in ACCIONES:
        raise ValueError(f"acción desconocida: {nombre}")
    out = {}
    for k, t in ACCIONES[nombre][1].items():
        v = args.get(k)
        if isinstance(v, str) and t.startswith("number"):        # los modelos pequeños mandan "3" entre comillas
            try: v = float(v)
            except ValueError: raise ValueError(f"{nombre}: «{k}» debe ser un número") from None
        if v is None:
            if t.endswith("*"): raise ValueError(f"{nombre}: falta «{k}»")
            continue
        if isinstance(v, bool) or not isinstance(v, _TIPO[t.rstrip("*")]) or v != v or v in (float("inf"), float("-inf")):
            raise ValueError(f"{nombre}: «{k}» no es válido")
        out[k] = v[:20000] if isinstance(v, str) else v
    if nombre in ("update_shot", "grade") and not set(out) - {"shot"}:
        raise ValueError(f"{nombre}: no indica ningún cambio")
    return out


class Canal:
    """Cola de acciones para el editor abierto. Manda la última pestaña que da permiso; las anteriores se retiran."""

    def __init__(self):
        self.c = threading.Condition(); self.editor = None; self.viejos = set(); self.visto = 0.0; self.cola = []; self.en_curso = None; self.res = {}

    def conectado(self):
        return bool(self.editor) and (self.en_curso is not None or time.time() - self.visto < 30)

    def siguiente(self, editor, espera=20):
        with self.c:
            if editor in self.viejos: return {"replaced": True}
            if editor != self.editor:
                if self.editor: self.viejos.add(self.editor)
                self.editor = editor; self.en_curso = None; self.c.notify_all()
            self.visto = time.time(); fin = self.visto + espera
            while not self.cola and self.editor == editor and time.time() < fin:
                self.c.wait(max(.01, fin - time.time())); self.visto = time.time()
            if self.editor != editor: return {"replaced": True}
            if not self.cola: return {}
            x = self.cola.pop(0); self.en_curso = x["id"]; return x

    def resultado(self, editor, i, data=None, error=None):
        with self.c:
            if editor == self.editor and i == self.en_curso:
                self.en_curso = None; self.visto = time.time(); self.res[i] = (data, error); self.c.notify_all()
        return {"ok": True}

    def cerrar(self, editor):
        with self.c:
            if editor == self.editor:
                self.viejos.add(editor); self.editor = None; self.en_curso = None; self.cola.clear(); self.c.notify_all()
        return {"ok": True}

    def pedir(self, nombre, args, espera=180):
        args = validar(nombre, args)
        with self.c:
            if not self.conectado():
                raise ValueError("No hay ningún editor abierto con permiso. En VideoScope Studio, módulo IA, activa «Permitir que otras IA editen este montaje».")
            dueño = self.editor; x = {"id": uuid.uuid4().hex, "action": nombre, "args": args, "agent": AGENTE.get()}; self.cola.append(x); self.c.notify_all(); fin = time.time() + espera
            while x["id"] not in self.res and self.editor == dueño and time.time() < fin:
                self.c.wait(max(.01, fin - time.time()))
            if x["id"] in self.res:
                data, error = self.res.pop(x["id"])
                if error: raise ValueError(error)
                return data
            if x in self.cola: self.cola.remove(x)
            raise ValueError("El editor se cerró o retiró el permiso." if self.editor != dueño else "El editor no ha respondido a tiempo. Consulta el estado antes de repetir.")


CANAL = Canal()


# ---------- estudio → modelo local ----------
_SIN_PROXY = None


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None        # una redirección podría sacar el guion del equipo


def _archivo():
    from .actores import raiz
    return raiz().parent / "ia.json"


def _guardar_privado(p, texto):
    t = p.with_suffix(".tmp"); t.unlink(missing_ok=True)
    with os.fdopen(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f: f.write(texto)
    t.replace(p)


def token_guardado():
    """Token estable del servidor local, para no reconfigurar los clientes en cada arranque."""
    import secrets
    p = _archivo().with_name("token")
    v = p.read_text(encoding="utf-8").strip() if p.is_file() else ""
    if len(v) < 20: v = secrets.token_urlsafe(24); _guardar_privado(p, v)
    return v


def _url(u):
    p = urlparse(str(u).strip())
    if p.scheme != "http" or p.hostname not in ("127.0.0.1", "localhost", "::1") or p.username or p.query or p.fragment:
        raise ValueError("Solo se admiten modelos de este equipo: http://127.0.0.1:PUERTO/v1")
    return p.geturl().rstrip("/")


def _http(cfg, ruta, cuerpo=None, espera=15):
    global _SIN_PROXY
    _SIN_PROXY = _SIN_PROXY or urllib.request.build_opener(urllib.request.ProxyHandler({}), _SinRedireccion())
    h = {"Content-Type": "application/json"}
    if cfg.get("token"): h["Authorization"] = "Bearer " + cfg["token"]
    try:
        with _SIN_PROXY.open(urllib.request.Request(_url(cfg["url"]) + ruta, json.dumps(cuerpo).encode() if cuerpo else None, h), timeout=espera) as r:
            return json.loads(r.read(8 << 20))
    except urllib.error.HTTPError as e:
        try: m = json.loads(e.read(65536))["error"]; m = m["message"] if isinstance(m, dict) else m
        except Exception: m = ""
        raise ValueError(f"La IA respondió {e.code}: {m or e.reason}") from None
    except (OSError, ValueError) as e:
        if isinstance(e, TimeoutError) or "timed out" in str(e): raise ValueError("La IA ha tardado demasiado en responder.") from None
        raise ValueError("No se pudo hablar con la IA. Comprueba que está abierta, con su servidor local activado y en esa dirección.") from None


def estado():
    p = _archivo(); c = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    return {"configured": bool(c), "url": c.get("url", ""), "model": c.get("model", ""), "models": c.get("models", []), "editor": CANAL.conectado()}


def conectar(d):
    cfg = {"url": _url(d["url"]), "token": str(d.get("token") or "").strip()}
    if re.search(r"[\r\n]", cfg["token"]): raise ValueError("Token no válido")
    if not cfg["token"] and _archivo().is_file():             # reconectar o cambiar de modelo sin volver a escribir el token
        previo = json.loads(_archivo().read_text(encoding="utf-8")); cfg["token"] = previo["token"] if previo["url"] == cfg["url"] else ""
    r = _http(cfg, "/models"); ids = [str(m["id"]) for m in (r.get("data") or []) if isinstance(m, dict) and m.get("id")] if isinstance(r, dict) else []
    if not ids: raise ValueError("La IA no ofrece ningún modelo. Carga uno y vuelve a conectar.")
    cfg["models"] = ids[:100]; cfg["model"] = d["model"] if d.get("model") in ids else ids[0]
    _guardar_privado(_archivo(), json.dumps(cfg)); return estado()


def olvidar():
    _archivo().unlink(missing_ok=True); return estado()


def _sistema():
    """Corto a propósito: Anticristo trabaja con 2048 tokens de contexto en equipos modestos, respuesta incluida."""
    return ("""Eres el ayudante de VideoScope Studio, un editor de vídeo. Responde SOLO con JSON: {"reply": "frase breve", "actions": [...]}. Sin cambios, actions es [].
Acciones, con «shot» = número de plano:
{"action":"script","args":{"text":"guion"}} escribe planos nuevos al final
{"action":"add_shot","args":{"name":"personaje","line":"diálogo","action":"lo que se ve","after":2}} un solo plano
{"action":"update_shot","args":{"shot":2,"duration":6,"camera":"in","transition":"cut","line":"…","action":"…","name":"…"}} cambia solo lo que pongas; duration en segundos; camera: fixed fija, in acercamiento, out retroceso, pan desplazamiento; transition: cut o fade
{"action":"move_shot","args":{"shot":3,"to":1}} cambia el orden
{"action":"remove_shot","args":{"shot":3}}
{"action":"add_title","args":{"text":"…","start":0,"duration":3}}
{"action":"grade","args":{"shot":1,"temperature":0.3}} color; sin shot, todos. temperature: cálido 0.3, frío -0.3; exposure: claro 0.4, oscuro -0.4; saturation: vivo 1.3, apagado 0.7; contrast: 0.5 a 1.6
{"action":"voice","args":{"shot":2}} genera la voz del diálogo
Ejemplos
Petición: escribe una escena de tres planos en un taller
{"reply":"Escena de tres planos.","actions":[{"action":"script","args":{"text":"INT. TALLER - DÍA\\n\\nMarta levanta una caja del suelo.\\n\\nMARTA: Pesa demasiado.\\n\\nPAU: Déjame a mí."}}]}
Petición: que el plano 4 dure 5 segundos con retroceso
{"reply":"Plano 4: 5 segundos con retroceso.","actions":[{"action":"update_shot","args":{"shot":4,"duration":5,"camera":"out"}}]}
Petición: el plano 2 más frío y oscuro
{"reply":"Plano 2 más frío y oscuro.","actions":[{"action":"grade","args":{"shot":2,"temperature":-0.3,"exposure":-0.4}}]}""")


def _montaje(e, texto, tope=2200):
    """Montaje en pocas palabras → (texto, aviso). Si no cabe entero, van primero los planos que nombra la petición."""
    ps = [x for x in (e.get("shots") or [])[:500] if isinstance(x, dict)]
    if not ps: return "vacío", None
    citados = {int(n) for n in re.findall(r"\b\d{1,3}\b", texto)}; elegidos, usado = {}, 0
    for x in sorted(ps, key=lambda x: (x.get("shot") not in citados, x.get("shot"))):
        que = f'{x.get("name") or "Voz"}: «{x["line"]}»' if x.get("line") else str(x.get("action") or "sin descripción")
        l = f'{x.get("shot")}. {x.get("duration")} s, cámara {x.get("camera")}. {que[:160]}'
        if usado + len(l) > tope: break
        elegidos[x.get("shot")] = l; usado += len(l)
    aviso = f"Tu IA solo ha visto {len(elegidos)} de los {len(ps)} planos: el montaje no cabe entero en su memoria." if len(elegidos) < len(ps) else None
    return f"{len(ps)} planos, {e.get('duration', 0)} s en total.\n" + "\n".join(elegidos[k] for k in sorted(elegidos)), aviso


def _ordenar(n, s):
    """Corrige confusiones habituales de los modelos pequeños: encabezado como personaje y diálogo dentro de la acción."""
    if n == "script" and isinstance(s.get("text"), str):         # «Inés:» o «INEs:» → «INÉS:», que es como el editor reconoce un diálogo
        return {**s, "text": re.sub(r"^([^\W\d_][\w .'-]{0,30}):(?=\s*\S)", lambda m: m[0].upper(), s["text"], flags=re.M)}
    if n != "add_shot": return s
    s = dict(s); nombre = str(s.get("name") or "")
    if re.match(r"(INT|EXT)\b", nombre, re.I): s.setdefault("scene", nombre); s["name"] = ""
    m = re.fullmatch(r"\s*([^\W\d_][\w .'-]{0,30}):\s*[«\"'“](.+?)[»\"'”]\s*", str(s.get("action") or ""), re.S)
    if m and not s.get("line"): s.update(name=m[1], line=m[2]); s.pop("action")
    return s


def extraer(texto):
    """Respuesta del modelo → (frase, acciones válidas, avisos). Lo que no encaja se descarta y se dice."""
    t = re.sub(r"<think>.*?</think>", "", texto, flags=re.S).strip(); dec = json.JSONDecoder(strict=False); d = None
    for m in re.finditer(r"\{", t):
        try: x, _ = dec.raw_decode(t[m.start():])
        except ValueError: continue
        if isinstance(x, dict) and ("actions" in x or "reply" in x or "action" in x): d = x; break
    if d is None: return t[:4000], [], (["La respuesta no tenía el formato esperado; no hay cambios que aplicar."] if "{" in t else [])
    lista = d.get("actions", [d] if "action" in d else []); acciones, avisos = [], []
    for a in (lista if isinstance(lista, list) else [])[:60]:
        try:
            if not isinstance(a, dict): raise ValueError("acción no válida")
            n = str(a.get("action", "")); s = a.get("args") if isinstance(a.get("args"), dict) else a
            if s is a: s = {**a, "action": a.get("description")}      # «action» nombra la acción; la del plano llega en args o description
            acciones.append({"action": n, "args": validar(n, _ordenar(n, s))})
        except ValueError as e: avisos.append(str(e))
    return str(d.get("reply") or "")[:4000], acciones, avisos


def preguntar(d):
    p = _archivo()
    if not p.is_file(): raise ValueError("Conecta antes una IA.")
    cfg = json.loads(p.read_text(encoding="utf-8")); texto = str(d["text"]).strip()
    if not texto: raise ValueError("Escribe qué quieres hacer.")
    if len(texto) > 2000: raise ValueError("Petición demasiado larga para una IA local: usa menos de 2000 caracteres.")
    montaje, aviso = _montaje(d.get("state") or {}, texto)
    previo = [{"role": m["role"], "content": str(m["content"])[:300]} for m in (d.get("history") or [])[-2:] if isinstance(m, dict) and m.get("role") in ("user", "assistant")]
    msgs = [{"role": "system", "content": _sistema()}, *previo, {"role": "user", "content": "MONTAJE ACTUAL: " + montaje + "\n\nPetición: " + texto}]
    r = _http(cfg, "/chat/completions", {"model": cfg["model"], "messages": msgs, "temperature": .3, "stream": False}, 900)
    try: s = r["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError): raise ValueError("La IA devolvió una respuesta que no entiendo.") from None
    frase, acciones, avisos = extraer(s)
    return {"reply": frase, "actions": acciones, "warnings": avisos, "notice": aviso}
