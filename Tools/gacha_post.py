"""The look of a remade 出厂动画 (the game's character reveal) laid over a recorded tour: white flashes, a cold purple grade,
the eye in magenta light, the name as a title, fades - the post-production the game's own video has.

    python Tools/gacha_post.py <raw.mp4> <timeline.json> <out.mp4> --title "天乃宫妃 · 寂静之冕" --sub "Crown of Silence"
        [--flash eye] [--magenta eye] [--title-at reveal:1.2]

--flash <shot>: a white flash at the cut to that shot; --magenta <shot>: that shot in magenta light; --title-at <shot>:<s>:
the title fades in that many seconds into that shot.  The film opens from white and fades out to black.
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FFMPEG = r"D:\Program Files\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"D:\Program Files\ffmpeg\bin\ffprobe.exe"


def title_png(path, title, sub, width):
    """The name on a transparent picture, with a soft dark shadow."""
    big = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", int(width * 0.036))
    small = ImageFont.truetype(r"C:\Windows\Fonts\georgiai.ttf" if os.path.isfile(r"C:\Windows\Fonts\georgiai.ttf") else r"C:\Windows\Fonts\msyh.ttc", int(width * 0.019))
    w, h = int(width * 0.42), int(width * 0.09)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for layer, colour in ((shadow, (0, 0, 0, 200)), (im, (255, 246, 250, 255))):
        d = ImageDraw.Draw(layer)
        d.text((int(w * 0.02), 0), title, font=big, fill=colour)
        d.text((int(w * 0.05), int(h * 0.58)), sub, font=small, fill=colour if layer is shadow else (235, 205, 240, 255))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=width * 0.004))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(shadow, (2, 3))
    out.alpha_composite(im)
    out.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("timeline")
    ap.add_argument("out")
    ap.add_argument("--title", default="")
    ap.add_argument("--sub", default="")
    ap.add_argument("--flash", default="")
    ap.add_argument("--magenta", default="")
    ap.add_argument("--title-at", default="")
    a = ap.parse_args()
    t = json.load(open(a.timeline, encoding="utf-8"))
    fps = float(t.get("fps") or 30.0)
    starts = {s["name"]: s["frame"] / fps for s in t["shots"]}
    ends = {}
    shots = sorted(t["shots"], key=lambda s: s["frame"])
    total = t["frames"] / fps
    for k, s in enumerate(shots):
        ends[s["name"]] = shots[k + 1]["frame"] / fps if k + 1 < len(shots) else total
    w, h = (int(x) for x in subprocess.check_output([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                                     "-of", "csv=p=0", a.raw]).decode().strip().split(","))
    v = ["fade=t=in:st=0:d=1.0:color=white"]
    if a.flash in starts:
        te = starts[a.flash]
        v.append("eq=brightness='if(between(t,%.3f,%.3f),(1-(t-%.3f)/0.45)*0.85,0)':eval=frame" % (te, te + 0.45, te))
    # a cold night: blue-violet shadows, a little magenta in the highlights
    # (the game's reveal is in a dark crypt; here the castle roof under a day sky - its highlights pulled down, the whole cooled)
    v.append("curves=all='0/0 0.5/0.40 1/0.80'")
    v.append("colorbalance=rs=-0.06:gs=-0.09:bs=0.12:rm=0.04:gm=-0.07:bm=0.09:rh=0.04:gh=-0.05:bh=0.06")
    if a.magenta in starts:
        v.append("colorbalance=rs=0.25:gs=-0.2:bs=0.16:rm=0.36:gm=-0.26:bm=0.22:rh=0.2:gh=-0.12:bh=0.12:enable='between(t,%.3f,%.3f)'" % (starts[a.magenta], ends[a.magenta]))
    v.append("eq=contrast=1.12:saturation=1.12")
    v.append("vignette=angle=PI/4.4")
    v.append("fade=t=out:st=%.3f:d=1.2" % max(total - 1.2, 0.0))
    graph = "[0:v]" + ",".join(v) + "[v0]"
    inputs = ["-i", a.raw]
    tmp = tempfile.mkdtemp()
    if a.title and ":" in a.title_at:
        shot, delay = a.title_at.split(":")
        at = starts.get(shot, 0.0) + float(delay)
        png = os.path.join(tmp, "title.png")
        title_png(png, a.title, a.sub, w)
        inputs += ["-loop", "1", "-i", png]
        graph += ";[1:v]format=rgba,fade=t=in:st=%.3f:d=0.9:alpha=1[t];[v0][t]overlay=x=%d:y=%d:enable='gte(t,%.3f)':shortest=1[v]" % (
            at, int(w * 0.55), int(h * 0.38), at)
        last = "[v]"
    else:
        last = "[v0]"
    graph += ";[0:a]afade=t=in:st=0:d=0.6,afade=t=out:st=%.3f:d=1.2[a]" % max(total - 1.2, 0.0)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    cmd = [FFMPEG, "-y", "-loglevel", "error"] + inputs + ["-filter_complex", graph, "-map", last, "-map", "[a]", "-t", "%.3f" % total,
                                                         "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                                                         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out]
    code = subprocess.call(cmd)
    shutil.rmtree(tmp, ignore_errors=True)
    print("%s -> %s (%.1f s, %dx%d)%s" % (a.raw, a.out, total, w, h, "" if code == 0 else " FAILED %d" % code))


if __name__ == "__main__":
    main()
