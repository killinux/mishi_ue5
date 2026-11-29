"""The menu's level (runs inside the editor: python Tools/ue_remote.py Tools/import_menu.py).

Reads Import/_menu/menu.json and its pictures (Tools/make_menu.py), brings the pictures in as UI textures
(/Game/Mishi/Menu/Textures/T_menu_*) and makes /Game/Mishi/Maps/Menu: one AMishiMenuInfo with the list and the pictures,
the level's game mode AMishiMenuGameMode.  The packaged game opens on it (Config/DefaultEngine.ini GameDefaultMap).
"""
import json
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import mishi_look  # noqa: E402

ROOT = os.path.dirname(HERE)
MENU = os.path.join(ROOT, "Import", "_menu")
FOLDER = "/Game/Mishi/Menu/Textures"
MAP = "/Game/Mishi/Maps/Menu"
eal = unreal.EditorAssetLibrary


def log(msg):
    unreal.log("[MISHI] " + msg)


def textures(names):
    tasks = []
    for n in names:
        t = unreal.AssetImportTask()
        t.filename = os.path.join(MENU, "images", n + ".png")
        t.destination_path = FOLDER
        t.destination_name = "T_menu_" + n
        t.replace_existing = True
        t.automated = True
        t.save = True
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    out = []
    for n in names:
        tex = unreal.load_asset("%s/T_menu_%s" % (FOLDER, n))
        if tex is None:
            unreal.log_warning("[MISHI] menu picture %s did not import" % n)
            out.append(None)
            continue
        # a picture for the panel: no block compression, no mip chain, always whole
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property("never_stream", True)
        eal.save_loaded_asset(tex)
        out.append(tex)
    return out


def main():
    with open(os.path.join(MENU, "menu.json"), encoding="utf-8") as f:
        text = f.read()
    menu = json.loads(text)
    pictures = textures(menu.get("images", []))
    les, eas = mishi_look.open_level(MAP)
    info = mishi_look.spawn(eas, unreal.MishiMenuInfo, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0), "MenuInfo", "Mishi/Menu")
    info.set_editor_property("menu_json", text)
    info.set_editor_property("images", [p for p in pictures])
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", unreal.MishiMenuGameMode)
    les.save_current_level()
    log("menu %s: %d characters, %d pictures" % (MAP, len(menu.get("characters", [])), len([p for p in pictures if p])))


main()
