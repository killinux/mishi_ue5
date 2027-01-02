"""Regression checks for the headless packaged-game probes."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_playback import main, sequence, validate


class PlaybackSelectionTests(unittest.TestCase):
    entries = [
        dict(slice="eros15_07", letter="a", kind="eros"),
        dict(slice="f_eros01_10", letter="f", kind="eros"),
        dict(slice="ffm_eros01_10", letter="f", kind="eros"),
        dict(slice="f13_s01", letter="f", kind="showcase"),
        dict(slice="fiona_eros01_10", letter="fiona", kind="eros"),
    ]

    def selected(self, *args):
        with patch("check_playback.make_menu.slices", return_value=self.entries), \
                patch("check_playback.run", return_value=[]) as run, \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main(["--exe", __file__, "--jobs", "1", *args]), 0)
            return [call.args[2] for call in run.call_args_list]

    def test_character_filter_uses_exact_owner_and_includes_fm_and_legacy_rooms(self):
        for alias in ("奥莉拉娜", "Rana", "f"):
            with self.subTest(alias=alias):
                self.assertEqual(self.selected("--rooms-of", alias), ["f_eros01_10", "ffm_eros01_10"])
        self.assertEqual(self.selected("--rooms-of", "Ines"), ["eros15_07"])

    def test_unknown_empty_or_conflicting_filters_never_fall_back_to_all(self):
        for args in [("--rooms-of", "unknown"), ("--rooms-of", ""), ("--rooms-of", "g"),
                     ("--rooms-of", "f", "--scene", "eros15_07"), ("--jobs", "0")]:
            with self.subTest(args=args), self.assertRaises(SystemExit) as error:
                self.selected(*args)
            self.assertEqual(error.exception.code, 2)

    def test_unfiltered_and_repeated_scene_options_keep_original_order(self):
        self.assertEqual(self.selected(), [e["slice"] for e in self.entries])
        self.assertEqual(self.selected("--scene", "f13_s01", "--scene", "eros15_07", "--scene", "f13_s01"),
                         ["f13_s01", "eros15_07"])


class PlaybackTests(unittest.TestCase):
    def setUp(self):
        self.scene = {
            "phases": [{}, {}, {}, {}],
            "outfits": [{"mesh": ""}, {"mesh": "/Game/alternate.alternate"}],
            "parts": [{"name": "p1", "female_clip": "scene02_p1"}],
            "voices": [{"part": "p1", "jp": None}, {"part": "p1", "jp": "vo_scene02_p1_jp.ogg"}],
            "cues": {"skill": [{"kind": "sfx", "file": "vo_attack.ogg"}]},
        }
        self.log = """Bringing World /Game/Mishi/Maps/demo.demo up for play
CreateAsyncPackages: AddPackage: /Game/alternate (0x123)
voice part p1 clip=scene02_p1 jp=vo_scene02_p1_jp.ogg en=
voice cue skill file=vo_attack.ogg
LogMishi: shots: done"""

    def test_actions_run_without_screenshots_or_skipped_outfits(self):
        steps = sequence(self.scene)
        self.assertTrue(all(step["name"].startswith("_") for step in steps))
        self.assertGreaterEqual(next(s["seconds"] for s in steps if s.get("phase") == 3), 35)
        self.assertEqual([s["outfit"] for s in steps if "outfit" in s and not s.get("hide_her")], [1, 0])

    def test_loaded_map_can_still_fail_playback(self):
        self.assertEqual(validate(self.scene, "demo", self.log), [])
        for token in ("scene02_p1_jp", "voice cue skill", "/Game/alternate ", "shots: done"):
            with self.subTest(token=token):
                self.assertTrue(validate(self.scene, "demo", self.log.replace(token, "")))
        for warning in ("LogMishi: Warning: no part p5", "SkipPackage: /Game/alternate_helpers (0x123)"):
            self.assertTrue(validate(self.scene, "demo", self.log + "\n" + warning))
