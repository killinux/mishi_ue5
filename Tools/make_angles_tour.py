"""One action of a showcase slice filmed from several sides, one pass after the other - the storyboard for `ue.ps1 tour`
(user 11-28: "审音者的大招，多个角度帮我做个视频"; 11-29, after a look at the first film: "全做"):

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
    ("high", "高机位 · 俯拍", {"bone": "Bip001", "offset": [0, 150, 0], "yaw": 320, "y": 0.8, "zoom": 1.8}),
    # over the guqin from her front-left: her hands on the strings (from straight ahead its side filled the lower half)
    ("close_up", "上半身近景", {"bone": "Bip001-Spine2", "offset": [0, 0, 10], "yaw": 345, "y": 0.68, "zoom": 0.6, "shake": 0.6}),
    ("close_hip", "腰臀近景", {"bone": "Bip001-Pelvis", "yaw": 225, "y": 0.5, "zoom": 0.6, "ev": 0.5, "shake": 0.6}),
    # round her from behind her left shoulder, past her right side, to her front-left as the film ends: 290 degrees, not the
    # whole circle.  On her left the stage ends four metres from her (a rail, 82 x 956 x 262 cm, and a post in front of it,
    # 50 x 277 x 50): a lens that sweeps through there has the post fade out before it, but for a third of a second its
    # dithered remains, a hand from the lens, blur the whole picture (found with -MishiCamDebug: "obj008 ... slender d23").
    ("orbit", "环绕", {"yaw": 250, "y": 0.5, "zoom": 1.25, "sweep": -290}),
]
OPEN = {"yaw": 330, "y": 0.25, "zoom": 1.0, "drift": 4.0}      # the stance the film opens on (and what sets the stance)
OPEN_SECONDS = 1.2
LEAD = 0.6            # seconds of the stance before the action
TAIL = 0.4            # seconds in the stance after the action, before the next cut
END = 1.4             # ... and more of it after the last pass (the film fades out over it)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slice_dir")
    ap.add_argument("--action", default="skill3", help="the trigger of the action (slice.json phases): skill3 = 大招")
    ap.add_argument("--out")
    ap.add_argument("--only", nargs="*", help="names of the passes to keep (a quick look at a few)")
    a = ap.parse_args()
    d = a.slice_dir.rstrip("/\\")
    with open(os.path.join(d, "slice.json"), encoding="utf-8") as f:
        s = json.load(f)
    triggers = [p["trigger"] for p in s["phases"]]
    if a.action not in triggers:
        sys.exit("%s has no action %s (it has: %s)" % (d, a.action, ", ".join(triggers)))
    phase = triggers.index(a.action)
    part = next(p for p in s["parts"] if p["phase"] == phase and not p["loop"])
    length = part["duration"] * part["exit_time"] / max(part["speed"], 1e-6) + part["blend"]
    angles = [x for x in ANGLES if not a.only or x[0] in a.only]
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
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "tour_%s_angles.json" % os.path.basename(d))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("[\n" + ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in shots) + "\n]\n")
    total = sum(x["seconds"] for x in shots)
    print("%s: %s (%s, %.2f s) from %d sides, %.1f s of film -> %s" % (
        os.path.basename(d), s["phases"][phase].get("label", a.action), part["name"], length, len(angles), total, out))


if __name__ == "__main__":
    main()
