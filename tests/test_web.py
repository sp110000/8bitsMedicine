"""La web sin motor usa las mismas voces, emociones y visemas que el motor, y el español se convierte bien en fonemas."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from studio import interpretacion, server, tts

LIB = Path("docs/lib").resolve(); nodo = pytest.mark.skipif(not shutil.which("node"), reason="hace falta Node")


def js(codigo):
    r = subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, timeout=60); assert not r.returncode, r.stderr
    return json.loads(r.stdout)


@nodo
def test_catalogo_igual_al_motor():
    d = js(f'const v=await import("file://{LIB}/voces.js");console.log(JSON.stringify([v.VOICES,v.EMOTIONS]))')
    for k, v in d[0].items():
        m = tts.VOICES[k]; assert (v["voice"], v.get("speed", 1), v.get("fx"), v.get("pause", .28)) == (m["voice"], m.get("speed", 1), m.get("fx"), m.get("pause", .28)), k
    assert {k: tuple(v) for k, v in d[1].items()} == {k: (e["vel"], e["pausa"], e["db"], e["label"]) for k, e in interpretacion.EMOCIONES.items()}


@nodo
def test_visemas_iguales_al_motor():
    f = "aeoiupbmβfsʝkɡɣxɾrlnɲŋtdðʃjwɪʊ .?"; ev = [[c, i * .1, i * .1 + .1] for i, c in enumerate(f)]
    d = js(f'const v=await import("file://{LIB}/voces.js");console.log(JSON.stringify(v.visemes({json.dumps(ev)})))')
    quita = lambda l: [(x["v"], round(x["start"], 2), round(x["end"], 2)) for x in l]
    assert quita(d) == quita(interpretacion.a_visemas(ev))


@nodo
@pytest.mark.parametrize("texto,ipa", [
    ("¿De dónde sacaste esa llave?", "de ðˈonde sakˈaste ˈesa ʝˈaβe?"), ("El perro de San Roque", "el pˈero ðe sˈan rˈoke"), ("la guitarra y el huevo", "la ɣitˈara i el wˈeβo"),
    ("México", "mˈexiko"), ("corazón", "koɾasˈon"), ("La niña", "la nˈiɲa"), ("Tengo 21 años.", "tˈeŋɡo βeɪntjˈun ˈaɲos.")])
def test_fonemas(texto, ipa):
    assert js(f'const f=await import("file://{LIB}/fonemas.js");console.log(JSON.stringify(f.phonemes({json.dumps(texto)})))') == ipa


@nodo
def test_numeros_y_abreviaturas():
    d = js(f'const f=await import("file://{LIB}/fonemas.js");console.log(JSON.stringify(["La Dra. Vega midió 3,5 mm","1.250 € a las 21:30","ADN y ECG","2024"].map(f.normalize)))')
    assert d == ["la doctora vega midió tres coma cinco milímetros", "mil doscientos cincuenta euros a las veintiuno y treinta", "a de ene y e ce ge", "dos mil veinticuatro"]


def test_publicado_completo_y_con_licencias():
    h = Path("docs/index.html").read_text(encoding="utf-8")
    for f in server.EDITOR: assert (Path("docs") / f).is_file(), f
    imp = {(p.parent / x).resolve() for p in LIB.glob("*.js") for x in re.findall(r'(?:from|import\(|new URL\()\s*"(\.[^"]+\.m?js)"', p.read_text(encoding="utf-8"))}
    assert imp and all(str(x.relative_to(Path("docs").resolve())) in server.EDITOR for x in imp)
    assert {x.name for x in Path("docs/vendor").glob("*.LICENSE.txt")} == {"mediabunny.LICENSE.txt", "onnxruntime.LICENSE.txt", "lucide.LICENSE.txt"} and Path("docs/fonts/archivo.LICENSE.txt").is_file()
    csp = re.search(r'Content-Security-Policy" content="([^"]+)', h)[1]; assert "'unsafe-eval'" not in csp and "script-src 'self' 'wasm-unsafe-eval'" in csp
    ids = re.findall(r'\bid="([\w-]+)"', h); assert len(ids) == len(set(ids)); assert set(re.findall(r'\$\("([\w-]+)"\)', Path("docs/estudio.js").read_text(encoding="utf-8"))) <= set(ids)


@nodo
def test_palabras_iguales_en_web_y_motor():
    """Los subtítulos palabra a palabra resaltan lo mismo con la voz del motor y con la del navegador."""
    from studio.interpretacion import palabras
    f = [["o", 0, .1], [" ", .1, .15], ["s", .15, .3], ["i", .3, .4], [",", .4, .42], [" ", .42, .5], ["n", .8, .9], ["o", .9, 1], ["?", 1, 1], ["a", 1.4, 1.5]]
    for t in ("¿O sí, [pausa 0.3] no? ¡Ah!", "Son 25, no sí 3"):
        js = subprocess.run(["node", "--input-type=module", "-e", f"import {{ words }} from 'file://{LIB}/voces.js'; console.log(JSON.stringify(words({json.dumps(t)}, {json.dumps(f)})))"], capture_output=True, text=True, timeout=60)
        assert not js.returncode, js.stderr; assert json.loads(js.stdout) == (palabras(t, f) or [])
