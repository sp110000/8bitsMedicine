"""EP00 · render por bloques en UN solo proceso de Blender (sin reiniciar por fotograma). Lo ejecuta render_cs16.py
cuando existe BYSP_SECUENCIA=<secuencia_ep00.json>. Variables:
  BYSP_PLANOS  "T00,P01,P02,P06a" (por defecto, todos los de la secuencia)
  BYSP_RANGO   "0-47" fotogramas locales de cada plano (opcional: prueba temporal)
Salida: <out>/<plano>/<k:05d>.png (máster limpio) + <k:05d>.json (anclas proyectadas, rótulos activos).
Reanudable: se salta todo PNG ya existente (p. ej. en Google Drive). Semilla fija → ruido estable entre fotogramas.
"""
import json, os, time
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view as w2c

SQ = json.load(open(os.environ["BYSP_SECUENCIA"])); OUT = out
sel = os.environ.get("BYSP_PLANOS"); planos = sel.split(",") if sel else list(SQ["planos"])
rg = os.environ.get("BYSP_RANGO"); rg = tuple(map(int, rg.split("-"))) if rg else None
sc_.cycles.seed = 0; sc_.cycles.use_animated_seed = False; sc_.render.use_persistent_data = True
sc_.render.resolution_x = int(SQ["res"][0] * sc); sc_.render.resolution_y = int(SQ["res"][1] * sc)
C.data.dof.aperture_fstop = 4.0
# Latido: shape key que desplaza la prominencia cardiaca según la normal (onda beat_wave del motor, 150 lpm del plan).
H = Y2Z(SQ["anclas"]["heart"]["nih"]); R = 4.0; AMP = SQ["prominence_beat"] * 10.0  # unidades; pendiente de validación
ob.shape_key_add(name="base"); kb = ob.shape_key_add(name="latido"); me = ob.data
for v, k in zip(me.vertices, kb.data):
    w = max(0.0, 1.0 - (v.co - H).length / R)
    k.co = v.co + v.normal * AMP * w * w * (3 - 2 * w)
L = {o.name: o for o in sc_.objects if o.type == "LIGHT"}; E0 = {n: o.data.energy for n, o in L.items()}
bg = sc_.world.node_tree.nodes["Background"]; B0 = bg.inputs[1].default_value
# Encuadre para la malla NIH (más extensa en +x que la del motor): desplazamiento del blanco y factor de distancia.
ENC = SQ.get("encuadre", {}); ENC_D = Y2Z(ENC.get("desplaza", [0, 0, 0])); ENC_K = float(ENC.get("dist", 1.0))
ANC = {k: Y2Z(v["nih"]) for k, v in SQ["anclas"].items()}
def luces(eye, tgt):
    fw = (tgt - eye).normalized(); rt = fw.cross(Vector((0, 0, 1))).normalized(); upv = rt.cross(fw)
    pos = {"clave": tgt - fw * 60 - rt * 45 + upv * 50, "relleno": tgt - fw * 50 + rt * 55 - upv * 10, "contra": tgt + fw * 45 + upv * 30 + rt * 20}
    for n, p in pos.items():
        L[n].location = p; L[n].rotation_quaternion = (tgt - p).to_track_quat("-Z", "Y")
mult = {"clave": "key_i", "relleno": "fill_i", "contra": "rim_i"}
t_all = time.time(); n_ok = 0
for pid in planos:
    P = SQ["planos"][pid]; os.makedirs(f"{OUT}/{pid}", exist_ok=True); fr = P["fotogramas"]
    t0_ = Y2Z(fr[0]["target"]) + ENC_D; luces(t0_ + (Y2Z(fr[0]["eye"]) - Y2Z(fr[0]["target"])) * ENC_K, t0_)  # luz fija al encuadre inicial del plano
    for k, F in enumerate(fr):
        if rg and not (rg[0] <= k <= rg[1]): continue
        png = f"{OUT}/{pid}/{k:05d}.png"
        if os.path.exists(png) and os.path.exists(png[:-4] + ".json"): continue
        tgt = Y2Z(F["target"]) + ENC_D; eye = tgt + (Y2Z(F["eye"]) - Y2Z(F["target"])) * ENC_K; C.location = eye
        q = (tgt - eye).to_track_quat("-Z", "Y"); C.rotation_quaternion = q @ Matrix.Rotation(math.radians(F["roll"]), 4, "Z").to_quaternion()
        C.data.angle_y = math.radians(F["fov"]); C.data.dof.focus_distance = (tgt - eye).length
        for n, m in mult.items(): L[n].data.energy = E0[n] * F["luz"][m]
        bg.inputs[1].default_value = B0 * F["luz"]["ambient"]; kb.value = F["latido"]
        bpy.context.view_layer.update(); t1 = time.time()
        sc_.render.filepath = png + ".tmp.png"; bpy.ops.render.render(write_still=True); os.replace(png + ".tmp.png", png)
        J = {"rotulos": F["rotulos"]}
        rt = (tgt - eye).normalized().cross(Vector((0, 0, 1))).normalized()  # 1 mm en el plano del blanco (calibración NIH)
        a_, b_ = w2c(sc_, C, tgt), w2c(sc_, C, tgt + rt / SQ["mm_per_unit"]); J["px_por_mm_x"] = abs(b_.x - a_.x)
        for a, p in ANC.items():
            c = w2c(sc_, C, p); J[a] = [c.x, 1 - c.y, c.z]
        json.dump(J, open(png[:-4] + ".json", "w")); n_ok += 1
        print(f"FOTOGRAMA {pid} {k} {time.time() - t1:.1f}s", flush=True)
print(f"SECUENCIA_OK {n_ok} fotogramas en {time.time() - t_all:.0f}s", flush=True)
