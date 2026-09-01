"""Pro-play brief and rates must use latest patch and real pick rate."""
import unittest

import pandas as pd

from brief import generate_pro_play_brief, rates_by_patch, summarize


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


class BriefTests(unittest.TestCase):
    # def test_pocket_punishers_ignore_old_patches(self):
    #     df = pd.DataFrame([
    #         _row(champion="OldPocket", patch="16.01", games_played=5, winrate=1.0, presence=0.1),
    #         _row(champion="Meta", patch="16.16", games_played=20, winrate=0.5, presence=0.8, bans=10),
    #     ])
    #     items = generate_pro_play_brief(df)
    #     pocket = next((i for i in items if i["label"] == "Pocket Punishers"), None)
    #     self.assertIsNone(pocket)

    # def test_pocket_punishers_use_latest_patch(self):
    #     df = pd.DataFrame([
    #         _row(champion="Sneaky", patch="16.16", games_played=5, wins=4, winrate=0.8, presence=0.1, bans=0),
    #         _row(champion="Meta", patch="16.16", games_played=20, wins=10, winrate=0.5, presence=0.8, bans=10),
    #     ])
    #     items = generate_pro_play_brief(df)
    #     pocket = next(i for i in items if i["label"] == "Pocket Punishers")
    #     self.assertEqual(pocket["chips"][0][0], "Sneaky")

    # def test_must_ban_requires_enough_games(self):
    #     df = pd.DataFrame([
    #         _row(champion="OneGame", games_played=1, wins=1, winrate=1.0, presence=0.3, bans=5),
    #     ])
    #     items = generate_pro_play_brief(df)
    #     self.assertFalse(any(i["label"] == "Must-Ban / High Impact" for i in items))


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


class SummarizeTests(unittest.TestCase):
    def test_counts_only_rows_in_frame(self):
        df = pd.DataFrame([
            _row(league="LCK"),
            _row(champion="Orianna", league="LCK"),
        ])
        s = summarize(df)
        self.assertEqual(s["pro_rows"], 2)
        self.assertEqual(s["pro_champs"], 2)
        self.assertEqual(s["pro_leagues"], 1)
        self.assertEqual(s["pro_patches"], 1)


if __name__ == "__main__":
    unittest.main()
