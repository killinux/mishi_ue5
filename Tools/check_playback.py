"""Exercise the packaged Development game without rendering or playing audio.

    python Tools/check_playback.py [--exe path/to/MishiUE.exe] [--scene c_eros01_10]
    python Tools/check_playback.py --rooms-of Rana

The short menu smoke test cannot detect a broken successor after a long one-shot.
Run all phases, check which voice files were selected and load every alternate mesh.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys
import threading

import check_menu
import import_character
import make_menu


def sequence(scene):
    # Names starting with "_" suppress screenshots. Hiding her would skip SetOutfit.
    def step(name, seconds, **options):
        return dict(name="_" + name, seconds=seconds, **options)

    battle = scene.get("kind") == "showcase"
    steps = [step("start", .25, phase=0)]
    for i in range(len(scene["phases"])):
        dwell = 12 if battle else (60 if i == len(scene["phases"]) - 1 else 3)
        steps.append(step("phase%d" % i, dwell, phase=i))
    steps.append(step("reset", .4, phase=0))
    for i in range(1, len(scene.get("outfits", []))):
        steps.append(step("switch%d" % i, .15, outfit=i))
    if scene.get("outfits"):
        steps.append(step("default", .15, outfit=0))
    return steps


def validate(scene, level, log):
    issues = []
    if "Bringing World /Game/Mishi/Maps/" + level + "." not in log or "LogMishi: shots: done" not in log:
        issues.append("wrong level or incomplete playback")
    if ": Error:" in log or "Fatal error:" in log or "LogMishi: Warning:" in log:
        issues.append("engine error or gameplay warning")
    if "Scale3D is (nearly) zero" in log:
        issues.append("invalid collision scale")
    if re.search(r"SkipPackage: \S+_helpers ", log):
        issues.append("missing helper table requested")

    for outfit in scene.get("outfits", [])[1:]:
        package = outfit["mesh"].split(".", 1)[0]
        if not package or "CreateAsyncPackages: AddPackage: " + package + " " not in log:
            issues.append("outfit did not load " + package)
    for part in scene.get("parts", []):
        token = "_" + part["female_clip"].lower() + "_"
        matches = [v for v in scene.get("voices", []) if v["part"] == part["name"]
                   and any(token in (v.get(lang) or "").lower() for lang in ("jp", "en"))]
        if matches and not any("voice part %s clip=%s jp=%s en=%s" % (
                part["name"], part["female_clip"], v.get("jp") or "", v.get("en") or "") in log for v in matches):
            issues.append("wrong voice for " + part["name"])
    for part, cues in scene.get("cues", {}).items():
        for cue in cues:
            file = cue.get("file") or ""
            if cue["kind"] == "sfx" and file.lower().startswith("vo_"):
                if "voice cue %s file=%s" % (part, file) not in log:
                    issues.append("voice still routed as an effect " + file)
    return issues


def run(exe, output, level):
    folder = output / level
    folder.mkdir(parents=True, exist_ok=True)
    scene = json.loads((check_menu.ROOT / "Import" / level / "slice.json").read_text(encoding="utf-8-sig"))
    script = folder / "steps.json"
    script.write_text(json.dumps(sequence(scene)), encoding="utf-8")
    log = folder / "game.log"
    log.unlink(missing_ok=True)
    profile = output / ("profile_%d" % threading.get_ident())
    args = [str(exe), "/Game/Mishi/Maps/" + level, "-nullrhi", "-nosound", "-NoSaveConfig",
            "-nosplash", "-unattended", "-NoCrashDialog", "-benchmark", "-fps=20", "-abslog=" + str(log),
            "-MishiShots=" + str(script), "-MishiShotsDir=" + str(folder), "-UserDir=" + str(profile),
            "-LogCmds=LogMishi Verbose,LogStreaming Verbose"]
    try:
        proc = subprocess.run(args, cwd=exe.parent, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return ["timeout"]
    if proc.returncode or not log.is_file():
        return ["exit %d or missing log" % proc.returncode]
    return validate(scene, level, log.read_text(encoding="utf-8", errors="replace"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, default=check_menu.EXE)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--scene", action="append")
    selection.add_argument("--rooms-of", metavar="CHARACTER", help="check only imported rooms for one character (奥莉拉娜, Rana, f)")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs requires a positive worker count")
    entries = make_menu.slices()
    if args.rooms_of is not None:
        try:
            letter = import_character.resolve(args.rooms_of)
        except ValueError:
            parser.error("unknown character: " + args.rooms_of + " (see Tools/import_character.py --list)")
        entries = [e for e in entries if e["kind"] == "eros" and e["letter"] == letter]
        if not entries:
            parser.error("no imported rooms for " + args.rooms_of)
    levels = [entry["slice"] for entry in entries]
    if args.scene:
        unknown = sorted(set(args.scene) - set(levels))
        if unknown:
            parser.error("not a playable level: " + ", ".join(unknown))
        levels = list(dict.fromkeys(args.scene))
    if not levels:
        parser.error("no imported levels")
    exe = args.exe.resolve(strict=True)
    output = check_menu.ROOT / "_work" / "check_playback"
    failed = 0
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = pool.map(lambda level: run(exe, output, level), levels)
        for i, (level, problems) in enumerate(zip(levels, results), 1):
            failed += bool(problems)
            print("%d/%d %s %s" % (i, len(levels), level, ", ".join(problems) or "ok"), flush=True)
    print("%d/%d passed. Logs in %s" % (len(levels) - failed, len(levels), output))
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
