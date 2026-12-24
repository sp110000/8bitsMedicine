"""EP00 · paquete de producción para Google Colab (sin credenciales ni datos de pacientes).

    python3 scripts/ep00_paquete.py <salida.zip>
Incluye código (studio/, scripts/), planes del EP00, voz A ya generada (caché), recursos Blender (geometría NIH 3D
CC BY 4.0 sin modificar, anclas, secuencia) y procedencia/licencias. No incluye modelos de voz ni pesos.
"""
import json, subprocess, sys, zipfile, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
subprocess.run([sys.executable, str(ROOT / "scripts/ep00_produccion.py")], check=True)
subprocess.run([sys.executable, str(ROOT / "scripts/blender/ep00_exportar.py"), str(ROOT / "output/ep00_blender")], check=True,
               stdout=subprocess.DEVNULL)
z = zipfile.ZipFile(sys.argv[1], "w", zipfile.ZIP_DEFLATED); n = 0
tracked = subprocess.run(["git", "ls-files", "studio", "scripts", "plans/ep00", "data/assets3d", "data/curriculum",
                          "data/externos/nih3d_3DPX-016953/PROCEDENCIA.json", "requirements.txt", "docs/v81/LICENCIAS.md"],
                         cwd=ROOT, capture_output=True, text=True).stdout.split()
for f in tracked: z.write(ROOT / f, f); n += 1
for f in sorted((ROOT / "output/voz_a/cache").glob("*.wav")): z.write(f, f"output/voz_a/cache/{f.name}"); n += 1
B = ROOT / "output/ep00_blender"
for f, a in ((B / "nih_cs16.obj", "blender/nih_cs16.obj"), (B / "secuencia_ep00.json", "blender/secuencia_ep00.json"),
             (ROOT / "output/blender_poc/anclas_nih.json", "blender/anclas_nih.json"), (ROOT / "output/blender_poc/camara.json", "blender/camara.json")):
    z.write(f, a); n += 1
z.writestr("LEEME.txt", "BySP Studios · EP00 producción. Código y materiales © 2026 Santiago Polo Ballesteros. "
           "Geometría embrionaria: NIH 3D 3DPX-016953 (Carnegie Collection), CC BY 4.0 — atribución obligatoria.\n")
z.close(); print(n, "archivos", Path(sys.argv[1]).stat().st_size // 1024, "KB", hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()[:16])
