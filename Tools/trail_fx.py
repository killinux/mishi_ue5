"""Trails and strikes for the effect player (MFX1: fx_<action>.bin + fx_index.json / fx_materials.json / fx_textures.json),
shared by Tools/tifa_fx.py (her fists and feet) and Tools/fiona_fx.py (her sword) - user 12-20 "现在想要多一些拖尾的效果" ->
"全做" (the list: a layered blade of light, the striking limb lit with a light that moves with it, sparks, a heat haze, the hits'
shock rings / speed lines / flash, a look per skill).

What a "limb" is here: a segment that sweeps (a fist's knuckle line, a foot from ankle to toe, a blade from hilt to tip), its
two ends every frame in the showcase's home frame (Unity's: metres, x right, y up, z ahead).  Per frame of an action:
  core   a narrow white-hot ribbon over the last `trail` seconds of the sweep            (kind 0, additive, HDR emission)
  glow   a wide ribbon in the skill's colour, its tail breaking up with glowing edges   (kind 0, additive, dissolve)
  haze   the air behind it bent, as hot air does                                        (kind 0, the Distortion master)
  sparks shed where the limb is fast, thrown on with its speed, falling, streaked       (kind 2: stretched along their flight)
  hits   at each hit: a shock ring across the strike, speed lines outward, a flash      (kind 0 ring, kind 2 lines, kind 1 flash)
  extra  the skill's own: arcs (lightning about a fist), drops (water), a splash burst  (kind 2 / kind 1)
  lights up to three: the fastest limbs, a hit's flash                                  (the player's FxLight0..2)
Everything is drawn here, the pictures too (textures/): no game file is needed.  The player's formats: Source/MishiUE/MishiFx.cpp.
"""
import json
import os
import struct

import numpy as np
from PIL import Image

SUB = 4                     # samples of a ribbon between two frames (Catmull-Rom)
RNG = np.random.default_rng(20)


# ------------------------------------------------------------------------------------------------------------ the pictures
def _save(path, rgba):
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA").save(path)


def textures(folder, prefix):
    """The pictures every look uses: <prefix>_core / _glow / _noise / _haze / _dot / _ring .png.  Returns {role: file name}."""
    os.makedirs(folder, exist_ok=True)
    w, h = 512, 128
    u = np.linspace(0, 1, w)[None, :]
    v = np.linspace(-1, 1, h)[:, None]
    rng = np.random.default_rng(7)
    streak = np.clip(np.convolve(rng.random(h), np.ones(5) / 5, mode="same"), 0, 1)[:, None] * np.ones((1, w))
    out = {}
    # core: a hard bright line, a thin halo; fading along the sweep
    a = np.clip(np.exp(-(v / 0.10) ** 2) + 0.35 * np.exp(-(v / 0.35) ** 2), 0, 1) * (1 - u) ** 0.5
    out["core"] = prefix + "_core.png"
    _save(os.path.join(folder, out["core"]), np.dstack([np.ones_like(a)] * 3 + [a]))
    # glow: soft, wide, streaked along the sweep
    a = np.clip((np.exp(-(v / 0.45) ** 2) * (0.55 + 0.45 * streak)) * (1 - u) ** 0.8, 0, 1)
    out["glow"] = prefix + "_glow.png"
    _save(os.path.join(folder, out["glow"]), np.dstack([np.ones_like(a)] * 3 + [a]))
    # noise: what the dissolve eats first (fractal value noise, 256 px, tiling)
    n = np.zeros((256, 256))
    for octave, amp in ((8, 0.5), (16, 0.25), (32, 0.15), (64, 0.1)):
        g = rng.random((octave, octave))
        n += amp * np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((256, 256), Image.BICUBIC), np.float64) / 255
    n = (n - n.min()) / (n.max() - n.min())
    out["noise"] = prefix + "_noise.png"
    _save(os.path.join(folder, out["noise"]), np.dstack([n, n, n, np.ones_like(n)]))
    # haze: a normal map of the noise (r = x, g = y as the Distortion master reads them, a = 1)
    gy, gx = np.gradient(n * 6.0)
    out["haze"] = prefix + "_haze.png"
    _save(os.path.join(folder, out["haze"]), np.dstack([0.5 - gx * 0.5, 0.5 - gy * 0.5, np.ones_like(n), np.ones_like(n)]))
    # hazemask: where the bent air is - the Distortion master's opacity is the vertex alpha x this red (no picture alpha):
    # without it the haze ribbon was a hard-edged sheet, and its colour (the picture behind x the vertex colour) a dark one
    a = np.clip(np.exp(-(v / 0.5) ** 2) * (1 - u) ** 0.7, 0, 1)
    out["hazemask"] = prefix + "_hazemask.png"
    _save(os.path.join(folder, out["hazemask"]), np.dstack([a, a, a, np.ones_like(a)]))
    # dot: a soft round spot (sparks, drops, a flash)
    yy, xx = np.mgrid[-1:1:128j, -1:1:128j]
    r = np.sqrt(xx ** 2 + yy ** 2)
    a = np.clip(np.exp(-(r / 0.35) ** 2) + 0.25 * np.exp(-(r / 0.8) ** 2), 0, 1) * (r < 1)
    out["dot"] = prefix + "_dot.png"
    _save(os.path.join(folder, out["dot"]), np.dstack([np.ones_like(a)] * 3 + [a]))
    # ring: a thin bright rim with a soft inside (a shock wave)
    a = np.clip(np.exp(-((r - 0.82) / 0.07) ** 2) + 0.25 * np.exp(-((r - 0.6) / 0.25) ** 2), 0, 1) * (r < 1)
    out["ring"] = prefix + "_ring.png"
    _save(os.path.join(folder, out["ring"]), np.dstack([np.ones_like(a)] * 3 + [a]))
    return out


def materials(tex, prefix, haze_strength=0.03):
    """fx_materials.json entries: the game's particle shaders' names (Tools/mishi_fx.py builds them as masters)."""
    def unlit(t, extra_kw=(), floats=None, textures_=None):
        d = {"used_by": "fx", "shader": "ROE/Particles/UnlitMaster", "kind": "cloth", "alpha_clip": False, "transparent": True,
             "queue": 3000, "keywords": ["_COLORMODE_MULTIPLY", "_EMISSIONMODE_SELF"] + list(extra_kw),
             "textures": dict({"_BaseMap": t}, **(textures_ or {})), "tiling": {},
             "colors": {"_BaseColor": [1, 1, 1, 1], "_Color": [1, 1, 1, 1], "_EmissionColor": [0, 0, 0, 1], "_OffsetOption": [1, 0, 0, 0],
                        "_Emissive": [0, 0, 0, 1]},
             "floats": dict({"_Blend": 0, "_SrcBlend": 5, "_DstBlend": 1, "_Cull": 0, "_ZWrite": 0, "_Surface": 1, "_AlphaClip": 0,
                             "_Cutoff": 0.5, "_ColorMode": 0}, **(floats or {}))}
        return d
    return {
        prefix + "_core": unlit(tex["core"]),
        prefix + "_glow": unlit(tex["glow"], ["DISSOLVE"], {"_DissolveWidth": 0.06, "_DissolveSoftness": 0.08, "_DissolveEdgeSoftness": 0.04,
                                                             "_DissolveMode": 0}, {"_DissolveMap": tex["noise"]}),
        prefix + "_spark": unlit(tex["dot"]),
        prefix + "_ring": unlit(tex["ring"]),
        prefix + "_haze": {"used_by": "fx", "shader": "Pinkcore/Particles/Distortion", "kind": "cloth", "alpha_clip": False, "transparent": True,
                           "queue": 3000, "keywords": ["ALPHA_MASK"], "textures": {"_DistortNormalMap": tex["haze"], "_ColorMask": tex["hazemask"]},
                           "tiling": {}, "colors": {}, "floats": {"_DistortStrength": haze_strength, "_Cull": 0, "_EnableAlphaMask": 1}},
    }


# ------------------------------------------------------------------------------------------------------------ geometry
def catmull(P, sub=SUB):
    n = len(P)
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / sub
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return np.array(out)


class Limb:
    """A sweeping segment: base / tip per frame (home frame, metres), widened about its middle; its speed per sample."""

    def __init__(self, base, tip, widen, fps):
        base, tip = np.asarray(base, np.float64), np.asarray(tip, np.float64)
        mid, half = (base + tip) / 2, (tip - base) / 2 * widen
        self.a, self.b = catmull(mid - half), catmull(mid + half)
        self.c = (self.a + self.b) / 2
        self.tip = np.asarray(tip, np.float64)
        sp = np.r_[0, np.linalg.norm(np.diff(self.c, axis=0), axis=1) * fps * SUB]
        self.speed = np.convolve(sp, np.ones(SUB * 2) / (SUB * 2), mode="same")
        self.vel = np.gradient(self.c, axis=0) * fps * SUB
        self.frames = len(base)
        self.fps = fps


def ribbon(limb, f, trail, width, bright_of, colour, emission, dissolve_tail=0.0, alpha=1.0, white=False):
    """The limb's sweep over the last `trail` seconds at frame f as a strip: (pos, nor, u0, u1, u2, col, idx).  The strip is
    `width` x the limb's (widened) segment about its middle; bright_of(speed) in 0..1 x (1 - age)^1.5."""
    n = int(round(trail * limb.fps * SUB)) + 1
    js = np.clip(np.arange(f * SUB, f * SUB - n, -1), 0, None)
    age = np.arange(n) / (n - 1)
    bright = bright_of(limb.speed[js]) * (1 - age) ** 1.5 * alpha
    # (a dark strip is still drawn, at alpha 0: the player gives a batch's section ONE triangle list - the longest of its
    # frames - and only moves the vertices frame by frame, so a batch's strips must be the same every frame.  12-20: a strip
    # left out when dark tied the others' vertices into triangles across the picture - a frame of stone round the sky)
    mid = limb.c[js]
    half = (limb.b[js] - limb.a[js]) / 2 * width
    pos = np.empty((2 * n, 3)); pos[0::2] = mid - half; pos[1::2] = mid + half
    side, along = half, np.gradient(mid, axis=0)
    nrm = np.cross(side, along); nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    nor = np.repeat(nrm, 2, axis=0)
    u0 = np.zeros((2 * n, 4)); u0[:, 0] = np.repeat(age, 2); u0[1::2, 1] = 1.0
    u1 = np.zeros((2 * n, 4)); u1[:, 2] = np.repeat(np.clip(age * dissolve_tail, 0, 1), 2)      # (offset xy, dissolve, distortion)
    u2 = np.zeros((2 * n, 4)); u2[:, :3] = np.repeat(np.outer(bright, emission), 2, axis=0)    # emission colour (HDR)
    col = np.zeros((2 * n, 4), np.uint8)
    col[:, :3] = 255 if white else (np.clip(np.repeat(np.outer(bright, colour), 2, axis=0), 0, 1) * 255).astype(np.uint8)
    col[:, 3] = (np.clip(np.repeat(bright, 2), 0, 1) * 255).astype(np.uint8)
    idx = []
    for i in range(n - 1):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        idx += [a, b, c, b, d, c]
    return pos, nor, u0, u1, u2, col, np.array(idx, np.int32)


def concat(parts):
    """Strips of one batch in one record."""
    parts = [p for p in parts if p is not None]
    if not parts:
        return None
    out, shift, idx = [[] for _ in range(6)], 0, []
    for p in parts:
        for k in range(6):
            out[k].append(p[k])
        idx.append(p[6] + shift)
        shift += len(p[0])
    return tuple(np.concatenate(x) for x in out) + (np.concatenate(idx),)


def quads(n):
    idx = []
    for e in range(n):
        a = 4 * e
        idx += [a, a + 1, a + 2, a + 1, a + 3, a + 2]
    return np.array(idx, np.int32)


def streaks(heads, tails, half_width, colour, emission, alpha):
    """Kind 2 elements (stretched along head -> tail, the player turns them to the view): (elems, tb, u0, u1, u2, col, idx)."""
    ne = len(heads)
    if ne == 0:
        return None
    elems = np.concatenate([heads, tails, np.asarray(half_width, np.float64).reshape(-1, 1)], axis=1)
    tb = np.tile(np.array([[0, -1], [0, 1], [1, -1], [1, 1]], np.float64), (ne, 1))
    # (the dot picture stretched over the streak: along it u, across it v)
    u0 = np.tile(np.array([[0, 0, 0, 0], [0, 1, 0, 0], [1, 0, 0, 0], [1, 1, 0, 0]], np.float64), (ne, 1))
    a = np.repeat(np.clip(alpha, 0, 1), 4)
    colour = np.broadcast_to(np.asarray(colour, np.float64), (ne, 3))
    emission = np.broadcast_to(np.asarray(emission, np.float64), (ne, 3))
    u1 = np.zeros((4 * ne, 4))
    u2 = np.zeros((4 * ne, 4)); u2[:, :3] = np.repeat(emission * np.clip(alpha, 0, 1)[:, None], 4, axis=0)
    col = np.zeros((4 * ne, 4), np.uint8)
    col[:, :3] = (np.clip(np.repeat(colour, 4, axis=0) * a[:, None], 0, 1) * 255).astype(np.uint8)
    col[:, 3] = (a * 255).astype(np.uint8)
    return elems, tb, u0, u1, u2, col, quads(ne)


def billboards(centres, size, colour, emission, alpha):
    """Kind 1 elements (squares turned to the view, 4 vertices each): (centres, offsets, u0, u1, u2, col, idx)."""
    ne = len(centres)
    if ne == 0:
        return None
    s = np.repeat(np.asarray(size, np.float64).reshape(-1), 4)
    corner = np.tile(np.array([[-1, -1, 0], [-1, 1, 0], [1, -1, 0], [1, 1, 0]], np.float64), (ne, 1))
    offsets = corner * s[:, None]
    u0 = np.zeros((4 * ne, 4)); u0[:, 0] = (corner[:, 0] + 1) / 2; u0[:, 1] = (corner[:, 1] + 1) / 2
    a = np.repeat(np.clip(alpha, 0, 1), 4)
    colour = np.broadcast_to(np.asarray(colour, np.float64), (ne, 3))
    emission = np.broadcast_to(np.asarray(emission, np.float64), (ne, 3))
    u1 = np.zeros((4 * ne, 4))
    u2 = np.zeros((4 * ne, 4)); u2[:, :3] = np.repeat(emission * np.clip(alpha, 0, 1)[:, None], 4, axis=0)
    col = np.zeros((4 * ne, 4), np.uint8)
    col[:, :3] = (np.clip(np.repeat(colour, 4, axis=0) * a[:, None], 0, 1) * 255).astype(np.uint8)
    col[:, 3] = (a * 255).astype(np.uint8)
    return np.asarray(centres, np.float64), offsets, u0, u1, u2, col, quads(ne)


def ring(centre, normal, radius, colour, emission, alpha):
    """A flat square across `normal` carrying the ring picture (kind 0)."""
    n = np.asarray(normal, np.float64); n /= max(np.linalg.norm(n), 1e-9)
    t = np.cross(n, [0, 1, 0]) if abs(n[1]) < 0.9 else np.cross(n, [1, 0, 0])
    t /= np.linalg.norm(t); b = np.cross(n, t)
    c = np.asarray(centre, np.float64)
    pos = np.array([c - t * radius - b * radius, c - t * radius + b * radius, c + t * radius - b * radius, c + t * radius + b * radius])
    nor = np.tile(n, (4, 1))
    u0 = np.array([[0, 0, 0, 0], [0, 1, 0, 0], [1, 0, 0, 0], [1, 1, 0, 0]], np.float64)
    u1 = np.zeros((4, 4))
    u2 = np.zeros((4, 4)); u2[:, :3] = np.asarray(emission) * alpha
    col = np.zeros((4, 4), np.uint8); col[:, :3] = (np.clip(np.asarray(colour) * alpha, 0, 1) * 255).astype(np.uint8); col[:, 3] = int(np.clip(alpha, 0, 1) * 255)
    return pos, nor, u0, u1, u2, col, np.array([0, 1, 2, 1, 3, 2], np.int32)


# ------------------------------------------------------------------------------------------------------------ particles
class Particles:
    """Points thrown, falling, dying - simulated over the whole action once, read back per frame."""

    def __init__(self, frames, fps, gravity=-9.8, drag=1.5):
        self.frames, self.fps, self.g, self.drag = frames, fps, gravity, drag
        self.born = [[] for _ in range(frames)]

    def emit(self, f, pos, vel, life, size, colour, emission):
        if 0 <= f < self.frames:
            self.born[f].append((np.asarray(pos, np.float64), np.asarray(vel, np.float64), life, size, colour, emission))

    def run(self):
        """Per frame: arrays of the living (pos, vel, age 0..1, size, colour, emission)."""
        alive, out, dt = [], [], 1.0 / self.fps
        for f in range(self.frames):
            for p, v, life, size, c, e in self.born[f]:
                alive.append([p.copy(), v.copy(), 0.0, life, size, np.asarray(c, np.float64), np.asarray(e, np.float64)])
            nxt = []
            for q in alive:
                q[2] += dt
                if q[2] >= q[3]:
                    continue
                q[1] = q[1] * (1 - self.drag * dt) + np.array([0, self.g * dt, 0])
                q[0] = q[0] + q[1] * dt
                nxt.append(q)
            alive = nxt
            if alive:
                out.append((np.array([q[0] for q in alive]), np.array([q[1] for q in alive]), np.array([q[2] / q[3] for q in alive]),
                            np.array([q[4] for q in alive]), np.array([q[5] for q in alive]), np.array([q[6] for q in alive])))
            else:
                out.append(None)
        return out


# ------------------------------------------------------------------------------------------------------------ the file
def write(path, fps, frames):
    """frames: per frame (records, lights); a record = (batch id, kind, A, B, u0, u1 | None, u2 | None, col, idx, n elems)."""
    body = bytearray()
    offsets = []
    head = 24
    for records, lights in frames:
        offsets.append(head + len(body))
        body += struct.pack("<ii", len(records), len(lights))
        for bid, kind, A, B, u0, u1, u2, col, idx, ne in records:
            nv = len(u0)
            body += struct.pack("<iiii", bid, nv, len(idx), ne)
            body += np.asarray(A, "<f4").tobytes() + np.asarray(B, "<f4").tobytes() + np.asarray(u0, "<f4").tobytes()
            if u1 is not None:
                body += np.asarray(u1, "<f4").tobytes()
            if u2 is not None:
                body += np.asarray(u2, "<f4").tobytes()
            body += np.asarray(col, np.uint8).tobytes() + np.asarray(idx, "<i4").tobytes()
        for L in lights:
            body += np.asarray(L, "<f4").tobytes()
    table = head + len(body)
    with open(path, "wb") as f:
        f.write(b"MFX1" + struct.pack("<ii", fps, len(frames)) + b"\0\0\0\0" + struct.pack("<q", table))
        f.write(body)
        f.write(np.array(offsets, dtype="<i8").tobytes())


class Action:
    """One action's frames being put together: batches by name (kind, material), records per frame, lights per frame."""

    def __init__(self, name, part, frames, fps):
        self.name, self.part, self.fps = name, part, fps
        self.frames = [([], []) for _ in range(frames)]
        self.batches = {}            # name -> {"id", "kind", "material", "uv1", "uv2", "max_verts", "max_indices", "max_elems"}
        self.pending = {}            # (frame, batch name) -> [rec]: one record per batch and frame, made at save
        self.hit_points = []         # where the hits land: fx/hits_<name>.json (the slice's "burst" cues: burst_cues below)
        self.colour = (1.0, 1.0, 1.0)

    def batch(self, name, kind, material):
        if name not in self.batches:
            self.batches[name] = {"id": len(self.batches) + 1, "kind": kind, "material": material, "max_verts": 0, "max_indices": 0, "max_elems": 0}
        return self.batches[name]

    def add(self, f, name, kind, material, rec):
        """rec: kind 0 (pos, nor, u0, u1, u2, col, idx); kind 1 (centres, offsets, ...); kind 2 (elems, tb, ...).  Several of one
        batch in one frame (two rings at once) become one record: the player draws one record of a batch a frame."""
        if rec is None or not (0 <= f < len(self.frames)):
            return
        self.batch(name, kind, material)
        self.pending.setdefault((f, name), []).append(rec)

    def _merge(self):
        for (f, name), recs in sorted(self.pending.items()):
            b = self.batches[name]
            kind = b["kind"]
            A, B, u0, u1, u2, col = (np.concatenate([r[k] for r in recs]) for k in range(6))
            if kind == 0:
                idx, shift = [], 0
                for r in recs:
                    idx.append(r[6] + shift)
                    shift += len(r[2])
                idx = np.concatenate(idx).astype(np.int32)
                ne = 0
            else:
                ne = len(A)
                idx = quads(ne)            # (elements: quads in order - every frame's list a start of the longest)
            self.frames[f][0].append((b["id"], kind, A, B, u0, u1, u2, col, idx, ne))
            b["max_verts"] = max(b["max_verts"], len(u0))
            b["max_indices"] = max(b["max_indices"], len(idx))
            b["max_elems"] = max(b["max_elems"], ne)
        self.pending = {}

    def light(self, f, pos, colour_intensity, radius):
        if 0 <= f < len(self.frames) and len(self.frames[f][1]) < 3:
            self.frames[f][1].append(list(pos) + list(colour_intensity) + [radius])

    def save(self, folder, order_base=3000):
        self._merge()
        write(os.path.join(folder, "fx_%s.bin" % self.name), self.fps, self.frames)
        hp = os.path.join(folder, "hits_%s.json" % self.name)
        if self.hit_points:
            json.dump({"colour": [round(float(c), 3) for c in self.colour], "hits": self.hit_points}, open(hp, "w"), indent=1)
        elif os.path.isfile(hp):
            os.remove(hp)                                    # (this action's own list from an earlier bake)
        batches = []
        for name, b in sorted(self.batches.items(), key=lambda kv: kv[1]["id"]):
            # (draw order: haze first - it reads the picture behind - then glow, core, the rest)
            rank = {"haze": 0, "glow": 1, "core": 2}.get(name.split(":")[0], 3)
            batches.append({"id": b["id"], "kind": b["kind"], "chunk": 4, "max_verts": max(b["max_verts"], 4), "max_indices": max(b["max_indices"], 6),
                            "max_elems": b["max_elems"], "uv1": True, "uv2": True, "layout": 1, "material": "MI_fx_" + b["material"],
                            "order": [order_base, rank, b["id"]]})
        lights = max((len(fr[1]) for fr in self.frames), default=0)
        return {"name": self.name, "part": self.part, "file": "fx_%s.bin" % self.name, "frames": len(self.frames), "fps": self.fps,
                "duration": round(len(self.frames) / self.fps, 5), "loop": False, "max_lights": lights, "batches": batches}


def write_index(folder, actions, fps, mats, tex):
    json.dump({"fps": fps, "target": 6, "actions": actions}, open(os.path.join(folder, "fx_index.json"), "w"), indent=1)
    json.dump(mats, open(os.path.join(folder, "fx_materials.json"), "w"), indent=1)
    json.dump({f: {"wrap_u": "Repeat" if r in ("noise", "haze") else "Clamp", "wrap_v": "Repeat" if r in ("noise", "haze") else "Clamp",
                   "srgb": False, "width": 512, "height": 512, "filter": "Bilinear"} for r, f in tex.items()},
              open(os.path.join(folder, "fx_textures.json"), "w"), indent=1)


# ------------------------------------------------------------------------------------------------------------ the slice's cues
def hit_cues(hits, ghost_colour=None):
    """The hits' weight as slice cues (AMishiCouple's kinds 7-9; Tools/make_tifa_slice.py, Tools/make_fiona_slice.py): per hit
    (time, strong) the world's clock nearly stops for a moment of real time and the picture takes a blow (a strong hit longer and
    harder); while the blows come one after the other - closer than 1.2 s - she leaves ghosts behind in ghost_colour."""
    out = []
    merged = []                                              # [time, strong]: a punch's sound and its shake are one hit
    for t, strong in sorted(hits):
        if merged and t - merged[-1][0] < 0.1:
            merged[-1][1] = merged[-1][1] or strong
        else:
            merged.append([t, strong])
    for t, strong in merged:
        out.append({"time": round(t, 3), "kind": "hitstop", "duration": 0.08 if strong else 0.045, "amplitude": 0.05})
        out.append({"time": round(t, 3), "kind": "pulse", "duration": 0.3 if strong else 0.2, "amplitude": 0.7 if strong else 0.38})
    seen = [t for t, _ in merged]
    if ghost_colour is not None and seen:
        runs = [[seen[0], seen[0]]]
        for t in seen[1:]:
            if t - runs[-1][1] < 1.2:
                runs[-1][1] = t
            else:
                runs.append([t, t])
        for a, b in runs:
            # (a ghost every 0.07 s, each fading in 0.28 s: four at a time - 12-20: six every 0.05 s added up to white)
            out.append({"time": round(max(0.0, a - 0.45), 3), "kind": "afterimage", "duration": round(b - a + 0.75, 3), "frequency": 0.07,
                        "radius": 0.28, "colour": [round(float(c), 3) for c in ghost_colour]})
    return out


def burst_cues(fx_folder, action, amplitude=4.0):
    """The slice's "burst" cues (AMishiCouple's kind 10: live Niagara sparks) at the hits an action's bake found -
    fx/hits_<action>.json, written by Action.save: the hit's time from the clip's start, its place in the unit's space."""
    path = os.path.join(fx_folder, "hits_%s.json" % action)
    if not os.path.isfile(path):
        return []
    d = json.load(open(path))
    return [{"time": h["time"], "kind": "burst", "position": h["pos"], "colour": d["colour"], "amplitude": amplitude} for h in d["hits"]]


# ------------------------------------------------------------------------------------------------------------ a whole look
def hit_frames(limbs, times, fps):
    """At each hit time: the limb moving fastest just before it - (frame, limb, its tip, its direction)."""
    out = []
    for t in times:
        f = int(round(t * fps))
        best = None
        for L in limbs:
            lo, hi = max(0, (f - 4) * SUB), min(len(L.speed) - 1, (f + 1) * SUB)
            if hi <= lo:
                continue
            k = lo + int(np.argmax(L.speed[lo:hi]))
            if best is None or L.speed[k] > best[0]:
                best = (L.speed[k], L, k)
        if best is None:
            continue
        _, L, k = best
        d = L.vel[k] / max(np.linalg.norm(L.vel[k]), 1e-6)
        ft = min(f, L.frames - 1)
        out.append((f, L, L.tip[ft] if L.tip.ndim == 2 else L.c[k], d))
    return out


def bake(action, limbs, look, hits=(), extras=None):
    """Fill an Action: the layered trail of every limb, sparks, hits, lights (+ extras(action, limbs, particles) for a look's own).
    look: {"colour": (r, g, b) 0..1, "core": HDR emission of the core, "glow": of the glow, "trail": s, "lo" / "hi": m/s, "width":
    {"core", "glow", "haze"}, "sparks": per frame at full speed, "spark_colour", "prefix": material prefix, "light": peak}."""
    p = look["prefix"]
    colour = np.asarray(look["colour"], np.float64)
    lo, hi = look["lo"], look["hi"]

    def bright_of(s):
        return np.clip((s - lo) / (hi - lo), 0, 1)
    nframes = len(action.frames)
    sim = Particles(nframes, action.fps)
    # (a blade's white-hot line runs along its edge, not its middle: look["core_limbs"] - one per limb - carries the core instead)
    core_limbs = look.get("core_limbs") or limbs
    for f in range(nframes):
        cores, glows, hazes = [], [], []
        for L, LC in zip(limbs, core_limbs):
            trail = look.get("trail_of", {}).get(L, look["trail"])
            cores.append(ribbon(LC, f, trail, look["width"]["core"], bright_of, np.array([1, 1, 1]), np.asarray(look["core"]), 0.0))
            glows.append(ribbon(L, f, trail * 1.4, look["width"]["glow"], bright_of, colour, np.asarray(look["glow"]), dissolve_tail=0.95, alpha=0.8))
            hazes.append(ribbon(L, f, trail, look["width"]["haze"], bright_of, np.ones(3), np.zeros(3), 0.0, alpha=0.7, white=True))
        action.add(f, "glow", 0, p + "_glow", concat(glows))
        action.add(f, "core", 0, p + "_core", concat(cores))
        action.add(f, "haze", 0, p + "_haze", concat(hazes))
        # sparks where a limb is fast; the two fastest limbs carry a light
        lit = []
        for L in limbs:
            k = min(f * SUB, len(L.speed) - 1)
            b = float(bright_of(L.speed[k]))
            if b > 0.05 and look.get("sparks", 0) > 0:
                n = RNG.poisson(look["sparks"] * b)
                for _ in range(n):
                    j = max(0, k - RNG.integers(0, SUB))
                    at = L.a[j] + (L.b[j] - L.a[j]) * RNG.random()
                    v = L.vel[j] * 0.18 + RNG.normal(0, 1.6, 3) + np.array([0, 1.2, 0])
                    sim.emit(f, at, v, RNG.uniform(0.2, 0.45), RNG.uniform(0.004, 0.008), look.get("spark_colour", colour), np.asarray(look["core"]) * 0.6)
            if b > 0.25:
                lit.append((b, L.c[k]))
        for b, at in sorted(lit, key=lambda x: -x[0])[:2]:
            action.light(f, at, list(colour * look.get("light", 3.0) * b), 2.5)
    if extras:
        extras(action, limbs, sim)
    # the hits: a shock ring across the strike, speed lines, a flash, a light
    action.colour = tuple(colour)
    for f0, L, at, d in hit_frames(limbs, hits, action.fps):
        action.hit_points.append({"time": round(f0 / action.fps, 4), "pos": [round(float(v), 4) for v in at],
                                  "dir": [round(float(v), 4) for v in d]})
        for k in range(14):
            f = f0 + k
            t = k / 13.0
            action.add(f, "ring", 0, p + "_ring", ring(at, d, 0.12 + 0.85 * t ** 0.6, colour, np.asarray(look["core"]) * 0.8, (1 - t) ** 1.5))
        dirs = RNG.normal(0, 1, (16, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        for k in range(8):
            f = f0 + k
            t = k / 7.0
            heads = at + dirs * (0.15 + 0.9 * t)
            tails = at + dirs * (0.05 + 0.45 * t)
            action.add(f, "lines", 2, p + "_spark", streaks(heads, tails, np.full(16, 0.006), np.ones(3), np.asarray(look["core"]) * 0.7,
                                                            np.full(16, (1 - t) ** 1.2)))
        # (a flash of 0.35-0.6 m stood as a white disc over her - 12-20: small and short)
        for k in range(4):
            f = f0 + k
            t = k / 3.0
            action.add(f, "flash", 1, p + "_spark", billboards([at], [0.12 + 0.1 * t], np.ones(3), np.asarray(look["core"]) * 0.6, [(1 - t) ** 2]))
            action.light(f, at, list((colour * 0.5 + 0.5) * look.get("light", 3.0) * 2.2 * (1 - t) ** 2), 4.0)
    # the particles, as they fly
    for f, s in enumerate(sim.run()):
        if s is None:
            continue
        pos, vel, age, size, col, emi = s
        fade = (1 - age) ** 1.3
        tails = pos - vel * 0.025
        action.add(f, "sparks", 2, p + "_spark", streaks(pos, tails, size, col, emi * fade[:, None], fade))
    return action
