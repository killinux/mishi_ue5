"""Regression tests for skin colour gains with missing reference samples."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skin_transfer"))
from tone import extend_factors
import tone_all


class ToneTests(unittest.TestCase):
    def test_materials_only_wardrobe_still_has_a_wearer(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(tone_all, "ROOT", temp):
            for name in ("wardrobe_g06", "g_eros06_10"):
                folder = Path(temp, "Import", name)
                folder.mkdir(parents=True)
                (folder / "female.fbx").touch()
                (folder / "materials.json").write_text("{}", encoding="utf-8")
                report = {"steps": {"materials": {"from_game": ["pc_g06_hd_skin"]}}}
                (folder / "ue_import_report.json").write_text(json.dumps(report), encoding="utf-8")
            self.assertEqual(tone_all.worn(), {"pc_g06_hd_skin": ["wardrobe_g06"]})

    def test_isolated_head_uses_typical_skin_gain(self):
        domain = np.zeros((32, 80), bool)
        domain[:, :24] = True
        domain[:, 48:] = True  # head, beyond the reach of the wider filter
        weight = np.zeros(domain.shape, np.float32)
        weight[:, :24] = 1
        weight[:, 24:44] = 1  # filter spill outside the skin must not contribute
        gain = np.full((*domain.shape, 3), 0.2, np.float32)
        gain[:, :24] = [0.76, 0.95, 0.87]
        gain[:, :2] = 2.0

        result = extend_factors(gain, weight, domain, sigma=1)
        np.testing.assert_array_equal(result[:, :24], gain[:, :24])
        np.testing.assert_array_equal(result[:, 48:], np.broadcast_to(gain[0, 12], (32, 32, 3)))

    def test_small_gap_keeps_local_colour(self):
        domain = np.ones((64, 96), bool)
        weight = np.ones(domain.shape, np.float32)
        weight[31:34, 15:18] = 0
        gain = np.ones((*domain.shape, 3), np.float32)
        gain[:, :32] = [0.7, 0.8, 0.9]
        gain[weight == 0] = 0.2
        result = extend_factors(gain, weight, domain, sigma=1)
        np.testing.assert_allclose(result[32, 16], gain[32, 14], atol=1e-6)

    def test_large_gap_fades_from_neighbours_to_median(self):
        domain = np.ones((32, 96), bool)
        weight = np.ones(domain.shape, np.float32)
        weight[:, 60:] = 0
        gain = np.ones((*domain.shape, 3), np.float32)
        gain[:, 40:60] = 0.6
        result = extend_factors(gain, weight, domain, sigma=1)
        line = result[16, 60:, 0]
        self.assertAlmostEqual(line[0], 0.6, places=5)
        self.assertAlmostEqual(line[-1], 1.0)
        self.assertTrue(np.any((line > 0.61) & (line < 0.99)))
        self.assertTrue(np.all(np.diff(line) >= -1e-6))

    def test_missing_reference_is_neutral(self):
        domain = np.ones((8, 8), bool)
        gain = np.full((*domain.shape, 3), 0.2, np.float32)
        result = extend_factors(gain, np.zeros(domain.shape, np.float32), domain, sigma=1)
        np.testing.assert_array_equal(result, np.ones_like(gain))

    def test_rana_and_baal_fm_keep_separate_targets(self):
        self.assertEqual(tone_all.NUDE["f"], "pc_f01_nk_body")
        self.assertEqual(tone_all.NUDE["f_fm"], "pc_f01_fm_nk_body")
        self.assertEqual(tone_all.REDNESS_OWN["f"], 0.0)
        self.assertAlmostEqual(tone_all.FACE_REDNESS_OWN["f"], 0.6)
        self.assertNotIn("f_fm", tone_all.REDNESS_OWN)
        self.assertNotIn("f_fm", tone_all.FACE_REDNESS_OWN)

    def test_erin_porcelain_skin_targets(self):
        self.assertEqual(tone_all.NUDE["d"], "pc_d01_nk_body")
        self.assertEqual(tone_all.REDNESS_OWN["d"], 0.0)
        self.assertAlmostEqual(tone_all.FACE_REDNESS_OWN["d"], 0.75)


if __name__ == "__main__":
    unittest.main()
