"""Fase A.5 · genera el plan de comparación C-1 v1.1 (A.4) frente a C-1 v2 en las cuatro modalidades.
Misma geometría de escena (bloque de tejido + una C-1), mismas cámaras; sólo cambia la variante de célula y el modo.
Uso: python scripts/fase_a5_plan_c1.py OUT.json [look]"""
import json, sys
look = sys.argv[2] if len(sys.argv) > 2 else "neutro"
TR = {"pgc_peach": 0.7, "pgc_peach_nucleus": 0.55}
def sc(kind, render=None, mat=None):
    cp = {"group": "c1", "kind": kind, "max": 1}
    if mat: cp["material"] = mat
    d = {"entities": [{"id": "b", "type": "tissue_block"}, {"id": "c", "type": "cell_population", "params": cp}], "detail": 0.3}
    if render: d["render"] = render
    return d
V2R = {"layers": 3, "trans": TR, "band": 0.14, "envelope": "c1_envoltura", "cut_ao": 0.22, "cut_l": 0.9}
# A2 (superficie): membrana opaca (sin transparencia: el fondo no atraviesa la célula)
scenes = {"A11": sc("pgc_c1"), "B11": sc("pgc_c1", {"layers": 3, "trans": TR}),
          "D11": sc("pgc_c1", {"layers": 3, "trans": TR, "focus": "nucleolus_peach"}),
          "A2": sc("pgc_c1_v2", {"layers": 1, "trans": {"pgc_peach_membrane": 0.0}}, "pgc_peach_membrane"),
          "B2": sc("pgc_c1_v2", V2R),
          "D2": sc("pgc_c1_v2", dict(V2R, focus="c1_nucleolo", ghost=0.18, dim=0.45, lift=0.12))}
CUT = {"normal": [0, 0, 1], "w": 0.89, "sphere": {"center": {"follow": "c1"}, "r": 7.2}}
CAMS = {"frontal": {"target": [-2, 4, 0], "dist": 34, "yaw": 15, "pitch": 12, "fov": 40},
        "nucleo": {"target": [-2, 4, 0], "dist": 17, "yaw": 10, "pitch": 8, "fov": 40},
        "lateral": {"target": [-2, 4, 0], "dist": 34, "yaw": 80, "pitch": 10, "fov": 40},
        "amplia": {"target": [1, 4, 0], "dist": 52, "yaw": 15, "pitch": 12, "fov": 40},
        "alta": {"target": [-2, 4, 0], "dist": 34, "yaw": -40, "pitch": 32, "fov": 40}}
REF = ["Mamsen LS et al. Int J Dev Biol 2012;56:771-778"]
shots = []
def shot(sid, scene, cam, estado="reposo", cut=False, contacto=None, intent=""):
    prm = {"estado": estado, "pos": [-2, 4, 0], "dir": [1, 0, 0.2], "r": 6}
    if contacto is not None: prm["contacto"] = contacto
    s = {"id": sid, "scene": scene, "dur": 1, "camera": CAMS[cam], "look": look, "stills": [0.4],
         "mechanism": {"type": "celula_c1", "params": prm},
         "evidence": {"register": "1A" if estado == "reposo" else "4", "domain": "embrionario", "refs": REF},
         "caption": "Esquemático: C-1 representa un linaje celular", "intent": intent or sid}
    if cut: s["cut"] = CUT if estado == "reposo" else dict(CUT, sphere={"center": {"follow": "c1", "offset": [1, 7.6, 0]}, "r": 13.8})
    shots.append(s)
for cam in ("frontal", "nucleo"):
    for v, (A, B, D, ct) in {"v11": ("A11", "B11", "D11", None), "v2": ("A2", "B2", "D2", 1.0)}.items():
        shot(f"{v}_A_{cam}", A, cam, contacto=ct, intent=f"C-1 {v} · A superficie · {cam}")
        shot(f"{v}_B_{cam}", B, cam, contacto=ct, intent=f"C-1 {v} · B transparencia (convención) · {cam}")
        shot(f"{v}_C_{cam}", B, cam, cut=True, contacto=ct, intent=f"C-1 {v} · C corte · {cam}")
        shot(f"{v}_D_{cam}", D, cam, contacto=ct, intent=f"C-1 {v} · D revelación (nucléolo) · {cam}")
for cam in ("lateral", "alta"):
    shot(f"v2_A_{cam}", "A2", cam, contacto=1.0, intent=f"C-1 v2 · A · {cam}")
    shot(f"v2_B_{cam}", "B2", cam, contacto=1.0, intent=f"C-1 v2 · B · {cam}")
for v, (A, B, ct) in {"v11": ("A11", "B11", None), "v2": ("A2", "B2", 1.0)}.items():
    shot(f"{v}_A_migracion", A, "amplia", "migracion", contacto=ct, intent=f"C-1 {v} · A · migración")
    shot(f"{v}_B_migracion", B, "amplia", "migracion", contacto=ct, intent=f"C-1 {v} · B · migración")
    shot(f"{v}_C_migracion", B, "amplia", "migracion", cut=True, contacto=ct, intent=f"C-1 {v} · C · migración")
plan = {"engine": "cine3d", "title": "Fase A5 C-1 v2", "look": look, "fps": 24, "size": [540, 960], "subtitles": False,
        "evidence_required": True, "scenes": scenes, "shots": shots}
open(sys.argv[1], "w").write(json.dumps(plan, indent=1, ensure_ascii=False)); print(len(shots), "planos")
