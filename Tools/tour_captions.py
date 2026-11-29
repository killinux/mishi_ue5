"""Write each shot's caption into a recorded film: the "label" of the storyboard's shots, shown while the shot runs.

    python Tools/tour_captions.py <film.mp4> <timeline.json> <storyboard.json> <out.mp4> [--title "..."] [--names]

The game does not read "label"; the film's timeline.json (Saved/MishiTour/<slice>) says at which frame each shot starts.
A caption is a small picture made with Pillow (any font, and no escaping of text or font paths for ffmpeg) laid over the
film's lower left corner for the time of its shot (ffmpeg overlay, enable = the shot's time); the sound is copied.
--title: a smaller line above every caption.  --names: shots without a label are captioned with their name (a review copy).
System Python with Pillow; ffmpeg + ffprobe at D:\\Program Files\\ffmpeg\\bin or on the PATH (--ffmpeg).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FFMPEG = r"D:\Program Files\ffmpeg\bin\ffmpeg.exe"
FONTS = (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf")


def caption(lines, height, font_path):
    """The lines (text, share of the film's height) as one RGBA picture: white, with a soft dark shadow to stand on any ground."""
    fonts = [ImageFont.truetype(font_path, max(int(round(height * share)), 8)) for _, share in lines]
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    boxes = [probe.textbbox((0, 0), text, font=f) for (text, _), f in zip(lines, fonts)]
    pad = max(int(height * 0.012), 6)
    gap = max(int(height * 0.008), 3)
    w = max(b[2] for b in boxes) + 2 * pad
    h = sum(b[3] for b in boxes) + gap * (len(lines) - 1) + 2 * pad
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    text = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y = pad
    for (line, _), f, b in zip(lines, fonts, boxes):
        ImageDraw.Draw(shadow).text((pad + 1, y + 2), line, font=f, fill=(0, 0, 0, 255))
        ImageDraw.Draw(text).text((pad, y), line, font=f, fill=(255, 255, 255, 240))
        y += b[3] + gap
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(height / 360.0, 1.5)))
    # (the blurred shadow twice: once is too faint on a bright sky)
    return Image.alpha_composite(Image.alpha_composite(shadow, shadow), text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("timeline")
    ap.add_argument("storyboard")
    ap.add_argument("out")
    ap.add_argument("--title", default="")
    ap.add_argument("--names", action="store_true")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--font", default="")
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--ffmpeg", default="")
    a = ap.parse_args()
    ffmpeg = a.ffmpeg or (FFMPEG if os.path.isfile(FFMPEG) else shutil.which("ffmpeg"))
    if not ffmpeg:
        sys.exit("no ffmpeg (--ffmpeg <path>)")
    ffprobe = os.path.join(os.path.dirname(ffmpeg), "ffprobe.exe")
    if not os.path.isfile(ffprobe):
        ffprobe = shutil.which("ffprobe") or sys.exit("no ffprobe next to ffmpeg or on the PATH")
    font = a.font or next((f for f in FONTS if os.path.isfile(f)), None) or sys.exit("no font (--font <file>)")
    with open(a.timeline, encoding="utf-8") as f:
        t = json.load(f)
    with open(a.storyboard, encoding="utf-8") as f:
        board = json.load(f)
    shots, total = t["shots"], t["frames"]
    if [s["name"] for s in shots] != [b.get("name") for b in board]:
        sys.exit("the timeline's shots are not the storyboard's (%d against %d): another film's timeline?" % (len(shots), len(board)))
    size = subprocess.check_output([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", a.film])
    width, height = (int(x) for x in size.decode().strip().split(",")[:2])
    margin = int(height * 0.035)
    work = tempfile.mkdtemp(prefix="tour_captions_")
    try:
        inputs, graph, last, n = [], [], "0:v", 0
        for k, (shot, b) in enumerate(zip(shots, board)):
            label = b.get("label") or (shot["name"] if a.names else "")
            if not label:
                continue
            lines = ([(a.title, 0.022)] if a.title else []) + [(label, 0.036)]
            picture = caption(lines, height, font)
            n += 1
            path = os.path.join(work, "caption_%02d.png" % n)
            picture.save(path)
            # (half a frame early at both ends: a frame's time is not exactly frame / fps in every file)
            start = max(shot["frame"] - 0.5, 0.0) / a.fps
            end = ((shots[k + 1]["frame"] if k + 1 < len(shots) else total + 1) - 0.5) / a.fps
            inputs += ["-i", path]
            graph.append("[%s][%d:v]overlay=%d:%d:enable='gte(t,%.4f)*lt(t,%.4f)'[v%d]" % (last, n, margin, height - margin - picture.height, start, end, n))
            last = "v%d" % n
        if not n:
            sys.exit("no shot has a label (--names captions them with their names)")
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", a.film] + inputs + [
            "-filter_complex", ";".join(graph), "-map", "[%s]" % last, "-map", "0:a?",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(a.crf), "-preset", "slow", "-c:a", "copy", "-movflags", "+faststart", a.out]
        code = subprocess.call(cmd)
        if code != 0 or not os.path.isfile(a.out):
            sys.exit("ffmpeg failed (%d)" % code)
        print("%d captions on %dx%d, %.1f s -> %s (%.1f MB)" % (n, width, height, total / a.fps, a.out, os.path.getsize(a.out) / 1048576.0))
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
