"""Mishi UE5: Tifa (FINAL FANTASY VII REMAKE, PC0002_00) as a battle showcase on the castle roof (s01) - the slice files, and
her nude body as an outfit to switch to (user 12-19: "把最终幻想7中的tifa的战斗场面也加进来" -> Remake, standard outfit + nude).

    python Tools/make_tifa_slice.py [--no-nude]

Runs Tools/tifa_build.py (Blender) when its output is missing: Import/tifa_s01 from the archived standard blend + her battle
clips (UE Viewer .psa in _work/tifa_src), Import/wardrobe_tifa_nude from the Nexus #661 "Nude Natural" blend (--body).
The room, sky, lights and camera are m02_s01's (the same stage, as Fiona's); her materials are written as the stage's own kind
(ROE/Environment: base, normal) so the lit / masked masters draw them, her skin on ROE's skin master; parts = her own battle
clips; springs on her physics chains (hair, skirt, breasts, suspenders, belt, earrings - the game simulates them at run time).
Then: import_slice.py wardrobe_tifa_nude textures bodies materials, import_slice.py tifa_s01 (all), shots.
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "Import", "m02_s01")
DST = os.path.join(ROOT, "Import", "tifa_s01")
NUDE_DST = os.path.join(ROOT, "Import", "wardrobe_tifa_nude")
BLENDER = r"D:\Program Files\blender-3.6.15-windows-x64\blender.exe"
BLEND = r"E:\game_export\FF7Remake\Tifa\blend\PC0002_00_Tifa_Standard\PC0002_00_Tifa_Standard.blend"
NUDE_BLEND = r"E:\game_export\FF7Remake\Tifa\blend\Tifa_Mod_Natural\Tifa_Mod_Natural.blend"
PSA = os.path.join(ROOT, "_work", "tifa_src")
NUDE_MESH = "/Game/Mishi/wardrobe_tifa_nude/Female/female.female"
TITLE = "蒂法 · 标准服装（FF7 重制版）"
SKIN = {"tifa_skin", "tifa_face", "tifa_skin_nude", "tifa_face_nude"}
SKIN_GLOSS = 0.45


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build(blend, out, body):
    if os.path.isfile(os.path.join(out, "female.fbx")) and os.path.isfile(os.path.join(out, "tifa_materials.json")):
        return
    os.makedirs(out, exist_ok=True)
    args = [BLENDER, "-b", "--factory-startup", blend, "--python", os.path.join(ROOT, "Tools", "tifa_build.py"), "--", out,
            "-" if body else PSA] + (["--body"] if body else [])
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("ARM", "GLOVE", "CLIP", "MAT", "FBX female", "WARN", "DONE")) or "rror" in l))
    if not os.path.isfile(os.path.join(out, "female.fbx")):
        raise SystemExit("tifa_build.py wrote no female.fbx in " + out)


def skin(dst, slot, e):
    from PIL import Image
    mask = slot + "_mgac.png"
    Image.new("RGBA", (64, 64), (0, int(round(SKIN_GLOSS * 255)), 255, 255)).save(os.path.join(dst, "textures", mask))
    tex = {"_BaseMap": e["base"], "_MetallicGlossMap": mask}
    if e.get("normal"):
        tex["_BumpMap"] = e["normal"]
    return {"used_by": "female", "shader": "ROE/Skin", "kind": "skin", "alpha_clip": False, "transparent": False, "queue": 2000,
            "keywords": ["_NORMALMAP"], "textures": tex, "tiling": {}, "colors": {"_BaseColor": [1, 1, 1, 1]},
            "floats": {"_Smoothness": 0.85, "_OcclusionStrength": 0.7, "_BumpScale": 1.0}}


def materials(dst, template):
    out = {}
    for slot, e in load(os.path.join(dst, "tifa_materials.json")).items():
        if slot in SKIN:
            out[slot] = skin(dst, slot, e)
            continue
        tex = {"_BaseMap": e["base"]}
        kw = ["PINKCORE_MGA"]
        if e.get("normal"):
            tex["_BumpMap"] = e["normal"]
            kw.append("_NORMALMAP")
        floats = dict(template.get("floats", {}))
        floats.update({"_BumpScale": 1.0, "_Cutoff": 0.4, "_AlphaClip": 1.0 if e["clip"] else 0.0, "_Surface": 0.0,
                       "_Metallic": 0.0, "_Smoothness": 0.35})
        out[slot] = {"used_by": "female", "shader": "ROE/Environment", "kind": "room", "alpha_clip": bool(e["clip"]),
                     "transparent": False, "queue": 2450 if e["clip"] else 2000, "keywords": kw, "textures": tex, "tiling": {},
                     "colors": {"_BaseColor": [1, 1, 1, 1], "_EmissionColor": [0, 0, 0, 1], "_UVScaleOffset": [1, 1, 0, 0]},
                     "floats": floats}
    return out


# ------------------------------------------------------------------ springs: her physics chains (tifa_build keeps them at the bind pose)
COLLIDERS = [{"name": "hips", "a": "Bip001 Pelvis", "ra": 0.11},
             {"name": "thigh_l", "a": "Bip001 L Thigh", "b": "Bip001 L Calf", "ra": 0.085, "rb": 0.055},
             {"name": "thigh_r", "a": "Bip001 R Thigh", "b": "Bip001 R Calf", "ra": 0.085, "rb": 0.055},
             {"name": "calf_l", "a": "Bip001 L Calf", "b": "Bip001 L Foot", "ra": 0.055, "rb": 0.038},
             {"name": "calf_r", "a": "Bip001 R Calf", "b": "Bip001 R Foot", "ra": 0.055, "rb": 0.038},
             {"name": "torso", "a": "C_Spine_a", "b": "Bip001 Spine2", "ra": 0.10, "rb": 0.11},
             {"name": "neck", "a": "Bip001 Neck", "b": "Bip001 Head", "ra": 0.045, "rb": 0.05},
             {"name": "head", "a": "Bip001 Head", "ra": 0.10}]
BASE = {"radius": 0.015, "attenuation": 0.8, "inertia": 0.3, "move_limit": 2.0, "world_inertia": 0.3, "world_move_limit": 2.0,
        "particle_limit": 3.0, "floor": False}
KINDS = {   # the numbers of Fiona's (tuned on ROE's own: m02's hair, j08's skirt, g05's ribbons)
    # (her hair reaches the small of her back: the hips too, or it swung into them - 12-19)
    "hair": dict(BASE, gravity=5.0, damping=0.08, restore=0.15, limit_root=15.0, limit_tip=55.0, wind=0.8,
                 colliders=["head", "neck", "torso", "hips"]),
    # her skirt is short: 10 chains of 3 bones (~15 cm) hung on the waistband, the swing all in the first joint - ROE's long
    # skirts' numbers (root 5 deg, restore 0.2) held it stiff (user 12-19: "tifa的裙子似乎没有物理")
    "skirt": dict(BASE, gravity=6.0, damping=0.08, radius=0.02, restore=0.08, limit_root=30.0, limit_tip=50.0, move_limit=3.0,
                  inertia=0.6, depth_inertia=0.5, world_inertia=0.6, world_move_limit=2.0, world_turn_limit=180.0,
                  max_distance_root=0.05, max_distance_tip=0.30, particle_limit=4.0, floor=True, wind=1.2, panel_gap=0.12,
                  colliders=["hips", "thigh_l", "thigh_r", "calf_l", "calf_r"]),
    "breast": dict(BASE, gravity=1.0, damping=0.06, radius=0.03, restore=0.14, attenuation=0.9, limit_root=10.0, limit_tip=18.0,
                   inertia=1.0, move_limit=3.0, world_inertia=0.4, world_move_limit=2.0, wind=0.0, colliders=[]),
    # (the suspenders and the belt's straps lie on her: a little give, no swing)
    "strap": dict(BASE, gravity=1.0, damping=0.15, radius=0.01, restore=0.45, limit_root=4.0, limit_tip=12.0, wind=0.3, colliders=["torso", "hips"]),
    "earring": dict(BASE, gravity=4.0, damping=0.08, radius=0.005, restore=0.2, limit_root=20.0, limit_tip=40.0, wind=0.5, colliders=[]),
}
CHAIN_KIND = {"Hair": "hair", "Skirt": "skirt", "Breast": "breast", "Suspender": "strap", "Belt": "strap", "Earring": "earring"}


def springs(wind):
    """The _Phy bones of her skeleton (tifa_build.py lists them in tifa_bones.json), by chain kind."""
    bones = load(os.path.join(DST, "tifa_bones.json"))
    sets = {}
    for b in bones:
        if not b.endswith("_Phy"):
            continue
        kind = next((k for word, k in CHAIN_KIND.items() if word in b), None)
        if kind:
            sets.setdefault(kind, []).append(b)
    return {"wind": wind, "colliders": COLLIDERS, "sets": [dict(KINDS[k], kind=k, bones=v) for k, v in sets.items()]}


def main():
    build(BLEND, DST, False)
    s = load(os.path.join(SRC, "slice.json"))
    mats = load(os.path.join(SRC, "materials.json"))
    lengths = load(os.path.join(DST, "anims", "lengths.json"))
    template = next(v for v in mats.values() if v.get("shader") == "ROE/Environment" and "PINKCORE_MGA" in v.get("keywords", []))

    # the stage: its files as they are
    for f in ("room.fbx", "room_meshes.fbx", "room_instances.json", "sky.json", "sky_longlat.png"):
        shutil.copy2(os.path.join(SRC, f), os.path.join(DST, f))
    keep = {k: v for k, v in mats.items() if v.get("used_by") in ("room", "sky")}
    for v in keep.values():
        for f in v.get("textures", {}).values():
            src = os.path.join(SRC, "textures", f)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(DST, "textures", f))
    keep.update(materials(DST, template))
    with open(os.path.join(DST, "materials.json"), "w", encoding="utf-8") as f:
        json.dump(keep, f, ensure_ascii=False, indent=1)

    # the music only (no voices or skill sounds of hers yet)
    music = (s.get("music") or {}).get("file")
    if music:
        for sub in ("audio", "_wav"):
            src = os.path.join(SRC, sub, music)
            if os.path.isfile(src):
                os.makedirs(os.path.join(DST, sub), exist_ok=True)
                shutil.copy2(src, os.path.join(DST, sub, music))

    s.update({
        "posture": "tifa_s01", "title": TITLE, "outfit": "tifa", "scene": "tifa", "room": "s01",
        # turned half round (Unity's y up): the FF7 skeleton faces +X where ROE's and Fiona's look the other way - without it
        # she stood with her back to the showcase's front camera (12-19)
        "female": {"fbx": "female.fbx", "root": "PC0002_00", "ok": True,
                   "offset": {"position": [0, 0, 0], "rotation": [0, 1, 0, 0], "scale": [1, 1, 1]}, "character": "tifa"},
        "effects": None, "aura": None, "cues": {}, "shape_tracks": {}, "voices": [], "lines": [], "sfx": [],
        "springs": springs(s["springs"]["wind"]),
        "audio": [music] if music else [],
    })
    # the skill camera (user 12-19 picked it from the list of what is still rough): ROE's own cue - the game's battle camera
    # 4.27 m behind the unit, fov 40 - for as long as each of her skills lasts ("ours": not from her game's timeline)
    for part in ("skill_01", "skill_02", "skill_03"):
        s["cues"][part] = [{"time": 0.0, "kind": "camera", "duration": round(lengths[part] - 0.3, 2), "fov": 40.0,
                            "position": [0.0, 1.9, -5.8], "rotation": [0.025736, 0.0, 0.0, 0.999669], "ours": True}]
        # (further back and higher than ROE's 4.27 m / 1.42 m: her flying kicks went off the top of the picture)
    for p in s["parts"]:
        clip = {"recat_01": "react_01", "recat_02": "react_02"}.get(p["female_clip"], p["female_clip"])
        p["female_clip"] = clip
        p["female_fx"] = None
        if clip in lengths:
            p["duration"] = lengths[clip] if clip != "rip" else 0.33334

    # her nude body (Nexus #661, her gloves on): a wardrobe slice of its own, the outfit list her suit + it
    if "--no-nude" not in sys.argv:
        build(NUDE_BLEND, NUDE_DST, True)
        nm = materials(NUDE_DST, template)
        with open(os.path.join(NUDE_DST, "materials.json"), "w", encoding="utf-8") as f:
            json.dump(nm, f, ensure_ascii=False, indent=1)
        with open(os.path.join(NUDE_DST, "room_instances.json"), "w") as f:
            json.dump({"placements": []}, f)
        with open(os.path.join(NUDE_DST, "slice.json"), "w", encoding="utf-8") as f:
            json.dump({"kind": "wardrobe", "title": "蒂法 · 无", "posture": "", "outfit": "tifa_nude",
                       "female": {"fbx": "female.fbx", "root": "PC0002_00", "character": "tifa", "ok": True},
                       "male": {"ok": False}, "parts": [], "phases": [], "audio": []}, f, ensure_ascii=False, indent=1)
        print("wardrobe_tifa_nude: materials", sorted(nm))
    # (always written: the stage's slice brings m02's own list along)
    s["outfits"] = [{"label": "标准服装", "mesh": "", "nude": False}]
    if os.path.isfile(os.path.join(NUDE_DST, "female.fbx")):
        s["outfits"].append({"label": "无", "mesh": NUDE_MESH, "nude": True})
    with open(os.path.join(DST, "slice.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    print("tifa_s01: %d materials, springs %s, parts %s" % (len(keep), [(x["kind"], len(x["bones"])) for x in s["springs"]["sets"]],
                                                           [(p["name"], p["female_clip"], p["duration"]) for p in s["parts"]]))


if __name__ == "__main__":
    main()
