"""Mishi UE5: bring one slice exported by Unity (Import/<scene>_<room>/, MishiUeExport.ExportSlice) into the project.

    python Tools/ue_remote.py Tools/import_slice.py eros15_07 [steps] [--force]      in the open editor (the fast loop)
    powershell -File Tools\\ue.ps1 import [-Slice eros15_07] [-Force]                  starts an editor for it, quits after

steps (default: all) - any of: textures audio bodies room materials effects level
  textures   the room's textures (Import/<slice>/textures) and the characters' own from the game's material cache
             (ripper_tpose's hq_material_data.py: <cache>/<id>.json + textures/) - normal maps flipped to Unreal's green, masks linear
  audio      voices, the parts' sound loops, the room's music: OGG -> WAV (ffmpeg) -> SoundWave; music and loops loop
  bodies     female.fbx / male.fbx -> skeletal meshes with morph targets; then every take as an AnimSequence at 60 fps
  room       room_meshes.fbx -> a static mesh per distinct mesh (RM_*); room.fbx whole, for the space check
  materials  the masters (mishi_materials.py) + an instance per material: the characters' from the game's own data, the room's
             from materials.json
  effects    a showcase slice's baked skill effects (Import/<slice>/fx, Unity's ExportEffects): their textures and a material
             instance per game material (mishi_fx.py); the geometry itself is read by the game at run time
  level      /Game/Mishi/Maps/<slice>: the room's placements, lights, sky, fog, post-process volume, the couple
Writes Import/<slice>/ue_import_report.json.
"""
import importlib
import json
import math
import os
import re
import struct
import subprocess
import sys
import time
import traceback
import zlib

import unreal

PROJECT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
TOOLS = os.path.join(PROJECT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import mishi_anim  # noqa: E402
import mishi_fbx  # noqa: E402
import mishi_fx  # noqa: E402
import mishi_look  # noqa: E402
import mishi_materials  # noqa: E402

importlib.reload(mishi_anim)
importlib.reload(mishi_fbx)
importlib.reload(mishi_materials)
importlib.reload(mishi_fx)
importlib.reload(mishi_look)
# --no-baked: the skin master without a skin pack's baked maps (what do they cost? a machine that would rather have the frames)
mishi_materials.SKIN_BAKED = "--no-baked" not in sys.argv
if "--style" in sys.argv and sys.argv.index("--style") + 1 < len(sys.argv):
    mishi_look.STYLE = sys.argv[sys.argv.index("--style") + 1]             # the picture's style: game / cinema (mishi_look.STYLES)

FFMPEG = r"D:\Program Files\ffmpeg\bin\ffmpeg.exe"
HQ_CACHE = os.environ.get("ROE_HQ_CACHE", r"E:\game_export\RiseOfEros\_meta\_hq_materials")
ALL_STEPS = ("textures", "audio", "bodies", "room", "materials", "effects", "level")

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
report = {"steps": {}, "warnings": []}


def log(msg):
    unreal.log("[MISHI] " + msg)


def warn(msg):
    unreal.log_warning("[MISHI] " + msg)
    report["warnings"].append(msg)


def setp(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as e:  # a property that moved between engine versions: say so, go on
        warn("%s.%s: %s" % (obj.get_class().get_name(), name, e))
        return False


# ---------------------------------------------------------------------------------------------------------------- arguments
def parse_args():
    """Arguments after the script, or (what Tools/ue.ps1 uses: -ExecutePythonScript takes a bare path best) MISHI_SLICE,
    MISHI_STEPS, MISHI_FORCE=1, MISHI_QUIT=1 in the environment."""
    args = [a for a in sys.argv[1:] if not a.lower().endswith(".py")]
    words = [a for a in args if not a.startswith("--")]
    slice_name = words[0] if words else os.environ.get("MISHI_SLICE", "eros15_07")
    steps = [w for w in words[1:] if w in ALL_STEPS] or [s for s in os.environ.get("MISHI_STEPS", "").split(",") if s in ALL_STEPS]
    force = "--force" in args or os.environ.get("MISHI_FORCE") == "1"
    quit_after = "--quit" in args or os.environ.get("MISHI_QUIT") == "1"
    return slice_name, tuple(steps) or ALL_STEPS, force, quit_after


SLICE, STEPS, FORCE, QUIT = parse_args()
SRC = os.path.join(PROJECT, "Import", SLICE)
DST = "/Game/Mishi/" + SLICE
MAP = "/Game/Mishi/Maps/" + SLICE


# ---------------------------------------------------------------------------------------------------------------- import helpers
def import_tasks(files, dest, options=None, names=None):
    tasks = []
    for i, f in enumerate(files):
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", f)
        t.set_editor_property("destination_path", dest)
        if names:
            t.set_editor_property("destination_name", names[i])
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", True)
        if options is not None:
            t.set_editor_property("options", options)
        tasks.append(t)
    if tasks:
        asset_tools.import_asset_tasks(tasks)
    out = []
    for t in tasks:
        out += [str(p) for p in t.get_editor_property("imported_object_paths")]
    return out


def asset_path(folder, name):
    return "%s/%s.%s" % (folder, name, name)


def exists(folder, name):
    return eal.does_asset_exist("%s/%s" % (folder, name))


def list_assets(folder, cls=None):
    out = []
    if not eal.does_directory_exist(folder):
        return out
    for p in eal.list_assets(folder, recursive=False, include_folder=False):
        a = unreal.load_asset(p)
        if a is not None and (cls is None or isinstance(a, cls)):
            out.append(a)
    return out


def write_png(path, w, h, rgba):
    raw = b"".join(b"\x00" + bytes(rgba) * w for _ in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------------------------------------------------------- textures
NORMAL_SLOTS = {"_BumpMap", "_DetailNormalMap", "_NormalMap", "_EyeBumpMap"}
MASK_SLOTS = {"_MetallicGlossMap", "_MaskMap", "_OcclusionMap", "_SkinLutMap", "_OcclusionMaskMap", "_IrisMaskTex", "_EyeOcclusionMap", "_ShiftNoiseMap"}


def role_of(slot):
    return "normal" if slot in NORMAL_SLOTS else "mask" if slot in MASK_SLOTS else "color"


def set_texture_role(tex, role, character=False, fine=False):
    """fine: BC7 for every texture but a normal map (an effect's 256 px masks magnified on a particle at the lens: DXT's
    4 x 4 blocks are squares 20 px wide there)."""
    TC = unreal.TextureCompressionSettings
    if fine and role != "normal":
        setp(tex, "compression_settings", TC.TC_BC7)
        if role == "mask":
            setp(tex, "srgb", False)
    elif role == "normal":
        setp(tex, "compression_settings", TC.TC_NORMALMAP)
        setp(tex, "srgb", False)
        setp(tex, "flip_green_channel", True)      # Unity's normal maps are OpenGL style (green up), Unreal's DirectX
    elif role == "mask":
        setp(tex, "compression_settings", TC.TC_MASKS)
        setp(tex, "srgb", False)
    elif character:
        setp(tex, "compression_settings", TC.TC_BC7)   # skin, hair and eyes in close-up: no DXT blocks in the gradients
    eal.save_loaded_asset(tex)


def default_textures():
    """4x4 white / black (colour), white / black (linear mask) and a flat normal: the masters' parameter defaults, each with the
    sampler type its parameter has (the engine's white square is sRGB and would not do as a mask default)."""
    folder = mishi_materials.MATS + "/Defaults"
    tmp = os.path.join(PROJECT, "Saved", "MishiDefaults")
    os.makedirs(tmp, exist_ok=True)
    want = {"white": ("T_Mishi_White", (255, 255, 255, 255), "color"), "black": ("T_Mishi_Black", (0, 0, 0, 255), "color"),
            "mask": ("T_Mishi_MaskWhite", (255, 255, 255, 255), "mask"), "mask_black": ("T_Mishi_MaskBlack", (0, 0, 0, 255), "mask"),
            "flat": ("T_Mishi_FlatNormal", (128, 128, 255, 255), "normal"), "grey": ("T_Mishi_MaskGrey", (128, 128, 128, 128), "mask"),
            "dry": ("T_Mishi_Dry", (128, 128, 0, 255), "mask"),
            "neutral": ("T_Mishi_Neutral", (128, 128, 128, 128), "linear"), "none": ("T_Mishi_None", (0, 0, 0, 0), "linear")}
    out = {}
    for key, (name, rgba, role) in want.items():
        if not exists(folder, name):
            path = os.path.join(tmp, name + ".png")
            write_png(path, 4, 4, rgba)
            import_tasks([path], folder)
            tex = unreal.load_asset(asset_path(folder, name))
            TC = unreal.TextureCompressionSettings
            if role == "normal":
                setp(tex, "compression_settings", TC.TC_NORMALMAP)
                setp(tex, "srgb", False)
            elif role == "mask":
                setp(tex, "compression_settings", TC.TC_MASKS)
                setp(tex, "srgb", False)
            elif role == "linear":
                setp(tex, "compression_settings", TC.TC_BC7)
                setp(tex, "srgb", False)
            eal.save_loaded_asset(tex)
        out[key] = unreal.load_asset(asset_path(folder, name))
    # what Tools/make_*.py drew (Tools/textures, in the repository): brought in again when the file has changed.  A file of
    # the same name in Import/_local goes before it - a relief cut from a skin pack somebody made (Tools/make_skin_tile.py),
    # which is not ours to put in a repository; the .json beside it says how it is to be laid (mishi_materials.SKIN_LOCAL)
    local = os.path.join(PROJECT, "Import", "_local")
    mishi_materials.SKIN_LOCAL = {}
    for key, name, file in (("skin_detail", "T_Mishi_SkinDetail", "skin_detail.png"), ("sweat", "T_Mishi_Sweat", "sweat.png")):
        path = os.path.join(local, file)
        if os.path.isfile(path):
            note = os.path.splitext(path)[0] + ".json"
            if key == "skin_detail" and os.path.isfile(note):
                with open(note, encoding="utf-8") as f:
                    mishi_materials.SKIN_LOCAL = json.load(f)
            log("%s: the local %s" % (name, path))
        else:
            path = os.path.join(PROJECT, "Tools", "textures", file)
        if not os.path.isfile(path):
            continue
        stamp = os.path.join(tmp, name + ".txt")
        mark = "%s %d %d" % (path, os.path.getsize(path), int(os.path.getmtime(path)))
        have = ""
        if os.path.isfile(stamp):
            with open(stamp) as f:
                have = f.read().strip()
        if not exists(folder, name) or have != mark:
            import_tasks([path], folder, names=[name])
            tex = unreal.load_asset(asset_path(folder, name))
            # numbers, not a picture: two normals' x, y in the four channels - no sRGB, no block compression
            setp(tex, "compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
            setp(tex, "srgb", False)
            eal.save_loaded_asset(tex)
            with open(stamp, "w") as f:
                f.write(mark)
        out[key] = unreal.load_asset(asset_path(folder, name))
    return out


def import_textures(wanted, folder, character=False, fine=False):
    """wanted: {asset name: (file, role)}.  Imports what is not there yet (all with --force); returns {asset name: texture}."""
    todo = [(n, f, r) for n, (f, r) in sorted(wanted.items()) if os.path.isfile(f) and (FORCE or not exists(folder, n))]
    import_tasks([f for _, f, _ in todo], folder, names=[n for n, _, _ in todo])
    out = {}
    fresh = {n for n, _, _ in todo}
    for n, (f, role) in wanted.items():
        tex = unreal.load_asset(asset_path(folder, n)) if exists(folder, n) else None
        if tex is None:
            warn("texture %s (%s) is not there" % (n, f))
            continue
        if n in fresh:
            set_texture_role(tex, role, character, fine)
        out[n] = tex
    return out, len(todo)


# ---------------------------------------------------------------------------------------------------------------- game material data
def character_ids(slice_data):
    ids = []
    for who in ("female", "male"):
        info = slice_data.get(who) or {}
        m = re.match(r"pc_([a-z]\d+)", info.get("root") or "")
        cid = info.get("character") or (m.group(1) if m else None)      # (a showcase slice names its character)
        if cid:
            ids.append((who, cid))
    return ids


def game_materials(slice_data):
    """The characters' materials as the game defines them (ripper_tpose's cache: every float, colour and texture slot of the
    material bundles), by material name; her data wins where both lists name a material (the shared head)."""
    out = {}
    for who, cid in character_ids(slice_data):
        path = os.path.join(HQ_CACHE, cid + ".json")
        if not os.path.isfile(path):
            warn("no game material data %s (run ripper_tpose/scripts/riseoferos/hq_material_data.py %s --all)" % (path, cid))
            continue
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        overrides = d.get("overrides", {})
        for name, m in d.get("materials", {}).items():
            if "@" in name or name in out:
                continue
            tex = {}
            tiling = {}
            for slot, t in m.get("textures", {}).items():
                tname = overrides.get(name, {}).get(slot, t["texture"])
                tex[slot] = tname
                sc, of = t.get("scale", [1, 1]), t.get("offset", [0, 0])
                if sc != [1, 1] and sc != [1.0, 1.0] or of != [0, 0] and of != [0.0, 0.0]:
                    tiling[slot] = [sc[0], sc[1], of[0], of[1]]
            out[name] = {"source": "game:" + cid, "who": who, "textures": tex, "tiling": tiling, "floats": dict(m.get("floats", {})),
                         "colors": dict(m.get("colors", {})), "keywords": list(m.get("keywords", []))}
    return out


def cache_texture_file(name, slot):
    """A texture of the game cache; normal maps as the standard RGB copy the cache keeps beside the DXT5nm original."""
    base = os.path.join(HQ_CACHE, "textures", name)
    if role_of(slot) == "normal" and os.path.isfile(base + "__nrm.png"):
        return base + "__nrm.png"
    return base + ".png"


# ---------------------------------------------------------------------------------------------------------------- audio
def step_audio(slice_data):
    t0 = time.time()
    folder = DST + "/Audio"
    src = os.path.join(SRC, "audio")
    wav_dir = os.path.join(SRC, "_wav")
    os.makedirs(wav_dir, exist_ok=True)
    wavs = []
    for f in sorted(os.listdir(src)):
        stem, ext = os.path.splitext(f)
        if ext.lower() not in (".ogg", ".wav", ".mp3"):
            continue
        wav = os.path.join(src, f) if ext.lower() == ".wav" else os.path.join(wav_dir, stem + ".wav")
        if not os.path.exists(wav):
            subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", os.path.join(src, f), "-acodec", "pcm_s16le", wav], check=False)
        if os.path.exists(wav):
            wavs.append(wav)
        else:
            warn("audio %s: no WAV" % f)
    todo = [w for w in wavs if FORCE or not exists(folder, os.path.splitext(os.path.basename(w))[0])]
    import_tasks(todo, folder)
    sounds = list_assets(folder, unreal.SoundWave)
    loops = {os.path.splitext((slice_data.get("music") or {}).get("file") or "")[0]}
    loops |= {os.path.splitext(s["file"])[0] for s in slice_data.get("sfx", []) if s.get("loop", True)}
    for s in sounds:
        want = s.get_name() in loops
        if bool(s.get_editor_property("looping")) != want:
            setp(s, "looping", want)
            eal.save_loaded_asset(s)
    report["steps"]["audio"] = {"sounds": len(sounds), "imported": len(todo), "looping": sorted(n for n in loops if n), "seconds": round(time.time() - t0, 1)}
    log("audio: %d sounds (%d imported), %d looping" % (len(sounds), len(todo), len([n for n in loops if n])))
    return sounds


def load_sounds():
    return list_assets(DST + "/Audio", unreal.SoundWave)


# ---------------------------------------------------------------------------------------------------------------- bodies
def mesh_options():
    o = unreal.FbxImportUI()
    setp(o, "import_mesh", True)
    setp(o, "import_as_skeletal", True)
    setp(o, "mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    setp(o, "import_animations", False)
    setp(o, "import_materials", False)
    setp(o, "import_textures", False)
    setp(o, "create_physics_asset", False)
    # (a body imported again over one that could not be deleted is a reimport, and a reimport keeps the old material slots:
    # a wardrobe outfit kept its wrong slot names after its FBX was fixed, 12-06)
    setp(o, "reset_to_fbx_on_material_conflict", True)
    setp(o, "automated_import_should_detect_type", False)
    sk = o.get_editor_property("skeletal_mesh_import_data")
    setp(sk, "import_morph_targets", True)
    setp(sk, "convert_scene", True)
    setp(sk, "force_front_x_axis", False)
    setp(sk, "import_meshes_in_bone_hierarchy", True)
    setp(sk, "normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    setp(sk, "update_skeleton_reference_pose", False)
    setp(sk, "use_t0_as_ref_pose", False)
    setp(sk, "preserve_smoothing_groups", True)
    setp(sk, "threshold_position", 0.00002)
    setp(sk, "threshold_tangent_normal", 0.00002)
    setp(sk, "threshold_uv", 0.0000001)
    return o


def anim_options(skeleton):
    o = unreal.FbxImportUI()
    setp(o, "import_mesh", False)
    setp(o, "import_as_skeletal", False)
    setp(o, "import_animations", True)
    setp(o, "import_materials", False)
    setp(o, "import_textures", False)
    setp(o, "mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    setp(o, "original_import_type", unreal.FBXImportType.FBXIT_ANIMATION)
    setp(o, "automated_import_should_detect_type", False)
    setp(o, "skeleton", skeleton)
    an = o.get_editor_property("anim_sequence_import_data")
    setp(an, "animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    # the game's clips are keyed on a 60 fps grid (every part's length x 60 is whole); left to itself the importer finds 1920 fps
    # in the exporter's key times and refuses nine takes of ten
    setp(an, "use_default_sample_rate", False)
    setp(an, "custom_sample_rate", 60)
    setp(an, "snap_to_closest_frame_boundary", True)
    setp(an, "import_bone_tracks", True)
    setp(an, "import_custom_attribute", False)
    setp(an, "import_meshes_in_bone_hierarchy", True)
    setp(an, "remove_redundant_keys", False)
    setp(an, "convert_scene", True)
    setp(an, "force_front_x_axis", False)
    return o


def step_body(who, fbx_name, clips, *, mesh_only=False):
    t0 = time.time()
    folder = "%s/%s" % (DST, who.capitalize())
    stem = os.path.splitext(fbx_name)[0]
    fbx = os.path.join(SRC, fbx_name)
    # (12-27) two meshes of the file binding one bone at different places - a hair bound with the head elsewhere than the body
    # has it: Unreal takes ONE bind pose for the bone and the other mesh's skin on it goes the distance off (Keleira's face
    # drawn out a metre, Luf's posture 7 and Misa's posture 18 the same - passed as fine from small pictures).  Said aloud.
    try:
        clash = mishi_fbx.bind_conflict(fbx)
    except Exception:
        clash = None
    if clash and clash[0] > 0.5:
        warn("%s: %s and %s bind %s %.1f cm apart - Unreal keeps one place for it, the other mesh's skin goes that far off: "
             "export the slice again (MishiUeExport.Rebind)" % (who, clash[2], clash[3], clash[1], clash[0]))
    mesh = unreal.load_asset(asset_path(folder, stem)) if exists(folder, stem) else None
    if FORCE or mesh is None or mesh.get_editor_property("skeleton") is None:
        # (a mesh whose skeleton asset was never saved comes back without one: import again)
        for sub in (folder + "/Anims", folder):
            for a in list_assets(sub):
                eal.delete_asset(a.get_path_name())
        import_tasks([fbx], folder, mesh_options())
        eal.save_directory(folder, only_if_is_dirty=False, recursive=True)
    mesh = unreal.load_asset(asset_path(folder, stem)) if exists(folder, stem) else None
    if mesh is None:
        meshes = list_assets(folder, unreal.SkeletalMesh)
        mesh = meshes[0] if meshes else None
    info = {"mesh": mesh.get_path_name() if mesh else None, "seconds": 0}
    anims = []
    if mesh is not None:
        skeleton = mesh.get_editor_property("skeleton")
        anim_folder = folder + "/Anims"
        # the motion: from the per-frame tracks Unity sampled, not from the FBX takes (their translations read as zero);
        # a body that never was in Unity (12-05: Vindictus' Fiona, Tools/fiona_build.py) brings one FBX per clip instead
        fbx_dir = os.path.join(SRC, "anims")
        if mesh_only or (not os.path.isfile(os.path.join(SRC, who + "_anim.json")) and not os.path.isdir(fbx_dir)):
            anims = []          # (a body alone - a wardrobe outfit, Tools/make_wardrobe.py: her clips move it)
        elif not os.path.isfile(os.path.join(SRC, who + "_anim.json")) and os.path.isdir(fbx_dir):
            anims = fbx_clips(who, fbx_dir, skeleton, anim_folder)
        else:
            anims = mishi_anim.build(who, os.path.join(SRC, who + "_anim"), skeleton, mesh, anim_folder, FORCE, warn)
        keep = {a.get_name() for a in anims}
        for a in ([] if mesh_only else list_assets(anim_folder, unreal.AnimSequence)):
            if a.get_name() not in keep:
                eal.delete_asset(a.get_path_name())
        got = {a.get_name(): round(a.get_play_length(), 3) for a in anims}
        missing = [c for c in clips if not any(n == c or n.endswith("_" + c) for n in got)]
        if missing:
            warn("%s: no animation for %s" % (who, missing))
        try:
            b = mesh.get_bounds()
            info["bounds_origin_cm"] = [round(b.origin.x, 1), round(b.origin.y, 1), round(b.origin.z, 1)]
            info["bounds_extent_cm"] = [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1)]
        except Exception as e:
            warn("%s bounds: %s" % (who, e))
        try:
            info["morph_targets"] = [str(n) for n in mesh.get_all_morph_target_names()]
        except Exception as e:
            warn("%s morph targets: %s" % (who, e))
        info["materials"] = slot_names(mesh)
        info["anims"] = got
    info["seconds"] = round(time.time() - t0, 1)
    report["steps"][who] = info
    log("%s: mesh %s, %d anims" % (who, info["mesh"], len(anims)))
    return mesh, anims


def fbx_clips(who, fbx_dir, skeleton, anim_folder):
    """<who>_<clip> AnimSequences from <fbx_dir>/<clip>.fbx (one take each, made by Blender's exporter: its translations come
    through, unlike the Unity exporter's)."""
    anims = []
    for f in sorted(os.listdir(fbx_dir)):
        if not f.lower().endswith(".fbx"):
            continue
        name = "%s_%s" % (who, os.path.splitext(f)[0])
        if FORCE or not exists(anim_folder, name):
            import_tasks([os.path.join(fbx_dir, f)], anim_folder, anim_options(skeleton), names=[name])
        a = unreal.load_asset(asset_path(anim_folder, name)) if exists(anim_folder, name) else None
        if a is None:
            warn("%s: %s did not import" % (who, f))
            continue
        anims.append(a)
    eal.save_directory(anim_folder, only_if_is_dirty=True, recursive=True)
    return anims


def load_body(who):
    folder = "%s/%s" % (DST, who.capitalize())
    meshes = list_assets(folder, unreal.SkeletalMesh)
    return (meshes[0] if meshes else None), list_assets(folder + "/Anims", unreal.AnimSequence)


# ---------------------------------------------------------------------------------------------------------------- room meshes
def static_options(combine):
    o = unreal.FbxImportUI()
    setp(o, "import_mesh", True)
    setp(o, "import_as_skeletal", False)
    setp(o, "mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    setp(o, "import_materials", False)
    setp(o, "import_textures", False)
    setp(o, "import_animations", False)
    setp(o, "automated_import_should_detect_type", False)
    sm = o.get_editor_property("static_mesh_import_data")
    setp(sm, "combine_meshes", combine)
    setp(sm, "auto_generate_collision", False)
    setp(sm, "generate_lightmap_u_vs", False)
    setp(sm, "convert_scene", True)
    setp(sm, "force_front_x_axis", False)
    setp(sm, "transform_vertex_to_absolute", True)
    setp(sm, "normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    return o


def step_room():
    t0 = time.time()
    folder = DST + "/Room"
    if FORCE or not list_assets(folder, unreal.StaticMesh):
        import_tasks([os.path.join(SRC, "room_meshes.fbx")], folder, static_options(False))
    check_folder = DST + "/RoomCheck"
    if FORCE or not list_assets(check_folder, unreal.StaticMesh):
        import_tasks([os.path.join(SRC, "room.fbx")], check_folder, static_options(True))
    meshes, check = load_room()
    report["steps"]["room"] = {"meshes": len(meshes), "check_mesh": check.get_path_name() if check else None, "seconds": round(time.time() - t0, 1)}
    log("room: %d static meshes" % len(meshes))
    return meshes, check


def load_room(folder=DST):
    meshes = {m.get_name(): m for m in list_assets(folder + "/Room", unreal.StaticMesh)}
    check = list_assets(folder + "/RoomCheck", unreal.StaticMesh)
    return meshes, (check[0] if check else None)


def find_mesh(meshes, node):
    if node in meshes:
        return meshes[node]
    for name, m in meshes.items():
        if name.endswith("_" + node):
            return m
    return None


def skeletal_slot(m):
    """A body's material slot by the name its FBX gave it: Unreal rewrites some (it cuts "_skin<N>" - and "-skin<N>" - off
    the end, it put "_mat" back on a lens the blend had named so), the imported name stays as the file had it (12-06)."""
    name = str(m.get_editor_property("material_slot_name"))
    imported = str(m.get_editor_property("imported_material_slot_name"))
    return imported if imported and imported != "None" and imported != name else name


def slot_names(mesh):
    if isinstance(mesh, unreal.SkeletalMesh):
        return [skeletal_slot(m) for m in mesh.get_editor_property("materials")]
    return [str(m.get_editor_property("material_slot_name")) for m in mesh.get_editor_property("static_materials")]


# ---------------------------------------------------------------------------------------------------------------- materials
MALE_BODY_SLOT = "MaleBody"          # the Unity project's stand-in for the game's pc_a00_UnlitSilhouette
# his two eyeballs, taken out of the body's slot by the Unity export (MishiUeExport.SplitEyeballs): the game has no eyes for
# him - it draws him flat - and with his skin on them an eyeball showed his whole body atlas, small.  They are the women's
# eyeball meshes, so the eye of the woman of the slice fits; its iris is the game's one brown (family g's).
MALE_EYES_SLOT = "MaleEyes"
MALE_IRIS = "pc_g_nk_eye_iris_rgbx_Albedo"
MALE_LIMBUS = (0.20, 0.13, 0.10, 1.0)          # the ring round his iris (hers is the blue-grey that goes with a grey-blue iris)
# A toy she carries - a room's cushion, in her body's file and moved by her clips (the Unity export's Carry: Lynn's postures 1
# and 18, 12-26).  The game draws its toys as it draws him, flat in the one red-brown, so the toy's slot on HER mesh has his
# stand-in's name: with his skin on it the cushion showed his body atlas, and a room without him had no material for it at all.
# Here it is a cushion of the room's own cloth where the room has one (the study's dark red, as its bed's cushions), one repeat
# TOY_TILE_CM wide; that red-brown, lit, where it has none.
TOY_MATERIAL = "MishiToy"
TOY_TILE_CM = 20.0
TOY_PLAIN = {"source": "unity", "shader": "Universal Render Pipeline/Lit", "textures": {}, "tiling": {}, "floats": {"_Smoothness": 0.2},
             "colors": {"_BaseColor": [0.25, 0.11, 0.09, 1.0]}, "keywords": [], "transparent": False, "alpha_clip": False}


def step_materials(slice_data, room_materials, her, him):
    """Returns ({material name: instance}, extras).  Character slots take the game's own definition when the cache has it."""
    t0 = time.time()
    defaults = default_textures()
    masters = mishi_materials.build_masters(defaults, force=FORCE and "materials" in STEPS and len(STEPS) == 1)
    # A visit uses its own opaque clothing layers. Never replace those slots from the character cache.
    game = {} if slice_data.get("kind") == "study" else game_materials(slice_data)
    # what a unit of each material's UV covers on its body, in centimetres: a tiled detail map is sized by it
    uv_cm = {}
    toy_uv_cm = None                  # (her toy's, under his stand-in's name in her file: his own body's replaces it below)
    for body in ("female.fbx", "male.fbx"):
        path = os.path.join(SRC, body)
        if os.path.isfile(path):
            try:
                scale = mishi_fbx.uv_scale(path)
                if body == "female.fbx":
                    toy_uv_cm = scale.get(MALE_BODY_SLOT)
                uv_cm.update(scale)
            except Exception as e:
                warn("uv scale of %s: %s" % (body, e))
    if MALE_BODY_SLOT in uv_cm:
        uv_cm.setdefault("pc_a00_nk_body", uv_cm[MALE_BODY_SLOT])

    # what every material needs, so the textures can be brought in first
    defs = {}
    for name, m in room_materials.items():
        tex = {slot: os.path.splitext(f)[0] for slot, f in m.get("textures", {}).items()}
        defs[name] = {"source": "unity", "who": m.get("used_by", "room"), "shader": m.get("shader", ""), "textures": tex,
                      "tiling": m.get("tiling", {}), "floats": m.get("floats", {}), "colors": m.get("colors", {}),
                      "keywords": m.get("keywords", []), "transparent": m.get("transparent", False), "alpha_clip": m.get("alpha_clip", False)}
    if her is not None and MALE_BODY_SLOT in slot_names(her):
        cloth = next((n for n in sorted(defs) if "fabric" in n.lower() and defs[n]["textures"].get("_BaseMap")), None)
        toy = json.loads(json.dumps(defs[cloth] if cloth else TOY_PLAIN))
        toy["who"] = "female"
        if cloth and toy_uv_cm:
            toy["tiling"] = dict(toy.get("tiling") or {}, _BaseMap=[toy_uv_cm / TOY_TILE_CM, toy_uv_cm / TOY_TILE_CM, 0, 0])
        defs[TOY_MATERIAL] = toy
        log("her toy (her slot %s): %s" % (MALE_BODY_SLOT, "the room's %s" % cloth if cloth else "no cloth in the room - plain"))
    used = set()
    for mesh in (her, him):
        if mesh is not None:
            used.update(slot_names(mesh))
    for slot in used:
        if slot in game:
            defs[slot] = game[slot]
        elif slot.endswith("__UVMap") and slot[:-7] in game and slot not in defs:
            # Some Blender slots name the UV set as well. Reuse the original material instance.
            defs[slot[:-7]] = game[slot[:-7]]
        elif "-skin" in slot and slot.replace("-skin", "_skin") in game:
            defs[slot] = game[slot.replace("-skin", "_skin")]     # (a "_skin<N>" name kept from Unreal's FBX import: wardrobe_export.py)
    # the man: the game's flat silhouette, and his own skin for those who would rather see him
    for extra in ("pc_a00_UnlitSilhouette", "pc_a00_nk_body"):
        if extra in game and MALE_BODY_SLOT in used:
            defs[extra] = game[extra]
    if MALE_EYES_SLOT in used:
        hers = next((game[s] for s in sorted(used) if s in game and mishi_materials.classify(s, game[s]) == "eye"), None)
        if hers is None:
            warn("%s: no eye material of hers in the game's data to make his from" % MALE_EYES_SLOT)
        else:
            eye = json.loads(json.dumps(hers))
            if os.path.isfile(cache_texture_file(MALE_IRIS, "_IrisAlbedoTex")):
                eye["textures"]["_IrisAlbedoTex"] = MALE_IRIS
                eye.setdefault("colors", {})["_LimbusColor"] = list(MALE_LIMBUS)
            defs[MALE_EYES_SLOT] = eye

    room_tex, game_tex = {}, {}
    for name, d in defs.items():
        for slot, tname in d["textures"].items():
            if d["source"] == "unity":
                f = os.path.join(SRC, "textures", tname + ".png")
                if not os.path.isfile(f):
                    alt = [e for e in (".jpg", ".tga", ".jpeg") if os.path.isfile(os.path.join(SRC, "textures", tname + e))]
                    f = os.path.join(SRC, "textures", tname + (alt[0] if alt else ".png"))
                room_tex.setdefault(tname, (f, role_of(slot)))
            else:
                f = cache_texture_file(tname, slot)
                if not os.path.isfile(f):
                    # (the cache holds the textures of the materials its own exports use, and a suit's weapon may not be
                    # among them - a06's.  The slice's Unity export carries a copy: AssetRipper's PNG, a normal map as plain
                    # RGB like the cache's __nrm copies)
                    alt = os.path.join(SRC, "textures", tname + ".png")
                    if os.path.isfile(alt):
                        f = alt
                game_tex.setdefault(tname, (f, role_of(slot)))
    # hair cards' maps four times larger (Tools/hair_upscale.py -> Import/_local/hair_x4/<name>.png: the game's pictures, never
    # in the repository), brought in as <name>_x4 beside the game's own: the "hair" switch's HairX4 (mishi_materials.build_hair)
    hair_x4 = os.path.join(PROJECT, "Import", "_local", "hair_x4")
    for name, d in defs.items():
        if d["source"] == "unity" or mishi_materials.classify(name, d) != "hair":
            continue
        for slot, tname in d["textures"].items():
            f = os.path.join(hair_x4, tname + ".png")
            if os.path.isfile(f):
                game_tex.setdefault(tname + "_x4", (f, role_of(slot)))
    textures, n1 = import_textures(room_tex, DST + "/Textures")
    gtextures, n2 = import_textures(game_tex, "/Game/Mishi/Characters/Textures", character=True)
    report["steps"]["textures"] = {"room": len(textures), "characters": len(gtextures), "imported": n1 + n2}
    log("textures: %d room + %d character (%d imported)" % (len(textures), len(gtextures), n1 + n2))

    # a skin pack's maps drawn into a material's own layout (Tools/skin_transfer/bake.py -> Import/_local/skin): brought in
    # when the file is new or has changed; never in the repository.  Maps that go with one body lie in
    # Import/_local/skin/on_<a material of that body>/ and are taken before the common ones - a face's maps come from the
    # fit of the whole body it sits on, and the same face on another body is another fit (beside the wrong body's maps
    # the drops are cut in two at the neck); the instance made with them is that body's own (MI_<material>_on_<body>).
    baked_dir = os.path.join(PROJECT, "Import", "_local", "skin")
    baked_folder = "/Game/Mishi/Characters/Textures/Baked"
    stamps = os.path.join(PROJECT, "Saved", "MishiDefaults")
    n3 = 0
    for name, d in defs.items():
        if d["source"] == "unity":
            continue
        got = {}
        where, tag = baked_dir, ""
        for other in sorted(used):
            if other != name and os.path.isfile(os.path.join(baked_dir, "on_" + other, "%s_hm_n.png" % name)):
                where, tag = os.path.join(baked_dir, "on_" + other), "_on_" + mishi_materials.safe_name(other)
                break
        for key, role in (("n", "normal"), ("c", "linear"), ("w", "linear"), ("wn", "normal"), ("m", "linear"), ("t", "linear")):
            f = os.path.join(where, "%s_hm_%s.png" % (name, key))
            if not os.path.isfile(f):
                continue
            asset = "T_%s%s_hm_%s" % (mishi_materials.safe_name(name), tag, key)
            stamp = os.path.join(stamps, asset + ".txt")
            mark = "%d %d" % (os.path.getsize(f), int(os.path.getmtime(f)))
            have = ""
            if os.path.isfile(stamp):
                with open(stamp) as fh:
                    have = fh.read().strip()
            if not exists(baked_folder, asset) or have != mark:
                import_tasks([f], baked_folder, names=[asset])
                tex = unreal.load_asset(asset_path(baked_folder, asset))
                TC = unreal.TextureCompressionSettings
                # (drawn in Unreal's own convention: a normal map's green is NOT flipped as the game's are)
                setp(tex, "compression_settings", TC.TC_NORMALMAP if role == "normal" else TC.TC_BC7)
                setp(tex, "srgb", False)
                setp(tex, "flip_green_channel", False)
                setp(tex, "max_texture_size", 0)
                eal.save_loaded_asset(tex)
                with open(stamp, "w") as fh:
                    fh.write(mark)
                n3 += 1
            got[key] = unreal.load_asset(asset_path(baked_folder, asset))
        if got:
            d["baked"] = got
            d["instance_tag"] = tag
            log("%s: a skin pack's maps (%s)%s" % (name, ", ".join(sorted(got)), " - this body's own: " + os.path.basename(where) if tag else ""))
    if n3:
        log("baked skin maps: %d imported" % n3)

    instances = {}
    kinds = {}
    for name, d in defs.items():
        lookup = gtextures if d["source"] != "unity" else textures
        folder = "/Game/Mishi/Characters/Materials" if d["source"] != "unity" else DST + "/Materials"
        d["uv_cm"] = uv_cm.get(name)
        mi, kind = mishi_materials.make_instance(name, d, lookup, masters, folder)
        instances[name] = mi
        kinds[kind] = kinds.get(kind, 0) + 1
    report["steps"]["materials"] = {"instances": len(instances), "kinds": kinds, "from_game": sorted(n for n, d in defs.items() if d["source"] != "unity"),
                                    "seconds": round(time.time() - t0, 1)}
    log("materials: %d instances %s in %.0f s" % (len(instances), kinds, time.time() - t0))
    return instances, masters


def male_style_material(instances, style):
    if style == "silhouette":
        return instances.get("pc_a00_UnlitSilhouette")
    return instances.get("pc_a00_nk_body") or instances.get("pc_a00_UnlitSilhouette")


def assign_skeletal(mesh, instances, male_style="skin", hers=False):
    mats = []
    missing = []
    for m in mesh.get_editor_property("materials"):          # (each element comes out as a copy: collect the changed copies)
        slot = skeletal_slot(m)
        if slot == MALE_BODY_SLOT and hers:
            mi = instances.get(TOY_MATERIAL)                 # (a toy she carries, not his body: TOY_MATERIAL)
        elif slot == MALE_BODY_SLOT:
            mi = male_style_material(instances, male_style)
        elif slot == MALE_EYES_SLOT:
            mi = instances.get("pc_a00_UnlitSilhouette") if male_style == "silhouette" else instances.get(slot)
        else:
            mi = instances.get(slot)
            if mi is None and slot.endswith("__UVMap"):
                mi = instances.get(slot[:-7])
        if mi is None:
            missing.append(slot)
        else:
            m.set_editor_property("material_interface", mi)
        mats.append(m)
    mesh.set_editor_property("materials", mats)
    eal.save_loaded_asset(mesh)
    if missing:
        warn("%s: no material for slots %s" % (mesh.get_name(), missing))


def assign_static(mesh, instances):
    missing = []
    # the camera's wall check traces against the meshes' own triangles (they come without collision shapes)
    body = mesh.get_editor_property("body_setup")
    if body is not None and body.get_editor_property("collision_trace_flag") != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        mesh.modify()
    for i, slot in enumerate(slot_names(mesh)):
        mi = instances.get(slot)
        if mi is None:
            # a second material of the same name (a still prop's own Common_Gold05_eros_m03 beside the room's - 12-27, Kart's
            # posture 12, the pole): the FBX names its slot <name>_1, materials.json has the one name
            m = re.match(r"^(.+)_\d+$", slot)
            mi = instances.get(m.group(1)) if m else None
        if mi is None:
            missing.append(slot)
            continue
        if mesh.get_material(i) != mi:
            mesh.set_material(i, mi)
    eal.save_loaded_asset(mesh, only_if_is_dirty=True)
    return missing


# ---------------------------------------------------------------------------------------------------------------- main
def main():
    t0 = time.time()
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    with open(os.path.join(SRC, "slice.json"), encoding="utf-8") as f:
        slice_text = f.read()
    slice_data = json.loads(slice_text)
    with open(os.path.join(SRC, "materials.json"), encoding="utf-8") as f:
        materials = json.load(f)
    study = slice_data.get("kind") == "study"
    room_src = os.path.join(PROJECT, "Import", "g_eros24_10") if study else SRC
    with open(os.path.join(room_src, "room_instances.json"), encoding="utf-8") as f:
        placements = json.load(f)["placements"]
    log("slice %s: %s, %d parts, %d placements, %d materials; steps %s%s" % (
        SLICE, slice_data.get("title"), len(slice_data["parts"]), len(placements), len(materials), ",".join(STEPS), " (force)" if FORCE else ""))

    # a stage alone (kind "stage", Import/stage_<id>: make_showcase.py --stage): its room, materials and a level of its own -
    # no bodies, sounds or effects (mishi_look.build_stage_level)
    stage = slice_data.get("kind") == "stage"
    sounds = [] if stage or study else step_audio(slice_data) if "audio" in STEPS else load_sounds()
    clips_f = sorted({p["female_clip"] for p in slice_data["parts"] if p.get("female_clip")})
    clips_m = sorted({p["male_clip"] for p in slice_data["parts"] if p.get("male_clip")})
    has_him = not study and bool((slice_data.get("male") or {}).get("ok", True)) and os.path.isfile(os.path.join(SRC, "male.fbx"))
    if stage:
        her, her_anims, him, his_anims = None, [], None, []
    elif "bodies" in STEPS:
        her, her_anims = step_body("female", "female.fbx", [] if study else clips_f, mesh_only=study)
        him, his_anims = step_body("male", "male.fbx", clips_m) if has_him else (None, [])
    else:
        her, her_anims = load_body("female")
        him, his_anims = load_body("male") if has_him else (None, [])
    if study:
        import study_gestures
        if her is None:
            raise RuntimeError("No dressed mesh for " + SLICE)
        her_anims = study_gestures.build(her, DST + "/Gestures", slice_data["gesture_variant"])
        actual = {a.get_name(): round(a.get_play_length(), 3) for a in her_anims}
        if set(actual) != {"female_" + c for c in clips_f}:
            raise ValueError("Study gestures do not match the scene definition")
        report["steps"].setdefault("female", {})["anims"] = actual
        # Share the library's scenery only. Never load its level or change its static mesh assignments.
        library = "/Game/Mishi/g_eros24_10"
        meshes, check_mesh = load_room(library)
        if not meshes or not check_mesh:
            raise RuntimeError("Import the study scenery first")
    else:
        meshes, check_mesh = step_room() if "room" in STEPS else load_room()

    instances, masters = {}, {}
    if "materials" in STEPS or "textures" in STEPS or "level" in STEPS:
        instances, masters = step_materials(slice_data, materials, her, him)
        if her is not None:
            assign_skeletal(her, instances, hers=True)
        if him is not None:
            assign_skeletal(him, instances)
        room_missing = set()
        if study:
            by_name = {mi.get_name(): mi for mi in list_assets(library + "/Materials", unreal.MaterialInstanceConstant)}
            for name in {n for p in placements for n in p["materials"] if n}:
                instances[name] = by_name["MI_" + mishi_materials.safe_name(name)]
        for m in (() if study else meshes.values()):
            room_missing.update(assign_static(m, instances))
        if room_missing:
            warn("room slots without a material: %s" % sorted(room_missing)[:10])

    # the skills' effects: their materials (the level hands them to the couple)
    fx_materials = []
    if stage or study:
        pass
    elif "effects" in STEPS:
        fx_materials = mishi_fx.step(SRC, DST, default_textures(), import_textures, warn, force=FORCE and len(STEPS) == 1)
        report["steps"]["effects"] = {"materials": len(fx_materials)}
    elif "level" in STEPS:
        fx_materials = mishi_fx.load(DST)

    if "level" in STEPS and stage:
        report["steps"]["level"] = mishi_look.build_stage_level(MAP, SLICE, slice_data, placements, meshes, instances, warn, SRC)
    elif "level" in STEPS:
        info = mishi_look.build_level(MAP, SLICE, slice_text, slice_data, placements, meshes, instances, masters, her, her_anims, him, his_anims,
                                      sounds, check_mesh, warn, SRC, fx_materials)
        report["steps"]["level"] = info
    eal.save_directory("/Game/Mishi", only_if_is_dirty=True, recursive=True)
    report["seconds"] = round(time.time() - t0, 1)
    log("done in %.0f s, %d warnings" % (time.time() - t0, len(report["warnings"])))


try:
    main()
except Exception:
    report["error"] = traceback.format_exc()
    unreal.log_error("[MISHI] import failed: " + traceback.format_exc())
finally:
    try:
        with open(os.path.join(SRC, "ue_import_report.json"), "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    if QUIT:
        unreal.SystemLibrary.quit_editor()
