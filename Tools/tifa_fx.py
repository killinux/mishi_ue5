"""Mishi UE5: Tifa's strikes - trails, sparks, hits and a look per skill - baked for the effect player (Import/tifa_s01/fx/).
User 12-19 picked "技能没有声音和特效"; 12-20 "现在想要多一些拖尾的效果" -> "全做".

    python Tools/tifa_fx.py            (after Tools/tifa_build.py has written Import/tifa_s01/tifa_strikes.json)

Her game's effects are Cascade particle systems on textures shared across the game: neither UE Viewer nor our player takes
them.  What she strikes with is known: tifa_strikes.json has, every frame of each clip, the line of each fist's knuckles and
each foot from ankle to toe.  When she hits is her game's own word: her clips' notifies (Tools/ff7r_sound.py) - each camera
shake, and each sound of a punch / kick / upper / somersault.  Tools/trail_fx.py draws the rest (its docstring): a white-hot
core over a coloured glow whose tail breaks up, the air bent behind, sparks, at each hit a shock ring + speed lines + a flash,
the fastest limbs lit.  Per skill its own look:
  skill 1 (her ability, B_AtkBurst04)     gold, lightning about the fists
  skill 2 (limit 1, Somersault)           white light, the feet's sweep long - crescents
  skill 3 (limit 2, Dolphin Blow)         water: the sparks are drops, a ring of spray while she spins (her tornado), a splash
                                          and a ring on the ground where she lands (its "splash" sound)
  react 2 (her Vision)                    gold, fewer sparks
Her strikes are fast - 25-60 m/s for a fist in her spins (measured 12-20; Fiona's sword 3-12): the speeds are scaled to them.
"""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trail_fx as T  # noqa: E402
import ff7r_sound  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DST = os.path.join(ROOT, "Import", "tifa_s01")
FX = os.path.join(DST, "fx")
WORK = os.path.join(ROOT, "_work", "tifa_src")
ANIM = os.path.join(WORK, "anim_raw", "End", "Content", "GameContents", "Motion", "Player", "PC0002_Tifa", "Battle00")
PREFIX = "tifa_fx"
LIMBS = {"fist_l": 3.0, "fist_r": 3.0, "foot_l": 2.0, "foot_r": 2.0}     # how much wider the ribbon is than the segment
GOLD, LIGHT, WATER = (1.0, 0.76, 0.32), (0.78, 0.9, 1.0), (0.3, 0.72, 1.0)
BASE = {"trail": 0.12, "lo": 6.0, "hi": 24.0, "width": {"core": 0.55, "glow": 1.6, "haze": 2.2}, "sparks": 5, "light": 3.0, "prefix": PREFIX}
ACTIONS = {
    "skill1": ("skill_01", "B_AtkBurst04_0", dict(BASE, colour=GOLD, core=(10, 9, 7), glow=tuple(np.array(GOLD) * 5), theme="lightning")),
    # (white light read as nothing on the bright stage at the glow of the others - 12-20: stronger)
    "skill2": ("skill_02", "B_AtkLimit01_0", dict(BASE, colour=LIGHT, core=(14, 15, 16), glow=tuple(np.array(LIGHT) * 9), theme="crescent")),
    "skill3": ("skill_03", "B_AtkLimit02_0", dict(BASE, colour=WATER, core=(7, 9, 11), glow=tuple(np.array(WATER) * 5), theme="water",
                                                spark_colour=(0.75, 0.9, 1.0))),
    "react2": ("react_02", "B_Vision01_0", dict(BASE, colour=GOLD, core=(9, 8, 6), glow=tuple(np.array(GOLD) * 4), sparks=2, theme=None)),
}
STRIKE_WORDS = ("punch", "kick", "upper", "sumersult", "hand")


def known_names():
    se = {os.path.splitext(f)[0] for f in os.listdir(os.path.join(WORK, "se"))} if os.path.isdir(os.path.join(WORK, "se")) else set()
    return se


def events(anim, length):
    """(hit times, {sound name: [times]}) from the clip's own notifies."""
    path = os.path.join(ANIM, anim + ".uasset")
    if not os.path.isfile(path):
        print("  (no %s - Tools/make_tifa_slice.py saves it from the game) - no hits" % path)
        return [], {}
    ev = ff7r_sound.anim_notifies(path, length, known_names())
    sounds = {}
    for e in ev:
        if e["kind"] == "EndAnimNotifyPlayCharacterSound" and e.get("name"):
            sounds.setdefault(e["name"], []).append(e["time"])
    hits = [e["time"] for e in ev if e["kind"] == "EndBattleCameraShakeNotify"]
    hits += [t for n, ts in sounds.items() if any(w in n.lower() for w in STRIKE_WORDS) for t in ts]
    hits = sorted(hits)
    merged = []
    for t in hits:
        if not merged or t - merged[-1] > 0.1:
            merged.append(t)
    return merged, sounds


def lightning(action, limbs, sim, look):
    """Arcs about a fast fist: a few short jagged lines, new every frame."""
    rng = np.random.default_rng(3)
    for f in range(len(action.frames)):
        heads, tails, alpha = [], [], []
        for L in limbs[:2]:                                  # (the fists)
            k = min(f * T.SUB, len(L.speed) - 1)
            b = float(np.clip((L.speed[k] - look["lo"]) / (look["hi"] - look["lo"]), 0, 1))
            if b < 0.45:
                continue
            for _ in range(2):
                p = L.c[k].copy()
                d = rng.normal(0, 1, 3); d /= np.linalg.norm(d)
                for _ in range(5):
                    q = p + (d + rng.normal(0, 0.7, 3)) * 0.05
                    heads.append(q); tails.append(p); alpha.append(b)
                    p = q
        if heads:
            action.add(f, "arcs", 2, PREFIX + "_spark", T.streaks(np.array(heads), np.array(tails), np.full(len(heads), 0.0035),
                                                                 (1.0, 0.95, 0.8), np.array([10, 8, 4]), np.array(alpha)))


def water(action, limbs, sim, look, sounds):
    """Spray while she spins (her tornado: from its sound on), a splash and a ring on the ground at the end (its splash)."""
    rng = np.random.default_rng(5)
    fps = action.fps
    centre = lambda f: np.mean([L.c[min(f * T.SUB, len(L.c) - 1)] for L in limbs], axis=0)
    for t0 in sounds.get("B_AtkLimit02_0_tornado", []):
        for f in range(int(t0 * fps), min(int((t0 + 1.5) * fps), len(action.frames))):
            c = centre(f)
            for _ in range(6):
                a = rng.uniform(0, 2 * np.pi)
                r = rng.uniform(0.5, 1.0)
                at = c + np.array([np.cos(a) * r, rng.uniform(-0.6, 0.6), np.sin(a) * r])
                tang = np.array([-np.sin(a), 0.4, np.cos(a)]) * rng.uniform(4, 7)
                sim.emit(f, at, tang, rng.uniform(0.3, 0.6), rng.uniform(0.006, 0.012), (0.7, 0.9, 1.0), np.array([3, 5, 7]))
    # Dolphin Blow's end: the water bursts up from the ground under her (its "splash" sound) - a column of drops, falling back,
    # and a ring running out over the ground
    for t0 in sounds.get("B_AtkLimit02_0_splash", []):
        f0 = int(t0 * fps)
        c = centre(min(f0, len(action.frames) - 1))
        ground = np.array([c[0], 0.02, c[2]])
        for _ in range(260):
            a = rng.uniform(0, 2 * np.pi)
            r = rng.uniform(0, 0.45)
            v = np.array([np.cos(a) * rng.uniform(0.5, 2.5), rng.uniform(6, 13), np.sin(a) * rng.uniform(0.5, 2.5)])
            sim.emit(f0 + rng.integers(0, 6), ground + np.array([np.cos(a) * r, 0.05, np.sin(a) * r]), v, rng.uniform(0.8, 1.5),
                     rng.uniform(0.015, 0.035), (0.8, 0.93, 1.0), np.array([5, 8, 12]))
        for k in range(42):
            t = k / 41.0
            action.add(f0 + k, "ring", 0, PREFIX + "_ring", T.ring(ground, (0, 1, 0), 0.3 + 2.6 * t ** 0.5, look["colour"], np.array([8, 14, 22]),
                                                                  (1 - t) ** 1.2))


def main():
    st = json.load(open(os.path.join(DST, "tifa_strikes.json")))
    fps = st["fps"]
    os.makedirs(os.path.join(FX, "textures"), exist_ok=True)
    for old in glob.glob(os.path.join(FX, "fx_*.bin")):
        os.remove(old)                                       # (this script's own bake from before)
    tex = T.textures(os.path.join(FX, "textures"), PREFIX)
    actions = []
    for name, (part, anim, look) in ACTIONS.items():
        clip = st["clips"][part]
        frames = len(clip["fist_l"]["tip"])
        limbs = [T.Limb(clip[k]["base"], clip[k]["tip"], w, fps) for k, w in LIMBS.items()]
        hits, sounds = events(anim, frames / fps)
        if look.get("theme") == "crescent":
            look = dict(look, trail_of={limbs[2]: 0.22, limbs[3]: 0.22})
        theme = look.get("theme")

        def extras(action, limbs, sim, look=look, sounds=sounds, theme=theme):
            if theme == "lightning":
                lightning(action, limbs, sim, look)
            elif theme == "water":
                water(action, limbs, sim, look, sounds)
        action = T.Action(name, part, frames, fps)
        T.bake(action, limbs, look, hits=hits, extras=extras)
        actions.append(action.save(FX))
        size = os.path.getsize(os.path.join(FX, "fx_%s.bin" % name)) / 1e6
        print("fx %s (%s): %d frames, %d hits, batches %s, %.1f MB" % (name, part, frames, len(hits), sorted(action.batches), size))
    T.write_index(FX, actions, fps, T.materials(tex, PREFIX), tex)


if __name__ == "__main__":
    main()
