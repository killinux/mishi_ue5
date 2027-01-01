"""Check the local menu against imported levels without opening the editor or rendering pictures.

    python Tools/check_menu.py
    python Tools/check_menu.py --exe     # load Menu and each listed level in the packaged Development build, NullRHI
    python Tools/check_menu.py --exe --controls   # also check room lighting and opening/closing the outfit picker
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import make_menu


ROOT = Path(make_menu.ROOT)
EXE = ROOT / "out/package/Windows/MishiUE/Binaries/Win64/MishiUE.exe"


def check(menu, entries, images):
    """A room in 'rooms' but missing from 'suits' cannot be opened from the character page."""
    errors = []
    expected = {e["slice"]: e for e in entries}
    pictures = menu["images"]
    if not entries:
        errors.append("No imported levels found")
    for pic in pictures:
        if not (images / (pic + ".png")).is_file():
            errors.append("Missing menu picture: " + pic)

    def picture(node, what, key="image"):
        index = node.get(key, -1)
        if type(index) is not int or not 0 <= index < len(pictures):
            errors.append("%s: invalid %s index %s" % (what, key, index))

    for char in menu["characters"]:
        name = char["name"]
        picture(char, name)
        outfits = 0
        for card in char["suits"]:
            picture(card, name + " / " + card["name"])
        for kind, group, button in [("eros", "rooms", "room"), ("showcase", "battles", "battle")]:
            items = char[group]
            buttons = [card[button] for card in char["suits"] if button in card]
            if sorted(buttons, key=lambda b: b["slice"]) != sorted(items, key=lambda b: b["slice"]):
                errors.append("%s: %s and suit buttons disagree" % (name, group))
            for item in items:
                sl = item["slice"]
                source = expected.pop(sl, None)
                if not source:
                    errors.append(sl + ": duplicate or absent from imported levels")
                    continue
                outfits = max(outfits, source["outfits"])
                if source["kind"] != kind or make_menu.NAMES.get(source["letter"], source["letter"]) != name:
                    errors.append(sl + ": wrong character or scene type")
                for mesh in source.get("outfit_meshes", []):
                    prefix = "/Game/Mishi/wardrobe_"
                    if mesh.startswith(prefix) and not mesh.startswith(prefix + source["letter"]):
                        errors.append("%s: outfit belongs to another character: %s" % (sl, mesh))
                for key, value in make_menu.menu_item(source).items():
                    if item.get(key) != value:
                        errors.append("%s: %s should be %s" % (sl, key, value))
                picture(item, sl)
                if kind == "eros":
                    picture(item, sl, "tall")
        if char["outfits"] != outfits:
            errors.append("%s: outfit count should be %d" % (name, outfits))
        if char["suits"] != make_menu.suits_of(char):
            errors.append(name + ": stale suit cards")
    errors.extend(sl + ": missing from menu" for sl in expected)
    return errors


def load_level(exe, name, log_dir, controls=None):
    """Check the actual map name as well as the exit code. A missing map can silently return to Menu."""
    log = log_dir / (name + ".log")
    log.unlink(missing_ok=True)
    level = "/Game/Mishi/Maps/" + name
    cmd = [str(exe), level, "-nullrhi", "-nosound", "-unattended", "-nosplash", "-NoCrashDialog", "-abslog=" + str(log)]
    if controls:
        cmd += ["-MishiRoomMegaLights", "-MishiAt=0.3:MishiWardrobe;0.5:MishiWardrobe;0.7:quit"]
    else:
        cmd.append("-ExecCmds=quit")
    try:
        run = subprocess.run(cmd, cwd=exe.parent, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return "timeout"
    if run.returncode or not log.is_file():
        return "exit %d or missing log" % run.returncode
    text = log.read_text(encoding="utf-8", errors="replace")
    if "Bringing World " + level + "." not in text:
        return "wrong map"
    if name != "Menu" and "LogMishi: MishiCouple_" not in text:
        return "scene did not initialize"
    if ": Error:" in text or "Fatal error:" in text:
        return "engine error"
    if controls:
        if ("LogMishi: room MegaLights: on" in text) != (controls["kind"] == "eros"):
            return "room lighting override mismatch"
        n = controls["outfits"]
        actual = [line.split("LogMishi: wardrobe: ", 1)[1].strip() for line in text.splitlines() if "LogMishi: wardrobe: " in line]
        expected = ["%s (%d outfits)" % (state, n) for state in ("open" if n > 1 else "closed", "closed")]
        if actual != expected:
            return "wardrobe expected %s, got %s" % (expected, actual)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--exe", type=Path, nargs="?", const=EXE, help="check all maps with the Development game binary")
    parser.add_argument("--controls", action="store_true", help="exercise the controls in each scene without rendering")
    args = parser.parse_args()
    if args.controls and not args.exe:
        parser.error("--controls requires --exe")
    entries = make_menu.slices()
    folder = Path(make_menu.OUT)
    menu = json.loads((folder / "menu.json").read_text(encoding="utf-8"))
    errors = check(menu, entries, folder / "images")
    chars = menu["characters"]
    print("%d characters, %d cards, %d rooms, %d battles, %d pictures" % (
        len(chars), *(sum(len(c[k]) for c in chars) for k in ("suits", "rooms", "battles")), len(menu["images"])))
    if errors:
        sys.exit("\n".join(errors))
    print("Menu matches imported scenes and all card buttons.", flush=True)
    if args.exe:
        exe = args.exe.resolve(strict=True)
        log_dir = ROOT / "_work" / "check_menu"
        log_dir.mkdir(parents=True, exist_ok=True)
        levels = {"Menu": None, **{e["slice"]: e for e in entries}}
        for i, (name, entry) in enumerate(levels.items(), 1):
            problem = load_level(exe, name, log_dir, entry if args.controls else None)
            if problem:
                errors.append("%s: %s" % (name, problem))
            print("%d/%d  %s  %s" % (i, len(levels), name, problem or "ok"), flush=True)
        if errors:
            sys.exit("\n".join(errors) + "\nLogs: " + str(log_dir))


if __name__ == "__main__":
    main()
