"""Validate the study motion and its Unreal write contract without the editor."""
import math
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import study_gestures as gestures


def rotate(q, vector):
    conjugate = (-q[0], -q[1], -q[2], q[3])
    return gestures._mul(gestures._mul(q, (*vector, 0)), conjugate)[:3]


def wrist(pose, side, sign):
    # Reference segment lengths and offsets of the wardrobe T pose, in cm.
    arm = pose[side + "-UpperArm"]
    fore = gestures._mul(arm, pose[side + "-Forearm"])
    elbow = rotate(arm, (sign*19.51, -.2, .07))
    hand = rotate(fore, (sign*19.91, 5.92, 1.44))
    return tuple(a+b for a, b in zip(elbow, hand))


class StudyGesturesTests(unittest.TestCase):
    def test_all_outfit_pairings_are_unique_and_frame_aligned(self):
        combinations = set()
        for variant in range(40):
            entries = gestures.clips(variant)
            self.assertEqual(len(entries), 3)
            self.assertEqual(entries[0][0], "study_idle")
            self.assertEqual(len({e[0] for e in entries}), 3)
            combinations.add(tuple(e[0] for e in entries))
            for key, label, duration in entries:
                self.assertRegex(key, r"^[a-z]+(_[a-z]+)*$")
                self.assertRegex(label, r"[\u4e00-\u9fff]")
                self.assertAlmostEqual(duration*60, round(duration*60))
        self.assertEqual(len(combinations), 40)

    def test_periodic_envelopes_and_normalized_rotations(self):
        seen = set()
        for variant in range(40):
            for key, _, duration in gestures.clips(variant):
                if key in seen:
                    continue
                seen.add(key)
                count = round(duration*60)
                frames = gestures._frames(key, variant, count)
                self.assertEqual(len(frames), count+1)
                self.assertEqual(frames[0], frames[-1])
                self.assertEqual(frames[0], gestures._pose("study_idle", variant, 0))
                self.assertNotEqual(frames[0], frames[count//4])
                for bone, start in frames[0].items():
                    for frame in frames[::10]:
                        self.assertAlmostEqual(math.hypot(*frame[bone]), 1.)
                    # The seam has a small displacement and no sudden reversal.
                    self.assertLess(math.dist(start, frames[-2][bone]), .002)
                    self.assertLess(math.dist(start, frames[1][bone]), .002)
                if key != "study_idle":
                    self.assertTrue(any(frame != gestures._pose("study_idle", variant, i/count)
                                        for i, frame in enumerate(frames[:count]) if i % 30 == 0))

    def test_arm_clearance_and_helpers(self):
        for variant in range(10):
            action = gestures.clips(variant)[1][0]
            for i in range(61):
                pose = gestures._pose(action, variant, i/60)
                for side, sign in (("Bip001-L", 1), ("Bip001-R", -1)):
                    self.assertEqual(pose[side + "UpArmTwist"], pose[side + "-UpperArm"])
                    self.assertEqual(pose[side + "-ForeTwist"], pose[side + "-Forearm"])
                    x, y, z = wrist(pose, side, sign)
                    self.assertGreater(x*sign, 6)
                    self.assertGreater(y, 3)
                    if i == 0:
                        self.assertLess(z, -36)
                    if action == "study_wave" and i == 30:
                        if sign == (-1)**variant:
                            self.assertGreater(z, 0)
                        else:
                            self.assertLess(z, -36)

    def test_rotated_bind_basis_and_track_lengths(self):
        # Non-identity parent and local axes catch errors in multiply order.
        parent = gestures._axis(1, 44)
        local = gestures._axis(0, -70)
        world = gestures._mul(parent, local)

        def transform(name, space):
            q = world if space == "world" else local
            return SimpleNamespace(rotation=SimpleNamespace(**dict(zip("xyzw", q))),
                                   translation=(1, 2, 3), scale3d=(1, 1, 1))

        bones = ["Bip001-Head", "Bip001-L-UpperArm", "Bip001-R-UpperArm",
                 "Bip001-L-Forearm", "Bip001-R-Forearm"]
        skeleton = Mock()
        ref = skeleton.get_reference_pose.return_value
        ref.get_bone_names.return_value = bones
        ref.get_bone_pose.side_effect = transform
        ue = Mock()
        ue.AnimPoseSpaces.WORLD = "world"
        ue.Quat = lambda *q: q
        ue.FrameNumber = int
        tracks = gestures._reference(ue, skeleton)
        self.assertCountEqual(tracks, bones)
        anim = Mock()
        poses = gestures._frames("study_wave", 0, 10)
        gestures._write(ue, anim, tracks, poses)
        controller = anim.controller
        controller.set_number_of_frames.assert_called_once_with(10, False)
        for call in controller.set_bone_track_keys.call_args_list:
            bone, pos, rot, scale, _ = call.args
            self.assertEqual(pos, [(1, 2, 3)]*11)
            self.assertEqual(scale, [(1, 1, 1)]*11)
            self.assertEqual(len(rot), 11)
            self.assertEqual(rot[0], rot[-1])
            actual = gestures._mul(parent, rot[5])
            expected = gestures._mul(poses[5][bone], world)
            self.assertLess(math.dist(actual, expected), 1e-12)
        controller.add_bone_curve.return_value = False
        with self.assertRaises(RuntimeError):
            gestures._write(ue, anim, tracks, poses)
        self.assertEqual(controller.close_bracket.call_count, 2)
        ref.get_bone_names.return_value = bones[:-1]
        with self.assertRaisesRegex(ValueError, "Forearm"):
            gestures._reference(ue, skeleton)

    def test_reuse_only_matching_sequences(self):
        mesh, ue = Mock(), Mock()
        ue.AnimSequence = Mock
        assets = ue.EditorAssetLibrary
        entries = gestures.clips(3)
        animations = [Mock() for _ in entries]
        for anim, (_, _, seconds) in zip(animations, entries):
            anim.get_skeleton.return_value = mesh.get_editor_property.return_value
            anim.get_play_length.return_value = seconds
            rate = anim.get_editor_property.return_value.get_editor_property.return_value
            rate.numerator, rate.denominator = 60, 1
        recipe = ue.AssetToolsHelpers.get_asset_tools.return_value.create_asset
        recipe.side_effect = animations
        tags = {}
        assets.get_metadata_tag.side_effect = lambda a, tag: tags.get(a)
        assets.set_metadata_tag.side_effect = lambda a, tag, value: tags.update({a: value})
        assets.does_asset_exist.return_value = False
        with patch.dict(sys.modules, unreal=ue), patch.object(gestures, "_reference"), \
                patch.object(gestures, "_write") as write:
            self.assertEqual(gestures.build(mesh, "/Game/Study", 3), animations)
            self.assertEqual([call.args[0] for call in recipe.call_args_list],
                             ["female_" + key for key, _, _ in entries])
            self.assertEqual(write.call_count, 3)
            assets.does_asset_exist.return_value = True
            assets.load_asset.side_effect = animations*2
            self.assertEqual(gestures.build(mesh, "/Game/Study", 3), animations)
            self.assertEqual(write.call_count, 3)
            tags[animations[0]] = "old"
            gestures.build(mesh, "/Game/Study", 3)
            self.assertEqual(write.call_count, 4)
            self.assertEqual(assets.save_loaded_asset.call_count, 4)


if __name__ == "__main__":
    unittest.main()
