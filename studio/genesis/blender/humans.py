"""Generación de humanos GÉNESIS con MPFB2 (MakeHuman, GPL; activos de sistema y packs CC0).

Se ejecuta dentro de Blender. Cada persona es determinista a partir de una semilla:
fenotipo (sexo, edad, músculo, peso, altura, mezcla de ascendencias), piel, pelo, cejas y pestañas.
"""
from __future__ import annotations
import random
import bpy
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService

HAIR_F = ["long01", "braid01", "ponytail01", "elvs_unkempt_french_braid", "culturalibre_hair_01", "culturalibre_hair_02",
          "o4saken_long01", "bob02", "afro01", "faydaen_hair_1", "rehmanpolanski_hair_bun_brown"]
HAIR_M = ["short02", "short04", "cortu_short_messy_hair", "afro01", "short01", "culturalibre_hair_05", "culturalibre_hair_06",
          "sonntag78_junglebook_hair"]
SKINS = {  # (ascendencia, sexo) -> pieles con textura, por edad
    ("african", 0): ["young_african_male", "middleage_african_male"], ("african", 1): ["young_african_female", "middleage_african_female"],
    ("asian", 0): ["young_asian_male", "middleage_asian_male"], ("asian", 1): ["young_asian_female", "middleage_asian_female"],
    ("caucasian", 0): ["young_caucasian_male", "young_caucasian_male2", "middleage_caucasian_male"],
    ("caucasian", 1): ["young_caucasian_female", "young_caucasian_female2", "middleage_caucasian_female",
                       "onlytheghosts_young_eurasian_female", "toigo_light_skin_female_freckles"],
}


def make_person(seed: int, name: str, female: bool | None = None, detail: int = 1, hair: str | None = None, skin: str | None = None,
                eyebrows=True, age=None, rigged=False, eyes_closed=0.0, face_vars=6, clothes=None):
    rng = random.Random(seed)
    female = rng.random() < 0.5 if female is None else female
    w = [rng.random() ** 1.5 for _ in range(3)]; s = sum(w)
    race = {"african": w[0] / s, "asian": w[1] / s, "caucasian": w[2] / s}
    dom = max(race, key=race.get)
    info = HumanService._create_default_human_info_dict()
    info["phenotype"] = TargetService.get_default_macro_info_dict()
    info["phenotype"].update(gender=0.0 if female else 1.0, age=age if age is not None else rng.uniform(0.42, 0.62),
                             muscle=rng.uniform(0.35, 0.75), weight=rng.uniform(0.3, 0.65),
                             height=rng.uniform(0.3, 0.75), proportions=rng.uniform(0.4, 0.8), race=race)
    sk = skin or rng.choice(SKINS[(dom, int(female))])
    info["skin_mhmat"] = f"{sk}/{sk}.mhmat"
    info["skin_material_type"] = "ENHANCED_SSS"
    info["eyes"] = "high-poly/high-poly.mhclo"
    info["eyes_material_type"] = "PROCEDURAL_EYES"
    info["eyelashes"] = "eyelashes01/eyelashes01.mhclo"
    if eyebrows:
        eb = f"eyebrow00{rng.randint(1, 9)}"; info["eyebrows"] = f"{eb}/{eb}.mhclo"
    h = hair or rng.choice(HAIR_F if female else HAIR_M)
    info["hair"] = f"{h}/{h}.mhclo"
    info["teeth"] = "teeth_base/teeth_base.mhclo"
    info["alternative_materials"] = {}
    if rigged:
        info["rig"] = "game_engine"
    import os, glob
    from bl_ext.user_default.mpfb.services.locationservice import LocationService as LS
    tdir = LS.get_mpfb_data("targets"); pool = []
    for part in ("nose", "mouth", "chin", "cheek", "eyes", "head", "ears", "eyebrows", "forehead", "neck"):
        pool += sorted(glob.glob(os.path.join(tdir, part, "*.target.gz")))
    tg = [{"target": os.path.basename(f)[:-10], "value": rng.uniform(0.25, 0.7)} for f in rng.sample(pool, min(face_vars, len(pool)))]
    if eyes_closed > 0:
        tg += [{"target": f"eye-{sd}-closure", "value": eyes_closed} for sd in ("left", "right")]
    info["targets"] = tg
    if clothes:
        info["clothes"] = [f"{c}/{c}.mhclo" if "/" not in c else c for c in clothes]
    settings = HumanService.get_default_deserialization_settings()
    settings.update(subdiv_levels=detail, load_clothes=bool(clothes))
    base = HumanService.deserialize_from_dict(info, settings)
    base.name = name
    arm = base.parent if rigged else None
    return (base, info, arm) if rigged else (base, info)


def rig(base):
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    return HumanService.add_builtin_rig(base, "game_engine")


def pose(arm, bones: dict):
    """bones: {nombre: (x, y, z) en grados, rotación local XYZ}."""
    import math
    for name, (x, y, z) in bones.items():
        pb = arm.pose.bones.get(name)
        if pb is None:
            continue
        pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
    bpy.context.view_layer.update()


SLEEP_SIDE = {  # dormido de lado, piernas recogidas, brazo bajo la cabeza
    "thigh_l": (-45, 0, 0), "calf_l": (70, 0, 0), "thigh_r": (-30, 0, 5), "calf_r": (55, 0, 0),
    "upperarm_l": (0, 0, 0), "lowerarm_l": (0, 0, 0), "upperarm_r": (0, 0, 0), "lowerarm_r": (0, 0, 0),
    "spine_02": (12, 0, 0), "neck_01": (12, 0, 0),
}


def ik_arm(arm, side, target, pole=None, chain=2):
    """IK de brazo: coloca la muñeca ('hand_<side>') en `target` (coordenadas mundo)."""
    e = bpy.data.objects.new(f"IK_{arm.name}_{side}", None); bpy.context.scene.collection.objects.link(e); e.location = target
    c = arm.pose.bones[f"lowerarm_{side}"].constraints.new("IK"); c.target = e; c.chain_count = chain
    if pole is not None:
        p = bpy.data.objects.new(f"POLE_{arm.name}_{side}", None); bpy.context.scene.collection.objects.link(p); p.location = pole
        c.pole_target = p; c.pole_angle = 0.0
    bpy.context.view_layer.update()
    return e


def aim_hand(arm, side, point_to, palm_up_to=None, palm_axis="TRACK_Z"):
    """Orienta la mano: dedos hacia `point_to`; con `palm_up_to`, gira la palma hacia ese punto (Locked Track)."""
    def empty(n, loc):
        e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); e.location = loc; return e
    pb = arm.pose.bones[f"hand_{side}"]
    d = pb.constraints.new("DAMPED_TRACK"); d.target = empty(f"AIM_{side}", point_to); d.track_axis = "TRACK_Y"
    if palm_up_to is not None:
        l = pb.constraints.new("LOCKED_TRACK"); l.target = empty(f"PALM_{side}", palm_up_to); l.lock_axis = "LOCK_Y"; l.track_axis = palm_axis
    bpy.context.view_layer.update()
