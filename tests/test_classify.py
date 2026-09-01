"""Buff/nerf classification must follow stat + direction, not 'increased' alone."""
import unittest

from ingestion.patch_notes import classify


class ClassifyTests(unittest.TestCase):
    def test_cooldown_increased_is_nerf(self):
        self.assertEqual(classify("Q cooldown increased to 12 from 10."), "nerf")

    def test_cooldown_reduced_is_buff(self):
        self.assertEqual(classify("Q cooldown reduced to 8 from 10."), "buff")

    def test_resist_increased_is_buff(self):
        self.assertEqual(
            classify("Base magic resistance increased to 33 from 30."), "buff"
        )

    def test_damage_taken_increased_is_nerf(self):
        self.assertEqual(classify("Damage taken increased to 110%."), "nerf")

    def test_bug_fix(self):
        self.assertEqual(classify("Bug Fix: omnivamp no longer applies on turrets."), "bugfix")


if __name__ == "__main__":
    unittest.main()
