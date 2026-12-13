"""Mishi UE5: Inase's outfits in her battle showcases (user 12-06: "加个隐藏衣服的功能", "能选衣服，换衣服的功能，可以先用inase做实验").

    python Tools/inase_outfits.py          (after Tools/make_showcase.py has written the slices; then import_slice.py <slice> level)

Every outfit is a whole body of hers already imported for another slice (the same skeleton, Bip001 names): the battle suits
of a06_s01 / a08_s01 / a13_s01 and the nude body of her eros slices (pc_a01_nk).  The slice's own comes first, with no mesh.
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUTFITS = [
    ("a06_s01", "审音者", "/Game/Mishi/a06_s01/Female/female.female", False),
    ("a08_s01", "嫉妒女神", "/Game/Mishi/a08_s01/Female/female.female", False),
    # (12-12: 圣狩者, the 12-11 update's suit - its own showcase a13_s01)
    ("a13_s01", "圣狩者", "/Game/Mishi/a13_s01/Female/female.female", False),
    ("eros04_10", "无", "/Game/Mishi/eros04_10/Female/female_battle.female_battle", True),
]


def main():
    for own in ("a06_s01", "a08_s01", "a13_s01"):
        path = os.path.join(ROOT, "Import", own, "slice.json")
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        mine = [o for o in OUTFITS if o[0] == own]
        rest = [o for o in OUTFITS if o[0] != own]
        s["outfits"] = [{"label": label, "mesh": "" if sl == own else mesh, "nude": nude} for sl, label, mesh, nude in mine + rest]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=1)
        print(own, [o["label"] for o in s["outfits"]])


if __name__ == "__main__":
    main()
