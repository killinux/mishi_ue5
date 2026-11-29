"""One action of a showcase slice filmed from several sides, one pass after the other - the storyboard for `ue.ps1 tour`
(user 11-28: "审音者的大招，多个角度帮我做个视频"; 11-29, after a look at the first film: "全做"):

    python Tools/film.py [<slice> [<action>]]       does all of the below in one go, and asks which where it is not told
    python Tools/make_angles_tour.py Import/a06_s01 [--action skill3] [--out Tools/tour_a06_s01_angles.json]
    powershell -File Tools\\ue.ps1 tour -Slice a06_s01 -Shots Tools\\tour_a06_s01_angles.json -Tag angles -ResX 1920 -ResY 1080 -Fps 60 -Lufs -16
    python Tools/tour_captions.py out/a06_s01_tour_angles.mp4 Saved/MishiTour/a06_s01/timeline.json Tools/tour_a06_s01_angles.json <out.mp4> --fade-in 0.4 --fade-out 1.0

A pass is ONE shot: her stance for a moment ("delay"), then the action's button, then the stance again - the breath before
the next cut.  (A stance shot followed by an action shot of the same view would be two cuts, the second in a calm frame.)
What a pass may carry besides its view:

    "ev"      stops of exposure for that pass (written as "cmd": "r.ExposureOffset x" - EVERY pass writes its own, 0 too, or
              the last one's would stay; "shake" likewise): the stage has a dark side, and a view into it came out at less
              than half the brightness of the others
    "shake"   a share of the camera shake (a blow's shake is sized for the game's far view: MishiCameraPawn scales it with
              the distance already; a close view takes less on top)
    "voice"   written false for every pass but the first and the last: tour_audio.py leaves her line out there - the same
              line with every pass was the same line ten times

The views' "yaw" is counted from the free camera's default: about 15 is her front, more goes round to her RIGHT side (105),
her back (195) and her left side (285) - looked at in a small preview film (`-Tag angles_preview -ResX 960 -ResY 540`, then
Tools/film_sheet.py --per-shot 6) before the full one.  "label" is not read by the game: tour_captions.py writes it into the
picture.
"""
import argparse
import json
import os
import sys

# (name, caption, the view).  Whole-body views turn round the free camera's target - it follows her hips; the close ones turn
# round a bone ("offset": cm in the world's axes - she faces +Y, +Z is up).  zoom 1.0 is the slice's default distance: the
# picture is then as tall as she is.
ANGLES = [
    ("front_wide", "正面 · 全景", {"yaw": 15, "y": 0.5, "zoom": 1.45}),
    # (at 60 the guqin that stands at her right hand hid her at the start and the end of the pass)
    ("front_right", "右前方", {"yaw": 40, "y": 0.45, "zoom": 1.2}),
    ("right", "右侧", {"yaw": 105, "y": 0.45, "zoom": 1.2}),
    # (the back view looks into the stage's dark side - the gate: 0.16 of the picture's brightness against 0.35)
    ("back", "背面", {"yaw": 195, "y": 0.5, "zoom": 1.25, "ev": 0.8}),
    ("left", "左侧", {"yaw": 285, "y": 0.45, "zoom": 1.2}),
    ("low", "低机位", {"yaw": 340, "y": 0.1, "zoom": 1.1}),
    # from above her front-left, looking at a point two metres ahead of her: where what she plays flies to.  (A level view
    # from the side that holds her AND the place of the hits, six metres ahead, has the stage's pillars before the lens.)
    # (the views round a bone follow it up and down by 80 cm at the most - "band": Lynn's ultimate leaps three metres and
    # slams down, and a close view that followed the bone was left looking at the sky while she was on the ground; the
    # ultimates of a06, a08 and g05 stay within 66 cm, so the band changes nothing for them)
    ("high", "高机位 · 俯拍", {"bone": "Bip001", "offset": [0, 150, 0], "yaw": 320, "y": 0.8, "zoom": 1.8, "band": 80}),
    ("close_up", "上半身近景", {"bone": "Bip001-Spine2", "offset": [0, 0, 10], "yaw": 20, "y": 0.55, "zoom": 0.55, "shake": 0.6, "band": 80}),
    ("close_hip", "腰臀近景", {"bone": "Bip001-Pelvis", "yaw": 225, "y": 0.5, "zoom": 0.6, "ev": 0.5, "shake": 0.6, "band": 80}),
    # round her from behind her left shoulder, past her right side, to her front-left as the film ends: 290 degrees, not the
    # whole circle.  On her left the stage ends four metres from her (a rail, 82 x 956 x 262 cm, and a post in front of it,
    # 50 x 277 x 50): a lens that sweeps through there has the post fade out before it, but for a third of a second its
    # dithered remains, a hand from the lens, blur the whole picture (found with -MishiCamDebug: "obj008 ... slender d23").
    ("orbit", "环绕", {"yaw": 250, "y": 0.5, "zoom": 1.25, "sweep": -290}),
]
# What a slice's own outfit, weapon or place asks for instead of the default view of that name ({} entries replace the view;
# None drops the pass).  Looked at in a preview film of that slice.
OWN = {
    "a06_s01": {
        # over the guqin from her front-left: her hands on the strings (from straight ahead its side filled the lower half)
        "close_up": {"bone": "Bip001-Spine2", "offset": [0, 0, 10], "yaw": 345, "y": 0.68, "zoom": 0.6, "shake": 0.6, "band": 80},
    },
    "a08_s01": {
        # she steps about in her ultimate: at the default 1.2 the lens came within reach of the post at the stage's left edge
        # for a moment (the whole picture soft for eight frames at 4.7 s)
        "left": {"yaw": 285, "y": 0.45, "zoom": 1.05},
        # ... and on her right a sweep at 1.25 went through a post there (59 x 31 x 251 cm: three black frames - the lens
        # inside it until the camera had come in front; the camera comes in at once now, a jump instead).  Nearer, for both.
        "right": {"yaw": 105, "y": 0.45, "zoom": 1.1},
        "orbit": {"yaw": 250, "y": 0.5, "zoom": 1.05, "sweep": -290},
    },
    "g05_s01": {
        # from behind her hair hangs over everything below the shoulders: her hips from her front-left instead
        "close_hip": {"bone": "Bip001-Pelvis", "yaw": 335, "y": 0.5, "zoom": 0.7, "shake": 0.6, "band": 80},
    },
    "j08_s01": {
        # as a08's: when she comes back from where her leap took her, the left view at 1.2 had the post at the stage's left
        # edge fading right before the lens (the whole picture soft for eight frames at 4.0 s)
        "left": {"yaw": 285, "y": 0.45, "zoom": 1.05},
    },
}
OPEN = {"yaw": 330, "y": 0.25, "zoom": 1.0, "drift": 4.0}      # the stance the film opens on (and what sets the stance)
OPEN_SECONDS = 1.2
LEAD = 0.6            # seconds of the stance before the action
TAIL = 0.4            # seconds in the stance after the action, before the next cut
END = 1.4             # ... and more of it after the last pass (the film fades out over it)
# the actions a film can be made of: what plays once and comes back to a standing pose
ACTIONS = ("react1", "react2", "skill1", "skill2", "skill3", "hurt")


def actions(s):
    """[(trigger, label, seconds)] of a slice's (slice.json) one-shot actions."""
    out = []
    for k, p in enumerate(s.get("phases", [])):
        part = next((x for x in s["parts"] if x["phase"] == k and not x["loop"]), None)
        if p["trigger"] in ACTIONS and part:
            out.append((p["trigger"], p.get("label") or p["trigger"], part["duration"] * part["exit_time"] / max(part["speed"], 1e-6) + part["blend"]))
    return out


def board_path(slice_dir, action="skill3"):
    """Where a slice's storyboard for an action is kept: the ultimate's is tour_<slice>_angles.json."""
    name = os.path.basename(slice_dir.rstrip("/\\"))
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "tour_%s%s_angles.json" % (name, "" if action == "skill3" else "_" + action))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slice_dir")
    ap.add_argument("--action", default="skill3", help="the trigger of the action (slice.json phases): skill3 = 大招")
    ap.add_argument("--out")
    ap.add_argument("--only", nargs="*", help="names of the passes to keep (a quick look at a few)")
    a = ap.parse_args()
    out, total, said = write(a.slice_dir, a.action, a.out, a.only)
    print(said)


def write(slice_dir, action="skill3", out=None, only=None):
    """Write the storyboard; returns (its path, the film's seconds, a line about it)."""
    d = slice_dir.rstrip("/\\")
    with open(os.path.join(d, "slice.json"), encoding="utf-8") as f:
        s = json.load(f)
    triggers = [p["trigger"] for p in s["phases"]]
    if action not in triggers:
        sys.exit("%s has no action %s (it has: %s)" % (d, action, ", ".join(triggers)))
    phase = triggers.index(action)
    part = next(p for p in s["parts"] if p["phase"] == phase and not p["loop"])
    length = part["duration"] * part["exit_time"] / max(part["speed"], 1e-6) + part["blend"]
    own = OWN.get(os.path.basename(d), {})
    angles = [(n, label, own.get(n, view)) for n, label, view in ANGLES if own.get(n, view) is not None and (not only or n in only)]
    shots = []
    if "stance" in triggers:
        shots.append(dict({"name": "open", "label": "", "phase": triggers.index("stance"), "seconds": OPEN_SECONDS, "cmd": "r.ExposureOffset 0"}, **OPEN))
    for k, (name, label, view) in enumerate(angles):
        view = dict(view)
        seconds = round(LEAD + length + TAIL + (END if k == len(angles) - 1 else 0.0), 3)
        # (exposure and shake hold from a shot on: every pass writes its own, the plain ones too)
        shot = {"name": name, "label": "%d / %d · %s" % (k + 1, len(angles), label), "phase": phase, "delay": LEAD, "seconds": seconds,
                "cmd": "r.ExposureOffset %g" % view.pop("ev", 0.0), "shake": view.pop("shake", 1.0)}
        if "sweep" in view:                          # degrees the view turns over the whole pass
            view["drift"] = round(view.pop("sweep") / seconds, 2)
        if 0 < k < len(angles) - 1:
            shot["voice"] = False
        shot.update(view)
        shots.append(shot)
    out = out or board_path(d, action)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("[\n" + ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in shots) + "\n]\n")
    total = sum(x["seconds"] for x in shots)
    return out, total, "%s: %s (%s, %.2f s) from %d sides, %.1f s of film -> %s" % (
        os.path.basename(d), s["phases"][phase].get("label", action), part["name"], length, len(angles), total, out)


if __name__ == "__main__":
    main()
