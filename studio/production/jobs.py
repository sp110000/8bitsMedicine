"""Cola persistente de producción (SQLite, modo WAL): dependencias, arrendamientos con latido, reanudación,
cancelación, reintentos con espera creciente y detección de trabajos atascados.

Estados: blocked (espera dependencias) → ready → running → done | failed | cancelled.
Un trabajo se identifica por (kind, key): la clave es el hash del contenido de sus entradas, así que encolar dos veces
lo mismo no duplica trabajo y un resultado ya hecho se reutiliza (idempotencia).
"""
from __future__ import annotations

import json
import os
import socket
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from .manifest import ROOT

DEFAULT_DB = Path(os.environ.get("BYSP_STATE_DIR", ROOT / "output" / "v11" / "state")) / "jobs.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, key TEXT NOT NULL, batch TEXT, label TEXT,
  payload TEXT NOT NULL, deps TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 0,
  resource TEXT NOT NULL DEFAULT 'cpu', est_s REAL, attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL DEFAULT 3,
  not_before REAL NOT NULL DEFAULT 0, lease_owner TEXT, lease_expires REAL, cancel_requested INTEGER NOT NULL DEFAULT 0,
  created REAL NOT NULL, updated REAL NOT NULL, started REAL, finished REAL, result TEXT, error TEXT
);
CREATE INDEX IF NOT EXISTS jobs_status ON jobs(status, priority, created);
CREATE INDEX IF NOT EXISTS jobs_batch ON jobs(batch);
CREATE TABLE IF NOT EXISTS events (
  n INTEGER PRIMARY KEY AUTOINCREMENT, job TEXT, ts REAL NOT NULL, type TEXT NOT NULL, data TEXT
);
CREATE TABLE IF NOT EXISTS artifacts (
  key TEXT PRIMARY KEY, kind TEXT NOT NULL, path TEXT, sha256 TEXT, bytes INTEGER, meta TEXT, created REAL NOT NULL
);
"""

TERMINAL = ("done", "failed", "cancelled")


def owner_id():
    return f"{socket.gethostname()}:{os.getpid()}"


class JobStore:
    def __init__(self, path=None):
        self.path = Path(path or DEFAULT_DB)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(self.path, timeout=30)
        try:
            c.execute("PRAGMA journal_mode=WAL"); c.executescript(SCHEMA); c.commit()
        finally:
            c.close()

    @contextmanager
    def _tx(self):
        c = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA busy_timeout=30000")
        try:
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise
        finally:
            c.close()

    # ---------------------------------------------------------------- utilidades
    @staticmethod
    def _row(r):
        if r is None:
            return None
        d = dict(r)
        for k in ("payload", "deps", "result"):
            if d.get(k):
                d[k] = json.loads(d[k])
        return d

    def _event(self, c, job, typ, data=None):
        c.execute("INSERT INTO events(job, ts, type, data) VALUES(?,?,?,?)",
                  (job, time.time(), typ, json.dumps(data, ensure_ascii=False) if data is not None else None))

    # ---------------------------------------------------------------- encolar
    def enqueue(self, kind, key, payload, deps=(), batch=None, label=None, priority=0, resource="cpu", est_s=None,
                max_attempts=3):
        """Idempotente por (kind, key). Devuelve (id, estado)."""
        jid = f"{kind}:{key}"
        now = time.time()
        with self._tx() as c:
            r = c.execute("SELECT status FROM jobs WHERE id=?", (jid,)).fetchone()
            if r is not None:
                if r["status"] in ("failed", "cancelled"):   # encolar de nuevo, explícitamente, lo reactiva
                    st = "blocked" if deps else "ready"
                    c.execute("UPDATE jobs SET status=?, attempts=0, error=NULL, cancel_requested=0, not_before=0, payload=?, "
                              "deps=?, updated=? WHERE id=?", (st, json.dumps(payload, ensure_ascii=False), json.dumps(list(deps)),
                                                              now, jid))
                    self._event(c, jid, "reenqueued", {"from": r["status"]})
                    return jid, st
                if batch:
                    c.execute("UPDATE jobs SET batch=COALESCE(batch, ?) WHERE id=?", (batch, jid))
                return jid, r["status"]
            art = c.execute("SELECT key FROM artifacts WHERE key=?", (jid,)).fetchone()
            st = "done" if art else ("blocked" if deps else "ready")
            c.execute("INSERT INTO jobs(id, kind, key, batch, label, payload, deps, status, priority, resource, est_s, "
                      "max_attempts, created, updated, finished) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (jid, kind, key, batch, label, json.dumps(payload, ensure_ascii=False), json.dumps(list(deps)), st,
                       priority, resource, est_s, max_attempts, now, now, now if st == "done" else None))
            self._event(c, jid, "enqueued", {"status": st, "cached": bool(art)})
            return jid, st

    def requeue(self, jid):
        with self._tx() as c:
            c.execute("UPDATE jobs SET status='blocked', attempts=0, error=NULL, cancel_requested=0, not_before=0, "
                      "updated=? WHERE id=? AND status IN ('failed','cancelled')", (time.time(), jid))
            self._event(c, jid, "requeued")
        self.promote()

    # ---------------------------------------------------------------- planificación
    def promote(self):
        """blocked → ready cuando todas sus dependencias están hechas; propaga fallos/cancelaciones como bloqueo."""
        n = 0
        with self._tx() as c:
            st = {r["id"]: r["status"] for r in c.execute("SELECT id, status FROM jobs")}
            for r in c.execute("SELECT id, deps FROM jobs WHERE status='blocked'").fetchall():
                deps = json.loads(r["deps"])
                if all(st.get(d) == "done" for d in deps):
                    c.execute("UPDATE jobs SET status='ready', updated=? WHERE id=?", (time.time(), r["id"])); n += 1
                    self._event(c, r["id"], "ready")
        return n

    def claim(self, owner=None, resources=("cpu", "gl", "io"), lease_s=120.0):
        owner = owner or owner_id()
        now = time.time()
        q = ",".join("?" * len(resources))
        with self._tx() as c:
            r = c.execute(f"SELECT * FROM jobs WHERE status='ready' AND not_before<=? AND resource IN ({q}) "
                          "ORDER BY priority DESC, created LIMIT 1", (now, *resources)).fetchone()
            if r is None:
                return None
            c.execute("UPDATE jobs SET status='running', lease_owner=?, lease_expires=?, attempts=attempts+1, "
                      "started=?, updated=? WHERE id=? AND status='ready'", (owner, now + lease_s, now, now, r["id"]))
            self._event(c, r["id"], "claimed", {"owner": owner, "attempt": r["attempts"] + 1})
            return self._row(c.execute("SELECT * FROM jobs WHERE id=?", (r["id"],)).fetchone())

    def heartbeat(self, jid, owner, lease_s=120.0):
        """Renueva el arrendamiento. Devuelve False si se pidió cancelar o si el trabajo ya no es de este dueño."""
        with self._tx() as c:
            r = c.execute("SELECT lease_owner, status, cancel_requested FROM jobs WHERE id=?", (jid,)).fetchone()
            if r is None or r["status"] != "running" or r["lease_owner"] != owner:
                return False
            c.execute("UPDATE jobs SET lease_expires=?, updated=? WHERE id=?", (time.time() + lease_s, time.time(), jid))
            return not r["cancel_requested"]

    def complete(self, jid, owner, result=None, artifact=None):
        now = time.time()
        with self._tx() as c:
            r = c.execute("SELECT lease_owner, status FROM jobs WHERE id=?", (jid,)).fetchone()
            if r is None or r["status"] != "running" or r["lease_owner"] != owner:
                return False
            c.execute("UPDATE jobs SET status='done', result=?, finished=?, updated=?, lease_owner=NULL, lease_expires=NULL "
                      "WHERE id=?", (json.dumps(result, ensure_ascii=False), now, now, jid))
            if artifact:
                c.execute("INSERT OR REPLACE INTO artifacts(key, kind, path, sha256, bytes, meta, created) VALUES(?,?,?,?,?,?,?)",
                          (jid, artifact.get("kind", jid.split(":")[0]), artifact.get("path"), artifact.get("sha256"),
                           artifact.get("bytes"), json.dumps(artifact.get("meta"), ensure_ascii=False), now))
            self._event(c, jid, "done", {"s": round(now - (c.execute("SELECT started FROM jobs WHERE id=?", (jid,)).fetchone()[0] or now), 2)})
        self.promote()
        return True

    def fail(self, jid, owner, error, retry=True, backoff_s=30.0):
        now = time.time()
        with self._tx() as c:
            r = c.execute("SELECT * FROM jobs WHERE id=?", (jid,)).fetchone()
            if r is None or r["lease_owner"] != owner:
                return None
            again = retry and r["attempts"] < r["max_attempts"] and not r["cancel_requested"]
            st = "ready" if again else ("cancelled" if r["cancel_requested"] else "failed")
            c.execute("UPDATE jobs SET status=?, error=?, not_before=?, lease_owner=NULL, lease_expires=NULL, updated=?, "
                      "finished=? WHERE id=?", (st, str(error)[:4000], now + backoff_s * (2 ** (r["attempts"] - 1)) if again else 0,
                                                now, None if again else now, jid))
            self._event(c, jid, "retry" if again else st, {"error": str(error)[:500]})
            return st

    def cancel(self, jid=None, batch=None):
        """Cancela trabajos pendientes; los que están corriendo reciben la petición (el trabajador detiene el proceso)."""
        now = time.time(); n = 0
        with self._tx() as c:
            rows = c.execute("SELECT id, status FROM jobs WHERE " + ("id=?" if jid else "batch=?"), (jid or batch,)).fetchall()
            for r in rows:
                if r["status"] in ("ready", "blocked"):
                    c.execute("UPDATE jobs SET status='cancelled', updated=?, finished=? WHERE id=?", (now, now, r["id"])); n += 1
                    self._event(c, r["id"], "cancelled")
                elif r["status"] == "running":
                    c.execute("UPDATE jobs SET cancel_requested=1, updated=? WHERE id=?", (now, r["id"])); n += 1
                    self._event(c, r["id"], "cancel_requested")
        return n

    def reap(self, now=None):
        """Trabajos atascados (arrendamiento vencido: proceso muerto, contenedor reciclado) → vuelven a la cola."""
        now = now or time.time(); out = []
        with self._tx() as c:
            for r in c.execute("SELECT * FROM jobs WHERE status='running' AND lease_expires < ?", (now,)).fetchall():
                again = r["attempts"] < r["max_attempts"] and not r["cancel_requested"]
                st = "ready" if again else ("cancelled" if r["cancel_requested"] else "failed")
                c.execute("UPDATE jobs SET status=?, lease_owner=NULL, lease_expires=NULL, error=?, updated=? WHERE id=?",
                          (st, f"arrendamiento vencido (dueño {r['lease_owner']})", now, r["id"]))
                self._event(c, r["id"], "stuck_" + st, {"owner": r["lease_owner"]})
                out.append((r["id"], st))
        return out

    # ---------------------------------------------------------------- consulta
    def get(self, jid):
        with self._tx() as c:
            return self._row(c.execute("SELECT * FROM jobs WHERE id=?", (jid,)).fetchone())

    def list(self, batch=None, status=None, limit=500):
        cond, args = [], []
        if batch:
            cond.append("batch=?"); args.append(batch)
        if status:
            cond.append("status=?"); args.append(status)
        sql = "SELECT * FROM jobs" + (" WHERE " + " AND ".join(cond) if cond else "") + " ORDER BY created LIMIT ?"
        with self._tx() as c:
            return [self._row(r) for r in c.execute(sql, (*args, limit)).fetchall()]

    def summary(self, batch=None):
        with self._tx() as c:
            q = "SELECT status, COUNT(*) n, SUM(COALESCE(est_s,0)) est FROM jobs" + (" WHERE batch=?" if batch else "") + " GROUP BY status"
            rows = c.execute(q, (batch,) if batch else ()).fetchall()
            stuck = c.execute("SELECT COUNT(*) FROM jobs WHERE status='running' AND lease_expires < ?", (time.time(),)).fetchone()[0]
        out = {r["status"]: {"n": r["n"], "est_s": round(r["est"] or 0, 1)} for r in rows}
        out["_stuck"] = stuck
        return out

    def events(self, jid=None, limit=200):
        with self._tx() as c:
            q = "SELECT * FROM events" + (" WHERE job=?" if jid else "") + " ORDER BY n DESC LIMIT ?"
            return [dict(r) for r in c.execute(q, (jid, limit) if jid else (limit,)).fetchall()]

    def artifact(self, jid):
        with self._tx() as c:
            r = c.execute("SELECT * FROM artifacts WHERE key=?", (jid,)).fetchone()
            return None if r is None else {**dict(r), "meta": json.loads(r["meta"]) if r["meta"] else None}
