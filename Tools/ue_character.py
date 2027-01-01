"""Unreal commandlet half of import_character.py. No level loading or remote editor session."""
import json
import os
from pathlib import Path
import runpy
import sys
import traceback

import unreal

ROOT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
sys.path.insert(0, str(ROOT / "Tools"))
import character_outfits  # noqa: E402


def write_table(letter, rows):
    if not hasattr(unreal, "MishiCharacterRow"):
        raise RuntimeError(r"请先编译项目模块 powershell -File Tools\ue.ps1 build")
    struct = unreal.MishiCharacterRow.static_struct()
    folder, name = "/Game/Mishi/Characters", "DT_" + letter
    package = folder + "/" + name
    assets = unreal.EditorAssetLibrary
    tables = unreal.DataTableFunctionLibrary
    expected = {row["Name"]: row for row in rows}

    def read():
        data = tables.export_data_table_to_json_string(table)
        return {row["Name"]: row for row in json.loads(data)}

    if assets.does_asset_exist(package):
        table = assets.load_asset(package)
        if not isinstance(table, unreal.DataTable) or table.get_row_struct() != struct:
            raise ValueError(f"{package} 已被其他类型的资产占用")
        previous = read()
        if previous == expected:
            return "无变化"
        lost = previous.keys() - expected.keys()
        if lost:
            raise ValueError(f"来源缺少原有条目，保留原表 {sorted(lost)}")
        status = "已更新"
    else:
        factory = unreal.DataTableFactory()
        factory.set_editor_property("struct", struct)
        table = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.DataTable, factory)
        if table is None:
            raise ValueError(f"无法创建 {package}")
        status = "已创建"
    if not tables.fill_data_table_from_json_string(table, json.dumps(rows, ensure_ascii=False), struct):
        raise ValueError(f"无法填充 {package}")
    if read() != expected:
        raise ValueError(f"{package} 写入后字段不一致")
    if not assets.save_loaded_asset(table, only_if_is_dirty=False):
        raise ValueError(f"无法保存 {package}")
    return status


def import_outfits(job):
    # Recheck source identities in this process before calling the single-slice importer.
    pending, _ = character_outfits.select(ROOT, job["letter"], job["force"])
    if pending != job["outfits"]:
        raise ValueError("着装切片在预检后发生变化，请重新运行")
    script = str(ROOT / "Tools/import_slice.py")
    os.environ.update(MISHI_QUIT="0", MISHI_FORCE="0")
    for name in pending:
        argv = sys.argv
        try:
            sys.argv = [script, name, "textures", "bodies", "materials"]
            if job["force"]:
                sys.argv.append("--force")
            # import_slice catches exceptions. Its in-memory report belongs to this invocation.
            result = runpy.run_path(script)["report"]
            character_outfits.verify(ROOT, name, result)
        finally:
            sys.argv = argv


def main():
    request = Path(os.environ["MISHI_CHARACTER_JOB"])
    result = request.with_name("result.json")
    try:
        job = json.loads(request.read_text(encoding="utf-8"))
        if job["letter"] not in tuple("abcdefghijklm"):
            raise ValueError("无效角色代号")
        if job["outfits"]:
            import_outfits(job)
        status = write_table(job["letter"], job["rows"]) if job["rows"] else ""
        reply = dict(rows=len(job["rows"]), status=status, outfits=job["outfits"])
    except Exception:
        result.write_text(json.dumps(dict(error=traceback.format_exc())), encoding="utf-8")
        raise
    result.write_text(json.dumps(reply), encoding="utf-8")


main()
