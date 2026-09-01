"""Draft sequence and next-pick frequency (v0)."""
import unittest

import pandas as pd

from draft import (
    first_pick_rates,
    next_open_slot,
    reconstruct_sequence,
    suggest_next,
)

# LOLTMNT03_337058 — Red first-picks
BLUE = dict(
    side="Blue", firstPick=0,
    ban1="Jayce", ban2="Azir", ban3="Orianna", ban4="Braum", ban5="Rakan",
    pick1="Rumble", pick2="Wukong", pick3="Ahri", pick4="Corki", pick5="Pantheon",
)
RED = dict(
    side="Red", firstPick=1,
    ban1="Neeko", ban2="Vi", ban3="Sylas", ban4="Nautilus", ban5="Renata Glasc",
    pick1="Malphite", pick2="Yunara", pick3="Taliyah", pick4="Alistar", pick5="K'Sante",
)


class ReconstructTests(unittest.TestCase):
    def test_red_first_pick_opens_ban_phase(self):
        seq = reconstruct_sequence(BLUE, RED)
        self.assertEqual(seq[0], ("ban", "Red", "Neeko"))
        self.assertEqual(seq[1], ("ban", "Blue", "Jayce"))

    def test_first_pick_is_red_pick1(self):
        seq = reconstruct_sequence(BLUE, RED)
        picks = [s for s in seq if s[0] == "pick"]
        self.assertEqual(picks[0], ("pick", "Red", "Malphite"))

    def test_last_pick_is_second_pick_side(self):
        seq = reconstruct_sequence(BLUE, RED)
        self.assertEqual(seq[-1], ("pick", "Blue", "Pantheon"))

    def test_sequence_has_twenty_actions(self):
        self.assertEqual(len(reconstruct_sequence(BLUE, RED)), 20)


class NextSlotTests(unittest.TestCase):
    def test_empty_board_is_first_ban(self):
        self.assertEqual(next_open_slot("Red", {}, {}), ("ban", "Red", 1))

    def test_after_six_bans_is_first_pick(self):
        blue = {f"ban{i}": "x" for i in (1, 2, 3)}
        red = {f"ban{i}": "y" for i in (1, 2, 3)}
        self.assertEqual(next_open_slot("Red", blue, red), ("pick", "Red", 1))

    def test_complete_board_is_none(self):
        self.assertIsNone(next_open_slot("Red", BLUE, RED))


class SuggestTests(unittest.TestCase):
    def test_excludes_taken_and_ranks_presence(self):
        stats = pd.DataFrame([
            {"champion": "Azir", "presence": 0.9},
            {"champion": "Rumble", "presence": 0.8},
            {"champion": "Malphite", "presence": 0.4},
        ])
        out = suggest_next({"Azir"}, stats, n=2)
        self.assertEqual([c for c, _, _ in out], ["Rumble", "Malphite"])
        self.assertIn("presence", out[0][2])

    def test_first_pick_uses_first_pick_rate(self):
        stats = pd.DataFrame([
            {"champion": "Azir", "presence": 0.9},
            {"champion": "Malphite", "presence": 0.2},
        ])
        rates = pd.Series({"Malphite": 0.5, "Azir": 0.1})
        out = suggest_next(set(), stats, first_pick=True, first_pick_rate=rates, n=1)
        self.assertEqual(out[0][0], "Malphite")
        self.assertIn("first-pick", out[0][2])


class FirstPickRateTests(unittest.TestCase):
    def test_rates_from_first_pick_team_pick1(self):
        drafts = pd.DataFrame([
            {"firstPick": 1, "pick1": "Malphite"},
            {"firstPick": 1, "pick1": "Malphite"},
            {"firstPick": 1, "pick1": "Azir"},
            {"firstPick": 0, "pick1": "Rumble"},
        ])
        rates = first_pick_rates(drafts)
        self.assertAlmostEqual(rates["Malphite"], 2 / 3)
        self.assertNotIn("Rumble", rates)


if __name__ == "__main__":
    unittest.main()
