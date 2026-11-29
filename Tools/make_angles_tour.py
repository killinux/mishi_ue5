"""One action of a showcase slice filmed from several sides, one pass after the other - the storyboard for `ue.ps1 tour`
(user 11-28: "审音者的大招，多个角度帮我做个视频"):

    python Tools/make_angles_tour.py Import/a06_s01 [--action skill3] [--out Tools/tour_a06_s01_angles.json]
    powershell -File Tools\\ue.ps1 tour -Slice a06_s01 -Shots Tools\\tour_a06_s01_angles.json -Tag angles -ResX 1920 -ResY 1080
    python Tools/tour_captions.py out/a06_s01_tour_angles.mp4 Saved/MishiTour/a06_s01/timeline.json Tools/tour_a06_s01_angles.json <out.mp4>

A pass is ONE shot: the action's button is pressed at its cut (a shot presses its "phase" when it starts, and a second shot
with the same view would be a second cut - the picture's temporal history thrown away in the middle of a calm frame), and it
runs until the action is over and she has stood in her stance for a moment - the breath before the next cut.  The view's
"yaw" is counted from the free camera's default: about 15 is her front, more goes round to her RIGHT side (105), her back
(195) and her left side (285) - looked at in a small preview film (`-Tag angles_preview -ResX 960 -ResY 540`, three minutes,
then Tools/film_sheet.py --per-shot 6) before the full one.  "label" is not read by the game: tour_captions.py writes it
into the picture.
"""
import argparse
import json
import os
import sys

# (name, caption, the view).  Whole-body views turn round the free camera's target - it follows her hips; the close ones turn
# round a bone.  zoom 1.0 is the slice's default distance: the picture is then as tall as she is.
ANGLES = [
    ("front_wide", "正面 · 全景", {"yaw": 15, "y": 0.5, "zoom": 1.45}),
    ("front_right", "右前方", {"yaw": 60, "y": 0.45, "zoom": 1.2}),
    ("right", "右侧", {"yaw": 105, "y": 0.45, "zoom": 1.2}),
    ("back", "背面", {"yaw": 195, "y": 0.5, "zoom": 1.25}),
    ("left", "左侧", {"yaw": 285, "y": 0.45, "zoom": 1.2}),
    ("low", "低机位", {"yaw": 340, "y": 0.1, "zoom": 1.1}),
    ("close_up", "上半身近景", {"bone": "Bip001-Spine2", "yaw": 25, "y": 0.5, "zoom": 0.5}),
    ("close_hip", "腰臀近景", {"bone": "Bip001-Pelvis", "yaw": 225, "y": 0.5, "zoom": 0.6}),
    ("orbit", "环绕", {"yaw": 15, "y": 0.5, "zoom": 1.3, "drift": 50.0}),
]
OPEN = {"yaw": 40, "y": 0.3, "zoom": 1.1, "drift": -4.0}       # the stance the film opens on
OPEN_SECONDS = 1.5
TAIL = 0.6            # seconds in the stance after the action, before the next cut
END = 1.4             # ... and more of it after the last pass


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
    shots = []
    if "stance" in triggers:
        shots.append(dict({"name": "open", "label": "", "phase": triggers.index("stance"), "seconds": OPEN_SECONDS}, **OPEN))
    angles = [x for x in ANGLES if not a.only or x[0] in a.only]
    for k, (name, label, view) in enumerate(angles):
        seconds = length + TAIL + (END if k == len(angles) - 1 else 0.0)
        shots.append(dict({"name": name, "label": "%d / %d · %s" % (k + 1, len(angles), label), "phase": phase, "seconds": round(seconds, 3)}, **view))
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "tour_%s_angles.json" % os.path.basename(d))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("[\n" + ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in shots) + "\n]\n")
    total = sum(x["seconds"] for x in shots)
    print("%s: %s (%s, %.2f s) from %d sides, %.1f s of film -> %s" % (
        os.path.basename(d), s["phases"][phase].get("label", a.action), part["name"], length, len(angles), total, out))


if __name__ == "__main__":
    main()
