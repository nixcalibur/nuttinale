"""Tests for StatsAnalyzer: rates aggregation, collapse stats, and role meta generation."""
import unittest
import pandas as pd

from core.stats import collapse_stats, generate_role_meta, rates_by_patch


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


if __name__ == "__main__":
    unittest.main()
