"""Exercise the character CLI against temporary Unity headers and local slice data."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import import_character as cli


class CharacterImportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.generated = self.root / "Generated"
        (self.root / "Import").mkdir()
        for module in (cli, cli.make_menu):
            root = patch.object(module, "ROOT", self.root)
            root.start()
            self.addCleanup(root.stop)

    def source(self, folder, pid, scene="eros01"):
        path = self.generated / folder / (scene + ".asset")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"MonoBehaviour:\n  id: {pid}\n  outfit: {folder}\n  scene: {scene}\n", encoding="utf-8")
        return path

    def test_exact_aliases(self):
        for letter, name in cli.NAMES.items():
            for alias in (letter.upper(), name.lower(), cli.make_menu.NAMES[letter]):
                self.assertEqual(cli.resolve(alias), letter)
        self.assertEqual(cli.resolve(" Inase "), "a")
        for unknown in ("fiona", "", "Ra", "f/../j"):
            with self.assertRaises(ValueError):
                cli.resolve(unknown)

    def test_fm_and_normal_names_do_not_collide(self):
        self.source("f01", "suit_Rana_posture_1")
        self.source("f01_fm", "suit_Rana_FM_posture_1")
        (self.generated / "f01/eros01_female_body.asset").touch()
        self.source("g01", "suit_Luf_posture_1")
        rows = cli.catalog(self.generated, "f", [])
        self.assertEqual([row["SuitName"] for row in rows], ["诱情之礼", "魔王巴尔"])
        self.assertEqual(len({row["Name"] for row in rows}), 2)

    def test_scene_number_does_not_override_id_or_hide_pending_slices(self):
        pid = "suit_Lynn_posture_2"
        self.source("j01", pid)
        for name in ("j_eros01_10", "j_eros01_07"):
            folder = self.root / "Import" / name
            folder.mkdir()
            data = dict(female=dict(root="pc_j01_nk"), posture=pid)
            (folder / "slice.json").write_text(json.dumps(data))
        saved = self.root / "Content/Mishi/Maps/j_eros01_10.umap"
        saved.parent.mkdir(parents=True)
        saved.write_bytes(b"saved")
        self.assertEqual(len(cli.make_menu.slices()), 1)
        row, = cli.catalog(self.generated, "j", cli.make_menu.slices(require_map=False))
        self.assertEqual(row["SuitName"], "深渊攫取")
        self.assertEqual(row["Slices"], ["j_eros01_07", "j_eros01_10"])
        self.assertEqual(row["Maps"], ["/Game/Mishi/Maps/j_eros01_10"])

    def test_only_unmatched_studies_are_skipped_in_unity_catalog(self):
        self.source("m04", "suit_Amano_posture_8", "eros08")
        maps = self.root / "Content/Mishi/Maps"
        maps.mkdir(parents=True)
        for outfit, posture in [("m04", 1), ("m08", 8)]:
            name = "study_" + outfit
            folder = self.root / "Import" / name
            folder.mkdir()
            data = dict(kind="study", study_letter="m", female=dict(character=outfit),
                        posture=f"suit_Amano_posture_{posture}")
            (folder / "slice.json").write_text(json.dumps(data), encoding="utf-8")
            (maps / (name + ".umap")).write_bytes(b"saved")
        entries = cli.make_menu.slices()
        self.assertEqual([e["slice"] for e in entries], ["study_m04", "study_m08"])
        row, = cli.catalog(self.generated, "m", entries)
        self.assertEqual(row["Name"], "suit_Amano_posture_8")
        self.assertEqual(row["Slices"], ["study_m08"])
        self.assertEqual(row["Maps"], ["/Game/Mishi/Maps/study_m08"])
        with self.assertRaisesRegex(ValueError, "suit_Amano_posture_1"):
            cli.catalog(self.generated, "m", [dict(entries[0], study=False, slice="m_eros01_10")])

    def test_duplicate_and_wrong_owner_fail_before_launch(self):
        self.source("f01", "suit_Rana_posture_1")
        self.source("f02", "suit_Rana_posture_1")
        with self.assertRaisesRegex(ValueError, "重复"):
            cli.catalog(self.generated, "f", [])
        self.source("f02", "suit_Luf_posture_1")
        with self.assertRaisesRegex(ValueError, "不匹配"):
            cli.catalog(self.generated, "f", [])

    def test_dry_run_and_missing_outfits_do_not_start_ue(self):
        self.source("f01", "suit_Rana_posture_1")
        with patch.object(cli, "run_editor") as run, redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["奥莉拉娜", "--generated", str(self.generated), "--dry-run"]), 0)
            self.assertEqual(cli.main(["f", "--outfits-only"]), 1)
            run.assert_not_called()
        self.assertFalse((self.root / "Saved").exists())

    def test_zero_exit_without_fresh_editor_confirmation_is_failure(self):
        with patch.object(cli.subprocess, "run") as run:
            run.return_value.returncode = 0
            with self.assertRaisesRegex(ValueError, "未确认"):
                cli.run_editor(dict(letter="f", rows=[{}], outfits=[], force=False))


if __name__ == "__main__":
    unittest.main()
