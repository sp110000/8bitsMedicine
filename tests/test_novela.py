"""Motor de novelas: planificación, biblioteca privada, etapas con Kaggle simulado y montaje. Sin red ni GPU."""
import json, time
from pathlib import Path
import numpy as np
import pytest
from studio import novela as v, ops
from studio.interpretacion import palabras

N = json.loads((Path(__file__).parents[1] / "projects/novelas/la_silla_vacia.json").read_text(encoding="utf-8"))
copia = lambda: json.loads(json.dumps(N))


@pytest.fixture(autouse=True)
def privado(tmp_path, monkeypatch):
    monkeypatch.setenv("BYSP_PRIVATE", str(tmp_path)); monkeypatch.setenv("HOME", str(tmp_path)); [monkeypatch.delenv(k, raising=False) for k in ("KAGGLE_USERNAME", "KAGGLE_KEY")]


def test_planifica_dialogo_completo_y_sin_cruzar_el_eje():
    ps = v.planificar(N); dichos = " ".join(p["dialogo"] for p in ps if p["dialogo"])
    assert dichos == " ".join(x[3] for e in N["escenas"] for x in v.lineas(N, e) if x[0] == "dialogo")
    assert ps == v.planificar(N) and len({p["id"] for p in ps}) == len(ps) and all(2 <= p["seg"] <= v.MAX_SEG for p in ps)
    for a in ("Amparo", "Rebeca"): assert len({"left side" in p["clave"] for p in ps if p["habla"] and f"close-up of {a}" in p["clave"].replace("Close-up", "close-up")}) == 1
    assert {p["tipo"] for p in ps} >= {"general", "dialogo", "reaccion", "detalle"} and ps[0]["tipo"] == "general" and sum(p["tipo"] == "general" for p in ps) == 1


def test_replica_larga_cabe_en_tomas():
    t = "Durante veinte años limpié oficinas de madrugada, crucé la ciudad con lluvia, vendí mis pendientes y nunca te dije nada, porque eras mi hijo y quería verte feliz en esta mesa."
    x = v._trozos(t); assert " ".join(x) == t and all(v._segundos(p) <= v.MAX_SEG for p in x)
    assert " ".join(v._trozos("palabra " * 50)).split() == ["palabra"] * 50


@pytest.mark.parametrize("cambio, dice", [(lambda n: n["escenas"][0].update(texto="PEPE: Hola."), "no está en el reparto"), (lambda n: n["escenas"][0].update(texto="REBECA (furiosa): Hola."), "emoción desconocida"),
    (lambda n: n["escenas"][0].update(lugar="luna"), "no existe"), (lambda n: n["personajes"]["tomas"].update(voz="edge:es-CO-GonzaloNeural"), "no sirve"), (lambda n: n.update(codigo="import os"), "no válida"),
    (lambda n: n["escenas"][0].update(presentes=["amparo"]), "no está entre los presentes")])
def test_rechaza_con_explicacion(cambio, dice):
    n = copia(); cambio(n)
    with pytest.raises(ValueError, match=dice): v.guardar(n)
    assert v.listar() == []


def test_anadir_una_frase_no_rehace_lo_demas():
    s = v.guardar(copia()); d = v.carpeta(s["id"]); (d / "claves").mkdir(); p = next(x for x in s["planos"] if x["tipo"] == "detalle")
    for t in (11, 12): (d / "claves" / f"{p['id']}_{t}.png").write_bytes(b"x")
    v.elegir(s["id"], p["id"], p["id"] + "_12")
    n = copia(); n["id"] = s["id"]; n["escenas"][1]["texto"] += "\nREBECA (triste): Perdón."; r = v.guardar(n)
    assert r["planos_total"] == s["planos_total"] + 1 and next(x for x in r["planos"] if x["id"] == p["id"])["toma"].endswith("_12")
    for malo in ("../../x", p["id"] + "_13"):
        with pytest.raises(ValueError): v.elegir(s["id"], p["id"], malo)
    with pytest.raises(ValueError): v.imagen(s["id"], "../novela")
    with pytest.raises(ValueError): v.abrir("../..")


def test_lee_respuesta_de_una_ia():
    assert v.leer("Aquí tienes {tu} novela:\n```json\n" + json.dumps(N) + "\n```\n¡Suerte!") == N
    with pytest.raises(ValueError): v.leer("no hay nada {}")


def test_kaggle_por_tandas(monkeypatch):
    from PIL import Image
    from studio.generation import kaggle_api as k
    s = v.guardar(copia()); i = s["id"]; lanzados = []; listo = {"status": "running"}
    monkeypatch.setattr(k, "lanzar", lambda *a, **q: lanzados.append(a)); monkeypatch.setattr(k, "estado", lambda *a: listo)
    with pytest.raises(ValueError, match="usuario de Kaggle"): v.producir(i, "claves")
    v.producir(i, "claves", "alguien"); u, nombre, codigo, fuentes = lanzados[0]; assert nombre.endswith("claves-1") and fuentes == [] and "__ESCENA__" not in codigo; compile(codigo, "c", "exec")
    with pytest.raises(ValueError, match="en marcha"): v.producir(i, "claves")

    def salida(u, c, destino):
        destino.mkdir(parents=True, exist_ok=True); fs = [destino / f"{p['id']}_{t}.png" for p in s["planos"][:-1] for t in (11, 12)]
        for f in fs: Image.new("RGB", (64, 36), (90, 20, 20)).save(f)
        return fs, ""
    monkeypatch.setattr(k, "salida", salida); assert v.refrescar(i)["trabajos"]["claves"]["estado"] == "en curso"; listo["status"] = "error"
    e = v.refrescar(i); assert e["hechos"]["claves"][0] == len(s["planos"]) - 1 and e["trabajos"]["claves"]["estado"] == "error" and e["planos"][0]["toma"].endswith("_11")
    v.producir(i, "claves"); assert lanzados[1][1].endswith("claves-2") and lanzados[1][3] == [f"alguien/{nombre}"] and '"tomas": [21, 22]' in lanzados[1][2]   # solo falta uno, con los mismos retratos
    with pytest.raises(ValueError, match="voces"): v.producir(i, "video")


def test_actuacion_repartida_entre_dos_motores(monkeypatch):
    from studio.audio import write_wav
    from studio.generation import kaggle_api as k
    s = v.guardar(copia()); i = s["id"]; d = v.carpeta(i); lanz = []; est = {}; [(d / x).mkdir() for x in ("claves", "voces")]; ps = v._leer(d / "planos.json")
    for p in ps:
        p["toma"] = p["id"] + "_11"; (d / "claves" / f"{p['toma']}.png").write_bytes(b"x")
        if p["habla"]: write_wav(d / "voces" / f"{p['id']}.wav", np.zeros(24000, np.float32)); v._escribir(d / "voces" / f"{p['id']}.json", {"duration": 1.0, "visemes": [], "words": []})
    v._escribir(d / "planos.json", ps); monkeypatch.setattr(k, "lanzar", lambda *a, **q: lanz.append(a)); monkeypatch.setattr(k, "estado", lambda u, c: {"status": est.get(c, "running")})
    v.producir(i, "video", "alguien"); a, b = lanz; assert not a[1].endswith("accion") and b[1].endswith("accion"); [compile(x[2], "c", "exec") for x in lanz]
    ga, gb = (json.loads((d / f"kaggle_{x}.json").read_text(encoding="utf-8"))["planos"] for x in ("video", "accion"))
    assert sorted(p["id"] for p in ga + gb) == sorted(p["id"] for p in ps) and all(p["cuadros"] == 121 for p in ga) and sum("voz_b64" in p for p in ga) == s["hechos"]["voces"][1] and not any("voz_b64" in p for p in gb)

    def salida(u, c, destino):
        destino.mkdir(parents=True, exist_ok=True); fs = [destino / f"{p['id']}.mp4" for p in (gb if c.endswith("accion") else ga)]; [f.write_bytes(b"v") for f in fs]; return fs, ""
    monkeypatch.setattr(k, "salida", salida); est[a[1]] = "complete"; e = v.refrescar(i)
    assert e["hechos"]["video"][0] == len(ga) and e["trabajos"]["video"]["estado"] == "en curso" and "accion" not in e["trabajos"]
    with pytest.raises(ValueError, match="en marcha"): v.producir(i, "video")
    est[b[1]] = "complete"; e = v.refrescar(i); assert e["hechos"]["video"] == [len(ps)] * 2 and e["trabajos"]["video"]["estado"] == "hecho"


def test_montaje_incompleto_es_valido_y_el_corto_no_pasa_de_un_minuto():
    s = v.guardar(copia()); p = v.montar(s["id"]); assert len(p["shots"]) == s["planos_total"] and all(x["m"] == -1 for x in p["shots"])
    assert [x["track"] for x in p["items"]] == ["music", "music", "title", "title"] and abs(sum(x["duration"] for x in p["shots"]) - s["segundos"]) < .1
    c = v.montar(s["id"], True); assert c["settings"]["aspect"] == "v" and sum(x["duration"] for x in c["shots"]) <= 55


@pytest.mark.parametrize("animo", sorted(v._ACORDES))
def test_musica(animo):
    a = v.musica(animo, 5.5); assert len(a) == int(5.5 * v.SR) and np.isfinite(a).all() and .5 < np.abs(a).max() <= .61 and abs(a[0]) < 1e-3 and abs(a[-1]) < 1e-3


def test_palabras_con_tiempos():
    f = [["o", 0, .1], [" ", .1, .15], ["s", .15, .3], ["i", .3, .4], [".", .4, .4], ["n", .8, .9], ["o", .9, 1]]
    assert palabras("O sí. No.", f) == [["O", 0, .1], ["sí.", .15, .4], ["No.", .8, 1]] and palabras("O 25 no sí.", f) is None


def test_operaciones_para_agentes():
    assert "escenas" in ops.call("novel_guide")["guide"]; s = ops.call("novel_save", {"novel": copia()}); assert ops.call("novel_list")["novels"][0]["id"] == s["id"]
    assert ops.call("novel_get", {"novel_id": s["id"]})["novela"]["titulo"] == N["titulo"]
    with pytest.raises(ops.OpError, match="Etapas"): ops.call("novel_produce", {"novel_id": s["id"], "stage": "borrar"})
