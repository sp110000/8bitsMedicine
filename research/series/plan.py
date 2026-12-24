"""Planificador experimental de ficción. Sin acceso al render ni a la cola médica."""
import argparse
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator


def record(**fields):
    return dict(type="object", properties=fields, required=list(fields),
                additionalProperties=False)


def many(item):
    return dict(type="array", items=item, minItems=1)


ID = dict(type="string", pattern="^[a-z0-9_-]{1,64}$")
TEXT = dict(type="string", pattern=r"\S")
ACTOR = record(id=ID, face=ID, voice=ID, origin=dict(enum=["synthetic", "licensed"]),
               clearance=dict(enum=["pending", "reviewed"]))
SHOT = record(id=ID, cast=many(ID), speaker=ID, line=TEXT, action=TEXT,
              camera=TEXT, seconds=dict(type="integer", minimum=3, maximum=8))
SCHEMA = record(version=dict(const="bysp.fiction/1"), series=ID,
                fps=dict(enum=[24, 25, 30]), actors=many(ACTOR),
                episodes=many(record(id=ID, shots=many(SHOT))))


def unique(items):
    result = {}
    for item in items:
        key = item["id"]
        if key in result:
            raise ValueError(f"ID duplicado: {key}")
        result[key] = item
    return result


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def plan(data):
    Draft202012Validator(SCHEMA).validate(data)
    actors = unique(data["actors"])
    if len({a["face"] for a in actors.values()}) != len(actors):
        raise ValueError("Rostro compartido entre identidades")
    jobs, seen = [], set()
    for ep, episode in unique(data["episodes"]).items():
        start = 0
        for sid, shot in unique(episode["shots"]).items():
            cast = shot["cast"]
            if len(set(cast)) != len(cast) or set(cast) - actors.keys() or shot["speaker"] not in cast:
                raise ValueError(f"Reparto inválido en {ep}/{sid}")
            key = (tuple(sorted(cast)), *(shot[k].strip().casefold() for k in ("camera", "action")))
            if key in seen:
                raise ValueError(f"Puesta en escena repetida en {ep}/{sid}")
            seen.add(key)
            people = [actors[name] for name in cast]
            frames = shot["seconds"] * data["fps"]
            job = dict(series=data["series"], episode=ep, shot=shot, actors=people,
                       fps=data["fps"], frames=frames, version=data["version"])
            jobs.append(dict(**job, fingerprint=digest(job), start_frame=start,
                             pending=[a["id"] for a in people if a["clearance"] == "pending"]))
            start += frames
    return dict(mode="planning_only", frames=sum(j["frames"] for j in jobs), jobs=jobs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    print(json.dumps(plan(json.loads(args.manifest.read_text(encoding="utf8"))),
                     ensure_ascii=False, indent=2))
