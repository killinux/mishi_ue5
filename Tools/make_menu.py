"""The menu's list and pictures (user 11-29: "把这个游戏做成exe吧，做个类似ROE的选人的页面，选了人之后可以去密室，也可以展示战斗场面").

    python Tools/make_menu.py [--reshoot | --reuse-stills-only]  -> Import/_menu/menu.json + Import/_menu/images/*.png

--reuse-stills-only uses existing menu pictures or local stills and never starts Unreal. New study rooms use their
own menu_room.png and menu_face.png. Missing required pictures stop the update before any menu files are replaced.

Every imported slice (Import/<slice>/slice.json with its level Content/Mishi/Maps/<slice>.umap) is an entry of its character:
a showcase slice one of her battles, an eros or study slice one of her rooms.  The pictures are stills of our own scenes (Tools/ue.ps1
stills, offscreen; shot once, kept in out/stills/<slice>_menu - --reshoot takes them again): a showcase in her showcase pose,
full length, and her face (the character's card: her first battle's); a room as its camera opens on it.  Tools/import_menu.py
brings them into the menu's level; Tools/package.ps1 runs both and builds the exe.
"""
import argparse
import json
import os
import re
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "Import", "_menu")
TITLE = "蜜室"                                      # "mi shi"
# the game's own names of its characters (its table CharacterName), by the letter of their models
NAMES = {"a": "伊娜丝", "b": "卡蒂雅", "c": "深月美咲", "d": "艾琳", "e": "蜜莉安",
         "f": "奥莉拉娜", "g": "露妃", "h": "芬妮克丝", "i": "瑟菈", "j": "琳恩",
         "k": "克拉拉", "l": "Sweetie Fox", "m": "天乃宫妃",
         "fiona": "菲欧娜",                              # (12-05) Vindictus: Defying Fate's Fiona - not a ROE letter
         "tifa": "蒂法"}                               # (12-19) FINAL FANTASY VII REMAKE's Tifa
# her face from in front of the head bone: ROE's Biped heads look down -Y; other games' skeletons another way
FACE_FROM = {"fiona": [0.15, 1, -0.1], "tifa": [0.15, 1, -0.1]}
ORDER = "agjmbcdefhikl"
ROOMS = {"10": "书房"}                                # room 10 is the round study ("shu fang")
# The suit each eros posture is the intimate scene of - the game's ItemName suit_<name>_posture_<N>_name = "<suit> 亲密3"
# (memory roe-names-letters-water).  A character's page is by suit (user 12-13: "菜单的结构也调整下" -> "按服装分组"): one card
# a suit, with its battle showcase and its room when there are; the battles' labels are their suits' names already.
POSTURE_SUITS = {"a": {1: "智谕者", 2: "逐理者", 3: "福音者", 4: "圣誓者", 5: "洁律者", 6: "时御者", 7: "窜影者", 8: "审音者",
                       11: "圣狩者", 15: "噬界者", 19: "夺心者", 20: "嫉妒女神", 21: "探秘者", 28: "狱恋者"},
                 # (12-20, the same table for the others: _work/scratch/posture_names.py over the game's texts)
                 "g": {1: "爱之女神", 2: "白玉仪装", 3: "墨染金香", 4: "雪风君临", 5: "浓情赠礼", 6: "黑曜战衣", 7: "私房天使",
                       11: "白耀圣铠", 18: "彪艳旗装", 19: "血月战鬼", 22: "大魔法师", 24: "皎绫丽装"},
                 "j": {1: "仙姿俪影", 2: "深渊攫取", 3: "灵恩满溢", 4: "高雅绽放", 6: "彼岸毒花", 11: "瑶华盛放", 18: "御血暗姬",
                       20: "夜之女王", 21: "怒涛海贼", 23: "赤血霸王"},
                 "m": {1: "圣槌祈铃", 5: "寂静之冕", 8: "晓世之愈", 20: "净世羽裳"},
                 # (12-20, user "把卡蒂雅的摸金丽影的战斗和蜜室也加入进来": suit_Kart_10 = 摸金丽影, its room posture 19;
                 # 12-27, user "卡蒂雅 的所有密室都做了，然后做 深月美咲 和 克拉拉 的": the rest of hers, Misa's and Keleira's -
                 # _work/scratch/rooms_left.py over the game's texts)
                 "b": {1: "鲜血女爵", 2: "幽夜女爵", 3: "荆棘之夜", 4: "白蔷礼装", 5: "白浪浮花", 6: "迅梦飞影", 7: "纯白恋曲",
                       8: "圣弑神使", 9: "蜃影女神", 10: "胡牌女神", 11: "虚幻叛客", 12: "怪盗女仆", 19: "摸金丽影", 21: "千面杀神",
                       25: "倩丽仙影"},
                 "c": {1: "荷月", 2: "祈月", 3: "墨月", 4: "胧月", 5: "御月", 6: "新月", 7: "极月", 11: "鸣月", 18: "净月",
                       20: "初雪无垢", 26: "圣盾骑士"},
                 "d": {1: "巫之秘", 2: "蝶之幻", 3: "夏之诱", 4: "光之耀", 5: "霜之华", 6: "兔之舞", 8: "深海歌姬",
                       9: "自摸天后", 10: "灵籁祭司", 19: "龙之吟", 22: "天音女神"},
                 "e": {1: "腥红魅狐", 2: "惑心迷魅", 3: "圣夜女王", 4: "丰饶巫祭", 5: "边陲灾星", 6: "玉面天狐",
                       13: "光耀舞姬", 16: "绝命侍奉", 17: "镜华女神", 21: "纯白誓言", 22: "翠浪风华"},
                 "f": {1: "诱情之礼", 2: "贞洁律者", 3: "仲夏幻梦", 4: "恶魔甜心", 5: "幽魅魔使", 6: "永焰朱鸟",
                       7: "黑翼★诺雅", 8: "御灵神探", 9: "傲骨飞将", 14: "洁白俪影", 18: "铁械战兔", 19: "异尸鬼妃", 20: "冰酿精选"},
                 "h": {1: "仙境奇想", 2: "梦魇舞者", 3: "红帽精灵", 4: "烂漫精灵", 5: "风雅御藏", 6: "魅影无形",
                       7: "嬉春", 8: "宠溺女神", 18: "苍穹浩瀚", 25: "魔法♥萝莎"},
                 "i": {2: "混沌罪火", 3: "幻沫泡影", 6: "荆棘圣女", 12: "猛虎啸铁", 19: "不朽幽魂"},
                 "l": {1: "极乐甜心"},
                 "k": {1: "灵诞灿星", 2: "纯洁盛开", 3: "赎罪之瞳", 4: "灵秀芳眸", 7: "苍白侠影", 20: "堕罪邪眼", 22: "骨血朱纹"}}
# a posture whose number is another suit's: by its whole id (Luf's 魔化 suit - suit_Luf_FM_posture_1 = 丰收圣女, BattleSuitName
# suit_Luf_5; not 爱之女神's posture 1)
POSTURE_IDS = {"suit_Luf_FM_posture_1": "丰收圣女", "suit_Miri_FM_posture_1": "魔王撒旦", "suit_Rana_FM_posture_1": "魔王巴尔"}
SHOTS = {
    # her showcase pose from the front, full length; then her face
    "showcase": [{"name": "_show", "phase": 1, "seconds": 3.0, "yaw": 15, "y": 0.5, "zoom": 1.05, "cmd": "r.ExposureOffset 0.3"},
                 {"name": "menu_body", "seconds": 0.3, "hold": 0.5, "yaw": 15, "y": 0.5, "zoom": 1.05},
                 {"name": "menu_face", "seconds": 0.2, "hold": 0.5, "bone": "Bip001-Head", "from": [0.15, -1, 0.1], "distance": 80}],
    # a room as its camera opens on it
    "eros": [{"name": "_wait", "phase": 0, "seconds": 4.0}, {"name": "menu_room", "seconds": 0.3, "hold": 0.5}],
}
# a room whose opening camera looks at his back (the game's own, for some of the others' postures - 12-20): from her front
FRONT = {"yaw": 180, "y": 0.5, "zoom": 0.9}
WIDE = {"yaw": 50, "y": 0.65, "zoom": 1.9}
SIDE = {"yaw": 90, "y": 0.5, "zoom": 0.9}
ROOM_VIEW = {"j_eros23_10": FRONT, "m_eros05_10": FRONT,
             "m_eros08_10": FRONT,                  # (12-27: 8 opens on her back, he holds her up, standing)
             # (12-26, Lynn's other rooms: 4 6 20 open on his back or from above her head, 21 from his eyes up at the ceiling,
             # 18 - her alone - from behind; 2 from the side: from her front he stands before her)
             "j_eros04_10": FRONT, "j_eros06_10": FRONT, "j_eros18_10": FRONT, "j_eros20_10": FRONT, "j_eros21_10": FRONT,
             "j_eros01_10": {"yaw": 90, "y": 0.5, "zoom": 0.9},
             # (12-26, Luf's other rooms.  2 7 18 19 open close up - the game's own rig for them, 2 5 7 the very same numbers: a
             # near view from straight above, zoom 0.1..0.6; 7's shows the blanket and a foot - from further off, where she is
             # seen whole; 3 and 5 open far from above - nearer; 4 opens on his chest over her hair - from the side)
             "g_eros02_10": WIDE, "g_eros07_10": {"yaw": 50, "y": 0.65, "zoom": 3.4}, "g_eros18_10": {"yaw": 50, "y": 0.65, "zoom": 2.3},
             "g_eros19_10": WIDE, "g_eros03_10": {"yaw": 90, "y": 0.5, "zoom": 0.55}, "g_eros05_10": {"yaw": 90, "y": 0.5, "zoom": 0.8},
             "g_eros04_10": {"yaw": 90, "y": 0.5, "zoom": 1.15},          # (0.9 cut his head off at the top, 12-27)
             "g_eros22_10": {"yaw": 90, "y": 0.5, "zoom": 0.9},           # (22 opens on his back: he holds her up, standing)
             # (12-27, Kart's other rooms: 2 8 open on his back, 9 from inside his head, 11 on their legs, 6 over his head -
             # from the side; 7 and 10 open far off - the game's own view, nearer)
             "b_eros02_10": SIDE, "b_eros08_10": SIDE, "b_eros09_10": SIDE, "b_eros11_10": SIDE,
             "b_eros06_10": {"yaw": 90, "y": 0.5, "zoom": 1.5},          # (1.1 cut his head off)
             "b_eros07_10": {"yaw": 0, "y": -1, "zoom": 0.55}, "b_eros10_10": {"yaw": 0, "y": -1, "zoom": 0.6},
             # (Misa's: 1 opens behind the bed's head, 5 on her hair from behind - from the side; 2 and 6 open far off - nearer)
             "c_eros01_10": SIDE, "c_eros05_10": {"yaw": 90, "y": 0.5, "zoom": 0.6},
             "c_eros02_10": {"yaw": 0, "y": -1, "zoom": 0.75}, "c_eros06_10": {"yaw": 0, "y": -1, "zoom": 0.7},     # (0.5 cut heads off)
             # (7 11 20 open from above on his back, she under him or before him - from the side)
             "c_eros07_10": {"yaw": 90, "y": 0.5, "zoom": 0.7}, "c_eros11_10": {"yaw": 90, "y": 0.5, "zoom": 0.7},
             "c_eros20_10": {"yaw": 90, "y": 0.5, "zoom": 0.7},
             # (18, her alone on the cushion: opens at her feet, a foot before her face - from the side; this posture's rig
             # stands far off, the general views show her small)
             "c_eros18_10": {"yaw": 90, "y": 0.55, "zoom": 0.3},
             # (Keleira's: 1 opens above her head, his legs beside - from her front; 3 inside the two of them, 20 from above on
             # his back - from the side; 4 7 22 open far off - nearer)
             "k_eros01_10": FRONT, "k_eros03_10": {"yaw": 90, "y": 0.5, "zoom": 0.5}, "k_eros20_10": {"yaw": 90, "y": 0.5, "zoom": 0.7},
             "k_eros04_10": {"yaw": 90, "y": 0.5, "zoom": 0.8}, "k_eros07_10": {"yaw": 0, "y": -1, "zoom": 0.6},
             # (22 keeps the game's own view: its camera aims above them, and nearer they left the picture.
             #  Misa's 26 opens between their legs - from the side, near: this posture's views stand far off)
             "c_eros26_10": {"yaw": 90, "y": 0.5, "zoom": 0.45},
             # (01-01, Rana's: 1 2 7 20 open on his back, 8 on her back -> side/front; 6 wider front so her head stays in the tall card;
             #  19 is a high bird's-eye view -> upright closer; ffm 1 sits off-centre in the game's view -> 3/4 view centred on both)
             "f_eros01_10": SIDE, "f_eros02_10": SIDE,
             "f_eros06_10": {"yaw": 180, "y": 0.55, "zoom": 1.85},
             "f_eros07_10": FRONT,
             "f_eros08_10": {"yaw": 90, "y": 0.5, "zoom": 0.85},
             "f_eros19_10": {"yaw": 180, "y": -1, "zoom": 0.45},
             "f_eros20_10": {"yaw": 90, "y": 0.5, "zoom": 0.85},
             "ffm_eros01_10": {"yaw": 215, "y": 0.5, "zoom": 1.0},
             # (01-02, Erin's: 1 opens on the back of her head, 4 6 8 22 on his back -> side/front; 3 far -> closer;
             #  19 front 3/4 so both toys and her face sit in the centre)
             "d_eros01_10": SIDE,
             "d_eros03_10": {"yaw": 0, "y": -1, "zoom": 0.6},
             "d_eros04_10": {"yaw": 90, "y": 0.5, "zoom": 0.85},
             "d_eros06_10": FRONT,
             "d_eros08_10": FRONT,
             "d_eros19_10": {"yaw": 180, "y": 0.5, "zoom": 0.85},
             "d_eros22_10": SIDE}


# A character with rooms alone (no battle to take her card's face from - 12-27, Misa and Keleira): her face in one of her
# rooms, the one named here (a posture where nothing covers it); without one her card shows her first room, upright.
FACE_ROOM = {"c": "c_eros07_10",        # (Misa's posture 7: her face from the front, nobody else in the picture)
             "k": "k_eros03_10",        # (Keleira's posture 3: she is above him, her face alone before the ceiling)
             "f": "f_eros19_10",        # (Rana's posture 19: her face from the front, bright and unobstructed)
             "d": "d_eros03_10",        # (Erin's posture 3: her face from the front, alone and unobstructed)
             "e": "study_e01", "h": "study_h09",
             "i": "study_i01", "l": "study_l01", "m": "study_m04"}
# (the check lists' own view of her face, two seconds into the first part - taken later and held, her head had moved out of
# the middle and her eyes were shut)
ROOM_FACE = {"name": "menu_face", "at": 2.0, "seconds": 1.0, "bone": "Bip001-Head", "offset_local": [6, -6, 0], "from": [0.25, -1, 0.5],
             "distance": 52}
# The dressed models have Blender bone axes. Frame a world-space point just above the head joint.
STUDY_FACE = {"name": "menu_face", "phase": 0, "seconds": 1.0, "hold": 0.4, "bone": "Bip001-Head",
              "offset": [0, 0, 8], "zoom": 0.26}
STUDY_ROOM = {"name": "menu_room", "phase": 1, "seconds": 1.86, "hold": 0.5,
              "bone": "Bip001-Head", "offset": [0, 0, -17], "zoom": 0.60}
# where her head is in that still - (x, y) of the picture - and how much of its height the card takes (measured on the two
# stills with a grid over them, 12-27: both heads stand in the middle, a card of four fifths of the height has them larger)
FACE_CROP = {"c": (0.52, 0.52, 0.8), "k": (0.52, 0.48, 0.8), "f": (0.50, 0.52, 0.8), "d": (0.50, 0.52, 0.8)}


def slices(require_map=True):
    out = []
    for name in sorted(os.listdir(os.path.join(ROOT, "Import"))):
        path = os.path.join(ROOT, "Import", name, "slice.json")
        if not os.path.isfile(path) or (require_map and not os.path.isfile(os.path.join(ROOT, "Content", "Mishi", "Maps", name + ".umap"))):
            continue
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        if s.get("kind") in ("stage", "wardrobe"):
            continue                # a stage alone (stage_<id>): the battle scenes switch to it, it is nobody's entry;
                                    # a wardrobe outfit (Tools/make_wardrobe.py) is a body to put on, no scene
        wardrobe = s.get("outfits") or []
        outfits = len(wardrobe)
        kind = "showcase" if s.get("kind") == "showcase" else "eros"
        who = (s.get("female") or {})
        cid = who.get("character") or (re.match(r"pc_([a-z]\d+)", who.get("root") or "") or [None, None])[1]
        if not cid:
            print("%s: no character - left out" % name)
            continue
        # ROE's characters by the letter of their models (a08, g05 ...); one from another game by her own name
        # (an eros slice's posture by the game's own id - suit_Luf_posture_24: the scene names are not the postures' numbers
        # for every character, and the others' slices are named <letter>_eros<NN>_<room>, 12-20)
        posture = re.search(r"_posture_(\d+)$", str(s.get("posture") or ""))
        entry = {"slice": name, "kind": kind, "letter": cid[0] if re.match(r"^[a-m]\d", cid) else cid,
                 "title": s.get("title") or name, "outfits": outfits, "posture": int(posture.group(1)) if posture else None,
                 "posture_id": str(s.get("posture") or ""), "outfit_meshes": [o.get("mesh", "") for o in wardrobe]}
        if s.get("kind") == "study":
            # Keep these in the room list, including non-numeric outfit IDs such as d_halloween01.
            entry.update(study=True, letter=s.get("study_letter") or cid[0],
                         outfit_verified=s.get("outfit_verified", True))
        out.append(entry)
    return out


def label(e):
    if e.get("study"):
        return "书房 · 着装版" + ("" if e.get("outfit_verified", True) else "（服装待核）")
    if e["kind"] == "showcase":
        # "yi na si · ji du nü shen（a08）" -> the outfit's name
        part = e["title"].split("·")[-1]
        return re.sub(r"[（(][^）)]*[）)]\s*$", "", part).strip()
    m = re.search(r"eros(\d+)_(\d+)$", e["slice"])
    if not m:
        return e["slice"]
    room = ROOMS.get(m.group(2), "房间 %d" % int(m.group(2)))
    return "姿势 %d · %s" % (e.get("posture") or int(m.group(1)), room)       # "zi shi N · room"


def menu_item(e):
    """The entry before pictures. Scene numbers and posture IDs can differ, even for the same character."""
    item = {"label": label(e), "map": "/Game/Mishi/Maps/" + e["slice"], "slice": e["slice"]}
    if e["kind"] != "showcase":
        m = re.search(r"eros(\d+)_\d+$", e["slice"])
        number = e.get("posture") or (int(m.group(1)) if m else 0)
        pid = e.get("posture_id") or ""
        item["posture"] = number
        if "_FM_" in pid:
            item["suit"] = POSTURE_IDS.get(pid, "")
        else:
            item["suit"] = POSTURE_SUITS.get(e["letter"], {}).get(number, "")
        if e.get("study") and not item["suit"]:
            raise ValueError("%s: unknown study outfit for %s" % (e["slice"], pid))
    return item


def stills_folder(e):
    return os.path.join(ROOT, "out", "stills", e["slice"] + "_menu")


def shoot(e, reshoot):
    """The slice's menu stills (out/stills/<slice>_menu/*.png), taken when missing."""
    d = stills_folder(e)
    want = ["menu_body", "menu_face"] if e["kind"] == "showcase" else ["menu_room"]
    face_room = e["kind"] != "showcase" and FACE_ROOM.get(e["letter"]) == e["slice"]
    if face_room:
        want.append("menu_face")
    if not reshoot and all(os.path.isfile(os.path.join(d, w + ".png")) for w in want):
        return d
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        shots_list = json.loads(json.dumps(SHOTS[e["kind"]]))
        if e.get("study"):
            shots_list[-1] = dict(STUDY_ROOM)
        if face_room:
            shots_list.append(dict(STUDY_FACE if e.get("study") else ROOM_FACE))
        for sh in shots_list:
            if sh["name"] == "menu_face" and e["letter"] in FACE_FROM:
                sh["from"] = FACE_FROM[e["letter"]]
            if sh["name"] == "menu_room" and e["slice"] in ROOM_VIEW:
                sh.update(ROOM_VIEW[e["slice"]])
        json.dump(shots_list, f)
        shots = f.name
    print("stills of %s ..." % e["slice"], flush=True)
    subprocess.call(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, "ue.ps1"), "stills", "-Slice", e["slice"],
                     "-Tag", "menu", "-Shots", shots, "-ResX", "1920", "-ResY", "1080"], stdout=subprocess.DEVNULL)
    os.remove(shots)
    return d


def crop(path, aspect, size, at=None):
    """The middle of a still at the given width / height, at the given size; at = (x, y, part): the piece around that point of
    the picture instead, part of its height tall (kept inside the picture)."""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if at:
        ch = int(round(h * at[2]))
        cw = min(w, int(round(ch * aspect)))
        x0 = min(max(int(round(at[0] * w - cw / 2)), 0), w - cw)
        y0 = min(max(int(round(at[1] * h - ch / 2)), 0), h - ch)
        return im.crop((x0, y0, x0 + cw, y0 + ch)).resize(size, Image.LANCZOS)
    if w / h > aspect:
        cw = int(round(h * aspect))
        box = ((w - cw) // 2, 0, (w - cw) // 2 + cw, h)
    else:
        ch = int(round(w / aspect))
        box = (0, (h - ch) // 2, w, (h - ch) // 2 + ch)
    return im.crop(box).resize(size, Image.LANCZOS)


def suits_of(c):
    """A character's suits, as her page shows them: first the suits she has a battle of (with their room when there is one),
    then the rooms of the others by posture.  {"name", "sub" (the room's "zi shi N · room"), "image" (upright, 3:4),
    "battle" / "room": the entry}."""
    out, by = [], {}
    for b in c["battles"]:
        s = {"name": b["label"], "sub": "", "image": b.get("image", -1), "battle": b}
        out.append(s)
        by[b["label"]] = s
    for r in c["rooms"]:
        name = r.get("suit") or r["label"]
        s = by.get(name)
        # A card has only one room button. A second room with the same label needs its own card.
        if s is None or "room" in s:
            s = {"name": name, "image": r.get("tall", -1)}
            out.append(s)
            by[name] = s
        s["room"] = r
        s["sub"] = r["label"]
        if s.get("image", -1) < 0:
            s["image"] = r.get("tall", -1)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reshoot", action="store_true", help="take all menu stills again")
    mode.add_argument("--reuse-stills-only", action="store_true", help="use only existing local pictures, never start Unreal")
    args = parser.parse_args(argv)
    entries = slices()
    image_dir = os.path.join(OUT, "images")
    images, chars = [], {}
    crops = []

    def add_image(entry, suffix, source, at=None):
        name = entry["slice"] + "_" + suffix
        cached = os.path.join(image_dir, name + ".png")
        if args.reuse_stills_only:
            # Keep existing cards byte-for-byte. Study previews can be updated with fresh local stills.
            has_source = os.path.isfile(source) and os.path.getsize(source) > 0
            has_cached = os.path.isfile(cached) and os.path.getsize(cached) > 0
            if has_cached and (not entry.get("study") or not has_source):
                images.append(name)
                return len(images) - 1
            if not has_source:
                raise SystemExit("Missing menu picture: %s (no cached %s)" % (source, cached))
        size = (640, 360) if suffix == "room" else (600, 800)
        crops.append((name, source, size, at))
        images.append(name)
        return len(images) - 1

    for e in sorted(entries, key=lambda x: (ORDER.find(x["letter"]) if x["letter"] in ORDER else 99, x["kind"] != "showcase", x["slice"])):
        d = stills_folder(e) if args.reuse_stills_only else shoot(e, args.reshoot)
        c = chars.setdefault(e["letter"], {"name": NAMES.get(e["letter"], e["letter"]), "image": -1, "outfits": 0, "battles": [], "rooms": []})
        c["outfits"] = max(c["outfits"], e["outfits"])          # (the card says how many she can be put in)
        item = menu_item(e)
        if e["kind"] == "showcase":
            body, face = os.path.join(d, "menu_body.png"), os.path.join(d, "menu_face.png")
            if args.reuse_stills_only or os.path.isfile(body):
                item["image"] = add_image(e, "body", body)
            if c["image"] < 0 and (args.reuse_stills_only or os.path.isfile(face)):
                c["image"] = add_image(e, "face", face)
            c["battles"].append(item)
        else:
            room = os.path.join(d, "menu_room.png")
            if args.reuse_stills_only or os.path.isfile(room):
                item["image"] = add_image(e, "room", room)
                item["tall"] = add_image(e, "roomtall", room)
            # (her card's face, when she has no battle: FACE_ROOM)
            face = os.path.join(d, "menu_face.png")
            if c["image"] < 0 and FACE_ROOM.get(e["letter"]) == e["slice"] and (args.reuse_stills_only or os.path.isfile(face)):
                c["image"] = add_image(e, "face", face, FACE_CROP.get(e["letter"]))
            c["rooms"].append(item)
    for c in chars.values():
        # a character with rooms only and no face taken: the first room's picture on her card (upright, as the card is)
        if c["image"] < 0:
            c["image"] = next((x.get("tall", x.get("image", -1)) for x in c["battles"] + c["rooms"] if x.get("image", -1) >= 0), -1)
        c["rooms"].sort(key=lambda r: r.get("posture", 0))
        c["suits"] = suits_of(c)
    menu = {"title": TITLE, "characters": list(chars.values()), "images": images}
    # Finish all crops first. A corrupt or unreadable still must leave the previous menu intact.
    os.makedirs(image_dir, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as staging:
        for name, source, size, at in crops:
            crop(source, size[0] / size[1], size, at).save(os.path.join(staging, name + ".png"))
        staged_menu = os.path.join(staging, "menu.json")
        with open(staged_menu, "w", encoding="utf-8") as f:
            json.dump(menu, f, ensure_ascii=False, indent=1)
        for name, *_ in crops:
            os.replace(os.path.join(staging, name + ".png"), os.path.join(image_dir, name + ".png"))
        os.replace(staged_menu, os.path.join(OUT, "menu.json"))
    print("menu: %d characters, %d battles, %d rooms, %d pictures -> %s" % (
        len(chars), sum(len(c["battles"]) for c in chars.values()), sum(len(c["rooms"]) for c in chars.values()), len(images),
        os.path.join(OUT, "menu.json")))
    for c in chars.values():
        print("   %s: %s" % (c["name"], ", ".join("%s(%s)" % (s["name"], "+".join(t for k, t in (("battle", "战斗"), ("room", "密室")) if k in s))
                                               for s in c["suits"]) or "-"))


if __name__ == "__main__":
    main()
