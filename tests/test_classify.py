"""Buff/nerf classification must follow stat + direction, not 'increased' alone."""
import unittest

from ingestion.patch_notes import classify, clean_line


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


class CleanLineTests(unittest.TestCase):
    def test_nested_as_ap_keeps_numbers(self):
        raw = (
            "AD ratio increased to {{as|{{ap|111 to 135}}% AD}} "
            "from {{as|{{ap|110 to 130}}% AD}}."
        )
        clean = clean_line(raw)
        self.assertIn("111 to 135", clean)
        self.assertIn("110 to 130", clean)
        self.assertNotIn("to from", clean.lower())

    def test_nested_fd_keeps_percent(self):
        raw = (
            "Active per-stack AP ratio increased to {{as|{{fd|3.5}}% AP}} "
            "from {{as|{{fd|2.5}}% AP}}."
        )
        clean = clean_line(raw)
        self.assertIn("3.5", clean)
        self.assertIn("2.5", clean)
        self.assertNotRegex(clean, r"\bto from\b")


if __name__ == "__main__":
    unittest.main()
