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
        "springs": {"wind": s["springs"]["wind"], "colliders": [], "sets": []},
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
