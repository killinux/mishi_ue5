"""slice.json of a showcase scene: one character on a battle stage, her battle motions on buttons.

Unity's MishiUeExport.ExportShowcase writes the raw facts (Import/<char>_<stage>/showcase.json, skill_sheet.json - the game's
own timelines: per action its body clip, hit times, sounds and voices with their start times, camera shakes).  This turns them
into the slice.json the game module reads (the eros slices' format plus "kind", phase labels, timed "cues", an "auto" playlist):

    python Tools/make_showcase.py Import/a08_s01

  parts   = her clips: loops (the battle stance, the showcase idle, the lying pose) and one-shots that go back to a loop
  phases  = the panel's buttons, one per action; phase_rules lead each button straight to its part
  cues    = per part, what the game's timeline does at which second: a sound, a voice line (jp / en), a camera shake, the
            unit's move (the dash to the one it attacks, the way back), the skill's own camera
  target  = where the one she fights stands (the stage's first enemy slot), in her space
  camera  = an orbit round her (the eros rig's numbers, made here: the game's battle camera is a fixed side view)
  anchor  = where she stands on the stage: the first player slot of the stage's formation, facing the enemy line

Also bakes the sky (Tools/mishi_sky.py; without the game's fog band unless --fog-band).  System Python.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx_deblock  # noqa: E402
import mishi_fbx  # noqa: E402
import mishi_sky  # noqa: E402

# the buttons, in order: (trigger, label, part, what follows a one-shot, seconds the auto mode stays when the part loops)
# the game's own misspellings of a clip's name (Lynn j08: recat_01 / recat_02; Rouffe g08: reac_t01)
CLIP_ALIASES = {"react_01": ("recat_01", "reac_t01"), "react_02": ("recat_02",)}
ACTIONS = [
    ("stance", "战斗站姿", "idle_01", None, (3.0, 4.0)),          # battle stance
    ("show", "展示", "idle_02", None, (5.0, 5.0)),                          # showcase idle
    ("react1", "互动 1", "react_01", "idle_02", None),
    ("react2", "互动 2", "react_02", "idle_02", None),
    ("skill1", "技能 1", "skill_01", "idle_01", None),
    ("skill2", "技能 2", "skill_02", "idle_01", None),
    ("skill3", "大招", "skill_03", "idle_01", None),                        # the super
    ("hurt", "受击", "hurt", "idle_01", None),
    ("down", "倒下", "die", "rip", (2.5, 3.0)),
    # the stance an ultra-rare suit has besides (g04, g05, a06 - a08 has none): the tenth button, key 0
    ("ur", "UR 姿态", "idle_ur01", None, (5.0, 5.0)),
]
# what the panel calls her: the heroine and the suit's name in the game (BattleSuitName: suit_Ines_8, suit_Ines_6, suit_Luf_5)
TITLES = {"a08": "伊娜丝 · 嫉妒女神（a08）", "a06": "伊娜丝 · 审音者（a06）", "g05": "露妃 · 丰收圣女（g05）",
          # (the game's BattleSuitName: suit_Lynn_8_name = 赤血霸王 / Crimson Overlord; Lynn's models are the j ones)
          "j08": "琳恩 · 赤血霸王（j08）",
          # suit_Luf_8_name = 皎绫丽装; her water skill (汹涌水幕) is skill 2
          "g08": "露妃 · 皎绫丽装（g08）",
          # suit_Amano_2_name = 寂静之冕 ("Crown of Silence"); her skills 秽液残舞 / 畸肉突涌 are black liquid
          "m02": "天乃宫妃 · 寂静之冕（m02）",
          # suit_Ines_13_name = 圣狩者 ("O Holy Hunter", the 12-11 update); skills 寒锋破雪 / 寒锋制裁 (frost blade)
          "a13": "伊娜丝 · 圣狩者（a13）",
          # suit_Fen_9_name = 宠溺女神 ("The Goddess of Indulgence"; Fen = 芬妮克丝 Phoenix, letter h); skills 宠爱狙击 / 怒涛射击
          "h09": "芬妮克丝 · 宠溺女神（h09）",
          # suit_Kart_10_name = 摸金丽影 ("Tombshadow"; Kart = 卡蒂雅, letter b); skills 弹雨 / 枪斧处决 (user 12-20 "把卡蒂雅的摸金丽影的
          # 战斗和蜜室也加入进来"; her room is posture 19)
          "b10": "卡蒂雅 · 摸金丽影（b10）"}
# the skill sheet's actions that drive each part
SHEET_ACTION = {"skill_01": "skill1", "skill_02": "skill2", "skill_03": "skill3", "hurt": "hurt", "die": "die"}
# The unit's looping buff timeline - the "ur" aura of an ultra-rare suit: flames and sparks round her, FX_H_demonize_ur on the
# unit's pivot - is no part of hers: it burns beside them.  In battle, as the game has it: on the stance, the skills, a hit;
# not on the showcase idle and its reactions (the gallery's poses), and never where she is down.
AURA_PARTS = ("idle_01", "idle_ur01", "skill_01", "skill_02", "skill_03", "hurt")
AURA_NEVER = ("die", "rip")
AURA_FOLLOW = "Bip001 Pelvis"           # it stays under her hips (see AMishiCouple::StepAura)
# the auto mode's round: the buttons by trigger
AUTO = ["show", "react1", "show", "react2", "ur", "stance", "skill1", "stance", "skill2", "stance", "skill3", "stance", "hurt", "stance"]


# ---------------------------------------------------------------------------------------------------------------- bone cloth
# Hair, chains and skirt panels swing over the clips (Source/MishiUE/MishiSprings.h; the numbers are the presets of the Unity
# project's RoeBoneCloth, Magica Cloth 2's per 1/90 s).  A kind is told by the bone's name, first match wins.  What a08's
# clips do with these bones (anim_bone_motion): the skirt's chains, the sword's chain, the braid, the earring and the wrist's
# links are still in every clip; the skirt panels and her front locks are keyed in the skills (40-110 degrees) and still in
# the stances - there the keys stay what the cloth is pulled to.
SPRING_KINDS = [
    ("swag", re.compile(r"skirt_chain", re.I)),            # a chain hung between two points of the belt: both ends fastened
    ("chain", re.compile(r"^chain\d|dec_wrist|^tassel_|^accessories|^bone02[89]$", re.I)),
    # (g05's ribands - the shawl down her back and the two at her sides; their "_Dummy" bones are the chains' fixed roots.
    # Her clips key them all, and her hair: the keys are what the cloth is pulled to, the wind and the lag come on top)
    ("ribbon", re.compile(r"^riband_(?!.*dummy)", re.I)),
    # (g08's sun hat: two long ribbons hang from the bow at its band - Hat_bow tie00 is the bow, 04-05 and 06-07 the ribbons.
    # No clip keys them: without cloth they hung stiff through every turn of hers)
    ("hat", re.compile(r"^hat_bow", re.I)),
    ("skirt", re.compile(r"skirt", re.I)),
    ("hair", re.compile(r"hair|braid|bangs|hari", re.I)),
]
SPRING_SKIP = re.compile(r"chain_arm|breast", re.I)     # (the arm's chains are keyed and sit on one another: no length to swing)
SPRING_PRESETS = {
    # (the Unity presets pull hair and skirt back by 0.3 / 0.35 a step: under them a wind as strong as gravity moved a skirt
    # tip three centimetres.  Here both are looser, so the roof's wind shows; the keys of a skill are still what they follow.)
    "hair": {"gravity": 5.0, "damping": 0.05, "radius": 0.015, "restore": 0.18, "attenuation": 0.8, "limit_root": 15.0, "limit_tip": 50.0,
             "inertia": 0.3, "move_limit": 2.0, "world_inertia": 0.3, "world_move_limit": 2.0, "particle_limit": 3.0, "floor": False,
             "wind": 0.8, "colliders": ["head", "neck", "torso"]},
    "chain": {"gravity": 5.0, "damping": 0.05, "radius": 0.012, "restore": 0.12, "attenuation": 0.8, "limit_root": 30.0, "limit_tip": 80.0,
              "inertia": 0.5, "move_limit": 3.0, "world_inertia": 0.5, "world_move_limit": 3.0, "particle_limit": 4.0, "floor": True,
              "wind": 0.4, "colliders": ["hips", "thigh_l", "thigh_r", "calf_l", "calf_r", "head", "neck"]},
    "swag": {"gravity": 5.0, "damping": 0.08, "radius": 0.012, "restore": 0.12, "attenuation": 0.8, "limit_root": 30.0, "limit_tip": 80.0,
             "inertia": 0.5, "move_limit": 3.0, "world_inertia": 0.5, "world_move_limit": 3.0, "particle_limit": 4.0, "floor": False,
             "pin_tip": True, "wind": 0.5, "colliders": ["hips", "thigh_l", "thigh_r"]},
    "ribbon": {"gravity": 3.0, "damping": 0.1, "radius": 0.015, "restore": 0.16, "attenuation": 0.8, "limit_root": 10.0, "limit_tip": 45.0,
               "inertia": 0.3, "move_limit": 2.0, "world_inertia": 0.25, "world_move_limit": 1.5, "particle_limit": 3.0, "floor": False,
               "wind": 1.0, "colliders": ["hips", "thigh_l", "thigh_r", "torso"]},
    # ribbons hanging from a hat's brim, a hand beside her shoulder: free to swing out (a little looser at the root than a
    # riband sewn to her clothes), kept off her head, neck, chest and upper arms
    "hat": {"gravity": 3.0, "damping": 0.1, "radius": 0.012, "restore": 0.12, "attenuation": 0.8, "limit_root": 20.0, "limit_tip": 55.0,
            "inertia": 0.4, "move_limit": 2.0, "world_inertia": 0.35, "world_move_limit": 2.0, "particle_limit": 3.0, "floor": False,
            "wind": 1.0, "colliders": ["head", "neck", "torso", "upperarm_l", "upperarm_r"]},
    "skirt": {"gravity": 5.0, "damping": 0.15, "radius": 0.02, "restore": 0.2, "attenuation": 0.8, "limit_root": 5.0, "limit_tip": 35.0,
              "inertia": 0.3, "move_limit": 3.0, "depth_inertia": 0.3, "world_inertia": 0.15, "world_move_limit": 1.0,
              "world_turn_limit": 120.0, "max_distance_root": 0.03, "max_distance_tip": 0.25, "particle_limit": 4.0, "floor": True,
              # panel_gap: two chains whose roots are nearer than this (m) carry ONE panel - a06's front panel hangs on a left and
              # a right chain 9 cm apart; the cloth between them collides too (the standing leg's knee came through its middle)
              "wind": 1.0, "panel_gap": 0.12, "colliders": ["hips", "thigh_l", "thigh_r", "calf_l", "calf_r"]},
}
# the body the cloth lies against: capsules between two bones (radii in metres; a little inside the skin, so cloth that rests
# on it in the animated pose is not pushed off); offsets are cm in the bone's own axes as Unreal has them (+X up the head)
SPRING_COLLIDERS = [
    {"name": "hips", "a": "Bip001 Pelvis", "ra": 0.105},
    {"name": "thigh_l", "a": "Bip001 L Thigh", "b": "Bip001 L Calf", "ra": 0.08, "rb": 0.055},
    {"name": "thigh_r", "a": "Bip001 R Thigh", "b": "Bip001 R Calf", "ra": 0.08, "rb": 0.055},
    {"name": "calf_l", "a": "Bip001 L Calf", "b": "Bip001 L Foot", "ra": 0.055, "rb": 0.038},
    {"name": "calf_r", "a": "Bip001 R Calf", "b": "Bip001 R Foot", "ra": 0.055, "rb": 0.038},
    {"name": "torso", "a": "Bip001 Spine", "b": "Bip001 Spine2", "ra": 0.095, "rb": 0.105},
    {"name": "neck", "a": "Bip001 Neck", "b": "Bip001 Head", "ra": 0.042, "rb": 0.045},
    {"name": "head", "a": "Bip001 Head", "ra": 0.088, "offset_a": [8.0, -1.0, 0.0]},
    {"name": "upperarm_l", "a": "Bip001 L UpperArm", "b": "Bip001 L Forearm", "ra": 0.045, "rb": 0.036},
    {"name": "upperarm_r", "a": "Bip001 R UpperArm", "b": "Bip001 R Forearm", "ra": 0.045, "rb": 0.036},
]
# the wind over the castle's roof: where it blows to in her own space (x her right, z ahead), m/s2 on cloth of wind 1, the share
# of it that comes and goes, the seconds of its slowest gust
WIND = {"direction": [-0.85, 0.0, -0.5], "strength": 6.0, "gust": 0.75, "period": 3.4}


# A chain shorter than this (metres, root to tip in the bind pose) is a tight piece - a06's back panel lies on her buttocks,
# two chains of 21 cm - and gets the numbers of SHORT: under the long skirt's ones its tip was free to go 25 cm from where
# the clip has it, more than its own length.
SHORT_CHAIN = 0.35
WIDE_THIGH = (3.0, 3.5)       # cm the cloth's thigh may be wider than the skin's, at the hip and at the knee
GLUTE_MARGIN = 1.2            # cm a buttock's sphere stands beyond where the cloth rests
SHORT = {"limit_tip": 20.0, "restore": 0.3, "max_distance_root": 0.01, "max_distance_tip_share": 0.3}


def chains_of(names, bones, parents):
    """The chains among the named bones: lists of bone names, root first (a bone whose parent is not among them starts one)."""
    named = set(names)
    child = {}
    for i, b in enumerate(bones):
        p = bones[parents[i]] if parents[i] >= 0 else None
        if b in named and p in named:
            child.setdefault(p, b)
    out = []
    for i, b in enumerate(bones):
        if b in named and (bones[parents[i]] if parents[i] >= 0 else None) not in named:
            chain = [b]
            while chain[-1] in child:
                chain.append(child[chain[-1]])
            out.append(chain)
    return out


def without_knots(names, bones, parents, shortest=2):
    """The named bones that make chains of at least `shortest` bones once the knots are out: a knot is a bone two chains start
    at (the bow both ribbons hang from) - the solver follows one child of a bone, so the other ribbon would not swing at all,
    and the knot itself would swing as the first bone of the one it took.  A bone left alone (a loop of the bow) stays as the
    clip has it."""
    named = set(names)
    kids = {}
    for i, b in enumerate(bones):
        p = bones[parents[i]] if parents[i] >= 0 else None
        if b in named and p in named:
            kids.setdefault(p, []).append(b)
    knots = {b for b, k in kids.items() if len(k) > 1}
    chains = chains_of([b for b in names if b not in knots], bones, parents)
    return [b for chain in chains if len(chain) >= shortest for b in chain]


def springs(d):
    """The sets of bones the cloth solver takes, by kind, from the rig's own bone names (female_anim.json), and the body they
    lie against, fitted to the slice's own mesh (female.fbx)."""
    path = os.path.join(d, "female_anim.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        rig = json.load(f)
    bones, parents = rig["bones"], rig.get("parents") or [-1] * len(rig["bones"])
    fbx = None
    if os.path.isfile(os.path.join(d, "female.fbx")):
        try:
            fbx = mishi_fbx.meshes(os.path.join(d, "female.fbx"))
        except Exception as e:
            print("bone cloth: female.fbx not read (%s) - the stock colliders" % e)
    place = {k: np.array(v) / 100.0 for k, v in fbx["bones"].items()} if fbx else {}
    sets = []
    for kind, _ in SPRING_KINDS:
        names = []
        for b in bones:
            if SPRING_SKIP.search(b) or b.startswith("Bip001"):
                continue
            if next((k for k, rx in SPRING_KINDS if rx.search(b)), None) == kind:
                names.append(b)
        if kind == "hat":
            names = without_knots(names, bones, parents)
        if not names:
            continue
        short = []
        if kind == "skirt" and place:
            for chain in chains_of(names, bones, parents):
                pts = [place[b] for b in chain if b in place]
                length = sum(float(np.linalg.norm(q - p)) for p, q in zip(pts, pts[1:]))
                if len(pts) == len(chain) and 0.0 < length < SHORT_CHAIN:
                    short.append((chain, length))
        tight = {b for chain, _ in short for b in chain}
        rest = [b for b in names if b not in tight]
        if rest:
            sets.append(dict(SPRING_PRESETS[kind], kind=kind, bones=rest))
        if short:
            length = sum(L for _, L in short) / len(short)
            preset = dict(SPRING_PRESETS[kind], limit_tip=SHORT["limit_tip"], restore=SHORT["restore"], max_distance_root=SHORT["max_distance_root"],
                          max_distance_tip=round(SHORT["max_distance_tip_share"] * length, 3))
            sets.append(dict(preset, kind=kind + "_short", bones=[b for chain, _ in short for b in chain]))
    if not sets:
        return None
    panels(sets, fbx, bones, parents)
    colliders = body_colliders(fbx, sets, bones, parents) if fbx else [dict(c) for c in SPRING_COLLIDERS]
    return {"wind": WIND, "colliders": colliders, "sets": sets}


PANEL_SHARED = 8      # vertices skinned to both chains, at the least, for the two to carry one piece of cloth


def panels(sets, fbx, bones, parents):
    """A set keeps its "panel_gap" only where the chains it would pair really carry ONE piece of cloth.

    The game module pairs two chains of a set whose roots are nearer than the gap and lets the cloth between them collide
    (a06's front panel: the knee came through between its two chains).  Near roots are not enough: a08's skirt is a left
    piece and a right piece on chains 11 cm apart at the waist, with her legs' gap between them - nothing to collide there.
    What says "one piece" is the mesh: vertices skinned to both chains."""
    if not fbx:
        for s in sets:
            s.pop("panel_gap", None)
        return
    place = {k: np.array(v) for k, v in fbx["bones"].items()}

    def skinned(chain):
        out = set()
        for k, m in enumerate(fbx["meshes"]):
            for b in chain:
                if b in m["weights"]:
                    idx, w = m["weights"][b]
                    out.update((k, int(i)) for i, x in zip(idx, w) if x > 0.05)
        return out

    for s in sets:
        gap = s.get("panel_gap", 0.0) * 100.0
        if gap <= 0.0:
            continue
        chains = [c for c in chains_of(s["bones"], bones, parents) if c[0] in place]
        pairs = {}
        for i, c in enumerate(chains):
            best, apart = None, gap
            for j, other in enumerate(chains):
                if j != i and len(other) == len(c):
                    dist = float(np.linalg.norm(place[other[0]] - place[c[0]]))
                    if dist < apart:
                        best, apart = j, dist
            if best is not None:
                pairs[frozenset((i, best))] = apart
        said = []
        for pair, apart in pairs.items():
            i, j = sorted(pair)
            shared = len(skinned(chains[i]) & skinned(chains[j]))
            said.append((shared >= PANEL_SHARED, "%s + %s (%.1f cm apart, %d vertices skinned to both)" % (chains[i][0], chains[j][0], apart, shared)))
        if said and all(ok for ok, _ in said):
            print("bone cloth, %s: one panel between %s" % (s["kind"], "; ".join(text for _, text in said)))
        else:
            s.pop("panel_gap", None)
            print("bone cloth, %s: no panels - %s" % (s["kind"], "; ".join(text for _, text in said) or "no two chains hang within %.0f cm" % gap))


def body_colliders(fbx, sets, bones, parents):
    """SPRING_COLLIDERS with the thighs as thick as this body's are and a sphere for each buttock, from the skin of the slice's
    own mesh in its bind pose (centimetres, +Y up, +Z ahead of her).

    The stock list had the hips as one sphere at the pelvis and the thighs as capsules from the hip joints: behind them was
    nothing - where the buttocks are.  A cloth chain is pulled straight down by its weight, and a panel that lies over a
    buttock (a06's qipao: 1 cm off the skin at rest) went through it (user 11-28: "裙子和腿和屁股有一点点穿模").
    A collider stands inside the skin by the cloth's own particle radius, and no further out than the cloth's bones at rest:
    the pose the clip gives is never pushed."""
    out = [dict(c) for c in SPRING_COLLIDERS]
    B = {k: np.array(v) for k, v in fbx["bones"].items()}
    M = {k: np.array(v).reshape(4, 4) for k, v in fbx.get("bone_matrices", {}).items()}
    need = ("Bip001 Pelvis", "Bip001 L Thigh", "Bip001 R Thigh", "Bip001 L Calf", "Bip001 R Calf")
    body = max(fbx["meshes"], key=lambda m: sum(1 for n in m["materials"] if "skin" in n.lower()))
    V = np.array(body["vertices"])
    idx = sorted({v for poly, mat in zip(body["polygons"], body["materials"]) if "skin" in mat.lower() for v in poly})
    if any(b not in B or b not in M for b in need) or len(idx) < 500:
        return out
    S = V[idx]
    pelvis = B["Bip001 Pelvis"]
    # the cloth's particles at rest (the bones' tails: every bone of a chain but its root, and where the last one points)
    cloth = [s for s in sets if "hips" in s.get("colliders", [])]
    rest = []
    for s in cloth:
        for chain in chains_of(s["bones"], bones, parents):
            pts = [B[b] for b in chain if b in B]
            rest += [(p, s["radius"] * 100.0) for p in pts[1:]]
            if len(pts) > 1:
                rest.append((pts[-1] + (pts[-1] - pts[-2]), s["radius"] * 100.0))

    def clear(centre_of, radius_of):
        """The largest radius scale (<= 1) under which no particle at rest is inside the collider (a hair's breadth to spare)."""
        k = 1.0
        for p, r in rest:
            c, R = centre_of(p), radius_of(p)
            dist = float(np.linalg.norm(p - c))
            if R > 0.0 and dist - r - 0.2 < R * k:
                k = min(k, max((dist - r - 0.2) / R, 0.0))
        return k

    report = []
    # the thighs: how thick the skin is round the bone, in front of it and on its outer side (behind it is the buttock, on the
    # inside the other leg), a hand below the joint and a hand above the knee
    for side, name in (("L", "thigh_l"), ("R", "thigh_r")):
        a, b = B["Bip001 %s Thigh" % side], B["Bip001 %s Calf" % side]
        axis = (b - a) / np.linalg.norm(b - a)
        length = float(np.linalg.norm(b - a))
        out_dir = np.array([np.sign(a[0] - pelvis[0]) or 1.0, 0.0, 0.0])
        rel = S - a
        t = rel @ axis
        radial = rel - np.outer(t, axis)
        dist = np.linalg.norm(radial, axis=1)
        mine = (radial @ np.array([0.0, 0.0, 1.0]) > -0.25 * dist) & (radial @ out_dir > -0.25 * dist) & (dist < 16.0)
        rr = []
        for lo, hi in ((0.12, 0.38), (0.62, 0.92)):
            sel = mine & (t > lo * length) & (t < hi * length)
            rr.append((0.5 * (lo + hi), float(np.percentile(dist[sel], 75)) if sel.sum() >= 12 else None))
        if rr[0][1] is None or rr[1][1] is None:
            continue
        slope = (rr[1][1] - rr[0][1]) / (rr[1][0] - rr[0][0])
        ra = float(np.clip(rr[0][1] - slope * rr[0][0], 5.0, 12.0))
        # (at the joint itself the body is no rounder than it is wide: the hip's skin beside the joint, a finger over it -
        # drawn with mishi.SpringColliders 1, the first fit's top stood two centimetres out of her hip)
        level = S[np.abs(S[:, 1] - a[1]) < 3.0]
        if len(level):
            ra = min(ra, float(np.abs(level[:, 0] - pelvis[0]).max() - abs(a[0] - pelvis[0])) + 1.0)
        rb = float(np.clip(rr[1][1] + slope * (1.0 - rr[1][0]), 3.5, 9.0))

        def on(p, a=a, axis=axis, length=length):
            return a + axis * float(np.clip((p - a) @ axis, 0.0, length))

        def rad(p, a=a, axis=axis, length=length, ra=ra, rb=rb):
            return ra + (rb - ra) * float(np.clip((p - a) @ axis / length, 0.0, 1.0))
        # A panel is wider than its chain of bones: a06's front panel lies on the front of both thighs while its two chains
        # hang between them, 5 cm inside the thighs' axes - a thigh coming forward met the panel's edge long before the
        # collider met a bone, and showed through the edge.  So the thigh the cloth feels is wider than the real one, by
        # WIDE at most and never so wide that it touches the cloth at rest: the panel rides on the leg from its first move.
        wide_a, wide_b = ra + WIDE_THIGH[0], rb + WIDE_THIGH[1]

        def rad_wide(p, a=a, axis=axis, length=length, ra=wide_a, rb=wide_b):
            return ra + (rb - ra) * float(np.clip((p - a) @ axis / length, 0.0, 1.0))
        k = clear(on, rad_wide)
        # (nothing of the cloth rests near this thigh - g05's ribands: its own thickness.  And never thinner than the skin:
        # a08's side panels start at the hip, inside any thigh there is - their first links hardly move, they are no measure.)
        fa, fb = (ra, rb) if k > 0.999 else (max(wide_a * k, ra), max(wide_b * k, rb))
        col = next(c for c in out if c["name"] == name)
        col["ra"], col["rb"] = round(fa / 100.0, 4), round(fb / 100.0, 4)
        report.append("%s %.1f -> %.1f cm (the skin %.1f -> %.1f)" % (name, fa, fb, ra, rb))
    # the buttocks: a sphere through the skin behind each hip joint, hung on the pelvis
    P = M["Bip001 Pelvis"]
    for side, name in (("L", "glute_l"), ("R", "glute_r")):
        sx = np.sign(B["Bip001 %s Thigh" % side][0] - pelvis[0]) or 1.0
        reach = 1.6 * abs(B["Bip001 %s Thigh" % side][0] - pelvis[0])
        x = (S[:, 0] - pelvis[0]) * sx
        p = S[(x > 1.0) & (x < reach) & (S[:, 2] < pelvis[2] - 3.0) & (S[:, 1] > pelvis[1] - 16.0) & (S[:, 1] < pelvis[1] + 6.0)]
        if len(p) < 40:
            continue
        sol = np.linalg.lstsq(np.hstack([2.0 * p, np.ones((len(p), 1))]), (p * p).sum(1), rcond=None)[0]
        c = sol[:3]
        r = float(np.sqrt(max(sol[3] + (c * c).sum(), 0.0)))
        if not 5.0 < r < 16.0:
            continue
        inside = max((s["radius"] for s in cloth), default=0.02) * 100.0            # the cloth's own radius: the skin, not beyond
        R = max(r - inside, 3.0)
        k = clear(lambda q, c=c: c, lambda q, R=R: R)
        # ... plus a margin that does lift the panel off the buttock, a centimetre: the top of a06's back panel hangs on the
        # spine while the skin under it goes with the pelvis, and in her battle stance (hips cocked) the hip came through
        # the panel's upper edge by a sliver.  Tried: without it the sliver stays, with 1.2 cm it is gone.
        # (only where cloth does rest on the buttock: with none near - g05 - the sphere is the skin's)
        R = R * k + (GLUTE_MARGIN if k < 0.999 else 0.0)
        k = 1.0
        w = c - pelvis
        local = (float(w @ P[0, :3]), float(w @ P[1, :3]), float(w @ P[2, :3]))    # in the bone's axes as the file has them
        out.append({"name": name, "a": "Bip001 Pelvis", "ra": round(R * k / 100.0, 4),
                    # (Unreal's import turns a bone's own y round: the file's (x, y, z) is its (x, -y, z))
                    "offset_a": [round(local[0], 2), round(-local[1], 2), round(local[2], 2)]})
        report.append("%s %.1f cm (the skin's sphere %.1f) at %.1f down, %.1f behind, %.1f to her %s" % (
            name, R * k, r, -w[1], -w[2], abs(w[0]), "left" if w[0] > 0 else "right"))
        # ... and the same sphere again on the thigh, a centimetre smaller: the game hangs half of a buttock's skin on a helper
        # bone of the thigh (a06: Xtra04 / Xtra02 47 %, the pelvis 35 %).  With the hips cocked or a leg back the buttock goes
        # half the way with the leg; the two spheres are one at rest and part as the leg turns, the skin between them.
        T = M["Bip001 %s Thigh" % side]
        wt = c - B["Bip001 %s Thigh" % side]
        lt = (float(wt @ T[0, :3]), float(wt @ T[1, :3]), float(wt @ T[2, :3]))
        out.append({"name": name + "_leg", "a": "Bip001 %s Thigh" % side, "ra": round(max(R * k - 1.0, 2.0) / 100.0, 4),
                    "offset_a": [round(lt[0], 2), round(-lt[1], 2), round(lt[2], 2)]})
    names = [c["name"] for c in out if c["name"].startswith("glute_")]
    for s in cloth:
        s["colliders"] = list(s["colliders"]) + [n for n in names if n not in s["colliders"]]
    if report:
        print("bone cloth, the body: " + "; ".join(report))
    return out


# ---------------------------------------------------------------------------------------------------------------- effects
def safe_name(name):
    return "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in name)


def fx_material_name(name, m):
    """The asset an effect batch draws with: MI_fx_<material>; a mesh of the effect drawn with one of the character's own
    materials (shader ROE/Character ..., not ROE/Particles - m02's tentacles are her body2, the low-detail one) draws with the
    character's material instance, its high-detail twin (Tools/mishi_fx.py puts it in the slice's effect materials)."""
    shader = m.get("shader") or ""
    if shader.startswith("ROE/") and not shader.startswith("ROE/Particles"):
        return "MI_" + safe_name(name.replace("_ld_", "_hd_"))
    return "MI_fx_" + safe_name(name)


def effects(d):
    """The skills' baked effects (Unity's ExportEffects wrote <slice>/fx): fx_index.json, what the game module reads - per
    action its file and batches, each with its material's asset name and which vertex layout its shader reads."""
    fx = os.path.join(d, "fx")
    if not os.path.isfile(os.path.join(fx, "fx.json")):
        return None
    with open(os.path.join(fx, "fx.json"), encoding="utf-8") as f:
        index = json.load(f)
    with open(os.path.join(fx, index.get("materials", "fx_materials.json")), encoding="utf-8") as f:
        mats = json.load(f)
    actions = []
    for a in index["actions"]:
        batches = []
        for b in a["batches"]:
            if b["frames"] <= 0:
                continue
            m = mats.get(b["material"], {})
            batches.append({"id": b["id"], "kind": b["kind"], "chunk": b["chunk"], "max_verts": b["max_verts"], "max_indices": b["max_indices"],
                            "max_elems": b["max_elems"], "uv1": b["uv1"], "uv2": b["uv2"],
                            # the newest shader reads custom data from TEXCOORD1 / 2, the older ones from TEXCOORD0.zw / 1.xy
                            "layout": 1 if (m.get("shader") or "").endswith("UnlitMaster") else 0,
                            "material": fx_material_name(b["material"], m),
                            "order": [m.get("queue", b.get("queue", 3000)), b.get("sorting_order", 0), b["id"]]})
        batches.sort(key=lambda b: b["order"])
        actions.append({"name": a["name"], "part": a["part"], "file": a["file"], "frames": a["frames"], "fps": index["fps"],
                        "duration": a["duration"], "loop": bool(a.get("loop")), "max_lights": a.get("max_lights", 0), "batches": batches})
    with open(os.path.join(fx, "fx_index.json"), "w", encoding="utf-8") as f:
        json.dump({"fps": index["fps"], "target": index.get("target"), "actions": actions}, f, indent=1)
    # (a looping action is a buff's aura, baked as one period that joins its own start: it has no part)
    return {"actions": {a["part"]: a["name"] for a in actions if not a["loop"]}, "loops": [a["name"] for a in actions if a["loop"]],
            "target": index.get("target")}


# The game's timeline of the super has no camera of its own (the battle's far side view stays).  Its finish is made to be seen
# from behind her as the other skills' are - she ends with her back to the one she struck - so it gets their camera.
SKILL_CAMERA = {"skill_03": {"time": 0.0, "duration": 4.2, "fov": 40.0, "position": [0.0, 1.42, -4.27], "rotation": [0.025736, 0.0, 0.0, 0.999669]}}


def quat_rotate(q, v):
    x, y, z, w = q
    ux, uy, uz = v
    tx, ty, tz = 2 * (y * uz - z * uy), 2 * (z * ux - x * uz), 2 * (x * uy - y * ux)
    return (ux + w * tx + y * tz - z * ty, uy + w * ty + z * tx - x * tz, uz + w * tz + x * ty - y * tx)


def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def chain_place(nodes):
    """A chain of nodes (each with its local position / rotation / scale, the first one the unit's pivot) -> the last one's
    place and turn in the unit's space."""
    pos, rot = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)
    for n in nodes:
        p, r, s = n.get("position", {}), n.get("rotation", {}), n.get("scale", {})
        lp = (p.get("x", 0.0), p.get("y", 0.0), p.get("z", 0.0))
        lr = (r.get("x", 0.0), r.get("y", 0.0), r.get("z", 0.0), r.get("w", 1.0))
        step = quat_rotate(rot, lp)
        pos = (pos[0] + step[0], pos[1] + step[1], pos[2] + step[2])
        rot = quat_mul(rot, lr)
    return pos, rot


def camera_cue(cam):
    """A camera track of the game's timeline: the virtual camera follows a node of the unit (its place), turned as the camera's
    own node is."""
    follow = (cam.get("follow") or {}).get("nodes") or []
    own = (cam.get("node") or {}).get("nodes") or []
    if not follow and not own:
        return None
    pos, _ = chain_place(follow or own)
    _, rot = chain_place(own or follow)
    return {"time": round(cam["start"], 4), "kind": "camera", "duration": round(cam["end"] - cam["start"], 4), "fov": cam.get("fov", 40.0),
            "position": [round(v, 4) for v in pos], "rotation": [round(v, 6) for v in rot]}


# the game's battle stages by their folder in the Unity project (Assets/ROE/stages) - what the battle scenes' 场地 button says
STAGE_TITLES = {"s01": "城堡屋顶", "l002_s01": "废墟竞技场", "l003_s03": "白色花园", "e23_steel_s02": "宫殿舞厅",
                "e24_anni_s01": "2024 周年庆", "e26_anni_s01": "2026 周年庆"}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_stage(d, show, pos, rot, stand, target, sun_note, sky):
    """slice.json for a stage alone (kind "stage"; user 11-29: "24周年庆和26周年庆的两个场景都复刻下来吧，让战斗场面可以换这几个场景").
    The Unity export took a character along (ExportShowcase needs one): her materials leave materials.json here, so the import
    brings in the stage's alone."""
    path = os.path.join(d, "materials.json")
    with open(path, encoding="utf-8") as f:
        mats = json.load(f)
    kept = {n: m for n, m in mats.items() if m.get("used_by") not in ("female", "male")}
    if len(kept) != len(mats):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(kept, f, ensure_ascii=False, indent=1)
    out = {
        "kind": "stage",
        "title": STAGE_TITLES.get(show["stage"], show["stage"]), "room": show["stage"],
        "space": show.get("space"),
        "room_fbx": show.get("room_fbx"), "room_meshes_fbx": show.get("room_meshes_fbx"), "room_instances": show.get("room_instances"),
        "materials": show.get("materials"),
        "anchor": {"position": pos, "rotation": rot, "name": stand.get("name")},
        "target": target,
        "phases": [], "phase_rules": [], "parts": [], "cues": {}, "auto": [],
        "lights": show.get("lights", []), "sun": sun_note,
        "render_settings": show.get("render_settings"),
        "sky": sky,
        "post": {"bloom": True, "bloom_threshold": 0.8, "bloom_intensity": 0.8, "dof": False, "dof_focus": 32.0, "dof_transition": 0.5,
                 "vignette": 0.4, "chromatic": 0.1},
    }
    with open(os.path.join(d, "slice.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("stage slice.json: %s (%s), %d materials of the stage (%d of the stand-in character left out), stand point %s (%s), %d lights, "
          "sun %s, sky %s" % (out["title"], show["stage"], len(kept), len(mats) - len(kept), pos, stand.get("name"), len(out["lights"]),
                              sun_note, "baked" if sky else "none"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("slice_dir")
    ap.add_argument("--sky-width", type=int, default=4096)
    ap.add_argument("--no-sky", action="store_true", help="do not bake the sky again (the last bake stays)")
    ap.add_argument("--fog-band", action="store_true", help="the sky with the game's band of fog colour over its lower part")
    ap.add_argument("--stage", action="store_true", help="a stage alone (Import/stage_<id>, from ExportShowcase -mishiWhat room): "
                    "slice.json of kind \"stage\" - the room, its lights, sky and stand point, nobody on it")
    args = ap.parse_args()
    d = args.slice_dir
    with open(os.path.join(d, "showcase.json"), encoding="utf-8") as f:
        show = json.load(f)
    sheet = {}
    if show.get("sheet") and os.path.isfile(os.path.join(d, show["sheet"])):
        with open(os.path.join(d, show["sheet"]), encoding="utf-8") as f:
            sheet = {a["name"]: a for a in json.load(f).get("actions", [])}
    clips = {c["name"]: c for c in show["clips"]}
    # a part under its usual name played by a clip the game named otherwise (Lynn's j08 has "recat_01" / "recat_02")
    clip_of = {}
    for name, aliases in CLIP_ALIASES.items():
        alias = next((a for a in aliases if a in clips), None)
        if name not in clips and alias:
            clips[name], clip_of[name] = clips[alias], alias
    sounds = show.get("sounds", {})

    phases, rules, parts, cues, seen = [], [], [], {}, set()

    def add_part(name, loop, nxt, phase):
        if name in seen or name not in clips:
            return
        seen.add(name)
        parts.append({"name": name, "female_clip": clip_of.get(name, name), "male_clip": None, "loop": loop, "speed": 1.0, "duration": clips[name]["length"],
                      "next": nxt or "", "exit_time": 1.0 if loop else 0.97, "blend": 0.25, "phase": phase, "female_fx": None, "male_fx": None})
        action = sheet.get(SHEET_ACTION.get(name, ""))
        marks = []
        if action:
            for s in action.get("sounds", []):
                if not s.get("muted") and s.get("clip") in sounds:
                    marks.append({"time": round(s["start"], 4), "kind": "sfx", "file": sounds[s["clip"]], "volume": s.get("volume", 1.0)})
            for v in action.get("voices", []):
                if v.get("muted"):
                    continue
                by_lang = {c["language"]: sounds.get(c["clip"]) for c in v.get("clips", [])}
                jp = by_lang.get("2") or next((f for n, f in sounds.items() if n == v["name"] + "_jp"), None)
                en = by_lang.get("1") or next((f for n, f in sounds.items() if n == v["name"] + "_en"), None)
                if jp or en:
                    marks.append({"time": round(v["start"], 4), "kind": "voice", "jp": jp, "en": en, "volume": 1.0})
            for s in action.get("shakes", []):
                marks.append({"time": round(s["time"], 4), "kind": "shake", "duration": s.get("duration", 0.5), "amplitude": s.get("amplitude", 0.5),
                              "frequency": s.get("frequency", 0.0)})
            for h in action.get("hits", []):
                marks.append({"time": round(h["time"], 4), "kind": "hit", "what": h.get("what"), "ratio": h.get("ratio", 1.0)})
            # the unit's own way across the stage: the dash to the one it attacks, the way back.  The clip is made for it - it
            # steps back by what the unit goes forward - so without the move she would slide where the game has her arrive.
            for mv in action.get("moves", []):
                marks.append({"time": round(mv["start"], 4), "kind": "move", "move": mv.get("kind"),
                              "duration": round(mv["end"] - mv["start"], 4), "radius": mv.get("radius", 1.0)})
            # the skill's own camera: a virtual camera at a place of the unit (behind it: she dashes off and turns to it)
            cams = [camera_cue(c) for c in action.get("cameras", [])]
            if not cams and name in SKILL_CAMERA:
                cams = [dict(SKILL_CAMERA[name], kind="camera", ours=True)]
            marks.extend(c for c in cams if c)
        if marks:
            cues[name] = sorted(marks, key=lambda m: m["time"])

    for i, (trigger, label, part, nxt, stay) in enumerate(ACTIONS):
        if part not in clips:
            continue
        index = len(phases)
        phases.append({"trigger": trigger, "label": label, "timer": list(stay or (1.0, 1.0))})
        rules.append({"trigger": trigger, "to": part, "duration": 0.25, "phase_equals": [], "phase_not_equals": []})
        add_part(part, nxt is None, nxt, index)
    # the loops the one-shots return to that have no button of their own (the lying pose): they stay in their one-shot's phase
    for trigger, label, part, nxt, stay in ACTIONS:
        if nxt and nxt not in seen and nxt in clips:
            add_part(nxt, True, None, next(i for i, p in enumerate(phases) if p["trigger"] == trigger))
    # her two showcase lines go with the two reactions
    for part, voice in zip(("react_01", "react_02"), show.get("showcase_voices", [])):
        if part in seen:
            cues.setdefault(part, []).insert(0, {"time": 0.15, "kind": "voice", "jp": voice, "en": voice, "volume": 1.0})
    index_of = {p["trigger"]: i for i, p in enumerate(phases)}
    auto = [index_of[t] for t in AUTO if t in index_of]
    # the skills' effects, baked: a part that has them starts their playback with itself
    fx = effects(d)
    if fx:
        # (the game's effect masks carry its compression blocks: smoothed copies for the import - Tools/fx_deblock.py)
        fx_deblock.run(d)
        for part, action in fx["actions"].items():
            if part in seen:
                cues.setdefault(part, []).insert(0, {"time": 0.0, "kind": "fx", "action": action})

    # where she stands: the first slot of the player's formation (the stage's ArenaCenter when there is none), facing the enemy
    places = show.get("anchors", [])
    slot = next((a for a in places if a["path"].endswith("FormationSetting/Player1/1/Anchor1")), None)
    enemy = next((a for a in places if a["path"].endswith("FormationSetting/Player2/1/Anchor1")), None)
    centre = next((a for a in places if a["name"] == "ArenaCenter"), None)
    stand = slot or centre or {"position": [0, 0, 0], "rotation": [0, 0, 0, 1]}
    pos = stand["position"]
    rot = [0, 0, 0, 1]
    target = [0.0, 0.0, 6.0]                # where the one she fights stands, in her own space: straight ahead
    if enemy:
        yaw = math.atan2(enemy["position"][0] - pos[0], enemy["position"][2] - pos[2])
        rot = [0, round(math.sin(yaw / 2), 6), 0, round(math.cos(yaw / 2), 6)]
        target = [0.0, 0.0, round(math.hypot(enemy["position"][0] - pos[0], enemy["position"][2] - pos[2]), 4)]
    sun = next((L for L in show.get("lights", []) if L["type"] == "Directional" and L.get("enabled", True)), None)
    sun_note = None
    if sun:
        f = quat_rotate(sun["rotation"], (0.0, 0.0, 1.0))             # the way the light travels
        sun_note = {"travels": [round(v, 4) for v in f], "elevation": round(math.degrees(math.asin(-f[1])), 1),
                    "from_azimuth": round(math.degrees(math.atan2(-f[0], -f[2])), 1)}

    sky = None
    sky_mat = (load_json(os.path.join(d, "materials.json")).get((show.get("sky") or {}).get("material") or "") or {})
    if show.get("sky") and "_Cubemap" not in sky_mat.get("textures", {}):
        # a skybox material with no cubemap (12-05: the indoor ballroom e23_steel_s02, the ruined arena l002_s01): nothing to
        # bake - the stage's own walls are its background
        print("sky: %s has no _Cubemap - no sky baked" % (show["sky"].get("material"),))
    elif show.get("sky"):
        if not args.no_sky:
            sky = mishi_sky.bake(d, args.sky_width, args.fog_band)
        elif os.path.isfile(os.path.join(d, "sky.json")):
            with open(os.path.join(d, "sky.json"), encoding="utf-8") as f:
                sky = json.load(f)                  # --no-sky: the last bake stays

    if args.stage:
        write_stage(d, show, pos, rot, stand, target, sun_note, sky)
        return
    out = {
        "kind": "showcase",
        "posture": "%s_%s" % (show["character"], show["stage"]), "title": TITLES.get(show["character"], show["character"]), "outfit": show["character"],
        "scene": show["character"], "room": show["stage"],
        "space": show.get("space"),
        "female": dict(show["female"], character=show["character"]),
        "male": {"fbx": None, "root": None, "ok": False, "offset": None},
        "room_fbx": show.get("room_fbx"), "room_meshes_fbx": show.get("room_meshes_fbx"), "room_instances": show.get("room_instances"),
        "materials": show.get("materials"),
        "anchor": {"position": pos, "rotation": rot, "name": stand.get("name")},
        "target": target,
        "springs": springs(d),
        "effects": ("Import/%s/fx" % os.path.basename(os.path.normpath(d))) if fx else None,
        "aura": {"action": fx["loops"][0], "parts": [p for p in AURA_PARTS if p in seen], "never": [p for p in AURA_NEVER if p in seen],
                 "follow": AURA_FOLLOW} if fx and fx["loops"] else None,
        "posture_anchor": {"position": [0, 0, 0], "rotation": [0, 0, 0, 1]},
        # an orbit round her chest: level at 3.3 m, from above at 1.6 m out and 1.9 m up, from near the ground at 2.9 m; she faces
        # the anchor's +Z and the orbit starts behind her, so the view starts half a turn round, a little to her right
        "camera": {"fov": 30.0, "top": [1.9, 1.6], "middle": [0.0, 3.3], "bottom": [-0.85, 2.9], "y_axis": 0.5, "x_axis": 160.0,
                   "zoom": 1.0, "zoom_min": 0.2, "zoom_max": 3.0, "target": [0.0, 1.0, 0.0], "box_center": [0.0, 1.0, 0.0],
                   "box_extent": [1.2, 0.95, 1.2]},
        "phases": phases, "phase_rules": rules, "parts": parts, "cues": cues, "auto": auto,
        "shape_tracks": {}, "voices": [], "lines": [], "sfx": [],
        "music": {"file": show.get("music"), "volume": 0.22},
        "lights": show.get("lights", []), "sun": sun_note,
        "render_settings": show.get("render_settings"),
        "sky": sky,
        # the stage's post volume is in a scene of its own; these are its numbers (the stage survey of 10-02)
        "post": {"bloom": True, "bloom_threshold": 0.8, "bloom_intensity": 0.8, "dof": False, "dof_focus": 32.0, "dof_transition": 0.5,
                 "vignette": 0.4, "chromatic": 0.1},
        "audio": sorted(set(list(sounds.values()) + show.get("showcase_voices", []) + ([show["music"]] if show.get("music") else []))),
    }
    with open(os.path.join(d, "slice.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("slice.json: %d buttons, %d parts, cues for %s, auto %s, stands at %s (%s), sun %s" % (
        len(phases), len(parts), {k: len(v) for k, v in cues.items()}, auto, pos, stand.get("name"), sun_note))
    if out["springs"]:
        print("bone cloth: " + ", ".join("%s %d bones" % (s["kind"], len(s["bones"])) for s in out["springs"]["sets"]))
    if fx:
        print("effects: %s%s" % (fx["actions"], ("; aura %s on %s" % (out["aura"]["action"], out["aura"]["parts"])) if out["aura"] else ""))
        if fx.get("target") is not None and abs(fx["target"] - target[2]) > 0.01:
            print("WARNING: the effects were baked for a target %.2f m ahead, the slice's stands %.2f m ahead (bake again with -mishiTarget)" % (
                fx["target"], target[2]))


if __name__ == "__main__":
    main()
