"""Import one character's Unity catalog and prepared wardrobe assets into MishiUE."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import character_outfits
import make_menu


ROOT = Path(make_menu.ROOT)
GENERATED = ROOT.parent / "mishi/Assets/Mishi/Generated"
NAMES = dict(zip("abcdefghijklm", "Ines Kart Misa Erin Miri Rana Luf Fen Sera Lynn Keleira SFox Amano".split()))


def resolve(name):
    key = name.strip().casefold()
    if key == "inase":
        return "a"
    for letter, english in NAMES.items():
        if key in (letter, english.casefold(), make_menu.NAMES[letter].casefold()):
            return letter
    raise ValueError(f"找不到角色「{name}」，用 --list 查看可用名称")


def catalog(generated, letter, entries):
    """Read just the top-level identifiers. A scene number need not be a posture number."""
    if not generated.is_dir():
        raise ValueError(f"找不到 Unity 数据目录 {generated}，可用 --generated 指定")
    records = {}
    for path in sorted(generated.glob(letter + "[0-9]*/eros*.asset")):
        if not re.fullmatch(r"eros\d+", path.stem):
            continue
        fields = {}
        with path.open(encoding="utf-8-sig") as f:
            for line in f:
                match = re.fullmatch(r"  (id|scene|outfit): (\S+)\s*", line)
                if match:
                    fields[match[1]] = match[2]
                    if len(fields) == 3:
                        break
        pid = fields.get("id", "")
        outfit = fields.get("outfit", "")
        match = re.fullmatch(f"suit_{NAMES[letter]}" + r"(_FM)?_posture_(\d+)", pid)
        if (not match or fields.get("scene") != path.stem or outfit != path.parent.name
                or not re.fullmatch(letter + r"\d+(_fm)?", outfit) or bool(match[1]) != outfit.endswith("_fm")):
            raise ValueError(f"角色、场景或服装标识不匹配 {path}")
        if pid in records:
            raise ValueError(f"重复的角色条目 {pid}，请检查 {path}")
        suit = make_menu.POSTURE_IDS.get(pid) if match[1] else make_menu.POSTURE_SUITS[letter].get(int(match[2]))
        records[pid] = dict(Name=pid, CharacterName=make_menu.NAMES[letter], SuitName=suit or pid,
                            Outfit=outfit, Scene=path.stem, Slices=[], Maps=[])
    if not records:
        raise ValueError(f"{generated} 中没有 {make_menu.NAMES[letter]} 的角色记录")
    for entry in entries:
        if entry["kind"] != "eros" or entry["letter"] != letter:
            continue
        name, pid = entry["slice"], entry["posture_id"]
        if pid not in records:
            # A standalone study (e.g. study_m04) can be in the menu without a Unity source row.
            # Keep the catalog faithful to the source, even when its outfit code matches another row.
            if entry.get("study"):
                continue
            raise ValueError(f"{name} 的标识 {pid!r} 在角色数据中不存在")
        records[pid]["Slices"].append(name)
        path = ROOT / "Content/Mishi/Maps" / (name + ".umap")
        if path.is_file() and path.stat().st_size:
            records[pid]["Maps"].append("/Game/Mishi/Maps/" + name)
    return sorted(records.values(), key=lambda row: ("_FM_" in row["Name"], int(row["Name"].split("_")[-1])))


def run_editor(job):
    saved = ROOT / "Saved"
    saved.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="character_", dir=saved) as tmp:
        request = Path(tmp) / "job.json"
        result = Path(tmp) / "result.json"
        request.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        cmd = ["powershell", "-NoProfile", "-File", str(ROOT / "Tools/ue.ps1"), "character"]
        proc = subprocess.run(cmd, cwd=ROOT, env=dict(os.environ, MISHI_CHARACTER_JOB=str(request)))
        # Unreal can exit successfully after Python raises. Only trust this invocation's result.
        reply = json.loads(result.read_text(encoding="utf-8")) if result.is_file() else {}
        if reply.get("error"):
            raise ValueError(reply["error"])
        if proc.returncode or reply.get("outfits") != job["outfits"] or reply.get("rows") != len(job["rows"]):
            raise ValueError(f"UE 未确认导入完成，退出码 {proc.returncode}，请查看 {saved / 'Logs/MishiUE.log'}")
        return reply


def main(argv=None):
    parser = argparse.ArgumentParser(description="按角色导入 UE 数据表和已有的着装模型，不生成场景或截图。")
    parser.add_argument("character", nargs="?", help="角色名、英文名或代号，例如 奥莉拉娜、Rana、f")
    parser.add_argument("--list", action="store_true", help="列出角色代号和名称")
    parser.add_argument("--generated", type=Path, default=GENERATED, help="Unity 的 Assets/Mishi/Generated 目录")
    parser.add_argument("--dry-run", action="store_true", help="只预检，不启动 UE 或写入文件")
    parser.add_argument("--force", action="store_true", help="重新导入已完成的着装模型")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--catalog-only", action="store_true", help="仅导入角色数据表")
    group.add_argument("--outfits-only", action="store_true", help="仅导入本地着装切片，无需 Unity 目录")
    args = parser.parse_args(argv)
    if args.list:
        for letter, english in NAMES.items():
            print(f"{letter}  {english:8}  {make_menu.NAMES[letter]}")
        return 0
    if not args.character:
        parser.error("请指定一个角色，或用 --list 查看名称")
    if args.catalog_only and args.force:
        parser.error("--force 仅用于重新导入着装模型")
    letter = resolve(args.character)
    print(f"{make_menu.NAMES[letter]} ({NAMES[letter]} / {letter})")
    rows, pending, done = [], [], []
    if not args.outfits_only:
        rows = catalog(args.generated, letter, make_menu.slices(require_map=False))
        for row in rows:
            status = "已有关卡" if row["Maps"] else "仅有切片" if row["Slices"] else "仅有记录"
            print(f"  {row['Name']:<27} {row['SuitName']}  {status}")
        print(f"数据表 {len(rows)} 条，已有切片 {sum(len(r['Slices']) for r in rows)} 个，"
              f"已有 UE 关卡 {sum(len(r['Maps']) for r in rows)} 个")
    if not args.catalog_only:
        pending, done = character_outfits.select(ROOT, letter, args.force)
        print(f"着装模型待导入 {len(pending)} 个，已完成 {len(done)} 个", *pending)
        character_outfits.check_caches(ROOT, pending)
        if not pending and not done:
            print("Import 目录中暂无该角色的着装切片")
            if args.outfits_only:
                return 1
    if args.dry_run or (not rows and not pending):
        return 0
    print("正在导入 UE…", flush=True)
    reply = run_editor(dict(letter=letter, rows=rows, outfits=pending, force=args.force))
    if rows:
        print(f"数据表{reply['status']} /Game/Mishi/Characters/DT_{letter}，共 {len(rows)} 条")
    if pending:
        print(f"已导入并校验 {len(pending)} 个着装模型")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        sys.exit(f"导入失败 — {exc}")
