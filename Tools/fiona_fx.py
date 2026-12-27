"""Mishi UE5: Fiona's sword - trails, sparks, hits and a look per skill - baked for the effect player (Import/fiona_s01/fx/:
fx_<action>.bin, fx_index.json, fx_materials.json, fx_textures.json).  User 12-06 "加上特效和语音" (the first trails: her game's
gradient and wind pictures on one ribbon); 12-20 "现在想要多一些拖尾的效果" -> "全做": Tools/trail_fx.py's layers, as Tifa's.

    python Tools/fiona_fx.py            (after Blender's Tools/fiona_swings.py has written Import/fiona_s01/fiona_swings.json)

Her game's effects are Niagara systems: neither UE Viewer nor our player can take them.  What she swings is known, though:
fiona_swings.json has her blade's hilt and tip every frame of each clip (Blender armature space, cm, her front -Y -> the home
frame: (-x, z, -y) / 100).  The blade (72.8 cm) is the limb: its glow and the bent air over the whole sweep, its white-hot core
along the outer fifth only (the edge's path), and her game's own wind wisps (T_AuraLine_04) on the sweep as a fourth layer.
Her hits: the swings' peaks of 12 m/s and more (the swing sounds of Tools/make_fiona_slice.py too; 50 m/s and more: strong).
Per skill:
  skill 1   ice blue
  skill 2   flame - one great cut (62 m/s): its sweep leaves the blade and flies on ahead, widening (a sword wave)
  skill 3   storm violet, lightning along the blade while it is fast
  react 1   silver, fewer sparks
The speeds below are the blade's middle's (half the tip's in a cut about the hilt): 2.5 m/s dark, 10 full.
"""
import json
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trail_fx as T  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DST = os.path.join(ROOT, "Import", "fiona_s01")
FX = os.path.join(DST, "fx")
TEX_DIR = r"D:\vindictus_exports\fiona_fx\VindictusRoot\VFX\Tex"
WIND = (r"Trail\T_AuraLine_04.png", "fiona_fx_wind.png")
WIND_TINT = (0.80, 0.92, 1.0)
PREFIX = "fiona_fx"
HIT_SPEED, STRONG_SPEED = 12.0, 50.0                 # m/s of the tip (fiona_swings.json's "swings")
ICE, FLAME, STORM, SILVER = (0.55, 0.82, 1.0), (1.0, 0.55, 0.22), (0.66, 0.52, 1.0), (0.85, 0.92, 1.0)
BASE = {"trail": 0.16, "lo": 2.5, "hi": 10.0, "width": {"core": 1.0, "glow": 1.0, "haze": 1.15}, "sparks": 4, "light": 3.0, "prefix": PREFIX}
ACTIONS = {
    "skill1": ("skill_01", dict(BASE, colour=ICE, core=(9, 11, 14), glow=tuple(np.array(ICE) * 5), theme=None)),
    "skill2": ("skill_02", dict(BASE, colour=FLAME, core=(16, 11, 6), glow=tuple(np.array(FLAME) * 6), sparks=7, theme="wave")),
    "skill3": ("skill_03", dict(BASE, colour=STORM, core=(11, 10, 16), glow=tuple(np.array(STORM) * 5), theme="storm")),
    "react1": ("react_01", dict(BASE, colour=SILVER, core=(8, 9, 10), glow=tuple(np.array(SILVER) * 3.5), sparks=2, theme=None)),
}
GHOST = {part: look["colour"] for part, look in ACTIONS.values()}       # (her ghosts' colours: Tools/make_fiona_slice.py)


def to_unity(p):
    p = np.asarray(p, dtype=np.float64)
    return np.stack([-p[..., 0], p[..., 2], -p[..., 1]], axis=-1) / 100.0


def hits(clip):
    """[(time, strong)] of a clip of fiona_swings.json."""
    return [(s["time"], s["speed"] >= STRONG_SPEED) for s in clip.get("swings", []) if s["speed"] >= HIT_SPEED]


def wind_material(tex):
    """Her game's look of before: the picture's own colour x the vertex colour, added (no emission)."""
    return {"used_by": "fx", "shader": "ROE/Particles/UnlitMaster", "kind": "cloth", "alpha_clip": False, "transparent": True, "queue": 3000,
            "keywords": ["_COLORMODE_MULTIPLY", "_EMISSIONMODE_NONE"], "textures": {"_BaseMap": tex}, "tiling": {},
            "colors": {"_BaseColor": [1, 1, 1, 1], "_Color": [1, 1, 1, 1], "_EmissionColor": [0, 0, 0, 1], "_OffsetOption": [1, 0, 0, 0],
                       "_Emissive": [0, 0, 0, 1]},
            "floats": {"_Blend": 0, "_SrcBlend": 5, "_DstBlend": 1, "_Cull": 0, "_ZWrite": 0, "_Surface": 1, "_AlphaClip": 0, "_Cutoff": 0.5,
                       "_ColorMode": 0}}


def brightness(look):
    return lambda s: np.clip((s - look["lo"]) / (look["hi"] - look["lo"]), 0, 1)


def wind(action, blade, look):
    bright = brightness(look)
    for f in range(len(action.frames)):
        action.add(f, "wind", 0, PREFIX + "_wind", T.ribbon(blade, f, look["trail"] * 1.3, 1.0, bright, np.array(WIND_TINT) * 0.8, np.zeros(3),
                                                            alpha=0.8))


def wave(action, blade, look, times):
    """The great cut's sweep leaves the blade and flies on ahead (+z: her front), widening, rising a little, breaking up."""
    fps = action.fps
    for t0 in times:
        f0 = min(int(round(t0 * fps)) + 2, blade.frames - 1)
        pos, nor, u0, u1, u2, col, idx = T.ribbon(blade, f0, 0.2, 1.0, np.ones_like, np.asarray(look["colour"]), np.asarray(look["glow"]) * 1.3)
        c = pos.mean(axis=0)
        n = 26
        for k in range(1, n):
            t = k / (n - 1)
            a = (1 - t) ** 1.3
            p = c + (pos - c) * (1 + 0.9 * t) + np.array([0.0, 0.3 * t, 14.0 * k / fps])
            w1 = u1.copy(); w1[:, 2] = np.clip(u0[:, 0] * 0.6 + t * 0.7, 0, 1)        # (dissolving as it flies)
            c8 = col.copy(); c8[:, :3] = (c8[:, :3] * a).astype(np.uint8); c8[:, 3] = (c8[:, 3] * a).astype(np.uint8)
            action.add(f0 + k, "wave", 0, PREFIX + "_glow", (p, nor, u0, w1, u2 * a, c8, idx))
            action.add(f0 + k, "wavecore", 0, PREFIX + "_core", (p, nor, u0, u1, u2 * a * 0.5, c8, idx))


def storm(action, blade, look):
    """Arcs along the outer blade while it is fast: short jagged lines, new every frame."""
    rng = np.random.default_rng(11)
    bright = brightness(look)
    for f in range(len(action.frames)):
        k = min(f * T.SUB, len(blade.speed) - 1)
        b = float(bright(blade.speed[k]))
        if b < 0.45:
            continue
        heads, tails, alpha = [], [], []
        for _ in range(3):
            p = blade.a[k] + (blade.b[k] - blade.a[k]) * rng.uniform(0.35, 1.0)
            d = rng.normal(0, 1, 3); d /= np.linalg.norm(d)
            for _ in range(5):
                q = p + (d + rng.normal(0, 0.7, 3)) * 0.05
                heads.append(q); tails.append(p); alpha.append(b)
                p = q
        action.add(f, "arcs", 2, PREFIX + "_spark", T.streaks(np.array(heads), np.array(tails), np.full(len(heads), 0.0035), (0.85, 0.8, 1.0),
                                                             np.array([9, 8, 14]), np.array(alpha)))


def main():
    sw = json.load(open(os.path.join(DST, "fiona_swings.json")))
    os.makedirs(os.path.join(FX, "textures"), exist_ok=True)
    tex = T.textures(os.path.join(FX, "textures"), PREFIX)
    shutil.copy2(os.path.join(TEX_DIR, WIND[0]), os.path.join(FX, "textures", WIND[1]))
    tex["wind"] = WIND[1]
    mats = T.materials(tex, PREFIX)
    mats[PREFIX + "_wind"] = wind_material(WIND[1])
    actions = []
    for name, (part, look) in ACTIONS.items():
        clip = sw["clips"][part]
        fps = clip["fps"]
        base, tip = to_unity(clip["base"]), to_unity(clip["tip"])
        blade = T.Limb(base, tip, 1.0, fps)
        edge = T.Limb(base + (tip - base) * 0.8, tip + (tip - base) * 0.04, 1.0, fps)
        times = [t for t, _ in hits(clip)]
        look = dict(look, core_limbs=[edge])
        theme = look.get("theme")

        def extras(action, limbs, sim, look=look, theme=theme, blade=blade, clip=clip):
            wind(action, blade, look)
            if theme == "wave":
                wave(action, blade, look, [t for t, strong in hits(clip) if strong])
            elif theme == "storm":
                storm(action, blade, look)
        action = T.Action(name, part, len(tip), fps)
        T.bake(action, [blade], look, hits=times, extras=extras)
        actions.append(action.save(FX))
        size = os.path.getsize(os.path.join(FX, "fx_%s.bin" % name)) / 1e6
        print("fx %s (%s): %d frames, %d hits, batches %s, %.1f MB" % (name, part, len(tip), len(times), sorted(action.batches), size))
    T.write_index(FX, actions, 60, mats, tex)


if __name__ == "__main__":
    main()
