"""Wiki year patches and OE float patches must share one sortable key."""
import unittest

from core.patches import (
    canonical_patch,
    patch_sort_key,
    wiki_patch,
    patch_season,
    season_label,
    available_seasons,
)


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

    def test_wiki_patch_from_oe(self):
        self.assertEqual(wiki_patch("16.16"), "26.16")
        self.assertEqual(wiki_patch("26.16"), "26.16")

    def test_wiki_patch_zero_pads_minor(self):
        # wiki pages are V25.01 not V25.1
        self.assertEqual(wiki_patch("15.01"), "25.01")
        self.assertEqual(wiki_patch("15.1"), "25.10")

    def test_sort_orders_ninth_before_tenth(self):
        patches = ["16.11", "16.1", "16.09", "26.16"]
        ordered = sorted(patches, key=patch_sort_key)
        self.assertEqual(
            [canonical_patch(p) for p in ordered],
            ["16.09", "16.10", "16.11", "16.16"],
        )

    def test_patch_season(self):
        self.assertEqual(patch_season("16.12"), 16)
        self.assertEqual(patch_season("15.04"), 15)
        self.assertEqual(patch_season("26.16"), 16)
        self.assertEqual(patch_season("25.01"), 15)
        self.assertEqual(patch_season("V16.10"), 16)
        self.assertEqual(patch_season("invalid"), 16)

    def test_season_label(self):
        self.assertEqual(season_label(16), "Season 16 (2026)")
        self.assertEqual(season_label(15), "Season 15 (2025)")
        self.assertEqual(season_label(14), "Season 14 (2024)")

    def test_available_seasons(self):
        patches = ["15.01", "16.12", "15.20", "16.02"]
        seasons = available_seasons(patches)
        self.assertEqual(seasons, [
            (16, "Season 16 (2026)"),
            (15, "Season 15 (2025)"),
        ])


if __name__ == "__main__":
    unittest.main()
