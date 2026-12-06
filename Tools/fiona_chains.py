"""Fiona (PCF_005): her swinging chains for the bone springs -> <slice>/fiona_chains.json (Blender 3.6, headless).

    blender -b PCF_005.blend --python Tools/fiona_chains.py -- Import/fiona_s01

The springs take straight chains (each bone the only child of the one before); her hair branches, so a branching bone
is left out (it stays with the head and anchors the chains below it).  Sets: hair, skirt, the chest/back feathers, the
headdress feathers, the arm feathers.  Also the head collider's centre in the head bone's own axes (cm).
"""
import bpy, json, os, sys
OUT = sys.argv[sys.argv.index("--") + 1]
arm = bpy.data.objects["PCF_005_rig"]
B = arm.data.bones
ROOTS = {"hair": ["Fiona_hair_root"], "skirt": ["Outfit005_skirt_root"], "feather": ["Outfit005_spine05_feather_root"],
         "headdress": ["Outfit005_head_root"], "armfeather": ["Outfit005_hand_feather_root_l", "Outfit005_hand_feather_root_r"]}


def chains(root):
    out = []

    def walk(b, path):
        kids = list(b.children)
        if len(kids) == 1:
            walk(kids[0], path + [b.name])
        else:
            out.append(path + [b.name])
            for k in kids:
                walk(k, [])
    for k in root.children:
        walk(k, [])
    return [c for c in out if len(c) >= 2]


sets = {k: [n for r in roots for c in chains(B[r]) for n in c] for k, roots in ROOTS.items()}
# the head's middle: the mean of the head mesh's vertices that the head bone (or the face under it) moves, in head-bone axes
head = B["head"]
face = bpy.data.objects["PCF_005_Face"]
mw = face.matrix_world
pts = [mw @ v.co for v in face.data.vertices]
c = sum(pts, pts[0] * 0) / len(pts)
local = (arm.matrix_world @ head.matrix_local).inverted() @ c
json.dump({"sets": sets, "head_offset": [round(x, 2) for x in local]}, open(os.path.join(OUT, "fiona_chains.json"), "w"), indent=1)
print("CHAINS", {k: len(v) for k, v in sets.items()}, "head_offset", [round(x, 2) for x in local])
