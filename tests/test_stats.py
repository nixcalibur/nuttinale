"""Tests for StatsAnalyzer: rates aggregation, collapse stats, and role meta generation."""
import unittest
import numpy as np
import pandas as pd

from core.patches import is_all_patches, safe_canonical_patch
from core.stats import (
    collapse_stats,
    generate_role_meta,
    rates_by_patch,
    _safe_float,
    _safe_int,
)


def _row(**kwargs):
    base = dict(
        champion="Aatrox",
        patch="16.16",
        league="LCK",
        games_played=10,
        wins=6,
        bans=2,
        total_games=20,
        presence=0.6,
        winrate=0.6,
        avg_dpm=600,
        avg_gd15=100,
    )
    base.update(kwargs)
    return base


class CollapseStatsTests(unittest.TestCase):
    def test_collapse_stats_weighted_rates(self):
        df = pd.DataFrame([
            _row(champion="Azir", patch="16.16", league="LCK", games_played=10, wins=6, bans=10, total_games=20),
            _row(champion="Azir", patch="16.16", league="LPL", games_played=40, wins=20, bans=10, total_games=80),
        ])
        out = collapse_stats(df)
        self.assertEqual(len(out), 1)
        r = out.iloc[0]
        self.assertAlmostEqual(r["presence"], 0.70)
        self.assertAlmostEqual(r["pick_rate"], 0.50)
        self.assertAlmostEqual(r["ban_rate"], 0.20)
        self.assertAlmostEqual(r["winrate"], 26 / 50)

    def test_collapse_stats_multi_patch_single_league(self):
        df = pd.DataFrame([
            _row(champion="Azir", patch="16.15", league="LCK", games_played=10, wins=6, bans=10, total_games=20),
            _row(champion="Azir", patch="16.16", league="LCK", games_played=40, wins=20, bans=10, total_games=80),
        ])
        out = collapse_stats(df)
        self.assertEqual(len(out), 1)
        r = out.iloc[0]
        self.assertAlmostEqual(r["presence"], 0.70)
        self.assertAlmostEqual(r["winrate"], 26 / 50)

    def test_collapse_stats_weighted_mean_cols(self):
        df = pd.DataFrame([
            _row(champion="Azir", patch="16.15", games_played=10, avg_dpm=600, avg_gd15=100, kda=3.0),
            _row(champion="Azir", patch="16.16", games_played=30, avg_dpm=1000, avg_gd15=300, kda=7.0),
        ])
        out = collapse_stats(df)
        self.assertEqual(len(out), 1)
        r = out.iloc[0]
        # (10*600 + 30*1000) / 40 = 36000 / 40 = 900.0
        self.assertAlmostEqual(r["avg_dpm"], 900.0)
        # (10*100 + 30*300) / 40 = 10000 / 40 = 250.0
        self.assertAlmostEqual(r["avg_gd15"], 250.0)
        # (10*3.0 + 30*7.0) / 40 = 240 / 40 = 6.0
        self.assertAlmostEqual(r["kda"], 6.0)

    def test_collapse_stats_unweighted_fallback_when_zero_games(self):
        df = pd.DataFrame([
            _row(champion="Azir", patch="16.15", games_played=0, avg_dpm=500, avg_gd15=100, kda=2.0),
            _row(champion="Azir", patch="16.16", games_played=0, avg_dpm=700, avg_gd15=200, kda=4.0),
        ])
        out = collapse_stats(df)
        self.assertEqual(len(out), 1)
        r = out.iloc[0]
        self.assertAlmostEqual(r["avg_dpm"], 600.0)
        self.assertAlmostEqual(r["avg_gd15"], 150.0)
        self.assertAlmostEqual(r["kda"], 3.0)

    def test_collapse_stats_early_return_returns_copy(self):
        df = pd.DataFrame([_row(champion="Azir")])
        out = collapse_stats(df)
        self.assertIsNot(out, df)
        empty_df = pd.DataFrame()
        out_empty = collapse_stats(empty_df)
        self.assertIsNot(out_empty, empty_df)


class RatesTests(unittest.TestCase):
    def test_pick_rate_is_games_over_total(self):
        df = pd.DataFrame([
            _row(champion="Azir", patch="16.16", league="LCK", games_played=4, wins=2, total_games=10),
            _row(champion="Azir", patch="16.16", league="LEC", games_played=6, wins=3, total_games=20),
        ])
        out = rates_by_patch(df)
        row = out.iloc[0]
        self.assertEqual(row["games_played"], 10)
        self.assertAlmostEqual(row["pick_rate"], 10 / 30)
        self.assertAlmostEqual(row["winrate"], 0.5)


class RoleMetaTests(unittest.TestCase):
    def setUp(self):
        self.champ_roles = {
            "Sion": ("top",),
            "K'Sante": ("top",),
            "Rumble": ("top", "mid"),
            "Ambessa": ("top",),
            "Ornn": ("top",),
            "Gnar": ("top",),
            "Lee Sin": ("jng",),
            "Vi": ("jng",),
            "Jarvan IV": ("jng",),
            "Xin Zhao": ("jng",),
            "Sejuani": ("jng",),
            "Ahri": ("mid",),
            "Syndra": ("mid",),
            "Orianna": ("mid",),
            "Azir": ("mid",),
            "Taliyah": ("mid", "jng"),
            "Jinx": ("bot",),
            "Kai'Sa": ("bot",),
            "Varus": ("bot",),
            "Ashe": ("bot", "sup"),
            "Ezreal": ("bot",),
            "Thresh": ("sup",),
            "Nautilus": ("sup",),
            "Leona": ("sup",),
            "Braum": ("sup",),
            "Rell": ("sup", "jng"),
        }

    def test_generate_role_meta_returns_all_five_roles_with_min_champs(self):
        rows = []
        for c, roles in self.champ_roles.items():
            rows.append(_row(champion=c, patch="16.16", presence=0.5, winrate=0.55, games_played=10))
        df = pd.DataFrame(rows)

        metas = generate_role_meta(df, self.champ_roles, patch="16.16", min_champs=5)
        self.assertEqual(len(metas), 5)
        expected_labels = ["TOP", "JG", "MID", "ADC", "SUP"]
        actual_labels = [m["label"] for m in metas]
        self.assertEqual(actual_labels, expected_labels)

        for m in metas:
            self.assertGreaterEqual(len(m["champions"]), 5)
            for cdata in m["champions"]:
                c_name = cdata["champion"]
                self.assertIn(m["role_key"], self.champ_roles[c_name])

    def test_generate_role_meta_backfills_when_sparse(self):
        df = pd.DataFrame([
            _row(champion="Sion", patch="16.16", presence=0.8, winrate=0.6),
            _row(champion="K'Sante", patch="16.16", presence=0.7, winrate=0.55),
            _row(champion="Rumble", patch="16.15", presence=0.6, winrate=0.5),
            _row(champion="Ambessa", patch="16.15", presence=0.5, winrate=0.5),
            _row(champion="Ornn", patch="16.15", presence=0.4, winrate=0.5),
            _row(champion="Gnar", patch="16.15", presence=0.3, winrate=0.5),
        ])
        metas = generate_role_meta(df, self.champ_roles, patch="16.16", min_champs=5)
        top_meta = next(m for m in metas if m["label"] == "TOP")
        self.assertGreaterEqual(len(top_meta["champions"]), 5)
        top_champ_names = [c["champion"] for c in top_meta["champions"]]
        self.assertEqual(top_champ_names[0], "Sion")
        self.assertEqual(top_champ_names[1], "K'Sante")

    def test_generate_role_meta_all_patches(self):
        rows = []
        for c, roles in self.champ_roles.items():
            rows.append(_row(champion=c, patch="16.15", presence=0.4, winrate=0.50, games_played=10, wins=5, bans=3, total_games=20))
            rows.append(_row(champion=c, patch="16.16", presence=0.6, winrate=0.60, games_played=10, wins=6, bans=7, total_games=20))
        df = pd.DataFrame(rows)

        metas = generate_role_meta(df, self.champ_roles, patch="All Patches", min_champs=5)
        self.assertEqual(len(metas), 5)
        for m in metas:
            self.assertGreaterEqual(len(m["champions"]), 5)
            for cdata in m["champions"]:
                # Combined total_games = 40, total (games + bans) = 26 -> presence = 26/40 = 0.65
                self.assertAlmostEqual(cdata["presence"], (10 + 3 + 10 + 7) / 40)
                # Combined wins = 11, games = 20 -> winrate = 11/20 = 0.55
                self.assertAlmostEqual(cdata["winrate"], 11 / 20)

    def test_generate_role_meta_include_all(self):
        # Only Lee Sin and Vi have played games on 16.16
        df = pd.DataFrame([
            _row(champion="Lee Sin", patch="16.16", presence=0.7, winrate=0.60, games_played=10, wins=6),
            _row(champion="Vi", patch="16.16", presence=0.5, winrate=0.40, games_played=10, wins=4),
        ])

        metas = generate_role_meta(df, self.champ_roles, patch="16.16", min_champs=5, include_all=True)
        jg_meta = next(m for m in metas if m["label"] == "JG")

        # In self.champ_roles, jng champions are: Lee Sin, Vi, Jarvan IV, Xin Zhao, Sejuani, Taliyah, Rell (7 total)
        jng_count = sum(1 for roles in self.champ_roles.values() if "jng" in roles)
        self.assertEqual(len(jg_meta["champions"]), jng_count)

        champs_by_name = {c["champion"]: c for c in jg_meta["champions"]}

        # Active champions should have played stats
        self.assertEqual(champs_by_name["Lee Sin"]["wins"], 6)
        self.assertEqual(champs_by_name["Lee Sin"]["losses"], 4)
        self.assertAlmostEqual(champs_by_name["Lee Sin"]["presence"], 0.7)

        # Unplayed champions should show 0% presence and 0W-0L
        self.assertEqual(champs_by_name["Jarvan IV"]["games"], 0)
        self.assertEqual(champs_by_name["Jarvan IV"]["wins"], 0)
        self.assertEqual(champs_by_name["Jarvan IV"]["losses"], 0)
        self.assertEqual(champs_by_name["Jarvan IV"]["presence"], 0.0)
        self.assertEqual(champs_by_name["Jarvan IV"]["winrate"], 0.0)

    def test_generate_role_meta_empty_df_include_all(self):
        empty_df = pd.DataFrame()
        metas = generate_role_meta(empty_df, self.champ_roles, patch="16.16", min_champs=5, include_all=True)
        self.assertEqual(len(metas), 5)
        expected_labels = ["TOP", "JG", "MID", "ADC", "SUP"]
        self.assertEqual([m["label"] for m in metas], expected_labels)
        for m in metas:
            expected_count = sum(1 for roles in self.champ_roles.values() if m["role_key"] in roles)
            self.assertEqual(len(m["champions"]), expected_count)
            for c in m["champions"]:
                self.assertEqual(c["presence"], 0.0)
                self.assertEqual(c["winrate"], 0.0)
                self.assertEqual(c["games"], 0)
                self.assertEqual(c["wins"], 0)
                self.assertEqual(c["losses"], 0)
                self.assertEqual(c["score"], 0.0)

    def test_generate_role_meta_empty_df_without_include_all(self):
        empty_df = pd.DataFrame()
        metas = generate_role_meta(empty_df, self.champ_roles, patch="16.16", min_champs=5, include_all=False)
        self.assertEqual(metas, [])

    def test_generate_role_meta_handles_nan_values(self):
        df = pd.DataFrame([
            _row(champion="Lee Sin", patch="16.16", presence=np.nan, winrate=np.nan, games_played=np.nan, wins=np.nan),
            _row(champion="Vi", patch="16.16", presence=0.5, winrate=np.nan, games_played=10, wins=5),
        ])
        metas = generate_role_meta(df, self.champ_roles, patch="16.16", min_champs=5, include_all=False)
        jg_meta = next(m for m in metas if m["label"] == "JG")
        for c in jg_meta["champions"]:
            self.assertFalse(np.isnan(c["presence"]))
            self.assertFalse(np.isnan(c["winrate"]))
            self.assertFalse(np.isnan(c["score"]))


class PatchHelperTests(unittest.TestCase):
    def test_is_all_patches(self):
        self.assertTrue(is_all_patches(None))
        self.assertTrue(is_all_patches(""))
        self.assertTrue(is_all_patches("   "))
        self.assertTrue(is_all_patches("all"))
        self.assertTrue(is_all_patches("All"))
        self.assertTrue(is_all_patches("all patches"))
        self.assertTrue(is_all_patches("All Patches"))
        self.assertFalse(is_all_patches("16.16"))
        self.assertFalse(is_all_patches("invalid"))

    def test_safe_canonical_patch(self):
        self.assertIsNone(safe_canonical_patch(None))
        self.assertIsNone(safe_canonical_patch(""))
        self.assertIsNone(safe_canonical_patch("all"))
        self.assertIsNone(safe_canonical_patch("All Patches"))
        self.assertIsNone(safe_canonical_patch("invalid"))
        self.assertIsNone(safe_canonical_patch("foo.bar"))
        self.assertEqual(safe_canonical_patch("16.16"), "16.16")
        self.assertEqual(safe_canonical_patch("16.1"), "16.10")
        self.assertEqual(safe_canonical_patch(16.1), "16.10")
        self.assertEqual(safe_canonical_patch("V16.02"), "16.02")

    def test_safe_conversions(self):
        self.assertEqual(_safe_float(None, 1.5), 1.5)
        self.assertEqual(_safe_float(np.nan, 2.0), 2.0)
        self.assertEqual(_safe_float("invalid", 3.0), 3.0)
        self.assertEqual(_safe_float("4.5"), 4.5)
        self.assertEqual(_safe_float(0.0), 0.0)

        self.assertEqual(_safe_int(None, 10), 10)
        self.assertEqual(_safe_int(np.nan, 20), 20)
        self.assertEqual(_safe_int("invalid", 30), 30)
        self.assertEqual(_safe_int("42"), 42)
        self.assertEqual(_safe_int(0), 0)


if __name__ == "__main__":
    unittest.main()
