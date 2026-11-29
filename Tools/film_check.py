"""A recorded film looked through for frames that go soft or black all at once - a prop of the stage before the lens.

    python Tools/film_check.py <film.mp4> <timeline.json> [<storyboard.json>] [--sheets <name>]

A lapse = frames much softer than those an eighth of a second before and after.  Two things make them:
  - a blow's flash (the effect itself): it comes at the same moment of the action in several passes - not a fault;
  - the lens meeting something of the stage - a slender post fading out right before it (the whole picture blurred for
    a few frames), a thick one it is inside of (black) - which happens in ONE pass, at a moment of its own.  Then the
    view is too far out for where she goes: bring it in (make_angles_tour.py, OWN).
The storyboard tells where in a pass the action starts ("delay"), so the moments can be compared between passes.
--sheets <name>: contact sheets too, six frames a pass (_work/scratch/lib/<name>_a.jpg, _b.jpg).
System Python with numpy; ffmpeg at D:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe or on the PATH.
"""
import json
import os
import shutil
import subprocess
import sys

import numpy as np

FFMPEG = r"D:\Program Files\ffmpeg\bin\ffmpeg.exe"


def lapses(film, timeline, board=None):
    """([(pass, first frame, frames, seconds into the pass, seconds into the action, black, alone)], {pass: brightness}, fps)."""
    with open(timeline, encoding="utf-8") as f:
        t = json.load(f)
    lead = {}
    if board:
        with open(board, encoding="utf-8") as f:
            lead = {b.get("name"): float(b.get("delay", 0.0)) for b in json.load(f)}
    fps = float(t.get("fps") or 30.0)
    shots = t["shots"]
    ffmpeg = FFMPEG if os.path.isfile(FFMPEG) else (shutil.which("ffmpeg") or "ffmpeg")
    w, h = 480, 270
    raw = subprocess.check_output([ffmpeg, "-loglevel", "error", "-i", film, "-vf", "scale=%d:%d" % (w, h), "-pix_fmt", "gray", "-f", "rawvideo", "-"])
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    sharp = np.abs(np.diff(fr, axis=1)).mean(axis=(1, 2)) + np.abs(np.diff(fr, axis=2)).mean(axis=(1, 2))
    lum = fr.mean(axis=(1, 2)) / 255.0
    n = max(int(round(fps / 7.5)), 3)
    bad = [f for f in range(n, len(fr) - n) if sharp[f] < 0.55 * min(sharp[f - n], sharp[f + n])]
    runs, start, prev = [], None, None
    for f in bad + [None]:
        if start is None:
            start = prev = f
        elif f is not None and f == prev + 1:
            prev = f
        else:
            runs.append((start, prev))
            start = prev = f
    found = []
    for a, b in runs:
        if a is None:
            continue
        k = max(i for i, s in enumerate(shots) if s["frame"] <= a)
        at = (a - shots[k]["frame"]) / fps
        found.append([shots[k]["name"], a, b - a + 1, at, at - lead.get(shots[k]["name"], 0.0), bool(lum[a:b + 1].min() < 0.03)])
    # the same moment of the action in another pass too: the effect's own flash
    for x in found:
        x.append(not any(y is not x and y[0] != x[0] and abs(y[4] - x[4]) < 0.15 for y in found))
    light = {s["name"]: float(lum[s["frame"]:(shots[k + 1]["frame"] if k + 1 < len(shots) else len(fr))].mean()) for k, s in enumerate(shots)}
    return [tuple(x) for x in found], light, fps


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    film, timeline = args[0], args[1]
    board = args[2] if len(args) > 2 else None
    found, light, fps = lapses(film, timeline, board)
    print("lapses of sharpness (pass, first frame, frames, seconds into the pass / the action):")
    for name, first, count, at, action, black, alone in found:
        print("   %-12s f%-5d %2d frames at %.2f s / %.2f s%s%s" % (name, first, count, at, action, "  BLACK" if black else "",
                                                                  "  - in this pass alone: something before the lens?" if alone else "  (other passes too: the effect's flash)"))
    if not found:
        print("   none")
    print("brightness by pass: " + "  ".join("%s %.2f" % kv for kv in light.items()))
    if "--sheets" in sys.argv:
        name = sys.argv[sys.argv.index("--sheets") + 1]
        here = os.path.dirname(os.path.abspath(__file__))
        names = list(light)
        half = (len(names) + 1) // 2
        os.makedirs(os.path.join(here, "..", "_work", "scratch", "lib"), exist_ok=True)
        for tag, part in (("a", names[:half]), ("b", names[half:])):
            subprocess.call([sys.executable, os.path.join(here, "film_sheet.py"), film, timeline,
                             os.path.join(here, "..", "_work", "scratch", "lib", "%s_%s.jpg" % (name, tag)), "--per-shot", "6", "--cols", "6", "--width", "480"] + part)


if __name__ == "__main__":
    main()
