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


def outfits(include_alternate):
    """Keep the stage template's wardrobe out of Fiona's scene."""
    result = [{"label": "白色荷叶短裙", "mesh": "", "nude": False}]
    if include_alternate:
        result.append({"label": "无", "mesh": "/Game/Mishi/wardrobe_fiona_nude/Female/female.female", "nude": True})
    return result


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


# her hair, skirt and feathers (12-06, after "头发和裙子的物理"): bone springs on the chains Tools/fiona_chains.py lists, with
# the numbers tuned on ROE's own (m02's hair, j08's skirt, g05's ribbons).  The colliders on her renamed main bones; ROE's
# glute spheres are left out (their offsets are in Biped axes).
def colliders(head_offset):
    return [{"name": "hips", "a": "Bip001 Pelvis", "ra": 0.105},
            {"name": "thigh_l", "a": "Bip001 L Thigh", "b": "Bip001 L Calf", "ra": 0.08, "rb": 0.055},
            {"name": "thigh_r", "a": "Bip001 R Thigh", "b": "Bip001 R Calf", "ra": 0.08, "rb": 0.055},
            {"name": "calf_l", "a": "Bip001 L Calf", "b": "Bip001 L Foot", "ra": 0.055, "rb": 0.038},
            {"name": "calf_r", "a": "Bip001 R Calf", "b": "Bip001 R Foot", "ra": 0.055, "rb": 0.038},
            {"name": "torso", "a": "spine_02", "b": "Bip001 Spine2", "ra": 0.095, "rb": 0.105},
            {"name": "neck", "a": "Bip001 Neck", "b": "Bip001 Head", "ra": 0.042, "rb": 0.045},
            {"name": "head", "a": "Bip001 Head", "ra": 0.09, "offset_a": head_offset}]


SPRING_KINDS = {
    "hair": {"gravity": 5.0, "damping": 0.05, "radius": 0.015, "restore": 0.18, "attenuation": 0.8, "limit_root": 15.0, "limit_tip": 50.0,
             "inertia": 0.3, "move_limit": 2.0, "world_inertia": 0.3, "world_move_limit": 2.0, "particle_limit": 3.0, "floor": False,
             "wind": 0.8, "colliders": ["head", "neck", "torso"]},
    "skirt": {"gravity": 5.0, "damping": 0.15, "radius": 0.02, "restore": 0.2, "attenuation": 0.8, "limit_root": 5.0, "limit_tip": 35.0,
              "inertia": 0.3, "move_limit": 3.0, "depth_inertia": 0.3, "world_inertia": 0.15, "world_move_limit": 1.0,
              "world_turn_limit": 120.0, "max_distance_root": 0.03, "max_distance_tip": 0.25, "particle_limit": 4.0, "floor": True,
              "wind": 1.0, "panel_gap": 0.12, "colliders": ["hips", "thigh_l", "thigh_r", "calf_l", "calf_r"]},
    "feather": {"gravity": 3.0, "damping": 0.1, "radius": 0.015, "restore": 0.16, "attenuation": 0.8, "limit_root": 10.0, "limit_tip": 45.0,
                "inertia": 0.3, "move_limit": 2.0, "world_inertia": 0.25, "world_move_limit": 1.5, "particle_limit": 3.0, "floor": False,
                "wind": 1.0, "colliders": ["torso", "hips"]},
    # (the headdress and the arm feathers are short and stiff: a flutter, not a swing)
    "headdress": {"gravity": 1.0, "damping": 0.1, "radius": 0.01, "restore": 0.35, "attenuation": 0.8, "limit_root": 6.0, "limit_tip": 20.0,
                  "inertia": 0.3, "move_limit": 2.0, "world_inertia": 0.25, "world_move_limit": 1.5, "particle_limit": 3.0, "floor": False,
                  "wind": 0.6, "colliders": []},
    "armfeather": {"gravity": 2.0, "damping": 0.1, "radius": 0.01, "restore": 0.25, "attenuation": 0.8, "limit_root": 8.0, "limit_tip": 30.0,
                   "inertia": 0.3, "move_limit": 2.0, "world_inertia": 0.25, "world_move_limit": 1.5, "particle_limit": 3.0, "floor": False,
                   "wind": 0.8, "colliders": []},
}


def springs(wind):
    chains = load(os.path.join(DST, "fiona_chains.json"))
    # the head bone in Unreal: the FBX turns Blender's Y round (her face, -Y in Blender, is +Y there); the sphere at the
    # skull's middle - up the bone as far as the face's middle, not forward to the face itself
    head_offset = [chains["head_offset"][0], 0.0, 0.0]
    sets = [dict(SPRING_KINDS[k], kind=k, bones=bones) for k, bones in chains["sets"].items() if bones]
    return {"wind": wind, "colliders": colliders(head_offset), "sets": sets + [BREAST_SPRING]}


# her voice and the sword's sound (12-06, user "加上特效和语音"): the game's own SoundWaves (UE Viewer -sounds -> .wav in
# D:\\vindictus_exports\\fiona_voices), on the swings Tools/fiona_swings.py finds in her clips (the blade's tip fast against
# her pelvis).  Every swing gets the swing sound (the strong one when the blade flies); the hardest swings, a second and more
# apart, her shout just before it; a hurt and a fall theirs at the start.
VOICE_DIR = r"D:\vindictus_exports\fiona_voices\VindictusRoot\Character\Player\Common\Sound"
SOUNDS = {"vo_fiona_attack%02d" % i: "A_Player_Fiona_Voice_Attack%02d" % i for i in range(1, 6)}
SOUNDS.update({"vo_fiona_strong01": "A_Player_Fiona_Voice_Attack_Strong01", "vo_fiona_strong02": "A_Player_Fiona_Voice_Attack_Strong02",
               "vo_fiona_hurt01": "A_Player_Fiona_Voice_Hurt01", "vo_fiona_hurt04": "A_Player_Fiona_Voice_Hurt04",
               "vo_fiona_die01": "A_Player_Fiona_Voice_Die01",
               "sfx_fiona_swing": "A_Weapon_Swing_Metal", "sfx_fiona_swing_strong": "A_Weapon_Swing_Metal_Strong"})
FFMPEG = r"D:\Program Files\ffmpeg\bin\ffmpeg.exe"


def sounds():
    """Copies the sounds into the slice (audio/<name>.ogg, _wav/<name>.wav as Unreal imports them); returns the file names."""
    import subprocess
    out = []
    for name, src in SOUNDS.items():
        wav = os.path.join(VOICE_DIR, src + ".wav")
        if not os.path.isfile(wav):
            print("WARN no sound", wav); continue
        for sub, ext in (("_wav", ".wav"), ("audio", ".ogg")):
            os.makedirs(os.path.join(DST, sub), exist_ok=True)
            dst = os.path.join(DST, sub, name + ext)
            if ext == ".wav":
                shutil.copy2(wav, dst)
            elif not os.path.isfile(dst):
                subprocess.run([FFMPEG, "-v", "error", "-y", "-i", wav, "-c:a", "libvorbis", "-q:a", "6", dst], check=True)
        out.append(name + ".ogg")
    return out


def cues():
    swings = load(os.path.join(DST, "fiona_swings.json"))["clips"]
    shouts = {"skill_01": ["vo_fiona_attack01"], "skill_02": ["vo_fiona_strong01"],
              "skill_03": ["vo_fiona_attack02", "vo_fiona_attack03", "vo_fiona_strong02", "vo_fiona_attack04", "vo_fiona_attack05",
                           "vo_fiona_strong01", "vo_fiona_attack01"]}
    out = {}
    for part, names in shouts.items():
        sw = [s for s in swings[part]["swings"] if s["speed"] >= 12.0]
        c = [{"time": round(max(0.0, s["time"] - 0.06), 3), "kind": "sfx",
              "file": "sfx_fiona_swing_strong.ogg" if s["speed"] >= 50 else "sfx_fiona_swing.ogg", "volume": 0.8} for s in sw]
        last = -9.0
        left = list(names)
        for s in sorted(sw, key=lambda x: x["time"]):
            if left and s["time"] - last >= 1.2:
                c.append({"time": round(max(0.0, s["time"] - 0.12), 3), "kind": "sfx", "file": left.pop(0) + ".ogg", "volume": 1.0})
                last = s["time"]
        out[part] = sorted(c, key=lambda x: x["time"])
    # her sword's trails (Tools/fiona_fx.py bakes them into fx/): from the clip's start, as the effect player keeps time
    for part, action in (("skill_01", "skill1"), ("skill_02", "skill2"), ("skill_03", "skill3"), ("react_01", "react1")):
        out.setdefault(part, []).insert(0, {"time": 0.0, "kind": "fx", "action": action})
    # the hits' weight (12-20 "全做"): at each cut a hit stop and a blow on the picture, her ghosts in her skill's colour
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fiona_fx
    import trail_fx
    actions = {part: name for name, (part, _) in fiona_fx.ACTIONS.items()}
    for part, colour in fiona_fx.GHOST.items():
        extra = trail_fx.hit_cues(fiona_fx.hits(swings[part]), colour) + trail_fx.burst_cues(os.path.join(DST, "fx"), actions[part])
        out[part] = sorted(out.get(part, []) + extra, key=lambda x: x["time"])
    out["hurt"] = [{"time": 0.0, "kind": "sfx", "file": "vo_fiona_hurt04.ogg", "volume": 1.0}]
    out["die"] = [{"time": 0.05, "kind": "sfx", "file": "vo_fiona_die01.ogg", "volume": 1.0}]
    return out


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
        "outfits": outfits(os.path.isfile(os.path.join(ROOT, "Content", "Mishi", "wardrobe_fiona_nude", "Female", "female.uasset"))),
        "female": {"fbx": "female.fbx", "root": "PCF_005_rig", "ok": True,
                   "offset": {"position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]}, "character": "fiona"},
        "effects": "Import/fiona_s01/fx" if os.path.isfile(os.path.join(DST, "fx", "fx_index.json")) else None, "aura": None, "cues": cues(), "shape_tracks": {}, "voices": [], "lines": [], "sfx": [],
        "springs": springs(s["springs"]["wind"]),
        "audio": ([music] if music else []) + sounds(),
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
