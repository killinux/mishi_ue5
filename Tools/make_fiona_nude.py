"""Mishi UE5: Fiona's own body without her clothes, for the panel's "hide the clothes" in her slice (user 12-06: "fiona的隐藏衣服
的功能也加上").

    python Tools/make_fiona_nude.py          (then: powershell -File Tools/wardrobe_import.ps1 -Only fiona_nude -NoLevels,
                                              and import_slice.py fiona_s01 level)

Her game's base body (the one under every outfit: Vindictus' SM_pc_fiona_basebody with her face and hair, the game export's
Fiona_BaseBody.blend) through Tools/fiona_build.py --body - the same bone names, the same maps as her outfit - into a
wardrobe slice, Import/wardrobe_fiona_nude; its materials as make_fiona_slice.py writes hers (her skin on ROE's skin master).
fiona_s01 gets the list: her outfit, and none.
"""
import importlib.util
import json
import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DST = os.path.join(ROOT, "Import", "wardrobe_fiona_nude")
BLEND = r"E:\game_export\Vindictus\Fiona\blend\Fiona_BaseBody\Fiona_BaseBody.blend"
BLENDER = r"D:\Program Files\blender-3.6.15-windows-x64\blender.exe"
MESH = "/Game/Mishi/wardrobe_fiona_nude/Female/female.female"


def main():
    os.makedirs(DST, exist_ok=True)
    r = subprocess.run([BLENDER, "-b", BLEND, "--python", os.path.join(ROOT, "Tools", "fiona_build.py"), "--", DST, "-", "--body"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("BODY", "MAT", "FBX", "WARN")) or "rror" in l))
    if not os.path.isfile(os.path.join(DST, "female.fbx")):
        raise SystemExit("no female.fbx")

    # her materials as her slice has them (make_fiona_slice.py: skin on ROE's skin master, the brows thickened)
    spec = importlib.util.spec_from_file_location("make_fiona_slice", os.path.join(ROOT, "Tools", "make_fiona_slice.py"))
    mfs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mfs)
    mfs.DST = DST
    skin = set(mfs.SKIN) | {"fiona_body", "fiona_handfoot"}
    with open(os.path.join(ROOT, "Import", "m02_s01", "materials.json"), encoding="utf-8") as f:
        template = next(v for v in json.load(f).values() if v.get("shader") == "ROE/Environment" and "PINKCORE_MGA" in v.get("keywords", []))
    with open(os.path.join(DST, "fiona_materials.json"), encoding="utf-8") as f:
        fiona = json.load(f)
    mats = {}
    for slot, e in fiona.items():
        if slot in mfs.THICKEN:
            e = dict(e, base=mfs.thicken(e["base"], mfs.THICKEN[slot]))
        if slot in skin:
            mats[slot] = mfs.skin(slot, e)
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
        mats[slot] = {"used_by": "female", "shader": "ROE/Environment", "kind": "room", "alpha_clip": bool(e["clip"]),
                      "transparent": False, "queue": 2450 if e["clip"] else 2000, "keywords": kw, "textures": tex, "tiling": {},
                      "colors": {"_BaseColor": [1, 1, 1, 1], "_EmissionColor": [0, 0, 0, 1], "_UVScaleOffset": [1, 1, 0, 0]},
                      "floats": floats}
    with open(os.path.join(DST, "materials.json"), "w", encoding="utf-8") as f:
        json.dump(mats, f, ensure_ascii=False, indent=1)
    with open(os.path.join(DST, "room_instances.json"), "w") as f:
        json.dump({"placements": []}, f)
    with open(os.path.join(DST, "slice.json"), "w", encoding="utf-8") as f:
        json.dump({"kind": "wardrobe", "title": "菲欧娜 · 无（基础身体）", "posture": "", "outfit": "fiona_nude",
                   "female": {"fbx": "female.fbx", "root": "Fiona_BaseBody_rig", "character": "fiona", "ok": True},
                   "male": {"ok": False}, "parts": [], "phases": [], "audio": []}, f, ensure_ascii=False, indent=1)
    print("materials", sorted(mats))

    # her slice: her outfit, or none
    p = os.path.join(ROOT, "Import", "fiona_s01", "slice.json")
    with open(p, encoding="utf-8") as f:
        s = json.load(f)
    s["outfits"] = [{"label": "白色荷叶短裙", "mesh": "", "nude": False}, {"label": "无", "mesh": MESH, "nude": True}]
    with open(p, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    print("fiona_s01 outfits", [o["label"] for o in s["outfits"]])


if __name__ == "__main__":
    main()
