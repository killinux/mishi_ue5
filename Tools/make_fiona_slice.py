"""Mishi UE5: Fiona (Vindictus: Defying Fate, PCF_005) as a battle showcase on the castle roof (s01) - the slice files.

    python Tools/make_fiona_slice.py            (after Tools/fiona_build.py has written Import/fiona_s01/female.fbx, anims/, textures/)

The room, sky, lights and camera are m02_s01's (the same stage); her materials are written as the stage's own kind
(ROE/Environment: base, normal, MGA) so the lit / masked masters draw them; parts = her own client animations.
"""
import json
import os
import shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "Import", "m02_s01")
DST = os.path.join(ROOT, "Import", "fiona_s01")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# her skin (user 12-05: "皮肤"): ROE's skin master (subsurface, the tiled relief sized by the UV, sweat) instead of the plain lit one.
# Her game gives the skin a colour and a normal map only; the master's MGAC mask (G gloss, B occlusion) is made flat.
SKIN = {"fiona_face", "fiona_hand", "fiona_upper", "fiona_lower", "fiona_fiona_lower"}
SKIN_GLOSS = 0.48


def skin(slot, e):
    from PIL import Image
    mask = slot + "_mgac.png"
    Image.new("RGBA", (64, 64), (0, int(round(SKIN_GLOSS * 255)), 255, 255)).save(os.path.join(DST, "textures", mask))
    tex = {"_BaseMap": e["base"], "_MetallicGlossMap": mask}
    if e.get("normal"):
        tex["_BumpMap"] = e["normal"]
    return {"used_by": "female", "shader": "ROE/Skin", "kind": "skin", "alpha_clip": False, "transparent": False, "queue": 2000,
            "keywords": ["_NORMALMAP"], "textures": tex, "tiling": {}, "colors": {"_BaseColor": [1, 1, 1, 1]},
            "floats": {"_Smoothness": 0.85, "_OcclusionStrength": 0.7, "_BumpScale": 1.0}}


# her brows (user 12-05: "没有眉毛"): cards of single hairs ~2 px wide at 1024 - the game draws them soft (dithered, TAA);
# through our hard alpha cut they are gone past arm's length.  The hairs are drawn thicker (a max filter, then a soft edge).
THICKEN = {"fiona_brows": 5}


def thicken(name, px):
    from PIL import Image, ImageFilter
    im = Image.open(os.path.join(DST, "textures", name)).convert("RGBA")
    r, g, b, a = im.split()
    a2 = a.filter(ImageFilter.MaxFilter(px)).filter(ImageFilter.GaussianBlur(1.0))
    # the colour spread out under the wider hairs (the strands' own dark brown, not the black around them)
    rgb = Image.composite(Image.merge("RGB", (r, g, b)), Image.new("RGB", im.size, (34, 21, 15)), a.point(lambda v: 255 if v > 50 else 0))
    out = name.replace(".png", "_thick.png")
    Image.merge("RGBA", rgb.split() + (a2,)).save(os.path.join(DST, "textures", out))
    return out


# her breasts (user 12-05: "互动也没有乳摇"): the game moves them by physics at run time (their clip tracks are made for another
# rest frame and are dropped - fiona_build.py); here a bone spring on each breast's physics chain does it: stiff, hardly any
# gravity (the chain points forward), the body's motion felt in full.
BREAST_SPRING = {
    "kind": "breast", "gravity": 1.0, "damping": 0.06, "radius": 0.03, "restore": 0.14, "attenuation": 0.9,
    "limit_root": 10.0, "limit_tip": 18.0, "inertia": 1.0, "move_limit": 3.0, "world_inertia": 0.4, "world_move_limit": 2.0,
    "particle_limit": 3.0, "floor": False, "wind": 0.0, "colliders": [],
    "bones": ["breast_physics_%02d_%s" % (i, s) for s in "lr" for i in (1, 2, 3, 4)],
}


def main():
    s = load(os.path.join(SRC, "slice.json"))
    mats = load(os.path.join(SRC, "materials.json"))
    fiona = load(os.path.join(DST, "fiona_materials.json"))
    lengths = load(os.path.join(DST, "anims", "lengths.json"))

    # the stage: its files as they are
    for f in ("room.fbx", "room_meshes.fbx", "room_instances.json", "sky.json", "sky_longlat.png"):
        shutil.copy2(os.path.join(SRC, f), os.path.join(DST, f))
    keep = {k: v for k, v in mats.items() if v.get("used_by") in ("room", "sky")}
    os.makedirs(os.path.join(DST, "textures"), exist_ok=True)
    for v in keep.values():
        for f in v.get("textures", {}).values():
            src = os.path.join(SRC, "textures", f)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(DST, "textures", f))

    # her materials, as the stage's kind
    template = next(v for v in mats.values() if v.get("shader") == "ROE/Environment" and "PINKCORE_MGA" in v.get("keywords", []))
    for slot, e in fiona.items():
        if slot in THICKEN:
            e = dict(e, base=thicken(e["base"], THICKEN[slot]))
        if slot in SKIN:
            keep[slot] = skin(slot, e)
            continue
        tex = {"_BaseMap": e["base"]}
        kw = ["PINKCORE_MGA"]
        if e.get("normal"):
            tex["_BumpMap"] = e["normal"]
            kw.append("_NORMALMAP")
        if e.get("mga"):
            tex["_MetallicGlossMap"] = e["mga"]
        floats = dict(template.get("floats", {}))
        floats.update({"_BumpScale": 1.0, "_Cutoff": 0.4, "_AlphaClip": 1.0 if e["clip"] else 0.0, "_Surface": 0.0})
        if not e.get("mga"):
            floats.update({"_Metallic": 0.0, "_Smoothness": 0.35})
        keep[slot] = {"used_by": "female", "shader": "ROE/Environment", "kind": "room", "alpha_clip": bool(e["clip"]),
                      "transparent": False, "queue": 2450 if e["clip"] else 2000, "keywords": kw, "textures": tex, "tiling": {},
                      "colors": {"_BaseColor": [1, 1, 1, 1], "_EmissionColor": [0, 0, 0, 1], "_UVScaleOffset": [1, 1, 0, 0]},
                      "floats": floats}
    with open(os.path.join(DST, "materials.json"), "w", encoding="utf-8") as f:
        json.dump(keep, f, ensure_ascii=False, indent=1)

    # the music only (no voices or skill sounds of hers here)
    music = (s.get("music") or {}).get("file")
    if music:
        for sub in ("audio", "_wav"):
            src = os.path.join(SRC, sub, music)
            if os.path.isfile(src):
                os.makedirs(os.path.join(DST, sub), exist_ok=True)
                shutil.copy2(src, os.path.join(DST, sub, music))

    s.update({
        "posture": "fiona_s01", "title": "菲欧娜 · 白色荷叶短裙（PCF_005）", "outfit": "fiona", "scene": "fiona", "room": "s01",
        "female": {"fbx": "female.fbx", "root": "PCF_005_rig", "ok": True,
                   "offset": {"position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]}, "character": "fiona"},
        "effects": None, "aura": None, "cues": {}, "shape_tracks": {}, "voices": [], "lines": [], "sfx": [],
        "springs": {"wind": s["springs"]["wind"], "colliders": [], "sets": [BREAST_SPRING]},
        "audio": [music] if music else [],
    })
    for p in s["parts"]:
        clip = p["female_clip"]
        clip = {"recat_01": "react_01", "recat_02": "react_02"}.get(clip, clip)
        p["female_clip"] = clip
        p["female_fx"] = None
        if clip in lengths:
            p["duration"] = lengths[clip] if clip != "rip" else 0.33334
    with open(os.path.join(DST, "slice.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    print("fiona_s01: %d materials (%d hers), parts %s" % (len(keep), len(fiona), [(p["name"], p["female_clip"], p["duration"]) for p in s["parts"]]))


if __name__ == "__main__":
    main()
