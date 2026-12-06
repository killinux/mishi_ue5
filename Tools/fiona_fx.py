"""Mishi UE5: Fiona's sword trails, baked into the effect player's own file (Import/fiona_s01/fx/: fx_<action>.bin, fx_index.json,
fx_materials.json, fx_textures.json) - user 12-06: "加上特效和语音".

    python Tools/fiona_fx.py            (after Blender's Tools/fiona_swings.py has written Import/fiona_s01/fiona_swings.json)

Her game's effects are Niagara systems: neither UE Viewer nor our player can take them.  What she swings is known, though:
fiona_swings.json has her blade's base and tip every frame of each clip.  Each frame of the bake is a ribbon over the last
TRAIL seconds of the blade's sweep (Catmull-Rom between the frames: a fast cut moves the tip a metre in one), bright where
the blade moves fast and fading with age, drawn with her game's own trail gradient (T_Gra_02_e: the edge line at the tip,
fading to the hilt) through ROE's UnlitMaster particle shader, additive (the one shader that takes its blend from the material: _DstBlend One).
Positions: Blender armature space (cm, her front -Y) -> Unity's home frame (m: x right, y up, z ahead) = (-x, z, -y) / 100.
"""
import json
import os
import shutil
import struct

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DST = os.path.join(ROOT, "Import", "fiona_s01")
FX = os.path.join(DST, "fx")
TEX_DIR = r"D:\vindictus_exports\fiona_fx\VindictusRoot\VFX\Tex"
# two layers on one ribbon, both additive: the edge gradient, and the wind's wisps along it (her game's own trail textures)
LAYERS = [("fiona_trail", r"Gra\T_Gra_02_e.png", "fiona_trail_gra.png", 1.0),
          ("fiona_trail_wind", r"Trail\T_AuraLine_04.png", "fiona_trail_wind.png", 0.8)]
ACTIONS = {"skill1": "skill_01", "skill2": "skill_02", "skill3": "skill_03", "react1": "react_01"}
TRAIL = 0.22            # seconds of sweep a frame shows
SUB = 4                 # samples between two frames
TINT = np.array([0.80, 0.92, 1.0])
SPEED_LO, SPEED_HI = 3.0, 12.0     # m/s (blade tip against her pelvis... here the tip itself): dark below, full above


def to_unity(p):
    p = np.asarray(p, dtype=np.float64)
    return np.stack([-p[..., 0], p[..., 2], -p[..., 1]], axis=-1) / 100.0


def catmull(P, sub):
    """Points every 1/sub of a frame through P (n, 3)."""
    n = len(P)
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / sub
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return np.array(out)


def bake(clip, fps):
    tip, base = to_unity(clip["tip"]), to_unity(clip["base"])
    tip_s, base_s = catmull(tip, SUB), catmull(base, SUB)
    speed = np.r_[0, np.linalg.norm(np.diff(tip_s, axis=0), axis=1) * fps * SUB]
    k = np.ones(SUB * 3) / (SUB * 3)
    speed = np.convolve(speed, k, mode="same")
    n_samples = int(round(TRAIL * fps * SUB)) + 1
    nv = n_samples * 2
    idx = []
    for i in range(n_samples - 1):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        idx += [a, b, c, b, d, c]
    idx = np.array(idx, dtype=np.int32)
    frames = []
    for f in range(len(tip)):
        end = f * SUB
        js = np.clip(np.arange(end, end - n_samples, -1), 0, None)          # newest first
        age = np.arange(n_samples) / (n_samples - 1)
        bright = np.clip((speed[js] - SPEED_LO) / (SPEED_HI - SPEED_LO), 0, 1) * (1 - age) ** 1.5
        pos = np.empty((nv, 3)); pos[0::2] = base_s[js]; pos[1::2] = tip_s[js]
        side = tip_s[js] - base_s[js]
        along = np.gradient(tip_s[js], axis=0)
        nrm = np.cross(side, along); nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        nor = np.repeat(nrm, 2, axis=0)
        uv = np.zeros((nv, 4)); uv[0::2, 0] = age; uv[1::2, 0] = age; uv[0::2, 1] = 0.02; uv[1::2, 1] = 0.98
        col = np.zeros((nv, 4), dtype=np.uint8)
        rgb = (np.clip(np.outer(bright, TINT), 0, 1) * 255).astype(np.uint8)
        col[0::2, :3] = rgb; col[1::2, :3] = rgb
        a = (np.clip(bright, 0, 1) * 255).astype(np.uint8)
        col[0::2, 3] = a; col[1::2, 3] = a
        frames.append((pos, nor, uv, col))
    return frames, nv, idx


def write(path, fps, frames, idx):
    body = bytearray()
    offsets = []
    head = 24
    for pos, nor, uv, col in frames:
        offsets.append(head + len(body))
        body += struct.pack("<ii", len(LAYERS), 0)                         # records, lights
        for b, (_, _, _, gain) in enumerate(LAYERS):
            c = col.copy(); c[:, :3] = (c[:, :3] * gain).astype(np.uint8)
            body += struct.pack("<iiii", b + 1, len(pos), len(idx), 0)     # batch id, verts, indices, elements
            body += pos.astype("<f4").tobytes() + nor.astype("<f4").tobytes() + uv.astype("<f4").tobytes()
            body += c.tobytes() + idx.astype("<i4").tobytes()
    table = head + len(body)
    with open(path, "wb") as f:
        f.write(b"MFX1" + struct.pack("<ii", fps, len(frames)) + b"\0\0\0\0" + struct.pack("<q", table))
        f.write(body)
        f.write(np.array(offsets, dtype="<i8").tobytes())


def main():
    sw = json.load(open(os.path.join(DST, "fiona_swings.json")))
    os.makedirs(os.path.join(FX, "textures"), exist_ok=True)
    for _, src, tex, _ in LAYERS:
        shutil.copy2(os.path.join(TEX_DIR, src), os.path.join(FX, "textures", tex))
    actions = []
    for name, part in ACTIONS.items():
        clip = sw["clips"][part]
        fps = clip["fps"]
        frames, nv, idx = bake(clip, fps)
        write(os.path.join(FX, "fx_%s.bin" % name), fps, frames, idx)
        actions.append({"name": name, "part": part, "file": "fx_%s.bin" % name, "frames": len(frames), "fps": fps,
                        "duration": round(len(frames) / fps, 5), "loop": False, "max_lights": 0,
                        "batches": [{"id": b + 1, "kind": 0, "chunk": 0, "max_verts": nv, "max_indices": len(idx), "max_elems": 0,
                                     "uv1": False, "uv2": False, "layout": 0, "material": "MI_fx_" + mat, "order": [3000, 0, b + 1]}
                                    for b, (mat, _, _, _) in enumerate(LAYERS)]})
        print("fx %s (%s): %d frames, %d verts" % (name, part, len(frames), nv))
    json.dump({"fps": 60, "target": 6, "actions": actions}, open(os.path.join(FX, "fx_index.json"), "w"), indent=1)
    json.dump({mat: {"used_by": "fx", "shader": "ROE/Particles/UnlitMaster", "kind": "cloth", "alpha_clip": False, "transparent": True,
                     "queue": 3000, "keywords": ["_COLORMODE_MULTIPLY", "_EMISSIONMODE_NONE"], "textures": {"_BaseMap": tex}, "tiling": {},
                     "colors": {"_BaseColor": [1, 1, 1, 1], "_Color": [1, 1, 1, 1], "_EmissionColor": [0, 0, 0, 1],
                                "_OffsetOption": [1, 0, 0, 0], "_Emissive": [0, 0, 0, 1]},
                     "floats": {"_Blend": 0, "_SrcBlend": 5, "_DstBlend": 1, "_Cull": 0, "_ZWrite": 0, "_Surface": 1,
                                "_AlphaClip": 0, "_Cutoff": 0.5, "_ColorMode": 0}} for mat, _, tex, _ in LAYERS},
              open(os.path.join(FX, "fx_materials.json"), "w"), indent=1)
    json.dump({tex: {"wrap_u": "Clamp", "wrap_v": "Clamp", "srgb": False, "width": 1024, "height": 1024, "filter": "Bilinear"} for _, _, tex, _ in LAYERS},
              open(os.path.join(FX, "fx_textures.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
