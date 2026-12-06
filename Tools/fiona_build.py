"""Fiona (Vindictus: Defying Fate) PCF_005 -> a Mishi showcase body (Blender 3.6, headless).

    blender -b PCF_005.blend --python fiona_build.py -- <out slice dir> <psa dir>
    blender -b Fiona_BaseBody.blend --python fiona_build.py -- <out dir> - --body     her body alone, for "hide the clothes"
                                                                                      (Tools/make_fiona_nude.py; 12-06)

Writes <out>/female.fbx (mesh + armature, no motion), <out>/anims/<clip>.fbx (armature + one take each), <out>/textures/*.png
and <out>/fiona_materials.json (per slot: base / normal / mga maps, clip).  The camera code knows her by 3ds Max Biped names,
so the main bones are renamed (pelvis -> Bip001 Pelvis ...); the motion's curves follow.
"""
import bpy, os, sys, glob, json, math
import numpy as np
from mathutils import Matrix
import addon_utils

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, PSA_DIR = argv[0], argv[1]
# her body alone (the base body under her outfits): no weapons, no motion - her own clips move it (UMishiDress)
BODY = "--body" in argv
TEX = os.path.join(OUT, "textures")
if not BODY:
    os.makedirs(os.path.join(OUT, "anims"), exist_ok=True)
os.makedirs(TEX, exist_ok=True)

addon_utils.enable("io_scene_psk_psa", default_set=False)
from io_scene_psk_psa.psa.reader import PsaReader
from io_scene_psk_psa.psa.importer import import_psa, PsaImportOptions

CLIPS = {   # Mishi part clip <- the game's sequence
    "idle_01": "AS_PC_Fiona_Battle_Idle",
    "idle_02": "AS_PC_Fiona_Rest_Idle",
    "react_01": "AS_PC_Fiona_Test_Emo_Cheering_Bel",
    "react_02": "AS_PC_Fiona_Test_Emo_Dance",
    "skill_01": "AS_PC_Fiona_Battle_ActiveSkill01",
    "skill_02": "AS_PC_Fiona_Battle_ActiveSkill02",
    "skill_03": "AS_PC_Fiona_Battle_ActiveSkill05",
    "hurt": "AS_PC_Fiona_Damage_Strong_Front_Begin",
    "die": "AS_PC_Fiona_Die_Front",
}
BONES = {
    "pelvis": "Bip001 Pelvis", "spine_04": "Bip001 Spine2", "neck_01": "Bip001 Neck", "head": "Bip001 Head",
    "upperarm_l": "Bip001 L UpperArm", "upperarm_r": "Bip001 R UpperArm", "lowerarm_l": "Bip001 L Forearm",
    "lowerarm_r": "Bip001 R Forearm", "hand_l": "Bip001 L Hand", "hand_r": "Bip001 R Hand", "thigh_l": "Bip001 L Thigh",
    "thigh_r": "Bip001 R Thigh", "calf_l": "Bip001 L Calf", "calf_r": "Bip001 R Calf", "foot_l": "Bip001 L Foot",
    "foot_r": "Bip001 R Foot",
}
DROP_MATS = {"MI_Fiona_Face01_EyeReflection_Fake", "MI_Fiona_Face01_EyeShdow", "MI_Fiona_Face01_Lacrimal"}
BAKE_MATS = {"MI_Fiona_Face01_EyeBall": 1024, "MI_Fiona_Hair01": 2048, "MI_Fona_Face01_Eyebrow": 1024, "MI_Fona_Face01_EyeLash": 1024}
RENAME_MATS = {   # neutral slot names (the importer picks special masters by words like eyebrow / eyelash)
    "MI_Fiona_Face01_": "fiona_face", "MI_Fiona_Face01_EyeBall": "fiona_eyeball", "MI_Fona_Face01_EyeLash": "fiona_lashes",
    "MI_Fiona_Face01_Teeth": "fiona_teeth", "MI_Fona_Face01_Eyebrow": "fiona_brows", "MI_Fiona_Hair01": "fiona_hair",
    "MI_PCF_005_Foot": "fiona_005_foot", "MI_PCF_Lower01": "fiona_lower", "PCF_005_Hand": "fiona_005_hand",
    "MI_PCF_Hand01": "fiona_hand", "PCF_005_Head": "fiona_005_head", "PCF_005_Onepiece2": "fiona_005_onepiece2",
    "PCF_005_Onepiece": "fiona_005_onepiece", "MI_PCF_Upper01": "fiona_upper",
    "MI_LongSword_001": "fiona_sword", "MI_Shield_001": "fiona_shield",
    "MI_pc_female_body05": "fiona_body", "MI_pc_female_handfoot05": "fiona_handfoot",      # (the base body's skin)
}

arm = next(o for o in bpy.data.objects if o.type == "ARMATURE") if BODY else bpy.data.objects["PCF_005_rig"]
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
if BODY:
    # the base body wears a white vest and shorts ("inner"): a shell of its own over the skin (no vertex shared) - off
    import bmesh
    for ob in meshes:
        idx = [i for i, s in enumerate(ob.material_slots) if s.material and s.material.name == "inner"]
        if not idx:
            continue
        bm = bmesh.new(); bm.from_mesh(ob.data)
        gone = [f for f in bm.faces if f.material_index in idx]
        bmesh.ops.delete(bm, geom=gone, context="FACES_ONLY")
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(ob.data); bm.free()
        print("BODY inner off", ob.name, len(gone), "faces")
    # The base body (the game's old SM_pc_fiona_basebody) is skinned to a Biped skeleton of its own (Bip001_L_Forearm ...),
    # bound in ANOTHER POSE than the skeleton her clips move (12-06, the log of UMishiDress: forearm joint 5.7 cm and 37
    # degrees off, hand 20 cm, hip joints 6.9 cm).  So:
    #  - the limbs' main bones take her bones' NAMES (a bone of that name already in the rig - it has her upper arms from
    #    the face's skeleton - is moved out of the way) and hang under her bones; UMishiDress gives them her bones' turns
    #    and their own lengths (its FK class: a bind more than 4 cm from hers), so the body bends at its own joints;
    #  - the trunk's bones give their weights to her bones (bound alike there);
    #  - every helper gives its weights to what its nearest mapped Biped ancestor became - by the hierarchy, not by its
    #    name (bow_02 hangs under the spine: by name it had gone to the forearm) - and one at a joint half to each side.
    TRUNK = {"Pelvis": "pelvis", "Spine": "spine_02", "Spine1": "spine_03", "Spine2": "spine_04", "Spine3": "spine_05",
             "Neck": "neck_01", "Head": "head"}
    LIMB = [("UpperArm", "upperarm"), ("Forearm", "lowerarm"), ("Hand", "hand"), ("Thigh", "thigh"), ("Calf", "calf"),
            ("Foot", "foot"), ("Toe0", "ball")]
    FINGERS = {"0": "thumb", "1": "index", "2": "middle", "3": "ring", "4": "pinky"}
    JOINT = ("elbow", "knee", "hip_1", "hip_2")           # half to the bone above
    target = {"Bip001_" + k: v for k, v in TRUNK.items()}
    rename = {}
    for side in ("L", "R"):
        s = side.lower()
        target["Bip001_%s_Clavicle" % side] = "clavicle_" + s
        target["Bip001_%s_bust_2" % side] = "breast_physics_02_" + s
        for k, v in LIMB:
            rename["Bip001_%s_%s" % (side, k)] = "%s_%s" % (v, s)
        for n, f in FINGERS.items():
            for j, suf in enumerate(("", "1", "2")):
                rename["Bip001_%s_Finger%s%s" % (side, n, suf)] = "%s_%02d_%s" % (f, j + 1, s)
    target.update(rename)
    biped_parent = {bn.name: (bn.parent.name if bn.parent else None) for bn in arm.data.bones}

    def mapped(name):
        """What the nearest mapped ancestor (or the bone itself) became."""
        while name and name not in target:
            name = biped_parent.get(name)
        return target.get(name) if name else None

    def give(ob, src, shares):
        g = ob.vertex_groups.get(src)
        if g is None:
            return
        dst = [(ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n), w) for n, w in shares]
        for v in ob.data.vertices:
            for e in v.groups:
                if e.group == g.index and e.weight > 0.0:
                    for d, w in dst:
                        d.add([v.index], e.weight * w, "ADD")
        ob.vertex_groups.remove(g)

    # the helpers and the trunk first (while the Biped names stand)
    given = 0
    for bn in list(arm.data.bones):
        name = bn.name
        if not name.startswith("Bip001") or name in rename:
            continue
        to = mapped(name)
        if to is None or not any(ob.vertex_groups.get(name) for ob in meshes):
            continue
        shares = [(to, 1.0)]
        if name.endswith(JOINT):
            above = mapped(biped_parent.get(next(k for k, v in target.items() if v == to and k in rename), "")) if to in rename.values() else None
            if name.endswith("knee"):
                above = to.replace("thigh", "calf")          # (the knee hangs under the thigh: its other half is the calf's)
            if above and above != to:
                shares = [(to, 0.5), (above, 0.5)]
        for ob in meshes:
            give(ob, name, shares)
        given += 1
    # the limbs: her names
    moved_out = 0
    for src, dst in rename.items():
        if arm.data.bones.get(src) is None:
            continue
        old = arm.data.bones.get(dst)
        if old is not None:
            old.name = dst + "_face"
            moved_out += 1
        arm.data.bones[src].name = dst
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for s in ("l", "r"):
        for child, parent in (("upperarm_" + s, "clavicle_" + s), ("thigh_" + s, "pelvis")):
            if eb.get(child) and eb.get(parent):
                eb[child].use_connect = False
                eb[child].parent = eb[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    print("BODY biped -> hers: %d limb bones renamed (%d of hers moved out of the way), %d helpers' weights given" % (len(rename), moved_out, given))

# ------------------------------------------------------------------ her sword and shield (user 12-05: "把武器也加上吧")
# The game's own (Fiona/Weapon: SK_Longsword01, SK_Shield01 - UE Viewer .psk + textures, in <psa dir>/../fiona_weapons).
# In the game each hangs on a socket bone of the body (its root at the bone): weapon_r in her right hand, shield_l on her
# left forearm.  Here they become part of the body: put where the bone stands at rest, all weight on that bone.
WEAPONS = {"SK_Longsword01": ("Longsword", "weapon_r", "MI_LongSword_001", "T_LongSword_001"),
           "SK_Shield01": ("Shield", "shield_l", "MI_Shield_001", "T_Shield_001")}
WDIR = os.path.join(os.path.dirname(PSA_DIR.rstrip("\\/")), "fiona_weapons", "VindictusRoot", "Character", "Player", "Fiona", "Weapon")


def srgb_png(path, name):
    """The game's colour map is BC6H (an .hdr: linear) - as an 8-bit sRGB image like the body's."""
    src = bpy.data.images.load(path)
    a = np.empty(src.size[0] * src.size[1] * 4, dtype=np.float32); src.pixels.foreach_get(a)
    c = np.clip(a.reshape(-1, 4), 0, 1)
    rgb = c[:, :3]
    c[:, :3] = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
    im = bpy.data.images.new(name, src.size[0], src.size[1], alpha=True)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(c.ravel())
    bpy.data.images.remove(src)
    return im


for wname, (sub, sock, mi, tex) in ({} if BODY else WEAPONS).items():
    psk = os.path.join(WDIR, sub, wname + ".psk")
    if not os.path.isfile(psk):
        print("WARN no weapon", psk); continue
    before = set(bpy.data.objects)
    bpy.ops.import_scene.psk(filepath=psk, should_import_materials=False)
    new = [o for o in bpy.data.objects if o not in before]
    ob = next(o for o in new if o.type == "MESH")
    for o in new:
        if o.type == "ARMATURE":
            bpy.data.objects.remove(o)
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    ob.vertex_groups.clear()
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.data.transform(arm.data.bones[sock].matrix_local)          # the weapon's root at the socket bone, armature space
    ob.parent = arm
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)
    vg = ob.vertex_groups.new(name=sock)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = arm
    mat = bpy.data.materials.new(mi); mat.use_nodes = True
    mdir = os.path.join(WDIR, "Model")
    for suffix in ("_D", "_N", "_ARM"):
        f = next((os.path.join(mdir, tex + suffix + e) for e in (".png", ".hdr", ".tga") if os.path.isfile(os.path.join(mdir, tex + suffix + e))), None)
        if f is None:
            print("WARN no", tex + suffix); continue
        n = mat.node_tree.nodes.new("ShaderNodeTexImage")
        if f.endswith(".hdr"):
            n.image = srgb_png(f, tex + suffix + ".png")
        else:
            n.image = bpy.data.images.load(f); n.image.colorspace_settings.name = "Non-Color"
    ob.data.materials.clear(); ob.data.materials.append(mat)
    ob.name = wname
    meshes.append(ob)
    print("WEAPON", wname, "on", sock, len(ob.data.vertices), "verts")
sc = bpy.context.scene
print("UNITS", sc.unit_settings.system, sc.unit_settings.scale_length)

# ------------------------------------------------------------------ the motion
bpy.context.view_layer.objects.active = arm
if BODY:
    CLIPS = {}
for name in CLIPS.values():
    path = next(iter(glob.glob(os.path.join(PSA_DIR, "**", name + ".psa"), recursive=True)), None)
    if not path:
        raise SystemExit("no PSA for " + name)
    r = PsaReader(path)
    o = PsaImportOptions()
    o.sequence_names = list(r.sequences.keys())
    o.should_use_fake_user = True
    import_psa(bpy.context, r, arm, o)
# What the game's animation graph overrides is dropped (user 12-05: "站立姿势都变形了", then "胸部凹进去了"): the clips carry
# every bone's TRANSLATION from the base body's skeleton, whose lengths are not this outfit's - Unreal plays them with the
# mesh's own lengths, so only root and pelvis keep theirs; and of the rotations only the main skeleton's are kept.  The rest
# are runtime-driven in the game - cloth / feather / breast physics, and the MetaHuman-style correctives (*_side_inn,
# *_in / *_out, clavicle_pec / _scap, latissimus, bulge: pose drivers) - and their tracks hold turns made for another rest
# frame (breast_l ~100 deg, the correctives up to 180 deg): the chest caved in.  They stay at the bind pose.
import re
KEEP_LOCATION = {"root", "pelvis"}
KEEP_ROTATION = re.compile(r"^(root|pelvis|spine_0\d|neck_0\d|head|clavicle_[lr]|(upperarm|lowerarm|hand|thigh|calf|foot|ball)_[lr]"
                           r"|(upperarm|lowerarm|thigh|calf)_twist_0\d_[lr]|(thumb|index|middle|ring|pinky)_0[1-3]_[lr]"
                           r"|(index|middle|ring|pinky)_metacarpal_[lr])$")
for clip, name in CLIPS.items():
    act = bpy.data.actions[name]
    act.name = clip
    dropped = 0
    for fc in list(act.fcurves):
        bone = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
        keep = bone in KEEP_LOCATION if fc.data_path.endswith(".location") else bool(KEEP_ROTATION.match(bone))
        if not keep:
            act.fcurves.remove(fc)
            dropped += 1
    print("CLEAN", clip, "dropped", dropped, "kept", len(act.fcurves))
# her last frame of falling, held: the "rip" part loops it
if not BODY:
    die = bpy.data.actions["die"]
    rip = die.copy(); rip.name = "rip"; rip.use_fake_user = True
    end = max(int(k.co[0]) for fc in die.fcurves for k in fc.keyframe_points)
    for fc in rip.fcurves:
        v = fc.evaluate(end)
        while len(fc.keyframe_points) > 0:
            fc.keyframe_points.remove(fc.keyframe_points[0])
        fc.keyframe_points.insert(0, v); fc.keyframe_points.insert(20, v)
    CLIPS["rip"] = "rip"

# ------------------------------------------------------------------ bone names (the curves follow by hand: unassigned actions are not fixed by Blender)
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
    out = {}
    for n in mat.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image:
            nm = n.image.name.lower()
            for key, tags in (("base", ("_d.", "_bc.", "_d_")), ("normal", ("_n.", "_na.")), ("arm", ("_arm.",))):
                if any(t in nm for t in tags):
                    out.setdefault(key, n.image)
    return out


def alpha_source(mat):
    """(image, channel index) feeding the Principled BSDF's Alpha through separate-RGB / math nodes."""
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or not bsdf.inputs["Alpha"].links:
        return None
    sock = bsdf.inputs["Alpha"].links[0].from_socket
    for _ in range(6):
        node = sock.node
        if node.type == "TEX_IMAGE":
            return (node.image, 3 if sock.name == "Alpha" else 0)
        if node.type in ("SEPRGB", "SEPARATE_COLOR"):
            ch = {"R": 0, "G": 1, "B": 2, "Red": 0, "Green": 1, "Blue": 2}.get(sock.name, 0)
            src = node.inputs[0].links[0].from_node if node.inputs[0].links else None
            return (src.image, ch) if src is not None and src.type == "TEX_IMAGE" else None
        linked = [i for i in node.inputs if i.links]
        if not linked:
            return None
        sock = linked[0].links[0].from_socket
    return None


# drop the fake eye shells (see-through layers the plain masters cannot draw)
for ob in meshes:
    idx = [i for i, s in enumerate(ob.material_slots) if s.material and s.material.name in DROP_MATS]
    if not idx:
        continue
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
    for p in ob.data.polygons:
        p.select = p.material_index in idx
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="FACE"); bpy.ops.object.mode_set(mode="OBJECT")
    print("dropped", ob.name, [ob.material_slots[i].material.name for i in idx])

# bake the base colour of the materials whose colour is built in nodes (eyes, hair, brows, lashes)
sc.render.engine = "CYCLES"
sc.cycles.samples = 4
sc.render.bake.use_pass_direct = False
sc.render.bake.use_pass_indirect = False
sc.render.bake.margin = 8
baked = {}
for ob in meshes:
    mats = [s.material for s in ob.material_slots if s.material]
    targets = [m for m in mats if m.name in BAKE_MATS]
    if not targets:
        continue
    scratch = []
    for m in mats:
        size = BAKE_MATS.get(m.name, 16)
        im = bpy.data.images.new("bake_" + m.name, size, size, alpha=False)
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = im
        m.node_tree.nodes.active = n
        scratch.append((m, n, im))
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, use_clear=True)
    for m, n, im in scratch:
        if m.name in BAKE_MATS:
            baked[m.name] = pixels(im).copy()
        m.node_tree.nodes.remove(n)
        bpy.data.images.remove(im)
    print("baked", ob.name, [m.name for m in targets])

result = {}
done = set()
for ob in meshes:
    for s in ob.material_slots:
        m = s.material
        if not m or m.name in done or m.name in DROP_MATS:
            continue
        done.add(m.name)
        slot = RENAME_MATS.get(m.name, "fiona_" + m.name.lower())
        imgs = images_of(m)
        entry = {"clip": m.blend_method in ("CLIP", "HASHED", "BLEND"), "source_material": m.name}
        if m.name in baked:
            base = baked[m.name]
        elif "base" in imgs:
            base = pixels(imgs["base"]).copy()
        else:
            base = np.ones((4, 4, 4), np.float32) * 0.8
        al = alpha_source(m)
        if al and al[0] is not None:
            a = pixels(al[0])[:, :, al[1]]
            if a.shape[:2] != base.shape[:2]:
                ys = (np.arange(base.shape[0]) * a.shape[0] // base.shape[0]); xs = (np.arange(base.shape[1]) * a.shape[1] // base.shape[1])
                a = a[ys][:, xs]
            base[:, :, 3] = a
        elif not entry["clip"]:
            base[:, :, 3] = 1.0
        entry["base"] = save(base, slot + "_base")
        if "normal" in imgs:
            nrm = pixels(imgs["normal"]).copy()
            x = nrm[:, :, 0] * 2 - 1; y = nrm[:, :, 1] * 2 - 1
            nrm[:, :, 2] = (np.sqrt(np.clip(1 - x * x - y * y, 0, 1)) + 1) / 2
            nrm[:, :, 1] = 1.0 - nrm[:, :, 1]          # DirectX green -> the OpenGL green the importer flips back
            nrm[:, :, 3] = 1.0
            entry["normal"] = save(nrm, slot + "_normal")
        if "arm" in imgs:
            a = pixels(imgs["arm"])
            mga = np.ones_like(a)
            mga[:, :, 0] = a[:, :, 2]; mga[:, :, 1] = 1.0 - a[:, :, 1]; mga[:, :, 2] = a[:, :, 0]
            entry["mga"] = save(mga, slot + "_mga")
        m.name = slot
        result[slot] = entry
        print("MAT", slot, {k: v for k, v in entry.items() if k != "source_material"})
with open(os.path.join(OUT, "fiona_materials.json"), "w", encoding="utf-8") as f:
    json.dump(result, f, indent=1)

# ------------------------------------------------------------------ FBX
scale = 0.01 / sc.unit_settings.scale_length          # her units are centimetres
common = dict(use_selection=True, apply_unit_scale=True, global_scale=scale, apply_scale_options="FBX_SCALE_ALL",
              add_leaf_bones=False, use_armature_deform_only=False, axis_forward="-Z", axis_up="Y")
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
for clip in CLIPS:
    act = bpy.data.actions[clip]
    arm.animation_data.action = act
    first, last = act.frame_range
    sc.frame_start, sc.frame_end = int(first), int(last)
    sc.render.fps = 60
    lengths[clip] = round((last - first) / 60.0, 5)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "anims", clip + ".fbx"), object_types={"ARMATURE"}, bake_anim=True,
                             bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True,
                             bake_anim_simplify_factor=0.0, **common)
    print("FBX", clip, lengths[clip], "s")
if not BODY:
    with open(os.path.join(OUT, "anims", "lengths.json"), "w") as f:
        json.dump(lengths, f, indent=1)
print("DONE")
