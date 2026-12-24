"""EP00 v2 · regresión: activos científicos (sin tarjetas provisionales), registros de evidencia por tipo de fuente,
corte del tronco ampliado, C-1 integrada, desmetilación con residuo y sin parpadeo, guía química sólo animal."""
import json
from pathlib import Path

import numpy as np

from studio.cine3d.director import validate
from studio.cine3d.library import ENTITIES, compose
from studio.cine3d.looks import NAMES, INDEX
from studio.cine3d.mechanisms import MECHANISMS, c1_desmetilacion, gradiente_quimico, instancias_fijas
from studio.cine3d.sdf import compile_scene

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "plans" / "ep00" / "ep00_prologo.json").read_text(encoding="utf-8"))
SH = {s["id"]: s for s in PLAN["shots"]}
C1 = dict(pos=[-2, 1.9, 0], dir=[1, 0, 0.2], r=6, fase=1.3, estado="reposo", ventana=[3.6, 7.8], residuo=0.12)


def test_sin_tarjetas_provisionales_y_plan_completo():
    P, rep = validate(json.loads(json.dumps(PLAN)))
    assert rep["complete"] and not [s["id"] for s in P["shots"] if s.get("placeholder")]


def test_registros_segun_tipo_de_fuente():
    reg = {k: SH[k]["evidence"]["register"] for k in ("P05a", "P05b", "P05c", "P06b", "P06c", "P06d", "P07")}
    assert reg == {"P05a": "4", "P05b": "2", "P05c": "1B", "P06b": "3", "P06c": "2", "P06d": "6", "P07": "5"}
    for k in ("P05b", "P06c"):  # modelo animal: especie explícita y rotulado como tal
        assert SH[k]["evidence"]["species"] == "ratón" and "MODELO ANIMAL" in SH[k]["caption"]
    assert "no observado en el embrión humano" in SH["P05b"]["caption"]
    assert MECHANISMS["gradiente_quimico"]["evidence"]["register"] == "2"
    assert SH["P05b"]["scene"] == "raton_tejido" and all(e["params"].get("material") != "pgc_peach"
                                                         for e in PLAN["scenes"]["raton_tejido"]["entities"] if "params" in e)


def test_cgp_ectopicas_no_desaparecen_como_hecho():
    p = SH["P07"]["mechanism"]["params"]; a = instancias_fijas(p, 5.0, {"pgc"})["pgc"]; b = instancias_fijas(p, 10.0, {"pgc"})["pgc"]
    assert len(a) == len(b) == len(p["items"]) and a == b  # aparecen y permanecen: su destino no se muestra
    assert "no está demostrado" in SH["P07"]["caption"] and SH["P07"]["evidence"]["register"] == "5"


def test_desmetilacion_deja_residuo_y_es_estable():
    n0 = len(c1_desmetilacion(C1, 1.0, {"c1", "metil"})["metil"]); n1 = len(c1_desmetilacion(C1, 9.0, {"c1", "metil"})["metil"])
    assert n0 > 30 and 0 < n1 < n0 * 0.25  # «casi toda», no toda
    a = c1_desmetilacion(C1, 8.5, {"c1", "metil"})["metil"]; b = c1_desmetilacion(C1, 9.5, {"c1", "metil"})["metil"]
    assert a == b  # sin parpadeo: la secuencia aleatoria no depende de t
    mid = c1_desmetilacion(C1, 5.0, {"c1", "metil"})["metil"]; first = c1_desmetilacion(C1, 1.0, {"c1", "metil"})["metil"]
    keep = {tuple(np.round(x["pos"], 6)) for x in first}; assert all(tuple(np.round(x["pos"], 6)) in keep for x in mid)


def test_gradiente_mas_denso_hacia_el_destino():
    out = gradiente_quimico({"n_sig": 400}, 0.0, {"sig", "pgc"}); xs = np.array([x["pos"][0] for x in out["sig"]])
    assert (xs > 20).sum() > 3 * (xs < -20).sum()
    a = gradiente_quimico({}, 0.0, {"pgc"})["pgc"]; b = gradiente_quimico({}, 4.0, {"pgc"})["pgc"]
    assert all(q["pos"][0] > p["pos"][0] for p, q in zip(a, b))


def test_corte_ampliado_opt_in():
    base = compile_scene(compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": {"version": "1.2"}}]})[0], {})[0]
    det = compile_scene(compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": {"version": "1.2", "cut_detail": True}}]})[0], {})[0]
    assert det != base and len(det) > len(base)
    A = compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": {"cut_detail": True}}]})[1]
    assert "e.cut_cardinal_vein" in A and "e.cut_dermomyotome" in A


def test_activos_ep00_componen_y_materiales_nuevos_al_final():
    for k in ("disco_embrionario", "zona_origen", "embrion_raton", "placa_cultivo", "nube_incertidumbre"):
        node, A = compose({"entities": [{"id": "x", "type": k}]})[:2]; compile_scene(node, {})
    # Índices estables: los materiales de EP00 siguen en su sitio; lo añadido después (V11, mol_*) va detrás.
    k = INDEX["cromatina"]
    assert NAMES[k - 1] == "c1_membrana_tejido" and INDEX["c1_nucleolo"] == k - 2
    assert k == 43  # los 44 materiales heredados conservan su índice (V11 añade tubulina, kinesina, mol_*… detrás)
    emb_raton = compose({"entities": [{"id": "r", "type": "embrion_raton"}]})[0]
    assert '"heart"' not in json.dumps(emb_raton)  # prominencia cardíaca cubierta por la pared (no corazón expuesto)
    assert PLAN["scenes"]["campo"]["entities"][-1]["params"]["material"] == "c1_membrana_tejido"


def test_lenguaje_documental_naturalista_opt_in():
    from studio.cine3d.renderer import FRAG
    from studio.cine3d.naturalista import NAT_FRAG, post
    from studio.cine3d.looks import LOOKS
    assert LOOKS["naturalista"]["naturalista"] and not LOOKS["atlas_cine"].get("naturalista")
    assert "uAlb" in NAT_FRAG and "uAlb" not in FRAG  # el atlas_cine aprobado no cambia
    raw = np.zeros((40, 30, 4), np.float32); raw[..., :3] = 0.5; raw[..., 3] = 50.0; raw[10:20, 10:20, 3] = 10.0
    img = post(raw, 10.0, LOOKS["naturalista"]); assert img.shape == (40, 30, 3) and img.dtype == np.uint8
    base = compile_scene(compose({"entities": [{"id": "e", "type": "embryo_cs16"}]})[0], {})[0]
    assert "ORGANICO" not in base and "sdRoundCone(l, pd*r*0.4" not in base  # geometría orgánica sólo opt-in
