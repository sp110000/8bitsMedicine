"""Lanza una etapa de generación en un cuaderno privado de Kaggle.   python -m studio.generation.kaggle_lanzar claves|video escena.json --usuario U [--esperar carpeta]"""
import argparse
import base64
import json
from pathlib import Path

from . import kaggle_api as k

AQUI = Path(__file__).parent / "kaggle"


def codigo(etapa, escena):
    e = json.loads(Path(escena).read_text(encoding="utf-8"))
    c = (AQUI / f"{etapa}.py").read_text(encoding="utf-8").replace("__ESCENA__", json.dumps(e, ensure_ascii=False).replace("\\", "\\\\").replace("'''", ""))
    if etapa != "video":
        return c
    # el trabajador de cada GPU es este mismo texto: viaja incrustado porque Kaggle no expone la ruta del script
    c = c.replace("__YO__", base64.b64encode(c.encode()).decode(), 1)
    return c.split("import numpy as np, torch\n")[0].replace("if len(sys.argv) < 2:", "if True:", 1).replace("sys.exit(0)", "")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("etapa", choices=["claves", "video"]); a.add_argument("escena"); a.add_argument("--usuario", required=True); a.add_argument("--esperar")
    z = a.parse_args(); n = "videoscope-" + z.etapa
    r = k.lanzar(z.usuario, n, codigo(z.etapa, z.escena), [f"{z.usuario}/videoscope-claves"] if z.etapa == "video" else []); print("Lanzado:", r["url"])
    if z.esperar:
        print(k.esperar(z.usuario, n, 36000, 60)); print(*k.salida(z.usuario, n, z.esperar)[0], sep="\n")
