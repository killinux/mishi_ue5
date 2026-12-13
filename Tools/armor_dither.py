"""Sets the armour master's Dither on every armour instance already imported, from the game's own material data (user 12-12:
"智谕者的衣服太黑了"): its alpha-blended layers (_Surface 1 - fishnets, stockings, lace, veils, lenses) see-through by a dither
of their alpha, the rest as they were - on the armour master and on the masked one (the wardrobe's outfits: their blends keep the
game's see-through cloth as "hashed").  New imports set it themselves (mishi_materials.game_surface); this is for the instances
made before - every slice's and every wardrobe outfit's, anywhere in /Game/Mishi.

    python Tools/ue_remote.py Tools/armor_dither.py
"""
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else r"E:\code\othercode\mishi_ue5\Tools"
sys.path.insert(0, HERE)
import mishi_materials  # noqa: E402

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
on, off, unknown = [], 0, []
for asset in eal.list_assets("/Game/Mishi", recursive=True, include_folder=False):
    if "/MI_" not in asset:
        continue
    mi = unreal.load_asset(asset)
    if not isinstance(mi, unreal.MaterialInstanceConstant):
        continue
    parent = mi.get_editor_property("parent")
    if parent is None or parent.get_name() not in ("M_Mishi_Armor", "M_Mishi_Masked"):
        continue
    key = mi.get_name()[3:]
    s = mishi_materials.game_surface(key)
    # (a wardrobe outfit's instance: MI_<material>_<outfit> - its material by the name with the last parts taken off)
    parts = key.split("_")
    while s is None and len(parts) > 2:
        parts = parts[:-1]
        s = mishi_materials.game_surface("_".join(parts))
    if s is None:
        if parent.get_name() == "M_Mishi_Armor":
            unknown.append(key)
        continue                                   # (a room's: not the game's character data)
    want = 1.0 if s > 0.5 else 0.0
    mel.set_material_instance_scalar_parameter_value(mi, "Dither", want)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    if want:
        on.append(key)
    else:
        off += 1
unreal.log("[MISHI] armor_dither: %d see-through (%s), %d solid, %d armour instances not in the game's data (%s)" % (
    len(on), ", ".join(sorted(on)), off, len(unknown), ", ".join(sorted(unknown)[:20])))
