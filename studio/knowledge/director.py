"""Director cinematográfico automático: eventos biológicos → decisiones de cámara.

Reglas en data/director_rules.json (configurables). Principios:
  · contexto antes que detalle (plano general al entrar en un escenario nuevo);
  · cada evento recibe el plano que mejor lo explica (migración → seguimiento,
    unión molecular → primer plano, transformación → cámara estable);
  · cambio de escala hacia lo fino → acercamiento «a través» del foco + disolución tramada;
  · deriva lenta continua para evitar planos estáticos, nunca movimiento gratuito.
"""
from __future__ import annotations
import json
from ..config import ROOT
from .events import EVENTS


def rules():
    return json.loads((ROOT / "data" / "director_rules.json").read_text(encoding="utf-8"))


def scale_rank(R, s):
    order = R["scale_order"]
    return order.index(s) if s in order else len(order) // 2


def transition(R, prev, beat):
    if beat.get("direction", {}).get("transition"):
        t = beat["direction"]["transition"]
        return {"type": t, "duration": {"cut": 0, "section": 0.9, "iris": 0.7}.get(t, 0.5)}
    if prev is None:
        return {"type": "cut", "duration": 0}
    if prev["setting"] == beat["setting"]:
        k = "same_setting"
    else:
        a, b = scale_rank(R, prev.get("scale")), scale_rank(R, beat.get("scale"))
        k = "finer" if b > a else "coarser" if b < a else "lateral"
    t, d = R["transitions"][k]
    return {"type": t, "duration": d}


def plan(beat, prev, nxt, scenario, compiled_events, R=None, carry=None):
    """Devuelve (fotogramas clave de cámara, transición, plano final para continuidad)."""
    R = R or rules(); S = R["shots"]
    cx, cy = scenario["center"]
    focus = beat.get("focus")
    keys, why = [], []
    if beat.get("direction", {}).get("camera"):
        return beat["direction"]["camera"], transition(R, prev, beat), beat["direction"]["camera"][-1], ["manual"]
    same = prev is not None and prev["setting"] == beat["setting"] and carry
    if same:
        keys.append(dict(carry, at=0)); why.append("continuidad con la escena anterior")
    elif R.get("context_first", True):
        z0 = beat.get("context_zoom", S["establishing"]["zoom"])
        keys.append({"at": 0, "x": cx, "y": cy, "zoom": z0}); why.append("plano de situación")
        if focus:
            keys.append({"at": {"sentence": 0, "offset": 0.6}, "target": focus, "zoom": S["medium"]["zoom"] * 0.8})
    for ev in compiled_events:
        shot = ev.get("shot") or EVENTS.get(ev["type"], (None,) * 5)[4]
        at = ev.get("during", "start"); until = ev.get("until", "end")
        subj = ev.get("anchor")
        if shot == "follow" and ev.get("group"):
            keys.append({"at": at, "x": cx, "y": cy, "zoom": S["follow"]["zoom"] * R["follow_context_pull"], "target": subj or focus or [cx, cy]})
            keys.append({"at": _off(at, 1.2), "follow": ev["group"], "zoom": S["follow"]["zoom"]})
            keys.append({"at": until, "follow": ev["group"], "zoom": S["follow"]["zoom"] * 1.1})
            why.append(f"seguimiento de {ev['group']} ({ev['type']})")
        elif shot == "closeup" and subj:
            keys.append({"at": _off(at, 0.3), "target": subj, "zoom": S["closeup"]["zoom"]}); why.append(f"primer plano: {ev['type']}")
        elif shot in ("medium",) and (subj or focus):
            keys.append({"at": at, "target": subj or focus, "zoom": ev.get("zoom") or S["medium"]["zoom"]}); why.append(f"plano medio: {ev['type']}")
        elif shot in ("hold", "establishing"):
            z = S[shot]["zoom"] if not ev.get("zoom") else ev["zoom"]
            keys.append({"at": at, "target": ev.get("frame") or focus or [cx, cy], "zoom": z})
            keys.append({"at": until, "target": ev.get("frame") or focus or [cx, cy], "zoom": z * 1.04})
            why.append(f"cámara estable: {ev['type']}")
    last = dict(keys[-1]); last.pop("at", None)
    if nxt is not None and nxt["setting"] != beat["setting"] and scale_rank(R, nxt.get("scale")) > scale_rank(R, beat.get("scale")):
        target = beat.get("exit") or focus
        if target:
            zf = (last.get("zoom", 1) if "zoom" in last else 1) * R["zoom_through_factor"]
            keys.append({"at": {"pct": 0.86}, "target": target, "zoom": max(zf * 0.6, 2.0)})
            keys.append({"at": "end", "target": target, "zoom": max(zf, 3.5)})
            why.append("acercamiento a través del foco (cambio de escala)")
            last = {"target": target, "zoom": max(zf, 3.5)}
    elif "follow" not in last:
        keys.append(dict(last, at="end", zoom=last.get("zoom", 1) * 1.05))
    return keys, transition(R, prev, beat), last, why


def _off(at, d):
    if isinstance(at, (int, float)):
        return at + d
    if isinstance(at, dict):
        return dict(at, offset=at.get("offset", 0) + d)
    if at == "start":
        return d
    return at
