"""Grafo de conocimiento biológico de BySP Studios (IDs persistentes `8bm:` conservados por compatibilidad).

Entidades con identificadores persistentes `8bm:<nombre>` reutilizables entre
asignaturas (una estructura creada en Embriología se reutiliza en Anatomía o
Fisiopatología). Referencias cruzadas opcionales a ontologías abiertas
(Uberon CC BY 3.0, Cell Ontology CC BY 4.0, Gene Ontology CC BY 4.0): sólo se
guardan identificadores, marcados `verify: true` hasta comprobarlos; no se
incorpora contenido de esas ontologías.
"""
from __future__ import annotations
import functools
import json
import re
import unicodedata
from pathlib import Path
from ..config import ROOT

KG_DIR = ROOT / "data" / "kg"
ID_RE = re.compile(r"^8bm:[a-z0-9_]+$")
XREF_RE = {"UBERON": re.compile(r"^UBERON:\d{7}$"), "CL": re.compile(r"^CL:\d{7}$"), "GO": re.compile(r"^GO:\d{7}$")}


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", " ", s)


class Graph:
    def __init__(self, entities, relations, predicates):
        self.entities = {e["id"]: e for e in entities}
        self.relations = relations
        self.predicates = set(predicates)

    @classmethod
    @functools.lru_cache(maxsize=1)
    def load(cls, path=None):
        d = Path(path or KG_DIR)
        ent = json.loads((d / "entities.json").read_text(encoding="utf-8"))["entities"]
        rel = json.loads((d / "relations.json").read_text(encoding="utf-8"))
        return cls(ent, rel["relations"], rel["predicates"])

    def get(self, eid):
        return self.entities.get(eid)

    def validate(self):
        probs, seen = [], set()
        for eid, e in self.entities.items():
            if not ID_RE.match(eid):
                probs.append(f"identificador no válido: {eid}")
            for k in ("is_a", "part_of"):
                if e.get(k) and e[k] not in self.entities:
                    probs.append(f"{eid}.{k} → {e[k]} no existe")
            for x in e.get("xrefs", []):
                rx = XREF_RE.get(x["db"])
                if rx and not rx.match(x["id"]):
                    probs.append(f"{eid}: referencia cruzada mal formada {x['id']}")
            for term in e.get("terms", []):
                key = norm(term).strip()
                if (key, e["level"]) in seen:
                    pass
                seen.add((key, e["level"]))
        for r in self.relations:
            if r["p"] not in self.predicates:
                probs.append(f"predicado desconocido: {r['p']}")
            for k in ("s", "o"):
                if r[k] not in self.entities:
                    probs.append(f"relación {r} → {r[k]} no existe")
        return probs

    def neighbors(self, eid, p=None):
        return [r for r in self.relations if (r["s"] == eid or r["o"] == eid) and (p is None or r["p"] == p)]

    def mentions(self, text, candidates=None):
        """Encuentra menciones de entidades en un texto: [(entidad, índice de palabra, término)].
        Prefiere el término más largo (p. ej. «intestino posterior» frente a «intestino»)."""
        words = [norm(w).strip() for w in text.split()]
        found, used = [], set()
        terms = []
        for eid, e in self.entities.items():
            if candidates is not None and eid not in candidates:
                continue
            for t in e.get("terms", []):
                terms.append((len(t.split()), norm(t).split(), eid, t))
        terms.sort(key=lambda x: -x[0])
        for n, tw, eid, t in terms:
            for i in range(len(words) - n + 1):
                if any(j in used for j in range(i, i + n)):
                    continue
                if all(words[i + k].startswith(tw[k]) if k == n - 1 else words[i + k] == tw[k] for k in range(n)):
                    found.append((eid, i, t)); used.update(range(i, i + n))
        return sorted(found, key=lambda x: x[1])
