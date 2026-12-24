"""Descarga de recursos CC0 de Poly Haven (texturas PBR, HDRI y modelos .blend) con caché local.
Licencia CC0: https://polyhaven.com/license . Se registra cada recurso usado en assets_used.json."""
from __future__ import annotations
import json, os, subprocess
from pathlib import Path

CACHE = Path(os.environ.get("GENESIS_ASSETS", "/opt/genesis_assets/polyhaven"))
CACHE.mkdir(parents=True, exist_ok=True)
API = "https://api.polyhaven.com"


def _get(url, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() or dest.stat().st_size == 0:
        subprocess.run(["curl", "-sfL", "--retry", "3", "-o", str(dest), url], check=True)
    return dest


def _files(asset):
    out = subprocess.check_output(["curl", "-sfL", f"{API}/files/{asset}"])
    return json.loads(out)


def _log(asset, kind):
    p = CACHE / "assets_used.json"
    d = json.loads(p.read_text()) if p.exists() else {}
    d[asset] = {"type": kind, "source": f"https://polyhaven.com/a/{asset}", "license": "CC0"}
    p.write_text(json.dumps(d, indent=1))


def texture(asset, res="2k", maps=("Diffuse", "Rough", "nor_gl", "Displacement", "AO")):
    f = _files(asset); out = {}
    for m in maps:
        if m in f and res in f[m]:
            e = f[m][res].get("jpg") or f[m][res].get("png") or f[m][res].get("exr")
            out[m] = str(_get(e["url"], CACHE / "tex" / asset / Path(e["url"]).name))
    _log(asset, "texture"); return out


def hdri(asset, res="2k"):
    f = _files(asset); e = f["hdri"][res]["hdr"]
    _log(asset, "hdri"); return str(_get(e["url"], CACHE / "hdri" / Path(e["url"]).name))


def model(asset, res="2k"):
    f = _files(asset); b = f["blend"][res]["blend"]
    root = CACHE / "models" / asset
    path = _get(b["url"], root / Path(b["url"]).name)
    for rel, inc in b.get("include", {}).items():
        _get(inc["url"], root / rel)
    _log(asset, "model"); return str(path)
