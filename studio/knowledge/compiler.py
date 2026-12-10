"""Compilador de conocimiento médico: MKR → BioScene 2.0.

CONOCIMIENTO (MKR) → modelo biológico (escenarios + entidades del grafo) →
guion (beats) → plan cinematográfico (director) → BioScene DSL 2.0.

La sincronización es semántica: cada mención de una entidad en la narración
genera atención visual (etiqueta + iluminación) en la palabra exacta, y cada
evento se ejecuta durante la frase/palabra que lo describe. Los tiempos se
expresan como referencias a palabras; se resuelven tras generar y alinear la voz.
"""
from __future__ import annotations
import copy
from ..textnorm import split_sentences
from . import director, mkr as mkr_mod
from .events import EVENTS, program_for
from .graph import Graph, norm


class CompileError(ValueError):
    pass


def _sentence_of(narr, word_idx):
    n = 0
    for k, s in enumerate(split_sentences(narr)):
        n += len(s.split())
        if word_idx < n:
            return k
    return 0


def _word_ref(narr, idx):
    words = narr.split()
    w = norm(words[idx]).strip().replace(" ", "")
    nth = sum(1 for j in range(idx) if norm(words[j]).strip().replace(" ", "").startswith(w.replace(" ", "")))
    return {"word": w, "nth": nth} if nth else {"word": w}


def compile_mkr(doc, graph=None, log=print):
    probs = mkr_mod.validate(doc, graph)
    if probs:
        raise CompileError("MKR inválido:\n  - " + "\n  - ".join(probs))
    G = graph or Graph.load()
    SC = mkr_mod.load_scenarios()
    R = director.rules()
    ep = doc["episode"]
    claims = {c["id"]: c for c in doc["claims"]}
    out = {
        "bioscene": "2.0",
        "meta": {"series": ep["series"], "unit": ep.get("unit", ""), "episode": ep["number"], "topic": ep["topic"],
                 "title": ep["title"], "lang": ep.get("lang", "es"), "compiled_from": f"MKR {doc['mkr']}",
                 "version": ep.get("version", "1.0.0")},
        "cta": ep.get("cta", "Sigue a @8bitsMedicine"),
        "science": {"objective": "; ".join(ep.get("objectives", [])), "audience": ep.get("audience", ""),
                    "mechanism": " → ".join(b.get("outcome", b["id"]) for b in doc["mechanism"]),
                    "claims": [{"text": c["text"], "evidence": c["evidence"], "refs": c.get("refs", [])} for c in doc["claims"]],
                    "simplifications": [s["text"] if isinstance(s, dict) else s for s in doc.get("simplifications", [])],
                    "references": doc["references"], "uncertainties": doc.get("uncertainties", [])},
        "review": doc.get("review", {"status": "pendiente", "approved_by": None, "date": None}),
        "output": {"duration": ep.get("duration", 60), "fps": 30, "internal": doc.get("render", {}).get("internal", [360, 640])},
        "narration": doc.get("narration", {"voice": "kokoro:em_alex", "max_speed": 1.12}),
        "worlds": {}, "scenes": [], "direction_log": [],
    }
    carry = None
    beats = doc["mechanism"]
    for i, b in enumerate(beats):
        sc = SC[b["setting"]]
        out["worlds"].setdefault(b["setting"], copy.deepcopy(sc["world"]))
        world = out["worlds"][b["setting"]]
        stype = {s["id"]: s["type"] for s in world["structures"]}
        narr = b["narration"]
        scene = {"id": b["id"], "world": b["setting"], "narration": narr,
                 "hud": {"stage": b.get("stage", ""), "scale": b.get("scale_label", b.get("scale", "").capitalize())},
                 "animate": [], "entities": [], "events": [], "labels": [], "spotlights": [], "fields": [],
                 "camera_drift": R.get("camera_drift", 0.0)}
        if b.get("set"):
            scene["set"] = b["set"]
        for a in b.get("actors", []):
            ent = dict(a); ent["id"] = a["id"]
            if "entity" in a and not a.get("from_previous"):
                e = G.get(a["entity"])
                if e is None:
                    raise CompileError(f"beat {b['id']}: actor con entidad desconocida {a['entity']}")
                ent["type"] = a.get("type") or e.get("sprite")
            ent.pop("entity", None)
            scene["entities"].append(ent)
        cev = []
        for ev in b.get("events", []):
            typ = ev["type"]; at = ev.get("during", "start"); until = ev.get("until", "end")
            subj = ev.get("subject"); grp = ev.get("group")
            anchor = ev.get("anchor") or (f"{subj}.center" if subj in stype else None) or (f"@{grp}" if grp else None)
            c = {"type": typ, "during": at, "until": until, "group": grp, "anchor": ev.get("frame_on") or anchor,
                 "shot": ev.get("shot"), "zoom": ev.get("zoom"), "frame": ev.get("frame")}
            if subj in stype and typ not in ("reveal", "highlight") and not grp:
                p, a0, a1 = program_for(stype[subj], ev)
                scene["animate"].append({"structure": subj, "param": p, "from": a0, "to": a1, "start": at, "end": until,
                                         "ease": ev.get("ease", "inout")})
            elif typ == "reveal":
                scene["animate"].append({"structure": subj, "param": "reveal", "from": 0.0, "to": 1.0, "start": at,
                                         "end": ev.get("until", {"pct": 0.25})})
            elif typ == "highlight":
                scene["spotlights"].append({"target": anchor, "radius": ev.get("radius", 26), "at": at, "until": until})
            elif typ == "migration":
                scene["events"].append({"at": at, "group": grp, "do": "follow_path", "path": ev["path"], "until": until,
                                        "stagger": ev.get("stagger", 0.15), "spread": ev.get("spread", 2.0)})
            elif typ == "chemotaxis":
                scene["events"].append({"at": at, "group": grp, "do": "chemotaxis", "targets": ev["targets"],
                                        "assign": ev.get("assign", "split"), "speed": ev.get("speed", 14), "spread": ev.get("spread", 6)})
            elif typ == "division":
                scene["events"].append({"at": at, "group": grp, "do": "divide", "duration": 1.2, "stagger": ev.get("stagger", 0.1),
                                        **({"subset": ev["subset"]} if "subset" in ev else {})})
            elif typ == "differentiation":
                scene["events"].append({"at": at, "group": grp, "do": "differentiate", "to": ev["to"],
                                        **({"from": ev["from"]} if "from" in ev else {}), "duration": 1.4, "stagger": 0.2})
            elif typ == "apoptosis":
                scene["events"].append({"at": at, "group": grp, "do": "apoptosis", "duration": 2.4})
            elif typ == "binding":
                scene["events"].append({"at": at, "group": grp, "do": "bind", "duration": 3.0})
            elif typ == "attach":
                scene["events"].append({"at": at, "group": grp, "do": "attach", "anchor": ev["anchor"], "jitter": 0.15})
                continue
            elif typ == "signaling":
                for src in ev["sources"]:
                    scene["fields"].append({"source": src, "rate": 3, "life": 3.5, "r": 0.6, "start": at, "bind_to": ev.get("to")})
            else:
                raise CompileError(f"beat {b['id']}: evento {typ} sin traducción para el sujeto {subj or grp}")
            cev.append(c)
        # sincronización semántica: menciones → etiqueta + atención visual en la palabra exacta
        binds = sc.get("bindings", {})
        L = R["labels"]; per_sent, done = {}, set()
        manual = {(lb.get("anchor"), lb.get("text")) for lb in b.get("labels", [])}
        manual_anchors = {a for a, _ in manual}
        for eid, idx, term in G.mentions(narr, candidates=set(binds)):
            if eid in done or eid in b.get("no_label", []) or binds[eid] in manual_anchors:
                continue
            k = _sentence_of(narr, idx)
            if per_sent.get(k, 0) >= L["max_per_sentence"]:
                continue
            per_sent[k] = per_sent.get(k, 0) + 1; done.add(eid)
            e = G.get(eid); wref = _word_ref(narr, idx)
            side = b.get("label_sides", {}).get(eid) or ("left" if len(scene["labels"]) % 2 else "right")
            scene["labels"].append({"text": b.get("label_text", {}).get(eid, e["label"]), "anchor": binds[eid], "at": wref,
                                    "until": b.get("label_until", {}).get(eid, {"sentence": k, "edge": "end", "offset": L["linger_seconds"]}),
                                    "side": side, "style": "process" if e["level"] == "proceso" else "name", "entity": eid})
            if L.get("spot_first_mention") and not binds[eid].startswith("@"):
                scene["spotlights"].append({"target": binds[eid], "radius": 30, "at": wref,
                                            "until": dict(wref, offset=wref.get("offset", 0) + L["spot_seconds"]), "strength": 0.45})
        for ro in b.get("readouts", []):  # lecturas dinámicas (p. ej., nº de cromosomas / cantidad de ADN)
            scene["labels"].append({"text": ro.get("title", " "), "text_from": ro["from"], "anchor": ro["anchor"],
                                    "at": ro.get("at", 0.4), "until": ro.get("until", "end"), "side": ro.get("side", "down"),
                                    "style": "readout"})
        for lb in b.get("labels", []):
            scene["labels"].append(lb)
        weak = sorted({claims[c]["evidence"] for c in b.get("claims", []) if c in claims and claims[c]["evidence"] in R["evidence_labels"]})
        if weak and b.get("focus"):
            scene["labels"].append({"text": R["evidence_labels"][weak[0]], "anchor": b.get("evidence_anchor", b["focus"]),
                                    "at": b.get("evidence_at", {"sentence": 0, "offset": 0.8}), "until": "end",
                                    "side": b.get("evidence_side", "down"), "style": "evidence"})
        prev = beats[i - 1] if i else None; nxt = beats[i + 1] if i + 1 < len(beats) else None
        cam, tr, carry, why = director.plan(b, prev, nxt, sc, cev, R, carry)
        scene["camera"] = cam; scene["transition"] = tr
        out["direction_log"].append({"beat": b["id"], "decisions": why, "transition": tr})
        for k in ("animate", "entities", "events", "labels", "spotlights", "fields"):
            if not scene[k]:
                scene.pop(k)
        out["scenes"].append(scene)
    return out
