"""Select prepared, clothed wardrobe slices and check import_slice.py results without Unreal."""
import json
import os
from pathlib import Path
import re


def _read(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} 应为 JSON 对象")
    return data


def _nonempty(path):
    return path.is_file() and path.stat().st_size > 0


def _failure(report):
    if not isinstance(report, dict):
        return "导入报告格式错误"
    if report.get("error"):
        return report["error"]
    warnings = report.get("warnings", [])
    if not isinstance(warnings, list) or not all(isinstance(w, str) for w in warnings):
        return "导入报告的 warnings 格式错误"
    for warning in warnings:
        if re.search(r"no material for slots|no game material data|bind .* cm apart", warning, re.I):
            return warning
    return None


def _complete(root, folder):
    if not _nonempty(root / "Content/Mishi" / folder.name / "Female/female.uasset"):
        return False
    # The report may have been replaced by a later materials-only update.
    report = folder / "ue_import_report.json"
    try:
        data = _read(report)
        steps = data.get("steps")
        return (not _failure(data) and isinstance(steps, dict) and _has_materials(steps)
                and ("female" not in steps or _has_mesh(steps, folder.name)))
    except (OSError, ValueError):
        return False  # missing or interrupted report


def _has_mesh(steps, name):
    return (isinstance(steps.get("female"), dict)
            and steps["female"].get("mesh") == f"/Game/Mishi/{name}/Female/female.female")


def _has_materials(steps):
    for key, field in (("textures", "characters"), ("materials", "instances")):
        step = steps.get(key)
        if not isinstance(step, dict) or type(step.get(field)) is not int or step[field] < 1:
            return False
    return True


def check_caches(root, pending):
    cache = Path(os.environ.get("ROE_HQ_CACHE", r"E:\game_export\RiseOfEros\_meta\_hq_materials"))
    ids = {_read(root / "Import" / name / "slice.json")["female"]["character"] for name in pending}
    missing = []
    for cid in sorted(ids):
        path = cache / (cid + ".json")
        if not path.is_file() or not _read(path).get("materials"):
            missing.append(cid)
    if missing:
        raise ValueError(f"材质缓存缺失或为空 {', '.join(missing)}，请检查 ROE_HQ_CACHE ({cache})")


def _outfit(folder, wid, cid):
    data = _read(folder / "slice.json")
    if data.get("kind") in ("showcase", "stage", "eros"):
        return False
    if data.get("kind") != "wardrobe":
        raise ValueError("缺少 wardrobe 类型标记")
    who = data.get("female") or {}
    if (data.get("outfit") != wid or who.get("character") != cid
            or who.get("root") not in ("pc_" + wid, "pc_" + wid + "_hd")):
        raise ValueError("目录、服装和角色编号不一致")
    if not who.get("ok") or who.get("fbx") != "female.fbx" or not _nonempty(folder / "female.fbx"):
        raise ValueError("female.fbx 缺失、为空或导出失败")
    if (data.get("parts") != [] or data.get("phases") or data.get("audio") or (data.get("male") or {}).get("ok")
            or any((folder / file).exists() for file in ("female_anim.json", "anims", "male.fbx"))
            or _read(folder / "room_instances.json").get("placements") != []):
        raise ValueError("衣柜切片应仅含单人服装模型")
    _read(folder / "materials.json")
    return True


def select(root: Path, letter: str, force=False) -> tuple[list[str], list[str]]:
    """Return pending and completed slice names. Check all inputs before any import."""
    pending, done, errors = [], [], []
    pattern = re.compile(r"wardrobe_((" + re.escape(letter) + r"(?:\d+|_[a-z0-9]+))(?:_[a-z0-9]+)*)")
    for folder in sorted((root / "Import").glob("wardrobe_*")):
        match = pattern.fullmatch(folder.name)
        if not match or not folder.is_dir() or {"nk", "nude", "naked", "fm", "full", "bs"} & set(match[1].split("_")):
            continue
        try:
            if _outfit(folder, *match.groups()):
                target = done if not force and _complete(root, folder) else pending
                target.append(folder.name)
        except (OSError, ValueError, AttributeError, TypeError) as exc:
            errors.append(f"{folder.name} — {exc}")
    if errors:
        raise ValueError("\n".join(errors))
    return pending, done


def verify(root: Path, name: str, report: dict) -> None:
    """Check this run, including steps that can reuse cached assets."""
    problem = _failure(report)
    if problem:
        raise ValueError(f"{name} — {problem}")
    steps = report.get("steps")
    if not isinstance(steps, dict) or any(not isinstance(steps.get(k), dict) for k in ("female", "textures", "materials")):
        raise ValueError(f"{name} 导入报告缺少网格、贴图或材质步骤")
    if not _has_mesh(steps, name) or not _nonempty(root / "Content/Mishi" / name / "Female/female.uasset"):
        raise ValueError(f"{name} 未生成预期网格")
    if not _has_materials(steps):
        raise ValueError(f"{name} 缺少角色贴图或材质实例")
