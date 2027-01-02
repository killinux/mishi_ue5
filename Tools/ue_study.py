"""Unreal Editor entry point for import_study.py."""
import json
import os
from pathlib import Path
import runpy
import sys

import unreal

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
names = os.environ["MISHI_VISITS"].split(",")
script = str(root / "Tools/import_slice.py")
for name in names:
    if not name.startswith("study_") or not name.isidentifier():
        raise ValueError(name)
    old = sys.argv
    try:
        sys.argv = [script, name, "bodies", "materials", "level"]
        result = runpy.run_path(script)["report"]
    finally:
        sys.argv = old
    if result.get("error") or result["warnings"]:
        raise RuntimeError(result.get("error") or str(result["warnings"]))
    level = result["steps"]["level"]
    if not level["placed"] or not level["couple"] or not unreal.EditorAssetLibrary.does_asset_exist(level["map"]):
        raise RuntimeError("Incomplete study map " + name)
Path(os.environ["MISHI_VISIT_RESULT"]).write_text(json.dumps(names))
