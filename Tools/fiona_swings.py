"""Where her sword moves fast in each clip: the swings (for the voices, the swing sounds and the trails)."""
import bpy, glob, json, os, re, sys
import numpy as np
from mathutils import Vector
import addon_utils
addon_utils.enable("io_scene_psk_psa", default_set=False)
from io_scene_psk_psa.psa.reader import PsaReader
from io_scene_psk_psa.psa.importer import import_psa, PsaImportOptions
OUT = sys.argv[sys.argv.index("--") + 1]
arm = bpy.data.objects["PCF_005_rig"]
bpy.context.view_layer.objects.active = arm
CLIPS = {"react_01": "AS_PC_Fiona_Test_Emo_Cheering_Bel", "react_02": "AS_PC_Fiona_Test_Emo_Dance",
         "skill_01": "AS_PC_Fiona_Battle_ActiveSkill01", "skill_02": "AS_PC_Fiona_Battle_ActiveSkill02",
         "skill_03": "AS_PC_Fiona_Battle_ActiveSkill05", "hurt": "AS_PC_Fiona_Damage_Strong_Front_Begin", "die": "AS_PC_Fiona_Die_Front"}
KEEP_LOCATION = {"root", "pelvis"}
KEEP_ROTATION = re.compile(r"^(root|pelvis|spine_0\d|neck_0\d|head|clavicle_[lr]|(upperarm|lowerarm|hand|thigh|calf|foot|ball)_[lr]"
                           r"|(upperarm|lowerarm|thigh|calf)_twist_0\d_[lr]|(thumb|index|middle|ring|pinky)_0[1-3]_[lr]"
                           r"|(index|middle|ring|pinky)_metacarpal_[lr])$")
# the blade: base and tip in weapon_r's own axes (the sword's root is that bone; its blade runs along the psk's Z)
W = r"D:\vindictus_exports\fiona_weapons\VindictusRoot\Character\Player\Fiona\Weapon\Longsword\SK_Longsword01.psk"
before = set(bpy.data.objects)
bpy.ops.import_scene.psk(filepath=W, should_import_materials=False)
sw = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
co = np.array([v.co[:] for v in sw.data.vertices])
axis = int(np.argmax(np.abs(co).max(0)))
tip = Vector(co[np.argmax(np.abs(co[:, axis]))])
base = Vector(tip * 0.25)
print("BLADE axis", axis, "tip", tuple(round(x, 1) for x in tip))
res = {"tip_local": list(tip), "base_local": list(base), "clips": {}}
for clip, name in CLIPS.items():
    p = glob.glob(r"D:\vindictus_exports\fiona_anims\**\%s.psa" % name, recursive=True)[0]
    r = PsaReader(p); o = PsaImportOptions(); o.sequence_names = list(r.sequences.keys()); import_psa(bpy.context, r, arm, o)
    act = bpy.data.actions[o.sequence_names[0]]
    for fc in list(act.fcurves):
        bone = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
        if not (bone in KEEP_LOCATION if fc.data_path.endswith(".location") else KEEP_ROTATION.match(bone)):
            act.fcurves.remove(fc)
    arm.animation_data_create(); arm.animation_data.action = act
    for b in arm.pose.bones:
        b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0)
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    tips, bases, rel = [], [], []
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        m = arm.matrix_world @ arm.pose.bones["weapon_r"].matrix
        pel = arm.matrix_world @ arm.pose.bones["pelvis"].matrix
        tips.append(list(m @ tip)); bases.append(list(m @ base))
        rel.append(list(pel.inverted() @ (m @ tip)))         # the swing itself, not her dash across the stage
    t = np.array(rel)
    speed = np.r_[0, np.linalg.norm(np.diff(t, axis=0), axis=1) * 60 / 100]       # m/s at 60 fps (cm units)
    sm = np.convolve(speed, np.ones(5) / 5, mode="same")
    peaks = []
    for i in range(8, len(sm) - 2):
        if sm[i] >= 7.0 and sm[i] == sm[max(0, i - 12):i + 13].max():
            if not peaks or i - peaks[-1][0] >= 15:
                peaks.append((i, round(float(sm[i]), 1)))
    res["clips"][clip] = {"frames": len(tips), "fps": 60, "tip": tips, "base": bases,
                          "swings": [{"time": round(i / 60, 3), "speed": s} for i, s in peaks]}
    print("SWINGS", clip, len(tips) / 60, [(round(i / 60, 2), s) for i, s in peaks])
json.dump(res, open(os.path.join(OUT, "fiona_swings.json"), "w"))
