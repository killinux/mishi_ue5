"""Mishi UE5: Tifa's strikes as trails, baked into the effect player's own file (Import/tifa_s01/fx/: fx_<action>.bin,
fx_index.json, fx_materials.json, fx_textures.json) - user 12-19 picked "技能没有声音和特效" from the list of what was rough.

    python Tools/tifa_fx.py            (after Tools/tifa_build.py has written Import/tifa_s01/tifa_strikes.json)

Her game's effects are Cascade particle systems (FX_PC0002_Burst04_Hand_01 ...) on textures shared across the game: neither
UE Viewer nor our player takes them.  What she strikes with is known, though: tifa_strikes.json has, every frame of each
clip, the line of each fist's knuckles and each foot from ankle to toe.  As Fiona's sword (Tools/fiona_fx.py): each frame of
the bake is a ribbon over the last TRAIL seconds of each limb's sweep (Catmull-Rom between the frames - a spinning kick moves
a foot half a metre in one), bright where the limb moves fast and fading with age; her four limbs in one mesh.  The ribbon is
the segment widened about its middle (a fist's 8 cm knuckle line is a thread).  The picture is drawn here (a soft band,
brightest along its middle, with streaks along the sweep), through ROE's UnlitMaster particle shader, additive.
Her strikes are fast - 25-60 m/s for a fist in her spins (measured 12-20; Fiona's sword 3-12): the brightness is scaled to them.
"""
import json
import os
import struct

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DST = os.path.join(ROOT, "Import", "tifa_s01")
FX = os.path.join(DST, "fx")
MAT, TEX = "tifa_trail", "tifa_trail.png"
# per action: the clip, the trail's colour (skill 1 her ability: gold; limit 1 Somersault: white light; limit 2 Dolphin Blow:
# water - its splash and tornado)
ACTIONS = {"skill1": ("skill_01", (1.0, 0.80, 0.50)), "skill2": ("skill_02", (0.80, 0.90, 1.0)),
           "skill3": ("skill_03", (0.45, 0.80, 1.0)), "react2": ("react_02", (1.0, 0.85, 0.60))}
LIMBS = {"fist_l": 3.0, "fist_r": 3.0, "foot_l": 2.0, "foot_r": 2.0}     # how much wider than the segment the ribbon is (from the
# skill camera, 6-10 m off, a fist's 16 cm was a thread)
TRAIL = 0.12            # seconds of sweep a frame shows
SUB = 4                 # samples between two frames
SPEED_LO, SPEED_HI = 6.0, 24.0     # m/s: dark below, full above


def catmull(P, sub):
    n = len(P)
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / sub
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return np.array(out)


def limb(track, widen, fps, tint):
    """One limb's ribbon every frame: [(pos, nor, uv, col)], the vertex count, the indices."""
    base, tip = np.array(track["base"], np.float64), np.array(track["tip"], np.float64)
    mid, half = (base + tip) / 2, (tip - base) / 2 * widen
    a_s, b_s = catmull(mid - half, SUB), catmull(mid + half, SUB)
    centre = (a_s + b_s) / 2
    speed = np.r_[0, np.linalg.norm(np.diff(centre, axis=0), axis=1) * fps * SUB]
    k = np.ones(SUB * 2) / (SUB * 2)
    speed = np.convolve(speed, k, mode="same")
    n_samples = int(round(TRAIL * fps * SUB)) + 1
    nv = n_samples * 2
    idx = []
    for i in range(n_samples - 1):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        idx += [a, b, c, b, d, c]
    frames = []
    for f in range(len(base)):
        js = np.clip(np.arange(f * SUB, f * SUB - n_samples, -1), 0, None)          # newest first
        age = np.arange(n_samples) / (n_samples - 1)
        bright = np.clip((speed[js] - SPEED_LO) / (SPEED_HI - SPEED_LO), 0, 1) * (1 - age) ** 1.5
        pos = np.empty((nv, 3)); pos[0::2] = a_s[js]; pos[1::2] = b_s[js]
        side = b_s[js] - a_s[js]
        along = np.gradient(centre[js], axis=0)
        nrm = np.cross(side, along); nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        nor = np.repeat(nrm, 2, axis=0)
        uv = np.zeros((nv, 4)); uv[0::2, 0] = age; uv[1::2, 0] = age; uv[0::2, 1] = 0.0; uv[1::2, 1] = 1.0
        col = np.zeros((nv, 4), dtype=np.uint8)
        rgb = (np.clip(np.outer(bright, tint), 0, 1) * 255).astype(np.uint8)
        col[0::2, :3] = rgb; col[1::2, :3] = rgb
        a = (np.clip(bright, 0, 1) * 255).astype(np.uint8)
        col[0::2, 3] = a; col[1::2, 3] = a
        frames.append((pos, nor, uv, col))
    return frames, nv, np.array(idx, dtype=np.int32)


def write(path, fps, frames, idx):
    body = bytearray()
    offsets = []
    head = 24
    for pos, nor, uv, col in frames:
        offsets.append(head + len(body))
        body += struct.pack("<ii", 1, 0)                                   # records, lights
        body += struct.pack("<iiii", 1, len(pos), len(idx), 0)             # batch id, verts, indices, elements
        body += pos.astype("<f4").tobytes() + nor.astype("<f4").tobytes() + uv.astype("<f4").tobytes()
        body += col.tobytes() + idx.astype("<i4").tobytes()
    table = head + len(body)
    with open(path, "wb") as f:
        f.write(b"MFX1" + struct.pack("<ii", fps, len(frames)) + b"\0\0\0\0" + struct.pack("<q", table))
        f.write(body)
        f.write(np.array(offsets, dtype="<i8").tobytes())


def texture(path):
    """The band: brightest along its middle (a soft line), streaked along the sweep (u), fading at its far end."""
    w, h = 512, 128
    u = np.linspace(0, 1, w)[None, :]
    v = np.linspace(-1, 1, h)[:, None]
    rng = np.random.default_rng(7)
    streak = np.repeat(rng.random((h, 1)), w, 1)
    streak = np.clip(np.convolve(streak[:, 0], np.ones(5) / 5, mode="same"), 0, 1)[:, None] * np.ones((1, w))
    core = np.exp(-(v / 0.18) ** 2)
    glow = np.exp(-(v / 0.55) ** 2) * 0.45
    a = np.clip((core + glow * (0.6 + 0.4 * streak)) * (1 - u) ** 0.6, 0, 1)
    rgb = np.clip(0.75 + 0.25 * core, 0, 1)
    img = np.dstack([np.broadcast_to(rgb, a.shape)] * 3 + [a])
    Image.fromarray((img * 255).astype(np.uint8), "RGBA").save(path)


def main():
    st = json.load(open(os.path.join(DST, "tifa_strikes.json")))
    fps = st["fps"]
    os.makedirs(os.path.join(FX, "textures"), exist_ok=True)
    texture(os.path.join(FX, "textures", TEX))
    actions = []
    for name, (part, tint) in ACTIONS.items():
        clip = st["clips"][part]
        per = [limb(clip[k], w, fps, np.array(tint)) for k, w in LIMBS.items()]
        frames, idx, shift = [], [], 0
        for _, nv, ix in per:
            idx.append(ix + shift)
            shift += nv
        idx = np.concatenate(idx)
        for f in range(len(per[0][0])):
            parts = [p[0][f] for p in per]
            frames.append(tuple(np.concatenate([q[i] for q in parts]) for i in range(4)))
        write(os.path.join(FX, "fx_%s.bin" % name), fps, frames, idx)
        actions.append({"name": name, "part": part, "file": "fx_%s.bin" % name, "frames": len(frames), "fps": fps,
                        "duration": round(len(frames) / fps, 5), "loop": False, "max_lights": 0,
                        "batches": [{"id": 1, "kind": 0, "chunk": 0, "max_verts": shift, "max_indices": len(idx), "max_elems": 0,
                                     "uv1": False, "uv2": False, "layout": 0, "material": "MI_fx_" + MAT, "order": [3000, 0, 1]}]})
        print("fx %s (%s): %d frames, %d verts" % (name, part, len(frames), shift))
    json.dump({"fps": fps, "target": 6, "actions": actions}, open(os.path.join(FX, "fx_index.json"), "w"), indent=1)
    json.dump({MAT: {"used_by": "fx", "shader": "ROE/Particles/UnlitMaster", "kind": "cloth", "alpha_clip": False, "transparent": True,
                     "queue": 3000, "keywords": ["_COLORMODE_MULTIPLY", "_EMISSIONMODE_NONE"], "textures": {"_BaseMap": TEX}, "tiling": {},
                     "colors": {"_BaseColor": [1, 1, 1, 1], "_Color": [1, 1, 1, 1], "_EmissionColor": [0, 0, 0, 1],
                                "_OffsetOption": [1, 0, 0, 0], "_Emissive": [0, 0, 0, 1]},
                     "floats": {"_Blend": 0, "_SrcBlend": 5, "_DstBlend": 1, "_Cull": 0, "_ZWrite": 0, "_Surface": 1,
                                "_AlphaClip": 0, "_Cutoff": 0.5, "_ColorMode": 0}}},
              open(os.path.join(FX, "fx_materials.json"), "w"), indent=1)
    json.dump({TEX: {"wrap_u": "Clamp", "wrap_v": "Clamp", "srgb": False, "width": 512, "height": 128, "filter": "Bilinear"}},
              open(os.path.join(FX, "fx_textures.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
