"""Tifa (FINAL FANTASY VII REMAKE, PC0002_00 standard outfit) -> a Mishi showcase body (Blender 3.6, headless).

    blender -b PC0002_00_Tifa_Standard.blend --python tifa_build.py -- <out slice dir> <psa dir>
    blender -b Tifa_Mod_Natural.blend --python tifa_build.py -- <out dir> - --body       her nude body (Nexus #661 "Nude Natural",
                                                                                         gloves on), for the outfit switch
User 12-19: "把最终幻想7中的tifa的战斗场面也加进来" (Remake, the standard outfit, a nude one to switch to).

In:  the archived blend (E:/game_export/FF7Remake/Tifa/blend/..., made from UE Viewer's .pskx: her 481-bone skeleton), her
     gloves (WE0002_00.psk - in the game a weapon, a mesh of its own on her hand bones), and her battle clips as UE Viewer .psa
     (Motion/Player/PC0002_Tifa/Battle00/..., 30 fps; <psa dir> = mishi_ue5/_work/tifa_src).
Out: <out>/female.fbx (mesh + armature, no motion), <out>/anims/<clip>.fbx (one take each, resampled to 60 fps - the project's
     rate), <out>/textures/*.png, <out>/tifa_materials.json (per slot: base / normal, clip).  The camera code knows a body by
     3ds Max Biped names, so her main bones are renamed (C_Hip_a -> Bip001 Pelvis ...); the curves follow.
"""
import bpy, os, sys, glob, json, re
import numpy as np
from mathutils import Matrix
import addon_utils

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, PSA_DIR = argv[0], argv[1]
BODY = "--body" in argv
TEX = os.path.join(OUT, "textures")
if not BODY:
    os.makedirs(os.path.join(OUT, "anims"), exist_ok=True)
os.makedirs(TEX, exist_ok=True)

addon_utils.enable("io_scene_psk_psa", default_set=False)
from io_scene_psk_psa.psa.reader import PsaReader
from io_scene_psk_psa.psa.importer import import_psa, PsaImportOptions

CLIPS = {   # Mishi part clip <- the game's sequences (several: played one after the other)
    "idle_01": ["B_Idle01_1"],                       # battle stance (loop)
    "idle_02": ["E_Idle01_1"],                       # the showcase idle: her standing idle of the story scenes (loop)
    "react_01": ["B_Win01"],                         # the victory pose
    "react_02": ["B_Vision01_0"],
    "skill_01": ["B_AtkBurst04_0"],                  # her longest ability
    "skill_02": ["B_AtkLimit01_0"],                  # limit break 1
    "skill_03": ["B_AtkLimit02_0"],                  # limit break 2 (8 s)
    "hurt": ["B_DmgF01"],
    "die": ["B_Die01_0", "B_Die01_1"],               # the fall, then down
}
SRC_FPS, FPS = 30, 60
IN_PLACE = {"react_02", "skill_01", "skill_02", "skill_03"}     # (the clips that travel metres - see below)
BONES = {
    "C_Hip_a": "Bip001 Pelvis", "C_Spine_c": "Bip001 Spine2", "C_Neck_a": "Bip001 Neck", "C_Head_a": "Bip001 Head",
    "L_UpperArm_a": "Bip001 L UpperArm", "R_UpperArm_a": "Bip001 R UpperArm", "L_Forearm_a": "Bip001 L Forearm",
    "R_Forearm_a": "Bip001 R Forearm", "L_Hand_a": "Bip001 L Hand", "R_Hand_a": "Bip001 R Hand",
    "L_UpperLeg_a": "Bip001 L Thigh", "R_UpperLeg_a": "Bip001 R Thigh", "L_Foreleg_a": "Bip001 L Calf",
    "R_Foreleg_a": "Bip001 R Calf", "L_Foot_a": "Bip001 L Foot", "R_Foot_a": "Bip001 R Foot",
}
# runtime-driven in the game - cloth / hair / breast physics (_Phy), pose-driven correctives (_Spo, their _End tips), the
# kinematic helpers (Kdi): their clip tracks are one constant value (measured 12-19: 0 of 1085 move in any clip) - dropped,
# they stay at the bind pose (springs can move the _Phy chains)
DROP = re.compile(r"(_Phy|_Spo|_End)$|Kdi")
GLOVE = os.path.join(PSA_DIR, "GameContents", "Character", "Weapon", "WE0002_00_Tifa_LeatherGlove", "Model", "WE0002_00.psk")
SLOT = {   # neutral slot names (the importer picks special masters by words like eyebrow / eyelash / hair)
    "PC0002_00_BodyA": "tifa_body_a", "PC0002_00_BodyB": "tifa_body_b", "PC0002_00_Earring": "tifa_earring",
    "PC0002_00_Eye": "tifa_eye", "PC0002_00_Eyebrow": "tifa_eyebrow", "PC0002_00_Eyelash": "tifa_eyelash",
    "PC0002_00_Hair": "tifa_hair", "PC0002_00_Head": "tifa_face", "PC0002_00_Mouth": "tifa_mouth", "PC0002_00_Skin": "tifa_skin",
    "WE0002_00_Body": "tifa_glove", "WE0002_00_Materia": "tifa_materia",
}

sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
print("ARM", arm.name, len(arm.data.bones), "bones; meshes", [(o.name, len(o.data.vertices)) for o in meshes])

# ------------------------------------------------------------------ her gloves (the nude mod's blend has them already)
have_glove = any(s.material and s.material.name.startswith("WE0002") for o in meshes for s in o.material_slots)
if not have_glove:
    if not os.path.isfile(GLOVE):
        raise SystemExit("no glove " + GLOVE)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.psk(filepath=GLOVE)
    new = [o for o in bpy.data.objects if o not in before]
    gm = next(o for o in new if o.type == "MESH")
    world = gm.matrix_world.copy()
    for o in new:
        if o.type == "ARMATURE":
            bpy.data.objects.remove(o)
    gm.parent = arm
    gm.matrix_world = world
    for m in list(gm.modifiers):
        gm.modifiers.remove(m)
    mod = gm.modifiers.new("Armature", "ARMATURE"); mod.object = arm
    missing = [g.name for g in gm.vertex_groups if arm.data.bones.get(g.name) is None]
    gm.name = "WE0002_00"
    meshes.append(gm)
    # its textures: UE Viewer's .mat names the maps; the colour + normal by their suffix
    tdir = os.path.join(os.path.dirname(os.path.dirname(GLOVE)), "Texture")
    for s in gm.material_slots:
        m = s.material
        if m is None:
            continue
        m.use_nodes = True
        stem = {"WE0002_00_Body": "WE0002_00_Body", "WE0002_00_Materia": "WE0002_00_Body"}.get(m.name, m.name)
        for suf in ("_C", "_N", "_A"):
            f = os.path.join(tdir, stem + suf + ".png")
            if os.path.isfile(f):
                n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(f)
                n.image.colorspace_settings.name = "Non-Color"
    co = np.array([gm.matrix_world @ v.co for v in gm.data.vertices])
    print("GLOVE", len(gm.data.vertices), "verts, bounds", co.min(0).round(1), co.max(0).round(1), "groups not in her skeleton:", missing)

# ------------------------------------------------------------------ the motion
bpy.context.view_layer.objects.active = arm
if BODY:
    CLIPS = {}
seq_len = {}
for names in CLIPS.values():
    for name in names:
        path = next(iter(glob.glob(os.path.join(PSA_DIR, "**", name + ".psa"), recursive=True)), None)
        if not path:
            raise SystemExit("no PSA for " + name)
        r = PsaReader(path)
        o = PsaImportOptions()
        o.sequence_names = list(r.sequences.keys())
        o.should_use_fake_user = True
        import_psa(bpy.context, r, arm, o)
        seq_len[name] = int(r.sequences[name].frame_count)


def keyed_end(act):
    return max((k.co[0] for fc in act.fcurves for k in fc.keyframe_points), default=0.0)


# each clip's face (Motion/Player/PC0002_Tifa/Facial00: F_* one-frame poses; B_AtkLimit01_0_FA = limit break 1's own face)
FACE = {"idle_01": "F_Serious01", "idle_02": "F_Smile01", "react_01": "F_Glad01", "react_02": "F_Serious01",
        "skill_01": "F_Attack01", "skill_02": "B_AtkLimit01_0_FA", "skill_03": "F_Attack02", "hurt": "F_Dmg01", "die": "F_Dmg02"}
FACE_BONES = set()
if not BODY:
    FACE_BONES = {b.name for b in arm.data.bones["C_Head_a"].children_recursive if not DROP.search(b.name)}
    for name in sorted(set(FACE.values())):
        path = next(iter(glob.glob(os.path.join(PSA_DIR, "**", name + ".psa"), recursive=True)), None)
        if not path:
            print("WARN no face", name)
            continue
        r = PsaReader(path)
        o = PsaImportOptions()
        o.sequence_names = list(r.sequences.keys())
        o.should_use_fake_user = True
        import_psa(bpy.context, r, arm, o)
    print("FACE", len(FACE_BONES), "face bones;", sorted(set(FACE.values())))


# The bones no clip moves keep the bind pose: their tracks are one constant value the game's runtime overrides, and for her
# 189 face bones that value is NOT the bind pose (12-19: kept, the face fell into one point - the game lays its facial
# poses over them, Facial00).  A bone that moves in any clip keeps its tracks in all (a fist held still in one clip, say).
moving = set()
for names in CLIPS.values():
    for name in names:
        for fc in bpy.data.actions[name].fcurves:
            vals = [k.co[1] for k in fc.keyframe_points]
            if vals and max(vals) - min(vals) > 1e-4 and '"' in fc.data_path:
                moving.add(fc.data_path.split('"')[1])
print("MOVING", len(moving), "bones move in some clip:", sorted(moving)[:40])

for clip, names in CLIPS.items():
    act = bpy.data.actions[names[0]]
    # several sequences: each next one's keys after the last
    for nxt in names[1:]:
        add = bpy.data.actions[nxt]
        shift = keyed_end(act) + 1.0
        for fc in add.fcurves:
            dst = act.fcurves.find(fc.data_path, index=fc.array_index) or act.fcurves.new(fc.data_path, index=fc.array_index)
            for k in fc.keyframe_points:
                dst.keyframe_points.insert(k.co[0] + shift, k.co[1], options={"FAST"})
        bpy.data.actions.remove(add)
    act.name = clip
    if clip in IN_PLACE:
        # her travel is all on the root ("Trans": her hips only sway about it) - the dash to the enemy: 7.7 m in her ability,
        # 19 m in the second limit break; on the showcase she ran out of the picture (12-19).  Played on the spot, as ROE's own
        # skills are (their moves are the timeline's).  The root's turns stay.
        for fc in list(act.fcurves):
            if fc.data_path == 'pose.bones["Trans"].location':
                act.fcurves.remove(fc)
    dropped = 0
    for fc in list(act.fcurves):
        bone = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
        if DROP.search(bone) or bone not in moving:
            act.fcurves.remove(fc)
            dropped += 1
    # 30 -> 60 fps: the keys spread out twice as far (the project's sequences sample at 60)
    for fc in act.fcurves:
        for k in fc.keyframe_points:
            k.co[0] *= FPS / SRC_FPS
            k.handle_left[0] *= FPS / SRC_FPS
            k.handle_right[0] *= FPS / SRC_FPS
            k.interpolation = "LINEAR"
        fc.update()
    # her face: the game lays its facial poses over the battle clips (Facial00: one-frame poses, and the limit break's own
    # animated face) - each clip gets its own here, the face bones' tracks taken from it (12-19, "没有表情")
    expr = bpy.data.actions.get(FACE.get(clip, ""))
    faced = 0
    if expr is not None:
        end = keyed_end(act)
        for fc in expr.fcurves:
            bone = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
            if bone not in FACE_BONES:
                continue
            keys = [(k.co[0], k.co[1]) for k in fc.keyframe_points]
            if not keys:
                continue
            dst = act.fcurves.find(fc.data_path, index=fc.array_index) or act.fcurves.new(fc.data_path, index=fc.array_index, action_group=bone)
            if len({round(v, 6) for _t, v in keys}) == 1:          # a pose: held the whole clip
                dst.keyframe_points.insert(0.0, keys[0][1], options={"FAST"})
                dst.keyframe_points.insert(max(end, 1.0), keys[0][1], options={"FAST"})
            else:                                                  # an animated face: in step with the body, 30 -> 60 fps
                for t, v in keys:
                    dst.keyframe_points.insert(t * FPS / SRC_FPS, v, options={"FAST"})
            for k in dst.keyframe_points:
                k.interpolation = "LINEAR"
            dst.update()
            faced += 1
    print("CLIP", clip, names, "dropped", dropped, "kept", len(act.fcurves), "frames", act.frame_range[:], "face", FACE.get(clip), faced)
if not BODY:
    # her last frame of falling, held: the "rip" part loops it
    die = bpy.data.actions["die"]
    rip = die.copy(); rip.name = "rip"; rip.use_fake_user = True
    end = keyed_end(die)
    for fc in rip.fcurves:
        v = fc.evaluate(end)
        while len(fc.keyframe_points) > 0:
            fc.keyframe_points.remove(fc.keyframe_points[0])
        fc.keyframe_points.insert(0, v); fc.keyframe_points.insert(20, v)
    CLIPS["rip"] = ["rip"]

# ------------------------------------------------------------------ bone names (unassigned actions are not fixed by Blender: by hand)
for old, new in BONES.items():
    b = arm.data.bones.get(old)
    if b is None:
        print("WARN no bone", old); continue
    b.name = new
    for act in bpy.data.actions:
        for fc in act.fcurves:
            if fc.data_path.startswith('pose.bones["%s"]' % old):
                fc.data_path = fc.data_path.replace('pose.bones["%s"]' % old, 'pose.bones["%s"]' % new, 1)
        g = act.groups.get(old)
        if g:
            g.name = new
    for ob in meshes:
        vg = ob.vertex_groups.get(old)
        if vg:
            vg.name = new
# her bones as the FBX has them (make_tifa_slice.py finds the physics chains for the springs here)
with open(os.path.join(OUT, "tifa_bones.json"), "w", encoding="utf-8") as f:
    json.dump([b.name for b in arm.data.bones], f, indent=0)


# ------------------------------------------------------------------ materials -> maps
def pixels(img):
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def save(arr, name):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
    im.filepath_raw = os.path.join(TEX, name + ".png")
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    return name + ".png"


def images_of(mat):
    """The maps by the game's suffixes: _C colour, _N normal, _NO the eye's normal, _A alpha."""
    out = {}
    for n in mat.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image:
            # (not os.path.basename: a blend-relative "//textures\\x.png" reads as a UNC share to ntpath - no file name)
            stem = os.path.splitext(re.split(r"[\\/]", n.image.filepath or n.image.name)[-1])[0].split(".")[0]
            for key, suf in (("base", "_C"), ("normal", "_N"), ("normal", "_NO"), ("alpha", "_A")):
                if stem.endswith(suf):
                    out.setdefault(key, n.image)
    return out


result = {}
done = set()
for ob in meshes:
    for s in ob.material_slots:
        m = s.material
        if not m or m.name in done:
            continue
        done.add(m.name)
        src = m.name.split(".")[0]
        slot = SLOT.get(src, "tifa_" + src.lower())
        if BODY:
            slot += "_nude" if slot in ("tifa_skin", "tifa_face", "tifa_body_a", "tifa_body_b") else ""
        imgs = images_of(m)
        entry = {"source_material": m.name}
        base = pixels(imgs["base"]).copy() if "base" in imgs else np.ones((4, 4, 4), np.float32) * 0.8
        if "alpha" in imgs:
            a = pixels(imgs["alpha"])[:, :, 0]
            if a.shape[:2] != base.shape[:2]:
                ys = (np.arange(base.shape[0]) * a.shape[0] // base.shape[0]); xs = (np.arange(base.shape[1]) * a.shape[1] // base.shape[1])
                a = a[ys][:, xs]
            base[:, :, 3] = a
            entry["clip"] = True
        else:
            base[:, :, 3] = 1.0
            entry["clip"] = False
        entry["base"] = save(base, slot + "_base")
        if "normal" in imgs:
            nrm = pixels(imgs["normal"]).copy()
            x = nrm[:, :, 0] * 2 - 1; y = nrm[:, :, 1] * 2 - 1
            nrm[:, :, 2] = (np.sqrt(np.clip(1 - x * x - y * y, 0, 1)) + 1) / 2
            nrm[:, :, 1] = 1.0 - nrm[:, :, 1]          # DirectX green -> the OpenGL green the importer flips back
            nrm[:, :, 3] = 1.0
            entry["normal"] = save(nrm, slot + "_normal")
        entry["images"] = {k: re.split(r"[\\/]", v.filepath or v.name)[-1] for k, v in imgs.items()}
        m.name = slot
        result[slot] = entry
        print("MAT", slot, {k: v for k, v in entry.items() if k != "source_material"})
with open(os.path.join(OUT, "tifa_materials.json"), "w", encoding="utf-8") as f:
    json.dump(result, f, indent=1)

# ------------------------------------------------------------------ FBX
scale = 0.01 / sc.unit_settings.scale_length          # her units are centimetres
# (The axis setting does not turn her in Unreal: its importer reads the FBX's own axis record and undoes it - "-Z", "X" and
# "-X" all gave the same stance, 12-19.  Her facing is the slice's offset - make_tifa_slice.py.  "-X" stays: the head
# bone's frame the face shots were measured in, front = +Y.)
common = dict(use_selection=True, apply_unit_scale=True, global_scale=scale, apply_scale_options="FBX_SCALE_ALL",
              add_leaf_bones=False, use_armature_deform_only=False, axis_forward="-X", axis_up="Y")
arm.animation_data_create()
arm.animation_data.action = None
for b in arm.pose.bones:
    b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); b.scale = (1, 1, 1)
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
for ob in meshes:
    ob.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "female.fbx"), object_types={"ARMATURE", "MESH"}, bake_anim=False,
                         use_mesh_modifiers=False, mesh_smooth_type="OFF", use_tspace=False, **common)
print("FBX female.fbx")
lengths = {}
sc.render.fps = FPS
# where her fists and feet are, every frame of each clip (Tools/tifa_fx.py draws the strikes' trails from them, 12-20): each
# a segment that sweeps a band - the knuckles' line (index to little finger) of a fist, the foot from ankle to toe - in the
# showcase's home frame (Unity's: metres, x her right, y up, z ahead - she faces +X here, and the slice turns her the rest
# of the way: Blender (x, y, z) -> (-y, z, x))
STRIKE = {"fist_l": ("L_Pinky_a", "L_Index_a"), "fist_r": ("R_Pinky_a", "R_Index_a"),
          "foot_l": ("Bip001 L Foot", "L_Toe_a"), "foot_r": ("Bip001 R Foot", "R_Toe_a")}
strikes = {"fps": FPS, "clips": {}}
metres = 0.01          # (her blend's units are centimetres whatever its unit scale says: the head at 155.6, scale_length 1)


def home(v):
    return [round(-v.y * metres, 5), round(v.z * metres, 5), round(v.x * metres, 5)]


for clip in CLIPS:
    act = bpy.data.actions[clip]
    arm.animation_data.action = act
    first, last = act.frame_range
    sc.frame_start, sc.frame_end = int(first), int(round(last))
    lengths[clip] = round((last - first) / FPS, 5)
    if not BODY and all(arm.pose.bones.get(b) for pair in STRIKE.values() for b in pair):
        track = {k: {"base": [], "tip": []} for k in STRIKE}
        for f in range(int(first), int(round(last)) + 1):
            sc.frame_set(f)
            for k, (a, b) in STRIKE.items():
                track[k]["base"].append(home(arm.matrix_world @ arm.pose.bones[a].head))
                track[k]["tip"].append(home(arm.matrix_world @ arm.pose.bones[b].head))
        strikes["clips"][clip] = track
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "anims", clip + ".fbx"), object_types={"ARMATURE"}, bake_anim=True,
                             bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True,
                             bake_anim_simplify_factor=0.0, **common)
    print("FBX", clip, lengths[clip], "s")
if not BODY:
    with open(os.path.join(OUT, "anims", "lengths.json"), "w") as f:
        json.dump(lengths, f, indent=1)
    with open(os.path.join(OUT, "tifa_strikes.json"), "w") as f:
        json.dump(strikes, f)
    print("STRIKES", {c: len(t["fist_l"]["tip"]) for c, t in strikes["clips"].items()})
print("DONE")
