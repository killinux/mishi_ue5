"""Mishi UE5: the wardrobe - every outfit of the heroines the app has, out of the game export's Blender files, and the list of
them in each of their slices (user 12-06: "把互动场景里伊娜丝的其他衣服也加上", "其他角色的都加上").

    python Tools/make_wardrobe.py export [--force] [ids...]    Blender: <game_export>/<Name>/blend/pc_<id>_hd/*.blend -> Import/wardrobe_<id>/female.fbx
    python Tools/make_wardrobe.py lists                       every slice of a heroine gets "outfits": its own first, the wardrobe, nude
then import each wardrobe slice (steps textures bodies materials: Tools/wardrobe_import.ps1) and each slice's level.

A wardrobe slice (kind "wardrobe") is a body alone: no clips (hers move it, UMishiDress), its materials from the game's own
data by the slot names Tools/wardrobe_export.py gives it (the cache: ripper_tpose's hq_material_data.py <id> --all).
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IMPORT = os.path.join(ROOT, "Import")
GAME = r"E:\game_export\RiseOfEros"
BLENDER = r"D:\Program Files\blender-3.6.15-windows-x64\blender.exe"
HEROINES = {"a": "Inase", "g": "Luf", "j": "Lynn", "m": "Amano"}
NAMES = {"a": "伊娜丝", "g": "露妃", "j": "琳恩", "m": "天乃宫妃"}
# a costume's name (the blend's own word for it); a numbered suit's is its game name where known (SUITS), its id otherwise
COSTUMES = {"marry": "婚纱", "bride": "新娘", "sleepwear": "睡衣", "swim": "泳装", "teacher": "教师",
            "rabbitgirl": "兔女郎", "secretary": "秘书", "sweater": "毛衣", "yoga": "瑜伽服", "newyear": "新年",
            "coffeegirl": "咖啡店", "defeatgod": "弑神", "idol": "偶像", "prouniform": "制服", "racequeen": "赛车女郎",
            "stewardess": "空姐", "doctor": "医生", "maid": "女仆",
            "2025_rabbitgirl": "兔女郎（2025）", "2025_newyear": "新年（2025）"}
# the game's BattleSuitName (its LOCALIZATION_DATASET; suit_<Name>_N is model <letter>0N)
SUITS = {"a01": "逐理者", "a02": "圣誓者", "a03": "时御者", "a04": "智谕者", "a05": "窜影者", "a06": "审音者", "a07": "夺心者",
         "a08": "嫉妒女神", "a09": "福音者", "a10": "探秘者", "a11": "噬界者", "a12": "狱恋者", "a_swimsuit01": "洁律者",
         "g01": "白玉仪装", "g02": "黑曜战衣", "g03": "墨染金香", "g04": "彪艳旗装", "g05": "丰收圣女", "g06": "雪风君临",
         "g07": "浓情赠礼", "g08": "皎绫丽装", "g09": "爱之女神", "g10": "大魔法师", "g11": "私房天使", "g12": "白耀圣铠",
         "g13": "血月战鬼",
         "j01": "仙姿俪影", "j02": "夜之女王", "j03": "怒涛海贼", "j04": "灵恩满溢", "j05": "瑶华盛放", "j06": "高雅绽放",
         "j07": "彼岸毒花", "j08": "赤血霸王", "j09": "御血暗姬", "j10": "深渊攫取",
         "m01": "晓世之愈", "m02": "寂静之冕", "m03": "净世羽裳"}
# her nude body: Inase's is her eros slices' (Unity's), the others' the game export's nude of their first suit
NUDE = {"a": "/Game/Mishi/eros04_10/Female/female_battle.female_battle"}


def wardrobe():
    """[(id, letter, blend path)] in the order the panel shows them: the numbered suits, then the costumes."""
    out = []
    for letter, name in HEROINES.items():
        base = os.path.join(GAME, name, "blend")
        dirs = sorted(os.listdir(base))
        suits = [d for d in dirs if re.match(r"^pc_%s\d+(_outfit\d+)?_hd$" % letter, d)]
        costumes = [d for d in dirs if re.match(r"^pc_%s(\d+|_)[a-z0-9_]*$" % letter, d) and d not in suits
                    and not re.search(r"_(full|nude|bs|pmd)$|_fm($|_)|_nk($|_)|_hd_", d)]
        for d in suits + costumes:
            blend = os.path.join(base, d, d + ".blend")
            if os.path.isfile(blend):
                out.append((re.sub(r"^pc_|_hd$", "", d), letter, blend))
        if letter not in NUDE:
            nude = os.path.join(base, "pc_%s01_hd_nude" % letter, "pc_%s01_hd_nude.blend" % letter)
            if os.path.isfile(nude):
                out.append(("%s_nude" % letter, letter, nude))
    return out


def label(wid):
    m = re.match(r"^([a-z])(\d+)?_?(.*)$", wid)
    num, rest = m.group(2), m.group(3)
    if rest == "nude":
        return "无"
    if rest.startswith("outfit"):
        return "%s（变体）" % SUITS.get(wid.split("_")[0], wid.split("_")[0])
    if wid in SUITS:
        return SUITS[wid]
    if rest:
        return COSTUMES.get(rest, rest)
    return wid


def export(force, only):
    for wid, letter, blend in wardrobe():
        if only and wid not in only:
            continue
        d = os.path.join(IMPORT, "wardrobe_" + wid)
        fbx = os.path.join(d, "female.fbx")
        os.makedirs(d, exist_ok=True)
        cid = re.match(r"^([a-z]\d+|[a-z]_[a-z]+\d*)", wid).group(1) if not wid.endswith("_nude") else letter + "01"
        with open(os.path.join(d, "slice.json"), "w", encoding="utf-8") as f:
            json.dump({"kind": "wardrobe", "title": "%s · %s（%s）" % (NAMES[letter], label(wid), wid), "posture": "", "outfit": wid,
                       "female": {"fbx": "female.fbx", "root": os.path.splitext(os.path.basename(blend))[0], "character": cid, "ok": True},
                       "male": {"ok": False}, "parts": [], "phases": [], "audio": []}, f, ensure_ascii=False, indent=1)
        with open(os.path.join(d, "room_instances.json"), "w") as f:
            json.dump({"placements": []}, f)
        if not os.path.isfile(os.path.join(d, "materials.json")):
            with open(os.path.join(d, "materials.json"), "w") as f:
                json.dump({}, f)
        if os.path.isfile(fbx) and not force:
            print("have", wid)
            continue
        cache = os.path.join(GAME, "_meta", "_hq_materials", cid + ".json")
        r = subprocess.run([BLENDER, "-b", blend, "--python", os.path.join(ROOT, "Tools", "wardrobe_export.py"), "--", d, letter, cache],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        lines = [l for l in r.stdout.splitlines() if l.startswith("WARDROBE") or "rror" in l]
        print(wid, "ok" if os.path.isfile(fbx) else "FAILED", "|", " | ".join(lines)[-300:], flush=True)


def lists():
    """Each slice of a heroine: its own body first, the wardrobe (but the suit it wears already), nude last."""
    have = {wid: letter for wid, letter, _ in wardrobe() if os.path.isfile(os.path.join(IMPORT, "wardrobe_" + wid, "female.fbx"))}
    for sl in sorted(os.listdir(IMPORT)):
        p = os.path.join(IMPORT, sl, "slice.json")
        if sl.startswith(("wardrobe_", "stage_", "_")) or not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as f:
            s = json.load(f)
        root = (s.get("female") or {}).get("root") or ""
        own = (s.get("female") or {}).get("character") or s.get("outfit") or ""
        m = re.match(r"^(?:pc_)?([a-z])\d", root) or re.match(r"^([a-z])\d", own)
        if not m or m.group(1) not in HEROINES:
            continue
        letter = m.group(1)
        nude_own = "_nk" in root
        out = [{"label": "无" if nude_own else label(own), "mesh": "", "nude": nude_own}]
        for wid, l in have.items():
            # (the suit she wears already - but a room's body is her nude one: its suit is one to put on)
            if l != letter or (wid == own and not nude_own) or (nude_own and wid.endswith("_nude")):
                continue
            out.append({"label": label(wid), "mesh": "/Game/Mishi/wardrobe_%s/Female/female.female" % wid, "nude": wid.endswith("_nude")})
        if not nude_own and letter in NUDE:
            out.append({"label": "无", "mesh": NUDE[letter], "nude": True})
        # (the nude one last)
        out = [o for o in out if not o["nude"] or o["mesh"] == ""] + [o for o in out if o["nude"] and o["mesh"]]
        s["outfits"] = out
        with open(p, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=1)
        print(sl, len(out), [o["label"] for o in out])


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "export":
        export("--force" in args, [a for a in args[1:] if not a.startswith("--")])
    elif args and args[0] == "lists":
        lists()
    else:
        for w in wardrobe():
            print(w[0], label(w[0]))
