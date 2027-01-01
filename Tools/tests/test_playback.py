"""Regression checks for the headless packaged-game probes."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_playback import sequence, validate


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
