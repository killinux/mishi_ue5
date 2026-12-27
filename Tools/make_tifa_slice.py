"""Mishi UE5: Tifa (FINAL FANTASY VII REMAKE, PC0002_00) as a battle showcase on the castle roof (s01) - the slice files, and
her nude body as an outfit to switch to (user 12-19: "把最终幻想7中的tifa的战斗场面也加进来" -> Remake, standard outfit + nude).

    python Tools/make_tifa_slice.py [--no-nude]

Runs Tools/tifa_build.py (Blender) when its output is missing: Import/tifa_s01 from the archived standard blend + her battle
clips (UE Viewer .psa in _work/tifa_src), Import/wardrobe_tifa_nude from the Nexus #661 "Nude Natural" blend (--body).
The room, sky, lights and camera are m02_s01's (the same stage, as Fiona's); her materials are written as the stage's own kind
(ROE/Environment: base, normal + the game's own surface maps) so the lit / masked masters draw them, her skin on ROE's skin
master; parts = her own battle clips; springs on her physics chains (hair, skirt, breasts, suspenders, belt, earrings - the
game simulates them at run time).  Her sounds are her game's: the clips' own notifies (when which sound, which voice, which
camera shake) over its SEAD banks (sound_cues, Tools/ff7r_sound.py), her voice in Japanese and English (the game's V switch);
her strikes' trails Tools/tifa_fx.py bakes (after tifa_build.py's tifa_strikes.json).
Then: import_slice.py wardrobe_tifa_nude textures bodies materials, import_slice.py tifa_s01 (all), shots.
"""
import glob
import json
import os
import re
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
SKIN_GLOSS = 0.45                    # (where the game has no surface maps for a skin)
# The game's own surface maps beside the colour and the normal (the archived blends carry only C, N and A): <stem>_M =
# metallic (R), roughness (G), cavity (B: the pores, a nostril - the head's only); <stem>_O = ambient occlusion (the head's
# only: the others are drawn on the meshes' second UV set - same_layout).  Without
# them her skin had one roughness all over and no occlusion: an evenly shiny, flat face in close-up (12-20, D3).  UE Viewer
# exports them from the game's pak (umodel -export -png .../PC0002_00_Tifa_Standard/Texture/PC0002_00_<part>_M.uasset, the
# glove's under Weapon/WE0002_00_Tifa_LeatherGlove) into _work/tifa_src/tex_base; the nude mod's own (#661: 8K M maps of
# its own layout, a white BodyB_O) into tex_mod from its pak alone (-path=...\Paks\~mods).  Her nude body takes them as the
# game does with the mod in: the mod's where it has one, else the game's.  Her face is the game's face in both (the mod's
# Head_C is it four times larger, layout the same): the game's Head_M, whose cavity the mod's copy lost.
TEX_BASE = os.path.join(ROOT, "_work", "tifa_src", "tex_base")
TEX_MOD = os.path.join(ROOT, "_work", "tifa_src", "tex_mod")
GAME_FIRST = {"PC0002_00_Head"}
NO_SURFACE = {"tifa_eye", "tifa_mouth", "tifa_eyelash", "tifa_materia"}   # (no maps of their own in the game, or not these)
SKIN_GLOSS_BOOST = 1.12              # the skin master's GlossBoost: roughness = 1 - gloss x Smoothness x it


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def game_map(dirs, name):
    for d in dirs:
        hit = glob.glob(os.path.join(d, "**", name), recursive=True)
        if hit:
            return hit[0]
    return None


def same_layout(a, b):
    """Do two maps lie on one UV layout?  The correlation of their edges at 256 px: 0.3-0.7 for the same layout (a colour map
    and its _M), ~0 for another (12-20: every _O but the head's is drawn on the meshes' SECOND UV set - laid over the first,
    the belly took a buckle's shadow)."""
    import numpy as np
    from PIL import Image, ImageFilter

    def edges(p):
        x = np.asarray(Image.open(p).convert("L").resize((256, 256), Image.BOX).filter(ImageFilter.FIND_EDGES), np.float32)
        return (x - x.mean()) / (x.std() + 1e-6)
    return float((edges(a) * edges(b)).mean()) > 0.15


def surface_mask(dst, slot, e, dirs, skin):
    """<slot>_mga.png from the game's _M and _O in the masters' convention (R metallic, G gloss = 1 - roughness, B occlusion -
    a skin's with the head's cavity in it); None where the game has none."""
    from PIL import Image, ImageChops, ImageOps
    if slot in NO_SURFACE or "base" not in e.get("images", {}):
        return None
    stem = re.sub(r"_[A-Z]+\.png$", "", e["images"]["base"])          # PC0002_00_BodyB_C.png -> PC0002_00_BodyB
    order = [TEX_BASE] + [d for d in dirs if d != TEX_BASE] if stem in GAME_FIRST else dirs
    m = game_map(order, stem + "_M.png")
    if not m:
        return None
    o = game_map(order, stem + "_O.png")
    if o and not same_layout(os.path.join(dst, "textures", e["base"]), o):
        o = None
    M = Image.open(m).convert("RGB")
    size = min(M.size[0], 4096)
    if M.size[0] != size:
        M = M.resize((size, size), Image.BOX)
    O = Image.open(o).convert("L").resize((size, size), Image.BILINEAR) if o else Image.new("L", (size, size), 255)
    r, g, b = M.split()
    metal = Image.new("L", (size, size), 0) if skin else r
    occ = ImageChops.multiply(O, b) if skin else O
    name = slot + "_mga.png"
    Image.merge("RGBA", (metal, ImageOps.invert(g), occ, Image.new("L", (size, size), 255))).save(os.path.join(dst, "textures", name))
    print("  %-18s surface maps %s + %s (%d px)" % (slot, os.path.basename(m), os.path.basename(o) if o else "no occlusion (none on this layout)", size))
    return name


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


def skin(dst, slot, e, mask):
    from PIL import Image
    floats = {"_Smoothness": 0.85, "_OcclusionStrength": 0.7, "_BumpScale": 1.0}
    if mask:
        # (the game's roughness as it is: gloss x Smoothness x the master's boost = 1 - roughness; its occlusion whole)
        floats.update({"_Smoothness": round(1.0 / SKIN_GLOSS_BOOST, 4), "_OcclusionStrength": 1.0})
    else:
        mask = slot + "_mgac.png"
        Image.new("RGBA", (64, 64), (0, int(round(SKIN_GLOSS * 255)), 255, 255)).save(os.path.join(dst, "textures", mask))
    tex = {"_BaseMap": e["base"], "_MetallicGlossMap": mask}
    if e.get("normal"):
        tex["_BumpMap"] = e["normal"]
    return {"used_by": "female", "shader": "ROE/Skin", "kind": "skin", "alpha_clip": False, "transparent": False, "queue": 2000,
            "keywords": ["_NORMALMAP"], "textures": tex, "tiling": {}, "colors": {"_BaseColor": [1, 1, 1, 1]}, "floats": floats}


def materials(dst, template, dirs):
    out = {}
    for slot, e in load(os.path.join(dst, "tifa_materials.json")).items():
        mask = surface_mask(dst, slot, e, dirs, slot in SKIN)
        if slot in SKIN:
            out[slot] = skin(dst, slot, e, mask)
            continue
        tex = {"_BaseMap": e["base"]}
        kw = ["PINKCORE_MGA"]
        if e.get("normal"):
            tex["_BumpMap"] = e["normal"]
            kw.append("_NORMALMAP")
        floats = dict(template.get("floats", {}))
        floats.update({"_BumpScale": 1.0, "_Cutoff": 0.4, "_AlphaClip": 1.0 if e["clip"] else 0.0, "_Surface": 0.0,
                       "_Metallic": 0.0, "_Smoothness": 0.35})
        if mask:
            tex["_MetallicGlossMap"] = mask
            floats.update({"_Metallic": 1.0, "_Smoothness": 1.0, "_OcclusionStrength": 1.0})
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


# ------------------------------------------------------------------ her sounds and strikes (12-20, D1: "技能没有声音和特效")
# The game's own: her clips' notifies say when it plays which character sound, which voice and which camera shake
# (Tools/ff7r_sound.py anim_notifies); the sounds are its SEAD banks decoded (ff7r_sound.py bank), a voice an alias of her
# voice table (ff7r_sound.py alias: the game picks one of its lines at random - here they take turns).  UE Viewer -save
# brings the packages out of the pak as they are (PACKAGES -> _work/tifa_src/sound_raw, anim_raw).
UMODEL = r"E:\tools\umodel_ff7remake\umodel_FFVII_intergrade_v8.exe"
AES = r"E:\tools\umodel_ff7remake\_keys\ff7remake_aes.txt"
PAKS = r"D:\Program Files (x86)\Steam\steamapps\common\FINAL FANTASY VII REMAKE\End\Content\Paks"
GAME = "/End/Content/GameContents/"
WORK = os.path.join(ROOT, "_work", "tifa_src")
BANKS = {"se": "Sound/SE/Character/Player/SE_PC0002_00_Tifa", "se_glove": "Sound/SE/Character/Weapon/SE_WE0002_00_LeatherGlove",
         "vo_jp": "Sound/Voice/JP/Character/Player/VO_PC0002_00_Tifa", "vo_us": "Sound/Voice/US/Character/Player/VO_PC0002_00_Tifa"}
ALIAS = "Sound/Config/AliasSetting/VO_PC0002_00_Tifa"
ANIMS = {"skill_01": ["B_AtkBurst04_0"], "skill_02": ["B_AtkLimit01_0"], "skill_03": ["B_AtkLimit02_0"], "react_01": ["B_Win01"],
         "react_02": ["B_Vision01_0"], "hurt": ["B_DmgF01"], "die": ["B_Die01_0", "B_Die01_1"]}     # (tifa_build.py's CLIPS)
# what the battle system says, not a clip: her victory line as she strikes the pose
SAID = {"react_01": [(0.4, "Victory_01_Self")]}
FX_ACTIONS = {"skill_01": "skill1", "skill_02": "skill2", "skill_03": "skill3", "react_02": "react2"}     # Tools/tifa_fx.py
SFX_VOLUME, VOICE_VOLUME = 0.8, 0.5        # (her voice bank is 6 dB above ROE's lines: -16 against -23 dB RMS)


def game_packages():
    """UE Viewer -save: the sound banks, the voice table and her clips' packages, raw (once)."""
    want = [(os.path.join(WORK, "sound_raw"), GAME + p + ".uasset") for p in list(BANKS.values()) + [ALIAS]]
    want += [(os.path.join(WORK, "anim_raw"), GAME + "Motion/Player/PC0002_Tifa/Battle00/%s.uasset" % a) for v in ANIMS.values() for a in v]
    for out, pkg in want:
        if os.path.isfile(os.path.join(out, pkg.lstrip("/").replace("/", os.sep))):
            continue
        subprocess.run([UMODEL, "-game=ue4.18", "-aes=@" + AES, "-path=" + PAKS, "-save", "-out=" + out, pkg], capture_output=True)


def raw(folder, pkg):
    return os.path.join(WORK, folder, GAME.lstrip("/").replace("/", os.sep), pkg.replace("/", os.sep))


def psa_seconds(name):
    """A clip's length as tifa_build.py lays the next one after it: its frame count at the game's 30 fps (the .psa's
    ANIMINFO: name, group, then ints and floats - NumRawFrames the last)."""
    import struct
    path = next(iter(glob.glob(os.path.join(WORK, "**", name + ".psa"), recursive=True)), None)
    if not path:
        return 0.0
    d = open(path, "rb").read()
    i = d.find(b"ANIMINFO")
    size, count = struct.unpack("<ii", d[i + 24:i + 32])
    rec = d[i + 32:i + 32 + size]
    return struct.unpack("<i", rec[size - 4:size])[0] / 30.0


def sound_cues(lengths):
    """{part: [cue]} and the sound files they play (copied into the slice: audio/<file>.ogg, _wav/<file>.wav)."""
    sys.path.insert(0, os.path.join(ROOT, "Tools"))
    import ff7r_sound
    game_packages()
    for folder, pkg in BANKS.items():
        if not os.path.isdir(os.path.join(WORK, folder)):
            ff7r_sound.bank(raw("sound_raw", pkg) + ".uexp", os.path.join(WORK, folder))
    alias_json = os.path.join(WORK, "vo_alias.json")
    if not os.path.isfile(alias_json):
        ff7r_sound.alias(raw("sound_raw", ALIAS) + ".uasset", alias_json)
    aliases = load(alias_json)
    # (vib_*: the pad's rumble, a waveform for the motors - not to be heard)
    have = {f[:-4]: os.path.join(WORK, d, f) for d in ("se", "se_glove") for f in os.listdir(os.path.join(WORK, d))
            if f.endswith(".wav") and not f.startswith("vib_")}
    voices = {d: {f[:-4] for f in os.listdir(os.path.join(WORK, d)) if f.endswith(".wav")} for d in ("vo_jp", "vo_us")}
    known = set(have) | voices["vo_jp"] | set(aliases)
    turn = {}
    files = {}
    cues = {}

    def voice(name):
        """An alias -> its next line (taking turns; her battle lines bt003_* before the ones of a scene - Atk_Limit_04 holds
        one of her "fight the Shinra" openers too); a line by its own name as it is."""
        if name in aliases:
            choices = [c[0] for c in aliases[name] if c[0] in voices["vo_jp"]]
            choices = [c for c in choices if c.startswith("bt")] or choices
            if not choices:
                return None
            k = turn.get(name, 0)
            turn[name] = k + 1
            name = choices[k % len(choices)]
        return name if name in voices["vo_jp"] else None

    for part, anims in ANIMS.items():
        out = []
        hits = []                                            # (time, strong) - for the hits' weight below
        shift = 0.0
        for anim in anims:
            for ev in ff7r_sound.anim_notifies(raw("anim_raw", "Motion/Player/PC0002_Tifa/Battle00/%s" % anim) + ".uasset", 30.0, known):
                t = round(ev["time"] + shift, 3)
                if t >= lengths.get(part, 99.0):
                    continue
                if ev["kind"] == "EndAnimNotifyPlayCharacterSound" and ev.get("name") in have:
                    f = "se_tifa_" + ev["name"]
                    files[f] = have[ev["name"]]
                    out.append({"time": t, "kind": "sfx", "file": f + ".ogg", "volume": SFX_VOLUME})
                    if any(w in ev["name"].lower() for w in STRIKE_WORDS):
                        hits.append((t, False))
                elif ev["kind"] == "EndAnimNotifyPlayVoice" and ev.get("name"):
                    line = voice(ev["name"])
                    if line:
                        out.append({"time": t, "kind": "voice", "jp": "vo_tifa_jp_%s.ogg" % line, "en": "vo_tifa_en_%s.ogg" % line, "volume": VOICE_VOLUME})
                        files["vo_tifa_jp_" + line] = os.path.join(WORK, "vo_jp", line + ".wav")
                        if line in voices["vo_us"]:
                            files["vo_tifa_en_" + line] = os.path.join(WORK, "vo_us", line + ".wav")
                elif ev["kind"] == "EndBattleCameraShakeNotify":
                    # (the game's strength 8 / 12 and length 0.35 / 0.5 s; ROE's one shake a skill is 0.5 - hers come every hit)
                    fl = ev.get("floats") or [100.0, 8.0, 1.0, 0.35]
                    out.append({"time": t, "kind": "shake", "amplitude": round(min(0.45, 0.22 * fl[1] / 8.0), 3),
                                "duration": round(min(max(fl[3], 0.2), 0.8), 3), "frequency": 0.3})
                    hits.append((t, fl[1] > 10.0))
            # (the next sequence of a part plays after this one: tifa_build.py puts it a frame after the last key)
            shift += psa_seconds(anim)
        for t, name in SAID.get(part, []):
            line = voice(name)
            if line:
                out.append({"time": t, "kind": "voice", "jp": "vo_tifa_jp_%s.ogg" % line, "en": "vo_tifa_en_%s.ogg" % line, "volume": VOICE_VOLUME})
                files["vo_tifa_jp_" + line] = os.path.join(WORK, "vo_jp", line + ".wav")
                if line in voices["vo_us"]:
                    files["vo_tifa_en_" + line] = os.path.join(WORK, "vo_us", line + ".wav")
        if part in FX_ACTIONS and os.path.isfile(os.path.join(DST, "fx", "fx_%s.bin" % FX_ACTIONS[part])):
            out.insert(0, {"time": 0.0, "kind": "fx", "action": FX_ACTIONS[part]})
        out += hit_weight(part, hits)
        cues[part] = sorted(out, key=lambda c: c["time"])
    for sub in ("audio", "_wav"):
        os.makedirs(os.path.join(DST, sub), exist_ok=True)
    for f, wav in files.items():
        shutil.copy2(wav, os.path.join(DST, "_wav", f + ".wav"))
        ogg = os.path.join(DST, "audio", f + ".ogg")
        if not os.path.isfile(ogg):
            subprocess.run([FFMPEG, "-v", "error", "-y", "-i", wav, "-c:a", "libvorbis", "-q:a", "6", ogg], check=True)
    print("sounds: %d files; cues %s" % (len(files), {p: len(c) for p, c in cues.items()}))
    return cues, sorted(f + ".ogg" for f in files)


FFMPEG = r"D:\Program Files\ffmpeg\bin\ffmpeg.exe"
# The hits' weight (12-20, "现在想要多一些拖尾的效果" -> "全做"; AMishiCouple's cues 7-9): at each hit time stands nearly
# still for a moment and the picture takes a blow (the game's strong shakes - strength 12 - longer and harder); while her blows
# come one after the other she leaves ghosts behind, in her skill's colour (Tools/tifa_fx.py's looks)
STRIKE_WORDS = ("punch", "kick", "upper", "sumersult")
GHOST_COLOUR = {"skill_01": (1.0, 0.78, 0.4), "skill_02": (0.75, 0.88, 1.0), "skill_03": (0.35, 0.75, 1.0), "react_02": (1.0, 0.8, 0.45)}


def hit_weight(part, hits):
    import trail_fx
    out = trail_fx.hit_cues(hits, GHOST_COLOUR.get(part))
    if part in FX_ACTIONS:
        out += trail_fx.burst_cues(os.path.join(DST, "fx"), FX_ACTIONS[part])      # (live sparks where her blows land)
    return out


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
    keep.update(materials(DST, template, [TEX_BASE]))
    with open(os.path.join(DST, "materials.json"), "w", encoding="utf-8") as f:
        json.dump(keep, f, ensure_ascii=False, indent=1)

    # the stage's music; her own sounds, voice and strikes from her game (sound_cues, Tools/tifa_fx.py)
    music = (s.get("music") or {}).get("file")
    if music:
        for sub in ("audio", "_wav"):
            src = os.path.join(SRC, sub, music)
            if os.path.isfile(src):
                os.makedirs(os.path.join(DST, sub), exist_ok=True)
                shutil.copy2(src, os.path.join(DST, sub, music))

    cues, sound_files = sound_cues(lengths)
    has_fx = os.path.isfile(os.path.join(DST, "fx", "fx_index.json"))
    s.update({
        "posture": "tifa_s01", "title": TITLE, "outfit": "tifa", "scene": "tifa", "room": "s01",
        # turned half round (Unity's y up): the FF7 skeleton faces +X where ROE's and Fiona's look the other way - without it
        # she stood with her back to the showcase's front camera (12-19)
        "female": {"fbx": "female.fbx", "root": "PC0002_00", "ok": True,
                   "offset": {"position": [0, 0, 0], "rotation": [0, 1, 0, 0], "scale": [1, 1, 1]}, "character": "tifa"},
        "effects": "Import/tifa_s01/fx" if has_fx else None, "aura": None, "cues": cues, "shape_tracks": {}, "voices": [],
        "lines": [], "sfx": [], "springs": springs(s["springs"]["wind"]),
        "audio": ([music] if music else []) + sound_files,
    })
    # the skill camera (user 12-19 picked it from the list of what is still rough): ROE's own cue - the game's battle camera
    # 4.27 m behind the unit, fov 40 - for as long as each of her skills lasts ("ours": not from her game's timeline)
    for part in ("skill_01", "skill_02", "skill_03"):
        s["cues"].setdefault(part, []).insert(0, {"time": 0.0, "kind": "camera", "duration": round(lengths[part] - 0.3, 2), "fov": 40.0,
                                                  "position": [0.0, 1.9, -5.8], "rotation": [0.025736, 0.0, 0.0, 0.999669], "ours": True})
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
        nm = materials(NUDE_DST, template, [TEX_MOD, TEX_BASE])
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
