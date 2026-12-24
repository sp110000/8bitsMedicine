"""Mirror EGL shot framing in the Blender animation timeline."""

import ast, bpy as b, numpy as np, math, os
from mathutils import Vector
from pathlib import Path

scene = b.context.scene
code = ast.parse(Path(__file__).with_name("cut.py").read_text())
shots = next(
    ast.literal_eval(n.value)
    for n in code.body
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "shots"
)
a = np.load("cache5/top.npz")["attr"][:, 5]
master = scene.camera
master.name = "Master"
for ix, (start, actor, *args) in enumerate(shots):
    first = math.ceil(start * 24)
    end = math.ceil(shots[ix + 1][0] * 24) if ix + 1 < len(shots) else 744
    title = [
        "Duo",
        "Leo",
        "Ines",
        "Llave",
        "",
        "Fotografia",
        "",
        "Puerta",
        "",
        "Creditos",
    ][actor]
    marker = scene.timeline_markers.new(f"{ix+1:02} {title}", frame=first + 1)
    if actor > 2:
        marker.camera = master
        continue
    cam = master.copy()
    cam.data = master.data.copy()
    cam.name = marker.name
    scene.collection.objects.link(cam)
    marker.camera = cam
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    cam.data.clip_start = 0.286
    width, angle, z = args
    for k in range(first, end):
        t = k / 24
        theta = angle + 0.035 * math.sin(1.7 * t)
        front = Vector((-math.sin(theta), math.cos(theta), 0))
        center = (
            np.load(f"cache5/{k}.npy")[a == actor, :3].mean(0)
            if actor
            else [0, 0, 1.01]
        )
        dist = 0.355 if actor else 1.5
        cam.location = (
            Vector(center) + Vector((0, 0, z + 0.002 * math.sin(2 * t))) - front * dist
        )
        cam.rotation_euler = front.to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 36 * dist / (width * (1 - 0.038 * (t - start)))
        cam.keyframe_insert("location", frame=k + 1)
        cam.keyframe_insert("rotation_euler", frame=k + 1)
        cam.data.keyframe_insert("lens", frame=k + 1)
scene.frame_set(1)
scene.world = b.data.worlds.new("Night")
scene.world.color = (0.012, 0.021, 0.031)
scene.sync_mode = "AUDIO_SYNC"
for o in b.data.objects:
    if o.type in ("ARMATURE", "CAMERA", "LIGHT"):
        o.hide_set(True)
for screen in b.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_perspective = "CAMERA"
            view.shading.color_type = "TEXTURE"
            view.overlay.show_overlays = False
b.ops.wm.save_as_mainfile(filepath=os.path.abspath("La-Llave-V5.blend"), compress=True)
