"""CLI de producción BySP Studios V11.

    python -m studio.production validate <manifiesto>
    python -m studio.production compile  <episodio.json> [--quality preview|draft|final] [--json]
    python -m studio.production series   <serie.json>
    python -m studio.production enqueue  <episodio.json>… [--quality …] [--batch NOMBRE]
    python -m studio.production work     [--max N] [--resources gl,cpu] [--wait]
    python -m studio.production status   [--batch NOMBRE]
    python -m studio.production list     [--batch NOMBRE] [--status ESTADO]
    python -m studio.production cancel   (<job_id> | --batch NOMBRE)
    python -m studio.production retry    <job_id>
    python -m studio.production events   [<job_id>]
    python -m studio.production devqueue <episodio.json>…
    python -m studio.production narration-hash <episodio.json>   (para registrar una narración canónica aprobada)
    python -m studio.production preview  <episodio.json>… [--per-shot 3]   (hoja de contacto para aprobar cámara)
"""
from __future__ import annotations

import argparse
import json
import sys

from . import compiler, manifest
from .jobs import JobStore


def _p(x):
    print(json.dumps(x, ensure_ascii=False, indent=1, default=str))


def _plan_text(p):
    e = p["episode"]
    print(f"{e['id']} · {e['title']} · v{e['version']} · {e['format']} {e['aspect']} · {p['quality']} · {p['duration']:.1f} s")
    for s in p["shots"]:
        est = f"{s['est_s'] / 60:.1f} min ({s['basis']})" if s["est_s"] else f"— ({s['basis']})"
        print(f"  plano {s['scene']}/{s['index']} {s['id']:<14} {s['world']:<18} {s['profile']:<10} {s['spec']['size'][0]}×{s['spec']['size'][1]}"
              f" ss{s['spec'].get('ss', 1)} {s['frames']} fot. · {est} · {s['hash']}")
    for a in p["audio"]:
        print(f"  voz {a['scene']} {a['voice']} ({len(a['text'])} car.) · {a['key']}")
    if p.get("music"):
        print(f"  música {p['music'].get('source')}:{p['music'].get('id')} · {p['music']['key']}")
    b = p["budget"]
    print(f"  cómputo estimado: {b['known_h']} h en {b['host']} · bases {b['basis']} · sin estimar {b['unestimated_items']}")
    for w in p["warnings"]:
        print("  aviso:", w)
    for er in p["errors"]:
        print("  ERROR:", er)
    for k, v in p["missing"].items():
        print(f"  FALTA {k}: {v}")
    print("  ejecutable" if p["ok"] else "  NO ejecutable")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bysp")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("validate"); a.add_argument("src")
    a = sub.add_parser("compile"); a.add_argument("src"); a.add_argument("--quality", default="final"); a.add_argument("--json", action="store_true")
    a = sub.add_parser("series"); a.add_argument("src")
    a = sub.add_parser("enqueue"); a.add_argument("src", nargs="+"); a.add_argument("--quality", default="final"); a.add_argument("--batch")
    a.add_argument("--priority", type=int, default=0)
    a = sub.add_parser("work"); a.add_argument("--max", type=int); a.add_argument("--resources", default="gl,cpu"); a.add_argument("--wait", action="store_true")
    a = sub.add_parser("status"); a.add_argument("--batch")
    a = sub.add_parser("list"); a.add_argument("--batch"); a.add_argument("--status")
    a = sub.add_parser("cancel"); a.add_argument("job", nargs="?"); a.add_argument("--batch")
    a = sub.add_parser("retry"); a.add_argument("job")
    a = sub.add_parser("events"); a.add_argument("job", nargs="?")
    a = sub.add_parser("devqueue"); a.add_argument("src", nargs="+")
    a = sub.add_parser("narration-hash"); a.add_argument("src")
    a = sub.add_parser("preview"); a.add_argument("src", nargs="+"); a.add_argument("--per-shot", type=int, default=3)
    for x in sub.choices.values():
        x.add_argument("--db")
    o = ap.parse_args(argv)
    if o.cmd == "validate":
        doc = manifest.load(o.src)
        probs = manifest.validate(doc, doc.get("schema") or "bysp.shot/1")
        _p({"valid": not probs, "problems": probs}); return 0 if not probs else 1
    if o.cmd == "compile":
        p = compiler.compile_episode(o.src, o.quality)
        _p(p) if o.json else _plan_text(p); return 0 if p["ok"] else 2
    if o.cmd == "series":
        _p(compiler.compile_series(o.src)); return 0
    if o.cmd == "devqueue":
        _p(compiler.dev_queue([compiler.compile_episode(s, "preview") for s in o.src])); return 0
    if o.cmd == "preview":
        from .preview import preview
        for x in o.src:
            r = preview(x, o.per_shot)
            if not r["sheet"]:
                _plan_text(r["plan"])
        return 0
    if o.cmd == "narration-hash":
        ep = manifest.load_episode(o.src); txt, h = manifest.narration_text(ep)
        _p({"sha256": h, "chars": len(txt), "note": "pégalo en narration.approved_sha256 sólo tras la aprobación de dirección"}); return 0
    st = JobStore(o.db)
    if o.cmd == "enqueue":
        from .worker import enqueue_plan
        for s in o.src:
            p = compiler.compile_episode(s, o.quality)
            if not p["ok"]:
                _plan_text(p); return 2
            _p(enqueue_plan(st, p, o.batch, o.priority))
        return 0
    if o.cmd == "work":
        from .worker import work
        n = work(st, tuple(o.resources.split(",")), o.max, idle_exit=not o.wait)
        print(f"{n} trabajos procesados"); _p(st.summary()); return 0
    if o.cmd == "status":
        _p(st.summary(o.batch)); return 0
    if o.cmd == "list":
        for j in st.list(o.batch, o.status):
            print(f"{j['status']:<10} {j['id']:<44} {j.get('label') or '':<24} intentos {j['attempts']}/{j['max_attempts']}"
                  + (f"  · {j['error'][:120]}" if j.get("error") else ""))
        return 0
    if o.cmd == "cancel":
        print(st.cancel(o.job, o.batch), "trabajos cancelados o con cancelación pedida"); return 0
    if o.cmd == "retry":
        st.requeue(o.job); _p(st.get(o.job)["status"]); return 0
    if o.cmd == "events":
        for e in reversed(st.events(o.job, 100)):
            print(e["ts"], e["job"], e["type"], e["data"] or "")
        return 0


if __name__ == "__main__":
    sys.exit(main())
