"""Blender 3.6 export for a dressed study visit. Read only the named costume's packed maps."""
import copy
import json
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile

import bpy

dest, letter = sys.argv[sys.argv.index("--") + 1:]
out = Path(dest)
wid = out.name.removeprefix("study_")
if not re.fullmatch(r"[dehilm](?:_[a-z]+)?\d\d", wid) or letter != wid[0] or (
        Path(bpy.data.filepath).name != f"pc_{wid}_hd.blend"):
    raise ValueError("The file must match the selected wardrobe outfit")

out.mkdir(exist_ok=True, parents=True)
tex = out / "textures"
tex.mkdir(exist_ok=True)
for mat in bpy.data.materials:
    mat.name = mat.name.replace(" ", "_")
fbx = runpy.run_path(str(Path(__file__).with_name("wardrobe_export.py")))


def texture(img, slot, name):
    file = f"{name}_{slot.strip('_').lower()}.png"
    with tempfile.TemporaryDirectory(dir=tex) as tmp:
        p = Path(tmp, file)
        packed = img.packed_file
        if packed and (data := packed.data).startswith(b"\x89PNG"):
            p.write_bytes(data)
        else:
            image = img.copy()
            image.file_format = "PNG"
            image.filepath_raw = str(p)
            image.save()
            bpy.data.images.remove(image)
        os.replace(p, tex / file)
    return file


def material(name, mat):
    low = name.lower()
    d = copy.deepcopy(fbx["TEMPLATE"])
    d.update(shader="Mishi/Fabric", keywords=[])
    fl = d["floats"]
    fl.update(_EnableMGA=0, _EnableNormalMap=0, _Metallic=0, _Smoothness=0.3, _Cull=0)
    if "skin" in low:
        # Matte, opaque long underlayer, including gloves and tights. No skin texture or alpha.
        d["colors"]["_BaseColor"] = [0.18, 0.15, 0.27, 1] if letter == "l" else [0.14, 0.20, 0.31, 1]
        return d
    if "tears" in low:
        return d
    face, hair = "_face" in low, "hair" in low
    eye, lash = "_eyes" in low, "eyebrow" in low
    d["shader"] = ("ROE/Eye" if eye else "ROE/Eyebrow" if lash else "ROE/Hair" if hair else
                   "ROE/Skin" if face else "Mishi/StudyOutfit")
    maps = d["textures"]
    for node in mat.node_tree.nodes if mat.use_nodes else ():
        if node.type != "TEX_IMAGE" or node.image is None:
            continue
        tag = node.image.name.lower()
        if "common_detail" in tag:
            continue
        slot = ("_IrisAlbedoTex" if eye else "_BaseMap" if lash or "_alb" in tag else
                "_BumpMap" if "_norm" in tag or "_nrm" in tag else
                ("_OcclusionMaskMap" if hair else "_MetallicGlossMap") if "_mga" in tag else
                "_EmissionMap" if "_emis" in tag else None)
        if slot and slot not in maps:
            maps[slot] = texture(node.image, slot, name)
    if not eye and "_BaseMap" not in maps or eye and "_IrisAlbedoTex" not in maps:
        raise ValueError(f"No packed color map for {wid}/{name}")
    if "_BumpMap" in maps:
        fl.update(_EnableNormalMap=1, _BumpScale=0.65)
        d["keywords"].append("_NORMALMAP")
    if "_MetallicGlossMap" in maps:
        fl.update(_EnableMGA=1, _Metallic=0.68, _Smoothness=0.65)
        d["keywords"].append("PINKCORE_MGA")
    if "_EmissionMap" in maps:
        fl.update(_EnableEmission=1)
        d["colors"]["_EmissionColor"] = [0.35, 0.35, 0.35, 1]
        d["keywords"].append("_EMISSION")
    if mat.blend_method != "OPAQUE" and not face:
        d.update(alpha_clip=True, queue=2450)
        fl.update(_EnableAlphaTest=1, _Cutoff=0.36)
    return d


materials = {name: material(name, mat) for name, mat in fbx["orig"].items()}
if not any("skin" in n.lower() for n in materials) or not any(
        m["shader"] == "Mishi/StudyOutfit" for m in materials.values()):
    raise ValueError("Costume or underlayer missing. Check this outfit manually.")
(out / "materials.json").write_text(json.dumps(materials, indent=1), encoding="utf8")
