"""Menu metadata regressions. No Unreal installation or game assets needed."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_menu
import make_menu as menu
from make_fiona_slice import outfits as fiona_outfits


def room(letter, number, pid="", scene=None):
    prefix = letter + ("fm" if "_FM_" in pid else "")
    return {"slice": "%s_eros%02d_10" % (prefix, scene or number), "letter": letter, "kind": "eros",
            "posture": number, "posture_id": pid, "outfits": 0}


class MenuTests(unittest.TestCase):
    def test_embedded_json_matches_editor_and_loose_cooked_files(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            sources, maps = base / "Import", base / "Maps"
            maps.mkdir()
            (sources / "_menu").mkdir(parents=True)
            (sources / "demo").mkdir()
            menu_text = '{"title":"蜜室"}'
            scene_text = '{\n"room":"10"\n}'
            (sources / "_menu/menu.json").write_text(menu_text, encoding="utf-8")
            (sources / "demo/slice.json").write_bytes(scene_text.replace("\n", "\r\n").encode())
            (maps / "Menu.umap").write_bytes(b"header" + menu_text.encode("utf-16le") + b"\x00\x00")
            entries = [{"slice": "demo"}]
            level, export = maps / "demo.umap", maps / "demo.uexp"
            export.write_bytes(b"header" + scene_text.encode())
            # A stale .uexp on its own is not a loadable package.
            self.assertIn("missing", check_menu.check_embedded(entries, sources, maps)[0])
            level.write_bytes(b"header")
            self.assertEqual(check_menu.check_embedded(entries, sources, maps), [])
            export.write_bytes(b'{"room":"07"}')
            self.assertIn("slice.json", check_menu.check_embedded(entries, sources, maps)[0])
            level.write_bytes(scene_text.encode())
            (maps / "Menu.umap").write_bytes(b"old menu")
            self.assertIn("menu.json", check_menu.check_embedded(entries, sources, maps)[0])

    def test_stage_template_cannot_supply_another_characters_wardrobe(self):
        own = fiona_outfits(True)
        self.assertEqual(len(fiona_outfits(False)), 1)
        self.assertEqual(own[0]["mesh"], "")
        self.assertEqual(own[0]["label"], "白色荷叶短裙")
        self.assertEqual(len(own), 2)
        entry = dict(kind="showcase", title="菲欧娜 · 白色荷叶短裙（PCF_005）", slice="fiona_s01",
                     letter="fiona", outfits=2, outfit_meshes=[o["mesh"] for o in own])
        char = dict(name=menu.NAMES["fiona"], image=0, rooms=[], outfits=2,
                    battles=[dict(menu.menu_item(entry), image=0)])
        char["suits"] = menu.suits_of(char)
        data = dict(characters=[char], images=["test"])
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "test.png").touch()
            self.assertEqual(check_menu.check(data, [entry], folder), [])
            entry["outfit_meshes"][1] = "/Game/Mishi/wardrobe_m01/Female/female.female"
            errors = check_menu.check(data, [entry], folder)
            self.assertTrue(any("another character" in error for error in errors))

    def test_all_room_buttons(self):
        # The three extra number ones must coexist with each family's regular number one.
        fm = {"e": "suit_Miri_FM_posture_1", "f": "suit_Rana_FM_posture_1", "g": "suit_Luf_FM_posture_1"}
        counts = [14, 15, 11, 11, 12, 14, 13, 10, 5, 10, 7, 1, 4]
        self.assertEqual(set(menu.POSTURE_SUITS), set(menu.ORDER))
        for letter, count in zip("abcdefghijklm", counts):
            rooms = [menu.menu_item(room(letter, n)) for n in menu.POSTURE_SUITS[letter]]
            if letter in fm:
                rooms.append(menu.menu_item(room(letter, 1, fm[letter])))
            cards = menu.suits_of({"rooms": rooms, "battles": []})
            self.assertEqual(len({r["suit"] for r in rooms if r["suit"]}), count, letter)
            self.assertEqual([s["room"] for s in cards], rooms)

    def test_number_comes_from_posture(self):
        self.assertEqual(menu.menu_item(room("j", 2, "suit_Lynn_posture_2", scene=1))["suit"], "深渊攫取")
        self.assertEqual(menu.menu_item(room("e", 1, "suit_Miri_FM_posture_1"))["suit"], "魔王撒旦")
        self.assertEqual(menu.menu_item(room("f", 1, "suit_Rana_FM_posture_1"))["suit"], "魔王巴尔")
        self.assertFalse(menu.menu_item(room("d", 1, "suit_Erin_FM_posture_1"))["suit"])

    def test_battle_and_two_rooms_for_a_suit(self):
        battle = menu.menu_item({"kind": "showcase", "title": "芬妮克丝 · 宠溺女神（h09）", "slice": "h09_s01"})
        first = menu.menu_item(room("h", 8))
        second = dict(first, slice="h_eros08_07", map="/Game/Mishi/Maps/h_eros08_07")
        cards = menu.suits_of({"battles": [battle], "rooms": [first, second]})
        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0]["battle"], battle)
        self.assertEqual(cards[0]["room"], first)
        self.assertEqual(cards[1]["room"], second)

    def test_check_finds_a_missing_button_and_picture(self):
        entry = room("h", 8)
        item = dict(menu.menu_item(entry), image=0, tall=0)
        char = {"name": menu.NAMES["h"], "rooms": [item], "battles": [], "image": 0, "outfits": 0}
        char["suits"] = menu.suits_of(char)
        data = {"characters": [char], "images": ["test"]}
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            pic = folder / "test.png"
            pic.touch()
            self.assertEqual(check_menu.check(data, [entry], folder), [])
            char["suits"].clear()
            pic.unlink()
            errors = check_menu.check(data, [entry], folder)
            self.assertTrue(any("buttons" in e for e in errors))
            self.assertTrue(any("picture" in e for e in errors))


class StudyMenuTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "Import/_menu"
        self.images = self.out / "images"
        self.images.mkdir(parents=True)
        self.index = self.out / "menu.json"
        self.index.write_bytes(b"old menu")
        self.maps = self.root / "Content/Mishi/Maps"
        self.maps.mkdir(parents=True)
        paths = patch.multiple(menu, ROOT=str(self.root), OUT=str(self.out))
        paths.start()
        self.addCleanup(paths.stop)

    def add_scene(self, name, character, **fields):
        src = self.root / "Import" / name
        src.mkdir()
        data = dict(female=dict(character=character), **fields)
        (src / "slice.json").write_text(json.dumps(data), encoding="utf-8")
        (self.maps / (name + ".umap")).touch()
        stills = self.root / "out/stills" / (name + "_menu")
        stills.mkdir(parents=True)
        return stills

    def test_study_owner_and_distinct_fm_cards(self):
        self.add_scene("study_d_halloween01", "d_halloween01", kind="study", study_letter="d", posture="suit_Erin_posture_1")
        self.add_scene("study_e01", "e01", kind="study", study_letter="e", posture="suit_Miri_posture_1")
        self.add_scene("study_efm", "efm", kind="study", study_letter="e", posture="suit_Miri_FM_posture_1")
        entries = menu.slices()
        self.assertEqual([e["letter"] for e in entries], ["d", "e", "e"])
        self.assertTrue(all(e["kind"] == "eros" and e["study"] for e in entries))
        cards = menu.suits_of(dict(battles=[], rooms=[menu.menu_item(e) for e in entries]))
        self.assertEqual([card["name"] for card in cards], ["巫之秘", "腥红魅狐", "魔王撒旦"])
        self.assertEqual({card["sub"] for card in cards}, {"书房 · 着装版"})

    def test_study_outfit_uncertainty_is_visible(self):
        self.add_scene("study_m04", "m04", kind="study", study_letter="m",
                       posture="suit_Amano_posture_1", outfit_verified=False)
        item = menu.menu_item(menu.slices()[0])
        card, = menu.suits_of(dict(battles=[], rooms=[item]))
        self.assertEqual(card["name"], "圣槌祈铃")
        self.assertIn("服装待核", card["sub"])
        self.assertEqual(card["room"]["map"], "/Game/Mishi/Maps/study_m04")

    def test_reuse_keeps_existing_battle_and_combines_its_room(self):
        self.add_scene("h09_s01", "h09", kind="showcase", title="芬妮克丝 · 宠溺女神（h09）")
        old = ["h09_s01_face.png", "h09_s01_body.png"]
        for name in old:
            (self.images / name).write_bytes(b"cached")
        for cid, pid in [("d01", "suit_Erin_posture_1"), ("h09", "suit_Fen_posture_8")]:
            stills = self.add_scene("study_" + cid, cid, kind="study", study_letter=cid[0], posture=pid)
            (stills / "menu_room.png").write_bytes(b"room")
            if cid == "d01":
                (stills / "menu_face.png").write_bytes(b"face")
        with patch.dict(menu.FACE_ROOM, {"d": "study_d01"}), patch.object(menu, "shoot", side_effect=AssertionError), patch.object(menu, "crop") as crop, redirect_stdout(StringIO()):
            crop.return_value.save.side_effect = lambda path: Path(path).write_bytes(b"new")
            menu.main(["--reuse-stills-only"])
            self.assertEqual(crop.call_count, 5)
        data = json.loads(self.index.read_text(encoding="utf-8"))
        self.assertEqual(check_menu.check(data, menu.slices(), self.images), [])
        d, h = data["characters"]
        self.assertEqual(data["images"][d["image"]], "study_d01_face")
        self.assertEqual(data["images"][h["image"]], "h09_s01_face")
        card, = h["suits"]
        self.assertEqual(card["battle"]["slice"], "h09_s01")
        self.assertEqual(card["room"]["slice"], "study_h09")
        self.assertEqual(card["sub"], "书房 · 着装版")
        for name in old:
            self.assertEqual((self.images / name).read_bytes(), b"cached")

    def test_reuse_missing_or_corrupt_still_leaves_old_menu_intact(self):
        stills = self.add_scene("study_d01", "d01", kind="study", study_letter="d", posture="suit_Erin_posture_1")
        (stills / "menu_room.png").write_bytes(b"room")
        cached = self.images / "study_d01_room.png"
        cached.write_bytes(b"original")
        with patch.dict(menu.FACE_ROOM, {"d": "study_d01"}), patch.object(menu, "shoot", side_effect=AssertionError), patch.object(menu, "crop") as crop:
            with self.assertRaisesRegex(SystemExit, "menu_face.png"):
                menu.main(["--reuse-stills-only"])
            crop.assert_not_called()
            (stills / "menu_face.png").write_bytes(b"broken")
            image = Mock()
            image.save.side_effect = lambda path: Path(path).write_bytes(b"new")
            crop.side_effect = [image, image, OSError("broken")]
            with self.assertRaisesRegex(OSError, "broken"):
                menu.main(["--reuse-stills-only"])
        self.assertEqual(self.index.read_bytes(), b"old menu")
        self.assertEqual(list(self.images.iterdir()), [cached])
        self.assertEqual(cached.read_bytes(), b"original")

    def test_controls_only_expect_megalights_for_original_rooms(self):
        def run(*args, **kwargs):
            (self.root / "demo.log").write_text(
                "Bringing World /Game/Mishi/Maps/demo.demo\nLogMishi: MishiCouple_1\n"
                + "LogMishi: wardrobe: closed (0 outfits)\n" * 2, encoding="utf-8")
            return Mock(returncode=0)

        with patch.object(check_menu.subprocess, "run", side_effect=run):
            controls = dict(kind="eros", outfits=0)
            args = (self.root / "demo.exe", "demo", self.root)
            self.assertIsNone(check_menu.load_level(*args, dict(controls, study=True)))
            self.assertEqual(check_menu.load_level(*args, controls), "room lighting override mismatch")


if __name__ == "__main__":
    unittest.main()
