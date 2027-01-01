"""Mishi UE5: the wardrobe - every outfit of the heroines the app has, out of the game export's Blender files, and the list of
them in each of their slices (user 12-06: "把互动场景里伊娜丝的其他衣服也加上", "其他角色的都加上").

    python Tools/make_wardrobe.py export [--force] [ids...]    Blender: <game_export>/<Name>/blend/pc_<id>_hd/*.blend -> Import/wardrobe_<id>/female.fbx
    python Tools/make_wardrobe.py --families b c k            list available source outfits, without exporting
    python Tools/make_wardrobe.py export --dry-run --families b c k    check the required material caches
    python Tools/make_wardrobe.py lists --dry-run             preview the lists from the meshes actually imported in UE
After export, Tools/wardrobe_import.ps1 imports the bodies, runs "lists" and rebuilds the affected levels.

A wardrobe slice (kind "wardrobe") is a body alone: no clips (hers move it, UMishiDress), its materials from the game's own
data by the slot names Tools/wardrobe_export.py gives it (the cache: ripper_tpose's hq_material_data.py <id> --all).
"""
import argparse
import json
import os
import re
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IMPORT = os.path.join(ROOT, "Import")
CONTENT = os.path.join(ROOT, "Content", "Mishi")
GAME = r"E:\game_export\RiseOfEros"
BLENDER = r"D:\Program Files\blender-3.6.15-windows-x64\blender.exe"
HEROINES = {"a": "Inase", "b": "Kart", "c": "Misa", "g": "Luf", "j": "Lynn", "k": "Keleira", "m": "Amano"}
NAMES = {"a": "伊娜丝", "b": "卡蒂雅", "c": "深月美咲", "g": "露妃", "j": "琳恩", "k": "克拉拉", "m": "天乃宫妃"}
# a costume's name (the blend's own word for it); a numbered suit's is its game name where known (SUITS), its id otherwise
COSTUMES = {"marry": "婚纱", "bride": "新娘", "sleepwear": "睡衣", "swim": "泳装", "teacher": "教师",
            "rabbitgirl": "兔女郎", "secretary": "秘书", "sweater": "毛衣", "yoga": "瑜伽服", "newyear": "新年",
            "coffeegirl": "咖啡店", "defeatgod": "弑神", "idol": "偶像", "prouniform": "制服", "racequeen": "赛车女郎",
            "stewardess": "空姐", "doctor": "医生", "maid": "女仆",
            "2025_rabbitgirl": "兔女郎（2025）", "2025_newyear": "新年（2025）",
            "catwoman": "猫女", "jeans": "牛仔裤", "police": "警服", "wulin": "武林",
            "bohemia": "波西米亚", "prisoner": "囚服", "student": "学生服",
            "2025xmas": "圣诞装（2025）", "combat": "战斗装", "weddingdress": "婚纱"}
# the game's BattleSuitName (its LOCALIZATION_DATASET; suit_<Name>_N is model <letter>0N)
SUITS = {"a01": "逐理者", "a02": "圣誓者", "a03": "时御者", "a04": "智谕者", "a05": "窜影者", "a06": "审音者", "a07": "夺心者",
         "a08": "嫉妒女神", "a09": "福音者", "a10": "探秘者", "a11": "噬界者", "a12": "狱恋者", "a_swimsuit01": "洁律者",
         "b01": "幽夜女爵", "b02": "白蔷礼装", "b03": "迅梦飞影", "b04": "荆棘之夜", "b05": "白浪浮花", "b06": "纯白恋曲",
         "b07": "圣弑神使", "b08": "蜃影女神", "b09": "胡牌女神", "b10": "摸金丽影", "b11": "虚幻叛客", "b12": "怪盗女仆",
         "b13": "千面杀神", "b14": "倩丽仙影", "b_halloween01": "鲜血女爵",
         "c01": "祈月", "c02": "胧月", "c03": "新月", "c04": "墨月", "c05": "极月", "c06": "净月", "c07": "御月",
         "c08": "圣盾骑士", "c09": "鸣月", "c10": "初雪无垢", "c_swimsuit01": "荷月",
         "g01": "白玉仪装", "g02": "黑曜战衣", "g03": "墨染金香", "g04": "彪艳旗装", "g05": "丰收圣女", "g06": "雪风君临",
         "g07": "浓情赠礼", "g08": "皎绫丽装", "g09": "爱之女神", "g10": "大魔法师", "g11": "私房天使", "g12": "白耀圣铠",
         "g13": "血月战鬼",
         "j01": "仙姿俪影", "j02": "夜之女王", "j03": "怒涛海贼", "j04": "灵恩满溢", "j05": "瑶华盛放", "j06": "高雅绽放",
         "j07": "彼岸毒花", "j08": "赤血霸王", "j09": "御血暗姬", "j10": "深渊攫取",
         "k01": "灵秀芳眸", "k02": "纯洁盛开", "k03": "堕罪邪眼", "k04": "赎罪之瞳", "k05": "灵诞灿星",
         "k06": "苍白侠影", "k07": "骨血朱纹",
         "m01": "晓世之愈", "m02": "寂静之冕", "m03": "净世羽裳"}
# her nude body: Inase's is her eros slices' (Unity's), the others' the game export's nude of their first suit
NUDE = {"a": "/Game/Mishi/eros04_10/Female/female_battle.female_battle"}


def wardrobe(families=None):
    """[(id, letter, blend path)] in the order the panel shows them: the numbered suits, then the costumes."""
    out = []
    for letter, name in HEROINES.items():
        if families and letter not in families:
            continue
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


def export(force, only, families=None, dry_run=False):
    cache_dir = os.environ.get("ROE_HQ_CACHE", os.path.join(GAME, "_meta", "_hq_materials"))
    missing = set()
    failed = []
    available = wardrobe(families)
    unknown = set(only) - {wid for wid, _, _ in available}
    if unknown:
        raise SystemExit("No source outfit for: " + ", ".join(sorted(unknown)))
    for wid, letter, blend in available:
        if only and wid not in only:
            continue
        d = os.path.join(IMPORT, "wardrobe_" + wid)
        fbx = os.path.join(d, "female.fbx")
        cid = re.match(r"^([a-z]\d+|[a-z]_[a-z]+\d*)", wid).group(1) if not wid.endswith("_nude") else letter + "01"
        cache = os.path.join(cache_dir, cid + ".json")
        # wardrobe_export.py can only resolve the slots (including costume overrides) with this cache.
        if not os.path.isfile(cache):
            missing.add(cid)
            continue
        with open(cache, encoding="utf-8") as f:
            if not json.load(f).get("materials"):
                missing.add(cid)
                continue
        if dry_run:
            print("have" if os.path.isfile(fbx) and not force else "ready", wid, label(wid))
            continue
        os.makedirs(d, exist_ok=True)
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
        r = subprocess.run([BLENDER, "-b", blend, "--python", os.path.join(ROOT, "Tools", "wardrobe_export.py"), "--", d, letter, cache],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        lines = [l for l in r.stdout.splitlines() if l.startswith("WARDROBE") or "rror" in l]
        ok = r.returncode == 0 and os.path.isfile(fbx) and any(l.startswith("WARDROBE root") for l in lines)
        if not ok:
            failed.append(wid)
        print(wid, "ok" if ok else "FAILED", "|", " | ".join(lines)[-300:], flush=True)
    if missing:
        print("Missing material caches (%d) under %s:" % (len(missing), cache_dir), *sorted(missing))
    if not dry_run and (missing or failed):
        raise SystemExit("Incomplete wardrobe export. Missing caches: %d. Failed outfits: %s" % (len(missing), failed))


def mesh_exists(mesh):
    package = mesh[len("/Game/Mishi/"):].split(".")[0]
    return os.path.isfile(os.path.join(CONTENT, package + ".uasset"))


def imported(families):
    """The panel references UE packages. An FBX on disk alone does not mean its import succeeded."""
    have = {letter: [] for letter in families}
    for entry in os.listdir(CONTENT):
        m = re.fullmatch(r"wardrobe_(([a-z])[\d_][a-z0-9_]*)", entry)
        if m and m[2] in have:
            mesh = "/Game/Mishi/%s/Female/female.female" % entry
            if mesh_exists(mesh):
                have[m[2]].append((m[1], mesh))
    for entries in have.values():
        # Keep the same order as wardrobe(), including the positions used in existing shot lists.
        entries.sort(key=lambda item: (not re.fullmatch(r"[a-z]\d+(_outfit\d+)?", item[0]), item[0]))
    return have


def needs_rebuild(path, source, changed):
    if not os.path.isfile(path):
        return False
    if changed:
        return True
    if os.path.getmtime(source) <= os.path.getmtime(path):
        return False
    # Earlier "lists" rewrote 41 files without changing them. Uncooked maps store the complete SliceJson
    # as an FString. An exact match avoids rebuilding them; an unknown format just takes the safe path.
    with open(source, encoding="utf-8") as f:
        text = f.read()
    with open(path, "rb") as f:
        data = f.read()
    return text.encode("utf-16le") not in data and text.encode("utf-8") not in data


def lists(families=None, dry_run=False, levels=False):
    """Return the existing levels that need rebuilding. --levels prints only their names for wardrobe_import.ps1."""
    have = imported(families or HEROINES)
    rebuild = []
    for sl in sorted(os.listdir(IMPORT)):
        p = os.path.join(IMPORT, sl, "slice.json")
        if sl.startswith(("wardrobe_", "stage_", "_")) or not os.path.isfile(p):
            continue
        if sl in ("a06_s01", "a08_s01", "a13_s01"):  # owned by inase_outfits.py, even on a fresh export
            continue
        with open(p, encoding="utf-8") as f:
            s = json.load(f)
        root = (s.get("female") or {}).get("root") or ""
        own = (s.get("female") or {}).get("character") or s.get("outfit") or ""
        m = re.match(r"^(?:pc_)?([a-z])\d", root) or re.match(r"^([a-z])\d", own)
        if not m or m.group(1) not in have:
            continue
        letter = m.group(1)
        old = s.get("outfits") or []
        if any(o.get("mesh") and o["mesh"] != NUDE.get(letter)
               and not o["mesh"].startswith("/Game/Mishi/wardrobe_" + letter) for o in old):
            continue  # custom list with bodies from other scenes
        nude_own = "_nk" in root
        out = [{"label": "无" if nude_own else label(own), "mesh": "", "nude": nude_own}]
        for wid, mesh in have[letter]:
            # (the suit she wears already - but a room's body is her nude one: its suit is one to put on)
            if (wid == own and not nude_own) or (nude_own and wid.endswith("_nude")):
                continue
            out.append({"label": label(wid), "mesh": mesh, "nude": wid.endswith("_nude")})
        if not nude_own and letter in NUDE and mesh_exists(NUDE[letter]):
            out.append({"label": "无", "mesh": NUDE[letter], "nude": True})
        # (the nude one last)
        out = [o for o in out if not o["nude"] or o["mesh"] == ""] + [o for o in out if o["nude"] and o["mesh"]]
        if not old and len(out) == 1:
            if dry_run and not levels:
                print(sl, "no alternate meshes imported")
            continue
        changed = out != old
        if changed and not dry_run:
            s["outfits"] = out
            with open(p, "w", encoding="utf-8") as f:
                json.dump(s, f, ensure_ascii=False, indent=1)
        # The map embeds the JSON. Include previously updated lists on a retry after a failed level import.
        path = os.path.join(CONTENT, "Maps", sl + ".umap")
        if needs_rebuild(path, p, changed):
            rebuild.append(sl)
        if not levels:
            print(sl, "update" if changed else "unchanged", len(out), [o["label"] for o in out])
    if levels:
        for sl in rebuild:
            print(sl)
    elif dry_run:
        print("Levels to rebuild:", len(rebuild), *rebuild)
    return rebuild


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", nargs="?", choices=("inventory", "export", "lists"), default="inventory")
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--families", nargs="+", choices=HEROINES)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="preview without running Blender or writing slice files")
    parser.add_argument("--levels", action="store_true", help="lists: print only the levels needing a rebuild")
    args = parser.parse_intermixed_args()
    if args.action == "lists":
        if args.ids:
            parser.error("lists takes --families, not outfit ids")
        lists(args.families, args.dry_run, args.levels)
    elif args.action == "export":
        export(args.force, args.ids, args.families, args.dry_run)
    else:
        for wid, letter, blend in wardrobe(args.families):
            if not args.ids or wid in args.ids:
                print(wid, label(wid))


if __name__ == "__main__":
    main()
