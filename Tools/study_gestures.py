"""Original standing gestures for the clothed study characters.

No source animation is needed. Only build() needs the Unreal Python module.
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import unreal


FPS = 60
_VERSION = 2
_TAG = "StudyGesture"
_IDLE = ("study_idle", "自然站立", 4.8)
_ARMS = (
    ("study_wave", "挥手", 4.2),
    ("study_guide", "引路", 4.8),
    ("study_welcome", "欢迎", 5.0),
    ("study_offer", "请坐", 4.6),
    ("study_beckon", "招手", 4.4),
)
_HEAD = (
    ("study_nod", "点头", 3.6),
    ("study_bow", "鞠躬", 4.4),
    ("study_glance", "回望", 4.8),
    ("study_tilt", "歪头", 4.2),
    ("study_survey", "环顾", 5.8),
    ("study_look_up", "仰望", 5.2),
    ("study_listen", "侧耳", 4.6),
    ("study_reflect", "沉思", 5.0),
)


def clips(variant: int) -> list[tuple[str, str, float]]:
    """The 5 x 8 pairings are stable for the 40 wardrobe entries."""
    row, column = divmod(variant, len(_ARMS))
    return [_IDLE, _ARMS[column], _HEAD[(row + column) % len(_HEAD)]]


def _mul(a, b):
    x, y, z, w = a
    i, j, k, r = b
    return (w*i + x*r + y*k - z*j, w*j - x*k + y*r + z*i,
            w*k + x*j - y*i + z*r, w*r - x*i - y*j - z*k)


def _axis(axis, degrees):
    angle = math.radians(degrees) / 2
    q = [0., 0., 0., math.cos(angle)]
    q[axis] = math.sin(angle)
    return tuple(q)


def _xyz(x, y, z):
    return _mul(_axis(0, x), _mul(_axis(1, y), _axis(2, z)))


def _ease(t):
    t = min(1., max(0., t))
    return t*t*(3 - 2*t)


def _arm(pose, side, sign, action, weight, phase, sway, clearance):
    # The bind pose already has a little elbow flexion. Keep the upper arms
    # away from sleeves and let the hands hang forward of the hips.
    rest = (76 - clearance, -6 + sign*sway, 0, 8 + sway, 0, 14)
    target = rest
    if action == "study_wave":
        target = (47, 12, 62, 103 + 11*math.sin(4*phase), 13*math.sin(4*phase - .4), 2)
    elif action == "study_guide":
        target = (26, 25, 24, 9, -4, 5)
    elif action == "study_welcome":
        target = (53, 22, 24, 35, -7, 4)
    elif action == "study_offer":
        target = (69, 24, 14, 48, -8, 6)
    elif action == "study_beckon":
        curl = (1 + math.sin(4*phase)) / 2
        target = (54, 22, 42, 77 + 7*curl, 16*curl, 5 + 26*curl)
    lower, pitch, twist, bend, wrist, curl = (
        a + (b-a)*weight for a, b in zip(rest, target))
    # Mirroring across X changes the Y and Z axes of a rotation, not X.
    upper = _mul(_xyz(pitch, sign*lower, 0), _axis(0, twist))
    fore = _axis(2, sign*bend)
    # These helper bones are siblings of the corresponding main bones.
    # Their children (including Twist1), accessories and sleeves inherit.
    pose[side + "-UpperArm"] = pose[side + "UpArmTwist"] = upper
    pose[side + "-Forearm"] = pose[side + "-ForeTwist"] = fore
    pose[side + "-Hand"] = _axis(2, sign*wrist)
    for digit in range(1, 5):
        finger = side + "-Finger" + str(digit)
        pose[finger] = _axis(1, sign*curl)
        pose[finger + "1"] = _axis(1, sign*curl*1.4)
        pose[finger + "2"] = _axis(1, sign*curl*.65)


def _pose(action, variant, t):
    """Reference-component-space rotation increments, with +X left and +Y forward."""
    phase = math.tau*t
    lead = 1 if variant % 2 == 0 else -1
    breath = math.sin(phase) * (.85 + .1*(variant % 4))
    sway = math.sin(phase + .65) * lead
    # All gestures depart from and return to the same relaxed pose.
    weight = _ease(min(t, 1-t)/.31)
    pitch, roll, yaw, bow, turn = 0., 0., 0., 0., 0.
    if action == "study_nod":
        pitch = -14*(1 - math.cos(2*phase))/2
    elif action == "study_bow":
        bow, pitch = -17, -10
    elif action == "study_glance":
        yaw, turn = -34*lead, -12*lead
    elif action == "study_tilt":
        roll, pitch = 14*lead, -4
    elif action == "study_survey":
        yaw, turn = -33*lead*math.sin(phase), -8*lead*math.sin(phase)
    elif action == "study_look_up":
        pitch, yaw = 19, -10*lead
    elif action == "study_listen":
        roll, yaw, bow = 8*lead, 25*lead, -5
    elif action == "study_reflect":
        pitch, yaw = -15, 12*lead
    elif action == "study_guide":
        yaw, turn = -18*lead, -7*lead
    elif action in ("study_wave", "study_beckon"):
        roll, pitch = -6*lead, -3
    elif action in ("study_offer", "study_welcome"):
        pitch, bow = -5, -4

    pose = {}
    for bone, share in (("Spine", .2), ("Spine1", .35), ("Spine2", .45)):
        pose["Bip001-" + bone] = _xyz(
            share*(breath + bow*weight), share*.9*sway, share*turn*weight)
    for bone, share in (("Neck", .32), ("Head", .68)):
        pose["Bip001-" + bone] = _xyz(
            share*(pitch*weight - .5*breath), share*roll*weight, share*(yaw*weight + 2*sway))
    for side, sign in (("Bip001-L", 1), ("Bip001-R", -1)):
        active = action == "study_welcome" or sign == lead
        _arm(pose, side, sign, action if active else None, weight, phase,
             sway, variant % 3)
    return pose


def _frames(action, variant, count):
    poses = [_pose(action, variant, i/count) for i in range(count)]
    poses.append(poses[0])
    return poses


def _quat(q):
    return q.x, q.y, q.z, q.w


def _reference(unreal, skeleton):
    ref = skeleton.get_reference_pose()
    names = {str(name).lower(): str(name) for name in ref.get_bone_names()}
    required = {"Bip001-Head", "Bip001-L-UpperArm", "Bip001-R-UpperArm",
                "Bip001-L-Forearm", "Bip001-R-Forearm"}
    missing = sorted(bone for bone in required if bone.lower() not in names)
    if missing:
        raise ValueError("Missing study bones: " + ", ".join(missing))
    tracks = {}
    for bone in _pose(_IDLE[0], 0, 0):
        name = names.get(bone.lower())
        if not name:
            continue
        local = ref.get_bone_pose(name, unreal.AnimPoseSpaces.LOCAL)
        world = ref.get_bone_pose(name, unreal.AnimPoseSpaces.WORLD)
        x, y, z, w = base = _quat(world.rotation)
        # local * inverse(world) is the inverse parent orientation at bind.
        # A delta in bind axes then inherits all animated parent motion.
        left = _mul(_quat(local.rotation), (-x, -y, -z, w))
        tracks[bone] = name, local.translation, local.scale3d, left, base
    return tracks


def _write(unreal, anim, tracks, poses):
    controller = anim.controller
    controller.open_bracket(unreal.Text("Study gesture"), False)
    try:
        controller.remove_all_bone_tracks(False)
        controller.set_frame_rate(unreal.FrameRate(FPS, 1), False)
        controller.set_number_of_frames(unreal.FrameNumber(len(poses)-1), False)
        for bone, (name, pos, scale, left, base) in tracks.items():
            rotations = [unreal.Quat(*_mul(left, _mul(pose[bone], base))) for pose in poses]
            if not controller.add_bone_curve(name, False) or not controller.set_bone_track_keys(
                    name, [pos]*len(poses), rotations, [scale]*len(poses), False):
                raise RuntimeError(f"Cannot write {name} on {anim.get_name()}")
    finally:
        controller.close_bracket(False)


def build(mesh: unreal.SkeletalMesh, folder: str, variant: int) -> list[unreal.AnimSequence]:
    """Create or reuse three 60 Hz AnimSequences in this outfit's own folder."""
    import unreal

    assets = unreal.EditorAssetLibrary
    skeleton = mesh.get_editor_property("skeleton")
    tracks = _reference(unreal, skeleton)
    result = []
    for action, _, seconds in clips(variant):
        name = "female_" + action
        path = folder + "/" + name
        stamp = f"{_VERSION}/{variant}/{action}"
        if assets.does_asset_exist(path):
            anim = assets.load_asset(path)
            if not isinstance(anim, unreal.AnimSequence) or anim.get_skeleton() != skeleton:
                raise RuntimeError(f"Incompatible asset at {path}")
        else:
            factory = unreal.AnimSequenceFactory()
            factory.set_editor_property("target_skeleton", skeleton)
            factory.set_editor_property("preview_skeletal_mesh", mesh)
            anim = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                name, folder, unreal.AnimSequence, factory)
            if not anim:
                raise RuntimeError(f"Could not create {path}")
        rate = anim.get_editor_property("platform_target_frame_rate").get_editor_property("default")
        if rate.numerator != FPS*rate.denominator:
            raise RuntimeError(f"{path} requires DefaultFrameRate={FPS} in AnimationSettings")
        if assets.get_metadata_tag(anim, _TAG) != stamp or abs(anim.get_play_length()-seconds) > .001:
            _write(unreal, anim, tracks, _frames(action, variant, round(seconds*FPS)))
            assets.set_metadata_tag(anim, _TAG, stamp)
            if not assets.save_loaded_asset(anim, only_if_is_dirty=False):
                raise RuntimeError(f"Could not save {path}")
        result.append(anim)
    return result
