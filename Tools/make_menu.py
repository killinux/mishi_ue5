"""The menu's list and pictures (user 11-29: "把这个游戏做成exe吧，做个类似ROE的选人的页面，选了人之后可以去密室，也可以展示战斗场面").

    python Tools/make_menu.py [--reshoot]          -> Import/_menu/menu.json + Import/_menu/images/*.png (local: they show the game's
                                                     characters, as the scenes do)

Every imported slice (Import/<slice>/slice.json with its level Content/Mishi/Maps/<slice>.umap) is an entry of its character:
a showcase slice one of her battles, an eros slice one of her rooms.  The pictures are stills of our own scenes (Tools/ue.ps1
stills, offscreen; shot once, kept in out/stills/<slice>_menu - --reshoot takes them again): a showcase in her showcase pose,
full length, and her face (the character's card: her first battle's); a room as its camera opens on it.  Tools/import_menu.py
brings them into the menu's level; Tools/package.ps1 runs both and builds the exe.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image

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
                       11: "圣狩者", 15: "噬界者", 19: "夺心者", 20: "嫉妒女神", 21: "探秘者", 28: "狱恋者"}}
SHOTS = {
    # her showcase pose from the front, full length; then her face
    "showcase": [{"name": "_show", "phase": 1, "seconds": 3.0, "yaw": 15, "y": 0.5, "zoom": 1.05, "cmd": "r.ExposureOffset 0.3"},
                 {"name": "menu_body", "seconds": 0.3, "hold": 0.5, "yaw": 15, "y": 0.5, "zoom": 1.05},
                 {"name": "menu_face", "seconds": 0.2, "hold": 0.5, "bone": "Bip001-Head", "from": [0.15, -1, 0.1], "distance": 80}],
    # a room as its camera opens on it
    "eros": [{"name": "_wait", "phase": 0, "seconds": 4.0}, {"name": "menu_room", "seconds": 0.3, "hold": 0.5}],
}


def slices():
    out = []
    for name in sorted(os.listdir(os.path.join(ROOT, "Import"))):
        path = os.path.join(ROOT, "Import", name, "slice.json")
        if not os.path.isfile(path) or not os.path.isfile(os.path.join(ROOT, "Content", "Mishi", "Maps", name + ".umap")):
            continue
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        if s.get("kind") in ("stage", "wardrobe"):
            continue                # a stage alone (stage_<id>): the battle scenes switch to it, it is nobody's entry;
                                    # a wardrobe outfit (Tools/make_wardrobe.py) is a body to put on, no scene
        outfits = len(s.get("outfits") or [])
        kind = "showcase" if s.get("kind") == "showcase" else "eros"
        who = (s.get("female") or {})
        cid = who.get("character") or (re.match(r"pc_([a-z]\d+)", who.get("root") or "") or [None, None])[1]
        if not cid:
            print("%s: no character - left out" % name)
            continue
        # ROE's characters by the letter of their models (a08, g05 ...); one from another game by her own name
        out.append({"slice": name, "kind": kind, "letter": cid[0] if re.match(r"^[a-m]\d", cid) else cid,
                    "title": s.get("title") or name, "outfits": outfits})
    return out


def label(e):
    if e["kind"] == "showcase":
        # "yi na si · ji du nü shen（a08）" -> the outfit's name
        part = e["title"].split("·")[-1]
        return re.sub(r"[（(][^）)]*[）)]\s*$", "", part).strip()
    m = re.match(r"eros(\d+)_(\d+)", e["slice"])
    if not m:
        return e["slice"]
    room = ROOMS.get(m.group(2), "房间 %d" % int(m.group(2)))
    return "姿势 %d · %s" % (int(m.group(1)), room)       # "zi shi N · room"


def shoot(e, reshoot):
    """The slice's menu stills (out/stills/<slice>_menu/*.png), taken when missing."""
    d = os.path.join(ROOT, "out", "stills", e["slice"] + "_menu")
    want = ["menu_body", "menu_face"] if e["kind"] == "showcase" else ["menu_room"]
    if not reshoot and all(os.path.isfile(os.path.join(d, w + ".png")) for w in want):
        return d
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        shots_list = json.loads(json.dumps(SHOTS[e["kind"]]))
        for sh in shots_list:
            if sh["name"] == "menu_face" and e["letter"] in FACE_FROM:
                sh["from"] = FACE_FROM[e["letter"]]
        json.dump(shots_list, f)
        shots = f.name
    print("stills of %s ..." % e["slice"], flush=True)
    subprocess.call(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, "ue.ps1"), "stills", "-Slice", e["slice"],
                     "-Tag", "menu", "-Shots", shots, "-ResX", "1920", "-ResY", "1080"], stdout=subprocess.DEVNULL)
    os.remove(shots)
    return d


def crop(path, aspect, size):
    """The middle of a still at the given width / height, at the given size."""
    im = Image.open(path).convert("RGB")
    w, h = im.size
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
        if s is None:
            s = {"name": name, "image": r.get("tall", -1)}
            out.append(s)
            by[name] = s
        s["room"] = r
        s["sub"] = r["label"]
        if s.get("image", -1) < 0:
            s["image"] = r.get("tall", -1)
    return out


def main():
    reshoot = "--reshoot" in sys.argv
    entries = slices()
    os.makedirs(os.path.join(OUT, "images"), exist_ok=True)
    images, chars = [], {}

    def add_image(name, im):
        im.save(os.path.join(OUT, "images", name + ".png"))
        images.append(name)
        return len(images) - 1

    for e in sorted(entries, key=lambda x: (ORDER.find(x["letter"]) if x["letter"] in ORDER else 99, x["kind"] != "showcase", x["slice"])):
        d = shoot(e, reshoot)
        c = chars.setdefault(e["letter"], {"name": NAMES.get(e["letter"], e["letter"]), "image": -1, "outfits": 0, "battles": [], "rooms": []})
        c["outfits"] = max(c["outfits"], e["outfits"])          # (the card says how many she can be put in)
        item = {"label": label(e), "map": "/Game/Mishi/Maps/" + e["slice"], "slice": e["slice"]}
        if e["kind"] == "showcase":
            body, face = os.path.join(d, "menu_body.png"), os.path.join(d, "menu_face.png")
            if os.path.isfile(body):
                item["image"] = add_image(e["slice"] + "_body", crop(body, 3 / 4, (600, 800)))
            if c["image"] < 0 and os.path.isfile(face):
                c["image"] = add_image(e["slice"] + "_face", crop(face, 3 / 4, (600, 800)))
            c["battles"].append(item)
        else:
            m = re.match(r"eros(\d+)_", e["slice"])
            item["posture"] = int(m.group(1)) if m else 0
            item["suit"] = POSTURE_SUITS.get(e["letter"], {}).get(item["posture"], "")
            room = os.path.join(d, "menu_room.png")
            if os.path.isfile(room):
                item["image"] = add_image(e["slice"] + "_room", crop(room, 16 / 9, (640, 360)))
                # (and upright, as a suit's card shows it: the middle of the room's opening view - the couple)
                item["tall"] = add_image(e["slice"] + "_roomtall", crop(room, 3 / 4, (600, 800)))
            c["rooms"].append(item)
    for c in chars.values():
        # a character with rooms only: the first room's picture on her card
        if c["image"] < 0:
            c["image"] = next((x.get("image", -1) for x in c["battles"] + c["rooms"] if x.get("image", -1) >= 0), -1)
        c["rooms"].sort(key=lambda r: r.get("posture", 0))
        c["suits"] = suits_of(c)
    menu = {"title": TITLE, "characters": list(chars.values()), "images": images}
    with open(os.path.join(OUT, "menu.json"), "w", encoding="utf-8") as f:
        json.dump(menu, f, ensure_ascii=False, indent=1)
    print("menu: %d characters, %d battles, %d rooms, %d pictures -> %s" % (
        len(chars), sum(len(c["battles"]) for c in chars.values()), sum(len(c["rooms"]) for c in chars.values()), len(images),
        os.path.join(OUT, "menu.json")))
    for c in chars.values():
        print("   %s: %s" % (c["name"], ", ".join("%s(%s)" % (s["name"], "+".join(t for k, t in (("battle", "战斗"), ("room", "密室")) if k in s))
                                               for s in c["suits"]) or "-"))


if __name__ == "__main__":
    main()
