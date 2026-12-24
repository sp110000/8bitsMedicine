"""Genera notebooks/EP00_produccion_colab.ipynb (ejecutable desde el navegador de una tableta)."""
import json
from pathlib import Path
c = []
md = lambda s: c.append({"cell_type": "markdown", "metadata": {}, "source": s})
py = lambda s: c.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s})
md("""# BySP Studios · EP00 en español — producción
**Cómo se usa (tableta):** *Entorno de ejecución → Cambiar tipo → GPU*. Después pulsa ▶ en cada celda, en orden.
Si Colab se desconecta, vuelve a ejecutar las celdas 1–2 y la celda en la que estabas: **todo se reanuda** desde Drive.

Antes de la primera vez, sube `BySP_EP00_produccion.zip` a **Mi unidad / BySP_EP00/**.
Atribución: geometría embrionaria NIH 3D 3DPX-016953 (Carnegie Collection), CC BY 4.0. Código y materiales © 2026 Santiago Polo Ballesteros.""")
py("""#@title 1 · Drive, GPU y paquete
GPU_BLENDER = "OPTIX"   #@param ["OPTIX", "CUDA"]
MUESTRAS = 64           #@param [32, 64]
import os, subprocess, json, glob, zipfile
from google.colab import drive; drive.mount('/content/drive')
D = '/content/drive/MyDrive/BySP_EP00'; os.makedirs(D, exist_ok=True)
print(subprocess.run(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],capture_output=True,text=True).stdout or 'SIN GPU: cambia el tipo de entorno')
Z = f'{D}/BySP_EP00_produccion.zip'
partes = sorted(glob.glob(f'{D}/BySP_EP00_produccion.zip.part*'))
if not os.path.exists(Z) and partes:  # paquete subido en partes: se unen y se verifica
    open(Z,'wb').write(b''.join(open(q,'rb').read() for q in partes))
if not os.path.exists(Z):
    from google.colab import files; up = files.upload(); open(Z,'wb').write(up[next(iter(up))])
zipfile.ZipFile(Z).extractall('/content/ep00'); os.chdir('/content/ep00'); print('paquete listo')""")
py("""#@title 2 · Instalación (≈3 min; Blender se guarda en Drive la primera vez)
!apt-get -qq install -y libegl1 libxi6 libxkbcommon0 libsm6 libgl1 ffmpeg >/dev/null
!pip -q install moderngl scikit-image soundfile scipy opencv-python-headless
TB = f'{D}/blender-4.2.3-linux-x64.tar.xz'
if not os.path.exists(TB):
    subprocess.run(['wget','-q','-O',TB,'https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz'],check=True)
!tar xf "$TB" -C /content
B = '/content/blender-4.2.3-linux-x64/blender'
def blender(planos, salida, rango=None, spp=MUESTRAS):
    env = dict(os.environ, BYSP_SECUENCIA='/content/ep00/blender/secuencia_ep00.json', BYSP_PLANOS=planos,
               BYSP_VARIANTE='bysp', BYSP_GPU=GPU_BLENDER, **({'BYSP_RANGO': rango} if rango else {}))
    p = subprocess.Popen([B,'-b','-P','scripts/blender/render_cs16.py','--','/content/ep00/blender','nih_cs16.obj',salida,
                          'CYCLES',str(spp),'1.0','OIDN'], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    n = 0
    for l in p.stdout:
        if l.startswith('FOTOGRAMA'):
            n += 1
            if n % 24 == 1: print(l.strip(), flush=True)
        elif 'SECUENCIA_OK' in l or 'Error' in l: print(l.strip(), flush=True)
    return p.wait()
print(subprocess.run([B,'-v'],capture_output=True,text=True).stdout.splitlines()[0])""")
md("## 3 · Prueba temporal breve (obligatoria antes del definitivo)\nDos segundos de P01 (latido y luz) y de P02 (travelling con rótulo). Mide parpadeo y ruido; revisa los vídeos.")
py("""#@title 3 · Prueba temporal
PT = f'{D}/prueba_temporal_{MUESTRAS}spp'
blender('P01', PT, '192-239'); blender('P02', PT, '0-47')
from IPython.display import Video, display
for pl in ('P01','P02'):
    !python3 scripts/blender/ep00_control_temporal.py "$PT/$pl"
    display(Video(f'{PT}/{pl}/prueba.mp4', embed=True, width=270))""")
py("""#@title 4 · Aprobación de dirección (marca la casilla sólo si la prueba temporal es correcta)
PRUEBA_TEMPORAL_APROBADA = False  #@param {type:"boolean"}
print('aprobada' if PRUEBA_TEMPORAL_APROBADA else 'PENDIENTE: el render definitivo no se iniciará')""")
py("""#@title 5 · Render Blender definitivo (T00, P01, P02, P06a · 768 fotogramas · reanudable)
assert PRUEBA_TEMPORAL_APROBADA, 'Falta aprobar la prueba temporal (celda 4)'
BL = f'{D}/blender_{MUESTRAS}spp'; S = json.load(open('blender/secuencia_ep00.json'))
for pl, v in S['planos'].items():
    blender(pl, BL)
    hechos = len(glob.glob(f'{BL}/{pl}/[0-9]*[0-9].png')); print(pl, hechos, '/', len(v['fotogramas']))""")
py("""#@title 6 · Episodio completo: motor (resto de planos) + Cycles + voz + capas (reanudable)
assert PRUEBA_TEMPORAL_APROBADA
falta = {pl: len(v['fotogramas']) - len(glob.glob(f'{BL}/{pl}/[0-9]*[0-9].png')) for pl, v in S['planos'].items()}
assert not any(falta.values()), f'Faltan fotogramas Blender: {falta} → vuelve a ejecutar la celda 5'
os.environ['BYSP_BLENDER_DIR'] = BL; os.environ['BYSP_SEQ_DIR'] = '/content/seq'
!python3 scripts/ep00_render.py plans/ep00/ep00_produccion.json "$D/EP00_es" --fps 24 --ss 1 2>&1 | grep -v Warning""")
py("""#@title 7 · Resultado
!ls -la "$D/EP00_es/stems"
!cat "$D/EP00_es/stems/episodio.json" | head -30
print('Revisión: Drive / BySP_EP00 / EP00_es / stems / mezcla_revision.mp4')""")
nb = {"cells": c, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
      "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}
p = Path(__file__).resolve().parents[1] / "notebooks/EP00_produccion_colab.ipynb"
p.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8"); print(p)
