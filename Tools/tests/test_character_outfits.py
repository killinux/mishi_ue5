"""Local file fixtures only. No FBX parsing or editor process."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from character_outfits import check_caches, select, verify


class CharacterOutfitsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "Import/wardrobe_f01_maid"
        self.folder.mkdir(parents=True)
        self.data = {"kind": "wardrobe", "outfit": "f01_maid", "parts": [],
                     "female": {"character": "f01", "root": "pc_f01_maid", "ok": True, "fbx": "female.fbx"}}
        (self.folder / "slice.json").write_text(json.dumps(self.data))
        (self.folder / "female.fbx").write_bytes(b"fbx")
        (self.folder / "materials.json").write_text("{}")
        (self.folder / "room_instances.json").write_text('{"placements":[]}')
        self.mesh = self.root / "Content/Mishi/wardrobe_f01_maid/Female/female.uasset"
        self.mesh.parent.mkdir(parents=True)

    def test_filter_and_consistency(self):
        for other in ["fiona_maid", "g01", "f_nude", "f01_nk", "f01_fm"]:
            (self.root / "Import" / ("wardrobe_" + other)).mkdir()
        self.assertEqual(select(self.root, "f"), ([self.folder.name], []))
        self.data["female"]["character"] = "g01"
        (self.folder / "slice.json").write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, self.folder.name):
            select(self.root, "f")

    def test_invalid_inputs_stop_the_batch(self):
        (self.folder / "anims").mkdir()
        (self.root / "Import/wardrobe_f02").mkdir()
        with self.assertRaises(ValueError) as raised:
            select(self.root, "f")
        for name in [self.folder.name, "wardrobe_f02"]:
            self.assertIn(name, str(raised.exception))

    def test_resume_after_material_update_and_retry_on_failure(self):
        self.mesh.write_bytes(b"mesh")
        report = self.folder / "ue_import_report.json"
        self.assertEqual(select(self.root, "f"), ([self.folder.name], []))
        report.write_text('{"steps":{"textures":{"characters":1},"materials":{"instances":2}}}')
        self.assertEqual(select(self.root, "f"), ([], [self.folder.name]))
        self.assertEqual(select(self.root, "f", force=True), ([self.folder.name], []))
        for bad in ['{"error":"failed"}', '{"warnings":["no material for slots"]}', "{}", "{"]:
            report.write_text(bad)
            self.assertEqual(select(self.root, "f"), ([self.folder.name], []))

    def test_validate_material_cache_before_import(self):
        with patch.dict(os.environ, ROE_HQ_CACHE=str(self.root)):
            with self.assertRaisesRegex(ValueError, "f01"):
                check_caches(self.root, [self.folder.name])
            (self.root / "f01.json").write_text('{"materials":{"cloth":{}}}')
            check_caches(self.root, [self.folder.name])

    def test_verify_this_run_needs_steps_and_saved_mesh(self):
        name = self.folder.name
        steps = {"female": {"mesh": f"/Game/Mishi/{name}/Female/female.female"},
                 "textures": {"characters": 2, "imported": 0}, "materials": {"instances": 1}}
        with self.assertRaises(ValueError):
            verify(self.root, name, {"steps": steps})
        self.mesh.write_bytes(b"mesh")
        verify(self.root, name, {"steps": steps})
        for key in steps:
            with self.subTest(step=key), self.assertRaises(ValueError):
                verify(self.root, name, {"steps": {k: v for k, v in steps.items() if k != key}})
        with self.assertRaisesRegex(ValueError, "failed"):
            verify(self.root, name, {"steps": steps, "error": "failed"})


if __name__ == "__main__":
    unittest.main()
