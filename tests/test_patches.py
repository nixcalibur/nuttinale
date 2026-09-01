"""Wiki year patches and OE float patches must share one sortable key."""
import unittest

from patches import canonical_patch, patch_sort_key


class CanonicalPatchTests(unittest.TestCase):
    def test_oe_zero_padded_stays(self):
        self.assertEqual(canonical_patch("16.01"), "16.01")

    def test_oe_float_16_1_is_16_10(self):
        self.assertEqual(canonical_patch("16.1"), "16.10")

    def test_wiki_year_maps_to_season(self):
        self.assertEqual(canonical_patch("26.16"), "16.16")
        self.assertEqual(canonical_patch("V26.14"), "16.14")

    def test_wiki_patch_one_is_not_ten(self):
        self.assertEqual(canonical_patch("26.1"), "16.01")

    def test_sort_orders_ninth_before_tenth(self):
        patches = ["16.11", "16.1", "16.09", "26.16"]
        ordered = sorted(patches, key=patch_sort_key)
        self.assertEqual(
            [canonical_patch(p) for p in ordered],
            ["16.09", "16.10", "16.11", "16.16"],
        )


if __name__ == "__main__":
    unittest.main()
