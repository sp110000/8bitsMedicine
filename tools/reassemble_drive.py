"""Reensambla en Google Drive (Colab, Drive montado) archivos subidos en partes por el conector de Drive.

Lee  Mi unidad/8bitsMedicine/demos_v81/partes/manifiesto_partes.json, comprueba el SHA-256 de cada parte,
las concatena, comprueba el SHA-256 del archivo final, lo escribe en Mi unidad/8bitsMedicine/demos_v81/ y,
con la API de Drive autorizada, obtiene su ID auténtico, verifica tamaño y SHA-256 en el servidor y da el enlace.
No re-renderiza nada. Uso (Colab):  python tools/reassemble_drive.py [--borrar-partes]
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
BASE = next((p for p in (Path("/content/drive/MyDrive/BySPStudios/demos_v81"), Path("/content/drive/MyDrive/8bitsMedicine/demos_v81"))
             if p.exists()), Path("/content/drive/MyDrive/8bitsMedicine/demos_v81"))   # carpeta histórica como respaldo


def sha(p, buf=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(buf):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default=str(BASE))
    ap.add_argument("--borrar-partes", action="store_true", help="enviar las partes a la papelera tras verificar")
    a = ap.parse_args(); base = Path(a.base); partes = base / "partes"
    man = json.loads((partes / "manifiesto_partes.json").read_text(encoding="utf-8"))
    from studio import storage
    ok_all = True
    for name, c in man["clips"].items():
        bad = [p["nombre"] for p in c["partes"] if not (partes / p["nombre"]).exists() or sha(partes / p["nombre"]) != p["sha256"]]
        if bad:
            print(f"✘ {name}: partes ausentes o alteradas: {bad}"); ok_all = False; continue
        dst = base / name; tmp = base / (name + ".tmp")
        with open(tmp, "wb") as out:
            for p in c["partes"]:
                out.write((partes / p["nombre"]).read_bytes())
        h = sha(tmp)
        if h != c["sha256"] or tmp.stat().st_size != c["bytes"]:
            print(f"✘ {name}: SHA-256 final distinto"); tmp.unlink(); ok_all = False; continue
        tmp.replace(dst)
        fid = storage.drive_id(dst, timeout=300)
        v = storage.verify_remote(fid, c["sha256"], c["bytes"]) if fid else {"ok": False, "reason": "sin_id_todavia"}
        lk = storage.links(fid, "drive_api_verified" if v.get("ok") else None)
        print(f"{'✔' if v.get('ok') else '·'} {name}  {c['bytes']} B  sha256 {h[:12]}…  id={fid}  "
              f"privado={not v.get('public', False)}  {lk['view_url'] or v.get('reason')}")
        ok_all &= bool(v.get("ok"))
        if a.borrar_partes and v.get("ok"):
            for p in c["partes"]:
                (partes / p["nombre"]).unlink()
    print("TODOS VERIFICADOS EN DRIVE" if ok_all else "Revisar: alguno no se verificó (vuelve a ejecutar en 1–2 min si es la sincronización)")


if __name__ == "__main__":
    main()
