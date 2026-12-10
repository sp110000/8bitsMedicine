"""Cola de producción por lotes, persistente en disco (output/queue.json).

- Cada trabajo es independiente: un fallo no detiene los demás (estado «error» + log).
- Render secuencial (un episodio a la vez) para no agotar la RAM de Colab gratuito.
- Pausa/reanudación/cancelación entre episodios; dentro de un episodio, el render por segmentos
  deja puntos de control en <salida>.chunks/, así que un corte de Colab se reanuda sin repetir trabajo.
- No asume que el proceso viva para siempre: al arrancar, los trabajos «running» vuelven a «queued»."""
from __future__ import annotations
import json, threading, time, traceback, uuid
from pathlib import Path
from .config import OUTPUT, ROOT

QF = OUTPUT / "queue.json"
_L = threading.Lock()
_state = {"paused": False, "worker": None}


def _load():
    if QF.exists():
        return json.loads(QF.read_text(encoding="utf-8"))
    return {"jobs": []}


def _save(q):
    QF.parent.mkdir(parents=True, exist_ok=True)
    tmp = QF.with_suffix(".tmp"); tmp.write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8"); tmp.replace(QF)


def recover():
    with _L:
        q = _load()
        for j in q["jobs"]:
            if j["status"] == "running":
                j["status"] = "queued"; j["log"].append("[recuperado tras interrupción: se reanuda desde el último segmento]")
        _save(q)


def add(src, quality="final"):
    """src: ruta relativa a projects/ (.bioscene.json o .mkr.json)."""
    p = (ROOT / src).resolve()
    if (ROOT / "projects").resolve() not in p.parents or not p.is_file():
        raise ValueError("ruta fuera de projects/ o inexistente")
    with _L:
        q = _load(); jid = uuid.uuid4().hex[:8]
        q["jobs"].append({"id": jid, "src": str(p.relative_to(ROOT)), "quality": quality, "status": "queued",
                          "log": [], "created": time.time()})
        _save(q)
    return jid


def control(action, jid=None):
    with _L:
        q = _load()
        if action == "pause": _state["paused"] = True
        elif action == "resume": _state["paused"] = False
        elif action == "cancel":
            for j in q["jobs"]:
                if j["id"] == jid and j["status"] in ("queued", "error"): j["status"] = "cancelled"
        elif action == "retry":
            for j in q["jobs"]:
                if j["id"] == jid and j["status"] in ("error", "cancelled"): j["status"] = "queued"
        _save(q)
    return status()


def status():
    q = _load(); q["paused"] = _state["paused"]; return q


def _update(jid, **kw):
    with _L:
        q = _load()
        for j in q["jobs"]:
            if j["id"] == jid:
                for k, v in kw.items():
                    if k == "log": j["log"].append(v)
                    else: j[k] = v
        _save(q)


def run_one(j):
    from .bioscene import produce
    log = lambda m: _update(j["id"], log=str(m)[:500])
    src = ROOT / j["src"]; doc = json.loads(src.read_text(encoding="utf-8"))
    if src.name.endswith(".mkr.json"):
        from .knowledge.compiler import compile_mkr
        doc = compile_mkr(doc, log=log)
    out = OUTPUT / "lotes" / src.name.split(".")[0]
    r = produce(doc, outdir=out, quality=j["quality"], log=log)
    return {k: r.get(k) for k in ("mp4", "mp3", "srt", "qa", "review", "perf")}


def run_all(stop_when_empty=True):
    recover()
    while True:
        if _state["paused"]:
            time.sleep(1); continue
        nxt = next((j for j in _load()["jobs"] if j["status"] == "queued"), None)
        if nxt is None:
            if stop_when_empty: return status()
            time.sleep(2); continue
        _update(nxt["id"], status="running", started=time.time())
        try:
            _update(nxt["id"], status="done", result=run_one(nxt), finished=time.time())
        except Exception as e:
            _update(nxt["id"], status="error", log=f"[error] {e}"); _update(nxt["id"], log=traceback.format_exc()[-1500:])


def start_background():
    if _state["worker"] and _state["worker"].is_alive():
        return False
    _state["worker"] = threading.Thread(target=run_all, kwargs={"stop_when_empty": True}, daemon=True); _state["worker"].start()
    return True
