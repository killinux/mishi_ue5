"""The sound track of a recorded tour.

The game process records without a sound device and writes down what the scene played and when (<frames>/timeline.json, by
frame).  This puts the same sounds together with ffmpeg: a voice line is cut off by the next one, a part's loop runs until the
next part's starts, a skill's own sounds play to their ends, the room's music loops under it all - at the volumes the game uses.

    python Tools/tour_audio.py --frames Saved/MishiTour/eros15_07 --slice Import/eros15_07 --out Saved/MishiTour/eros15_07/tour.m4a
                               [--shots <the storyboard>] [--lufs -16]

The frame rate is the timeline's own ("fps"; a recording made before it was written there: --fps, 30).
--shots: the storyboard the film was recorded from.  A shot with "voice": false keeps its effects and loses its voice lines
         (a film that plays one action nine times does not say the same line nine times).
--lufs:  the whole track is brought to this loudness (integrated, EBU R 128), as far as its peaks leave room under -1 dBFS.
         As mixed - the game's own levels, the music at a fifth - a showcase film came to -21 LUFS; -16 is where films
         that are watched on a computer sit.  One gain for everything: what is louder than what stays the game's.

System Python; ffmpeg at D:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe or on the PATH (--ffmpeg).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

FFMPEG = r"D:\Program Files\ffmpeg\bin\ffmpeg.exe"


def sound_file(slice_dir, name):
    """The .wav made for Unreal's import when there is one (it loops without a gap), the game's .ogg otherwise."""
    stem = os.path.splitext(name)[0]
    for path in (os.path.join(slice_dir, "_wav", stem + ".wav"), os.path.join(slice_dir, "audio", name)):
        if os.path.isfile(path):
            return path
    return None


def loudness(ffmpeg, path):
    """(integrated LUFS, true peak dBFS) of a sound file, or None."""
    r = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True)
    tail = r.stderr.decode("utf-8", "replace").split("Summary:")[-1]
    i = re.search(r"I:\s*(-?[\d.]+) LUFS", tail)
    p = re.search(r"Peak:\s*(-?[\d.]+) dBFS", tail)
    return (float(i.group(1)), float(p.group(1))) if i and p else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--frames", required=True, help="the folder of the recorded frames (holds timeline.json)")
    ap.add_argument("--slice", required=True, help="Import/<slice> (slice.json, audio/, _wav/)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--fps", type=float, default=30.0, help="for a timeline without its own")
    ap.add_argument("--shots", default="", help="the storyboard: its shots with \"voice\": false lose their voice lines")
    ap.add_argument("--lufs", type=float, default=0.0, help="the track's loudness (0: as mixed)")
    ap.add_argument("--ffmpeg", default=FFMPEG if os.path.isfile(FFMPEG) else (shutil.which("ffmpeg") or "ffmpeg"))
    args = ap.parse_args()

    with open(os.path.join(args.frames, "timeline.json"), encoding="utf-8") as f:
        timeline = json.load(f)
    with open(os.path.join(args.slice, "slice.json"), encoding="utf-8") as f:
        slice_data = json.load(f)
    fps = float(timeline.get("fps") or args.fps)
    total = timeline["frames"] / fps
    events = sorted(timeline.get("sounds", []), key=lambda e: e["frame"])
    # the shots that are to be without a voice: [first frame, the next shot's first frame)
    mute, dropped = [], 0
    if args.shots and os.path.isfile(args.shots):
        with open(args.shots, encoding="utf-8") as f:
            board = json.load(f)
        shots = timeline.get("shots", [])
        if [s["name"] for s in shots] == [b.get("name") for b in board]:
            for k, b in enumerate(board):
                if b.get("voice") is False:
                    mute.append((shots[k]["frame"], shots[k + 1]["frame"] if k + 1 < len(shots) else timeline["frames"] + 1))
        else:
            print("tour audio: %s is not this film's storyboard (its shots differ): no voice taken out" % args.shots)
    # (a voice line is a "voice" event - or a skill's own sound whose file is one: some timelines play her line as a sound
    # of the skill, vo_<name>_battle_... - Lynn's j08 does)
    def spoken(e):
        return bool(e.get("file")) and (e["kind"] == "voice" or os.path.basename(e["file"]).lower().startswith("vo_"))

    if mute:
        kept = [e for e in events if not (spoken(e) and any(a <= e["frame"] < b for a, b in mute))]
        dropped = len(events) - len(kept)
        events = kept

    inputs, chains, labels = [], [], []

    def add(path, start, length, volume, loop):
        if length <= 0.02 or volume <= 0.0:
            return
        i = len(inputs)
        inputs.append((path, loop))
        fade = min(0.05, length / 2)
        chain = "[%d:a]atrim=0:%.3f,afade=t=out:st=%.3f:d=%.3f,volume=%.3f" % (i, length, length - fade, fade, volume)
        if start > 0.0:
            chain += ",adelay=%d:all=1" % round(start * 1000)
        chains.append(chain + "[a%d]" % i)
        labels.append("[a%d]" % i)

    music = slice_data.get("music") or {}
    path = sound_file(args.slice, music.get("file", "")) if music.get("file") else None
    if path:
        add(path, 0.0, total, float(music.get("volume", 0.35)), True)
    missing = []
    for kind, loop in (("voice", False), ("sfx", True)):
        mine = [e for e in events if e["kind"] == kind]
        for n, e in enumerate(mine):
            if not e.get("file"):
                continue                        # that kind stops here
            start = e["frame"] / fps
            end = mine[n + 1]["frame"] / fps if n + 1 < len(mine) else total
            path = sound_file(args.slice, e["file"])
            if not path:
                missing.append(e["file"])
                continue
            add(path, start, end - start, float(e.get("volume", 1.0)), loop)
    # a skill's own sounds (kind "shot"): each plays to its end, whatever follows
    shots = [e for e in events if e["kind"] == "shot" and e.get("file")]
    for e in shots:
        path = sound_file(args.slice, e["file"])
        if not path:
            missing.append(e["file"])
            continue
        add(path, e["frame"] / fps, total - e["frame"] / fps, float(e.get("volume", 1.0)), False)
    if not inputs:
        sys.exit("no sounds in the timeline")

    cmd = [args.ffmpeg, "-y", "-loglevel", "error"]
    for path, loop in inputs:
        if loop:
            cmd += ["-stream_loop", "-1"]
        cmd += ["-i", path]
    graph = ";".join(chains) + ";" + "".join(labels) + "amix=inputs=%d:normalize=0:duration=longest,atrim=0:%.3f,alimiter=limit=0.95[out]" % (
        len(labels), total)
    script = os.path.join(args.frames, "tour_audio_filter.txt")
    with open(script, "w", encoding="utf-8") as f:
        f.write(graph)
    said = ""
    if args.lufs:
        # the mix as it is into a .wav, measured, then written out with one gain (nothing is packed twice)
        mix = os.path.join(args.frames, "tour_mix.wav")
        r = subprocess.run(cmd + ["-filter_complex_script", script, "-map", "[out]", "-c:a", "pcm_s24le", mix])
        got = loudness(args.ffmpeg, mix) if r.returncode == 0 else None
        if got:
            # The whole gain, and a limiter for the few peaks it lifts over -1 dBFS (a blow's crack, a few milliseconds).  A gain
            # held down to the loudest peak left a08's film 3 dB under a06's: one hit 4.5 dB under full scale decided it.
            gain = args.lufs - got[0]
            said = ", %.1f LUFS and a peak of %.1f dBFS as mixed, %+.1f dB%s" % (got[0], got[1], gain,
                                                                              " (peaks over -1 dBFS limited)" if got[1] + gain > -1.0 else "")
            r = subprocess.run([args.ffmpeg, "-y", "-loglevel", "error", "-i", mix, "-af", "volume=%.2fdB,alimiter=limit=0.89:level=0:attack=2:release=60:latency=1" % gain,
                                "-c:a", "aac", "-b:a", "192k", args.out])
        elif r.returncode == 0:
            said = ", its loudness could not be read: as mixed"
            r = subprocess.run([args.ffmpeg, "-y", "-loglevel", "error", "-i", mix, "-c:a", "aac", "-b:a", "192k", args.out])
        if os.path.isfile(mix):
            os.remove(mix)
    else:
        r = subprocess.run(cmd + ["-filter_complex_script", script, "-map", "[out]", "-c:a", "aac", "-b:a", "192k", args.out])
    print("tour audio: %.1f s at %g frames a second, %d sounds (%d voice%s, %d loops, %d one-shots)%s%s -> %s" % (
        total, fps, len(inputs), sum(1 for e in events if spoken(e)),
        " - %d taken out by the storyboard" % dropped if dropped else "",
        sum(1 for e in events if e["kind"] == "sfx" and e.get("file")), len(shots),
        ", missing %s" % sorted(set(missing)) if missing else "", said, args.out))
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
