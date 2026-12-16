"""Plan → trabajos encolados, y bucle del trabajador (subproceso por trabajo, latido, cancelación, reintentos).

Concurrencia: un trabajo «gl» a la vez por máquina (el raymarcher ocupa todos los núcleos con llvmpipe); los «cpu»
(voz, música, rótulos, montaje, QA) pueden ir en paralelo hasta `cpu_slots`.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .jobs import JobStore, owner_id
from .manifest import ROOT


def enqueue_plan(store: JobStore, plan, batch=None, priority=0):
    if not plan["ok"]:
        raise ValueError(f"plan no ejecutable: errores={plan['errors'][:5]} faltan={list(plan['missing'])[:8]}")
    batch = batch or f"{plan['episode']['id']}-{plan['quality']}"
    lite = {k: plan[k] for k in ("episode", "quality", "lang", "shots", "scenes", "audio", "music", "brand", "subtitles",
                                 "sources", "approvals", "compose_key", "duration", "narration_sha256")}
    deps = []
    for s in plan["shots"]:
        jid, _ = store.enqueue("render_shot", s["hash"], {"spec": s["spec"]}, batch=batch, label=s["id"], priority=priority,
                               resource="gl", est_s=s.get("est_s"))
        deps.append(jid)
        if s["spec"].get("labels") or s["spec"].get("captions"):
            lj, _ = store.enqueue("labels", s["labels_hash"], {"spec": s["spec"], "lang": plan["lang"], "shot_hash": s["hash"]},
                                  batch=batch, label=f"{s['id']} rótulos", priority=priority, resource="cpu")
            deps.append(lj)
    for a in plan["audio"]:
        jid, _ = store.enqueue("tts", a["key"], {"key": a["key"], "text": a["text"], "voice": a["voice"], "speed": a["speed"]},
                               batch=batch, label=f"voz {a['scene']}", priority=priority + 1, resource="cpu")
        deps.append(jid)
    if plan.get("music"):
        m = plan["music"]
        jid, _ = store.enqueue("music", m["key"], {**m, "duration": plan["duration"]}, batch=batch, label="música",
                               priority=priority + 1, resource="cpu")
        deps.append(jid)
    cj, _ = store.enqueue("compose", plan["compose_key"], {"plan": lite}, deps=deps, batch=batch, label="montaje",
                          priority=priority, resource="cpu")
    out_dir = str(ROOT / "output" / "v11" / "entregas" / plan["episode"]["id"] /
                  f"{plan['episode']['version']}-{plan['lang']}-{plan['compose_key'][:8]}")
    qj, _ = store.enqueue("qa", plan["compose_key"], {"dir": out_dir, "plan": lite}, deps=[cj], batch=batch, label="QA técnica",
                          priority=priority, resource="cpu", max_attempts=1)
    store.promote()
    return {"batch": batch, "jobs": len(deps) + 2, "compose": cj, "qa": qj}


def _run_one(store, job, owner, lease_s, timeout_s, log):
    with tempfile.TemporaryDirectory(prefix="bysp_job_") as td:
        res = Path(td) / "result.json"
        cmd = [sys.executable, "-m", "studio.production.runner", str(store.path), job["id"], owner, str(res)]
        logf = (store.path.parent / "logs"); logf.mkdir(exist_ok=True)
        with open(logf / (job["id"].replace(":", "_") + ".log"), "a") as lf:
            lf.write(f"\n=== {time.strftime('%F %T')} intento {job['attempts']} ({owner})\n"); lf.flush()
            pr = subprocess.Popen(cmd, cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT)
            t0 = time.time(); cancelled = False
            while pr.poll() is None:
                time.sleep(2.0)
                if not store.heartbeat(job["id"], owner, lease_s):
                    if not cancelled:   # cancelación pedida: aviso cooperativo y, si no basta, se termina el proceso
                        res.with_suffix(".cancel").touch(); cancelled = time.time()
                    elif time.time() - cancelled > 20:
                        pr.terminate()
                if time.time() - t0 > timeout_s:
                    pr.terminate(); time.sleep(5); pr.kill()
                    store.fail(job["id"], owner, f"tiempo agotado ({timeout_s:.0f} s)"); return "timeout"
        out = json.loads(res.read_text()) if res.exists() else {"ok": False, "retry": True, "error": f"sin resultado (código {pr.returncode})"}
    if out["ok"]:
        store.complete(job["id"], owner, out["result"], out.get("artifact"))
        log(f"✓ {job['id']} ({job.get('label')}) {time.time() - t0:.1f} s")
        return "done"
    st = store.fail(job["id"], owner, out["error"], retry=out.get("retry", True))
    log(f"✗ {job['id']} → {st}: {out['error'][:300]}")
    return st


def work(store: JobStore, resources=("gl", "cpu"), max_jobs=None, idle_exit=True, lease_s=90.0, log=print):
    """Procesa trabajos hasta vaciar la cola (idle_exit) o hasta max_jobs. Secuencial por diseño en CPU compartida."""
    owner = owner_id(); n = 0
    while max_jobs is None or n < max_jobs:
        for jid, st in store.reap():
            log(f"⚠ atascado {jid} → {st}")
        store.promote()
        job = store.claim(owner, resources, lease_s)
        if job is None:
            if idle_exit:
                break
            time.sleep(5); continue
        est = job.get("est_s") or 600
        _run_one(store, job, owner, lease_s, timeout_s=max(900.0, 4 * est), log=log)
        n += 1
    return n
