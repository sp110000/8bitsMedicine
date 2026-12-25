"""Control de calidad: reglas con caras simuladas, elección de toma y cuadernos que compilan. Sin pesos ni red."""
import base64, json, re
import numpy as np
import pytest
from studio import novela as v
from studio.generation import control as c, kaggle_lanzar

U = np.eye(4); cara = lambda vec, alto=40: (0., 0., 30., float(alto), np.asarray(vec, float) / np.linalg.norm(vec)); IM = np.zeros((100, 160, 3), np.uint8)


@pytest.mark.parametrize("vistas, maximo, aviso", [([cara(U[0])], None, None), ([], None, "no se ve"), ([cara(U[2])], None, "no se parece"), ([cara([1, .95, 0, 0])], None, "se confunde"),
    ([cara(U[0]), cara(U[3])], None, "2 caras"), ([cara(U[0]), cara(U[3])], 2, None), ([cara(U[0]), cara(U[3], 3)], None, None)])
def test_avisos(monkeypatch, vistas, maximo, aviso):
    pytest.importorskip("cv2"); monkeypatch.setattr(c, "caras", lambda im: vistas); r = c.evaluar(IM, {"ana": U[0]}, [U[1]], maximo)
    assert (not r["avisos"] and r["nota"] == 1) if aviso is None else (len(r["avisos"]) == 1 and aviso in r["avisos"][0] and r["nota"] < 1)


def test_cada_cara_se_asigna_a_un_solo_personaje():
    r = c._reparto([cara([1, .8, 0, 0]), cara([1, .1, 0, 0])], {"ana": U[0], "eva": U[1]}); assert r["eva"][1] == 0 and r["ana"][1] == 1


def test_elige_la_mejor_toma_y_no_confunde_las_copias_del_retrato(tmp_path, monkeypatch):
    from PIL import Image
    (tmp_path / "claves").mkdir(); vistos = []
    for n, g in (("p1_11", 10), ("p1_12", 200), ("ref_ana", 50), ("ref_ana-0123456789", 50), ("ref_sala_x", 5)): Image.new("RGB", (32, 18), (g,) * 3).save(tmp_path / "claves" / f"{n}.png")
    monkeypatch.setattr(c, "retrato", lambda im: U[0]); monkeypatch.setattr(c, "evaluar", lambda im, refs, otros, m: vistos.append((list(refs), otros)) or {"nota": float(im.mean()) / 255, "avisos": []})
    p = {"id": "p1", "habla": "ana", "tipo": "dialogo", "en_cuadro": ["ana"]}; q = v._calificar(tmp_path, {"personajes": {"ana": {}}}, [p])
    assert v._mejor_toma(tmp_path, p, q) == "p1_12" and vistos == [(["ana"], [])] * 2 and v._mejor_toma(tmp_path, p, {}) == "p1_11"


@pytest.mark.parametrize("etapa", ["claves", "video", "actua"])
def test_cuadernos_compilan(tmp_path, etapa):
    f = tmp_path / "e.json"; f.write_text(json.dumps({"planos": [{"id": "p1", "accion": 'dice "hola"\n'}]})); s = kaggle_lanzar.codigo(etapa, f); compile(s, etapa, "exec"); assert "__YO__" not in s
    if etapa != "claves": compile(base64.b64decode(re.search(r'b64decode\("([^"]{99,})"\)', s).group(1)).decode(), "trabajador", "exec")
