"""Build selected, self-contained dressed visits using the project's existing library scenery."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

import make_menu
import study_gestures

ROOT = Path(__file__).resolve().parents[1]
IMPORT = ROOT / "Import"
VISITS = {
    # Costume, source character, menu posture, gesture variant, costume name verified
    "l01": ("SFox", 1, 0, True),
    "m04": ("Amano", 1, 1, False),
}


def scene(wid, library):
    who, number, variant, verified = VISITS[wid]
    key = wid[0]
    suit = make_menu.POSTURE_SUITS[key][number]
    name = f"{make_menu.NAMES[key]} · {suit}（着装版" + ("）" if verified else "，服装待核）")
    origin = dict(position=[0, 0, 0], rotation=[0, 0, 0, 1])
    offset = dict(origin, scale=[1, 1, 1])
    z = 1.60
    # Camera targets are relative to the actor's home transform, unlike room placements.
    target = [0, 0.94, 0]
    result = {k: library[k] for k in ("space", "room", "lights", "render_settings", "post")}
    result.update(kind="study", study_letter=key, outfit=wid, title=name, scene="study_" + wid,
                  posture=f"suit_{who}_posture_{number}", outfit_verified=verified,
                  gesture_variant=variant, posture_anchor=origin,
                  anchor=dict(origin, name="Visitor", position=[0, 0, z]),
                  camera=dict(fov=30, top=[1.65, 1.55], middle=[0.20, 3.98], bottom=[-0.78, 2.7],
                              x_axis=167 if key == "l" else 194, y_axis=0.5, zoom=0.73, zoom_min=0.18, zoom_max=1.9,
                              target=target, box_center=target, box_extent=[0.72, 0.92, 0.72]),
                  female=dict(fbx="female.fbx", root=f"pc_{wid}_hd", ok=True, offset=offset, character=wid),
                  male=dict(ok=False), phases=[], phase_rules=[], parts=[], auto=[0, 1, 2],
                  shape_tracks={}, cues={}, voices=[], lines=[], audio=[], sfx=[], props=[])
    for i, (clip, label, seconds) in enumerate(study_gestures.clips(variant)):
        result["phases"].append(dict(trigger=clip, label=label, timer=[seconds, seconds]))
        result["phase_rules"].append(dict(trigger=clip, to=clip, duration=.32, phase_equals=[], phase_not_equals=[]))
        result["parts"].append(dict(name=clip, female_clip=clip, male_clip=None, loop=True, speed=1,
                                    duration=seconds, next="", exit_time=1.0, blend=.32, phase=i))
    return result


def run(args):
    library = json.loads((IMPORT / "g_eros24_10/slice.json").read_text(encoding="utf-8"))
    names = []
    for wid in dict.fromkeys(args.outfit):
        data = scene(wid, library)
        folder = IMPORT / data["scene"]
        stem = f"pc_{wid}_hd"
        blend = args.assets / VISITS[wid][0] / "blend" / stem / (stem + ".blend")
        if not args.reuse_export:
            if not blend.is_file():
                raise FileNotFoundError(blend)
            subprocess.run([args.blender, "-b", "--factory-startup", "--disable-autoexec", blend,
                            "--python-exit-code", "1", "--python", ROOT / "Tools/study_export.py",
                            "--", folder, wid[0]], check=True)
        mats = json.loads((folder / "materials.json").read_text(encoding="utf-8"))
        layers = [m for key, m in mats.items() if "skin" in key.lower()]
        if not layers or not all(m["shader"] == "Mishi/Fabric" and not m["textures"] and
                                 not m["transparent"] and not m["alpha_clip"] for m in layers):
            raise ValueError("Missing opaque underlayer for " + wid)
        if not (folder / "female.fbx").is_file() or not any(m["shader"] == "Mishi/StudyOutfit" for m in mats.values()):
            raise ValueError("Missing dressed mesh or materials for " + wid)
        for m in mats.values():
            for texture in m["textures"].values():
                if not (folder / "textures" / texture).is_file():
                    raise FileNotFoundError(texture)
        (folder / "slice.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        names.append(data["scene"])
    with tempfile.TemporaryDirectory(dir=ROOT / "Saved", prefix="visits_") as temp:
        done = Path(temp, "done.json")
        subprocess.run([args.editor, ROOT / "MishiUE.uproject", "/Engine/Maps/Entry",
                        "-ini:Engine:[/Script/EngineSettings.GameMapsSettings]:EditorStartupMap=/Engine/Maps/Entry.Entry",
                        "-ExecutePythonScript=" + (ROOT / "Tools/ue_study.py").as_posix(),
                        "-unattended", "-nullrhi", "-nosound", "-nosplash", "-nopause", "-NoCrashDialog",
                        "-abslog=" + str(ROOT / "Saved/Logs/Study.log")], cwd=ROOT, check=True,
                       env=dict(os.environ, MISHI_VISITS=",".join(names), MISHI_VISIT_RESULT=str(done),
                                MISHI_QUIT="0", MISHI_FORCE="0"))
        if not done.is_file() or json.loads(done.read_text()) != names:
            raise RuntimeError("UE did not confirm all maps. See Saved/Logs/Study.log")
    print("Built " + ", ".join(names))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("outfit", choices=VISITS, nargs="+")
    p.add_argument("--reuse-export", action="store_true", help="Use the already exported FBX and local maps")
    p.add_argument("--assets", type=Path, default=Path("E:/game_export/RiseOfEros"))
    p.add_argument("--blender", type=Path, default=Path("D:/Program Files/blender-3.6.15-windows-x64/blender.exe"))
    p.add_argument("--editor", type=Path, default=Path("D:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe"))
    run(p.parse_args())
