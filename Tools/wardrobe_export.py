"""Mishi UE5: one of a character's outfits out of its Blender file (ripper_tpose's game export) as a body for the wardrobe.

    blender -b <game_export>/<Name>/blend/pc_a02_hd/pc_a02_hd.blend --python Tools/wardrobe_export.py -- <out dir> <letter>

Writes <out dir>/female.fbx: the armature and its meshes, centimetres; the material slots named as the game names them
(the blend's "HQ_<name>"; the head's generic eye / brow / lash / eye_overlay as pc_<letter>_nk_eyes / _eyebrow / _tears),
so import_slice.py takes every material from the game's own data.
"""
import json
import os
import re
import sys
import tempfile

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, LETTER = argv[0], argv[1]
# the game's material data for this outfit (ripper_tpose's cache <id>.json): a slot it does not name - a costume's pieces
# (Rouffe_BrideBra_obj001@bride), a07's pc_a07_hd - takes its maps from the blend instead (below)
CACHE = argv[2] if len(argv) > 2 else ""
KNOWN = set()
if CACHE and os.path.isfile(CACHE):
    with open(CACHE, encoding="utf-8") as f:
        KNOWN = set(json.load(f).get("materials", {}))
TEMPLATE = {"used_by": "female", "shader": "ROE/Character", "kind": "cloth", "alpha_clip": False, "transparent": False, "queue": 2000,
            "keywords": ["DIRECT_SPECULAR", "INDIRECT_SPECULAR", "PINKCORE_MGA", "_NORMALMAP"], "textures": {}, "tiling": {},
            "colors": {"_BaseColor": [1, 1, 1, 1], "_EmissionColor": [0, 0, 0, 1], "_RimColor": [1, 1, 1, 0], "_UVScaleOffset": [1, 1, 0, 0]},
            "floats": {"_BumpScale": 1, "_Cull": 2, "_Cutoff": 0.5, "_EnableAlphaTest": 0, "_EnableDirectSpecular": 1, "_EnableEmission": 0,
                       "_EnableIndirectSpecular": 1, "_EnableMGA": 1, "_EnableNormalMap": 1, "_FresnelStrength": 0.52, "_Metallic": 1,
                       "_OcclusionStrength": 1, "_ReceiveShadows": 1, "_Smoothness": 1, "_Surface": 0, "_ZWrite": 1}}


def own_material(name, m):
    """A material of the blend's own as the stage's kind of entry (materials.json): its packed maps saved as PNG files."""
    if m is None or not m.use_nodes:
        return None
    d = json.loads(json.dumps(TEMPLATE))
    tex_dir = os.path.join(OUT, "textures")
    os.makedirs(tex_dir, exist_ok=True)
    for n in m.node_tree.nodes:
        if n.type != "TEX_IMAGE" or n.image is None:
            continue
        low = n.image.name.lower()
        # (Blender cuts names at 63 characters: "..._rgbx_Alb", "..._rgbx_Normal_" - the maps are told by their starts)
        slot = ("_EmissionMap" if "_emis" in low else "_BumpMap" if "_norm" in low or "_nrm" in low else
                "_MetallicGlossMap" if "_mga" in low else "_BaseMap" if "_alb" in low else None)
        if slot is None or slot in d["textures"]:
            continue
        fname = "%s_%s.png" % (name.replace("@", "_").replace(" ", "_"), slot.strip("_").lower())
        img = n.image.copy()
        img.file_format = "PNG"
        # The old PNG may be hard-linked to another slice or the archive. Replace its directory entry.
        with tempfile.TemporaryDirectory(dir=tex_dir) as tmp:
            img.filepath_raw = os.path.join(tmp, fname)
            img.save()
            os.replace(img.filepath_raw, os.path.join(tex_dir, fname))
        d["textures"][slot] = fname
    if "_BaseMap" not in d["textures"]:
        if m.blend_method != "BLEND":
            return None
        # a lens with no maps of its own (the teacher's glasses): dark, mostly see-through
        d["textures"] = {}
        d["keywords"] = []
        d["colors"]["_BaseColor"] = [0.04, 0.04, 0.05, 0.3]
        d["floats"].update({"_EnableMGA": 0, "_EnableNormalMap": 0, "_Metallic": 0, "_Smoothness": 0.9})
    if "_BumpMap" not in d["textures"] and "_NORMALMAP" in d["keywords"]:
        d["keywords"].remove("_NORMALMAP")
        d["floats"]["_EnableNormalMap"] = 0
    if "_MetallicGlossMap" not in d["textures"] and "PINKCORE_MGA" in d["keywords"]:
        d["keywords"].remove("PINKCORE_MGA")
        d["floats"].update({"_EnableMGA": 0, "_Metallic": 0, "_Smoothness": 0.4})
    if "_EmissionMap" in d["textures"]:
        d["keywords"].append("_EMISSION")
        d["floats"]["_EnableEmission"] = 1
        d["colors"]["_EmissionColor"] = [1, 1, 1, 1]
    if m.blend_method in ("CLIP", "HASHED"):
        d.update({"alpha_clip": True, "queue": 2450})
        d["floats"].update({"_EnableAlphaTest": 1, "_Cull": 0})
    elif m.blend_method == "BLEND":
        d.update({"transparent": True, "queue": 3000})
        d["floats"].update({"_Surface": 1, "_ZWrite": 0, "_Cull": 0})
    return d

HEAD = {"eye": "pc_%s_nk_eyes", "brow": "pc_%s_nk_eyebrow", "lash": "pc_%s_nk_eyebrow", "eye_overlay": "pc_%s_nk_tears"}

arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
# a costume's rigid pieces (a veil, a tiara, rings: the manifest's "kind": "static") hang on a bone as children of it, and an
# FBX skeletal mesh has no such thing - the bride's veil stayed in the air where the bind pose had her head (12-06).  Each
# becomes skinned instead: all of it on that bone.
rigid = 0
for ob in [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm and o.parent_type == "BONE" and o.parent_bone]:
    bone = ob.parent_bone
    world = ob.matrix_world.copy()
    ob.parent = None
    ob.matrix_world = world
    vg = ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    for other in list(ob.vertex_groups):
        if other.name != bone:
            ob.vertex_groups.remove(other)
    mod = next((m for m in ob.modifiers if m.type == "ARMATURE"), None) or ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    rigid += 1
print("WARDROBE rigid pieces skinned", rigid)
meshes = [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == arm or any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers))]
names = {}
orig = {}                    # (the blend's own material behind each slot name: its maps)
for ob in meshes:
    for slot in ob.material_slots:
        m = slot.material
        if m is None:
            continue
        want = m.name[3:] if m.name.startswith("HQ_") else HEAD[m.name] % LETTER if m.name in HEAD else m.name
        want = want.split(".")[0]                                    # (Blender's .001 copies)
        # Unreal's FBX import cuts "_skin<N>" off a material's name (an old skin-group convention): pc_a07_hd_skin2 and
        # g13's _skin01 / _skin02 all came in as "pc_a07_hd" / "pc_g13_hd" - a "_" after the number did not stop it.
        # "-skin<N>" keeps the name; import_slice.py reads the game's data under "_skin<N>".
        want = re.sub(r"_skin(\d+)$", r"-skin\1", want, flags=re.I)
        if want not in KNOWN and want.endswith("_mat"):
            # the lenses: the game's "<piece>_Transparent" - the blend's name cut at 63 characters ("..._Transpare_mat")
            base = want[:-4]
            hits = sorted((k for k in KNOWN if "@" not in k and (k == base or k.startswith(base))), key=len)
            if hits:
                want = hits[0]
        orig.setdefault(want, m)
        if want not in names:
            nm = bpy.data.materials.new(want) if m.name != want else m
            if nm.name != want:                                      # (a name taken: take that material)
                nm = bpy.data.materials[want]
            names[want] = nm
        slot.material = names[want]
print("WARDROBE meshes", [o.name for o in meshes], "slots", sorted(names))
own = {}
if KNOWN:
    for want, m in names.items():
        if (want.replace("-skin", "_skin") not in KNOWN or "@" in want) and not want.startswith("pc_%s_nk_" % LETTER):
            d = own_material(want, orig.get(want))
            if d:
                own[want] = d
with open(os.path.join(OUT, "materials.json"), "w", encoding="utf-8") as f:
    json.dump(own, f, ensure_ascii=False, indent=1)
print("WARDROBE own materials", len(own), sorted(own)[:8])

# the game export hangs the armature under an empty turned 90 degrees (Unity's Y up): out of it, its turn put into the bones
# and the meshes, so the armature's own space is the world's (Z up, metres) as the bodies exported from Unity have it
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
for ob in meshes:
    ob.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# metres -> centimetres in the data itself (the FBX's unit scale alone came into Unreal as metres read as centimetres:
# a body 1.6 cm tall, 12-06)
for ob in [arm] + meshes:
    ob.select_set(True)
arm.scale = (100.0, 100.0, 100.0)
for ob in meshes:
    if ob.parent != arm:
        ob.scale = (100.0, 100.0, 100.0)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for n in ("Bip001 Pelvis", "Bip001 L Foot", "Bip001 R Hand"):
    print("WARDROBE bone", n, tuple(round(x, 3) for x in arm.data.bones[n].head_local))

bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
for ob in meshes:
    ob.select_set(True)
bpy.context.view_layer.objects.active = arm
os.makedirs(OUT, exist_ok=True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "female.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
                         apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", add_leaf_bones=False,
                         use_armature_deform_only=False, bake_anim=False, mesh_smooth_type="FACE", use_mesh_modifiers=False,
                         primary_bone_axis="Y", secondary_bone_axis="X")
print("WARDROBE root", arm.name, "bones", len(arm.data.bones), "->", os.path.join(OUT, "female.fbx"))
