"""Wardrobe inventory and level selection with empty file markers, no Blender or Unreal."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_wardrobe as wardrobe


class WardrobeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.content, self.source, self.archive = base / "Content", base / "Import", base / "Archive"
        (self.content / "Maps").mkdir(parents=True)
        self.source.mkdir()
        paths = patch.multiple(wardrobe, CONTENT=str(self.content), IMPORT=str(self.source), GAME=str(self.archive))
        paths.start()
        self.addCleanup(paths.stop)

    @staticmethod
    def marker(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        return path

    def mesh(self, wid):
        return self.marker(self.content / ("wardrobe_" + wid) / "Female/female.uasset")

    def scene(self, name, root, own, outfits=None, level=True):
        path = self.marker(self.source / name / "slice.json")
        data = {"female": {"root": root}, "outfit": own}
        if outfits is not None:
            data["outfits"] = outfits
        path.write_text(json.dumps(data), encoding="utf-8")
        if level:
            self.marker(self.content / "Maps" / (name + ".umap"))
        return path

    def run_lists(self, *args, **kwargs):
        with redirect_stdout(io.StringIO()):
            return wardrobe.lists(*args, **kwargs)

    def test_inventory_and_names(self):
        for letter, folder, parts in [
            ("b", "Kart", ["08_hd", "08_outfit1_hd", "_halloween01_hd", "01_fm", "01_hd_full"]),
            ("c", "Misa", ["01_student", "_swimsuit01_hd", "01_nk_bs"]),
            ("k", "Keleira", ["03_hd", "04_outfit1_hd", "01_2025xmas"]),
        ]:
            for suffix in parts:
                name = "pc_" + letter + suffix
                self.marker(self.archive / folder / "blend" / name / (name + ".blend"))
        available = {wid: wardrobe.label(wid) for wid, _, _ in wardrobe.wardrobe("bck")}
        self.assertEqual(available, {"b08": "蜃影女神", "b08_outfit1": "蜃影女神（变体）", "b_halloween01": "鲜血女爵",
                                     "c01_student": "学生服", "c_swimsuit01": "荷月", "k03": "堕罪邪眼",
                                     "k04_outfit1": "赎罪之瞳（变体）", "k01_2025xmas": "圣诞装（2025）"})

    def test_missing_mesh_and_preview_are_non_destructive(self):
        scene = self.scene("b_room", "pc_b01_nk", "b01")
        before = scene.read_bytes()
        self.marker(self.source / "wardrobe_b01/female.fbx")
        self.marker(self.content / "wardrobe_b01/Female/female_Skeleton.uasset")
        self.assertEqual(self.run_lists(), [])
        self.assertEqual(scene.read_bytes(), before)
        self.mesh("b10")
        self.assertEqual(self.run_lists(dry_run=True), ["b_room"])
        self.assertEqual(scene.read_bytes(), before)
        self.run_lists()
        items = json.loads(scene.read_text(encoding="utf-8"))["outfits"]
        self.assertEqual([item["label"] for item in items], ["无", "摸金丽影"])

    def test_export_preview_checks_shared_material_cache_without_blender(self):
        for name in ("pc_b01_swim", "pc_b08_hd", "pc_b08_outfit1_hd"):
            self.marker(self.archive / "Kart/blend" / name / (name + ".blend"))
        cache = self.archive / "cache"
        self.marker(cache / "b01.json").write_text('{"materials":{"sample":{}}}', encoding="utf-8")
        with patch.dict(os.environ, ROE_HQ_CACHE=str(cache)), patch.object(wardrobe.subprocess, "run") as runner:
            with redirect_stdout(io.StringIO()) as output:
                wardrobe.export(False, [], ["b"], dry_run=True)
                with self.assertRaises(SystemExit):
                    wardrobe.export(False, ["b08"], ["b"])
            runner.assert_not_called()
        self.assertIn("ready b01_swim", output.getvalue())
        self.assertIn("Missing material caches (1)", output.getvalue())
        self.assertEqual(list(self.source.iterdir()), [])

    def test_typo_cannot_export_part_of_a_batch(self):
        self.marker(self.archive / "Kart/blend/pc_b01_hd/pc_b01_hd.blend")
        with patch.object(wardrobe.subprocess, "run") as runner:
            with self.assertRaisesRegex(SystemExit, "b99"):
                wardrobe.export(False, ["b01", "b99"], ["b"])
            runner.assert_not_called()
        self.assertEqual(list(self.source.iterdir()), [])

    def test_battle_room_order_scoping_and_retry(self):
        for wid in ("b10", "b01_swim", "b_nude", "b01", "k04"):
            self.mesh(wid)
        battle = self.scene("b10_s01", "b10", "b10")
        room = self.scene("b_room", "pc_b01_nk", "b01")
        pending = self.scene("b_pending", "pc_b01_nk", "b01", level=False)
        other = self.scene("k_room", "pc_k01_nk", "k01")
        with redirect_stdout(io.StringIO()) as levels:
            wardrobe.lists(["b"], levels=True)
        self.assertEqual(levels.getvalue().splitlines(), ["b10_s01", "b_room"])
        self.assertNotIn("outfits", json.loads(other.read_text(encoding="utf-8")))
        for path, labels in [(battle, ["摸金丽影", "幽夜女爵", "泳装", "无"]),
                             (room, ["无", "幽夜女爵", "摸金丽影", "泳装"]), (pending, ["无", "幽夜女爵", "摸金丽影", "泳装"])]:
            items = json.loads(path.read_text(encoding="utf-8"))["outfits"]
            self.assertEqual([o["label"] for o in items], labels)
            self.assertEqual([o["mesh"] == "" for o in items], [True, False, False, False])
        # Levels embed the JSON. One level was successfully saved, the second still needs the updated list.
        for path in (battle, room):
            os.utime(path, (100, 100))
        os.utime(self.content / "Maps/b_room.umap", (10, 10))
        self.assertEqual(self.run_lists(["b"]), ["b_room"])
        self.assertEqual(battle.stat().st_mtime, 100)
        # A previous script touched the JSON without changing the text already stored in the map.
        saved = self.content / "Maps/b_room.umap"
        saved.write_bytes(b"header" + room.read_text(encoding="utf-8").encode("utf-16le") + b"\0\0")
        os.utime(saved, (10, 10))
        self.assertEqual(self.run_lists(["b"]), [])

    def test_custom_lists_survive(self):
        self.mesh("a01")
        self.mesh("c02")
        scenes = [self.scene("a08_s01", "a08", "a08", [{"mesh": ""}]),
                  self.scene("c_room", "pc_c01_nk", "c01", [{"mesh": ""}, {"mesh": "/Game/Other/Custom.Body"}])]
        before = [path.read_bytes() for path in scenes]
        self.assertEqual(self.run_lists(), [])
        self.assertEqual(before, [path.read_bytes() for path in scenes])


if __name__ == "__main__":
    unittest.main()
