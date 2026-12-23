"""Run in Blender on the finished V6 project."""

import bpy as b
import itertools, math

s = b.context.scene
assert (s.render.resolution_x, s.render.resolution_y, s.frame_end) == (1080, 1920, 744)
assert len(s.timeline_markers) == 16
assert all(x.packed_file for x in itertools.chain(b.data.images, b.data.sounds))
for actor in ("Ines", "Leo"):
    face = b.data.objects[actor + " Face"]
    assert len(face.data.vertices) == 1044
    assert len(face.data.shape_keys.key_blocks) == 9
    assert len(b.data.objects[actor].data.bones) == 53
    assert all(
        b.data.objects.get(actor + " " + label)
        for label in ("Overcoat", "Hair", "Hairline", "Neck", "Sleeve fold")
    )
phone = b.data.objects["Phone"]
leo = b.data.objects["Leo"]
for k in (324, 346, 385, 422, 470):
    s.frame_set(k)
    for digit in range(1, 6):
        tip = leo.pose.bones[f"r-finger-{digit}-4"]
        local = phone.matrix_world.inverted() @ leo.matrix_world @ tip.tail
        delta = (local - b.data.objects[f"Grip {digit}"].location).length
        assert math.isfinite(delta) and delta < 0.015, (k, digit, delta)
    print(k, s.camera.name)
print("SCENE OK")
